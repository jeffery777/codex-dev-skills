from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
OLD = "6b5b0d0bf4e61119a5a87761fc4a6c4d35002e1c"
REGISTRY = json.loads((ROOT / "installer/source-catalogs.json").read_text())
CURRENT_CATALOG_DIGEST = hashlib.sha256((ROOT / "catalog.yaml").read_bytes()).hexdigest()
CURRENT_CATALOGS = [c for c in REGISTRY["catalogs"] if c["catalog_sha256"] == CURRENT_CATALOG_DIGEST]
if len(CURRENT_CATALOGS) != 1:
    raise AssertionError("fixture requires one reviewed current catalog")
CURRENT_VERSION = CURRENT_CATALOGS[0]["version"]
spec = importlib.util.spec_from_file_location("installer_inventory", ROOT / "scripts/installer-inventory.py")
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)


def empty_plugin_cli(root):
    cli = Path(root) / "fixture-plugin-list"
    cli.write_text("""#!/bin/sh
[ "$*" = "plugin list --json" ] || exit 91
echo '{"installed":[]}'
""")
    cli.chmod(0o700)
    return str(cli)


class InstallerFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = tempfile.TemporaryDirectory(prefix="installer-integrity-")
        cls.root = Path(cls.workspace.name).resolve()
        cls.old = cls.root / "old-source"
        for command in (["git", "clone", "--quiet", "--no-hardlinks", "--no-checkout", str(ROOT), str(cls.old)],
                        ["git", "-C", str(cls.old), "remote", "set-url", "origin", "https://github.com/jeffery777/codex-dev-skills.git"],
                        ["git", "-C", str(cls.old), "checkout", "--quiet", "--detach", OLD]):
            subprocess.run(command, check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.workspace.cleanup()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=self.root)
        self.addCleanup(self.temporary.cleanup)
        self.case = Path(self.temporary.name)
        self.home = self.case / "home"
        self.home.mkdir(mode=0o700)
        (self.home / ".codex").mkdir(mode=0o700)
        self.state = self.case / "state/codex-dev-skills"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("CODEX_", "GIT_"))}
        self.env.update(HOME=str(self.home), XDG_STATE_HOME=str(self.case / "state"),
                        CODEX_HOME=str(self.home / ".codex"), CODEX_CLI=empty_plugin_cli(self.case), PYTHONDONTWRITEBYTECODE="1")
        self.roots = {"skills": str(self.home / ".agents/skills"), "templates": str(self.home / ".codex/templates"),
                      "agent_profiles": str(self.home / ".codex/agents")}
        digest = hashlib.sha256("\0".join(self.roots.values()).encode()).hexdigest()
        self.receipt = self.state / f"managed-{digest}.json"

    def run_installer(self, *args, overrides=None):
        result = subprocess.run(["bash", str(ROOT / "install.sh"), *map(str, args)], cwd=ROOT,
                                env={**self.env, **(overrides or {})}, text=True, capture_output=True)
        return result

    def fixed_source(self, revision):
        self.assertIn(revision, [c["reviewed_revision"] for c in REGISTRY["catalogs"]])
        source = self.case / f"source-{revision}"
        for command in (["git", "clone", "--quiet", "--no-hardlinks", "--no-checkout", str(ROOT), str(source)],
                        ["git", "-C", str(source), "remote", "set-url", "origin", "https://github.com/jeffery777/codex-dev-skills.git"],
                        ["git", "-C", str(source), "checkout", "--quiet", "--detach", revision]):
            subprocess.run(command, check=True, capture_output=True)
        return source

    def seed(self, version="0.33.1", groups=None, legacy=False, snapshot_revision=None):
        digest = hashlib.sha256("\0".join(self.roots.values()).encode()).hexdigest()
        self.receipt = self.state / f"managed-{digest}.json"
        candidates = [c for c in REGISTRY["catalogs"] if c["version"] == version]
        if snapshot_revision is not None:
            candidates = [c for c in candidates if c["reviewed_revision"] == snapshot_revision]
        elif version == CURRENT_VERSION:
            candidates = [c for c in candidates if c["catalog_sha256"] == CURRENT_CATALOG_DIGEST]
        if len(candidates) != 1:
            raise AssertionError("fixture requires one exact reviewed payload snapshot")
        catalog = candidates[0]
        groups = groups or [g for g in catalog["groups"] if g != "codex-agent-profiles"]
        items = inventory.artifacts(catalog, inventory.expand(catalog, groups))
        if catalog["catalog_sha256"] == CURRENT_CATALOG_DIGEST:
            source = ROOT
        elif catalog["reviewed_revision"] == OLD:
            source = self.old
        else:
            source = self.fixed_source(catalog["reviewed_revision"])
        for item in items:
            target = Path(self.roots[item["kind"]]) / item["relative"]
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            if item["type"] == "directory":
                shutil.copytree(source / item["source"], target)
            else:
                shutil.copy2(source / item["source"], target)
        for path in self.home.rglob("*"):
            path.chmod(0o700 if path.is_dir() or path.stat().st_mode & 0o111 else 0o600)
        self.state.mkdir(parents=True, mode=0o700)
        history = "".join(json.dumps(dict(repo="codex-dev-skills", version=version, action="install",
                                        group=g, target_mode="agents")) + "\n" for g in groups)
        (self.state / "installed.jsonl").write_text(history)
        receipt = dict(schema=1, roots=self.roots, groups=sorted(groups), artifacts=items,
                       source=dict(repository="jeffery777/codex-dev-skills", revision=catalog["reviewed_revision"],
                                   version=version, catalog_sha256=catalog["catalog_sha256"], core=catalog["core"]))
        if not legacy:
            self.receipt.write_text(json.dumps(receipt, sort_keys=True) + "\n")
            if "codex-agent-profiles" in groups:
                digest = hashlib.sha256(self.roots["agent_profiles"].encode()).hexdigest()
                path = self.state / ("agent-profile-" + digest + ".tsv")
                path.write_text("".join(item["relative"] + "\t" + item["files"][""]["sha256"] + "\n"
                                        for item in items if item["kind"] == "agent_profiles"))
                path.chmod(0o600)
        return receipt

    def snapshot(self):
        return {str(p.relative_to(self.case)): (p.lstat().st_mode, p.read_bytes())
                for p in self.case.rglob("*") if p.is_file() and not p.is_symlink()}

    def assert_version(self, version):
        receipt = json.loads(self.receipt.read_text())
        self.assertEqual(version, receipt["source"]["version"])
        inventory.check_payload(receipt["artifacts"], receipt["roots"])
        self.assertEqual([], list((self.state / "backups/v1").glob("transaction.*")))

    def fake_mv(self, mode):
        folder = self.case / "fake-bin"
        folder.mkdir()
        real = shutil.which("mv")
        program = '''#!/bin/bash
case "$FAIL_MODE:$1:$2" in
  apply:*.tmp.*/value:*) echo injected-apply >&2; exit 73 ;;
  receipt:*.receipt.*/value:*/managed-*.json) echo injected-receipt >&2; exit 74 ;;
  history-receipt:*.receipt.*/value:*/installed.jsonl) echo injected-history-receipt >&2; exit 74 ;;
  profile-receipt:*.receipt.*/value:*/agent-profile-*.tsv) echo injected-profile-receipt >&2; exit 74 ;;
  later:*.code-review.tmp.*/value:*) echo injected-later >&2; exit 73 ;;
  exdev:*:*.bak) echo injected-EXDEV >&2; exit 18 ;;
  hold:*:*.bak) if [ ! -e "$HOLD_MARKER" ]; then : > "$HOLD_MARKER"; sleep 2; fi ;;
  drift-rollback:*.closure-triage.tmp.*/value:*) "REAL_MV" "$@" || exit $?; printf 'custom concurrent edit' > "$2/SKILL.md"; exit 0 ;;
  drift-rollback:*.code-review.tmp.*/value:*) echo injected-later >&2; exit 73 ;;
  retire:*core.lock.json:*.bak) echo injected-retirement >&2; exit 75 ;;
  restore:*.tmp.*/value:*) echo injected-apply >&2; exit 76 ;;
  restore:*.bak:*) echo injected-restore >&2; exit 77 ;;
  drift:*state-preflight*:*.renamed) printf 'late custom bytes' > "$DRIFT_TARGET" ;;
  signal:*.tmp.*/value:*) "REAL_MV" "$@" || exit $?; echo injected-signal >&2; kill -"${FAIL_SIGNAL:-TERM}" "$PPID"; exit 0 ;;
  restore-receipt:*.receipt.*/value:*/managed-*.json) echo injected-receipt >&2; exit 74 ;;
  restore-receipt:*.receipt.*/original:*/installed.jsonl) echo injected-receipt-restore >&2; exit 74 ;;
  signal-restore:*.code-review.tmp.*/value:*) echo injected-later >&2; exit 73 ;;
  signal-restore:*.bak:*) "REAL_MV" "$@" || exit $?; echo injected-signal-restore >&2; kill -"${FAIL_SIGNAL:-TERM}" "$PPID"; exit 0 ;;
  signal-receipt-restore:*.receipt.*/value:*/managed-*.json) echo injected-receipt >&2; exit 74 ;;
  signal-receipt-restore:*.receipt.*/original:*/installed.jsonl) "REAL_MV" "$@" || exit $?; echo injected-signal-receipt-restore >&2; kill -"${FAIL_SIGNAL:-TERM}" "$PPID"; exit 0 ;;
esac
exec "REAL_MV" "$@"
'''.replace("REAL_MV", real)
        (folder / "mv").write_text(program)
        (folder / "mv").chmod(0o700)
        return dict(PATH=str(folder) + os.pathsep + self.env["PATH"], FAIL_MODE=mode)


class CoreTransitionFixture(InstallerFixture):
    def assert_core_transition(self, version, revision, count, *, target_revision=None, check_partial=False):
        target_source = ROOT
        target_version = CURRENT_VERSION
        if target_revision is not None:
            target = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == target_revision)
            target_source = self.fixed_source(target_revision)
            target_version = target["version"]
        catalog = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == revision)
        prior = self.seed(version, groups=list(catalog["groups"]), snapshot_revision=revision)
        old_source = self.case / f"source-{revision}"
        core_root = self.home / ".codex/templates/orchestration/core"
        sentinel = None
        if target_revision is None:
            sentinel = self.home / ".agents/skills/unmanaged-v041-release/notes.txt"
            sentinel.parent.mkdir(parents=True, exist_ok=True)
            sentinel.write_bytes(b"unmanaged release fixture; preserve\n")
            sentinel.chmod(0o600)
        prior_files = {p.relative_to(core_root).as_posix(): p.read_bytes()
                       for p in core_root.rglob("*") if p.is_file()}
        prior_directories = sorted(p.relative_to(core_root).as_posix()
                                   for p in core_root.rglob("*") if p.is_dir())
        self.assertEqual(count, len(prior_files))
        require_all = check_partial or (
            version in {"0.39.0", "0.40.0", "0.41.0", "0.41.1", "0.41.2"} and version != target_version
        )
        if require_all:
            before = self.snapshot()
            refused = self.run_installer("update", "codex-review-workflow", "--source", target_source)
            self.assertNotEqual(0, refused.returncode)
            self.assertIn("requires all managed groups", refused.stderr)
            self.assertEqual(before, self.snapshot())
        result = self.run_installer("update", "--all", "--source", target_source)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assert_version(target_version)
        if target_revision is not None and version == target_version:
            updated = json.loads(self.receipt.read_text())["source"]
            self.assertEqual(target_revision, updated["revision"])
            self.assertEqual(target["catalog_sha256"], updated["catalog_sha256"])
            self.assert_runtime_payload(target_source)
        if version in {"0.41.1", "0.41.2"}:
            self.assert_runtime_payload(target_source)
        if sentinel is not None:
            self.assertEqual(b"unmanaged release fixture; preserve\n", sentinel.read_bytes())
            self.assertEqual(0o600, sentinel.stat().st_mode & 0o777)
            installed = self.home / ".agents/skills/cli-session-handoff/scripts/app_server_handoff.py"
            self.assertEqual((target_source / "skills/cli-session-handoff/scripts/app_server_handoff.py").read_bytes(), installed.read_bytes())
        lesson_policy = self.home / ".codex/templates/orchestration/policies/project-agent-knowledge-policy.md"
        self.assertEqual((target_source / "policies/project-agent-knowledge-policy.md").read_bytes(), lesson_policy.read_bytes())
        retro_metadata = self.home / ".agents/skills/dev-retro/agents/openai.yaml"
        self.assertEqual((target_source / "skills/dev-retro/agents/openai.yaml").read_bytes(), retro_metadata.read_bytes())
        self.assertIn("allow_implicit_invocation: false", retro_metadata.read_text())
        receipt = json.loads(self.receipt.read_text())
        self.assertEqual("0.5.0", receipt["source"]["core"]["version"])
        self.assertIn("codex-agent-profiles", receipt["groups"])
        self.assertEqual(31, len([p for p in core_root.rglob("*") if p.is_file()]))
        self.assertTrue((core_root / "docs/releases/v0.4.0.md").is_file())
        self.assertTrue((core_root / "docs/releases/v0.4.1.md").is_file())
        for path in ("contracts/writing.md", "docs/architecture/original-writing-design.md", "docs/releases/v0.5.0.md"):
            self.assertTrue((core_root / path).is_file())
        self.assertTrue((core_root / "docs/companion/plain-writing-examples.md").is_file())
        self.assertTrue((core_root / "docs/releases/v0.3.0.md").is_file())
        self.assertTrue((core_root / "docs/releases/v0.2.0.md").is_file())
        self.assertTrue((core_root / "docs/releases/v0.1.1.md").is_file())
        extra = core_root / "unknown.md"
        extra.write_bytes(b"unmanaged fixture; preserve on refused downgrade\n")
        extra.chmod(0o600)
        before = self.snapshot()
        result = self.run_installer("update", "--all", "--source", old_source, "--force")
        self.assertNotEqual(0, result.returncode)
        self.assertEqual(before, self.snapshot())
        extra.unlink()  # Remove only this test-owned input to exercise the accepted path.
        if require_all:
            before = self.snapshot()
            refused = self.run_installer("update", "codex-review-workflow", "--source", old_source)
            self.assertNotEqual(0, refused.returncode)
            self.assertIn("requires all managed groups", refused.stderr)
            self.assertEqual(before, self.snapshot())
        result = self.run_installer("update", "--all", "--source", old_source)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assert_version(version)
        if version in {"0.41.1", "0.41.2"}:
            self.assert_runtime_payload(old_source)
        if sentinel is not None:
            self.assertEqual(b"unmanaged release fixture; preserve\n", sentinel.read_bytes())
            self.assertEqual(0o600, sentinel.stat().st_mode & 0o777)
        receipt = json.loads(self.receipt.read_text())
        self.assertEqual(prior["source"]["catalog_sha256"], receipt["source"]["catalog_sha256"])
        self.assertIn("codex-agent-profiles", receipt["groups"])
        self.assertEqual(prior_files, {p.relative_to(core_root).as_posix(): p.read_bytes()
                                      for p in core_root.rglob("*") if p.is_file()})
        self.assertEqual(prior_directories, sorted(p.relative_to(core_root).as_posix()
                                                  for p in core_root.rglob("*") if p.is_dir()))

    def assert_runtime_payload(self, source):
        for relative, installed in (
            ("docs/native-runtime-capabilities.md", self.home / ".codex/templates/docs/native-runtime-capabilities.md"),
            ("skills/cli-session-handoff/references/non-interactive.md", self.home / ".agents/skills/cli-session-handoff/references/non-interactive.md"),
            ("skills/cli-session-handoff/scripts/cli_session_handoff.py", self.home / ".agents/skills/cli-session-handoff/scripts/cli_session_handoff.py"),
            ("skills/desktop-thread-delegation/references/observe-handoff.md", self.home / ".agents/skills/desktop-thread-delegation/references/observe-handoff.md"),
        ):
            self.assertEqual((source / relative).read_bytes(), installed.read_bytes())
            self.assertEqual(0o600, installed.stat().st_mode & 0o777)


