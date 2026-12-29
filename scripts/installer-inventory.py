#!/usr/bin/env python3
"""Data-only ownership and payload checks for install.sh (stdlib only)."""
from __future__ import annotations

import os
import stat
import sys


class PayloadError(ValueError):
    def __init__(self, reason: str, path: Path):
        super().__init__(f"{reason}: {path}")
        self.reason = reason


def fail(message: str) -> None:
    raise ValueError(message)


def relative(value: str, empty: bool = False) -> str:
    if (not value and not empty) or (value and (PurePosixPath(value).is_absolute()
            or any(p in (".", "..", "") for p in value.split("/")))) or any(c in value for c in "\t\r\n\0"):
        fail(f"unsafe inventory path: {value!r}")
    return value


def no_links(path: Path) -> None:
    for parent in (path, *path.parents):
        if parent.is_symlink():
            raise PayloadError("symlink inventory path", parent)


def read_file(path: Path) -> bytes:
    no_links(path)
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        raise PayloadError("unsafe or hardlinked inventory file", path)
    if metadata.st_size > 8 * 1024 * 1024:
        raise PayloadError("inventory input exceeds 8 MiB limit", path)
    with path.open("rb") as stream:
        return stream.read(8 * 1024 * 1024 + 1)


def load_json(raw: bytes) -> dict:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                fail(f"duplicate JSON key: {key}")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique)


def manifest(path: Path, expected_type: str) -> dict:
    no_links(path)
    if expected_type == "file":
        paths = [("", path)]
    else:
        if not path.is_dir():
            raise PayloadError("missing managed directory", path)
        paths = []
        actual_dirs = set()
        for base, dirs, files in os.walk(path, followlinks=False):
            for name in dirs:
                child = Path(base) / name
                if child.is_symlink():
                    raise PayloadError("symlink in managed directory", child)
                actual_dirs.add(child.relative_to(path).as_posix())
            paths.extend(((Path(base) / name).relative_to(path).as_posix(), Path(base) / name) for name in files)
        required_dirs = {p.as_posix() for rel, _ in paths for p in PurePosixPath(rel).parents if str(p) != "."}
        if actual_dirs != required_dirs:
            raise PayloadError("unknown empty directory in managed payload", path)
    for candidate in [path, *path.rglob("*")] if expected_type == "directory" else [path]:
        metadata = candidate.lstat()
        if metadata.st_uid != os.getuid() or metadata.st_mode & 0o022:
            raise PayloadError("untrusted owner or writable payload", candidate)
    return {rel: {"sha256": hashlib.sha256(read_file(file)).hexdigest(),
                  "executable": bool(file.lstat().st_mode & 0o111)} for rel, file in sorted(paths)}


def fingerprint(path: Path | str, expected_type: str) -> str:
    if not os.path.lexists(path):
        return "missing"
    # A missing destination needs neither hashing nor traversal imports.
    import hashlib
    from pathlib import Path

    if isinstance(path, str):
        path = Path(path)
    digest = hashlib.sha256()
    entries = [(".", path)]
    if expected_type == "directory":
        for base, dirs, files in os.walk(path, followlinks=False):
            dirs.sort()
            files.sort()
            entries.extend((os.path.relpath(Path(base) / name, path), Path(base) / name)
                           for name in dirs + files)
    for rel, candidate in entries:
        metadata = candidate.lstat()
        digest.update(rel.encode("utf-8", "surrogateescape") + b"\0")
        digest.update(f"{metadata.st_dev}:{metadata.st_ino}:{metadata.st_mode}:{metadata.st_uid}:{metadata.st_size}:{metadata.st_mtime_ns}".encode() + b"\0")
        if stat.S_ISREG(metadata.st_mode):
            digest.update(read_file(candidate))
    return digest.hexdigest()


# Frequent, fixed-arity internal identity requests only need the filesystem
# helpers. Preserve the general CLI (including its argument errors) otherwise.
if (__name__ == "__main__" and len(sys.argv) == 4 and sys.argv[1] == "identity"
        and sys.argv[3] in ("file", "directory") and os.path.isabs(sys.argv[2])
        and os.path.normpath(sys.argv[2]) == sys.argv[2]):
    try:
        print(fingerprint(sys.argv[2], sys.argv[3]))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        raise SystemExit(1)
    raise SystemExit(0)


import argparse
import re
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess

REGISTRY = Path(__file__).resolve().parents[1] / "installer/source-catalogs.json"


