from __future__ import annotations

import json

from tests.test_installer_source_integrity import CURRENT_VERSION, REGISTRY, ROOT, CoreTransitionFixture


class InstallerTransitionTests(CoreTransitionFixture):
    def test_same_version_core_snapshot_transition_preserves_profiles_and_directory_inventory(self):
        development = "43c650e1196a3a702e2240bd79dd24539fa893a7"
        old_catalog = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == development)
        prior = self.seed("0.34.0", groups=list(old_catalog["groups"]), snapshot_revision=development)
        old_source = self.case / f"source-{development}"
        split_source = self.fixed_source("f18b202595aea27c9d872c480d2e1b067340b163")
        before = self.snapshot()
        result = self.run_installer("update", "codex-review-workflow", "--source", split_source)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("requires all managed groups", result.stderr)
        self.assertEqual(before, self.snapshot())
        result = self.run_installer("update", "--all", "--source", split_source)
        self.assertEqual(0, result.returncode, result.stderr)
        receipt = json.loads(self.receipt.read_text())
        self.assertEqual("0.34.0", receipt["source"]["version"])
        self.assertEqual("0.1.0", receipt["source"]["core"]["version"])
        self.assertNotEqual(prior["source"]["catalog_sha256"], receipt["source"]["catalog_sha256"])
        self.assertIn("codex-agent-profiles", receipt["groups"])
        core_root = self.home / ".codex/templates/orchestration/core"
        self.assertTrue((core_root / "docs/releases/v0.1.0.md").is_file())
        result = self.run_installer("update", "--all", "--source", old_source)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(prior["source"]["catalog_sha256"], json.loads(self.receipt.read_text())["source"]["catalog_sha256"])
        self.assertFalse((core_root / "docs/releases").exists())
        self.assert_version("0.34.0")
        result = self.run_installer("uninstall", "codex-review-workflow", "--yes")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertFalse((core_root / "docs/releases").exists())
        self.assertTrue((core_root / "contracts/workflow.md").is_file())
        before = self.snapshot()
        result = self.run_installer("uninstall", "--all", "--yes")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("still depend", result.stderr)
        self.assertEqual(before, self.snapshot())
        result = self.run_installer("uninstall", "codex-agent-profiles", "--yes")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertNotIn("codex-agent-profiles", json.loads(self.receipt.read_text())["groups"])
        self.assertTrue((core_root / "contracts/workflow.md").is_file())
        result = self.run_installer("uninstall", "--all", "--yes")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertFalse(core_root.exists())

    def test_formal_thirteen_to_fourteen_and_back_preserves_profiles_and_retires_note(self):
        self.assert_core_transition("0.35.0", "e23e18ed0512ece04ca6b6dceba3a6a1cf59b9fd", 13)

    def test_development_eleven_to_fourteen_and_back_preserves_profiles_and_retires_notes(self):
        self.assert_core_transition("0.34.0", "43c650e1196a3a702e2240bd79dd24539fa893a7", 11)

    def test_formal_fourteen_to_twenty_and_back_preserves_exact_tree_and_profiles(self):
        for version, revision in (("0.35.1", "6cd58e3a776ef705a9cee17ba7e24c6b21181395"),
                                  ("0.35.2", "73cee30f5aee09c9218505624f1caa433ef72946")):
            with self.subTest(version=version):
                # Each transition owns a fresh home and state directory.
                self.setUp()
                self.assert_core_transition(version, revision, 14)

    def test_formal_twenty_to_twenty_three_and_back_preserves_exact_tree(self):
        self.assert_core_transition("0.36.0", "ec54012c74a4ab3eb42d5f2152e36138ce9e7c35", 20)

    def test_formal_twenty_eight_to_thirty_one_and_back_preserves_exact_tree(self):
        self.assert_core_transition("0.38.1", "c88514225129afc02ccdc3734402042b0e2a5194", 28)

    def test_upgrade_repeat_and_downgrade_reconcile_all_files_and_core(self):
        self.seed()
        sibling = self.home / ".agents/skills/unmanaged/notes.txt"
        sibling.parent.mkdir()
        sibling.write_text("preserve")
        for source, version in ((ROOT, CURRENT_VERSION), (ROOT, CURRENT_VERSION), (self.old, "0.33.1")):
            result = self.run_installer("update", "--all", "--source", source)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assert_version(version)
            self.assertEqual("preserve", sibling.read_text())
        self.assertFalse((self.home / ".codex/templates/orchestration/core.lock.json").exists())
        self.assertFalse((self.home / ".codex/templates/orchestration/core").exists())
