"""Offline publication-data triage. Never publish, authorize, or print input."""
import argparse
import getpass
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 8 * 1024 * 1024
PRIVATE_PATH = re.compile(
    r"(?i)(?:/(?:users|home|private|tmp|var/folders|volumes)/|\b[a-z]:[\\/](?!/)|"
    r"(?:^|/)(?:\.ssh/|\.aws/|\.env(?:\.|$)|id_rsa$|id_ed25519$)|\.(?:key|pem|pfx|p12|crt)$)"
)
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}")
HOST = re.compile(r"(?i)\b(?:(?:10\.\d+|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+|[\w.-]+\.(?:internal|local|lan))\b")
CREDENTIAL = re.compile(
    r"""(?i)(?:://[^\s/]+@|-----BEGIN [A-Z ]+-----|\b(?:ssh-rsa|ssh-ed25519)\s+|"""
    r"""\b(?:account|username|passwd|password|api[_-]?key|secret|access[_-]?token)["']?\s*[:=]\s*\S)"""
)


def require(ok):
    if not ok:
        raise ValueError("incomplete")


def git(*args):
    # Do not execute filters or use alternate history. No lazy object fetching.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.check_output(
        ["git", "--no-replace-objects", "--no-lazy-fetch", "--no-optional-locks",
         "-c", "core.fsmonitor=false", *args], cwd=ROOT, env=env,
        stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30,
    )


def object_bytes(kind, oid):
    require(int(git("cat-file", "-s", oid)) <= MAX_BYTES)
    data = git("cat-file", kind, oid)
    require(len(data) <= MAX_BYTES)
    return data


def staged():
    require(not git("ls-files", "--unmerged", "-z"))
    head = git("rev-parse", "--verify", "HEAD").strip()
    return head, git("diff-index", "--cached", "--no-renames", "--raw",
                     "--no-abbrev", "--ignore-submodules=none", "-z", head, "--")


def committed(sha):
    size = {"sha1": 40, "sha256": 64}[git("rev-parse", "--show-object-format").strip().decode()]
    require(len(sha) == size and re.fullmatch("[a-f0-9]+", sha))
    require(git("cat-file", "-t", sha).strip() == b"commit")
    raw = object_bytes("commit", sha)
    # Use the actual first parent, even if a shallow boundary hides it.
    parents = [line[7:] for line in raw.split(b"\n\n", 1)[0].splitlines() if line.startswith(b"parent ")]
    if parents:
        require(re.fullmatch(b"[0-9a-f]{40}|[0-9a-f]{64}", parents[0]))
        revisions = [parents[0], sha]
    else:
        revisions = ["--root", sha]
    return raw, git("diff-tree", "--no-commit-id", "-r", "--no-renames", "--raw",
                    "--no-abbrev", "--ignore-submodules=none", "-z", *revisions, "--")


def inspect(data, scanner, folder, identities):
    require(b"\0" not in data)
    text = data.decode("utf-8")
    flags = {label for label, pattern in (
        ("private-path", PRIVATE_PATH), ("email", EMAIL), ("host", HOST),
        ("credential", CREDENTIAL),
    ) if pattern.search(text)}
    if any(name in text.casefold() for name in identities):
        flags.add("local-identity")
    if data:
        result = subprocess.run(
            [scanner, "stdin", "--ignore-gitleaks-allow", "--redact=100", "--exit-code", "17",
             "--no-color", "--no-banner"], cwd=folder, input=data, timeout=30,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env={k: v for k, v in os.environ.items() if not k.startswith("GITLEAKS_")},
        )
        require(result.returncode in (0, 17))
        if result.returncode == 17:
            flags.add("gitleaks")
    return sorted(flags)


def check(commit):
    require(not any(key in os.environ for key in (
        "GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE", "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR",
    )))
    require(Path(os.fsdecode(git("rev-parse", "--show-toplevel").rstrip(b"\n"))) == ROOT)
    scanner = shutil.which("gitleaks")
    require(scanner and os.path.isabs(scanner))
    identities = [s.casefold() for s in (getpass.getuser(), socket.gethostname())
                  if s and s not in ("root", "runner")]
    identity, diff = staged() if commit is None else committed(commit)
    require(diff or commit is not None)
    fields = diff.split(b"\0")
    require(fields.pop() == b"" and len(fields) % 2 == 0)
    observations = []
    with tempfile.TemporaryDirectory() as folder:
        def record(number, part, raw):
            flags = inspect(raw, scanner, folder, identities)
            if flags:
                observations.append({"number": number, "part": part, "categories": flags})

        if commit is not None:
            record(0, "commit", identity)
        for i in range(0, len(fields), 2):
            meta, name = fields[i:i+2]
            _, mode, _, oid, status = meta.split()
            require(status in (b"A", b"M", b"D", b"T") and name)
            number = i // 2 + 1
            record(number, "name", name)
            if status != b"D":
                require(mode in (b"100644", b"100755", b"120000"))
                record(number, "blob", object_bytes("blob", oid))
    if commit is None:
        require((identity, diff) == staged())
    return {"scope": "staged" if commit is None else "commit",
            "files": len(fields) // 2, "review": observations}


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--staged", action="store_true")
    modes.add_argument("--commit")
    args = parser.parse_args()
    try:
        result = check(args.commit)
    except (OSError, KeyError, ValueError, subprocess.SubprocessError):
        print(json.dumps({"status": "incomplete"}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 1 if result["review"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