def git(source: Path, *args: str) -> bytes:
    # No hooks, shell evaluation, network access, filters, or old source execution.
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    env["GIT_NO_LAZY_FETCH"] = "1"
    return subprocess.check_output(["git", "--no-pager", "--no-optional-locks", "-c", "core.fsmonitor=false",
                                    "-C", str(source), *args], stderr=subprocess.PIPE, env=env)


def load_source(source: Path, catalogs: list[dict]) -> tuple[dict, dict]:
    no_links(source)
    try:
        partial = git(source, "config", "--get-regexp", r"^(extensions\.partialclone|remote\..*\.promisor)$")
    except subprocess.CalledProcessError as exc:
        if exc.returncode != 1:
            raise
    else:
        if partial:
            fail("partial/promisor sources are unsupported; use a complete local checkout")
    origin = git(source, "remote", "get-url", "origin").decode().strip()
    if origin not in ("https://github.com/jeffery777/codex-dev-skills.git", "https://github.com/jeffery777/codex-dev-skills",
                      "git@github.com:jeffery777/codex-dev-skills.git"):
        fail("source origin does not match jeffery777/codex-dev-skills")
    revision = git(source, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    if len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        fail("source HEAD is not an immutable full Git commit")
    catalog_bytes = read_file(source / "catalog.yaml")
    if catalog_bytes != git(source, "show", f"{revision}:catalog.yaml"):
        fail("source catalog differs from fixed Git revision")
    digest = hashlib.sha256(catalog_bytes).hexdigest()
    catalog = next((c for c in catalogs if c["catalog_sha256"] == digest), None)
    if catalog is None:
        fail("unsupported source catalog; review and add its data mapping before installation")
    tree = {}
    for row in git(source, "ls-tree", "-rz", revision).split(b"\0"):
        if row:
            meta, path = row.split(b"\t", 1)
            mode, kind, oid = meta.decode().split()
            tree[path.decode()] = (mode, kind, oid)
    for group in catalog["groups"].values():
        for artifact in group["artifacts"]:
            prefix = relative(artifact["source"])
            expected = artifact["files"]
            # Report only the reviewed prefix. Extra names may contain secrets
            # or control characters, even when a file fails an earlier check.
            try:
                actual = manifest(source / prefix, artifact["type"])
            except PayloadError as error:
                raise ValueError(f"{error.reason}: {prefix}") from None
            except OSError as error:
                raise ValueError(f"cannot read source payload: {prefix} (errno {error.errno})") from None
            if actual != expected:
                message = f"source payload differs from reviewed catalog: {prefix}"
                extra = actual.keys() - expected.keys()
                if extra:
                    message += f" ({len(extra)} extra file" + ("s" if len(extra) != 1 else "")
                    if any(PurePosixPath(name).match("__pycache__/*.pyc") for name in extra):
                        message += ", including __pycache__/*.pyc"
                    message += "). Use --source with a clean checkout of the verified revision."
                fail(message)
            tracked = {p[len(prefix) + 1:]: v for p, v in tree.items() if p.startswith(prefix + "/")} if artifact["type"] == "directory" else {"": tree.get(prefix)}
            if set(tracked) != set(expected):
                fail(f"Git source inventory differs: {prefix}")
            for rel, record in expected.items():
                entry = tracked[rel]
                if entry is None or entry[1] != "blob" or entry[0] != ("100755" if record["executable"] else "100644"):
                    fail(f"unsafe Git payload type or mode: {prefix}/{rel}")
                payload_path = source / prefix / rel if rel else source / prefix
                payload = read_file(payload_path)
                oid = hashlib.sha1(b"blob " + str(len(payload)).encode() + b"\0" + payload).hexdigest()
                if oid != entry[2] or hashlib.sha256(payload).hexdigest() != record["sha256"]:
                    fail(f"Git payload differs from reviewed source: {prefix}/{rel}")
    return catalog, {"repository": "jeffery777/codex-dev-skills", "revision": revision,
                     "version": catalog["version"], "catalog_sha256": digest, "core": catalog["core"]}


def artifacts(catalog: dict, groups: list[str]) -> list[dict]:
    result = {}
    for name in groups:
        if name not in catalog["groups"]:
            fail(f"unsupported group: {name}")
        for item in catalog["groups"][name]["artifacts"]:
            key = item["kind"] + "/" + relative(item["relative"])
            if key in result and result[key] != item:
                fail(f"conflicting inventory: {key}")
            result[key] = item
    return [result[key] for key in sorted(result)]


def transaction_artifacts(items: list[dict]) -> list[dict]:
    """Move the verified complete Core collection as one existing directory unit.

    Receipts keep their per-file format. Directory rename/rollback also retains
    the exact old subdirectory inventory across thirteen/eleven-file transitions.
    """
    prefix = "orchestration/core/"
    core_items = [item for item in items
                  if item["kind"] == "templates" and item["relative"].startswith(prefix)]
    if not core_items:
        return items
    result = [item for item in items if item not in core_items]
    files = {}
    for item in core_items:
        if item["type"] != "file" or set(item["files"]) != {""}:
            fail("unsupported Core collection artifact")
        files[relative(item["relative"][len(prefix):])] = item["files"][""]
    result.append({"kind": "templates", "relative": "orchestration/core",
                   "source": "vendor/engineering-workflow-core", "type": "directory",
                   "files": dict(sorted(files.items()))})
    return sorted(result, key=lambda item: item["kind"] + "/" + item["relative"])


def reviewed_catalogs() -> list[dict]:
    catalogs = load_json(read_file(REGISTRY))["catalogs"]
    digests = [item["catalog_sha256"] for item in catalogs]
    if not catalogs or len(digests) != len(set(digests)):
        fail("ambiguous or empty reviewed source catalogs")
    return catalogs


def expand(catalog: dict, groups: list[str]) -> list[str]:
    selected = set()
    def visit(name: str) -> None:
        if name in selected:
            return
        if name not in catalog["groups"]:
            fail(f"unsupported group: {name}")
        selected.add(name)
        for dependency in catalog["groups"][name]["depends_on"]:
            visit(dependency)
    for name in groups:
        visit(name)
    return sorted(selected)


def check_payload(items: list[dict], roots: dict) -> dict:
    identities = {}
    for item in items:
        target = Path(roots[item["kind"]]) / relative(item["relative"])
        before = fingerprint(target, item["type"])
        if manifest(target, item["type"]) != item["files"]:
            fail(f"custom, missing, or unknown managed content; preserve and inspect: {target}")
        after = fingerprint(target, item["type"])
        if before != after:
            fail(f"managed content changed while verifying: {target}")
        identities[item["kind"] + "/" + item["relative"]] = after
    core = [item for item in items if item["kind"] == "templates" and item["relative"].startswith("orchestration/core/")]
    if core:
        expected = {item["relative"][len("orchestration/core/"):]: item["files"][""] for item in core}
        target = Path(roots["templates"]) / "orchestration/core"
        before = fingerprint(target, "directory")
        if manifest(target, "directory") != expected:
            fail("custom or unknown content in the managed Core collection; preserve and inspect")
        after = fingerprint(target, "directory")
        if before != after:
            fail("managed Core collection changed while verifying")
        identities["templates/orchestration/core"] = after
    return identities


def read_receipt(path: Path, catalogs: list[dict], roots: dict) -> dict | None:
    if not os.path.lexists(path):
        return None
    receipt = load_json(read_file(path))
    if not isinstance(receipt, dict) or set(receipt) != {"schema", "source", "roots", "groups", "artifacts"} or type(receipt.get("schema")) is not int or receipt.get("schema") != 1 or receipt.get("roots") != roots:
        fail("unsupported ownership receipt or changed canonical target roots")
    source = receipt["source"]
    if not isinstance(source, dict) or set(source) != {"repository", "revision", "version", "catalog_sha256", "core"}:
        fail("malformed receipt source identity")
    revision = source["revision"]
    if source["repository"] != "jeffery777/codex-dev-skills" or not isinstance(revision, str) or len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        fail("receipt requires the correct repository and a full immutable revision")
    catalog = next((c for c in catalogs if c["catalog_sha256"] == receipt.get("source", {}).get("catalog_sha256")), None)
    groups = receipt["groups"]
    if not isinstance(groups, list) or any(not isinstance(g, str) or not g for g in groups) or len(set(groups)) != len(groups) or catalog is None or expand(catalog, groups) != sorted(groups):
        fail("receipt groups must be unique and dependency-closed")
    if catalog is None or receipt.get("artifacts") != artifacts(catalog, receipt["groups"]):
        fail("ownership receipt inventory does not match a reviewed source catalog")
    if receipt["source"].get("version") != catalog["version"] or receipt["source"].get("core") != catalog["core"]:
        fail("ownership receipt source identity differs from reviewed catalog")
    return receipt


def profile_receipt_identity(path: Path, prior: dict | None) -> str:
    before = fingerprint(path, "file")
    if before == "missing":
        return before
    expected = {item["relative"]: item["files"][""]["sha256"] for item in prior["artifacts"]
                if item["kind"] == "agent_profiles"} if prior else {}
    records = {}
    for row in read_file(path).decode().splitlines():
        cells = row.split("\t")
        if len(cells) != 2 or cells[0] in records:
            fail("unknown or malformed profile receipt; preserve and inspect")
        records[relative(cells[0])] = cells[1]
    if records != expected:
        fail("profile receipt differs from verified prior inventory; preserve and inspect")
    if fingerprint(path, "file") != before:
        fail("profile receipt changed while verifying")
    return before


def declared_skill(path: Path) -> str:
    """Read a conservative subset of front matter without a YAML dependency."""
    return parse_skill_name(read_file(path), path)


def parse_skill_name(raw: bytes, path: Path) -> str:
    lines = raw.decode("utf-8-sig").replace("\r\n", "\n").split("\n")
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        fail(f"unknown skill front matter: {path}")
    names = []
    fields = set()
    nested = False
    block = None
    for line in lines[1:lines.index("---", 1)]:
        if re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]", line):
            fail(f"unsupported skill metadata character: {path}")
        if block is not None:
            if not line.strip(" "):
                continue
            indent = len(line) - len(line.lstrip(" "))
            if indent:
                if block and indent < block:
                    fail(f"invalid skill description indentation: {path}")
                block = block or indent
                continue
            if not block:
                fail(f"empty skill description block: {path}")
            block = None
        if not line.strip(" ") or line.lstrip(" ").startswith("#"):
            continue
        if line.startswith(" "):
            key, _, value = line.partition(":")
            value = value.strip(" ")
            pattern = (r"  short-description: [A-Za-z0-9 _./,-]+"
                       if key == "  short-description" else r"  [A-Za-z0-9_-]+: [A-Za-z0-9 _.-]+")
            if (not nested or not re.fullmatch(pattern, line)
                    or not value or value == "-" or value.startswith("- ")):
                fail(f"unsupported nested skill metadata: {path}")
            key = "metadata." + key.strip()
        else:
            key, sep, value = line.partition(":")
            if not sep or (value and not value.startswith(" ")) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", key):
                fail(f"unsupported skill metadata: {path}")
            value = value.strip(" ")
            nested = key == "metadata" and not value
            if key == "name":
                match = re.fullmatch(r"""(['"]?)([A-Za-z0-9_.-]+)\1(?: +#.*)?""", value)
                if not match or (not match[1] and match[2] == "-"):
                    fail(f"unknown skill name: {path}")
                names.append(match[2])
            elif key == "description" and re.fullmatch(r"[|>][+-]?(?: +#.*)?", value):
                block = 0
            elif key == "description" and value.startswith('"'):
                decoded, end = json.JSONDecoder().raw_decode(value)
                decoded.encode("utf-8")
                if not re.fullmatch(r"(?: +#.*)?", value[end:]):
                    fail(f"invalid quoted skill description: {path}")
            elif not nested:
                # Restrict quoted values to a complete, unescaped single line.
                if value.startswith(('"', "'")):
                    if not re.fullmatch(r"""(?:"[^"\\]*"|'[^']*')(?: +#.*)?""", value):
                        fail(f"unsupported quoted skill metadata: {path}")
                elif not value or value[0] in "|>[]{},&*!%@?-`" or ": " in value or value.endswith(":"):
                    fail(f"unsupported complex skill metadata: {path}")
        if key in fields:
            fail(f"duplicate skill metadata: {path}")
        fields.add(key)
    if block == 0:
        fail(f"empty skill description block: {path}")
    if len(names) != 1:
        fail(f"missing or duplicate skill name: {path}")
    return names[0]


