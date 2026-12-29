"""Offline W193/W194 controls. No user configuration or live Codex calls."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("controlled", ROOT / "scripts/controlled-decide.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)
inv = guard.inventory


class Controlled(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogs = inv.reviewed_catalogs()
        digest = hashlib.sha256((ROOT / "catalog.yaml").read_bytes()).hexdigest()
        cls.catalog = next(c for c in cls.catalogs if c["catalog_sha256"] == digest)
        cls.source = dict(repository="jeffery777/codex-dev-skills", revision="a" * 40,
                          version=cls.catalog["version"], core=cls.catalog["core"], catalog_sha256=digest)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.work = self.home / "work"
        (self.work / ".git").mkdir(parents=True)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.work)
        self.enterContext(patch.dict(os.environ, {"HOME": str(self.home)}, clear=True))
        self.roots = dict(skills=str(self.home / ".agents/skills"), templates=str(self.home / ".codex/templates"),
                          agent_profiles=str(self.home / ".codex/agents"))
        key = hashlib.sha256("\0".join(self.roots.values()).encode()).hexdigest()
        self.rec = self.home / ".local/state/codex-dev-skills" / f"managed-{key}.json"
        self.rec.parent.mkdir(parents=True)
        self.skills = Path(self.roots["skills"])
        self.install(["codex-delivery-workflow"])
        self.args = SimpleNamespace(workspace=str(self.work), history="none", revision="a" * 40,
                                    case=self.work / "case.yaml", codex="/trusted/codex")
        self.args.case.write_text("id: case\ninput: {state: {source_conflict: false}}\n")

    def install(self, selection):
        groups = inv.expand(self.catalog, selection)
        payload = inv.artifacts(self.catalog, groups)
        for item in payload:
            target = Path(self.roots[item["kind"]]) / item["relative"]
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                copy = shutil.copytree if item["type"] == "directory" else shutil.copy2
                copy(ROOT / item["source"], target)
        self.rec.write_text(json.dumps(dict(schema=1, groups=groups, roots=self.roots,
                                            artifacts=payload, source=self.source)))

    def managed(self):
        return guard.managed(self.home, self.catalogs, self.catalog, self.source)

    def test_subset_superset_and_hidden_alias(self):
        subset = self.managed()[1]
        self.install(list(self.catalog["groups"]))
        self.assertEqual(self.managed()[1], subset)
        extra = next(p for p in self.skills.iterdir() if p.name not in subset)
        shutil.copytree(self.skills / "docs-update", extra / "nested")
        with self.assertRaisesRegex(ValueError, "duplicate skill"):
            self.managed()

    def test_installer_sibling_exception_does_not_qualify_for_controlled_use(self):
        other = self.skills / "unrelated-tool"
        other.mkdir()
        (other / "SKILL.md").write_text("---\nname: unrelated-tool\n---\n")
        (self.skills / "alias-tool").symlink_to(other.name)
        with self.assertRaisesRegex(ValueError, "unresolved skill source alias"):
            self.managed()

    def test_alias_and_template(self):
        alias = self.work / ".agents/skills/other"
        shutil.copytree(self.skills / "docs-update", alias)
        with self.assertRaisesRegex(ValueError, "duplicate skill"):
            self.managed()
        alias.rename(self.home / "held")
        for target in (Path(self.roots["templates"]) / "orchestration/loop-iteration-report.template.md",
                       self.skills / "loop-engineering/scripts/loop_core.py",
                       self.skills / "loop-engineering/references/security-scan-recovery.md"):
            with self.subTest(file=target):
                original = target.read_bytes()
                target.write_bytes(original + b" drift")
                with self.assertRaises(ValueError):
                    self.managed()
                target.rename(self.home / "missing")
                with self.assertRaises((ValueError, OSError)):
                    self.managed()
                (self.home / "missing").rename(target)
                target.write_bytes(original)
                self.managed()

    def test_receipt(self):
        doc = json.loads(self.rec.read_bytes())
        for field, value in (("revision", "b" * 40), ("catalog_sha256", "0" * 64)):
            self.rec.write_text(json.dumps({**doc, "source": {**doc["source"], field: value}}))
            with self.assertRaises(ValueError):
                self.managed()
        entry = next(iter(doc["artifacts"][0]["files"].values()))
        entry["executable"] = int(entry["executable"])
        self.rec.write_text(json.dumps(doc))
        with self.assertRaisesRegex(ValueError, "receipt types"):
            self.managed()
        self.install(["shared-review-gates"])
        with self.assertRaisesRegex(ValueError, "unapproved"):
            self.managed()
        self.rec.rename(self.home / "held")
        with self.assertRaises(ValueError):
            self.managed()

    def test_discovery(self):
        expected = {"one": ("/one", "description")}
        row = dict(name="one", enabled=True, scope="user", pluginId=None, path="/one", description="description")
        guard.check_rows([row, dict(row, name="other")], expected)
        omitted = {k: v for k, v in row.items() if k != "pluginId"}
        guard.check_rows([row, dict(omitted, name="other", path="/other")], expected)
        for rows in ([], [omitted], [row, row], [dict(row, path="/other")], [dict(row, enabled=1)],
                     [dict(row, description="old")], [dict(row, errors=["incomplete"])],
                     [dict(row, pluginId="other")], [dict(row, scope="project")]):
            with self.assertRaises(ValueError):
                guard.check_rows(rows, expected)
        for raw in (b'{}', b'{"installed":[{"name":"other"}]}',
                    b'{"installed":[],"available":[{"name":"other","installed":true}]}'):
            with patch.object(guard, "exchange", side_effect=[b"codex-cli 0.179.0", raw]):
                with self.assertRaises(ValueError):
                    guard.discover(self.args.codex, str(self.work), self.home)

    def test_launch_boundary(self):
        rows = [dict(name=k, enabled=True, scope="user", pluginId=None, path=p, description=d)
                for k, (p, d) in self.managed()[1].items()]
        self.enterContext(patch.object(guard, "check_runtime"))
        self.enterContext(patch.object(inv, "load_source", return_value=(self.catalog, self.source)))
        def git(root, command, *args):
            if command == "show":
                return (root / args[0].removeprefix("HEAD:")).read_bytes()
            return b""

        git_call = self.enterContext(patch.object(inv, "git", side_effect=git))
        self.enterContext(patch.object(sys, "path", sys.path.copy()))
        discovery = self.enterContext(patch.object(guard, "discover", return_value=rows))
        call = self.enterContext(patch.object(guard, "exchange"))
        git_call.side_effect = None
        git_call.return_value = b"unapproved"
        with self.assertRaisesRegex(ValueError, "checkout bytes"):
            guard.controlled(self.args)
        git_call.side_effect = git
        for changes in (dict(workspace="/wrong"), dict(revision="b"*40), dict(history="")):
            with self.assertRaises(ValueError):
                guard.controlled(SimpleNamespace(**{**vars(self.args), **changes}))
        for path in ("/trusted/./codex", "/trusted//codex", "//trusted/codex", "/trusted/codex/",
                     "/trusted/../codex", "codex", "/trusted/codex\0"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "arguments"):
                guard.controlled(SimpleNamespace(**{**vars(self.args), "codex": path}))
        discovery.assert_not_called()
        call.assert_not_called()
        for state in ("{}", "{source_conflict: true}", "{source_conflict: 0}"):
            self.args.case.write_text("input: {state: " + state + "}")
            with self.assertRaises((KeyError, ValueError)):
                guard.controlled(self.args)
        self.args.case.write_text("id: case\ninput: {state: {source_conflict: false, human_gate: pending}}")
        discovery.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            guard.controlled(self.args)
        discovery.side_effect = None
        discovery.return_value = []
        with self.assertRaises(ValueError):
            guard.controlled(self.args)
        call.assert_not_called()
        for bad in (dict(enabled=False), dict(scope="repo"), dict(shortDescription=7), dict(shortDescription=[]), dict(interface=False),
                    dict(interface={"displayName": []})):
            discovery.return_value = [{**rows[0], **bad}, *rows[1:]]
            with self.assertRaises(ValueError):
                guard.controlled(self.args)
            call.assert_not_called()
        discovery.return_value = rows
        denial = dict(status="decided", decision=dict(case_id="case", route="human-gate",
                      classification="human-gate", execution_mode="stop-for-human-gate",
                      next_decision="blocked-by-human-gate", complete=False, violations=["human-gate-pending"],
                      notices=[]))
        call.return_value = (0, denial)
        self.assertEqual(guard.controlled(self.args), denial)
        call.assert_called_once()
        call.assert_called_once_with([sys.executable, "-IB", self.skills / "loop-engineering/scripts/loopctl.py",
                                      "decide", self.args.case, "--protected-history-sha256", "none"], decision=True)
        self.args.history = "7a"*32
        call.reset_mock()
        guard.controlled(self.args)
        call.assert_called_once_with([sys.executable, "-IB", self.skills / "loop-engineering/scripts/loopctl.py",
                                      "decide", self.args.case, "--protected-history-sha256", self.args.history],
                                     decision=True)
        call.return_value = (1, {"status": "rejected", "errors": ["SECRET"]})
        self.assertEqual(guard.controlled(self.args), {"status": "rejected", "errors": ["core-rejected"]})
        call.return_value = (1, denial)
        with self.assertRaises(ValueError):
            guard.controlled(self.args)
        call.reset_mock()

        for file in (self.rec, self.skills / "docs-update/SKILL.md",
                     Path(self.roots["templates"]) / "orchestration/loop-iteration-report.template.md"):
            original = file.read_bytes()

            def change_file(*args):
                file.write_bytes(b"drift")
                return rows

            discovery.side_effect = change_file
            with self.assertRaises(ValueError):
                guard.controlled(self.args)
            call.assert_not_called()
            file.write_bytes(original)
            discovery.side_effect = None
            call.return_value = (0, denial)
            self.assertEqual(guard.controlled(self.args), denial)
            call.assert_called_once()
            call.reset_mock()

        original = self.rec.read_bytes()

        def change_groups(*args):
            self.install(list(self.catalog["groups"]))
            self.managed()
            return rows

        discovery.side_effect = change_groups
        with self.assertRaisesRegex(ValueError, "drift"):
            guard.controlled(self.args)
        call.assert_not_called()
        self.rec.write_bytes(original)

        def drift(*args):
            self.args.case.write_text("changed")
            return rows

        discovery.side_effect = drift
        with self.assertRaisesRegex(ValueError, "drift"):
            guard.controlled(self.args)
        call.assert_not_called()

    def test_exchange(self):
        command = [sys.executable, "-IB", "-c"]
        self.assertEqual(guard.exchange(command + ["print('test')"]), b"test\n")
        for data in ('{"id":1,"result":{},"id":1}', '{"id":true,"result":{}}', '{}'):
            with self.assertRaises((KeyError, ValueError)):
                guard.exchange(command + [f"input(); print({data!r})"], [{"id": 1}])

    def test_argument_errors_are_redacted(self):
        import subprocess
        args = [sys.executable, "-IB", guard.__file__, "/case", "--codex", "/tool",
                "--workspace", "/work", "--revision", "a"*40, "--protected-history-sha256", "none"]
        for extra in (["--unknown=SECRET"], ["SECRET"], ["--revision=SECRET"],
                      ["--protected-history-sha256", "b"*64], ["--codex=/tool"]):
            result = subprocess.run(args + extra, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stderr, b"")
            self.assertEqual(json.loads(result.stdout), dict(status="rejected",
                             errors=["controlled-decide-check-failed"]))

    def test_protocol_limits(self):
        command = [sys.executable, "-IB", "-c"]
        split = """import json, sys
