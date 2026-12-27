"""Preflight for an operator-verified checkout and a managed Codex CLI install."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import selectors
import subprocess
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
try:
    import yaml
    inventory = SimpleNamespace(**runpy.run_path(str(ROOT / "scripts/installer-inventory.py")))
except Exception:
    inventory = None
LIMIT = 8 * 1024 * 1024
VERSION = "0.179.0"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def strict_json(raw):
    value = inventory.load_json(raw.decode("utf-8"))
    canonical(value)  # Reject non-finite numbers, including exponent overflow.
    return value


def exchange(command, requests=None, *, decision=False):
    """Bound total stdout and time, including an incomplete final line."""
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, bufsize=0) as child, selectors.DefaultSelector() as poll:
        try:
            deadline = time.monotonic() + 20
            os.set_blocking(child.stdin.fileno(), False)
            poll.register(child.stdout, selectors.EVENT_READ)
            pending = bytearray()
            total = 0

            def remaining():
                seconds = deadline - time.monotonic()
                require(seconds > 0, "timeout")
                return seconds

            def receive():
                nonlocal total
                require(poll.select(remaining()), "timeout")
                chunk = child.stdout.read(65536)
                total += len(chunk)
                require(total <= LIMIT, "output limit")
                pending.extend(chunk)
                return bool(chunk)

            results = []
            for request in requests or ():
                remaining()
                require(not poll.select(0), "unexpected queued response")
                if "id" in request:
                    request = {**request, "id": secrets.token_hex(16)}
                message = json.dumps(request).encode() + b"\n"
                require(len(message) <= 4096, "request size")
                require(child.stdin.write(message) == len(message), "short write")
                if "id" not in request:
                    continue
                while b"\n" not in pending:
                    require(receive(), "missing response")
                line, _, pending = pending.partition(b"\n")
                require(not pending, "premature response")
                response = strict_json(line)
                require(set(response) == {"id", "result"}, "unexpected response fields")
                require(response["id"] == request["id"], "unexpected response")
                results.append(response["result"])
            child.stdin.close()
            while receive():
                pass
            code = child.wait(timeout=remaining())
            remaining()
            if decision:
                return code, strict_json(pending)
            require(code == 0, "command failed")
            if requests:
                require(not pending, "unexpected trailing response")
                return results
            return bytes(pending)
        finally:
            if child.poll() is None:
                child.kill()


def discover(codex, workspace, home):
    require(exchange([codex, "--version"]).strip() == f"codex-cli {VERSION}".encode(), "CLI version")
    plugins = exchange([codex, "plugin", "list", "--json"])
    strict_json(plugins)
    inventory.check_plugins(plugins)
    hello, listing = exchange([codex, "app-server", "--listen", "stdio://"], [
        {"id": 1, "method": "initialize", "params": {
            "clientInfo": {"name": "delivery", "title": "Delivery", "version": "1"},
            "capabilities": {"optOutNotificationMethods": ["remoteControl/status/changed"]}}},
        {"method": "initialized"},
        {"id": 2, "method": "skills/list", "params": {"cwds": [workspace], "forceReload": True}},
    ])
    require(hello["codexHome"] == str(home / ".codex") and hello["platformOs"] == "macos"
            and hello["userAgent"].startswith(f"delivery/{VERSION} "), "runtime")
    require(set(hello) == {"userAgent", "codexHome", "platformFamily", "platformOs"}
            and hello["platformFamily"] == "unix" and set(listing) == {"data"}
            and isinstance(listing["data"], list), "unexpected listing")
    row, = listing["data"]
    require(set(row) == {"cwd", "errors", "skills"}, "unexpected workspace")
    require(row["cwd"] == workspace and row["errors"] == [] and isinstance(row["skills"], list),
            "incomplete discovery")
    return row["skills"]


def check_rows(rows, expected):
    seen = set()
    for row in rows:
        required = {"name", "description", "path", "scope", "enabled", "pluginId"}
        require(required <= set(row) <= required | {"interface", "shortDescription"}, "unknown skill fields")
        require(isinstance(row["description"], str) and isinstance(row["path"], str)
                and row["scope"] in ("user", "repo", "system", "admin") and type(row["enabled"]) is bool
                and all(row.get(k) is None or isinstance(row[k], str) for k in ("shortDescription", "pluginId")),
                "invalid skill metadata")
        interface = row.get("interface")
        if interface is not None:
            allowed = {"brandColor", "defaultPrompt", "displayName", "shortDescription",
                       "iconLarge", "iconSmall", "iconLargeUrl", "iconSmallUrl"}
            require(isinstance(interface, dict) and set(interface) <= allowed
                    and all(v is None or isinstance(v, str) for v in interface.values()), "invalid interface")
            for key in ("iconLarge", "iconSmall"):
                value = interface.get(key)
                if value is not None:
                    require(Path(value).is_absolute() and str(Path(value)) == value
                            and ".." not in Path(value).parts and not value.startswith("//")
                            and "\0" not in value, "invalid icon path")
        name = row["name"]
        require(isinstance(name, str) and name.strip() == name and name, "invalid name")
        if name in expected:
            require(name not in seen and row["enabled"] is True
                    and row["scope"] == "user" and row["pluginId"] is None
                    and (row["path"], row["description"]) == expected[name], "ambiguous skill")
            seen.add(name)
    require(seen == set(expected), "missing skill")


def managed(home, catalogs, catalog, source):
    roots = dict(skills=str(home / ".agents/skills"), templates=str(home / ".codex/templates"),
                 agent_profiles=str(home / ".codex/agents"))
    key = hashlib.sha256("\0".join(roots.values()).encode()).hexdigest()
    state = home / ".local/state/codex-dev-skills"
    require(not os.path.lexists(state / "backups/v1/.transaction.lock"), "installation in progress")
    path = state / f"managed-{key}.json"
    identity = inventory.fingerprint(path, "file")
    receipt = inventory.read_receipt(path, catalogs, roots)
    require(identity == inventory.fingerprint(path, "file"), "receipt changed")
    groups = inventory.expand(catalog, ["codex-delivery-workflow"])
    require(receipt and receipt["source"] == source and set(groups) <= set(receipt["groups"]),
            "unapproved installation")
    require(canonical(receipt["source"]) == canonical(source)
            and canonical(receipt["artifacts"]) == canonical(inventory.artifacts(catalog, receipt["groups"])),
            "receipt types")
    items = inventory.artifacts(catalog, groups)
    identities = inventory.check_payload(items, roots)
    identities["receipt"] = identity
    skills = Path(roots["skills"])
    owned = [item for item in items if item["kind"] == "skills"]
    inventory.check_skill_sources(skills, owned, [])
    expected = {}
    for item in owned:
        name = item["relative"]
        path = skills / name / "SKILL.md"
        front = inventory.read_file(ROOT / item["source"] / "SKILL.md").decode().split("---", 2)[1]
        expected[name] = (str(path), yaml.safe_load(front)["description"].strip())
    require("loop-engineering" in expected, "missing CLI")
    return identities, expected, skills / "loop-engineering/scripts/loopctl.py"


def check_runtime():
    require(sys.platform == "darwin" and sys.flags.isolated and sys.dont_write_bytecode
            and sys.version.split()[0] == (ROOT / ".python-version").read_text().strip(), "runtime")


def controlled(args):
    check_runtime()
    home = Path.home()
    require(str(Path.cwd()) == args.workspace and str(home.resolve()) == os.environ["HOME"]
            and os.environ.get("CODEX_HOME", str(home / ".codex")) == str(home / ".codex")
            and not any(k in os.environ for k in ("CODEX_DEV_SKILLS_TARGET", "CODEX_TEMPLATES_DIR",
                        "CODEX_CUSTOM_AGENTS_DIR", "CODEX_SKILLS_DIR", "XDG_STATE_HOME")), "roots")
    require(Path(args.codex).is_absolute() and ".." not in Path(args.codex).parts
            and args.case.is_absolute() and ".." not in args.case.parts
            and re.fullmatch(r"none|[0-9a-f]{64}", args.history), "arguments")
    require(re.fullmatch(r"[0-9a-f]{40}", args.revision), "revision")
    for name in ("scripts/controlled-decide.py", "scripts/installer-inventory.py",
                 "installer/source-catalogs.json", ".python-version"):
        require(inventory.read_file(ROOT / name) == inventory.git(ROOT, "show", f"HEAD:{name}"),
                "checkout bytes")
    catalogs = inventory.reviewed_catalogs()
    catalog, source = inventory.load_source(ROOT, catalogs)
    require(source["revision"] == args.revision and not inventory.git(
        ROOT, "status", "--porcelain", "--untracked-files=no"), "checkout")
    original = inventory.read_file(args.case)
    sys.path.insert(0, str(ROOT / "skills/loop-engineering/scripts"))
    import loop_yaml
    case = loop_yaml.load_yaml(args.case)
    require(case["input"]["state"]["source_conflict"] is False, "source conflict")
    before = managed(home, catalogs, catalog, source)
    rows = discover(args.codex, args.workspace, home)
    check_rows(rows, before[1])
    require(managed(home, catalogs, catalog, source) == before
            and inventory.read_file(args.case) == original, "input drift")
    code, result = exchange([sys.executable, "-IB", before[2], "decide", args.case,
                             "--protected-history-sha256", args.history], decision=True)
    if code == 1 and set(result) == {"status", "errors"} and result["status"] == "rejected":
        require(isinstance(result["errors"], list) and result["errors"]
                and all(isinstance(e, str) and e for e in result["errors"]), "errors")
        return {"status": "rejected", "errors": ["core-rejected"]}
    require(code == 0 and set(result) == {"status", "decision"}, "decision result")
    decision = result["decision"]
    require(result["status"] == "decided" and decision["case_id"] == str(case.get("id") or "<unknown>")
            and all(isinstance(decision[k], str) and decision[k] for k in
                    ("route", "classification", "execution_mode", "next_decision"))
            and type(decision["complete"]) is bool and isinstance(decision["violations"], list)
            and isinstance(decision["notices"], list), "decision")
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("arguments")


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("case")
    for name in ("workspace", "codex", "revision"):
        parser.add_argument("--" + name, required=True, action="append")
    parser.add_argument("--protected-history-sha256", required=True, dest="history", action="append")
    try:
        args = parser.parse_args()
        for name in ("workspace", "codex", "revision", "history"):
            value, = getattr(args, name)
            setattr(args, name, value)
        require(str(Path(args.case)) == args.case and not args.case.startswith("//"), "case path")
        args.case = Path(args.case)
        require(inventory is not None, "dependencies")
        result = controlled(args)
        print(json.dumps(result, allow_nan=False))
        return int(result["status"] != "decided")
    except Exception:
        print(json.dumps({"status": "rejected", "errors": ["controlled-decide-check-failed"]}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