def skill_roots(target: Path) -> set[Path]:
    home = Path.home().resolve()
    roots = {target, home / ".agents/skills", home / ".codex/skills"}
    if os.environ.get("CODEX_HOME"):
        codex_home = Path(os.environ["CODEX_HOME"])
        if not codex_home.is_absolute() or ".." in codex_home.parts:
            fail("ambiguous CODEX_HOME for skill discovery")
        roots.add(codex_home / "skills")
    starts = {Path.cwd()}
    if target not in (home / ".agents/skills", home / ".codex/skills"):
        start = target.parent.parent if target.parent.name in (".agents", ".codex") else target.parent
        starts.add(start)
    for start in starts:
        for parent in (start, *start.parents):
            roots.add(parent / ".agents/skills")
            if parent == home or os.path.lexists(parent / ".git"):
                break
    return roots


def catalog_skill_names() -> set[str]:
    return {i["relative"].casefold() for c in reviewed_catalogs()
            for g in c["groups"].values() for i in g["artifacts"] if i["kind"] == "skills"}


def sibling_snapshot(root: Path, links: list[Path], names: set[str]) -> str:
    """Identify unrelated aliases without opening anything through a link."""
    def identity(path, kind):
        info = path.lstat()
        if (not kind(info.st_mode) or info.st_uid != os.getuid()
                or (not stat.S_ISLNK(info.st_mode) and info.st_mode & 0o022)
                or (not stat.S_ISDIR(info.st_mode) and info.st_nlink != 1)):
            fail(f"unsafe skill alias inventory: {path}")
        return info.st_dev, info.st_ino, info.st_mode, info.st_uid

    protected = names | catalog_skill_names()
    entries = {}
    for count, child in enumerate(root.iterdir(), 1):
        if count > 10000:
            fail("skill alias inventory exceeds entry limit")
        entries.setdefault(child.name.casefold(), []).append(child.name)
    parents = [identity(path, stat.S_ISDIR) for path in (root.parent.parent, root.parent, root)]
    snapshots = {}
    for link in sorted(links):
        link_id = identity(link, stat.S_ISLNK)
        name = os.readlink(link)
        if (name in snapshots or name == link.name or
                any(not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", key)
                    or key in protected or entries.get(key) != [key] for key in (link.name, name))):
            fail(f"unresolved skill source alias: {link}")
        sibling = root / name
        directory_id = identity(sibling, stat.S_ISDIR)
        skill = sibling / "SKILL.md"
        with os.scandir(sibling) as children:
            only_skill = next(children, None)
            if not only_skill or only_skill.name != "SKILL.md" or next(children, None) is not None:
                fail(f"ambiguous skill alias target: {sibling}")
        file_id = identity(skill, stat.S_ISREG)
        raw = read_file(skill)
        if parse_skill_name(raw, skill) != name:
            fail(f"skill alias target name mismatch: {sibling}")
        snapshots[name] = (link.name, link_id, directory_id, file_id, hashlib.sha256(raw).hexdigest())
    return hashlib.sha256(json.dumps([parents, snapshots], sort_keys=True).encode()).hexdigest()


