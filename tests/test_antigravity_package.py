"""Package admission, rollback, and explicit terminal decision boundaries."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "scripts/antigravity-package.py"
api = runpy.run_path(str(TOOL))


@unittest.skipUnless(os.name == "posix", "POSIX permissions required")
class PackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.root = self.work / "state"
        self.root.mkdir(mode=0o700)
        self.a, self.b = self.package("a"), self.package("b")
        self.case = self.work / "case.json"
        self.case.write_text(json.dumps({"id": "fixture", "input": {
            "request": {"requires_external_write": True},
            "state": {"human_gate": "not_required", "source_conflict": False,
                      "protected_history_sha256": "none"}}}))
        self.case.chmod(0o600)

    def package(self, label):
        files = {key: (REPO / name).read_bytes() for key, name in api["FILES"].items()}
        files["manifest.json"] = api["manifest"](files, label * 40, label * 64)
        target = self.work / label
        api["write_copy"](target, files)
        for path in target.iterdir():
            path.chmod(0o600)
        return api["digest"](files["manifest.json"])

    def command(self, *args, ok=True):
        result = subprocess.run([sys.executable, "-ISB", TOOL, *args], cwd=self.work,
                                env={"PATH": ""}, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0 if ok else 1, result)
        return json.loads(result.stdout)

    def test_round_trip_without_path(self):
        other = self.root / "keep"
        other.write_text("user")
        old = "none"
        for key, pin in (("a", self.a), ("b", self.b)) * 2:
            self.command("install", self.root, old, self.work / key, pin)
            result = self.command("decide", self.root, pin, self.case,
                                  api["digest"](self.case.read_bytes()), "none")
            self.assertEqual(result["decision"]["violations"], ["external-write-not-authorized"])
            self.assertEqual(result["source"]["revision"], key * 40)
            old = pin
        self.command("remove", self.root, self.a, ok=False)
        self.command("remove", self.root, old)
        self.assertFalse((self.root / "current").exists())
        self.assertTrue(api["inspect"](self.root / old, old))
        self.assertEqual(other.read_text(), "user")

    def test_failure_before_commit_keeps_previous(self):
        switch = api["switch"]
        switch(self.root, "none", self.work / "a", self.a)
        with patch("os.replace", side_effect=OSError):
            with self.assertRaises(OSError):
                switch(self.root, self.a, self.work / "b", self.b)
        self.assertTrue(api["current"](self.root, self.a))
        (self.root / self.b / "LICENSE").write_text("drift")
        with self.assertRaises(ValueError):
            switch(self.root, self.a, self.work / "b", self.b)

    def test_untrusted_payload(self):
        self.command("install", self.root, "none", self.work / "a", self.b, ok=False)
        (self.work / "a/extra").touch()
        self.command("install", self.root, "none", self.work / "a", self.a, ok=False)
        os.link(self.work / "b/loop_core.py", self.work / "other")
        self.command("install", self.root, "none", self.work / "b", self.b, ok=False)
        self.assertFalse((self.root / "current").exists())

    def test_discovery_and_alias(self):
        alias = self.work / "alias"
        alias.symlink_to(self.root)
        self.command("install", alias, "none", self.work / "a", self.a, ok=False)
        hidden = self.work / ".hidden"
        hidden.mkdir(mode=0o700)
        self.command("install", hidden, "none", self.work / "a", self.a, ok=False)
        (self.work / ".agents").mkdir()
        self.command("install", self.root, "none", self.work / "a", self.a, ok=False)

    def test_reverify_input_and_active(self):
        self.command("install", self.root, "none", self.work / "a", self.a)
        args = ("decide", self.root, self.a, self.case)
        self.command(*args, self.a, "none", ok=False)
        self.command(*args, api["digest"](self.case.read_bytes()), self.a, ok=False)
        self.case.write_text(self.case.read_text().replace("false", "true"))
        self.command(*args, api["digest"](self.case.read_bytes()), "none", ok=False)
        (self.root / self.a / "loop_core.py").write_text("raise SystemExit(0)")
        self.command(*args, api["digest"](self.case.read_bytes()), "none", ok=False)
        self.command("remove", self.root, self.a, ok=False)

    def test_builder_admission(self):
        from unittest.mock import Mock
        revision = "b" * 40
        source = self.work / "source"
        source.mkdir()
        output = self.work / "output"
        git = Mock()
        inv = {"git": git, "load_source": lambda *_: (None, {
            "revision": revision, "catalog_sha256": "a" * 64}), "reviewed_catalogs": list}
        with patch("runpy.run_path", return_value=inv):
            git.side_effect = [bytes(source), b"?? dirty"]
            with self.assertRaises(ValueError):
                api["build"](source, revision, output)
            git.side_effect = [bytes(source), b""]
            with self.assertRaises(ValueError):
                api["build"](source, "a" * 40, output)
            self.assertFalse(output.exists())
            git.side_effect = [bytes(source), b"", b"3.12.9", b"core", b"template", b"license"]
            pin = api["build"](source, revision, output)["built"]
            self.assertEqual(api["inspect"](output, pin)["loop_core.py"], b"core")

    def test_interruption_after_switch(self):
        api["switch"](self.root, "none", self.work / "a", self.a)
        replace = os.replace

        def interrupt(*args):
            replace(*args)
            raise InterruptedError()

        with patch("os.replace", side_effect=interrupt), self.assertRaises(InterruptedError):
            api["switch"](self.root, self.a, self.work / "b", self.b)
        self.assertTrue(api["current"](self.root, self.b))
        api["switch"](self.root, self.b, self.work / "a", self.a)
        self.assertTrue(api["current"](self.root, self.a))
