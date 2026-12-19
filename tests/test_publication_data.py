"""Use a disposable repository and fake scanner. No real credentials or remotes."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class PublicationDataTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.bin = self.root / "tools"
        self.bin.mkdir()
        self.script = self.bin / "check-publication-data.py"
        shutil.copyfile(Path(__file__).resolve().parents[1] / "scripts" / self.script.name, self.script)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GITLEAKS_"))}
        self.env.update(HOME=str(self.root), PATH=str(self.bin), GIT_CONFIG_NOSYSTEM="1")
        (self.bin / "git").symlink_to(shutil.which("git"))
        self.scanner = self.bin / "gitleaks"
        self.scanner.write_text(
            "#!" + sys.executable + "\nimport os, sys\n"
            "assert 'GITLEAKS_CONFIG' not in os.environ\n"
            "assert '--ignore-gitleaks-allow' in sys.argv\n"
            "data = sys.stdin.buffer.read()\n"
            "print('FAKE_DIAGNOSTIC', file=sys.stderr)\n"
            "sys.exit(17 if b'SYNTHETIC_MARKER' in data else 0)\n"
        )
        self.scanner.chmod(0o700)
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic")
        self.git("config", "user.email", "check@example.invalid")
        self.file = self.root / "file"
        self.stage("original\n")
        self.initial = self.commit("initial")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, env=self.env).decode().strip()

    def stage(self, content):
        self.file.write_text(content)
        self.git("add", "--", self.file.name)

    def commit(self, message):
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def check(self, code, *args):
        launcher = (
            "import getpass, runpy, socket, sys\n"
            "getpass.getuser = lambda: 'fixture-user-458'\n"
            "socket.gethostname = lambda: 'fixture-host-458'\n"
            "sys.argv.pop(0)\n"
            "runpy.run_path(sys.argv[0], run_name='__main__')\n"
        )
        result = subprocess.run([sys.executable, "-c", launcher, str(self.script), *args], cwd=self.root,
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stdout)
        self.assertEqual(result.stderr, "")
        for marker in ("SYNTHETIC_MARKER", "FAKE_DIAGNOSTIC", "example.invalid", str(self.root)):
            self.assertNotIn(marker, result.stdout)
        return json.loads(result.stdout)

    def test_index_ignores_working_copy_and_local_allowlist(self):
        self.env["GITLEAKS_CONFIG"] = "unused"
        self.stage("clean text")
        self.file.write_text("SYNTHETIC_MARKER")
        self.assertEqual(self.check(0, "--staged")["review"], [])
        self.stage("SYNTHETIC_MARKER")
        self.file.write_text("clean text")
        self.assertEqual(self.check(1, "--staged")["review"][0]["categories"], ["gitleaks"])

    def test_full_history_includes_intermediate_content_and_metadata(self):
        self.assertEqual(self.check(1, "--commit", self.initial)["files"], 1)
        self.stage("SYNTHETIC_MARKER")
        middle = self.commit("intermediate")
        self.stage("original\n")
        tip = self.commit("SYNTHETIC_MARKER")
        self.assertEqual(self.git("diff", self.initial, tip), "")
        flags = self.check(1, "--commit", middle)["review"]
        self.assertEqual([f["part"] for f in flags], ["commit", "blob"])
        self.assertEqual(self.check(1, "--commit", tip)["review"], [
            {"part": "commit", "number": 0, "categories": ["email", "gitleaks"]}
        ])
        self.check(2, "--commit", tip[:8])

    def test_merge_relative_to_first_parent(self):
        main = self.git("branch", "--show-current")
        self.git("switch", "-qc", "topic")
        self.stage("SYNTHETIC_MARKER")
        self.commit("topic change")
        self.git("switch", "-q", main)
        self.file = self.root / "other"
        self.stage("unrelated")
        self.commit("main change")
        self.git("merge", "--no-ff", "-qm", "merge topic", "topic")
        result = self.check(1, "--commit", self.git("rev-parse", "HEAD"))
        self.assertEqual(result["files"], 1)
        self.assertEqual(result["review"][-1]["categories"], ["gitleaks"])

    def test_index_drift_invalidates_result(self):
        self.stage("clean")
        self.scanner.write_text(
            "#!" + sys.executable + "\nimport pathlib, subprocess\n"
            "root = pathlib.Path(__file__).resolve().parents[1]\n"
            "(root / 'file').write_text('changed')\n"
            "subprocess.run(['git', 'add', 'file'], cwd=root, check=True)\n"
        )
        self.check(2, "--staged")
        self.assertEqual(self.git("show", ":file"), "changed")

    def test_sensitive_path_and_credentials_only_emit_categories(self):
        self.file = self.root / ".env"
        self.stage("password = synthetic\n" + "/Us" + "ers/fixture/project\n")
        self.assertEqual(self.check(1, "--staged")["review"], [
            {"number": 1, "part": "name", "categories": ["private-path"]},
            {"number": 1, "part": "blob", "categories": ["credential", "private-path"]},
        ])

    def test_empty_binary_tool_failure_and_missing_tool_are_incomplete(self):
        self.check(2, "--staged")
        self.stage("unsupported\0content")
        self.check(2, "--staged")
        self.stage("clean")
        self.scanner.write_text("#!" + sys.executable + "\nraise SystemExit(3)\n")
        self.check(2, "--staged")
        self.scanner.rename(self.bin / "disabled")
        self.check(2, "--staged")

    def test_missing_object_and_alternate_index_stop(self):
        self.stage("clean")
        self.env["GIT_INDEX_FILE"] = str(self.root / "alternate")
        self.check(2, "--staged")
        del self.env["GIT_INDEX_FILE"]
        self.git("update-index", "--add", "--cacheinfo", "100644", "a" * len(self.initial), "absent")
        self.check(2, "--staged")
