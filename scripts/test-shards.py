#!/usr/bin/env python3
"""Validate and execute the repository's stable unittest shard manifest."""

from __future__ import annotations

import argparse
import ast
import itertools
import json
import pathlib
import re
import subprocess
import sys
from dataclasses import dataclass
from typing import Any

import yaml


ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "tests" / "test-shards.yaml"
SHARD_ID_RE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
MODULE_RE = re.compile(r"tests\.test_[a-z0-9_]+\Z")
SELECTOR_RE = re.compile(
    r"tests\.test_[a-z0-9_]+(?:\.[A-Za-z_][A-Za-z0-9_]*\.test_[A-Za-z0-9_]+)?\Z"
)
# These two classes use per-case workspaces and a private historical clone per class.
SPLIT_CLASSES = {
    "tests.test_installer_fault_boundaries": "InstallerFaultBoundaryTests",
    "tests.test_installer_source_integrity": "SourceIntegrityInstallerTests",
}
TOP_LEVEL_KEYS = {"schema_version", "test_root", "test_pattern", "shards"}
SHARD_KEYS = {"id", "selectors"}


class ManifestError(ValueError):
    """Raised when the shard manifest is not an exact inventory partition."""


class UniqueKeyLoader(yaml.SafeLoader):
    pass


def _construct_unique_mapping(
    loader: UniqueKeyLoader, node: yaml.nodes.MappingNode, deep: bool = False
) -> dict[Any, Any]:
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str):
            raise ManifestError("YAML keys must be strings")
        if key in mapping:
            raise ManifestError(f"duplicate YAML key: {key}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_unique_mapping
)


@dataclass(frozen=True)
class ShardManifest:
    shards: dict[str, tuple[str, ...]]

    @property
    def shard_ids(self) -> tuple[str, ...]:
        return tuple(self.shards)


def _require_exact_keys(value: dict[str, Any], expected: set[str], label: str) -> None:
    actual = set(value)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ManifestError(f"{label} keys differ; missing={missing}, extra={extra}")


def _module_name(selector: str) -> str:
    return ".".join(selector.split(".")[:2])


def _declared_cases(path: pathlib.Path, module: str) -> set[str]:
    """Keep matrix planning import-free. The unit guard also checks unittest discovery."""
    try:
        tree = ast.parse(path.read_bytes(), filename=str(path))
    except (OSError, SyntaxError, ValueError) as exc:
        raise ManifestError(f"cannot inspect split module {module}: {exc}") from exc
    cases: set[str] = set()
    for node in tree.body:
        if getattr(node, "name", None) in {"load_tests", "setUpModule", "tearDownModule"}:
            raise ManifestError(f"unsupported module hook in split module: {module}")
        if not isinstance(node, ast.ClassDef):
            continue
        for method in node.body:
            if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if not method.name.startswith("test"):
                continue
            case = f"{module}.{node.name}.{method.name}"
            if (
                node.name != SPLIT_CLASSES[module]
                or isinstance(method, ast.AsyncFunctionDef)
                or not SELECTOR_RE.fullmatch(case)
            ):
                raise ManifestError(f"unsupported split test: {case}")
            if case in cases:
                raise ManifestError(f"duplicate test declaration: {case}")
            cases.add(case)
    if not cases:
        raise ManifestError(f"no test cases in split module: {module}")
    return cases


def _discover_selectors(repo_root: pathlib.Path) -> set[str]:
    test_root = repo_root / "tests"
    if not test_root.is_dir() or test_root.is_symlink():
        raise ManifestError("test root must be a regular directory: tests")
    selectors: set[str] = set()
    for path in test_root.rglob("test_*.py"):
        if path.is_symlink() or not path.is_file():
            raise ManifestError(f"discovered test entry must be a regular file: {path}")
        if path.parent != test_root:
            raise ManifestError(
                f"nested test modules require an explicit manifest-contract update: {path}"
            )
        module = f"tests.{path.stem}"
        if not MODULE_RE.fullmatch(module):
            raise ManifestError(f"invalid test module path: {path}")
        if module in SPLIT_CLASSES:
            selectors.update(_declared_cases(path, module))
        else:
            selectors.add(module)
    if not selectors:
        raise ManifestError("no repository test modules were discovered")
    return selectors


