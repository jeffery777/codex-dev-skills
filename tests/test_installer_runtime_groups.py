from __future__ import annotations

import ast
import json
import contextlib
import errno
import hashlib
import io
import os
import pathlib
import re
import shutil
import stat
import subprocess
import tempfile
import time
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "install.sh"
INSTALLER_VERSION = re.search(
    r'^VERSION="([^"]+)"$', INSTALLER.read_text(encoding="utf-8"), re.MULTILINE
).group(1)
INSTALLER_ENV_OVERRIDES = (
    "CODEX_CLI",
    "CODEX_SKILLS_DIR",
    "CODEX_TEMPLATES_DIR",
    "CODEX_CUSTOM_AGENTS_DIR",
    "CODEX_DEV_SKILLS_ALLOW_CUSTOM_TARGETS",
    "CODEX_DEV_SKILLS_TARGET",
)



from tests.test_installer_source_integrity import CURRENT_CATALOGS, CURRENT_VERSION, InstallerFixture, inventory


def tree_snapshot(*roots: pathlib.Path) -> tuple[tuple[str, str, int, bytes], ...]:
    entries: list[tuple[str, str, int, bytes]] = []
    for root in roots:
        if not root.exists() and not root.is_symlink():
            continue
        candidates = [root, *sorted(root.rglob("*"))]
        for path in candidates:
            metadata = path.lstat()
            kind = "link" if path.is_symlink() else "dir" if path.is_dir() else "file"
            payload = path.read_bytes() if kind == "file" else b""
            entries.append(
                (str(path), kind, stat.S_IMODE(metadata.st_mode), payload)
            )
    return tuple(entries)


class InstallerBoundaryUnitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = pathlib.Path(self.temporary.name).resolve()

    def test_description_scalars_keep_a_single_top_level_name(self):
        skill = self.root / "SKILL.md"
        for scalar in (">", ">-", ">+", "|", "|-", "|+"):
            for header in (f"name: one\ndescription: {scalar}\n  title\n\n    name: text",
                           f"description: {scalar} # comment\n  title\n  more: words\nname: one"):
                skill.write_bytes(("\ufeff---\n" + header + "\n---\n").replace("\n", "\r\n").encode())
                self.assertEqual("one", inventory.declared_skill(skill))
        for value in (r'"say \"hello\" and \\n" # note', r'"\u00e9"'):
            skill.write_text(f"---\nname: one\ndescription: {value}\n---\n")
            self.assertEqual("one", inventory.declared_skill(skill))
        for header in ("description: >\n  name: hidden", "name: one\ndescription: |\n  a\nname: hidden",
                       "name: one\ndescription: >-\n  a\ndescription: duplicate",
                       "name: one\ndescription: >\n   first\n  bad", "name: one\ndescription: |\n\ttext",
                       "name: one\ndescription: >\ntext", "name: one\ndescription: |",
                       "name: one\ndescription: >2\n  text", 'name: one\ndescription: "text" name: hidden',
                       "name: one\nother: >\n  a", "name: one\ndescription: >\n  a\x00b"):
            with self.subTest(header=header), self.assertRaises(ValueError):
                skill.write_text(f"---\n{header}\n---\n")
                inventory.declared_skill(skill)

    def test_slash_in_nested_metadata_is_limited_to_short_description(self):
        skill = self.root / "SKILL.md"
        for header in ("description: local/team", "metadata:\n  short-description: Install from openai/skills"):
            with self.subTest(header=header):
                skill.write_text(f"---\nname: sample\n{header}\n---\n")
                self.assertEqual("sample", inventory.declared_skill(skill))

        for header in (
            "name: local/team",
            "name: sample\n  short-description: a/b",
            "name: sample\nother:\n  short-description: a/b",
            "name: sample\nmetadata:\n   short-description: a/b",
            "name: sample\nmetadata:\n  other: a/b",
            "name: sample\nmetadata:\n  short-description: ",
            'name: sample\nmetadata:\n  short-description: "a/b"',
            "name: sample\nmetadata:\n  short-description: - a/b",
            "name: sample\nmetadata:\n  short-description: |\n    a/b",
            "name: sample\nmetadata:\n  short-description: a/b\n  short-description: second",
            "name: sample\nmetadata:\n  short-description: a/b\nname: second",
        ):
            with self.subTest(header=header):
                skill.write_text(f"---\n{header}\n---\n")
                with self.assertRaises(ValueError):
                    inventory.declared_skill(skill)

    def test_diff_is_readonly_for_existing_partial_missing_and_error_targets(self) -> None:
        for case in ("existing", "partial", "missing", "invalid-group", "invalid-root", "symlink", "profiles"):
            with self.subTest(case=case):
                home, env = self.installer_env(case)
                skills = home / ".agents" / "skills"
                templates = home / ".codex" / "templates"
                if case in ("existing", "partial"):
                    skills.mkdir(parents=True)
                    shutil.copytree(ROOT / "skills" / "code-review", skills / "code-review")
                if case == "existing":
                    templates.mkdir(parents=True)
                if case in ("invalid-root", "symlink"):
                    templates.parent.mkdir()
                    if case == "invalid-root":
                        templates.write_text("not a directory", encoding="utf-8")
                    else:
                        templates.symlink_to(self.root, target_is_directory=True)
                args = ["diff", "not-a-group" if case == "invalid-group" else
                        "codex-agent-profiles" if case == "profiles" else "--all"]
                before = tree_snapshot(home, pathlib.Path(env["XDG_STATE_HOME"]))
                result = subprocess.run(
                    ["bash", "-x", str(INSTALLER), *args], cwd=ROOT, env=env,
                    text=True, capture_output=True, check=False,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(before, tree_snapshot(home, pathlib.Path(env["XDG_STATE_HOME"])))
                # Trace also detects transient shell writes removed before the snapshot.
                self.assertNotRegex(result.stderr, r"(?m)^\++ (?:mkdir|mktemp|cp|mv|rm|touch|chmod|chown|tee)(?: |$)")
                if case in ("existing", "partial", "missing", "profiles"):
                    self.assertIn("missing installed", result.stderr)

    def test_diff_reports_matching_different_and_missing_sources_without_writes(self) -> None:
        home, env = self.installer_env("content-diff")
        skills = home / ".agents" / "skills"
        skills.mkdir(parents=True)
        target = skills / "code-review"
        shutil.copytree(ROOT / "skills" / "code-review", target)
        # Exercise the real helper without modifying repository sources.
        source = INSTALLER.read_text(encoding="utf-8").rsplit('main "$@"', 1)[0]
        source = source.replace('ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"', 'ROOT_DIR="$1"')
        source += '\ndiff_skill code-review\n'
        for case in ("matching", "different", "source-missing"):
            with self.subTest(case=case):
                if case == "different":
                    (target / "SKILL.md").write_text("local modification", encoding="utf-8")
                before = tree_snapshot(home)
                result = subprocess.run(
                    ["bash", "-c", source, "installer-test", str(ROOT if case != "source-missing" else self.root / "absent-source")],
                    env=env, text=True, capture_output=True, check=False,
                )
                self.assertEqual(result.returncode == 0, case == "matching", result.stderr)
                self.assertEqual(before, tree_snapshot(home))
                if case == "different":
                    self.assertIn("differ", result.stdout)
                if case == "source-missing":
                    self.assertIn("No such file or directory", result.stderr)

    def test_mutable_chain_uid_mapping_diagnostics_preserve_rejections(self) -> None:
        source = INSTALLER.read_text(encoding="utf-8")
        function = source.split("validate_mutable_directory_chain() {", 1)[1].split("\n}\n", 1)[0]
        program = function.split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
        cases = (
            ("root", 0, stat.S_IFDIR | 0o755, False),
            ("current", 1000, stat.S_IFDIR | 0o700, False),
            ("foreign", 2000, stat.S_IFDIR | 0o755, True),
            ("overflow", 65534, stat.S_IFDIR | 0o755, True),
            ("writable", 1000, stat.S_IFDIR | 0o777, True),
            ("symlink", 1000, stat.S_IFLNK | 0o777, True),
            ("sticky-root", 0, stat.S_IFDIR | 0o1777, False),
            ("sticky-overflow", 65534, stat.S_IFDIR | 0o1777, True),
        )
        for name, owner, mode, rejected in cases:
            with self.subTest(case=name):
                output = io.StringIO()
                metadata = mock.Mock(st_uid=owner, st_mode=mode)
                def open_proc(path, **kwargs):
                    return io.StringIO("1000 0 1\n" if path.endswith("uid_map") else "65534\n")
                with mock.patch("sys.argv", ["validator", "/home", "audit"]), \
                     mock.patch("sys.platform", "linux"), \
                     mock.patch("os.getuid", return_value=1000), \
                     mock.patch("os.lstat", return_value=metadata), \
                     mock.patch("builtins.open", side_effect=open_proc), \
                     contextlib.redirect_stderr(output):
                    if rejected:
                        with self.assertRaises(SystemExit):
                            exec(program, {})
                    else:
                        exec(program, {})
                if owner not in (0, 1000) and not stat.S_ISLNK(mode):
                    self.assertIn("untrusted owner", output.getvalue())
                    self.assertIn("1000 0 1", output.getvalue())
                    self.assertIn("do not chmod/chown", output.getvalue())
                if owner == 65534:
                    self.assertIn("does not prove the host owner", output.getvalue())

        long_mapping = "".join(f"{i:10d} {i:10d} {1:10d}\n" for i in range(340))
        for case in ("long", "unreadable", "malformed-overflow"):
            with self.subTest(proc_case=case):
                output = io.StringIO()
                def open_proc(path, **kwargs):
                    if case == "unreadable":
                        raise PermissionError("synthetic proc read denied")
                    if path.endswith("uid_map"):
                        return io.StringIO(long_mapping if case == "long" else "1000 0 1\n")
                    return io.StringIO("invalid" if case == "malformed-overflow" else "65534\n")
                with mock.patch("sys.argv", ["validator", "/home", "audit"]), \
                     mock.patch("sys.platform", "linux"), \
                     mock.patch("os.getuid", return_value=1000), \
                     mock.patch("os.lstat", return_value=mock.Mock(st_uid=65534, st_mode=stat.S_IFDIR | 0o755)), \
                     mock.patch("builtins.open", side_effect=open_proc), \
                     contextlib.redirect_stderr(output), self.assertRaises(SystemExit):
                    exec(program, {})
                diagnostic = output.getvalue()
                self.assertIn("untrusted owner", diagnostic)
                if case == "long":
                    self.assertIn("truncated to complete rows", diagnostic)
                    line = next(line for line in diagnostic.splitlines() if "(inside outside length): " in line)
                    shown = ast.literal_eval(line.split("(inside outside length): ", 1)[1])
                    self.assertLessEqual(len(shown), 4096)
                    self.assertGreater(len(shown), 0)
                    expected_rows = [row.split() for row in long_mapping.splitlines()]
                    self.assertTrue(all(row.split() in expected_rows for row in shown.splitlines()))
                elif case == "unreadable":
                    self.assertIn("UID mapping unavailable", diagnostic)
                    self.assertIn("Overflow UID unavailable", diagnostic)
                else:
                    self.assertIn("Overflow UID unavailable", diagnostic)

    def installer_env(self, home_name: str) -> tuple[pathlib.Path, dict[str, str]]:
        home = self.root / home_name
        home.mkdir(exist_ok=True)
        env = os.environ.copy()
        for name in INSTALLER_ENV_OVERRIDES:
            env.pop(name, None)
        env.update(
            {
                "HOME": str(home),
                "XDG_STATE_HOME": str(self.root / f"{home_name}-state"),
                "CODEX_CLI": str(self.root / "missing-codex"),
            }
        )
        return home, env

    def test_linux_receipt_flag_ioctl_contract_is_abi_sized_and_fail_closed(self) -> None:
        """Linux lacks st_flags, so receipt preflight must not silently degrade."""
        source = INSTALLER.read_text(encoding="utf-8")
        for long_size, expected in ((4, 0x80046601), (8, 0x80086601)):
            request = (2 << 30) | (ord("f") << 8) | 1 | (long_size << 16)
            self.assertEqual(expected, request)
        self.assertIn('if sys.platform.startswith("linux"):', source)
        self.assertIn("long_size = ctypes.sizeof(ctypes.c_long)", source)
        self.assertIn('(2 << 30) | (ord("f") << 8) | 1 | (long_size << 16)', source)
        self.assertIn("fs_immutable_fl = 0x00000010", source)
        self.assertIn("fs_append_fl = 0x00000020", source)
        self.assertIn("fcntl.ioctl(fd, getflags_request, raw_flags, True)", source)
        self.assertIn("file flags cannot be inspected", source)
        self.assertIn("raise SystemExit(1)", source[source.index("file flags cannot be inspected"):])

    def test_linux_ioctl_payload_decodes_native_first_uint_for_all_abi_layouts(self) -> None:
        import struct

        for byteorder in ("little", "big"):
            for long_size in (4, 8):
                for flag in (0x10, 0x20):
                    payload = flag.to_bytes(4, byteorder) + bytes(long_size - 4)
                    decoded = struct.unpack("<I" if byteorder == "little" else ">I", payload[:4])[0]
                    self.assertEqual(flag, decoded)
        source = INSTALLER.read_text(encoding="utf-8")
        self.assertIn('struct.unpack_from("=I", raw_flags)[0]', source)

    def test_linux_receipt_validator_accepts_clear_flags_and_rejects_protection_or_ioctl_error(self) -> None:
        import ctypes
        import fcntl
        import struct

        source = INSTALLER.read_text(encoding="utf-8")
        function = source.split("validate_receipt_writable() {", 1)[1].split("\n}\n", 1)[0]
        program = function.split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
        path = self.root / "receipt.json"
        original = b'{"receipt": "preserved"}\n'
        path.write_bytes(original)
        path.chmod(0o600)
        long_size = ctypes.sizeof(ctypes.c_long)
        expected_request = (2 << 30) | (ord("f") << 8) | 1 | (long_size << 16)
        cases = (("clear", 0), ("append-only", 0x20), ("immutable", 0x10), ("ioctl-error", None))
        for name, inode_flags in cases:
            with self.subTest(case=name):
                output = io.StringIO()

                def getflags(fd, request, buffer, mutate):
                    self.assertEqual(expected_request, request)
                    self.assertEqual(long_size, len(buffer))
                    self.assertTrue(mutate)
                    self.assertEqual(path.stat().st_ino, os.fstat(fd).st_ino)
                    if inode_flags is None:
                        raise OSError(errno.ENOTTY, "synthetic unsupported ioctl")
                    struct.pack_into("=I", buffer, 0, inode_flags)
                    return 0

                with mock.patch("sys.argv", ["validator", str(path), "test receipt"]), \
                     mock.patch("sys.platform", "linux"), \
                     mock.patch("fcntl.ioctl", side_effect=getflags) as ioctl, \
                     contextlib.redirect_stderr(output):
                    if inode_flags == 0:
                        exec(program, {})
                    else:
                        with self.assertRaises(SystemExit) as stopped:
                            exec(program, {})
                        self.assertEqual(1, stopped.exception.code)
                ioctl.assert_called_once()
                fd = ioctl.call_args.args[0]
                with self.assertRaises(OSError) as closed:
                    os.fstat(fd)
                self.assertEqual(errno.EBADF, closed.exception.errno)
                self.assertEqual(original, path.read_bytes())
                if inode_flags is None:
                    self.assertIn("test receipt file flags cannot be inspected", output.getvalue())
                    self.assertIn("synthetic unsupported ioctl", output.getvalue())
                elif inode_flags:
                    self.assertIn("test receipt has immutable or append-only inode flags", output.getvalue())
                else:
                    self.assertEqual("", output.getvalue())

class RuntimeGroupInstallerTests(InstallerFixture):
    ORCHESTRATED_GROUPS = [
        "shared-review-gates", "codex-review-workflow", "codex-delivery-workflow",
        "codex-cli-session-handoff", "desktop-delivery-workflow",
    ]

    def test_orchestrated_install_and_diff_include_both_session_adapters(self):
        result = self.run_installer("install", "--source", ROOT, "--orchestrated")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertCountEqual(self.ORCHESTRATED_GROUPS, json.loads(self.receipt.read_text())["groups"])
        skills = self.home / ".agents/skills"
        for name in ("project-orchestrator", "code-review", "cli-session-handoff",
                     "desktop-thread-delegation", "desktop-pr-merge-gate"):
            self.assertTrue((skills / name / "SKILL.md").is_file(), name)
        self.assertFalse((self.home / ".codex/agents").exists())
        self.assert_version(CURRENT_VERSION)
        before = tree_snapshot(self.home, self.state)
        result = self.run_installer("diff", "--orchestrated")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertCountEqual(self.ORCHESTRATED_GROUPS,
                              re.findall(r"^\[INFO\] Diff (.+)$", result.stdout, re.MULTILINE))
        self.assertEqual(before, tree_snapshot(self.home, self.state))

    def test_orchestrated_upgrade_adds_adapters_to_native_install(self):
        self.seed(groups=["shared-review-gates", "codex-review-workflow", "codex-delivery-workflow"])
        result = self.run_installer("update", "--orchestrated", "--source", ROOT)
        self.assertEqual(0, result.returncode, result.stderr)
        updated = json.loads(self.receipt.read_text())
        self.assertCountEqual(self.ORCHESTRATED_GROUPS, updated["groups"])
        self.assertEqual(inventory.artifacts(CURRENT_CATALOGS[0], sorted(self.ORCHESTRATED_GROUPS)),
                         updated["artifacts"])
        self.assert_version(CURRENT_VERSION)

    def test_orchestrated_profiles_are_retained_but_require_all_for_version_change(self):
        groups = ["shared-review-gates", "codex-delivery-workflow", "codex-agent-profiles"]
        self.seed(CURRENT_VERSION, groups=groups)
        profiles = self.home / ".codex/agents"
        before = tree_snapshot(profiles)
        result = self.run_installer("update", "--orchestrated")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(before, tree_snapshot(profiles))
        self.assertCountEqual(self.ORCHESTRATED_GROUPS + ["codex-agent-profiles"],
                              json.loads(self.receipt.read_text())["groups"])
        self.assert_version(CURRENT_VERSION)
        before = self.snapshot()
        result = self.run_installer("update", "--orchestrated", "--source", self.old)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("cross-version replacement requires all managed groups", result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_orchestrated_receipt_failure_restores_native_install(self):
        self.seed(CURRENT_VERSION, groups=["shared-review-gates", "codex-review-workflow",
                                           "codex-delivery-workflow"])
        overrides = self.fake_mv("receipt")
        before = self.snapshot()
        result = self.run_installer("install", "--orchestrated", overrides=overrides)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("injected-receipt", result.stderr)
        self.assertEqual(before, self.snapshot(), result.stderr)

    def test_native_install_diff_and_update_share_only_the_engineering_groups(self):
        result = self.run_installer("install", "--native", "--source", ROOT)
        self.assertEqual(0, result.returncode, result.stderr)
        expected = ["codex-delivery-workflow", "codex-review-workflow", "shared-review-gates"]
        self.assertEqual(expected, json.loads(self.receipt.read_text())["groups"])
        skills = self.home / ".agents/skills"
        for name in ("project-delivery", "project-orchestrator", "code-review-deep", "merge-readiness-gate"):
            self.assertTrue((skills / name / "SKILL.md").is_file(), name)
        self.assertFalse(list(skills.glob("desktop-*")))
        self.assertFalse((skills / "cli-session-handoff").exists())
        self.assertFalse((self.home / ".codex/agents").exists())
        before = tree_snapshot(self.home, self.state)
        result = self.run_installer("diff", "--native")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertCountEqual(expected, re.findall(r"^\[INFO\] Diff (.+)$", result.stdout, re.MULTILINE))
        self.assertEqual(before, tree_snapshot(self.home, self.state))
        result = self.run_installer("update", "--source", ROOT, "--native")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(expected, json.loads(self.receipt.read_text())["groups"])
        self.assert_version(CURRENT_VERSION)

    def test_native_refuses_ambiguous_or_destructive_selection_before_writes(self):
        self.assert_workflow_selector_rejected("--native", "--orchestrated")

    def test_orchestrated_refuses_ambiguous_or_destructive_selection_before_writes(self):
        self.assert_workflow_selector_rejected("--orchestrated", "--native")

    def assert_workflow_selector_rejected(self, workflow, other):
        self.seed(CURRENT_VERSION)
        before = tree_snapshot(self.home, self.state)
        for action in ("install", "update", "diff", "uninstall"):
            for selectors in ((workflow, "--all"), ("codex-agent-profiles", workflow),
                              (workflow, workflow), (workflow, "codex-review-workflow"), (workflow, other)):
                with self.subTest(action=action, selectors=selectors):
                    args = (*selectors, "--yes") if action == "uninstall" else selectors
                    result = self.run_installer(action, *args)
                    self.assertNotEqual(0, result.returncode)
                    self.assertIn(workflow, result.stderr)
                    self.assertEqual(before, tree_snapshot(self.home, self.state))
        result = self.run_installer("uninstall", workflow, "--yes")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("not an uninstall selector", result.stderr)
        self.assertEqual(before, tree_snapshot(self.home, self.state))

    def test_native_preserves_adapters_and_does_not_bypass_version_checks(self):
        prior = self.seed(CURRENT_VERSION)
        result = self.run_installer("update", "--native")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(prior["groups"], json.loads(self.receipt.read_text())["groups"])
        self.assert_version(CURRENT_VERSION)
        before = self.snapshot()
        result = self.run_installer("update", "--native", "--source", self.old)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("cross-version replacement requires all managed groups", result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_native_update_preserves_opted_in_profiles_and_receipt(self):
        groups = ["shared-review-gates", "codex-delivery-workflow", "codex-agent-profiles"]
        self.seed(CURRENT_VERSION, groups=groups)
        profiles = self.home / ".codex/agents"
        receipt, = self.state.glob("agent-profile-*.tsv")
        before = tree_snapshot(profiles)
        # The fixture sorts by path. The installer writes the same records in catalog order.
        rows = receipt.read_bytes().splitlines()
        mode = receipt.lstat().st_mode
        self.assertTrue(list(profiles.glob("*.toml")))
        result = self.run_installer("update", "--native")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(before, tree_snapshot(profiles))
        self.assertEqual(mode, receipt.lstat().st_mode)
        self.assertCountEqual(rows, receipt.read_bytes().splitlines())
        self.assertCountEqual(groups + ["codex-review-workflow"], json.loads(self.receipt.read_text())["groups"])
        self.assert_version(CURRENT_VERSION)

    def test_native_upgrade_covers_all_previously_selected_groups(self):
        groups = ["shared-review-gates", "codex-review-workflow", "codex-delivery-workflow"]
        self.seed(groups=groups)
        result = self.run_installer("update", "--native")
        self.assertEqual(0, result.returncode, result.stderr)
        updated = json.loads(self.receipt.read_text())
        self.assertCountEqual(groups, updated["groups"])
        self.assertEqual(inventory.artifacts(CURRENT_CATALOGS[0], groups), updated["artifacts"])
        self.assert_version(CURRENT_VERSION)

    def test_native_receipt_failure_restores_gates_only_install(self):
        self.seed(CURRENT_VERSION, groups=["shared-review-gates"])
        overrides = self.fake_mv("receipt")
        before = self.snapshot()
        result = self.run_installer("install", "--native", overrides=overrides)
        self.assertNotEqual(0, result.returncode)
        self.assertIn("injected-receipt", result.stderr)
        self.assertEqual(before, self.snapshot(), result.stderr)

    def test_fresh_cli_group_installs_common_delivery_and_cli_only(self):
        result = self.run_installer("install", "codex-cli-session-handoff")
        self.assertEqual(0, result.returncode, result.stderr)
        skills = self.home / ".agents/skills"
        self.assertTrue((skills / "cli-session-handoff/SKILL.md").is_file())
        self.assertTrue((skills / "planning/SKILL.md").is_file())
        self.assertFalse((skills / "desktop-project-delivery").exists())
        self.assertFalse((self.home / ".codex/agents").exists())

    def test_desktop_dependency_prevents_cli_handoff_removal(self):
        self.seed(CURRENT_VERSION)
        before = self.snapshot()
        result = self.run_installer("uninstall", "codex-cli-session-handoff", "--yes")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("still depend", result.stderr)
        self.assertEqual(before, self.snapshot())
        skills = self.home / ".agents/skills"
        self.assertTrue((skills / "cli-session-handoff/scripts/app_server_handoff.py").is_file())
        self.assertTrue((skills / "desktop-project-delivery/SKILL.md").is_file())
        self.assertTrue((skills / "planning/SKILL.md").is_file())

    def test_dependency_and_wrong_root_uninstall_refuse_without_mutation(self):
        self.seed(CURRENT_VERSION)
        before = self.snapshot()
        for overrides in ({}, {"CODEX_DEV_SKILLS_TARGET": "legacy"}):
            result = self.run_installer("uninstall", "shared-review-gates", "--yes", overrides=overrides)
            self.assertNotEqual(0, result.returncode)
            self.assertEqual(before, self.snapshot())

    def test_alternate_root_collision_refuses_new_install(self):
        target = self.home / ".codex/skills/code-review"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("imported")
        before = self.snapshot()
        result = self.run_installer("install", "codex-review-workflow")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("duplicate skill discovery", result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_same_bytes_without_receipt_are_not_adopted(self):
        self.seed(CURRENT_VERSION)
        self.receipt.unlink()
        before = self.snapshot()
        result = self.run_installer("install", "--all")
        self.assertNotEqual(0, result.returncode)
        self.assertEqual(before, self.snapshot())

    def test_unsafe_state_chain_fails_before_payload_mutation(self):
        self.seed()
        self.state.chmod(0o777)
        before = self.snapshot()
        result = self.run_installer("update", "--all")
        self.assertNotEqual(0, result.returncode)
        self.assertEqual(before, self.snapshot())

    def test_raw_state_symlink_and_repository_overlap_are_refused(self):
        self.state.mkdir(parents=True, mode=0o700)
        alias = self.case / "state-alias"
        alias.symlink_to(self.state.parent, target_is_directory=True)
        before = self.snapshot()
        for state in (alias, ROOT):
            result = self.run_installer("install", "shared-review-gates", overrides={"XDG_STATE_HOME": str(state)})
            self.assertNotEqual(0, result.returncode)
            self.assertIn("symlink" if state == alias else "overlaps", result.stderr.lower())
            self.assertEqual(before, self.snapshot())

    def test_readonly_history_and_inventory_receipts_fail_before_apply(self):
        self.seed()
        for path in (self.state / "installed.jsonl", self.receipt):
            with self.subTest(path=path.name):
                path.chmod(0o400)
                before = self.snapshot()
                result = self.run_installer("update", "--all")
                self.assertNotEqual(0, result.returncode)
                self.assertEqual(before, self.snapshot())
                path.chmod(0o600)

    @unittest.skipUnless(hasattr(os, "chflags"), "requires file-flag API")
    def test_immutable_receipt_is_not_repaired_or_replaced(self):
        self.seed()
        path = self.state / "installed.jsonl"
        os.chflags(path, stat.UF_IMMUTABLE)
        self.addCleanup(os.chflags, path, 0)
        before = self.snapshot()
        result = self.run_installer("update", "--all")
        self.assertNotEqual(0, result.returncode)
        self.assertEqual(before, self.snapshot())
        self.assertTrue(path.stat().st_flags & stat.UF_IMMUTABLE)

    def test_hardlink_and_nested_symlink_are_preserved(self):
        self.seed()
        path = self.home / ".agents/skills/code-review/SKILL.md"
        duplicate = self.case / "hardlink"
        os.link(path, duplicate)
        before = self.snapshot()
        result = self.run_installer("update", "--all", "--force")
        self.assertNotEqual(0, result.returncode)
        self.assertEqual(before, self.snapshot())
        duplicate.unlink()
        nested = path.parent / "extra"
        nested.symlink_to(self.case, target_is_directory=True)
        result = self.run_installer("update", "--all")
        self.assertNotEqual(0, result.returncode)
        self.assertTrue(nested.is_symlink())

    def test_history_backups_are_not_reused_or_cleaned(self):
        self.seed()
        backup = self.state / "backups/v1/historical/skills/code-review.bak"
        backup.mkdir(parents=True, mode=0o700)
        marker = backup / "custom.txt"
        marker.write_text("historical recovery data")
        result = self.run_installer("update", "--all")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("historical recovery data", marker.read_text())
        self.assert_version(CURRENT_VERSION)

    def test_lock_collision_preserves_every_target_and_receipt(self):
        self.seed()
        lock = self.state / "backups/v1/.transaction.lock"
        lock.mkdir(parents=True, mode=0o700)
        (lock / "owner").write_text("fixture lock")
        before = self.snapshot()
        result = self.run_installer("update", "--all")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("lock already exists", result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_legacy_target_has_a_distinct_bound_inventory(self):
        self.roots["skills"] = str(self.home / ".codex/skills")
        self.env["CODEX_DEV_SKILLS_TARGET"] = "legacy"
        self.seed()
        result = self.run_installer("update", "--all")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assert_version(CURRENT_VERSION)
        self.assertFalse((self.home / ".agents/skills").exists())
        self.assertEqual(self.roots, json.loads(self.receipt.read_text())["roots"])

    def plugin_pair(self, name="sample", market="openai-curated", version="1.0"):
        if market == "openai-curated":
            base = self.home / ".codex/.tmp/plugins"
        elif market == "openai-bundled":
            base = self.home / ".codex/.tmp/bundled-marketplaces" / market
        else:
            base = self.home / ".cache/codex-runtimes/test/plugins" / market
        source = base / "plugins" / name
        cached = self.home / ".codex/plugins/cache" / market / name / version
        for root in (source, cached):
            (root / ".codex-plugin").mkdir(parents=True)
            (root / ".codex-plugin/plugin.json").write_text(json.dumps(
                dict(name=name, version="1.0", skills="./skills/")))
            skill = root / "skills/feature/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("---\nname: independent\ndescription: |-\n  text\nmetadata:\n  short-description: x, y\n---\n")
        item = dict(name=name, marketplaceName=market, version=version, pluginId=name + "@" + market,
                    source=dict(source="local", path=str(source)), installed=True, enabled=True)
        if market != "openai-curated":
            item.update(marketplaceSource=dict(sourceType="local", source=str(base)))
        return item, source, cached

    def sibling(self, name="unrelated-tool", alias="alias-tool"):
        root = self.home / ".agents/skills"
        folder = root / name
        folder.mkdir(parents=True)
        skill = folder / "SKILL.md"
        skill.write_text(f"---\nname: {name}\n---\n")
        link = root / alias
        link.symlink_to(name)
        return link, skill

    def test_sibling_identity_and_boundaries(self):
        link, skill = self.sibling()
        root = link.parent
        with mock.patch.dict(os.environ, self.env, clear=True):
            def inspect():
                return inventory.check_skill_sources(root, [], [dict(kind="skills", relative="example")],
                                                     installer=True)

            valid = inspect()
            self.assertNotEqual("none", valid)
            for path in (root.parent, root, skill.parent, skill):
                mode = stat.S_IMODE(path.stat().st_mode)
                path.chmod(mode | 0o020)
                with self.assertRaisesRegex(ValueError, "unsafe skill alias"):
                    inspect()
                path.chmod(mode)
            for name in ("other", "docs-update", "Unrelated-Tool"):
                skill.write_text(f"---\nname: {name}\n---\n")
                with self.assertRaises(ValueError):
                    inspect()
            skill.write_text("---\nname: unrelated-tool\n---\n")
            extra = skill.parent / "other"
            extra.touch()
            with self.assertRaises(ValueError):
                inspect()
            extra.rename(self.case / "saved")
            skill.rename(self.case / "original")
            skill.write_bytes((self.case / "original").read_bytes())
            self.assertNotEqual(valid, inspect())
            for path in (root / "docs-update", root / "example", root / "second", root / "Alias",
                         self.home / ".codex/skills/another", root / "other/alias"):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.symlink_to(skill.parent.name)
                with self.assertRaises(ValueError):
                    inspect()
                path.unlink()
            link.unlink()
            self.assertEqual("none", inspect())
            for target in ("missing", ".", "..", "./unrelated-tool", "unrelated-tool/", "UNRELATED-TOOL",
                           "alias-tool", "../skills/unrelated-tool", str(skill.parent), "unrelated-tool/SKILL.md"):
                link.symlink_to(target)
                with self.assertRaises(ValueError):
                    inspect()
                link.unlink()
            link.symlink_to("unrelated-tool")
            (root / "chain").symlink_to(link.name)
            with self.assertRaises(ValueError):
                inspect()
            (root / "chain").unlink()
            os.link(skill, self.case / "hard")
            with self.assertRaises(ValueError):
                inspect()

    def test_alias_add_remove_and_replace_invalidate_the_plan(self):
        link, skill = self.sibling()
        data = {"receipt": {"roots": self.roots}, "aliases": "none"}
        items = [dict(kind="skills", relative="example")]
        with mock.patch.dict(os.environ, self.env, clear=True):
            with self.assertRaisesRegex(ValueError, "alias inventory changed"):
                inventory.verify_sources(data, [], items)
            data["aliases"] = inventory.check_skill_sources(link.parent, [], items, installer=True)
            inventory.verify_sources(data, [], items)
            link.rename(self.case / "held-link")
            with self.assertRaisesRegex(ValueError, "alias inventory changed"):
                inventory.verify_sources(data, [], items)
            link.symlink_to(skill.parent.name)
            with self.assertRaisesRegex(ValueError, "alias inventory changed"):
                inventory.verify_sources(data, [], items)
            link.unlink()
            (self.case / "held-link").rename(link)
            inventory.verify_sources(data, [], items)

    def test_alias_avoids_all_catalog_names_even_when_group_not_selected(self):
        link, skill = self.sibling(name="loop-engineering")
        result = self.run_installer("install", "shared-review-gates")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("unresolved skill source alias", result.stderr)
        self.assertEqual(skill.parent.name, os.readlink(link))
        self.assertFalse(self.receipt.exists())

    def test_alias_drift_preserves_user_data_and_restores_managed_state(self):
        self.seed(CURRENT_VERSION, groups=["shared-review-gates"])
        (self.state / "backups/v1").mkdir(mode=0o700, parents=True, exist_ok=True)
        link, skill = self.sibling()
        cli = pathlib.Path(self.env["CODEX_CLI"])
        paths = (self.state, self.home / ".codex/templates", *[p for p in link.parent.iterdir()
                                                              if p not in (link, skill.parent)])
        for stage in (1, 3, 4, 5):
            counter = self.case / f"counter-{stage}"
            original = skill.read_bytes()
            cli.write_text(f"""#!/bin/sh
echo probe >> '{counter}'
if [ "$(wc -l < '{counter}')" -eq {stage} ]; then
    echo changed >> '{skill}'
fi
echo '{{"installed":[]}}'
""")
            before = tree_snapshot(*paths)
            result = self.run_installer("uninstall", "shared-review-gates", "--yes")
            self.assertNotEqual(0, result.returncode)
            self.assertIn("alias inventory changed", result.stderr)
            self.assertEqual(original + b"changed\n", skill.read_bytes())
            self.assertEqual(skill.parent.name, os.readlink(link))
            self.assertEqual(before, tree_snapshot(*paths))
            self.assert_version(CURRENT_VERSION)

    def test_sibling_cross_version_recovery_and_retry(self):
        old = self.fixed_source("1291e6d5d9791e2a6ac551c1fe5784785d803a1e")
        link, skill = self.sibling()
        held = self.case / "held"
        identity = (link.lstat().st_ino, skill.stat().st_ino, skill.read_bytes())

        def check_original(path):
            self.assertEqual(skill.parent.name, os.readlink(path))
            self.assertEqual(identity, (path.lstat().st_ino, skill.stat().st_ino, skill.read_bytes()))
            self.assertNotIn("alias-tool", self.receipt.read_text())

        def apply(action, source, version):
            result = self.run_installer(action, "--all", "--source", source)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assert_version(version)
            self.assertEqual(inventory.git(source, "rev-parse", "HEAD").decode().strip(),
                             json.loads(self.receipt.read_text())["source"]["revision"])
            check_original(link)

        apply("install", old, "0.51.0")
        for stage, start, end in ((2, link, held), (5, held, link)):
            probe = self.case / f"probe-{stage}"
            counter = self.case / f"counter-{stage}"
            probe.write_text(f"""#!/bin/sh
echo probe >> '{counter}'
if [ "$(wc -l < '{counter}')" -eq {stage} ]; then
    mv '{start}' '{end}' || exit 91
fi
echo '{{"installed":[]}}'
""")
            probe.chmod(0o700)
            roots = (self.state, self.home / ".codex", *[p for p in link.parent.iterdir()
                                                       if p not in (link, skill.parent)])
            before = tree_snapshot(*roots)
            result = self.run_installer("update", "--all", "--source", ROOT, overrides={"CODEX_CLI": str(probe)})
            self.assertNotEqual(0, result.returncode)
            self.assertIn("alias inventory changed", result.stderr)
            self.assertEqual(before, tree_snapshot(*roots))
            self.assert_version("0.51.0")
            check_original(end)
        apply("update", ROOT, CURRENT_VERSION)
        apply("update", old, "0.51.0")
        apply("update", ROOT, CURRENT_VERSION)
        result = self.run_installer("uninstall", "--all", "--yes")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([], json.loads(self.receipt.read_text())["artifacts"])
        self.assertEqual({link, skill.parent}, set(link.parent.iterdir()))
        check_original(link)

    def test_verified_plugin_sources_and_unmanaged_descriptions(self):
        plugins = []
        for n in range(17):
            market = ("openai-curated", "openai-bundled", "openai-primary-runtime")[n % 3]
            item, source, cache = self.plugin_pair(f"fixture-{n}", market, "build.42")
            if n < 3:
                (cache / "skills/feature").rename(self.case / f"source-only-{n}")
            if n >= 13:
                for root in (source, cache):
                    (root / "skills").rename(self.case / f"{root.parent.name}-{n}")
                    (root / ".codex-plugin/plugin.json").write_text(json.dumps(dict(name=item["name"], version="1")))
            plugins.append(item)
        skill = self.home / ".codex/skills/slide-maker/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("---\ndescription: >-\n  first\n  second\nname: slide-maker\n---\n")
        raw = json.dumps(dict(installed=plugins))
        with self.assertRaisesRegex(ValueError, "controlled use"):
            inventory.check_plugins(raw.encode())
        pathlib.Path(self.env["CODEX_CLI"]).write_text("#!/bin/sh\necho '" + raw + "'\n")
        roots = [self.home / p for p in (".codex/skills", ".codex/.tmp", ".codex/plugins", ".cache")]
        link, target = self.sibling()
        roots.extend([link, target.parent])
        before = tree_snapshot(*roots)
        for action, flags in (("install", []), ("update", ["--force"]), ("uninstall", ["--yes"])):
            result = self.run_installer(action, "shared-review-gates", *flags)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(action != "uninstall", (self.home / ".agents/skills/closure-triage").exists())
            self.assertEqual(before, tree_snapshot(*roots))
            self.assertEqual(target.parent.name, os.readlink(link))
            self.assertNotIn("alias-tool", self.receipt.read_text())

    def test_plugin_evidence_must_be_complete_and_consistent(self):
        item, source, cache = self.plugin_pair()
        with mock.patch.dict(os.environ, self.env):
            def check(rows, available=None):
                return inventory.check_plugins(json.dumps(dict(installed=rows, available=available or [])).encode(),
                                               installer=True)
            digest = check([item])
            self.assertEqual(64, len(digest))
            for other in (dict(pluginId="wrong"), dict(enabled=0), dict(version="../1.0"),
                          dict(source=dict(source="local", path=str(cache))), dict(extra=True),
                          dict(marketplaceSource=None), dict(installed=False)):
                with self.subTest(change=other), self.assertRaises(ValueError):
                    check([dict(item, **other)])
            for rows, available in (([item, item], []), ([item], [None]), ([item], [{"name": "sample"}])):
                with self.assertRaises(ValueError):
                    check(rows, available)
            skill = source / "skills/feature/SKILL.md"
            original = skill.read_bytes()
            for text in ("name: independent", "name: closure-triage", "name: one\nname: two"):
                skill.write_text(f"---\n{text}\n---\n")
                with self.assertRaises(ValueError):
                    check([item])
            skill.write_bytes(original)
            extra = source / "skills/other/SKILL.md"
            extra.parent.mkdir()
            extra.write_text("---\ndescription: >\n  words\nname: Closure-Triage\n---\n")
            with self.assertRaisesRegex(ValueError, "duplicate skill"):
                check([item])
            extra.write_bytes(original)
            self.assertNotEqual(digest, check([item]))
            extra.parent.rename(cache / "skills/other")
            with self.assertRaises(ValueError):
                check([item])
            (cache / "skills/other").rename(self.case / "detached")
            (cache / "skills/feature").rename(cache / "skills/closure-triage")
            with self.assertRaisesRegex(ValueError, "duplicate skill"):
                check([item])
            (cache / "skills/closure-triage").rename(cache / "skills/feature")
            manifest = cache / ".codex-plugin/plugin.json"
            for value in ('{"name":"sample","name":"sample"}', '{"name":"sample","version":"1"}',
                          '{"name":"sample","version":"1","skills":"../other"}', 'x' * (8 * 1024 * 1024 + 1)):
                manifest.write_text(value)
                with self.assertRaises(ValueError):
                    check([item])
            manifest.write_bytes((source / ".codex-plugin/plugin.json").read_bytes())
            self.assertEqual(digest, check([item]))
            (cache / "skills").rename(self.case / "held")
            with self.assertRaises((ValueError, OSError)):
                check([item])

    def test_plugin_tree_rejects_unsafe_and_unbounded_sources(self):
        item, source, cache = self.plugin_pair()
        def tree(entries=100, size=4096):
            return inventory.plugin_tree(source, self.home, item["name"], set(), dict(entries=entries, bytes=size))

        for entries, size in ((1, 4096), (100, 5)):
            with self.assertRaises(ValueError):
                tree(entries, size)
        skill = source / "skills/feature/SKILL.md"
        skill.rename(self.case / "held")
        for make in (lambda: os.mkfifo(skill), lambda: skill.symlink_to(self.case / "held"),
                     lambda: os.link(self.case / "held", skill)):
            make()
            with self.assertRaises(ValueError):
                tree()
            skill.unlink()
        (self.case / "held").rename(skill)
        skill.chmod(0o666)
        with self.assertRaises(ValueError):
            tree()
        skill.chmod(0o600)
        (source / ("deep/" * 17)).mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "depth"):
            tree()

    def test_verified_plugin_drift_rolls_back_managed_files_only(self):
        self.seed(CURRENT_VERSION, groups=["shared-review-gates"])
        item, source, cache = self.plugin_pair()
        (self.state / "backups/v1").mkdir(mode=0o700, parents=True, exist_ok=True)
        item["enabled"] = False
        raw = json.dumps(dict(installed=[item]))
        cli = pathlib.Path(self.env["CODEX_CLI"])
        for change in (2, 3, 4, 5):
            counter = self.case / f"counter-{change}"
            new = source / f"skills/added-{change}/SKILL.md"
            cli.write_text(f"""#!/bin/sh
echo probe >> '{counter}'
if [ "$(wc -l < '{counter}')" -eq {change} ]; then
    mkdir '{new.parent}'
    printf '%s\\n' --- 'name: other-{change}' --- > '{new}'
fi
echo '{raw}'
""")
            before = tree_snapshot(self.state, self.home / ".agents/skills", self.home / ".codex/templates", cache)
            result = self.run_installer("uninstall", "shared-review-gates", "--yes")
            self.assertNotEqual(0, result.returncode)
            self.assertIn("inventory changed", result.stderr)
            self.assertEqual(change, len(counter.read_text().splitlines()))
            self.assertEqual(f"---\nname: other-{change}\n---\n", new.read_text())
            self.assertEqual(before, tree_snapshot(self.state, self.home / ".agents/skills",
                                                   self.home / ".codex/templates", cache))
            self.assert_version(CURRENT_VERSION)

    def test_plugin_collision_uses_only_fixture_cli_including_symlink(self):
        cli = self.case / "fake-cli"
        cli.write_text('#!/bin/sh\n[ "$*" = "plugin list --json" ] || exit 91\nprintf \'%s\\n\' \'{"installed":[{"name":"codex-dev-skills"}]}\'\n')
        cli.chmod(0o700)
        alias = self.case / "cli-alias"
        alias.symlink_to(cli)
        before = self.snapshot()
        result = self.run_installer("install", "shared-review-gates", overrides={"CODEX_CLI": str(alias)})
        self.assertNotEqual(0, result.returncode)
        self.assertIn("plugin is installed", result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_unknown_plugin_list_refuses_without_executing_a_real_client(self):
        cli = self.case / "fake-cli"
        cli.write_text("#!/bin/sh\nprintf '%s\\n' '{}'\n")
        cli.chmod(0o700)
        result = self.run_installer("install", "shared-review-gates", overrides={"CODEX_CLI": str(cli)})
        self.assertNotEqual(0, result.returncode)
        self.assertFalse(self.receipt.exists())
        self.assertIn("unsupported JSON", result.stderr)

    def test_builtin_short_description_preserves_unmanaged_skill_through_lifecycle(self):
        builtin = self.home / ".codex/skills/.system/skill-installer/SKILL.md"
        builtin.parent.mkdir(parents=True)
        builtin.write_text("---\nname: skill-installer\nmetadata:\n  short-description: Install from openai/skills\n---\n")
        before = tree_snapshot(builtin.parent)
        managed = self.home / ".agents/skills/code-review-gate/SKILL.md"
        for command, flags in (("install", []), ("update", ["--force"]), ("uninstall", ["--yes"])):
            with self.subTest(command=command):
                result = self.run_installer(command, "shared-review-gates", *flags)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(command != "uninstall", managed.is_file())
                self.assertEqual(before, tree_snapshot(builtin.parent))

    def test_builtin_short_description_does_not_hide_a_managed_name(self):
        self.seed(CURRENT_VERSION, groups=["shared-review-gates"])
        builtin = self.home / ".codex/skills/.system/other/SKILL.md"
        builtin.parent.mkdir(parents=True)
        builtin.write_text("---\nname: closure-triage\nmetadata:\n  short-description: Install from openai/skills\n---\n")
        before = self.snapshot()
        result = self.run_installer("uninstall", "shared-review-gates", "--yes")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("duplicate skill discovery source", result.stderr)
        self.assertEqual(before, self.snapshot())

    def test_shadow_source_blocks_all_skill_changes(self):
        self.seed(CURRENT_VERSION, groups=["shared-review-gates"])
        shadow = self.home / ".codex/skills/archived/old/SKILL.md"
        shadow.parent.mkdir(parents=True)
        shadow.write_text("---\nname: 'closure-triage'\n---\nold")
        before = self.snapshot()
        for command, flags in (("install", []), ("update", ["--force"]), ("uninstall", ["--yes"])):
            with self.subTest(command=command):
                result = self.run_installer(command, "shared-review-gates", *flags)
                self.assertNotEqual(0, result.returncode)
                self.assertIn("duplicate skill discovery", result.stderr)
                self.assertEqual(before, self.snapshot())

    def test_unknown_or_aliased_source_preserves_existing_files(self):
        sibling = self.home / ".agents/skills/other"
        sibling.mkdir(parents=True)
        for header in ("name: first\nname: second", "description: missing", "name: [unknown]",
                       "name: -", "name: - # missing scalar",
                       "name: other\nmetadata:\n  key: -", "name: other\nmetadata:\n  key:  - item",
                       "name: other\nmetadata:\n  [unclosed", "name: other\nmetadata: scalar\n  key: value",
                       'name: other\ndescription: "bad\\q"'):
            (sibling / "SKILL.md").write_text(f"---\n{header}\n---\n")
            before = self.snapshot()
            result = self.run_installer("install", "shared-review-gates")
            self.assertNotEqual(0, result.returncode)
            self.assertEqual(before, self.snapshot())
        (sibling / "SKILL.md").write_text("---\nname: unrelated\nmetadata:\n  key: -word\n---\n")
        self.assertEqual("unrelated", inventory.declared_skill(sibling / "SKILL.md"))
        alias = sibling.parent / "alias"
        alias.symlink_to(sibling)
        result = self.run_installer("install", "shared-review-gates")
        self.assertIn("unresolved skill source alias", result.stderr)
        self.assertTrue(alias.is_symlink())
        self.assertFalse(self.receipt.exists())

    def test_uninstalled_available_plugins_do_not_block_changes(self):
        inventory.check_plugins(b'{"installed":[],"available":[{"name":"one"},{"name":"two","installed":false}]}')

    def test_unavailable_or_malformed_plugin_evidence_blocks_removal(self):
        self.seed(CURRENT_VERSION, groups=["shared-review-gates"])
        cli = self.case / "unavailable"
        for payload in (None, '{"installed":[],"error":"inventory unavailable"}',
                        '{"installed":[],"available":[{"name":"other","installed":true}]}',
                        '{"installed":[],"available":[{"name":"other","installed":0}]}',
                        '{"installed":[],"available":[null]}',
                        '{"installed":[{"name":"codex-dev-skills","installed":false}]}',
                        '{"installed":[null]}', '{"installed":[],"installed":[]}',
                        '{"installed":[{"name":"codex-dev-skills","installed":0}]}'):
            if payload:
                cli.write_text(f"#!/bin/sh\necho '{payload}'\n")
                cli.chmod(0o700)
            before = self.snapshot()
            result = self.run_installer("uninstall", "shared-review-gates", "--yes",
                                        overrides={"CODEX_CLI": str(cli)})
            self.assertNotEqual(0, result.returncode)
            self.assertIn("plugin", result.stderr)
            self.assertEqual(before, self.snapshot())

    def test_custom_target_parent_and_same_root_declarations(self):
        project = self.home / "project"
        target = project / "sub/.agents/skills"
        (project / ".git").mkdir(parents=True)
        item = {"kind": "skills", "relative": "closure-triage"}
        with mock.patch.dict(os.environ, self.env):
            for root in (project / ".agents/skills", target, self.home / ".codex/skills"):
                with self.subTest(root=root):
                    shadow = root / "old/SKILL.md"
                    shadow.parent.mkdir(parents=True)
                    shadow.write_text("---\nname: closure-triage\n---\n")
                    with self.assertRaisesRegex(ValueError, "duplicate skill discovery"):
                        inventory.check_skill_sources(target, [], [item])
                    shadow.write_text('---\nname: unrelated\ndescription: "not managed"\n---\n')
                    inventory.check_skill_sources(target, [], [item])

    def test_standard_target_checks_current_project_and_custom_home(self):
        project = self.home / "work"
        (project / ".git").mkdir(parents=True)
        item = {"kind": "skills", "relative": "closure-triage"}
        target = self.home / ".agents/skills"
        custom = self.home / "other-profile"
        with mock.patch.dict(os.environ, {**self.env, "CODEX_HOME": str(custom)}), \
                contextlib.chdir(project):
            for root in (project / ".agents/skills", custom / "skills"):
                path = root / "old/SKILL.md"
                path.parent.mkdir(parents=True)
                path.write_text("---\nname: closure-triage\n---\n")
                with self.assertRaisesRegex(ValueError, "duplicate skill discovery"):
                    inventory.check_skill_sources(target, [], [item])
                path.write_text("---\nname: other\n---\n")
                inventory.check_skill_sources(target, [], [item])

    def test_discovery_staging_overlap_and_reverse_alias(self):
        custom = self.home / "custom"
        for root in (custom / "skills", self.home / ".grok/skills"):
            with self.subTest(root=root):
                root.mkdir(parents=True)
                state = self.case / root.parent.name / "state"
                state.mkdir(parents=True)
                if root.parent == custom:
                    state = root / "state"
                else:
                    (root / "link").symlink_to(state)
                result = self.run_installer("install", "shared-review-gates", overrides={
                    "CODEX_HOME": str(custom), "XDG_STATE_HOME": str(state)})
                self.assertNotEqual(0, result.returncode)
                self.assertIn("overlaps a known discovery root", result.stderr)
                self.assertFalse((state / "codex-dev-skills").exists())

    def test_plugin_drift_after_lock_or_after_apply_preserves_receipt(self):
        self.seed(CURRENT_VERSION, groups=["shared-review-gates"])
        before = self.snapshot()
        for change in (2, 4, 5):
            counter = self.case / f"counter-{change}"
            cli = self.case / f"probe-{change}"
            cli.write_text(f"""#!/bin/sh
echo probe >> '{counter}'
if [ "$(wc -l < '{counter}')" -ge {change} ]; then
    echo '{{"installed":[{{"name":"other"}}]}}'
else
    echo '{{"installed":[]}}'
fi
""")
            cli.chmod(0o700)
            result = self.run_installer("uninstall", "shared-review-gates", "--yes",
                                        overrides={"CODEX_CLI": str(cli)})
            self.assertNotEqual(0, result.returncode)
            self.assertIn("plugin skill inventory unknown", result.stderr)
            self.assertEqual(change, len(counter.read_text().splitlines()))
            for pattern in (".transaction.lock", "transaction.*", ".codex-dev-skills.*"):
                self.assertEqual([], list(self.case.rglob(pattern)))
            self.assertEqual(before, {k: v for k, v in self.snapshot().items()
                                      if not k.startswith(("counter-", "probe-"))})