def check_skill_sources(target: Path, old: list[dict], new: list[dict], *, installer: bool = False) -> str:
    """Only receipt-verified old entries may occupy managed source paths."""
    owned = {target / i["relative"] for i in old if i["kind"] == "skills"}
    names = {i["relative"].casefold() for i in old + new if i["kind"] == "skills"}
    if not names:
        return "none"
    home = Path.home()
    root = home / ".agents/skills"
    links = []
    pending = sorted(skill_roots(target))
    seen = set()
    while pending:
        directory = pending.pop()
        if directory in seen:
            continue
        seen.add(directory)
        no_links(directory)
        try:
            directory.stat()
        except FileNotFoundError:
            continue
        if len(seen) > 4096:
            fail("skill discovery inventory exceeds directory limit")
        for entry in directory.iterdir():
            if entry.is_symlink():
                if not installer or directory != root or home.resolve(strict=True) != home or len(links) >= 64:
                    fail(f"unresolved skill source alias: {entry}")
                links.append(entry)
                continue
            if stat.S_ISDIR(entry.lstat().st_mode):
                if entry in owned:
                    if declared_skill(entry / "SKILL.md") != entry.name:
                        fail(f"managed skill name differs from inventory: {entry}")
                else:
                    pending.append(entry)
            elif entry.name.casefold() == "skill.md" and declared_skill(entry).casefold() in names:
                fail(f"duplicate skill discovery source; preserve and inspect: {entry}")
    return sibling_snapshot(root, links, names) if links else "none"