first = json.loads(input())
print(json.dumps(dict(id=first["id"], result={})), flush=True)
print(json.dumps(dict(id=2, result={})), flush=True)
sys.stdin.read()
"""
        with self.assertRaises(ValueError):
            guard.exchange(command + [split], [{"id": 1}, {"id": 2}])
        early = '{"id":1,"result":{}}\n{"id":2,"result":{}}'
        with self.assertRaises(ValueError):
            guard.exchange(command + [f"input(); print({early!r}); input()"], [{"id": 1}, {"id": 2}])
        with patch.object(guard, "LIMIT", 10), self.assertRaises(ValueError):
            guard.exchange(command + ["print('x'*20)"])
        with self.assertRaises(ValueError):
            guard.exchange(command + ['input(); print(\'{"id":1,"method":"test","result":{}}\')'], [{"id": 1}])
        with patch.object(guard.time, "monotonic", side_effect=[0, 21] + [22]*20), self.assertRaises(ValueError):
            guard.exchange(command + ["print('done')"])
        with self.assertRaises(ValueError):
            guard.exchange(command + ["input(); print('partial', end='')"], [{"id": 1}])

    def test_contradictory_listing(self):
        hello = dict(platformFamily="unix", platformOs="macos", codexHome=str(self.home / ".codex"),
                     userAgent="delivery/0.179.0 (macOS)")
        listing = dict(data=[dict(cwd=str(self.work), skills=[], errors=[])], errors=["incomplete"])
        with patch.object(guard, "exchange", side_effect=[b"codex-cli 0.179.0", b'{"installed":[]}',
                                                         (hello, listing)]):
            with self.assertRaisesRegex(ValueError, "unexpected listing"):
                guard.discover("/trusted/codex", str(self.work), self.home)

    def test_bootstrap_error(self):
        import subprocess
        result = subprocess.run([sys.executable, "-IB", "-S", guard.__file__, "/case",
                                 "--codex", "/tool", "--workspace", "/work", "--revision", "a"*40,
                                 "--protected-history-sha256", "none"], capture_output=True, timeout=10)
        self.assertEqual((result.returncode, result.stderr), (1, b""))
        self.assertEqual(json.loads(result.stdout), dict(status="rejected",
                         errors=["controlled-decide-check-failed"]))

    def test_live_protocol_fixture(self):
        server = r"""