def load_manifest(
    manifest_path: pathlib.Path = DEFAULT_MANIFEST,
    repo_root: pathlib.Path = ROOT,
) -> ShardManifest:
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ManifestError(f"manifest must be a regular file: {manifest_path}")
    try:
        document = yaml.load(
            manifest_path.read_text(encoding="utf-8"), Loader=UniqueKeyLoader
        )
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ManifestError(f"cannot read shard manifest: {exc}") from exc
    if not isinstance(document, dict):
        raise ManifestError("manifest root must be a mapping")
    _require_exact_keys(document, TOP_LEVEL_KEYS, "manifest")
    if type(document["schema_version"]) is not int or document["schema_version"] != 2:
        raise ManifestError("schema_version must be integer 2")
    if document["test_root"] != "tests":
        raise ManifestError("test_root must be exactly 'tests'")
    if document["test_pattern"] != "test_*.py":
        raise ManifestError("test_pattern must be exactly 'test_*.py'")
    raw_shards = document["shards"]
    if not isinstance(raw_shards, list) or not raw_shards:
        raise ManifestError("shards must be a non-empty list")

    shards: dict[str, tuple[str, ...]] = {}
    owners: dict[str, str] = {}
    for index, raw_shard in enumerate(raw_shards):
        if not isinstance(raw_shard, dict):
            raise ManifestError(f"shard {index} must be a mapping")
        _require_exact_keys(raw_shard, SHARD_KEYS, f"shard {index}")
        shard_id = raw_shard["id"]
        selectors = raw_shard["selectors"]
        if not isinstance(shard_id, str) or not SHARD_ID_RE.fullmatch(shard_id):
            raise ManifestError(f"invalid shard id: {shard_id!r}")
        if shard_id in shards:
            raise ManifestError(f"duplicate shard id: {shard_id}")
        if not isinstance(selectors, list) or not selectors:
            raise ManifestError(f"shard {shard_id} must contain selectors")
        for selector in selectors:
            if not isinstance(selector, str) or not SELECTOR_RE.fullmatch(selector):
                raise ManifestError(f"invalid test selector in {shard_id}: {selector!r}")
            if selector in owners:
                raise ManifestError(
                    f"duplicate selector {selector}: {owners[selector]} and {shard_id}"
                )
            owners[selector] = shard_id
        # Each class must run as a single block in native unittest method order.
        seen: set[str] = set()
        for module, group in itertools.groupby(selectors, _module_name):
            block = list(group)
            if module in seen or block != sorted(block):
                raise ManifestError(f"{module} must be contiguous and sorted in {shard_id}")
            seen.add(module)
        shards[shard_id] = tuple(selectors)

    if list(shards) != sorted(shards):
        raise ManifestError("shard ids must be lexically sorted")
    discovered = _discover_selectors(repo_root)
    assigned = set(owners)
    if assigned != discovered:
        raise ManifestError(
            "test inventory differs; "
            f"unassigned={sorted(discovered - assigned)}, "
            f"not_discovered={sorted(assigned - discovered)}"
        )
    return ShardManifest(shards=shards)


def run_shard(manifest: ShardManifest, shard_id: str, repo_root: pathlib.Path) -> int:
    selectors = manifest.shards.get(shard_id)
    if selectors is None:
        raise ManifestError(f"unknown shard: {shard_id}")
    print(f"[INFO] Running shard {shard_id} ({len(selectors)} selectors)", flush=True)
    return subprocess.run(
        [sys.executable, "-m", "unittest", "-v", "--durations", "10", *selectors],
        cwd=repo_root,
        check=False
    ).returncode


def run_all(manifest: ShardManifest, repo_root: pathlib.Path) -> int:
    """Run every shard in manifest order and report all failures."""
    failed: list[str] = []
    for shard_id in manifest.shard_ids:
        if run_shard(manifest, shard_id, repo_root) != 0:
            failed.append(shard_id)
    if failed:
        print(f"[FAIL] Failed shards: {', '.join(failed)}", file=sys.stderr)
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=pathlib.Path, default=DEFAULT_MANIFEST)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("validate", help="validate exact shard inventory")
    list_parser = subparsers.add_parser("list", help="list shard identifiers")
    list_parser.add_argument("--format", choices=("plain", "json"), default="plain")
    run_parser = subparsers.add_parser("run", help="run one validated shard")
    run_parser.add_argument("shard")
    subparsers.add_parser("run-all", help="run every validated shard sequentially")
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        manifest = load_manifest(arguments.manifest, ROOT)
        if arguments.command == "validate":
            modules = {_module_name(s) for group in manifest.shards.values() for s in group}
            print(
                f"Validated {len(manifest.shards)} shards and {len(modules)} test modules."
            )
            return 0
        if arguments.command == "list":
            if arguments.format == "json":
                print(json.dumps(manifest.shard_ids, separators=(",", ":")))
            else:
                print("\n".join(manifest.shard_ids))
            return 0
        if arguments.command == "run":
            return run_shard(manifest, arguments.shard, ROOT)
        return run_all(manifest, ROOT)
    except ManifestError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