PLUGIN_LIST_LIMIT = 8 * 1024 * 1024
PLUGIN_FIELDS = {"authPolicy", "enabled", "installed", "installPolicy", "marketplaceName",
                 "marketplaceSource", "name", "pluginId", "source", "version"}
MANIFEST_FIELDS = {"name", "version", "skills", "author", "description", "homepage", "interface",
                   "keywords", "license", "repository", "apps", "hooks", "mcpServers",
                   "bundledContentVariant", "codexSecurity"}


def plugin_roots(item: dict, home: Path) -> tuple[Path, Path]:
    """Only known local marketplace layouts and the CLI-selected installed version."""
    name, market, version = (item.get(k) for k in ("name", "marketplaceName", "version"))
    if (set(item) - PLUGIN_FIELDS or item.get("installed") is not True
            or type(item.get("enabled")) is not bool
            or any(not isinstance(item[k], str) for k in ("authPolicy", "installPolicy") if k in item)
            or not all(isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._+-]{0,199}", x)
                       for x in (name, market, version))
            or item.get("pluginId") != f"{name}@{market}"):
        fail("installed plugin skill inventory unknown")
    source = item.get("source")
    if (not isinstance(source, dict) or set(source) != {"source", "path"}
            or source["source"] != "local" or not isinstance(source["path"], str)):
        fail("unknown plugin source")
    local = Path(source["path"])
    if market == "openai-curated":
        base = home / ".codex/.tmp/plugins"
    elif market == "openai-bundled":
        base = home / ".codex/.tmp/bundled-marketplaces" / market
    elif market == "openai-primary-runtime":
        runtime = local.parents[3].name if len(local.parents) >= 4 else ""
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._+-]{0,199}", runtime):
            fail("invalid plugin runtime")
        base = home / ".cache/codex-runtimes" / runtime / "plugins" / market
    else:
        fail("unsupported plugin marketplace")
    if (source["path"] != str(base / "plugins" / name)
            or ("marketplaceSource" in item or market != "openai-curated")
            and item.get("marketplaceSource") != {"sourceType": "local", "source": str(base)}):
        fail("inconsistent plugin source")
    return local, home / ".codex/plugins/cache" / market / name / version


