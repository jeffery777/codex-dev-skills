#!/usr/bin/env python3
"""Build the installer's reviewed data-only catalogs; repository Python needs YAML."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import subprocess

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "installer/source-catalogs.json"
REVISIONS = (
    "6b5b0d0bf4e61119a5a87761fc4a6c4d35002e1c",
    "43c650e1196a3a702e2240bd79dd24539fa893a7",
    "f18b202595aea27c9d872c480d2e1b067340b163",
    "e23e18ed0512ece04ca6b6dceba3a6a1cf59b9fd",
    "6cd58e3a776ef705a9cee17ba7e24c6b21181395",
    "73cee30f5aee09c9218505624f1caa433ef72946",
    "ec54012c74a4ab3eb42d5f2152e36138ce9e7c35",
    "6e3301b9ab488924168b24ec35a4beeb9b170c49",
    "58cbe9171ec6bba17f367919812a67582a5526a5",
    "ac3703efa42ad75ecdc52e7e0476dfcde93ac00b",
    "c88514225129afc02ccdc3734402042b0e2a5194",
    "c2da9d0b1f029b5816df34a9a5a3e9cadbc3aa70",
    "b45f044d6bc5d66d8fe7ea422f26c2d2286b740f",
    "9d6c0bdce2f9b4d18f88a97a71110a57796324fa",
    "3a9eef152c07ea4722591aaf3602d5356ce9917b",
    "6dca8dba0524d81a546c7f6dbf4fbe63bd3a66aa",
    "22836ce081a69903580b165583be1db4f4a3f637",
    "2827df9779787752b435fb91f0a46f5cd8f74b69",
    "fc4eaa3e65e3c49b13695602b71d767b042f19be",
    "3398b4cf3d4b17efb246f9655385fdb067a857c6",
    "ae94d548d64bf44bc8d0abd8896ee3c0229105fc",
    "8ac16b5616a185c2a999712cf1b059c0aac13fec",
    "5e1b8e98228968973f5aeaf5a15ab14d98e4e55f",
    "2bbb8af162df9fa9797014e19d60b0d43051e72e",
    "65c846dd961090fa18d672d13b5fef83845fdb0a",
    "0d556adb2c4286ce6d1356fd590f973ccc130763",
    "97dadf9de15b67197af5a034a453d5c6f951d5c6",
    "498bd43a8db7f7925a2e090f8e45f439de7591a6",
    "076f02918b776e19ddd795e4c7e2d9a555ee5aa9",
    "9692b8cb061a182ca3dc705f960f64e005bc8a41",
    "82ae4b9e6dd77be09eb6ca3389b21cdfc5e67f44",
    "61d156bcff3d195331ae0bbc714e201f1c60d106",
    "9a594299e69dc1c9ffeaef377900fb77819a6cfb",
    "7e3e2186838ae7f6cab33c5fef4c8aa0053089a1",
    "2cd8911d423341e338209691149cc668ab17e593",
    "5d838d228a4eb0074171876a7850e31c905b40dd",
    "ca9d3944000e62b4ac1a72ee07cee9e8df614ed0",
    "cde49286d6d8f236c4382f92c344091f0c3b8f5a",
    "521d93f6d330829009c70d1dc2a8341670de1565",
    "67e50b1f61970c4fdc9bc74bbef3d5a725ccbe4e",
    "a721d279a7ebf5e6bb7b27ee17df1c8417876653",
    "6f671f28462662437cd028c0f6c1d5641a00713f",
    "339a7fc27c27a491d8b55b08f30ff8af3c71cf03",
    "63d3cafa67aafd940d62386f02d2775245976f70",
    "a8052491c7137236cccea7db6a213038a7f897df",
    "5e594286b36bd05b3d1017edc14b6812ac79ddea",
    "d73b6b22db9f85d61c0ea26e54fe8b49af9ecf63",
    "c0a3a50268a0bfcc6c945c77eb4f7da1b40b7a87",
    "3602c538e28412a1fcb289d16c78d3e5395b39f0",
    "0b8196b4db972e77bbe338a3ee2981e67200d3e0",
    "b38ee19ed7b5ae802cbf0842cfbb455eec2d663d",
    "1291e6d5d9791e2a6ac551c1fe5784785d803a1e",
    "a0e4dada40ccd7b3d12b3d7c0783dca7d6250820",
    "2e6f073c361afebaedb95286f663dda772bf8434",
)


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def target(source: str) -> str:
    if source == "vendor/engineering-workflow-core.lock.json":
        return "orchestration/core.lock.json"
    for prefix, replacement in (("vendor/engineering-workflow-core/", "orchestration/core/"),
                                ("policies/", "orchestration/policies/"), ("templates/", "")):
        if source.startswith(prefix):
            return replacement + source[len(prefix):]
    return source


def snapshot(revision: str) -> dict:
    raw = git("show", f"{revision}:catalog.yaml")
    catalog = yaml.safe_load(raw)
    tree = {}
    for row in git("ls-tree", "-rz", revision).split(b"\0"):
        if row:
            meta, path = row.split(b"\t", 1)
            mode, kind, oid = meta.decode().split()
            tree[path.decode()] = (mode, kind, oid)
    groups = {}
    for name, group in catalog["groups"].items():
        artifacts = []
        for kind in ("skills", "templates", "agent_profiles"):
            for item in group.get(kind, []):
                source = item["source"]
                directory = kind == "skills"
                paths = sorted(p for p in tree if p.startswith(source + "/")) if directory else [source]
                files = {}
                for path in paths:
                    mode, blob_kind, oid = tree[path]
                    if mode not in ("100644", "100755") or blob_kind != "blob":
                        raise ValueError(f"unsafe source: {path}")
                    relative = path[len(source) + 1:] if directory else ""
                    files[relative] = {"sha256": hashlib.sha256(git("cat-file", "blob", oid)).hexdigest(),
                                       "executable": mode == "100755"}
                artifacts.append({"source": source, "kind": kind,
                                  "relative": pathlib.PurePosixPath(source).name if kind != "templates" else target(source),
                                  "type": "directory" if directory else "file", "files": files})
        groups[name] = {"depends_on": group.get("depends_on", []), "artifacts": artifacts}
    lock_path = "vendor/engineering-workflow-core.lock.json"
    core = json.loads(git("show", f"{revision}:{lock_path}"))["source"] if lock_path in tree else None
    return {"catalog_sha256": hashlib.sha256(raw).hexdigest(), "reviewed_revision": revision,
            "version": catalog["version"], "core": core, "groups": groups}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    catalogs = [snapshot(rev) for rev in REVISIONS]
    digests = [item["catalog_sha256"] for item in catalogs]
    if not catalogs or len(digests) != len(set(digests)):
        raise ValueError("ambiguous or empty reviewed source catalogs")
    content = json.dumps({"schema": 1, "repository": "jeffery777/codex-dev-skills",
                          "catalogs": catalogs}, indent=2) + "\n"
    if args.check:
        if OUTPUT.read_text() != content:
            raise SystemExit("installer catalog data differs from the reviewed Git snapshots")
    else:
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_text(content)


if __name__ == "__main__":
    main()