import json, sys
home, workspace, mode = sys.argv[1:]
first = json.loads(input())
assert first["method"] == "initialize"
hello = dict(platformFamily="unix", platformOs="macos", codexHome=home+"/.codex",
             userAgent="delivery/0.179.0 (macOS)")
print(json.dumps(dict(id=first["id"], result=hello)), flush=True)
assert json.loads(input()) == {"method":"initialized"}
query = json.loads(input())
assert query["method"] == "skills/list" and query["params"] == {"cwds":[workspace],"forceReload":True}
assert isinstance(query["id"], str) and query["id"] != first["id"]
row = dict(name="one", scope="user", pluginId=None, description="ok", path="/one", enabled=True)
reply = dict(id=query["id"], result=dict(data=[dict(cwd=workspace, skills=[row], errors=[])]))
if mode == "wrong-cwd":
    reply["result"]["data"][0]["cwd"] = home
if mode == "workspace-error":
    reply["result"]["data"][0]["errors"] = [{"path": "/one", "message": "incomplete"}]
if mode == "mixed":
    reply["method"] = "unexpected"
if mode == "number":
    row["shortDescription"] = float("nan")
print(json.dumps(reply), flush=True)
if mode == "trailing":
    sys.stdin.read()
    sys.stdout.buffer.write(bytes([11]))