def plugin_tree(root: Path, home: Path, name: str, protected: set[str], budget: dict) -> tuple[str, dict]:
    """Read only manifests and skill files. Never import or execute plugin code."""
    def checked(path):
        budget["entries"] -= 1
        if budget["entries"] < 0:
            fail("plugin inventory exceeds entry limit")
        info = path.lstat()
        if (info.st_uid != os.getuid() or info.st_mode & 0o022
                or not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode) and info.st_nlink == 1)):
            fail("unsafe plugin inventory entry")
        return info

    def read(path):
        budget["bytes"] -= checked(path).st_size
        if budget["bytes"] < 0:
            fail("plugin inventory exceeds byte limit")
        return read_file(path)

    checked(home)
    current = home
    for component in root.relative_to(home).parts:
        current /= component
        if not stat.S_ISDIR(checked(current).st_mode):
            fail("invalid plugin directory")
    checked(root / ".codex-plugin")
    raw = read(root / ".codex-plugin/plugin.json")
    obj = load_json(raw.decode())
    json.dumps(obj, allow_nan=False)
    if (not isinstance(obj, dict) or set(obj) - MANIFEST_FIELDS or obj.get("name") != name
            or not isinstance(obj.get("version"), str) or not obj["version"].strip()
            or "skills" in obj and obj["skills"] != "./skills/"):
        fail("unsupported plugin manifest")
    declarations = {}
    folders = set()
    has_skills = False
    pending = [root]
    while pending:
        directory = pending.pop()
        with os.scandir(directory) as entries:
            for entry in entries:
                path = Path(entry.path)
                rel = path.relative_to(root).parts
                if len(rel) > 16:
                    fail("plugin inventory exceeds depth limit")
                directory_entry = stat.S_ISDIR(checked(path).st_mode)
                if rel[0].casefold() == "skills":
                    if "skills" not in obj or rel[0] != "skills" or len(rel) == 1 and not directory_entry:
                        fail("unexpected plugin skill root")
                    has_skills = True
                    if len(rel) == 2:
                        if not directory_entry or not re.fullmatch(r"[A-Za-z0-9_.-]+", path.name):
                            fail("unsupported plugin skill folder")
                        folders.add(path.name)
                if path.name.casefold() == "skill.md":
                    if directory_entry or len(rel) != 3 or rel[0] != "skills" or path.name != "SKILL.md":
                        fail("unexpected plugin skill location")
                    data = read(path)
                    skill = parse_skill_name(data, path)
                    if skill.casefold() in protected or rel[1].casefold() in protected:
                        fail("duplicate skill discovery source in plugin")
                    declarations[rel[1]] = hashlib.sha256(data).hexdigest()
                elif directory_entry:
                    pending.append(path)
    if folders != declarations.keys() or has_skills != ("skills" in obj):
        fail("incomplete plugin skill inventory")
    return hashlib.sha256(raw).hexdigest(), declarations