class SourceIntegrityInstallerTests(CoreTransitionFixture):
    def test_catalog_generation_rejects_duplicate_and_empty_sets_before_writing(self):
        spec = importlib.util.spec_from_file_location("catalog_generator", ROOT / "scripts/sync-installer-catalogs.py")
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        target = self.case / "generated.json"
        target.write_text("preserved sentinel\n")
        for revisions in ((), ("first", "second")):
            with self.subTest(revisions=revisions), mock.patch.object(generator, "REVISIONS", revisions), \
                    mock.patch.object(generator, "OUTPUT", target), \
                    mock.patch.object(generator, "snapshot", return_value={"catalog_sha256": "a" * 64}), \
                    mock.patch.object(sys, "argv", ["sync-installer-catalogs.py"]):
                with self.assertRaisesRegex(ValueError, "ambiguous or empty"):
                    generator.main()
                self.assertEqual("preserved sentinel\n", target.read_text())

    def test_duplicate_catalog_digests_cannot_select_a_source_by_order(self):
        registry = self.case / "duplicate-catalogs.json"
        value = json.loads((ROOT / "installer/source-catalogs.json").read_text())
        value["catalogs"].append(value["catalogs"][0])
        registry.write_text(json.dumps(value))
        with mock.patch.object(inventory, "REGISTRY", registry):
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                inventory.reviewed_catalogs()

    def test_core_root_rollback_restores_old_directory_set_after_lock_failure(self):
        self.assert_core_root_rollback("0.34.0", "43c650e1196a3a702e2240bd79dd24539fa893a7")

    def test_formal_core_root_rollback_restores_thirteen_file_set_after_lock_failure(self):
        self.assert_core_root_rollback("0.35.0", "e23e18ed0512ece04ca6b6dceba3a6a1cf59b9fd")

    def assert_core_root_rollback(self, version, revision):
        self.seed(version, snapshot_revision=revision)
        folder = self.case / "core-fault-bin"
        folder.mkdir()
        wrapper = folder / "mv"
        real = shutil.which("mv")
        wrapper.write_text('''#!/bin/bash
if [[ "$1" == *.core.lock.json.tmp.*/value && "$2" == */orchestration/core.lock.json ]]; then
  if [[ ! -f "$HOME/.codex/templates/orchestration/core/docs/releases/v0.1.1.md" ]]; then
    echo core-root-seam-not-reached >&2; exit 79
  fi
  echo injected-after-core-root >&2; exit 78
fi
exec "''' + real + '''" "$@"
''')
        wrapper.chmod(0o700)
        before = self.snapshot()
        core_root = self.home / ".codex/templates/orchestration/core"
        directories = sorted(p.relative_to(core_root).as_posix() for p in core_root.rglob("*") if p.is_dir())
        result = self.run_installer("update", "--all", overrides={"PATH": str(folder) + os.pathsep + self.env["PATH"]})
        self.assertNotEqual(0, result.returncode)
        self.assertIn("injected-after-core-root", result.stderr)
        self.assertEqual(before, self.snapshot(), result.stderr)
        self.assertEqual(directories, sorted(p.relative_to(core_root).as_posix() for p in core_root.rglob("*") if p.is_dir()))
        self.assertFalse((core_root / "docs/releases/v0.1.1.md").exists())
        self.assertEqual(version == "0.35.0", (core_root / "docs/releases/v0.1.0.md").is_file())
        self.assert_version(version)

    def test_formal_twenty_six_to_current_and_back_preserves_exact_tree(self):
        self.assert_core_transition("0.38.0", "ac3703efa42ad75ecdc52e7e0476dfcde93ac00b", 26)

    def test_preexisting_unowned_empty_core_root_is_preserved(self):
        self.seed()
        core_root = self.home / ".codex/templates/orchestration/core"
        core_root.mkdir(mode=0o700)
        before = self.snapshot()
        result = self.run_installer("update", "--all", "--force")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("unmanaged existing content", result.stderr)
        self.assertEqual(before, self.snapshot())
        self.assertTrue(core_root.is_dir())
        self.assertEqual([], list(core_root.iterdir()))

    def test_extra_bytecode_is_rejected_with_clean_source_guidance(self):
        source = self.fixed_source(CURRENT_CATALOGS[0]["reviewed_revision"])
        cache = source / "skills/loop-engineering/scripts/__pycache__"
        cache.mkdir()
        extra = cache / "probe.cpython-312.pyc"
        extra.write_bytes(b"unreviewed")
        with self.assertRaisesRegex(ValueError, "source payload differs from reviewed catalog") as error:
            inventory.load_source(source, REGISTRY["catalogs"])
        message = str(error.exception)
        self.assertIn("skills/loop-engineering", message)
        self.assertIn("1 extra", message)
        self.assertIn("__pycache__/*.pyc", message)
        self.assertNotIn(extra.name, message)
        self.assertIn("--source", message)
        self.assertEqual(b"unreviewed", extra.read_bytes())

    def test_extra_file_diagnostic_is_bounded_and_single_line(self):
        source = self.fixed_source(CURRENT_CATALOGS[0]["reviewed_revision"])
        directory = source / "skills/loop-engineering"
        (directory / "token-ABC123.txt").touch()
        for index in range(19):
            (directory / (f"{index:02d}\n::warning::\x1b" + "x" * 180)).touch()
        with self.assertRaisesRegex(ValueError, "source payload differs from reviewed catalog") as error:
            inventory.load_source(source, REGISTRY["catalogs"])
        message = str(error.exception)
        self.assertIn("20 extra", message)
        self.assertNotIn("ABC123", message)
        self.assertNotIn("__pycache__", message)
        self.assertNotIn("::warning::", message)
        self.assertNotIn("\x1b", message)
        self.assertEqual([message], message.splitlines())
        self.assertLess(len(message), 400)

    def test_unsafe_extra_file_is_rejected_without_printing_its_name(self):
        source = self.fixed_source(CURRENT_CATALOGS[0]["reviewed_revision"])
        extra = source / "skills/loop-engineering/token-ABC123\n::error::injected"
        extra.touch()
        extra.chmod(0o666)
        with self.assertRaisesRegex(ValueError, "untrusted owner or writable payload") as error:
            inventory.load_source(source, REGISTRY["catalogs"])
        message = str(error.exception)
        self.assertNotIn("ABC123", message)
        self.assertNotIn("::error::", message)
        self.assertEqual([message], message.splitlines())

    def test_selected_source_guards_reject_payload_catalog_and_repository_drift(self):
        self.seed()
        cases = (("skills/code-review/SKILL.md", "bytes", "source payload differs"),
                 ("agent-profiles/loop_v2a_mechanical_reader.toml", "bytes", "source payload differs"),
                 ("skills/code-review/SKILL.md", "missing", "source payload differs"),
                 ("skills/code-review/SKILL.md", "mode", "source payload differs"),
                 ("catalog.yaml", "bytes", "source catalog differs from fixed Git revision"))
        for relative, mutation, diagnostic in cases:
            with self.subTest(relative=relative, mutation=mutation):
                path = self.old / relative
                original, mode = path.read_bytes(), path.stat().st_mode & 0o777
                try:
                    if mutation == "missing": path.unlink()
                    elif mutation == "mode": path.chmod(mode ^ 0o100)
                    else: path.write_bytes(original + b"\nfixture source tamper\n")
                    before = self.snapshot()
                    result = self.run_installer("update", "--all", "--source", self.old)
                    self.assertNotEqual(0, result.returncode)
                    self.assertIn(diagnostic, result.stderr)
                    self.assertEqual(before, self.snapshot())
                finally:
                    path.write_bytes(original)
                    path.chmod(mode)
        subprocess.run(["git", "-C", str(self.old), "remote", "set-url", "origin", "https://invalid.example/fixture.git"], check=True)
        try:
            before = self.snapshot()
            result = self.run_installer("update", "--all", "--source", self.old)
            self.assertNotEqual(0, result.returncode)
            self.assertIn("source origin does not match", result.stderr)
            self.assertEqual(before, self.snapshot())
        finally:
            subprocess.run(["git", "-C", str(self.old), "remote", "set-url", "origin", "https://github.com/jeffery777/codex-dev-skills.git"], check=True)
        source = self.case / "unsupported-source"
        source.mkdir(mode=0o700)
        before = self.snapshot()
        result = self.run_installer("update", "--all", "--source", source)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("non-zero exit status 128", result.stderr)
        self.assertEqual(before, self.snapshot())
        # A local fixture-only Git object graph reaches the unsupported-catalog
        # guard without running hooks, fetching data or committing the candidate.
        (source / "catalog.yaml").write_text("fixture: unsupported catalog\n")
        fixture_env = {**self.env, "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
                       "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid"}
        def git_fixture(*args, text=None):
            return subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
                                   "-C", str(source), *args], input=text, text=True,
                                  env=fixture_env, capture_output=True, check=True).stdout.strip()
        git_fixture("-c", "init.templateDir=", "init", "--quiet")
        git_fixture("remote", "add", "origin", "https://github.com/jeffery777/codex-dev-skills.git")
        blob = git_fixture("hash-object", "-w", "catalog.yaml")
        tree = git_fixture("mktree", text=f"100644 blob {blob}\tcatalog.yaml\n")
        commit = git_fixture("commit-tree", tree, text="fixture unsupported catalog\n")
        git_fixture("update-ref", "HEAD", commit)
        before = self.snapshot()
        result = self.run_installer("update", "--all", "--source", source)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("unsupported source catalog", result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_traceability_mapping_preserves_previous_catalogs_and_real_identity(self):
        revision = "b45f044d6bc5d66d8fe7ea422f26c2d2286b740f"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:len(prior["catalogs"])])
        added = REGISTRY["catalogs"][len(prior["catalogs"])]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.39.0", added["version"])
        raw_catalog = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{revision}:catalog.yaml"])
        self.assertEqual(hashlib.sha256(raw_catalog).hexdigest(), added["catalog_sha256"])
        old = next(c for c in prior["catalogs"] if c["reviewed_revision"] ==
                   "c2da9d0b1f029b5816df34a9a5a3e9cadbc3aa70")
        self.assertNotEqual(old["catalog_sha256"], added["catalog_sha256"])
        self.assertEqual(old["core"], added["core"])

    def test_manual_retro_mapping_preserves_thirteen_catalogs_and_real_identity(self):
        revision = "9d6c0bdce2f9b4d18f88a97a71110a57796324fa"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(13, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:13])
        added = REGISTRY["catalogs"][13]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.39.0", added["version"])
        raw = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{revision}:catalog.yaml"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), added["catalog_sha256"])
        self.assertNotIn(added["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])
        artifact = next(a for a in added["groups"]["codex-delivery-workflow"]["artifacts"]
                        if a["source"] == "skills/dev-retro")
        self.assertIn("agents/openai.yaml", artifact["files"])
        self.assertIn("references/acceptance-cases.md", artifact["files"])

    def test_v039_traceability_to_current_roundtrip_preserves_core_and_profiles(self):
        self.assert_core_transition("0.39.0", "b45f044d6bc5d66d8fe7ea422f26c2d2286b740f", 31)

    def test_manual_retro_install_is_explicit_only_and_same_version_requires_all(self):
        revision = "b45f044d6bc5d66d8fe7ea422f26c2d2286b740f"
        old = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == revision)
        self.seed("0.39.0", groups=list(old["groups"]), snapshot_revision=revision)
        old_source = self.case / f"source-{revision}"
        newer_source = self.fixed_source("9d6c0bdce2f9b4d18f88a97a71110a57796324fa")
        before = self.snapshot()
        result = self.run_installer("update", "codex-delivery-workflow", "--source", newer_source)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("requires all managed groups", result.stderr)
        self.assertEqual(before, self.snapshot())
        result = self.run_installer("update", "--all", "--source", newer_source)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assert_version("0.39.0")
        skill = self.home / ".agents/skills/dev-retro"
        self.assertEqual((newer_source / "skills/dev-retro/agents/openai.yaml").read_bytes(),
                         (skill / "agents/openai.yaml").read_bytes())
        self.assertIn("allow_implicit_invocation: false", (skill / "agents/openai.yaml").read_text())
        for name in ("projectspec-alignment-policy.md", "project-agent-knowledge-policy.md"):
            self.assertEqual((newer_source / "policies" / name).read_bytes(),
                             (self.home / ".codex/templates/orchestration/policies" / name).read_bytes())
        before = self.snapshot()
        result = self.run_installer("update", "codex-delivery-workflow", "--source", old_source)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("requires all managed groups", result.stderr)
        self.assertEqual(before, self.snapshot())
        result = self.run_installer("update", "--all", "--source", old_source)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertFalse(skill.exists())
        self.assertTrue((self.home / ".codex/templates/orchestration/policies/projectspec-alignment-policy.md").is_file())

    def test_v039_core_adoption_to_current_roundtrip_preserves_exact_core_and_profiles(self):
        self.assert_core_transition("0.39.0", "c2da9d0b1f029b5816df34a9a5a3e9cadbc3aa70", 31)

    def test_same_version_catalog_change_requires_all_in_both_directions(self):
        revision = "c2da9d0b1f029b5816df34a9a5a3e9cadbc3aa70"
        old = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == revision)
        self.seed("0.39.0", groups=list(old["groups"]), snapshot_revision=revision)
        old_source = self.case / f"source-{revision}"
        newer_revision = "b45f044d6bc5d66d8fe7ea422f26c2d2286b740f"
        newer = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == newer_revision)
        newer_source = self.fixed_source(newer_revision)
        for source, digest in ((newer_source, newer["catalog_sha256"]),
                               (old_source, old["catalog_sha256"])):
            with self.subTest(source=source):
                before = self.snapshot()
                refused = self.run_installer("update", "codex-review-workflow", "--source", source)
                self.assertNotEqual(0, refused.returncode)
                self.assertIn("requires all managed groups", refused.stderr)
                self.assertEqual(before, self.snapshot())
                result = self.run_installer("update", "--all", "--source", source)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assert_version("0.39.0")
                receipt = json.loads(self.receipt.read_text())
                self.assertEqual(digest, receipt["source"]["catalog_sha256"])
                policy = self.home / ".codex/templates/orchestration/policies/projectspec-alignment-policy.md"
                self.assertEqual((source / "policies/projectspec-alignment-policy.md").read_bytes(), policy.read_bytes())

    def test_v039_manual_retro_to_v040_roundtrip_preserves_core_and_profiles(self):
        self.assert_core_transition(
            "0.39.0", "9d6c0bdce2f9b4d18f88a97a71110a57796324fa", 31,
            target_revision="3a9eef152c07ea4722591aaf3602d5356ce9917b",
        )

    def test_v039_manual_retro_upgrade_rollback_restores_exact_payload(self):
        revision = "9d6c0bdce2f9b4d18f88a97a71110a57796324fa"
        catalog = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == revision)
        self.seed("0.39.0", groups=list(catalog["groups"]), snapshot_revision=revision)
        policy = self.home / ".codex/templates/orchestration/policies/project-agent-knowledge-policy.md"
        self.assertNotEqual((ROOT / "policies/project-agent-knowledge-policy.md").read_bytes(), policy.read_bytes())
        # Core is unchanged, so its lock promotion is not a reliable fault seam.
        # Managed receipt promotion follows payload application; prove it is reached.
        overrides = self.fake_mv("receipt")
        before = self.snapshot()  # Every seed file, receipt and profile, including modes.
        core_root = self.home / ".codex/templates/orchestration/core"
        directories = sorted(p.relative_to(core_root).as_posix()
                             for p in core_root.rglob("*") if p.is_dir())
        result = self.run_installer("update", "--all", overrides=overrides)
        self.assertNotEqual(0, result.returncode, result.stdout)
        self.assertIn("injected-receipt", result.stderr, "fault seam was not reached")
        self.assertEqual(before, self.snapshot(), result.stderr)
        self.assertEqual(directories, sorted(p.relative_to(core_root).as_posix()
                                            for p in core_root.rglob("*") if p.is_dir()))
        self.assert_version("0.39.0")

    def test_v040_release_to_current_roundtrip_preserves_payload_core_profiles_and_unmanaged(self):
        self.assert_core_transition("0.40.0", "3a9eef152c07ea4722591aaf3602d5356ce9917b", 31)

    def test_v040_workflow_bridge_to_current_roundtrip_preserves_payload_core_profiles_and_unmanaged(self):
        self.assert_core_transition("0.40.0", "6dca8dba0524d81a546c7f6dbf4fbe63bd3a66aa", 31)

    def test_v040_app_server_to_current_roundtrip_preserves_payload_core_profiles_and_unmanaged(self):
        self.assert_core_transition("0.40.0", "22836ce081a69903580b165583be1db4f4a3f637", 31)

    def test_v040_diagnostics_to_current_roundtrip_preserves_payload_core_profiles_and_unmanaged(self):
        self.assert_core_transition("0.40.0", "2827df9779787752b435fb91f0a46f5cd8f74b69", 31)

    def test_v040_integrated_handoff_to_current_roundtrip_preserves_payload_core_profiles_and_unmanaged(self):
        self.assert_core_transition("0.40.0", "fc4eaa3e65e3c49b13695602b71d767b042f19be", 31)

    def test_v040_integrated_to_current_receipt_fault_restores_exact_tree(self):
        revision = "fc4eaa3e65e3c49b13695602b71d767b042f19be"
        catalog = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == revision)
        self.seed("0.40.0", groups=list(catalog["groups"]), snapshot_revision=revision)
        sibling = self.home / ".agents/skills/unmanaged-v041-release/notes.txt"
        sibling.parent.mkdir(parents=True, exist_ok=True)
        sibling.write_bytes(b"unmanaged release fixture; preserve\n")
        sibling.chmod(0o600)
        overrides = self.fake_mv("receipt")
        before = self.snapshot()
        result = self.run_installer("update", "--all", overrides=overrides)
        self.assertNotEqual(0, result.returncode, result.stdout)
        self.assertIn("injected-receipt", result.stderr, "receipt fault seam was not reached")
        self.assertEqual(before, self.snapshot())
        self.assert_version("0.40.0")

    def test_v040_mapping_preserves_fourteen_real_catalogs(self):
        revision = "3a9eef152c07ea4722591aaf3602d5356ce9917b"
        added = REGISTRY["catalogs"][14]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.40.0", added["version"])
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(14, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:14])
        raw = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{revision}:catalog.yaml"])
        self.assertEqual(added["catalog_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])

    def test_bridge_mapping_preserves_fifteen_real_catalogs_and_payload_identity(self):
        revision = "6dca8dba0524d81a546c7f6dbf4fbe63bd3a66aa"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(15, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:15])
        added = REGISTRY["catalogs"][15]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.40.0", added["version"])
        raw = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{revision}:catalog.yaml"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), added["catalog_sha256"])
        self.assertNotIn(added["catalog_sha256"], [item["catalog_sha256"] for item in prior["catalogs"]])
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])
        for path in ("scripts/collect-exact-head-merge-readiness.py",
                     "policies/github-exact-head-enforcement-profile.md"):
            with self.subTest(path=path):
                artifact = next(item for item in added["groups"]["shared-review-gates"]["artifacts"]
                                if item["source"] == path)
                previous = next(item for item in prior["catalogs"][-1]["groups"]["shared-review-gates"]["artifacts"]
                                if item["source"] == path)
                data = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{revision}:{path}"])
                self.assertEqual(hashlib.sha256(data).hexdigest(), artifact["files"][""]["sha256"])
                self.assertNotEqual(previous["files"][""]["sha256"], artifact["files"][""]["sha256"])

    def test_v040_bridge_roundtrip_requires_all_and_preserves_core_and_profiles(self):
        old_revision = "3a9eef152c07ea4722591aaf3602d5356ce9917b"
        new_revision = "6dca8dba0524d81a546c7f6dbf4fbe63bd3a66aa"
        old = next(item for item in REGISTRY["catalogs"] if item["reviewed_revision"] == old_revision)
        new = next(item for item in REGISTRY["catalogs"] if item["reviewed_revision"] == new_revision)
        prior = self.seed("0.40.0", groups=list(old["groups"]), snapshot_revision=old_revision)
        old_source = self.case / f"source-{old_revision}"
        new_source = self.fixed_source(new_revision)
        template_root = self.home / ".codex/templates"
        protected_roots = [template_root / "orchestration/core", self.home / ".codex/agents"]
        core_lock = template_root / "orchestration/core.lock.json"

        def protected_snapshot():
            paths = [core_lock]
            for root in protected_roots:
                paths.extend([root, *root.rglob("*")])
            return {path.relative_to(self.home).as_posix():
                    (path.lstat().st_mode, path.read_bytes() if path.is_file() else None)
                    for path in paths}

        protected = protected_snapshot()
        payload_paths = {
            "scripts/collect-exact-head-merge-readiness.py": template_root / "scripts/collect-exact-head-merge-readiness.py",
            "policies/github-exact-head-enforcement-profile.md": template_root / "orchestration/policies/github-exact-head-enforcement-profile.md",
        }
        for path, target in payload_paths.items():
            self.assertEqual((old_source / path).read_bytes(), target.read_bytes())
            self.assertNotEqual((old_source / path).read_bytes(), (new_source / path).read_bytes())
        for source, catalog in ((new_source, new), (old_source, old)):
            with self.subTest(revision=catalog["reviewed_revision"]):
                before = self.snapshot()
                refused = self.run_installer("update", "shared-review-gates", "--source", source)
                self.assertNotEqual(0, refused.returncode)
                self.assertIn("requires all managed groups", refused.stderr)
                self.assertEqual(before, self.snapshot())
                result = self.run_installer("update", "--all", "--source", source)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assert_version("0.40.0")
                receipt = json.loads(self.receipt.read_text())
                self.assertEqual(catalog["catalog_sha256"], receipt["source"]["catalog_sha256"])
                self.assertEqual(catalog["reviewed_revision"], receipt["source"]["revision"])
                self.assertEqual(prior["groups"], receipt["groups"])
                self.assertIn("codex-agent-profiles", receipt["groups"])
                self.assertEqual(prior["source"]["core"], receipt["source"]["core"])
                self.assertEqual(protected, protected_snapshot())
                for path, target in payload_paths.items():
                    self.assertEqual((source / path).read_bytes(), target.read_bytes())

    def test_desktop_adapter_mapping_preserves_twenty_catalogs_and_real_payload(self):
        revision = "ae94d548d64bf44bc8d0abd8896ee3c0229105fc"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(20, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:20])
        added = REGISTRY["catalogs"][20]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.41.0", added["version"])
        raw = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{revision}:catalog.yaml"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), added["catalog_sha256"])
        self.assertNotIn(added["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])
        source = self.fixed_source(revision)
        selected, identity = inventory.load_source(source, REGISTRY["catalogs"])
        self.assertEqual(added, selected)
        self.assertEqual(revision, identity["revision"])

    def test_v0411_mapping_preserves_twenty_one_catalogs_and_real_payload(self):
        revision = "8ac16b5616a185c2a999712cf1b059c0aac13fec"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(21, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:21])
        added = REGISTRY["catalogs"][21]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.41.1", added["version"])
        raw = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{revision}:catalog.yaml"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), added["catalog_sha256"])
        self.assertNotIn(added["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])
        source = self.fixed_source(revision)
        selected, identity = inventory.load_source(source, REGISTRY["catalogs"])
        self.assertEqual(added, selected)
        self.assertEqual(revision, identity["revision"])

    def test_v0412_mapping_preserves_twenty_two_catalogs_and_real_payload(self):
        revision = "5e1b8e98228968973f5aeaf5a15ab14d98e4e55f"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(22, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:22])
        added = REGISTRY["catalogs"][22]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.41.2", added["version"])
        raw = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{revision}:catalog.yaml"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), added["catalog_sha256"])
        self.assertNotIn(added["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])
        source = self.fixed_source(revision)
        selected, identity = inventory.load_source(source, REGISTRY["catalogs"])
        self.assertEqual(added, selected)
        self.assertEqual(revision, identity["revision"])

    def test_v0413_mapping_preserves_twenty_four_catalogs_and_real_payload(self):
        revision = "65c846dd961090fa18d672d13b5fef83845fdb0a"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(24, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:24])
        added = REGISTRY["catalogs"][24]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.41.3", added["version"])
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])
        self.assertEqual(prior["catalogs"][-1]["groups"], added["groups"])
        self.assertNotIn(added["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        source = self.fixed_source(revision)
        selected, identity = inventory.load_source(source, REGISTRY["catalogs"])
        self.assertEqual(added, selected)
        self.assertEqual(revision, identity["revision"])

    def test_v0420_mapping_preserves_twenty_seven_catalogs_and_real_payload(self):
        revision = "498bd43a8db7f7925a2e090f8e45f439de7591a6"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(27, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:27])
        added = REGISTRY["catalogs"][27]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.42.0", added["version"])
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])
        self.assertEqual(prior["catalogs"][-1]["groups"], added["groups"])
        self.assertNotIn(added["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        source = self.fixed_source(revision)
        selected, identity = inventory.load_source(source, REGISTRY["catalogs"])
        self.assertEqual(added, selected)
        self.assertEqual(revision, identity["revision"])

    def test_planning_mapping_and_same_version_roundtrip(self):
        revision = "5d838d228a4eb0074171876a7850e31c905b40dd"
        self.assert_same_version_roundtrip(revision, 35)

    def test_astra_mapping_and_same_version_roundtrip(self):
        self.assert_same_version_roundtrip("ca9d3944000e62b4ac1a72ee07cee9e8df614ed0", 36)

    def test_role_defaults_mapping_and_same_version_roundtrip(self):
        self.assert_same_version_roundtrip("cde49286d6d8f236c4382f92c344091f0c3b8f5a", 37)

    def test_role_defaults_upgrade_and_restore_exact_tree(self):
        changed_roles = {
            "loop_v2a_advanced_worker.toml",
            "loop_v2a_deep_reviewer.toml",
            "loop_v2a_exceptional_researcher.toml",
            "loop_v2a_routine_reviewer.toml",
            "loop_v2a_security_reviewer.toml",
        }
        self.assert_profile_roundtrip(*REGISTRY["catalogs"][36:38], changed_roles)

    def test_astra_opt_in_profiles_upgrade_and_restore_exact_tree(self):
        candidates = {
            "loop_v2a_astra_advanced_worker.toml",
            "loop_v2a_astra_deep_reviewer.toml",
            "loop_v2a_astra_security_reviewer.toml",
        }
        self.assert_profile_roundtrip(*REGISTRY["catalogs"][35:37], candidates)

    def assert_profile_roundtrip(self, old, new, changed_roles):
        groups = ["shared-review-gates", "codex-delivery-workflow", "codex-agent-profiles"]
        self.seed(old["version"], groups=groups, snapshot_revision=old["reviewed_revision"])
        old_source = self.case / f"source-{old['reviewed_revision']}"
        installed = Path(self.roots["agent_profiles"])
        original = {p.name: p.read_bytes() for p in installed.glob("*.toml")}
        self.assertEqual(12, len(original))
        for source, entry in ((self.fixed_source(new["reviewed_revision"]), new), (old_source, old)):
            with self.subTest(revision=entry["reviewed_revision"]):
                result = self.run_installer("update", "codex-agent-profiles", "--source", source)
                self.assertEqual(0, result.returncode, result.stderr)
                receipt = inventory.read_receipt(self.receipt, REGISTRY["catalogs"], self.roots)
                self.assertEqual(entry["catalog_sha256"], receipt["source"]["catalog_sha256"])
                inventory.check_payload(receipt["artifacts"], self.roots)
                expected = {p.name: p.read_bytes() for p in (source / "agent-profiles").glob("*.toml")}
                self.assertEqual(expected, {p.name: p.read_bytes() for p in installed.glob("*.toml")})
                changed = {name for name in original if original[name] != expected[name]}
                self.assertEqual(changed_roles if entry is new else set(), changed)

    def assert_same_version_roundtrip(self, revision, prior_count, *, baseline=None):
        baseline = baseline or revision
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{baseline}:installer/source-catalogs.json"]))
        self.assertEqual(prior_count, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:prior_count])
        old, new = REGISTRY["catalogs"][prior_count - 1:prior_count + 1]
        self.assertEqual(revision, new["reviewed_revision"])
        self.assertEqual(old["version"], new["version"])
        self.assertEqual(old["core"], new["core"])
        self.assertNotEqual(old["catalog_sha256"], new["catalog_sha256"])
        self.seed(old["version"], snapshot_revision=old["reviewed_revision"])
        old_source = self.case / f"source-{old['reviewed_revision']}"
        for source, entry in ((self.fixed_source(revision), new), (old_source, old)):
            with self.subTest(revision=entry["reviewed_revision"]):
                before = self.snapshot()
                refused = self.run_installer("update", "codex-review-workflow", "--source", source)
                self.assertIn("requires all managed groups", refused.stderr)
                self.assertNotEqual(0, refused.returncode)
                self.assertEqual(before, self.snapshot())
                result = self.run_installer("update", "--orchestrated", "--source", source)
                self.assertEqual(0, result.returncode, result.stderr)
                receipt = inventory.read_receipt(self.receipt, REGISTRY["catalogs"], self.roots)
                self.assertEqual(entry["catalog_sha256"], receipt["source"]["catalog_sha256"])
                inventory.check_payload(receipt["artifacts"], self.roots)

    def test_issue534_security_defaults_mapping(self):
        revision = "a0e4dada40ccd7b3d12b3d7c0783dca7d6250820"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(52, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:52])
        old, new = REGISTRY["catalogs"][51:53]
        source = self.fixed_source(revision)
        digest = hashlib.sha256((source / "catalog.yaml").read_bytes()).hexdigest()
        self.assertNotIn(digest, {e["catalog_sha256"] for e in prior["catalogs"]})
        section = (ROOT / "docs/installer-source-integrity.md").read_text().split("## Issue #534 ", 1)[1].split("\n## ", 1)[0]
        self.assertIn(revision, section)
        self.assertIn(digest, section)
        expected = json.loads(json.dumps(old))
        expected.update(reviewed_revision=revision, catalog_sha256=digest)
        changes = {
            "agent-profiles/loop_v2a_security_reviewer.toml": 2,
            "agent-profiles/loop_v2a_astra_security_reviewer.toml": 1,
            "policies/model-selection-policy.md": 1,
            "skills/loop-engineering/references/agent-profile-registry.json": 1,
            "skills/loop-engineering/references/agent-routing.md": 1,
        }
        for group in expected["groups"].values():
            for item in group["artifacts"]:
                for relative, record in item["files"].items():
                    path = str(Path(item["source"]) / relative)
                    if path in changes:
                        actual = hashlib.sha256((source / path).read_bytes()).hexdigest()
                        self.assertNotEqual(record["sha256"], actual)
                        record["sha256"] = actual
                        changes[path] -= 1
        self.assertFalse(any(changes.values()), changes)
        self.assertEqual(expected, new)
        self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])

    def test_issue534_security_profiles_roundtrip(self):
        self.assert_profile_roundtrip(*REGISTRY["catalogs"][51:53], {
            "loop_v2a_security_reviewer.toml", "loop_v2a_astra_security_reviewer.toml",
        })

    def test_issue534_same_version_roundtrip(self):
        self.assert_release_roundtrip(*REGISTRY["catalogs"][51:53], "0.51.0")

    def test_issue534_receipt_failure_restores_tree(self):
        old, new = REGISTRY["catalogs"][51:53]
        self.assert_receipt_fault_restores_tree(
            old["version"], old["reviewed_revision"], target_revision=new["reviewed_revision"])

    def test_v0511_mapping_preserves_reviewed_payload(self):
        revision = "2e6f073c361afebaedb95286f663dda772bf8434"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(53, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:53])
        old, new = REGISTRY["catalogs"][52:54]
        self.assertEqual("0.51.0", old["version"])
        self.assertEqual(6, len(old["groups"]))
        self.assertEqual(dict(old, reviewed_revision=revision, version="0.51.1",
                              catalog_sha256="bd36bd17a7ef1bc3c73e2e22444790264d580504bd25e14ef43ec8d1b3f35bdf"), new)
        section = (ROOT / "docs/installer-source-integrity.md").read_text().split("## Issue #536 ", 1)[1].split("\n## ", 1)[0]
        self.assertIn(revision, section)
        self.assertIn(new["catalog_sha256"], section)
        selected, identity = inventory.load_source(self.fixed_source(revision), REGISTRY["catalogs"])
        self.assertEqual(new, selected)
        self.assertEqual(revision, identity["revision"])

    def test_v0511_roundtrip_from_v0500_release(self):
        self.assert_release_roundtrip(REGISTRY["catalogs"][45], REGISTRY["catalogs"][53], "0.50.0")

    def test_v0511_roundtrip_from_v0510_release(self):
        self.assert_release_roundtrip(REGISTRY["catalogs"][51], REGISTRY["catalogs"][53], "0.51.0")

    def test_v0511_roundtrip_from_security_defaults(self):
        self.assert_release_roundtrip(*REGISTRY["catalogs"][52:54], "0.51.0")

    def test_v0511_receipt_failure_restores_v0510(self):
        old, new = (REGISTRY["catalogs"][i] for i in (51, 53))
        self.assert_receipt_fault_restores_tree(
            old["version"], old["reviewed_revision"], target_revision=new["reviewed_revision"])

    def test_v0510_mapping_preserves_reviewed_payload(self):
        revision = "1291e6d5d9791e2a6ac551c1fe5784785d803a1e"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(51, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:51])
        old, new = REGISTRY["catalogs"][50:52]
        self.assertEqual("0.50.0", old["version"])
        self.assertEqual(6, len(old["groups"]))
        self.assertEqual(dict(old, reviewed_revision=revision, version="0.51.0",
                              catalog_sha256="5d762cf3b42ab32afe0fdae0360c18872ba89fbc08c8425d016fb3bdef9f1144"), new)
        section = (ROOT / "docs/installer-source-integrity.md").read_text().split("## Issue #529 ", 1)[1].split("\n## ", 1)[0]
        self.assertIn(revision, section)
        self.assertIn(new["catalog_sha256"], section)
        source = self.fixed_source(revision)
        selected, identity = inventory.load_source(source, REGISTRY["catalogs"])
        self.assertEqual(new, selected)
        self.assertEqual(revision, identity["revision"])

        # The superseded PR head is reachable but its unpublished catalog is not approved.
        subprocess.run(["git", "-C", str(source), "checkout", "--quiet", "--detach",
                        "f07eae127cd74bb484387c2af746acbed6934ac6"], check=True, capture_output=True)
        with self.assertRaisesRegex(ValueError, "unsupported source catalog"):
            inventory.load_source(source, REGISTRY["catalogs"])

    def test_v0510_roundtrip_from_v0500_release(self):
        self.assert_release_roundtrip(REGISTRY["catalogs"][45], REGISTRY["catalogs"][51], "0.50.0")

    def test_v0510_roundtrip_from_review_execution(self):
        self.assert_release_roundtrip(*REGISTRY["catalogs"][50:52], "0.50.0")

    def test_v0510_receipt_failure_restores_v0500(self):
        old, new = (REGISTRY["catalogs"][i] for i in (45, 51))
        self.assert_receipt_fault_restores_tree(
            old["version"], old["reviewed_revision"], target_revision=new["reviewed_revision"])

    def test_issue523_review_execution_mapping(self):
        revision = "b38ee19ed7b5ae802cbf0842cfbb455eec2d663d"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(50, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:50])
        old, new = REGISTRY["catalogs"][49:51]
        section = (ROOT / "docs/installer-source-integrity.md").read_text().split("## Issue #523 ", 1)[1].split("\n## ", 1)[0]
        self.assertIn(revision, section)
        self.assertIn(new["catalog_sha256"], section)
        source = self.fixed_source(revision)
        self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])
        expected = json.loads(json.dumps(old))
        expected.update(reviewed_revision=revision, catalog_sha256=hashlib.sha256(
            (source / "catalog.yaml").read_bytes()).hexdigest())
        for name in ("scripts/review_execution.py", "policies/github-exact-head-enforcement-profile.md"):
            with self.subTest(name=name):
                self.assertIn(name, section)
                entry, = (a["files"][""] for g in expected["groups"].values()
                          for a in g["artifacts"] if a["source"] == name)
                path = source / name
                original = path.read_bytes()
                digest = hashlib.sha256(original).hexdigest()
                self.assertNotEqual(entry["sha256"], digest)
                entry["sha256"] = digest
                try:
                    path.write_bytes(subprocess.check_output(
                        ["git", "-C", str(ROOT), "show", f"{old['reviewed_revision']}:{name}"]))
                    with self.assertRaisesRegex(ValueError, "source payload differs from reviewed catalog"):
                        inventory.load_source(source, REGISTRY["catalogs"])
                finally:
                    path.write_bytes(original)
                self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])
        self.assertEqual(expected, new)

    def test_issue523_same_version_roundtrip(self):
        self.assert_release_roundtrip(*REGISTRY["catalogs"][49:51], "0.50.0")

    def test_issue523_receipt_failure_restores_tree(self):
        old, new = REGISTRY["catalogs"][49:51]
        self.assert_receipt_fault_restores_tree(
            old["version"], old["reviewed_revision"], target_revision=new["reviewed_revision"])

    def test_issue518_source_guard_mapping(self):
        revision = "0b8196b4db972e77bbe338a3ee2981e67200d3e0"
        baseline = "31ae44a8ca2edece229f175d8cad1cb02dc9e348"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{baseline}:installer/source-catalogs.json"]))
        self.assertEqual(49, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:49])
        old, new = REGISTRY["catalogs"][48:50]
        section = (ROOT / "docs/installer-source-integrity.md").read_text().split("## Issue #518 ", 1)[1].split("\n## ", 1)[0]
        self.assertIn(revision, section)
        self.assertIn(new["catalog_sha256"], section)
        self.assertEqual(revision, new["reviewed_revision"])
        source = self.fixed_source(revision)
        self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])
        expected = json.loads(json.dumps(old))
        expected.update(reviewed_revision=revision, catalog_sha256=hashlib.sha256(
            (source / "catalog.yaml").read_bytes()).hexdigest())
        skill = "skills/loop-engineering"
        files, = (a["files"] for g in expected["groups"].values()
                  for a in g["artifacts"] if a["source"] == skill)
        paths = ("scripts/loop_core.py", "references/security-scan-recovery.md")
        for relative in paths:
            self.assertIn(f"{skill}/{relative}", section)
            digest = hashlib.sha256((source / skill / relative).read_bytes()).hexdigest()
            self.assertNotEqual(files[relative]["sha256"], digest)
            files[relative]["sha256"] = digest
        self.assertEqual(expected, new)
        for relative in paths:
            with self.subTest(relative=relative):
                path = source / skill / relative
                original = path.read_bytes()
                try:
                    path.write_bytes(subprocess.check_output(
                        ["git", "-C", str(ROOT), "show", f"{old['reviewed_revision']}:{skill}/{relative}"]))
                    with self.assertRaisesRegex(ValueError, "source payload differs from reviewed catalog"):
                        inventory.load_source(source, REGISTRY["catalogs"])
                finally:
                    path.write_bytes(original)
                self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])

    def test_issue518_same_version_roundtrip(self):
        self.assert_release_roundtrip(*REGISTRY["catalogs"][48:50], "0.50.0")

    def test_issue518_receipt_failure_restores_tree(self):
        old, new = REGISTRY["catalogs"][48:50]
        self.assert_receipt_fault_restores_tree(
            old["version"], old["reviewed_revision"], target_revision=new["reviewed_revision"])

    def test_issue512_report_binding_mapping(self):
        revision = "3602c538e28412a1fcb289d16c78d3e5395b39f0"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(48, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:48])
        old, new = REGISTRY["catalogs"][47:49]
        section = (ROOT / "docs/installer-source-integrity.md").read_text().split("## Issue #512 ", 1)[1].split("\n## ", 1)[0]
        self.assertIn(revision, section)
        self.assertIn(new["catalog_sha256"], section)
        self.assertEqual(revision, new["reviewed_revision"])
        source = self.fixed_source(revision)
        self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])
        expected = json.loads(json.dumps(old))
        expected.update(reviewed_revision=revision, catalog_sha256=hashlib.sha256(
            (source / "catalog.yaml").read_bytes()).hexdigest())
        script = "scripts/review_execution.py"
        entry, = (a["files"][""] for g in expected["groups"].values()
                  for a in g["artifacts"] if a["source"] == script)
        digest = hashlib.sha256((source / script).read_bytes()).hexdigest()
        self.assertNotEqual(entry["sha256"], digest)
        entry["sha256"] = digest
        self.assertEqual(expected, new)
        (source / script).write_bytes(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{old['reviewed_revision']}:{script}"]))
        with self.assertRaisesRegex(ValueError, "source payload differs from reviewed catalog"):
            inventory.load_source(source, REGISTRY["catalogs"])

    def test_issue512_same_version_roundtrip(self):
        self.assert_release_roundtrip(*REGISTRY["catalogs"][47:49], "0.50.0")

    def test_issue512_receipt_failure_restores_tree(self):
        old, new = REGISTRY["catalogs"][47:49]
        self.assert_receipt_fault_restores_tree(
            old["version"], old["reviewed_revision"], target_revision=new["reviewed_revision"])

    def test_issue510_template_mapping(self):
        revision = "c0a3a50268a0bfcc6c945c77eb4f7da1b40b7a87"
        baseline = "66cd9536397642997ee4a6309043a731a3ccecd3"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{baseline}:installer/source-catalogs.json"]))
        self.assertEqual(47, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:47])
        old, new = REGISTRY["catalogs"][46:48]
        self.assertEqual(revision, new["reviewed_revision"])
        self.assertEqual("0.50.0", new["version"])
        self.assertNotEqual(old["catalog_sha256"], new["catalog_sha256"])
        source = self.fixed_source(revision)
        self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])

        # Only these three content hashes may differ within the managed groups.
        expected = json.loads(json.dumps(old))
        expected.update(reviewed_revision=revision, catalog_sha256=hashlib.sha256(
            (source / "catalog.yaml").read_bytes()).hexdigest())
        changed = {
            "templates/orchestration/implementation-plan.template.md",
            "templates/orchestration/integration-review-report.template.md",
            "templates/review/merge-review-report.template.md",
        }
        for group in expected["groups"].values():
            for artifact in group["artifacts"]:
                path = artifact["source"]
                if path in changed:
                    digest = hashlib.sha256((source / path).read_bytes()).hexdigest()
                    entry = artifact["files"][""]
                    self.assertNotEqual(entry["sha256"], digest)
                    entry["sha256"] = digest
                    changed.remove(path)
        self.assertFalse(changed)
        self.assertEqual(expected, new)

        template = "templates/orchestration/implementation-plan.template.md"
        (source / template).write_bytes(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{old['reviewed_revision']}:{template}"]))
        with self.assertRaisesRegex(ValueError, "source payload differs from reviewed catalog"):
            inventory.load_source(source, REGISTRY["catalogs"])

    def test_issue510_same_version_roundtrip(self):
        self.assert_release_roundtrip(*REGISTRY["catalogs"][46:48], "0.50.0")

    def test_issue510_receipt_failure_restores_tree(self):
        old, new = REGISTRY["catalogs"][46:48]
        self.assert_receipt_fault_restores_tree(
            old["version"], old["reviewed_revision"], target_revision=new["reviewed_revision"])

    def test_issue484_mapping(self):
        revision = "d73b6b22db9f85d61c0ea26e54fe8b49af9ecf63"
        old, new = REGISTRY["catalogs"][45:47]
        self.assertEqual(revision, new["reviewed_revision"])
        self.assertEqual("0.50.0", new["version"])
        source = self.fixed_source(revision)
        self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])

        def sources(entry):
            return {a["source"] for a in entry["groups"]["shared-review-gates"]["artifacts"]}

        self.assertEqual(sources(new), sources(old) | {
            "scripts/review_execution.py",
            "agent-profiles/loop_v2a_routine_reviewer.toml",
            "agent-profiles/loop_v2a_deep_reviewer.toml",
            "agent-profiles/loop_v2a_security_reviewer.toml",
        })

    def test_issue484_same_version_roundtrip(self):
        # The corrected payload already includes the draft mapping. Compare
        # against the last source before that mapping was introduced.
        self.assert_same_version_roundtrip(
            "d73b6b22db9f85d61c0ea26e54fe8b49af9ecf63", 46,
            baseline="455acd2689b630258624da9a5c46fa76540e797a",
        )

    def test_issue484_receipt_failure_restores_tree(self):
        self.assert_receipt_fault_restores_tree(
            "0.50.0", "5e594286b36bd05b3d1017edc14b6812ac79ddea",
            target_revision="d73b6b22db9f85d61c0ea26e54fe8b49af9ecf63",
        )

    def test_v0500_recovery_and_source(self):
        revision = "5e594286b36bd05b3d1017edc14b6812ac79ddea"
        # Compare reviewed catalog history to the PR base, before the first candidate mapping.
        baseline = "1e77d1e606a823d18eb94ea13a59de36b819360a"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{baseline}:installer/source-catalogs.json"]))
        self.assertEqual(45, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:45])
        entry = REGISTRY["catalogs"][45]
        self.assertEqual("0.50.0", entry["version"])
        self.assertEqual(revision, entry["reviewed_revision"])
        self.assertEqual(prior["catalogs"][-1]["core"], entry["core"])
        self.assertEqual(6, len(entry["groups"]))
        source = self.fixed_source(revision)
        self.assertEqual(entry, inventory.load_source(source, REGISTRY["catalogs"])[0])
        for resource in ("scripts/task_recovery.py", "scripts/task_coordination.py",
                         "scripts/evidence_assessment.py", "scripts/evidence_graph.py",
                         "scripts/loopctl.py", "references/task-recovery.md",
                         "references/task-coordination.md", "SKILL.md"):
            path = f"skills/loop-engineering/{resource}"
            self.assertEqual((source / path).read_bytes(),
                             (source / "plugin/codex-dev-skills" / path).read_bytes())

    def test_v0500_roundtrip_from_v0490(self):
        self.assert_release_roundtrip(REGISTRY["catalogs"][44], REGISTRY["catalogs"][45], "0.49.0")

    def test_v0500_receipt_failure_restores_v0490(self):
        self.assert_receipt_fault_restores_tree(
            "0.49.0", REGISTRY["catalogs"][44]["reviewed_revision"],
            target_revision=REGISTRY["catalogs"][45]["reviewed_revision"],
        )

    def test_v0490_coordination_and_source(self):
        revision = "a8052491c7137236cccea7db6a213038a7f897df"
        # Compare published history to the PR base, before the first candidate mapping.
        baseline = "ba6e519787e12a8c7dbe0118b5acbe5864d10446"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{baseline}:installer/source-catalogs.json"]))
        self.assertEqual(44, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:44])
        entry = REGISTRY["catalogs"][44]
        self.assertEqual("0.49.0", entry["version"])
        self.assertEqual(revision, entry["reviewed_revision"])
        self.assertEqual(prior["catalogs"][-1]["core"], entry["core"])
        self.assertEqual(6, len(entry["groups"]))
        source = self.fixed_source(revision)
        self.assertEqual(entry, inventory.load_source(source, REGISTRY["catalogs"])[0])
        for resource in ("scripts/task_coordination.py", "scripts/loopctl.py",
                         "references/task-coordination.md", "SKILL.md"):
            path = f"skills/loop-engineering/{resource}"
            self.assertEqual((source / path).read_bytes(),
                             (source / "plugin/codex-dev-skills" / path).read_bytes())

    def test_v0490_roundtrip_from_v0480(self):
        self.assert_release_roundtrip(REGISTRY["catalogs"][43], REGISTRY["catalogs"][44], "0.48.0")

    def test_v0490_receipt_failure_restores_v0480(self):
        self.assert_receipt_fault_restores_tree(
            "0.48.0", REGISTRY["catalogs"][43]["reviewed_revision"],
            target_revision=REGISTRY["catalogs"][44]["reviewed_revision"],
        )

    def test_v0480_evidence_graph_and_source(self):
        revision = "63d3cafa67aafd940d62386f02d2775245976f70"
        # Compare published history to the PR base, before the first candidate mapping.
        baseline = "b98453054857c33d542923eb937b1fb90992d82a"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{baseline}:installer/source-catalogs.json"]))
        self.assertEqual(43, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:43])
        entry = REGISTRY["catalogs"][43]
        self.assertEqual("0.48.0", entry["version"])
        self.assertEqual(revision, entry["reviewed_revision"])
        self.assertEqual(prior["catalogs"][-1]["core"], entry["core"])
        self.assertEqual(6, len(entry["groups"]))
        source = self.fixed_source(revision)
        self.assertEqual(entry, inventory.load_source(source, REGISTRY["catalogs"])[0])
        for name in ("evidence_graph", "evidence_query", "evidence_sources",
                     "evidence_assessment", "evidencectl"):
            path = f"skills/loop-engineering/scripts/{name}.py"
            self.assertEqual((source / path).read_bytes(),
                             (source / "plugin/codex-dev-skills" / path).read_bytes())

    def test_v0480_roundtrip_from_v0470(self):
        self.assert_release_roundtrip(REGISTRY["catalogs"][42], REGISTRY["catalogs"][43], "0.47.0")

    def test_v0480_receipt_failure_restores_v0470(self):
        self.assert_receipt_fault_restores_tree(
            "0.47.0", REGISTRY["catalogs"][42]["reviewed_revision"],
            target_revision=REGISTRY["catalogs"][43]["reviewed_revision"],
        )

    def test_v0470_graph_and_source(self):
        revision = "339a7fc27c27a491d8b55b08f30ff8af3c71cf03"
        # Compare published history to the PR base, before the first candidate mapping.
        baseline = "ca8055a96c78450cdf42a98962e8710bb14f3c6c"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{baseline}:installer/source-catalogs.json"]))
        self.assertEqual(42, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:42])
        entry = REGISTRY["catalogs"][42]
        self.assertEqual("0.47.0", entry["version"])
        self.assertEqual(revision, entry["reviewed_revision"])
        source = self.fixed_source(revision)
        self.assertEqual(entry, inventory.load_source(source, REGISTRY["catalogs"])[0])
        self.assertEqual(prior["catalogs"][-1]["core"], entry["core"])
        for path in ("skills/loop-engineering/scripts/task_graph.py",
                     "policies/reusable-workflow-details.md", "policies/reusable-workflow-contract.md"):
            self.assertEqual((source / path).read_bytes(),
                             (source / "plugin/codex-dev-skills" / path).read_bytes())

    def test_v0470_roundtrip_from_v0461(self):
        self.assert_release_roundtrip(REGISTRY["catalogs"][41], REGISTRY["catalogs"][42], "0.46.1")

    def test_v0470_receipt_failure_restores_v0461(self):
        self.assert_receipt_fault_restores_tree(
            "0.46.1", REGISTRY["catalogs"][41]["reviewed_revision"],
            target_revision=REGISTRY["catalogs"][42]["reviewed_revision"],
        )

    def test_v0461_policy_and_source(self):
        revision = "6f671f28462662437cd028c0f6c1d5641a00713f"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(41, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:41])
        source = self.fixed_source(revision)
        entry = REGISTRY["catalogs"][41]
        self.assertEqual("0.46.1", entry["version"])
        self.assertEqual(revision, entry["reviewed_revision"])
        self.assertEqual(entry, inventory.load_source(source, REGISTRY["catalogs"])[0])
        old = prior["catalogs"][-1]
        self.assertEqual(old["core"], entry["core"])
        path = "policies/model-selection-policy.md"
        policy = (source / path).read_bytes()
        self.assertEqual(policy, (source / "plugin/codex-dev-skills" / path).read_bytes())
        self.assertIn(b"**xHigh**", policy)
        previous = old["reviewed_revision"]
        before = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{previous}:{path}"])
        gate = b"For a native child, consider"
        self.assertEqual(before[before.index(gate):], policy[policy.index(gate):])
        subprocess.run(["git", "-C", str(ROOT), "diff", "--exit-code",
                        previous, revision, "--", "agent-profiles"], check=True)

    def test_v0461_roundtrip_from_v0460(self):
        self.assert_release_roundtrip(REGISTRY["catalogs"][40], REGISTRY["catalogs"][41], "0.46.0")

    def test_v0461_receipt_failure_restores_v0460(self):
        self.assert_receipt_fault_restores_tree(
            "0.46.0", REGISTRY["catalogs"][40]["reviewed_revision"],
            target_revision=REGISTRY["catalogs"][41]["reviewed_revision"],
        )

    def test_v0460_review_checks_and_source(self):
        revision = "a721d279a7ebf5e6bb7b27ee17df1c8417876653"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(40, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:40])
        source = self.fixed_source(revision)
        entry = REGISTRY["catalogs"][40]
        self.assertEqual("0.46.0", entry["version"])
        self.assertEqual(revision, entry["reviewed_revision"])
        self.assertEqual(entry, inventory.load_source(source, REGISTRY["catalogs"])[0])
        self.assertEqual(prior["catalogs"][-1]["core"], entry["core"])
        policy = "policies/reusable-workflow-contract.md"
        self.assertIn("## Project Review Checks", (source / policy).read_text())
        for skill in ("code-review", "code-review-deep", "merge-review", "merge-review-deep", "project-orchestrator"):
            text = (source / "skills" / skill / "SKILL.md").read_text()
            self.assertIn("Project Review Checks", text)
            self.assertIn("orchestration/" + policy, text)

    def test_v0460_roundtrip_from_v0451(self):
        self.assert_release_roundtrip(REGISTRY["catalogs"][39], REGISTRY["catalogs"][40], "0.45.1")

    def test_v0460_receipt_failure_restores_v0451(self):
        self.assert_receipt_fault_restores_tree(
            "0.45.1", REGISTRY["catalogs"][39]["reviewed_revision"],
            target_revision=REGISTRY["catalogs"][40]["reviewed_revision"],
        )

    def test_v0451_preserves_prior_catalogs_and_binds_source(self):
        revision = "67e50b1f61970c4fdc9bc74bbef3d5a725ccbe4e"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(39, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:39])
        added = REGISTRY["catalogs"][39]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.45.1", added["version"])
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])
        self.assertEqual(prior["catalogs"][-1]["groups"], added["groups"])
        self.assertNotIn(added["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        selected, identity = inventory.load_source(self.fixed_source(revision), REGISTRY["catalogs"])
        self.assertEqual(added, selected)
        self.assertEqual(revision, identity["revision"])

    def test_v0451_roundtrip_from_v0450_release(self):
        self.assert_release_roundtrip(REGISTRY["catalogs"][38], REGISTRY["catalogs"][39], "0.45.0")

    def test_v0451_receipt_failure_restores_v0450(self):
        self.assert_receipt_fault_restores_tree(
            "0.45.0", REGISTRY["catalogs"][38]["reviewed_revision"],
            target_revision=REGISTRY["catalogs"][39]["reviewed_revision"],
        )

    def test_v0450_preserves_prior_catalogs_and_binds_source(self):
        revision = "521d93f6d330829009c70d1dc2a8341670de1565"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(38, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:38])
        added = REGISTRY["catalogs"][38]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.45.0", added["version"])
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])
        self.assertEqual(prior["catalogs"][-1]["groups"], added["groups"])
        self.assertNotIn(added["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        selected, identity = inventory.load_source(self.fixed_source(revision), REGISTRY["catalogs"])
        self.assertEqual(added, selected)
        self.assertEqual(revision, identity["revision"])

    def test_v0450_roundtrip_from_v0440_release(self):
        self.assert_v0450_roundtrip(REGISTRY["catalogs"][34])

    def test_v0450_roundtrip_from_role_defaults(self):
        self.assert_v0450_roundtrip(REGISTRY["catalogs"][37])

    def assert_v0450_roundtrip(self, old):
        self.assert_release_roundtrip(old, REGISTRY["catalogs"][38], "0.44.0")

    def assert_release_roundtrip(self, old, new, expected_old_version):
        self.assertEqual(expected_old_version, old["version"])
        prior = self.seed(old["version"], groups=list(old["groups"]),
                          snapshot_revision=old["reviewed_revision"])
        old_source = self.case / f"source-{old['reviewed_revision']}"
        new_source = self.fixed_source(new["reviewed_revision"])
        sentinel = self.home / ".codex/unmanaged-446.txt"
        sentinel.write_bytes(b"preserve")
        for source, entry in ((new_source, new), (old_source, old), (new_source, new)):
            with self.subTest(target=entry["reviewed_revision"]):
                before = self.snapshot()
                refused = self.run_installer("update", "codex-review-workflow", "--source", source)
                self.assertNotEqual(0, refused.returncode)
                self.assertIn("requires all managed groups", refused.stderr)
                self.assertEqual(before, self.snapshot())
                result = self.run_installer("update", "--all", "--source", source)
                self.assertEqual(0, result.returncode, result.stderr)
                receipt = inventory.read_receipt(self.receipt, REGISTRY["catalogs"], self.roots)
                self.assertEqual(prior["groups"], receipt["groups"])
                self.assertEqual(entry["reviewed_revision"], receipt["source"]["revision"])
                self.assertEqual(entry["catalog_sha256"], receipt["source"]["catalog_sha256"])
                inventory.check_payload(receipt["artifacts"], self.roots)
                self.assertEqual(b"preserve", sentinel.read_bytes())

    def test_v0450_receipt_failure_restores_v0440(self):
        self.assert_receipt_fault_restores_tree(
            "0.44.0", REGISTRY["catalogs"][34]["reviewed_revision"],
            target_revision=REGISTRY["catalogs"][38]["reviewed_revision"],
        )

    def test_v0440_preserves_prior_catalogs_and_binds_source(self):
        revision = "2cd8911d423341e338209691149cc668ab17e593"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(34, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:34])
        added = REGISTRY["catalogs"][34]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.44.0", added["version"])
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])
        self.assertEqual(prior["catalogs"][-1]["groups"], added["groups"])
        self.assertNotIn(added["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        selected, identity = inventory.load_source(self.fixed_source(revision), REGISTRY["catalogs"])
        self.assertEqual(added, selected)
        self.assertEqual(revision, identity["revision"])

    def test_v0440_roundtrip_from_v0430_release_payload(self):
        old, new = (REGISTRY["catalogs"][i] for i in (31, 34))
        self.assertEqual("61d156bcff3d195331ae0bbc714e201f1c60d106", old["reviewed_revision"])
        prior = self.seed("0.43.0", snapshot_revision=old["reviewed_revision"])
        old_source = self.case / f"source-{old['reviewed_revision']}"
        sentinel = self.home / ".agents/skills/unmanaged-432/notes.txt"
        sentinel.parent.mkdir()
        sentinel.write_bytes(b"preserve")
        for source, entry in ((self.fixed_source(new["reviewed_revision"]), new), (old_source, old)):
            with self.subTest(target=entry["version"]):
                before = self.snapshot()
                refused = self.run_installer("update", "codex-review-workflow", "--source", source)
                self.assertNotEqual(0, refused.returncode)
                self.assertIn("requires all managed groups", refused.stderr)
                self.assertEqual(before, self.snapshot())
                result = self.run_installer("update", "--orchestrated", "--source", source)
                self.assertEqual(0, result.returncode, result.stderr)
                receipt = inventory.read_receipt(self.receipt, REGISTRY["catalogs"], self.roots)
                self.assertEqual(prior["groups"], receipt["groups"])
                self.assertEqual(entry["reviewed_revision"], receipt["source"]["revision"])
                self.assertEqual(entry["catalog_sha256"], receipt["source"]["catalog_sha256"])
                inventory.check_payload(receipt["artifacts"], self.roots)
                self.assertEqual(b"preserve", sentinel.read_bytes())

    def test_v0440_receipt_failure_restores_v0430(self):
        self.assert_receipt_fault_restores_tree(
            "0.43.0", "61d156bcff3d195331ae0bbc714e201f1c60d106",
            target_revision="2cd8911d423341e338209691149cc668ab17e593",
        )

    def test_v0430_preserves_prior_catalogs_and_binds_source(self):
        revision = "61d156bcff3d195331ae0bbc714e201f1c60d106"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(31, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:31])
        added = REGISTRY["catalogs"][31]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.43.0", added["version"])
        self.assertEqual(prior["catalogs"][-1]["core"], added["core"])
        self.assertEqual(prior["catalogs"][-1]["groups"], added["groups"])
        self.assertNotIn(added["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        selected, identity = inventory.load_source(self.fixed_source(revision), REGISTRY["catalogs"])
        self.assertEqual(added, selected)
        self.assertEqual(revision, identity["revision"])

    def test_v0430_roundtrip_from_v0420_release_payload(self):
        old, new = (REGISTRY["catalogs"][i] for i in (27, 31))
        self.assertEqual("498bd43a8db7f7925a2e090f8e45f439de7591a6", old["reviewed_revision"])
        prior = self.seed("0.42.0", snapshot_revision=old["reviewed_revision"])
        old_source = self.case / f"source-{old['reviewed_revision']}"
        sentinel = self.home / ".agents/skills/unmanaged-425/notes.txt"
        sentinel.parent.mkdir()
        sentinel.write_bytes(b"preserve")
        for source, entry in ((self.fixed_source(new["reviewed_revision"]), new), (old_source, old)):
            with self.subTest(target=entry["version"]):
                before = self.snapshot()
                refused = self.run_installer("update", "codex-review-workflow", "--source", source)
                self.assertNotEqual(0, refused.returncode)
                self.assertIn("requires all managed groups", refused.stderr)
                self.assertEqual(before, self.snapshot())
                result = self.run_installer("update", "--orchestrated", "--source", source)
                self.assertEqual(0, result.returncode, result.stderr)
                receipt = inventory.read_receipt(self.receipt, REGISTRY["catalogs"], self.roots)
                self.assertEqual(prior["groups"], receipt["groups"])
                self.assertEqual(entry["reviewed_revision"], receipt["source"]["revision"])
                self.assertEqual(entry["catalog_sha256"], receipt["source"]["catalog_sha256"])
                inventory.check_payload(receipt["artifacts"], self.roots)
                self.assertEqual(b"preserve", sentinel.read_bytes())

    def test_issue430_delegation_mapping(self):
        revision = "7e3e2186838ae7f6cab33c5fef4c8aa0053089a1"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(33, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:33])
        old, new = REGISTRY["catalogs"][32:34]
        self.assertEqual(revision, new["reviewed_revision"])
        self.assertEqual(old["version"], new["version"])
        self.assertEqual(old["core"], new["core"])
        self.assertNotIn(new["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        source = self.fixed_source(revision)
        self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])
        expected = json.loads(json.dumps(old["groups"]))
        changed = set()
        for group in expected.values():
            for artifact in group["artifacts"]:
                for path, record in artifact["files"].items():
                    relative = Path(artifact["source"]) / path
                    digest = hashlib.sha256((source / relative).read_bytes()).hexdigest()
                    if digest != record["sha256"]:
                        changed.add(relative.as_posix())
                        record["sha256"] = digest
        self.assertEqual(expected, new["groups"])
        self.assertEqual(changed, {
            "policies/reusable-workflow-contract.md",
            "templates/orchestration/agent-task-brief.template.md",
        })

    def test_issue430_same_version_roundtrip(self):
        self.assert_core_transition("0.43.0", "9a594299e69dc1c9ffeaef377900fb77819a6cfb", 31,
                                    target_revision="7e3e2186838ae7f6cab33c5fef4c8aa0053089a1", check_partial=True)

    def test_issue430_receipt_failure_restores_tree(self):
        self.assert_receipt_fault_restores_tree(
            "0.43.0", "9a594299e69dc1c9ffeaef377900fb77819a6cfb",
            target_revision="7e3e2186838ae7f6cab33c5fef4c8aa0053089a1",
        )

    def test_issue428_recovery_mapping(self):
        revision = "9a594299e69dc1c9ffeaef377900fb77819a6cfb"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(32, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:32])
        old, new = REGISTRY["catalogs"][31:33]
        self.assertEqual(revision, new["reviewed_revision"])
        self.assertEqual(old["version"], new["version"])
        self.assertEqual(old["core"], new["core"])
        self.assertNotIn(new["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        source = self.fixed_source(revision)
        self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])
        expected = json.loads(json.dumps(old["groups"]))
        changed = set()
        for group in expected.values():
            for artifact in group["artifacts"]:
                for path, record in artifact["files"].items():
                    relative = Path(artifact["source"]) / path
                    digest = hashlib.sha256((source / relative).read_bytes()).hexdigest()
                    if digest != record["sha256"]:
                        changed.add(relative.as_posix())
                        record["sha256"] = digest
        self.assertEqual(expected, new["groups"])
        self.assertEqual(changed, {
            "docs/guides/local-model-mapping.md",
            "skills/cli-session-handoff/references/app-server.md",
            "skills/cli-session-handoff/scripts/app_server_handoff.py",
            "skills/loop-engineering/scripts/agent_routing.py",
            "skills/loop-engineering/scripts/loopctl.py",
            "skills/loop-engineering/scripts/model_failover.py",
        })

    def test_issue428_same_version_roundtrip(self):
        self.assert_core_transition("0.43.0", "61d156bcff3d195331ae0bbc714e201f1c60d106", 31,
                                    target_revision="9a594299e69dc1c9ffeaef377900fb77819a6cfb")

    def test_issue428_receipt_failure_restores_tree(self):
        self.assert_receipt_fault_restores_tree("0.43.0", "61d156bcff3d195331ae0bbc714e201f1c60d106")

    def test_issue423_recipient_mapping(self):
        revision = "82ae4b9e6dd77be09eb6ca3389b21cdfc5e67f44"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(30, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:30])
        old, new = REGISTRY["catalogs"][29:31]
        self.assertEqual(revision, new["reviewed_revision"])
        self.assertEqual(old["version"], new["version"])
        self.assertEqual(old["core"], new["core"])
        self.assertNotIn(new["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        source = self.fixed_source(revision)
        self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])
        expected = json.loads(json.dumps(old["groups"]))
        changed = set()
        for group in expected.values():
            for artifact in group["artifacts"]:
                for path, record in artifact["files"].items():
                    relative = Path(artifact["source"]) / path
                    digest = hashlib.sha256((source / relative).read_bytes()).hexdigest()
                    if digest != record["sha256"]:
                        changed.add(relative.as_posix())
                        record["sha256"] = digest
        self.assertEqual(expected, new["groups"])
        self.assertEqual(changed, {
            "policies/context-continuity-policy.md",
            "skills/cli-session-handoff/references/fresh-continuation.md",
            "skills/desktop-thread-delegation/references/fresh-rollover.md",
            "skills/project-orchestrator/SKILL.md",
        })

    def test_issue423_same_version_roundtrip(self):
        self.assert_core_transition("0.42.0", "9692b8cb061a182ca3dc705f960f64e005bc8a41", 31,
                                    target_revision="82ae4b9e6dd77be09eb6ca3389b21cdfc5e67f44")

    def test_issue423_receipt_failure_restores_tree(self):
        self.assert_receipt_fault_restores_tree("0.42.0", "9692b8cb061a182ca3dc705f960f64e005bc8a41")

    def test_issue421_handoff_mapping(self):
        revision = "9692b8cb061a182ca3dc705f960f64e005bc8a41"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(29, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:29])
        old, new = REGISTRY["catalogs"][28:30]
        self.assertEqual(revision, new["reviewed_revision"])
        self.assertEqual("0.42.0", new["version"])
        self.assertNotIn(new["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        self.assertEqual(old["core"], new["core"])
        source = self.fixed_source(revision)
        self.assertEqual(new, inventory.load_source(source, REGISTRY["catalogs"])[0])
        expected = json.loads(json.dumps(old["groups"]))
        changed = set()
        for group in expected.values():
            for artifact in group["artifacts"]:
                for path, record in artifact["files"].items():
                    relative = Path(artifact["source"]) / path
                    digest = hashlib.sha256((source / relative).read_bytes()).hexdigest()
                    if digest != record["sha256"]:
                        changed.add(relative.as_posix())
                        record["sha256"] = digest
        self.assertEqual(expected, new["groups"])
        self.assertEqual(changed, {
            "policies/context-continuity-policy.md",
            "skills/cli-session-handoff/references/fresh-continuation.md",
            "skills/cli-session-handoff/scripts/cli_session_handoff.py",
            "skills/desktop-thread-delegation/references/fresh-rollover.md",
            "skills/loop-engineering/scripts/context_continuity.py",
            "skills/loop-engineering/scripts/loopctl.py",
            "skills/project-orchestrator/SKILL.md",
            "skills/task-continuation/SKILL.md",
            "templates/orchestration/context-continuity.template.yaml",
            "templates/orchestration/current-task-summary.template.md",
            "templates/orchestration/implementation-plan.template.md",
            "templates/orchestration/loop-handoff-prompt.template.md",
            "templates/orchestration/next-session-prompt.template.md",
            "templates/orchestration/task-continuation-report.template.md",
        })

    def test_issue421_same_version_roundtrip(self):
        self.assert_core_transition("0.42.0", "076f02918b776e19ddd795e4c7e2d9a555ee5aa9", 31,
                                    target_revision="9692b8cb061a182ca3dc705f960f64e005bc8a41")

    def test_issue421_receipt_failure_restores_tree(self):
        self.assert_receipt_fault_restores_tree("0.42.0", "076f02918b776e19ddd795e4c7e2d9a555ee5aa9")

    def test_issue419_mapping_only_changes_gitnexus_payload(self):
        revision = "076f02918b776e19ddd795e4c7e2d9a555ee5aa9"
        prior = json.loads(subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{revision}:installer/source-catalogs.json"]))
        self.assertEqual(28, len(prior["catalogs"]))
        self.assertEqual(prior["catalogs"], REGISTRY["catalogs"][:28])
        old, added = REGISTRY["catalogs"][27:29]
        self.assertEqual(revision, added["reviewed_revision"])
        self.assertEqual("0.42.0", added["version"])
        self.assertNotIn(added["catalog_sha256"], [c["catalog_sha256"] for c in prior["catalogs"]])
        self.assertEqual(old["core"], added["core"])
        expected = json.loads(json.dumps(old["groups"]))
        artifact = next(a for a in expected["codex-delivery-workflow"]["artifacts"]
                        if a["source"] == "skills/loop-engineering")
        source = self.fixed_source(revision)
        for path in ("references/gitnexus-runtime.md", "scripts/gitnexus_adapter.py", "scripts/gitnexus_hook.py"):
            digest = hashlib.sha256((source / artifact["source"] / path).read_bytes()).hexdigest()
            self.assertNotEqual(digest, artifact["files"][path]["sha256"])
            artifact["files"][path]["sha256"] = digest
        self.assertEqual(expected, added["groups"])
        self.assertEqual(added, inventory.load_source(source, REGISTRY["catalogs"])[0])

    def test_issue419_same_version_update_and_rollback(self):
        old, new = REGISTRY["catalogs"][27:29]
        prior = self.seed(old["version"], groups=list(old["groups"]), snapshot_revision=old["reviewed_revision"])
        old_source = self.case / f"source-{old['reviewed_revision']}"
        sentinel = self.home / ".agents/skills/unmanaged-419/notes.txt"
        sentinel.parent.mkdir()
        sentinel.write_bytes(b"preserve")
        profiles = self.home / ".codex/agents"
        protected = {p: p.read_bytes() for p in profiles.glob("*.toml")}
        self.assertTrue(protected)
        for source, entry in ((self.fixed_source(new["reviewed_revision"]), new), (old_source, old)):
            before = self.snapshot()
            refused = self.run_installer("update", "codex-delivery-workflow", "--source", source)
            self.assertNotEqual(0, refused.returncode)
            self.assertIn("requires all managed groups", refused.stderr)
            self.assertEqual(before, self.snapshot())
            result = self.run_installer("update", "--all", "--source", source)
            self.assertEqual(0, result.returncode, result.stderr)
            receipt = json.loads(self.receipt.read_text())
            self.assertEqual(entry["catalog_sha256"], receipt["source"]["catalog_sha256"])
            self.assertEqual(entry["reviewed_revision"], receipt["source"]["revision"])
            self.assertEqual(b"preserve", sentinel.read_bytes())
            self.assertEqual(protected, {p: p.read_bytes() for p in profiles.glob("*.toml")})
            self.assertEqual(prior["groups"], receipt["groups"])
            self.assertEqual(prior["source"]["core"], receipt["source"]["core"])
            for path in ("references/gitnexus-runtime.md", "scripts/gitnexus_adapter.py", "scripts/gitnexus_hook.py"):
                self.assertEqual((source / "skills/loop-engineering" / path).read_bytes(),
                                 (self.home / ".agents/skills/loop-engineering" / path).read_bytes())

    def test_issue419_receipt_failure_restores_tree(self):
        self.assert_receipt_fault_restores_tree("0.42.0", "498bd43a8db7f7925a2e090f8e45f439de7591a6")

    def test_v0411_to_current_roundtrip_preserves_payload_core_profiles_and_unmanaged(self):
        self.assert_core_transition("0.41.1", "8ac16b5616a185c2a999712cf1b059c0aac13fec", 31)

    def test_superseded_v0412_payload_is_rejected_despite_identical_catalog(self):
        added = REGISTRY["catalogs"][22]
        old_source = self.fixed_source(added["reviewed_revision"])
        subprocess.run(["git", "-C", str(old_source), "checkout", "--quiet", "--detach",
                        "c25a2c7ea30a3f0f1766fa5734d5344be4dbb578"], check=True, capture_output=True)
        raw = (old_source / "catalog.yaml").read_bytes()
        self.assertEqual(added["catalog_sha256"], hashlib.sha256(raw).hexdigest())
        with self.assertRaisesRegex(ValueError, "source payload differs from reviewed catalog"):
            inventory.load_source(old_source, REGISTRY["catalogs"])

    def test_v0411_to_current_receipt_fault_restores_exact_tree(self):
        self.assert_receipt_fault_restores_tree("0.41.1", "8ac16b5616a185c2a999712cf1b059c0aac13fec")

    def test_v0412_release_to_current_roundtrip_preserves_runtime_core_profiles_and_unmanaged(self):
        self.assert_core_transition("0.41.2", "5e1b8e98228968973f5aeaf5a15ab14d98e4e55f", 31)

    def test_v0412_adapter_to_current_roundtrip_preserves_runtime_core_profiles_and_unmanaged(self):
        self.assert_core_transition("0.41.2", "2bbb8af162df9fa9797014e19d60b0d43051e72e", 31)

    def test_v0412_release_to_current_receipt_fault_restores_exact_tree(self):
        self.assert_receipt_fault_restores_tree("0.41.2", "5e1b8e98228968973f5aeaf5a15ab14d98e4e55f")

    def test_v0412_adapter_to_current_receipt_fault_restores_exact_tree(self):
        self.assert_receipt_fault_restores_tree("0.41.2", "2bbb8af162df9fa9797014e19d60b0d43051e72e")

    def assert_receipt_fault_restores_tree(self, version, revision, *, target_revision=None):
        catalog = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == revision)
        self.seed(version, groups=list(catalog["groups"]), snapshot_revision=revision)
        sibling = self.home / ".agents/skills/unmanaged-receipt-rollback/notes.txt"
        sibling.parent.mkdir(parents=True, exist_ok=True)
        sibling.write_bytes(b"unmanaged release fixture; preserve\n")
        sibling.chmod(0o600)
        overrides = self.fake_mv("receipt")
        source_args = ("--source", self.fixed_source(target_revision)) if target_revision else ()
        before = self.snapshot()
        result = self.run_installer("update", "--all", *source_args, overrides=overrides)
        self.assertNotEqual(0, result.returncode, result.stdout)
        self.assertIn("injected-receipt", result.stderr, "receipt fault seam was not reached")
        self.assertEqual(before, self.snapshot())
        self.assert_version(version)

    def test_v041_release_to_current_roundtrip_preserves_payload_core_profiles_and_unmanaged(self):
        self.assert_core_transition("0.41.0", "3398b4cf3d4b17efb246f9655385fdb067a857c6", 31)

    def test_v041_adapter_to_current_roundtrip_preserves_payload_core_profiles_and_unmanaged(self):
        self.assert_core_transition("0.41.0", "ae94d548d64bf44bc8d0abd8896ee3c0229105fc", 31)

    def test_v041_adapter_to_current_receipt_fault_restores_exact_tree(self):
        revision = "ae94d548d64bf44bc8d0abd8896ee3c0229105fc"
        catalog = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == revision)
        self.seed("0.41.0", groups=list(catalog["groups"]), snapshot_revision=revision)
        sibling = self.home / ".agents/skills/unmanaged-v0411-release/notes.txt"
        sibling.parent.mkdir(parents=True, exist_ok=True)
        sibling.write_bytes(b"unmanaged release fixture; preserve\n")
        sibling.chmod(0o600)
        overrides = self.fake_mv("receipt")
        before = self.snapshot()
        result = self.run_installer("update", "--all", overrides=overrides)
        self.assertNotEqual(0, result.returncode, result.stdout)
        self.assertIn("injected-receipt", result.stderr, "receipt fault seam was not reached")
        self.assertEqual(before, self.snapshot())
        self.assert_version("0.41.0")

    def test_current_source_identity_records_actual_head_separately_from_reviewed_payload(self):
        selected, identity = inventory.load_source(ROOT, REGISTRY["catalogs"])
        actual_head = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"]).decode().strip()
        self.assertEqual(actual_head, identity["revision"])
        self.assertEqual(CURRENT_CATALOG_DIGEST, identity["catalog_sha256"])
        self.assertEqual(CURRENT_CATALOGS[0]["reviewed_revision"], selected["reviewed_revision"])

    def test_v041_adapter_roundtrip_requires_all_preserves_profiles_and_unmanaged_data(self):
        old_revision = "3398b4cf3d4b17efb246f9655385fdb067a857c6"
        new_revision = "ae94d548d64bf44bc8d0abd8896ee3c0229105fc"
        old = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == old_revision)
        new = next(c for c in REGISTRY["catalogs"] if c["reviewed_revision"] == new_revision)
        self.assertEqual(old["version"], new["version"])
        prior = self.seed("0.41.0", groups=list(old["groups"]), snapshot_revision=old_revision)
        old_source = self.case / f"source-{old_revision}"
        new_source = self.fixed_source(new_revision)
        template_root = self.home / ".codex/templates"
        protected_roots = [template_root / "orchestration/core", self.home / ".codex/agents"]
        core_lock = template_root / "orchestration/core.lock.json"
        sibling = self.home / ".agents/skills/unmanaged-adapter/notes.txt"
        sibling.parent.mkdir(parents=True)
        sibling.write_bytes(b"preserve unrelated adapter data\n")
        sibling.chmod(0o600)

        def protected_snapshot():
            paths = [core_lock]
            for root in protected_roots:
                paths.extend([root, *root.rglob("*")])
            return {path.relative_to(self.home).as_posix():
                    (path.lstat().st_mode, path.read_bytes() if path.is_file() else None)
                    for path in paths}

        protected = protected_snapshot()
        payload_paths = {
            "docs/native-runtime-capabilities.md": template_root / "docs/native-runtime-capabilities.md",
            "skills/desktop-project-delivery/references/current-worktree.md":
                self.home / ".agents/skills/desktop-project-delivery/references/current-worktree.md",
            "skills/desktop-thread-delegation/references/create-fork.md":
                self.home / ".agents/skills/desktop-thread-delegation/references/create-fork.md",
            "skills/desktop-thread-delegation/references/observe-handoff.md":
                self.home / ".agents/skills/desktop-thread-delegation/references/observe-handoff.md",
        }
        for source, catalog in ((new_source, new), (old_source, old)):
            with self.subTest(revision=catalog["reviewed_revision"]):
                before = self.snapshot()
                refused = self.run_installer("update", "shared-review-gates", "--source", source)
                self.assertNotEqual(0, refused.returncode)
                self.assertIn("requires all managed groups", refused.stderr)
                self.assertEqual(before, self.snapshot())
                result = self.run_installer("update", "--all", "--source", source)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assert_version("0.41.0")
                receipt = json.loads(self.receipt.read_text())
                self.assertEqual(catalog["catalog_sha256"], receipt["source"]["catalog_sha256"])
                self.assertEqual(catalog["reviewed_revision"], receipt["source"]["revision"])
                self.assertEqual(prior["groups"], receipt["groups"])
                self.assertIn("codex-agent-profiles", receipt["groups"])
                self.assertEqual(prior["source"]["core"], receipt["source"]["core"])
                self.assertEqual(protected, protected_snapshot())
                self.assertEqual(b"preserve unrelated adapter data\n", sibling.read_bytes())
                self.assertEqual(0o600, sibling.stat().st_mode & 0o777)
                for path, target in payload_paths.items():
                    self.assertEqual((source / path).read_bytes(), target.read_bytes())

    def test_custom_extra_and_exec_drift_are_preserved_even_force_and_uninstall(self):
        self.seed()
        target = self.home / ".agents/skills/code-review/SKILL.md"
        target.write_text("custom")
        before = self.snapshot()
        for command in (("update", "--all", "--force"), ("uninstall", "--all", "--yes")):
            result = self.run_installer(*command)
            self.assertNotEqual(0, result.returncode)
            self.assertEqual(before, self.snapshot())
        target.write_bytes((self.old / "skills/code-review/SKILL.md").read_bytes())
        target.chmod(target.stat().st_mode ^ 0o100)
        before = self.snapshot()
        self.assertNotEqual(0, self.run_installer("update", "--all").returncode)
        self.assertEqual(before, self.snapshot())

    def test_extra_skill_files_and_unknown_identical_targets_are_not_adopted(self):
        self.seed()
        (self.home / ".agents/skills/code-review/notes.pyc").write_text("unknown")
        before = self.snapshot()
        self.assertNotEqual(0, self.run_installer("update", "--all", "--force").returncode)
        self.assertEqual(before, self.snapshot())
        self.receipt.unlink()
        result = self.run_installer("install", "--all")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("unmanaged existing", result.stderr)

    def test_legacy_bootstrap_requires_receipt_and_exact_prior_source(self):
        self.seed(legacy=True)
        before = self.snapshot()
        result = self.run_installer("update", "--all", "--previous-source", self.old)
        self.assertNotEqual(0, result.returncode, result.stderr)
        self.assertIn("no verifiable target-root binding", result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_apply_and_receipt_failure_restore_payload_and_receipts(self):
        self.seed()
        for mode in ("apply", "later", "history-receipt", "receipt", "exdev", "signal"):
            with self.subTest(mode=mode):
                overrides = self.fake_mv(mode)
                before = self.snapshot()
                result = self.run_installer("update", "--all", overrides=overrides)
                self.assertIn("injected", result.stderr, "fault seam was not reached")
                if mode == "signal" and result.returncode == 0:
                    # Signals inside rename critical sections are intentionally
                    # ignored; a complete verified commit is also consistent.
                    self.assert_version(CURRENT_VERSION)
                else:
                    self.assertNotEqual(0, result.returncode, result.stdout)
                    self.assertEqual(before, self.snapshot(), result.stderr)
                shutil.rmtree(self.case / "fake-bin")

    def test_downgrade_retirement_failure_restores_all_files(self):
        self.seed(CURRENT_VERSION)
        overrides = self.fake_mv("retire")
        before = self.snapshot()
        result = self.run_installer("update", "--all", "--source", self.old, overrides=overrides)
        self.assertNotEqual(0, result.returncode)
        self.assertEqual(before, self.snapshot(), result.stderr)

    def test_failed_restore_retains_originals_outside_discovery(self):
        self.seed()
        overrides = self.fake_mv("restore")
        result = self.run_installer("update", "--all", overrides=overrides)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("CRITICAL", result.stderr)
        backups = list((self.state / "backups/v1").rglob("*.bak"))
        self.assertTrue(backups)
        for backup in backups:
            self.assertFalse(backup.is_relative_to(self.home / ".agents/skills"))

    def test_known_discovery_state_and_reverse_alias_are_rejected(self):
        for suffix in (".agents/skills", ".codex/plugins", ".grok/skills", ".grok/commands", ".grok/plugins", ".grok/bundled/skills", ".cursor/skills"):
            with self.subTest(suffix=suffix):
                result = self.run_installer("install", "shared-review-gates", overrides=dict(XDG_STATE_HOME=str(self.home / suffix / "state")))
                self.assertNotEqual(0, result.returncode)
                self.assertIn("discovery root", result.stderr)
        skills = self.home / ".agents/skills"
        skills.mkdir(parents=True)
        self.state.parent.mkdir()
        (skills / "state-alias").symlink_to(self.state.parent, target_is_directory=True)
        result = self.run_installer("install", "shared-review-gates")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("unresolved skill source alias", result.stderr)

    def test_uninstall_uses_owned_inventory_and_preserves_siblings(self):
        self.seed()
        sibling = self.home / ".agents/skills/other"
        sibling.mkdir()
        (sibling / "notes.txt").write_text("preserve")
        result = self.run_installer("uninstall", "--all", "--yes")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([], json.loads(self.receipt.read_text())["groups"])
        self.assertEqual("preserve", (sibling / "notes.txt").read_text())

    def test_receipt_parser_rejects_duplicate_and_path_traversal_without_writes(self):
        self.seed()
        self.receipt.write_text('{"schema":1,"schema":1}')
        before = self.snapshot()
        result = self.run_installer("update", "--all")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("duplicate JSON", result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_partial_cross_version_scope_requires_all(self):
        self.seed()
        before = self.snapshot()
        result = self.run_installer("update", "codex-review-workflow")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("requires all managed groups", result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_same_version_install_and_update_are_safe_noops(self):
        self.seed(CURRENT_VERSION)
        for command in ("install", "update"):
            result = self.run_installer(command, "--all")
            self.assertEqual(0, result.returncode, result.stderr)
            self.assert_version(CURRENT_VERSION)

    def test_verified_identity_drift_during_state_probe_is_preserved(self):
        self.seed()
        target = self.home / ".agents/skills/code-review/SKILL.md"
        overrides = {**self.fake_mv("drift"), "DRIFT_TARGET": str(target)}
        receipt_before = self.receipt.read_bytes()
        result = self.run_installer("update", "--all", overrides=overrides)
        self.assertNotEqual(0, result.returncode)
        self.assertEqual("late custom bytes", target.read_text())
        self.assertEqual(receipt_before, self.receipt.read_bytes())
        self.assertIn("Verified installed identity changed", result.stderr)

    def test_wrong_repository_revision_groups_and_paths_are_rejected(self):
        receipt = self.seed()
        for mutation in (lambda r: r["source"].update(repository="other/repo"),
                         lambda r: r["source"].update(revision="main"),
                         lambda r: r["groups"].append(r["groups"][0]),
                         lambda r: r["artifacts"][0].update(relative="../outside")):
            value = json.loads(json.dumps(receipt))
            mutation(value)
            self.receipt.write_text(json.dumps(value))
            before = self.snapshot()
            result = self.run_installer("update", "--all")
            self.assertNotEqual(0, result.returncode)
            self.assertEqual(before, self.snapshot())

    def test_unknown_core_file_blocks_downgrade(self):
        self.seed(CURRENT_VERSION)
        extra = self.home / ".codex/templates/orchestration/core/notes.txt"
        extra.write_text("preserve unknown Core note")
        before = self.snapshot()
        result = self.run_installer("update", "--all", "--source", self.old)
        self.assertNotEqual(0, result.returncode)
        self.assertEqual(before, self.snapshot())

    def test_custom_target_reverse_alias_is_rejected(self):
        skills = self.case / "project/skills"
        skills.mkdir(parents=True)
        self.state.parent.mkdir()
        (skills / "state-alias").symlink_to(self.state.parent, target_is_directory=True)
        result = self.run_installer("install", "shared-review-gates", overrides=dict(
            CODEX_SKILLS_DIR=str(skills), CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS="YES"))
        self.assertNotEqual(0, result.returncode)
        self.assertIn("unresolved skill source alias", result.stderr)

    def test_ownership_receipt_drift_during_state_probe_is_preserved(self):
        self.seed()
        overrides = {**self.fake_mv("drift"), "DRIFT_TARGET": str(self.receipt)}
        before_payload = (self.home / ".agents/skills/code-review/SKILL.md").read_bytes()
        result = self.run_installer("update", "--all", overrides=overrides)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("Verified receipt identity changed", result.stderr)
        self.assertEqual("late custom bytes", self.receipt.read_text())
        self.assertEqual(before_payload, (self.home / ".agents/skills/code-review/SKILL.md").read_bytes())

    def test_rollback_identity_drift_preserves_custom_and_official_original(self):
        self.seed()
        original = (self.old / "skills/closure-triage/SKILL.md").read_bytes()
        result = self.run_installer("update", "--all", overrides=self.fake_mv("drift-rollback"))
        self.assertNotEqual(0, result.returncode)
        self.assertIn("injected-later", result.stderr)
        self.assertIn("CRITICAL", result.stderr)
        self.assertEqual("custom concurrent edit", (self.home / ".agents/skills/closure-triage/SKILL.md").read_text())
        backups = list((self.state / "backups/v1").rglob("closure-triage.bak"))
        self.assertEqual(1, len(backups))
        self.assertEqual(original, (backups[0] / "SKILL.md").read_bytes())

    def test_receipt_restore_failure_preserves_original_receipt(self):
        self.seed()
        history = (self.state / "installed.jsonl").read_bytes()
        result = self.run_installer("update", "--all", overrides=self.fake_mv("restore-receipt"))
        self.assertNotEqual(0, result.returncode)
        self.assertIn("injected-receipt-restore", result.stderr)
        self.assertIn("CRITICAL", result.stderr)
        originals = list(self.state.glob(".codex-dev-skills.installed.jsonl.receipt.*/original"))
        self.assertEqual(1, len(originals))
        self.assertEqual(history, originals[0].read_bytes())

    def test_signals_during_artifact_and_receipt_restore_do_not_reenter_rollback(self):
        self.seed()
        for mode, signal in (("signal-restore", "INT"), ("signal-restore", "HUP"), ("signal-receipt-restore", "TERM")):
            with self.subTest(mode=mode, signal=signal):
                overrides = {**self.fake_mv(mode), "FAIL_SIGNAL": signal}
                before = self.snapshot()
                result = self.run_installer("update", "--all", overrides=overrides)
                self.assertNotEqual(0, result.returncode)
                self.assertIn("injected-signal", result.stderr)
                self.assertEqual(before, self.snapshot(), result.stderr)
                shutil.rmtree(self.case / "fake-bin")

    def test_cooperating_concurrent_update_respects_one_lock(self):
        self.seed()
        marker = self.case / "held"
        overrides = {**self.fake_mv("hold"), "HOLD_MARKER": str(marker)}
        process = subprocess.Popen(["bash", str(ROOT / "install.sh"), "update", "--all"], cwd=ROOT,
                                   env={**self.env, **overrides}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 40
            while not marker.exists() and process.poll() is None and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertTrue(marker.exists(), "lock-hold fault seam not reached")
            result = self.run_installer("update", "--all")
            self.assertNotEqual(0, result.returncode)
            self.assertIn("lock already exists", result.stderr)
            stdout, stderr = process.communicate(timeout=90)
            self.assertEqual(0, process.returncode, stderr)
            self.assert_version(CURRENT_VERSION)
        finally:
            if process.poll() is None:
                process.terminate()
                process.communicate(timeout=30)
