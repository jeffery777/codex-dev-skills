"""Isolated checkout fixture. No platform settings, remote access or model calls."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests.test_loop_engineering_core import base_input

ROOT = Path(__file__).resolve().parents[1]
ENTRY = "scripts/antigravity-decide.py"


class WorkspaceDecision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.ws = Path(temp.name).resolve()
        cls.repo = cls.ws / "p10-source"
        cls.case = cls.ws / "case.json"
        cls.env = dict(HOME=str(cls.ws), PATH="/usr/bin:/bin", GIT_CONFIG_GLOBAL="/dev/null",
                       GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1")
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=cls.ws, env=cls.env,
                                           stderr=subprocess.DEVNULL).decode().strip()
        git("clone", "--no-local", "--quiet", str(ROOT), str(cls.repo))
        git("-C", str(cls.repo), "remote", "set-url", "origin",
            "https://github.com/jeffery777/codex-dev-skills.git")
        shutil.copyfile(ROOT / ENTRY, cls.repo / ENTRY)
        git("-C", str(cls.repo), "add", ENTRY)
        git("-C", str(cls.repo), "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
            "commit", "--allow-empty", "-qm", "isolated test")
        cls.revision = git("-C", str(cls.repo), "rev-parse", "HEAD")
        cls.runner = cls.ws / "runner.py"
        # Only replace the OS predicate on non-macOS test hosts.
        cls.runner.write_text("import runpy,sys\n"
                              "sys.platform='darwin'\n"
                              "runpy.run_path(sys.argv.pop(1),run_name='__main__')\n")

    def setUp(self):
        self.data = {"id": "demo", "input": base_input()}
        self.case.write_text(json.dumps(self.data))

    def call(self, *, ok=False, history="none", revision=None, digest=None, cwd=None, flags="-ISB"):
        digest = digest or hashlib.sha256(self.case.read_bytes()).hexdigest()
        args = [sys.executable, flags]
        if sys.platform != "darwin":
            args.append(self.runner)
        result = subprocess.run([*args, self.repo / ENTRY, str(self.ws), revision or self.revision,
                                 digest, history], env=self.env, cwd=cwd or self.ws,
                                capture_output=True, timeout=60)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, 0 if ok else 1, result.stdout)
        row = json.loads(result.stdout)
        if ok:
            self.assertEqual(row["source"]["case_sha256"], digest)
            self.assertEqual(row["source"]["revision"], self.revision)
            return row["decision"]
        self.assertEqual(row, {"status": "rejected", "errors": ["antigravity-decide-check-failed"]})

    def test_parity(self):
        for gate, history in (("not_required", "none"), ("pending", "a"*64)):
            self.data["input"]["state"].update(human_gate=gate, protected_history_sha256=history)
            self.case.write_text(json.dumps(self.data))
            original = subprocess.check_output(
                [sys.executable, "-IB", ROOT / "skills/loop-engineering/scripts/loopctl.py",
                 "decide", self.case, "--protected-history-sha256", history],
                env=self.env, cwd=self.ws)
            self.assertEqual(self.call(ok=True, history=history), json.loads(original)["decision"])

    def test_identity(self):
        self.call(flags="-IB")
        self.call(revision="0"*40)
        self.call(digest="0"*64)
        self.call(cwd=self.repo)
        alias = self.ws / "alias"
        os.link(self.case, alias)
        try:
            self.call()
        finally:
            alias.unlink()

    def test_reject_input(self):
        self.call(history="b"*64)
        for value in (True, 0, None):
            self.data["input"]["state"]["source_conflict"] = value
            self.case.write_text(json.dumps(self.data))
            self.call()
        self.case.write_text('{"input":null,' + json.dumps({"input":base_input()})[1:])
        self.call()

    def test_drift(self):
        script = self.repo / "skills/loop-engineering/scripts/loop_core.py"
        old = script.read_bytes()
        try:
            script.write_bytes(old + b"\nraise SystemExit(17)\n")
            self.call()
        finally:
            script.write_bytes(old)
        extra = script.parent / "stale.pyc"
        extra.write_bytes(b"unapproved")
        try:
            self.call()
        finally:
            extra.unlink()

    def test_missing_history_and_pending_gate(self):
        del self.data["input"]["state"]["protected_history_sha256"]
        self.case.write_text(json.dumps(self.data))
        self.call()
        self.data["input"]["state"].update(protected_history_sha256="none", human_gate="pending")
        self.case.write_text(json.dumps(self.data))
        self.assertEqual(self.call(ok=True)["route"], "human-gate")

    def test_user_startup_excluded(self):
        startup = self.ws / "sitecustomize.py"
        startup.write_text("raise SystemExit(17)")
        self.env["PYTHONPATH"] = str(self.ws)
        try:
            self.assertEqual(self.call(ok=True)["route"], "implementation-slice")
        finally:
            self.env.pop("PYTHONPATH")
            startup.unlink()

    def test_invalid_and_blocked_gate(self):
        state = self.data["input"]["state"]
        del state["human_gate"]
        self.case.write_text(json.dumps(self.data))
        self.call()
        for value in ("unknown-invalid", "blocked", [], None):
            state["human_gate"] = value
            self.case.write_text(json.dumps(self.data))
            self.call()

    def test_denied_write(self):
        self.data["input"]["request"]["requires_external_write"] = True
        self.case.write_text(json.dumps(self.data))
        self.assertEqual(self.call(ok=True)["violations"], ["external-write-not-authorized"])

    def test_core_rejects_invalid_review(self):
        self.data["input"]["state"]["review"] = []
        self.case.write_text(json.dumps(self.data))
        self.call()

    def test_drift_after_evaluation(self):
        import runpy
        from unittest.mock import patch
        decide = runpy.run_path(str(self.repo / ENTRY))["decide"]
        digest = hashlib.sha256(self.case.read_bytes()).hexdigest()
        original = decide.__globals__["snapshot"]
        calls = []

        def observe(*args):
            calls.append(True)
            if len(calls) == 2:
                self.case.write_bytes(b"{}")
            return original(*args)

        with patch.object(Path, "cwd", return_value=self.ws), patch.dict(
                decide.__globals__, snapshot=observe):
            with self.assertRaises(ValueError):
                decide(str(self.ws), self.revision, digest, "none")
        self.assertEqual(len(calls), 2)

    def test_inventory_git_uses_isolated_environment(self):
        import runpy
        from unittest.mock import patch
        entry = self.repo / ENTRY
        main = runpy.run_path(str(entry))["main"]
        original = subprocess.check_output
        calls = []

        def capture(command, **kwargs):
            env = kwargs.get("env", os.environ)
            calls.append((command, dict(env)))
            return original(command, **kwargs)

        args = [str(entry), str(self.ws), self.revision,
                hashlib.sha256(self.case.read_bytes()).hexdigest(), "none"]
        with patch.object(Path, "cwd", return_value=self.ws), patch.dict(os.environ), (
            patch.dict(main.__globals__, runtime=lambda: None)
        ), patch.object(sys, "argv", args), patch.object(subprocess, "check_output", capture), (
            patch("builtins.print")
        ):
            self.assertEqual(main(), 0)
        self.assertEqual(sum("ls-tree" in command for command, _ in calls), 2)
        for command, env in calls:
            self.assertEqual(command[0], "/usr/bin/git")
            self.assertEqual(env["GIT_CONFIG_NOSYSTEM"], "1")
            self.assertEqual(env["GIT_CONFIG_GLOBAL"], "/dev/null")
            self.assertEqual(env["GIT_NO_REPLACE_OBJECTS"], "1")
            self.assertEqual(env["GIT_NO_LAZY_FETCH"], "1")