def check_plugins(raw: bytes, *, installer: bool = False) -> str:
    if len(raw) > PLUGIN_LIST_LIMIT:
        fail("oversized plugin list")
    payload = load_json(raw.decode())
    json.dumps(payload, allow_nan=False)
    installed = payload.get("installed") if isinstance(payload, dict) else None
    if (not isinstance(installed, list) or set(payload) - {"installed", "available"}
            or not isinstance(payload.get("available", []), list)):
        fail("unsupported JSON plugin list")
    available_names = set()
    for item in payload.get("available", []):
        if (not isinstance(item, dict) or not isinstance(item.get("name"), str)
                or not item["name"].strip() or item.get("installed", False) is not False):
            fail("unknown or contradictory available plugin entry")
        available_names.add(item["name"].strip().casefold())
    snapshots = {}
    if installed:
        # Runtime plugin attribution and initialization are a separate trust boundary.
        if not installer:
            fail("controlled use requires an empty installed plugin list")
        home = Path.home()
        if (len(installed) > 256 or home.resolve(strict=True) != home
                or os.environ.get("CODEX_HOME", str(home / ".codex")) != str(home / ".codex")):
            fail("unsupported plugin inventory or profile")
        protected = catalog_skill_names()
        budget = {"entries": 16384, "bytes": 32 * 1024 * 1024}
        for item in installed:
            if not isinstance(item, dict):
                fail("unknown installed plugin entry")
            if item.get("name") == "codex-dev-skills":
                fail("codex-dev-skills plugin is installed; preserve both sources and inspect")
            source, cache = plugin_roots(item, home)
            name = item["name"].casefold()
            if name in snapshots or name == "codex-dev-skills" or name in available_names:
                fail("duplicate or ambiguous plugin identity")
            manifest_id, available = plugin_tree(source, home, item["name"], protected, budget)
            active_id, active = plugin_tree(cache, home, item["name"], protected, budget)
            if manifest_id != active_id or not active.items() <= available.items():
                fail("plugin source and installed cache disagree")
            snapshots[name] = (item, manifest_id, available, active)
    return hashlib.sha256(json.dumps(snapshots, sort_keys=True, allow_nan=False).encode()).hexdigest()


def plan(args: argparse.Namespace) -> dict:
    catalogs = reviewed_catalogs()
    roots = dict(zip(("skills", "templates", "agent_profiles"), [str(Path(p).resolve()) for p in args.roots]))
    catalog, identity = load_source(Path(args.source), catalogs)
    receipt_before = fingerprint(Path(args.receipt), "file")
    prior = read_receipt(Path(args.receipt), catalogs, roots)
    receipt_after = fingerprint(Path(args.receipt), "file")
    if receipt_before != receipt_after:
        fail("ownership receipt changed during planning")
    if prior is None and args.previous_source:
        fail("legacy receipts have no verifiable target-root binding; migration is unsupported without independent ownership evidence")
    elif args.previous_source:
        fail("--previous-source is only for a legacy install without an inventory receipt")
    old_items = prior["artifacts"] if prior else []
    identities = check_payload(old_items, roots)
    requested = args.groups.split()
    old_groups = prior["groups"] if prior else []
    if args.action == "uninstall":
        if not prior:
            fail("uninstall requires a verified ownership receipt")
        remaining = sorted(set(old_groups) - set(requested))
        old_catalog = next(c for c in catalogs if c["catalog_sha256"] == prior["source"]["catalog_sha256"])
        if expand(old_catalog, remaining) != remaining:
            fail("remaining managed groups depend on a selected uninstall group")
        groups = remaining
        new_items = artifacts(old_catalog, groups)
        identity = prior["source"]
    else:
        if args.action == "install" and prior and prior["source"]["catalog_sha256"] != identity["catalog_sha256"]:
            fail("use update to replace an existing managed version")
        if prior and prior["source"]["catalog_sha256"] != identity["catalog_sha256"] and args.selection != "--all" and not set(old_groups).issubset(requested):
            fail("cross-version replacement requires all managed groups; review and select --all explicitly")
        groups = expand(catalog, sorted(set(requested) | set(old_groups)))
        new_items = artifacts(catalog, groups)
    old_transactions = transaction_artifacts(old_items)
    new_transactions = transaction_artifacts(new_items)
    old_keys = {(item["kind"], item["relative"]) for item in old_transactions}
    new_keys = {(item["kind"], item["relative"]) for item in new_transactions}
    for item in new_transactions:
        target = Path(roots[item["kind"]]) / relative(item["relative"])
        if (item["kind"], item["relative"]) not in old_keys and os.path.lexists(target):
            fail(f"unmanaged existing content; no implicit adoption or overwrite: {target}")
        if (item["kind"], item["relative"]) not in old_keys:
            identities[item["kind"] + "/" + item["relative"]] = "missing"
    retired = [item for item in old_transactions if (item["kind"], item["relative"]) not in new_keys]
    check_sources = any(i["kind"] == "skills" for i in
                        (retired if args.action == "uninstall" else new_items + retired))
    aliases = check_skill_sources(Path(roots["skills"]), old_items, new_items, installer=True) if check_sources else "none"
    old_by_key = {(item["kind"], item["relative"]): item for item in old_transactions}
    puts = [] if args.action == "uninstall" else [item for item in new_transactions
            if old_by_key.get((item["kind"], item["relative"])) != item]
    receipt = {"schema": 1, "source": identity, "roots": roots, "groups": groups, "artifacts": new_items}
    profile_digest = hashlib.sha256(roots["agent_profiles"].encode()).hexdigest()
    profile_receipt = str(Path(args.receipt).parent / f"agent-profile-{profile_digest}.tsv")
    receipt_identities = {args.receipt: receipt_after, args.history: fingerprint(Path(args.history), "file")}
    if any(item["kind"] == "agent_profiles" for item in new_items + retired):
        receipt_identities[profile_receipt] = profile_receipt_identity(Path(profile_receipt), prior)
    return {"receipt": receipt, "check_sources": check_sources, "aliases": aliases,
            "prior_skills": [{"kind": "skills", "relative": i["relative"]} for i in old_items if i["kind"] == "skills"],
            "puts": puts, "retired": retired, "identities": identities, "source": str(Path(args.source).resolve()),
            "receipt_identities": receipt_identities, "action": args.action, "requested": requested}


