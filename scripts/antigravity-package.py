"""Explicit terminal-only Adapter. Use an independently verified copy with -ISB."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import sys
import tempfile
from types import ModuleType

FILES = {
    "loop_core.py": "skills/loop-engineering/scripts/loop_core.py",
    "decision.yaml": "templates/orchestration/loop-decision-input.template.yaml",
    "LICENSE": "LICENSE",
}
MARKERS = {".agents", ".agent", "_agents", "_agent", ".gemini", ".codex",
           ".antigravity", "skills", "plugins", "agents.md", "gemini.md",
           ".git", ".codex-plugin", ".cursor"}
PYTHON = "3.12.9"
SHA = r"[0-9a-f]{64}"


def require(ok):
    if not ok:
        raise ValueError("package verification failed")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def directory(path):
    require(path.is_absolute() and path.resolve(strict=True) == path)
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
            and info.st_mode & 0o077 == 0)
    for part in (path, *path.parents):
        require(part.name.casefold() not in MARKERS)
        require(not part.name.startswith("."))
        for name in MARKERS | {"AGENTS.md", "GEMINI.md"}:
            try:
                (part / name).lstat()
            except FileNotFoundError:
                continue
            raise ValueError("discovery location")
    require(not Path(__file__).resolve().is_relative_to(path))


def read(path, limit=8 << 20):
    require(path.is_absolute() and path.resolve(strict=True) == path)
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
            and info.st_nlink == 1 and not info.st_mode & 0o022 and info.st_size <= limit)
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) == info.st_size)
    return data


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def manifest(files, revision, catalog):
    require(re.fullmatch("[0-9a-f]{40}", revision) and re.fullmatch(SHA, catalog))
    entries = {k: [len(files[k]), digest(files[k])] for k in FILES}
    return json.dumps(dict(format=1, project="jeffery777/codex-dev-skills",
                           python=PYTHON, revision=revision, catalog_sha256=catalog,
                           files=entries), sort_keys=True).encode() + b"\n"


def inspect(path, pin):
    directory(path)
    require({p.name for p in path.iterdir()} == set(FILES) | {"manifest.json"})
    raw = read(path / "manifest.json", 8192)
    require(digest(raw) == pin)
    meta = json.loads(raw, object_pairs_hook=unique)
    files = {name: read(path / name) for name in FILES}
    require(manifest(files, meta["revision"], meta["catalog_sha256"]) == raw)
    return files | {"manifest.json": raw}


def write_copy(path, files):
    path.mkdir(mode=0o700)
    for name, data in files.items():
        with (path / name).open("xb") as out:
            out.write(data)


def build(source, revision, output):
    # This branch alone requires an approved full tooling checkout and Git.
    directory(output.parent)
    require(not output.name.startswith("."))
    require(output.name.casefold() not in MARKERS and not output.exists())
    inv = runpy.run_path(str(Path(__file__).with_name("installer-inventory.py")))
    git = inv["git"]
    require(source.is_absolute() and source.resolve(strict=True) == source)
    require(not output.is_relative_to(source))
    require(git(source, "rev-parse", "--show-toplevel").strip() == os.fsencode(source))
    require(not git(source, "status", "--porcelain", "--ignored"))
    _, identity = inv["load_source"](source, inv["reviewed_catalogs"]())
    require(identity["revision"] == revision)
    require(git(source, "show", revision + ":.python-version").decode().strip() == PYTHON)
    files = {name: git(source, "cat-file", "blob", revision + ":" + value)
             for name, value in FILES.items()}
    files["manifest.json"] = manifest(files, revision, identity["catalog_sha256"])
    pin = digest(files["manifest.json"])
    write_copy(output, files)
    require(inspect(output, pin) == files)
    return {"built": pin, "revision": revision}


def current(root, old):
    directory(root)
    marker = root / "current"
    if old == "none":
        require(not os.path.lexists(marker))
        return None
    require(re.fullmatch(SHA, old) and read(marker, 64) == old.encode())
    return inspect(root / old, old)


def switch(root, old, package=None, pin=None):
    # Immutable copies; commit by replacing just one pointer. Preserve recoverable data.
    before = current(root, old)
    if package is None:
        require(before is not None and current(root, old) == before)
        (root / "current").rename(Path(tempfile.mkdtemp(dir=root)) / "retired")
        current(root, "none")
        return {"removed": old}
    require(re.fullmatch(SHA, pin) and old != pin)
    require(not root.is_relative_to(package) and not package.is_relative_to(root))
    files = inspect(package, pin)
    dest = root / pin
    if not os.path.lexists(dest):
        staging = Path(tempfile.mkdtemp(dir=root)) / "payload"
        write_copy(staging, files)
        require(inspect(staging, pin) == files and not os.path.lexists(dest))
        staging.rename(dest)
    require(inspect(dest, pin) == files)
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as out:
        out.write(pin.encode())
    require(current(root, old) == before and inspect(package, pin) == files)
    os.replace(out.name, root / "current")
    require(current(root, pin) == files)
    return {"active": pin, "previous": old}


def decide(root, pin, case, case_pin, history):
    files = current(root, pin)
    require(files and re.fullmatch("none|" + SHA, history))
    raw = read(case, 65536)
    require(digest(raw) == case_pin)
    obj = json.loads(raw.decode(), object_pairs_hook=unique)
    json.dumps(obj, ensure_ascii=False, allow_nan=False).encode()
    state = obj["input"]["state"]
    require(state["source_conflict"] is False and state["protected_history_sha256"] == history)
    require(state["human_gate"] in ("pending", "not_required", "satisfied"))
    core = ModuleType("loop_core")
    core.__file__ = str(root / pin / "loop_core.py")
    exec(compile(files["loop_core.py"], core.__file__, "exec", dont_inherit=True), core.__dict__)
    decision = core.evaluate_workflow_case(obj, trusted_authority={
        "protected_history_sha256": history, "external_write_authorized": False,
        "parent_security_scan_fallback_authorized": False,
        "parent_security_report_fallback_authorized": False,
    })
    require(current(root, pin) == files and read(case, 65536) == raw)
    meta = json.loads(files["manifest.json"])
    return {"status": "decided", "decision": decision, "manifest_sha256": pin,
            "source": {"revision": meta["revision"], "catalog_sha256": meta["catalog_sha256"],
                       "case_sha256": case_pin, "protected_history_sha256": history,
                       "template_sha256": digest(files["decision.yaml"])}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for name, action, keys in [
        ("build", build, "source revision output"),
        ("install", switch, "root old package pin"),
        ("remove", switch, "root old"),
        ("decide", decide, "root pin case case_pin history"),
    ]:
        cmd = commands.add_parser(name)
        cmd.set_defaults(action=action)
        for key in keys.split():
            cmd.add_argument(key, type=Path if key in {"source", "output", "root", "package", "case"} else str)
    args = vars(parser.parse_args())
    try:
        require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
                and not sys.flags.optimize and sys.version.split()[0] == PYTHON and os.name == "posix")
        os.umask(0o077)
        os.environ.clear()
        os.environ.update(PATH="/usr/bin:/bin", GIT_CONFIG_GLOBAL="/dev/null",
                          GIT_CONFIG_NOSYSTEM="1", GIT_NO_REPLACE_OBJECTS="1",
                          GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
        action = args.pop("action")
        print(json.dumps(action(**args), allow_nan=False))
    except Exception:
        print('{"status":"rejected"}')
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