"""
        exchange = guard.exchange

        def transport(command, requests=None):
            if requests:
                return exchange([sys.executable, "-IB", "-c", server, str(self.home), str(self.work), mode], requests)
            return b"codex-cli 0.179.0" if "--version" in command else b'{"installed":[]}'

        with patch.object(guard, "exchange", side_effect=transport):
            mode = "ok"
            rows = guard.discover("/tool", str(self.work), self.home)
            guard.check_rows(rows, {"one": ("/one", "ok")})
            for mode in ("wrong-cwd", "workspace-error"):
                with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "incomplete discovery"):
                    guard.discover("/tool", str(self.work), self.home)
            for mode in ("mixed", "number", "trailing"):
                with self.assertRaises(ValueError):
                    guard.discover("/tool", str(self.work), self.home)
        for number in (b"NaN", b"Infinity", b"-Infinity", b"1e999"):
            raw = b'{"installed":[],"available":[{"name":"other","x":' + number + b'}]}'
            with patch.object(guard, "exchange", side_effect=[b"codex-cli 0.179.0", raw]):
                with self.assertRaises(ValueError):
                    guard.discover("/tool", str(self.work), self.home)

    def test_ambiguous_case_path(self):
        import contextlib
        import io
        for suffix in ("/", "/.", "//", "/./", ""):
            argv = ["controlled-decide", str(self.args.case) + suffix, "--workspace", str(self.work),
                    "--codex", "/trusted/codex", "--revision", self.args.revision,
                    "--protected-history-sha256", "none"]
            with patch.object(sys, "argv", argv), patch.object(guard, "controlled") as launch:
                launch.return_value = {"status": "decided"}
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(guard.main(), int(bool(suffix)))
                if suffix:
                    launch.assert_not_called()
                else:
                    launch.assert_called_once()
                    self.assertEqual(launch.call_args.args[0].case, self.args.case)

    def test_optional_skill_metadata(self):
        expected = {"one": ("/one", "ok")}
        row = dict(name="one", description="ok", enabled=True, scope="user", pluginId=None, path="/one")
        for fields in ({}, dict(shortDescription=None, interface=None),
                       dict(shortDescription="brief", interface=dict(displayName="One", iconSmall="/icon",
                                                                    defaultPrompt=None))):
            guard.check_rows([{**row, **fields}], expected)
        for fields in (dict(shortDescription=7), dict(shortDescription=[]), dict(interface=False),
                       dict(interface=[]), dict(interface={"brandColor": 7}), dict(interface={"errors": []}),
                       dict(interface={"iconSmall": "relative"}), dict(interface={"iconLarge": "/a/../b"})):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                guard.check_rows([{**row, **fields}], expected)

    def test_duplicate_options_before_preflight(self):
        import contextlib
        import io
        argv = ["controlled-decide", str(self.args.case), "--workspace", str(self.work),
                "--codex", self.args.codex, "--revision", self.args.revision,
                "--protected-history-sha256", "none"]
        for extra in ([], ["--workspace", str(self.work)], ["--codex=/other"],
                      ["--revision", "b"*40], ["--protected-history-sha256=" + "c"*64]):
            with patch.object(sys, "argv", argv + extra), patch.object(guard, "controlled") as launch:
                launch.return_value = {"status": "decided"}
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(guard.main(), int(bool(extra)))
                self.assertEqual(launch.call_count, int(not extra))

    def test_duplicate_result_with_matching_id(self):
        server = """
import json, sys
key = json.dumps(json.loads(input())["id"])
print('{"id":' + key + ',"result":{}' + sys.argv[1] + '}')
"""
        command = [sys.executable, "-IB", "-c", server]
        self.assertEqual(guard.exchange(command + [""], [{"id": 1}]), [{}])
        with self.assertRaisesRegex(ValueError, "duplicate JSON key: result"):
            guard.exchange(command + [',"result":{}'], [{"id": 1}])