def verify_sources(data: dict, old: list[dict], new: list[dict]) -> None:
    root = Path(data["receipt"]["roots"]["skills"])
    if check_skill_sources(root, old, new, installer=True) != data["aliases"]:
        fail("skill alias inventory changed during transaction")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    for name in ("source", "receipt", "history", "target-mode", "action", "groups", "selection"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--previous-source", default="")
    p.add_argument("--roots", nargs=3, required=True)
    sub.add_parser("plugins")
    sub.add_parser("emit")
    sub.add_parser("receipt")
    sub.add_parser("verify")
    sub.add_parser("verify-staged")
    p = sub.add_parser("identity")
    p.add_argument("path")
    p.add_argument("type")
    args = parser.parse_args()
    if args.command == "plugins":
        try:
            print(check_plugins(sys.stdin.buffer.read(PLUGIN_LIST_LIMIT + 1), installer=True))
        except (OSError, UnicodeError, json.JSONDecodeError, RecursionError):
            fail("unreadable plugin inventory")
        return
    if args.command == "plan":
        print(json.dumps(plan(args), sort_keys=True))
        return
    if args.command == "identity":
        print(fingerprint(Path(args.path), args.type))
        return
    if args.command == "verify-staged":
        data = load_json(sys.stdin.buffer.readline())
        if data["check_sources"]:
            verify_sources(data, data["prior_skills"], data["receipt"]["artifacts"])
        expected = {item["kind"] + "/" + item["relative"]: item for item in data["puts"]}
        seen = set()
        for line in sys.stdin:
            kind, rel, path = line.rstrip("\n").split("\t")
            key = kind + "/" + relative(rel)
            if key in seen or key not in expected:
                fail("unexpected staged payload inventory")
            item = expected[key]
            if manifest(Path(path), item["type"]) != item["files"]:
                fail(f"staged payload differs from fixed source: {key}")
            if kind == "skills" and declared_skill(Path(path) / "SKILL.md") != rel:
                fail(f"staged skill name differs from inventory: {rel}")
            seen.add(key)
        if seen != set(expected):
            fail("incomplete staged payload inventory")
        return
    data = json.load(sys.stdin)
    receipt = data["receipt"]
    if args.command == "receipt":
        print(json.dumps(receipt, sort_keys=True))
    elif args.command == "emit":
        for operation, items in (("put", data["puts"]), ("retire", data["retired"])):
            for item in items:
                key = item["kind"] + "/" + relative(item["relative"])
                print("\t".join((operation, item["kind"], relative(item["relative"]), item["type"], relative(item["source"]), data["identities"][key])))
    elif args.command == "verify":
        check_payload(receipt["artifacts"], receipt["roots"])
        if data["check_sources"]:
            verify_sources(data, receipt["artifacts"], data["retired"])
        for item in data["retired"]:
            path = Path(receipt["roots"][item["kind"]]) / item["relative"]
            if os.path.lexists(path):
                fail(f"retired payload remains; incomplete version replacement: {path}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        raise SystemExit(1)
