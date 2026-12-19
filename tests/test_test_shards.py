from __future__ import annotations

import functools
import importlib.util
import io
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import yaml


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "test-shards.py"
MANIFEST = ROOT / "tests" / "test-shards.yaml"


def load_subject():
    spec = importlib.util.spec_from_file_location("test_shards_subject", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load test-shards.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


subject = load_subject()


class TestShardManifestTests(unittest.TestCase):
    def write_fixture(
        self,
        root: pathlib.Path,
        *,
        shards: list[dict[str, object]] | None = None,
        extra: dict[str, object] | None = None,
    ) -> pathlib.Path:
        tests_dir = root / "tests"
        tests_dir.mkdir()
        (tests_dir / "test_alpha.py").write_text(
            "import unittest\n\nclass Alpha(unittest.TestCase):\n    def test_ok(self): pass\n",
            encoding="utf-8",
        )
        (tests_dir / "test_beta.py").write_text(
            "import unittest\n\nclass Beta(unittest.TestCase):\n    def test_ok(self): pass\n",
            encoding="utf-8",
        )
        document: dict[str, object] = {
            "schema_version": 2,
            "test_root": "tests",
            "test_pattern": "test_*.py",
            "shards": shards
            if shards is not None
            else [
                {"id": "alpha", "selectors": ["tests.test_alpha"]},
                {"id": "beta", "selectors": ["tests.test_beta"]},
            ],
        }
        if extra:
            document.update(extra)
        manifest = tests_dir / "test-shards.yaml"
        manifest.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
        return manifest

    def test_repository_manifest_is_an_exact_stable_partition(self) -> None:
        manifest = subject.load_manifest(MANIFEST, ROOT)

        self.assertEqual(tuple(sorted(manifest.shard_ids)), manifest.shard_ids)
        self.assertEqual(("w00-bridge", *(f"w{i:02}" for i in range(1, 9))), manifest.shard_ids)
        self.assertEqual(("tests.test_pr_text_native_bridge",), manifest.shards["w00-bridge"])
        self.assertIn("tests.test_test_shards", manifest.shards["w02"])
        assigned = [s for group in manifest.shards.values() for s in group]
        discovered = {f"tests.{path.stem}" for path in (ROOT / "tests").glob("test_*.py")}
        self.assertEqual(len(assigned), len(set(assigned)))
        self.assertEqual(
            discovered - set(subject.SPLIT_CLASSES), {s for s in assigned if s.count(".") == 1}
        )
        self.assertEqual(discovered, {".".join(s.split(".")[:2]) for s in assigned})

    def test_duplicate_unassigned_and_nonexistent_modules_fail_closed(self) -> None:
        cases = (
            (
                [
                    {"id": "alpha", "selectors": ["tests.test_alpha"]},
                    {
                        "id": "beta",
                        "selectors": ["tests.test_alpha", "tests.test_beta"],
                    },
                ],
                "duplicate selector",
            ),
            ([{"id": "alpha", "selectors": ["tests.test_alpha"]}], "unassigned"),
            (
                [
                    {
                        "id": "alpha",
                        "selectors": ["tests.test_alpha", "tests.test_missing"],
                    },
                    {"id": "beta", "selectors": ["tests.test_beta"]},
                ],
                "not_discovered",
            ),
        )
        for shards, message in cases:
            with self.subTest(message=message), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                manifest = self.write_fixture(root, shards=shards)
                with self.assertRaisesRegex(subject.ManifestError, message):
                    subject.load_manifest(manifest, root)

    def test_schema_order_and_empty_shards_fail_closed(self) -> None:
        cases = (
            (
                [
                    {"id": "beta", "selectors": ["tests.test_beta"]},
                    {"id": "alpha", "selectors": ["tests.test_alpha"]},
                ],
                None,
                "shard ids must be lexically sorted",
            ),
            (
                [{"id": "alpha$(echo bad)", "selectors": ["tests.test_alpha", "tests.test_beta"]}],
                None,
                "invalid shard id",
            ),
            (None, {"schema_version": 1}, "schema_version"),
            ([{"id": "alpha", "selectors": []}], None, "must contain selectors"),
            (None, {"unexpected": True}, "manifest keys differ"),
        )
        for shards, extra, message in cases:
            with self.subTest(message=message), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                manifest = self.write_fixture(root, shards=shards, extra=extra)
                with self.assertRaisesRegex(subject.ManifestError, message):
                    subject.load_manifest(manifest, root)

    def test_symlinked_test_entry_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            manifest = self.write_fixture(root)
            (root / "tests" / "test_link.py").symlink_to("test_alpha.py")
            with self.assertRaisesRegex(subject.ManifestError, "regular file"):
                subject.load_manifest(manifest, root)

    def test_nested_test_entry_requires_an_explicit_contract_update(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            manifest = self.write_fixture(root)
            nested = root / "tests" / "nested"
            nested.mkdir()
            (nested / "test_nested.py").write_text("", encoding="utf-8")
            with self.assertRaisesRegex(subject.ManifestError, "nested test modules"):
                subject.load_manifest(manifest, root)

    def test_runner_uses_current_interpreter_and_explicit_modules(self) -> None:
        manifest = subject.ShardManifest(
            shards={"alpha": ("tests.test_alpha", "tests.test_beta")}
        )
        completed = subprocess.CompletedProcess([], 0)
        with mock.patch.object(subject.subprocess, "run", return_value=completed) as run:
            result = subject.run_shard(manifest, "alpha", ROOT)

        self.assertEqual(0, result)
        run.assert_called_once_with(
            [
                sys.executable,
                "-m",
                "unittest",
                "-v",
                "--durations",
                "10",
                "tests.test_alpha",
                "tests.test_beta",
            ],
            cwd=ROOT,
            check=False,
        )

    def test_installer_modules_have_complete_separate_owners(self) -> None:
        from tests import test_installer_fault_boundaries, test_installer_source_integrity

        def ids(suite):
            for item in suite:
                if isinstance(item, unittest.TestSuite):
                    yield from ids(item)
                else:
                    yield item.id()

        manifest = subject.load_manifest(MANIFEST, ROOT)
        loader = unittest.TestLoader()
        for module, owners in (
            (test_installer_fault_boundaries, 6),
            (test_installer_source_integrity, 8),
        ):
            with self.subTest(module=module.__name__):
                self.assertFalse({"load_tests", "setUpModule", "tearDownModule"} & vars(module).keys())
                discovered = list(ids(loader.loadTestsFromModule(module)))
                blocks = [
                    [s for s in group if s.startswith(module.__name__ + ".")]
                    for group in manifest.shards.values()
                ]
                self.assertEqual(owners, sum(bool(block) for block in blocks))
                self.assertCountEqual(discovered, [s for block in blocks for s in block])
                for block in blocks:
                    self.assertEqual(block, [s for s in discovered if s in block])
                    self.assertEqual(block, list(ids(loader.loadTestsFromNames(block))))
        self.assertEqual([], loader.errors)

    def test_duplicate_missing_unknown_or_reordered_cases_fail_closed(self) -> None:
        module = "tests.test_installer_fault_boundaries"
        first = module + ".InstallerFaultBoundaryTests.test_a"
        last = module + ".InstallerFaultBoundaryTests.test_b"
        source = (
            "raise AssertionError('planning must not import this module')\n"
            "class InstallerFaultBoundaryTests:\n"
            "    def test_a(self): pass\n"
            "    def test_b(self): pass\n"
        )
        for selectors, message in (
            ([first, first, last], "duplicate selector"),
            ([first], "unassigned"),
            ([first, last, last + "_missing"], "not_discovered"),
            ([module, first, last], "not_discovered"),
            ([last, first], "contiguous and sorted"),
            ([first, "tests.test_beta", last], "contiguous and sorted"),
            (["tests.test_alpha.Alpha.test_ok", first, last], "not_discovered"),
            ([first, last + "; exit 0"], "invalid test selector"),
            ([first, "-k"], "invalid test selector"),
            ([first, None], "invalid test selector"),
        ):
            with self.subTest(selectors=selectors), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                group = ["tests.test_alpha", *selectors]
                if "tests.test_beta" not in group:
                    group.append("tests.test_beta")
                manifest = self.write_fixture(root, shards=[{"id": "one", "selectors": group}])
                (root / "tests/test_installer_fault_boundaries.py").write_text(source)
                with self.assertRaisesRegex(subject.ManifestError, message):
                    subject.load_manifest(manifest, root)

    def test_split_source_drift_fails_without_importing_tests(self) -> None:
        case = "tests.test_installer_fault_boundaries.InstallerFaultBoundaryTests.test_a"
        source = (
            "raise AssertionError('planning must not import this module')\n"
            "class InstallerFaultBoundaryTests:\n"
            "    def test_a(self): pass\n"
        )
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            group = ["tests.test_alpha", case, "tests.test_beta"]
            manifest = self.write_fixture(root, shards=[{"id": "one", "selectors": group}])
            path = root / "tests/test_installer_fault_boundaries.py"
            path.write_text(source)
            subject.load_manifest(manifest, root)
            for change, message in (
                (source + "    def test_new(self): pass\n", "unassigned"),
                (source + "    async def test_async(self): pass\n", "unsupported split test"),
                (source.replace("test_a", "test_renamed"), "not_discovered"),
                (source + "    def test_a(self): pass\n", "duplicate test declaration"),
                (source + "def load_tests(*args): pass\n", "unsupported module hook"),
                (source + "def setUpModule(): pass\n", "unsupported module hook"),
                (source + "class New:\n    def test_new(self): pass\n", "unsupported split test"),
            ):
                with self.subTest(change=change):
                    path.write_text(change)
                    with self.assertRaisesRegex(subject.ManifestError, message):
                        subject.load_manifest(manifest, root)

    def test_runner_preserves_class_and_case_fixtures_in_separate_processes(self) -> None:
        prefix = "tests.test_installer_fault_boundaries.InstallerFaultBoundaryTests.test_"
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            manifest = self.write_fixture(
                root,
                shards=[
                    {"id": "one", "selectors": ["tests.test_alpha", prefix + "a", prefix + "b"]},
                    {"id": "two", "selectors": [prefix + "c", "tests.test_beta"]},
                ],
            )
            (root / "tests/__init__.py").touch()
            (root / "tests/test_installer_fault_boundaries.py").write_text(
                """import unittest
def record(value):
    with open("events", "a") as stream:
        stream.write(value)
class InstallerFaultBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): record("[")
    @classmethod
    def tearDownClass(cls): record("]")
    def setUp(self): record("(")
    def tearDown(self): record(")")
    def test_a(self): record("a")
    def test_b(self): record("b")
    def test_c(self): record("c")
"""
            )
            checked = subject.load_manifest(manifest, root)
            run = functools.partial(subprocess.run, capture_output=True)
            with mock.patch.object(subject.subprocess, "run", wraps=run) as runner:
                self.assertEqual(0, subject.run_all(checked, root))
            self.assertEqual(2, runner.call_count)
            self.assertEqual("[(a)(b)][(c)]", (root / "events").read_text())

    def test_runner_preserves_nonzero_subprocess_exit(self) -> None:
        manifest = subject.ShardManifest(shards={"alpha": ("tests.test_alpha",)})
        for code in (1, 2, -15):
            with self.subTest(code=code), mock.patch.object(
                subject.subprocess,
                "run",
                return_value=subprocess.CompletedProcess([], code),
            ):
                self.assertEqual(code, subject.run_shard(manifest, "alpha", ROOT))

    def test_runner_rejects_unknown_shard_without_starting_subprocess(self) -> None:
        manifest = subject.ShardManifest(shards={"alpha": ("tests.test_alpha",)})
        with mock.patch.object(subject.subprocess, "run") as run:
            with self.assertRaisesRegex(subject.ManifestError, "unknown shard"):
                subject.run_shard(manifest, "missing", ROOT)
        run.assert_not_called()

    def test_run_all_runs_every_shard_in_manifest_order_after_failure(self) -> None:
        manifest = subject.ShardManifest(
            shards={"alpha": ("tests.test_alpha",), "beta": ("tests.test_beta",)}
        )
        with (
            mock.patch.object(subject, "run_shard", side_effect=(1, 0)) as run,
            mock.patch.object(subject.sys, "stderr", new_callable=io.StringIO) as stderr,
        ):
            result = subject.run_all(manifest, ROOT)

        self.assertEqual(1, result)
        self.assertEqual("[FAIL] Failed shards: alpha\n", stderr.getvalue())
        self.assertEqual(
            [mock.call(manifest, "alpha", ROOT), mock.call(manifest, "beta", ROOT)],
            run.call_args_list,
        )

    def test_run_all_returns_zero_when_every_shard_succeeds(self) -> None:
        manifest = subject.ShardManifest(
            shards={"alpha": ("tests.test_alpha",), "beta": ("tests.test_beta",)}
        )
        with mock.patch.object(subject, "run_shard", side_effect=(0, 0)) as run:
            result = subject.run_all(manifest, ROOT)

        self.assertEqual(0, result)
        self.assertEqual(2, run.call_count)


if __name__ == "__main__":
    unittest.main()
