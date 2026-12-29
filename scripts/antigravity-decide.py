"""Explicit advisory decision in an independently approved, stable macOS workspace."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from types import ModuleType

ENTRY = "scripts/antigravity-decide.py"
INVENTORY = "scripts/installer-inventory.py"
CORE = "skills/loop-engineering/scripts/loop_core.py"
TEMPLATE = "templates/orchestration/loop-decision-input.template.yaml"
FILES = (ENTRY, INVENTORY, CORE, TEMPLATE, ".python-version", "installer/source-catalogs.json")


def require(condition):
    if not condition:
        raise ValueError("precondition")


def runtime():
    flags = sys.flags
    require(sys.platform == "darwin" and flags.isolated and flags.no_site
            and flags.dont_write_bytecode and not flags.optimize and not sys.pycache_prefix)


def private(path, directory=False):
    info = path.lstat()
    require(info.st_uid == os.getuid() and not info.st_mode & 0o022)
    require(stat.S_ISDIR(info.st_mode) if directory else
            stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    return info


def read(path, limit):
    require(private(path).st_size <= limit)
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit)
    return data


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked_module(path, data):
    # Only compile bytes already compared to the operator-pinned Git object.
    module = ModuleType(path.stem)
    module.__file__ = str(path)
    exec(compile(data, str(path), "exec", dont_inherit=True), module.__dict__)
    return module


def snapshot(workspace, revision, digest):
    root = workspace / "p10-source"
    require(workspace == Path.cwd() == workspace.resolve())
    require(Path(__file__) == root / ENTRY and Path(__file__).resolve() == root / ENTRY)
    for directory in (workspace, root, root / ".git"):
        private(directory, directory=True)
    case = read(workspace / "case.json", 65536)
    require(sha(case) == digest)

    def git(*args):
        return subprocess.check_output(
            ["/usr/bin/git", "--no-pager", "--no-optional-locks", "-c", "core.fsmonitor=false",
             "-C", str(root), *args], stderr=subprocess.DEVNULL, timeout=15)

    require(git("rev-parse", "--show-toplevel") == os.fsencode(root) + b"\n")
    require(git("rev-parse", "--is-shallow-repository") == b"false\n")
    require(git("rev-parse", "HEAD^{commit}") == revision.encode() + b"\n")
    require(not git("status", "--porcelain", "--untracked-files=no"))
    files = {}
    for name in FILES:
        path = root / name
        for parent in path.relative_to(root).parents:
            private(root / parent, directory=True)
        files[name] = read(path, 8 << 20)
        require(files[name] == git("cat-file", "blob", revision + ":" + name))
    require(files[".python-version"].decode().strip() == sys.version.split()[0])
    inventory = checked_module(root / INVENTORY, files[INVENTORY])
    # The general installer strips GIT_* overrides. Keep this isolated
    # module on the same Git invocation and environment as the entry.
    def inventory_git(source, *args):
        require(source == root)
        return git(*args)

    inventory.git = inventory_git
    _, source = inventory.load_source(root, inventory.reviewed_catalogs())
    require(source["revision"] == revision)
    return files, case, source["catalog_sha256"], inventory


def decide(workspace, revision, digest, history):
    require(re.fullmatch("[0-9a-f]{40}", revision) and re.fullmatch("[0-9a-f]{64}", digest)
            and re.fullmatch("none|[0-9a-f]{64}", history))
    require(str(Path(workspace)) == workspace and Path(workspace).is_absolute()
            and ".." not in Path(workspace).parts)
    workspace = Path(workspace)
    files, raw, catalog, inventory = snapshot(workspace, revision, digest)
    case = inventory.load_json(raw.decode("utf-8"))
    json.dumps(case, allow_nan=False, ensure_ascii=False).encode()
    state = case["input"]["state"]
    require(state["source_conflict"] is False and state["protected_history_sha256"] == history)
    require(state["human_gate"] in ("not_required", "pending", "satisfied"))
    core = checked_module(workspace / "p10-source" / CORE, files[CORE])
    decision = core.evaluate_workflow_case(case, trusted_authority={
        "external_write_authorized": False,
        "parent_security_scan_fallback_authorized": False,
        "parent_security_report_fallback_authorized": False,
        "protected_history_sha256": history,
    })
    require(snapshot(workspace, revision, digest)[:3] == (files, raw, catalog))
    return {"status": "decided", "decision": decision, "source": {
        "revision": revision, "catalog_sha256": catalog, "case_sha256": digest,
        "template_sha256": sha(files[TEMPLATE]), "protected_history_sha256": history}}


def main():
    try:
        runtime()
        os.environ.clear()
        os.environ.update(PATH="/usr/bin:/bin", GIT_CONFIG_GLOBAL="/dev/null",
                          GIT_CONFIG_NOSYSTEM="1", GIT_NO_REPLACE_OBJECTS="1",
                          GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
        output = json.dumps(decide(*sys.argv[1:]), allow_nan=False)
    except Exception:
        print('{"status":"rejected","errors":["antigravity-decide-check-failed"]}')
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
