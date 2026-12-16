from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
RESOLVER = ROOT / "scripts" / "project-python"
VALIDATOR = ROOT / "scripts" / "validate-repo.sh"


class ProjectPythonTests(unittest.TestCase):
    def test_imports_leave_no_bytecode_in_parent_or_child(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            for name in ("parent_probe", "child_probe"):
                (root / f"{name}.py").write_text("value = 438\n", encoding="utf-8")
            env = os.environ.copy()
            env.pop("PYTHONDONTWRITEBYTECODE", None)
            env.pop("PYTHONPYCACHEPREFIX", None)
            env["PYTHONPATH"] = folder
            program = (
                "import parent_probe, subprocess, sys\n"
                "print(parent_probe.value, sys.dont_write_bytecode, flush=True)\n"
                "subprocess.run([sys.executable, '-c', "
                "'import child_probe, sys; print(child_probe.value, sys.dont_write_bytecode)'], "
                "check=True)\n"
            )
            result = subprocess.run(
                [str(RESOLVER), "-c", program], env=env, text=True, capture_output=True,
            )
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(["438 True", "438 True"], result.stdout.splitlines())
            self.assertFalse((root / "__pycache__").exists())

    def test_resolver_uses_exact_tracked_version(self) -> None:
        expected = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
        result = subprocess.run(
            [str(RESOLVER), "-c", "import platform; print(platform.python_version())"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.stdout.strip(), expected)

    def test_invalid_explicit_interpreter_fails_closed(self) -> None:
        environment = os.environ.copy()
        environment["CODEX_PROJECT_PYTHON"] = "/bin/sh"
        result = subprocess.run(
            [str(RESOLVER), "-c", "print('must not run')"],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("could not report a Python version", result.stderr)
        self.assertNotIn("must not run", result.stdout)

    def test_minimal_path_requires_a_verified_interpreter(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            scripts = root / "scripts"
            scripts.mkdir()
            resolver = scripts / "project-python"
            resolver.write_bytes(RESOLVER.read_bytes())
            resolver.chmod(0o700)
            (root / ".python-version").write_bytes((ROOT / ".python-version").read_bytes())
            fallback = root / "python3"
            fallback.write_text("#!/bin/sh\necho 0.0.0\n", encoding="utf-8")
            fallback.chmod(0o700)
            for command in ("bash", "dirname", "tr"):
                binary = shutil.which(command)
                self.assertIsNotNone(binary)
                (root / command).symlink_to(binary)
            env = {"PATH": folder, "HOME": folder}
            args = [str(resolver), "-B", "-c", "import sys; print(sys.executable)"]
            rejected = subprocess.run(args, env=env, capture_output=True, text=True)
            self.assertNotEqual(0, rejected.returncode)
            self.assertIn("resolved Python 0.0.0", rejected.stderr)
            self.assertIn("CODEX_PROJECT_PYTHON", rejected.stderr)
            self.assertEqual("", rejected.stdout)
            env["CODEX_PROJECT_PYTHON"] = sys.executable
            accepted = subprocess.run(args, env=env, capture_output=True, text=True)
            self.assertEqual(0, accepted.returncode, accepted.stderr)
            self.assertEqual(sys.executable, accepted.stdout.strip())

    def test_repository_validator_uses_project_resolver(self) -> None:
        validator = VALIDATOR.read_text(encoding="utf-8")

        self.assertIn('PROJECT_PYTHON="$ROOT_DIR/scripts/project-python"', validator)
        self.assertNotRegex(validator, r"(?m)^\s*python3(?:\s|$)")

    def test_readme_source_checkout_commands_use_project_resolver(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")

        self.assertNotRegex(
            readme,
            r'(?m)^python3 (?:scripts/|skills/|"\$(?:ADAPTER|HOOK_RUNNER)")',
        )


if __name__ == "__main__":
    unittest.main()
