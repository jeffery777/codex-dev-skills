"""The formal controller and offline CLI share one current execution binding.

Only GitHub HTTP responses and the reviewer executable are synthetic. Production
run, assembly, controller main, policy, validation, and check readback execute.
"""
from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import json
import os
import subprocess
from pathlib import Path
import unittest
from unittest import mock

from tests import test_review_execution as local_tests

execution, v3_fixture, review = local_tests.execution, local_tests.v3_fixture, local_tests.review

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("execution_control", ROOT / "scripts/collect-exact-head-merge-readiness.py")
control = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(control)


class FormalControllerExecutionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = local_tests.ProducerTests("test_run_and_idempotent_adoption")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        home = mock.patch.dict(os.environ, {"HOME": str(self.fixture.root)})
        home.start()
        self.addCleanup(home.stop)
        self.fixture.state = execution.state_for(self.fixture.request["repository"])
        self.fixture.state.mkdir(parents=True, mode=0o700)
        self.row = self.fixture.run_review()
        self.payload = v3_fixture()
        receipt = self.payload["receipt"]
        target = self.row["target"]
        receipt.update(repository=target["repository"], pr_number=target["pr_number"], reviewed_base_sha=target["base_sha"], reviewed_head_sha=target["head_sha"], reviewed_merge_base_sha=target["merge_base_sha"], reviewed_range_identity_digest=target["range_identity_digest"])
        self.policy = json.loads((ROOT / ".github/exact-head-merge-readiness-policy.json").read_bytes())
        ci = dict(self.policy["required_upstream_workflows"][0], workflow_run_id=456, workflow_attempt=1,
                  head_sha=target["head_sha"], conclusion="success", run_display_title=f"Repository Validation PR #173 @ {target['head_sha']}", details_url="https://github.com/test/repo/actions/runs/456")
        receipt["required_ci"] = [ci]
        receipt["required_ci_policy"] = dict(self.policy["required_ci_policy"], required_workflows=self.policy["required_upstream_workflows"])
        bundle = receipt.pop("review_execution")
        request_path = self.fixture.root / "request.json"
        request_path.write_text(json.dumps(self.fixture.request))
        self.receipt_path = self.fixture.root / "receipt.json"
        self.receipt_path.write_text(json.dumps(receipt))
        requirement_path = self.fixture.root / "requirements.json"
        bundle["requirements"]["range_digest"] = target["range_identity_digest"]
        requirement_path.write_text(json.dumps(bundle["requirements"]))
        self.output = self.fixture.root / "adopted.json"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, execution.main(["adopt", "--reviewed-limitations", self.row["report_digest"], "--state-dir", str(self.fixture.state), "--task", "merge", "--receipt", str(self.receipt_path), "--requirements", str(requirement_path), "--output", str(self.output)]))
        self.receipt = json.loads(self.output.read_bytes())
        self.trace = []
        self.check = {}
        self.ci = ci
        self.target = target

    def test_executor_inside_reviewed_tree_is_rejected_at_all_entries(self):
        root = self.fixture.root
        out = root / "unexpected"
        request = json.loads((root / "request.json").read_bytes())
        request["task"] = "fresh"
        (root / "fresh.json").write_text(json.dumps(request))
        for action, args in (
            ("run", ["--request", str(root / "fresh.json")]),
            ("resume", ["--request", str(root / "request.json")]),
            ("adopt", ["--receipt", str(self.receipt_path), "--task", "merge",
                       "--requirements", str(root / "requirements.json")]),
        ):
            err = io.StringIO()
            with self.subTest(action=action), contextlib.redirect_stderr(err), \
                 mock.patch.object(execution, "__file__", str(self.fixture.repo / "runner.py")), \
                 mock.patch.object(execution, "default_profile", return_value=self.row["qualification"]):
                self.assertEqual(1, execution.main([action, *args, "--output", str(out)]))
                self.assertIn("review executor inside reviewed worktree", err.getvalue())
                self.assertFalse(out.exists())

    def test_wrong_state_directory_or_unacknowledged_limitations(self):
        for state, reason in ((self.fixture.root / "alternate", "wrong repository state"),
                              (self.fixture.state, "review coverage unresolved")):
            out = self.fixture.root / "invalid"
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                result = execution.main(["adopt", "--state-dir", str(state), "--task", "merge",
                                         "--receipt", str(self.receipt_path), "--requirements",
                                         str(self.fixture.root / "requirements.json"), "--output", str(out)])
            self.assertEqual(result, 1)
            self.assertIn(reason, err.getvalue())
            self.assertFalse(out.exists())

    def test_adopt_rejects_incomplete_receipts_and_in_tree_output(self):
        original = json.loads(self.receipt_path.read_bytes())
        for field in ("receipt_sequence", "required_ci", "head_sha", "output"):
            with self.subTest(field=field):
                receipt = copy.deepcopy(original)
                out = self.fixture.root / "refused"
                if field == "head_sha":
                    receipt["required_ci"][0][field] = "a" * 40
                elif field == "output":
                    out = self.fixture.repo / "adopted.json"
                else:
                    del receipt[field]
                self.receipt_path.write_text(json.dumps(receipt))
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    result = execution.main(["adopt", "--task", "merge", "--receipt", str(self.receipt_path),
                                             "--requirements", str(self.fixture.root / "requirements.json"),
                                             "--reviewed-limitations", self.row["report_digest"], "--output", str(out)])
                self.assertEqual(1, result)
                self.assertIn("inside reviewed worktree" if field == "output" else "invalid local receipt", err.getvalue())
                self.assertFalse(out.exists())
        self.assertEqual(self.row, execution.recheck(self.fixture.state, "merge"))

    def test_prompt_binds_role_and_profile(self):
        prompt = (self.fixture.state / "merge/1/input").read_text()
        self.assertIn("Assigned role: merge-review-deep", prompt)
        self.assertIn("emphasis on correctness", prompt)

    def transport(self, client, method, path, *, body=None, **kwargs):
        path = path.removeprefix("/repos/test/repo").split("?", 1)[0]
        head = self.target["head_sha"]
        pull = dict(number=173, state="open", draft=False, mergeable=True, mergeable_state="clean", base=dict(sha=self.target["base_sha"]), head=dict(sha=head))
        comment = dict(id=321, author_association="OWNER", html_url="https://github.com/test/repo/pull/173#issuecomment-321", body=json.dumps(self.receipt))
        if path == "":
            result = dict(full_name="test/repo", default_branch="main")
        elif path == "/pulls/173":
            result = pull
        elif path.endswith("/pulls"):
            result = [pull]
        elif path.endswith("/check-runs") and method == "GET":
            result = dict(total_count=int(bool(self.check)), check_runs=[self.check.copy()] if self.check else [])
        elif path.startswith("/check-runs"):
            if body:
                self.check.update(body, id=901, app=dict(id=100001, slug="exact-head-gate"))
                if "conclusion" in body:
                    self.trace.append(body["conclusion"])
            result = self.check.copy()
        elif path == "/issues/173/comments":
            result = [comment]
        elif path == "/issues/comments/321":
            result = comment
        elif path.startswith("/compare/"):
            result = dict(merge_base_commit=dict(sha=self.target["merge_base_sha"]))
        elif path.startswith("/contents/"):
            result = dict(type="file", path=path[10:], sha=control.policy_blob_sha((ROOT / ".github/exact-head-merge-readiness-policy.json").read_bytes()) if path.endswith(".json") else self.ci["workflow_blob_sha"])
        elif path.endswith("/runs"):
            result = dict(total_count=1, workflow_runs=[dict(id=456, run_attempt=1, workflow_id=self.ci["workflow_id"], display_title=self.ci["run_display_title"], head_sha=head, html_url=self.ci["details_url"], event="pull_request", status="completed", conclusion="success", path=self.ci["workflow_path"], name=self.ci["workflow_name"])])
        elif path.startswith("/actions/workflows/"):
            result = dict(id=self.ci["workflow_id"], name=self.ci["workflow_name"], path=self.ci["workflow_path"], state="active")
        elif path == "/graphql":
            result = dict(data=dict(repository=dict(pullRequest=dict(reviewThreads=dict(nodes=[], pageInfo=dict(hasNextPage=False))))))
        else:
            raise AssertionError((method, path))
        return json.dumps(result).encode(), {}

    def controller(self):
        event = self.fixture.root / "event.json"
        event.write_text("{}")
        output = self.fixture.root / "controller.json"
        argv = ["--repository", "test/repo", "--event-path", str(event), "--policy", str(ROOT / ".github/exact-head-merge-readiness-policy.json"), "--output", str(output), "--pr-number", "173", "--workflow-name", "Exact-Head Merge Readiness Controller", "--workflow-run-id", "900", "--run-url", "https://github.com/test/repo/actions/runs/900", "--expected-head", self.target["head_sha"], "--expected-app-id", "100001", "--expected-app-slug", "exact-head-gate"]
        def request(client, *args, **kwargs):
            return self.transport(client, *args, **kwargs)
        with mock.patch.object(control.GitHubClient, "request", request), mock.patch.dict(os.environ, {"EXACT_HEAD_GATE_TOKEN": "synthetic-app", "REPOSITORY_READ_TOKEN": "synthetic-reader"}), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as errors:
            rc = control.main(argv)
        return rc, output, errors.getvalue()

    def test_complete_current_execution_reaches_success_and_offline_cli(self):
        rc, output, errors = self.controller()
        self.assertEqual(0, rc, errors)
        self.assertEqual(["success"], self.trace)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, review.main([str(output)]))
        self.assertEqual(self.row, json.loads(output.read_bytes())["receipt"]["review_execution"]["executions"][0])

    def test_configured_private_run_adoption_and_hosted_readback(self):
        root = self.fixture.root
        request = dict(self.fixture.request, task="replacement", model="fixture-next", effort="high")
        path = root / "replacement.json"
        path.write_text(json.dumps(request))
        preview, result, adopted = [root / name for name in ("preview", "result", "adopted")]
        run = ["run", "--request", str(path)]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0, execution.main(run + ["--preview-selection", "--output", str(preview)]))
            token = execution.load(preview)["confirmation"]
            self.assertEqual(0, execution.main(run + ["--confirmed-selection", token, "--output", str(result)]))
            row = execution.load(result)
            adopt = ["adopt", "--task", request["task"], "--receipt", str(self.receipt_path),
                     "--requirements", str(root / "requirements.json"), "--output", str(adopted),
                     "--reviewed-limitations", row["report_digest"]]
            for flags in ([], ["--reviewed-selection", self.row["result_digest"]]):
                self.assertEqual(1, execution.main(adopt + flags))
                self.assertFalse(adopted.exists())
            self.assertEqual(0, execution.main(adopt + ["--reviewed-selection", row["result_digest"]]))
        self.receipt = execution.load(adopted)
        rc, output, errors = self.controller()
        self.assertEqual(0, rc, errors)
        self.assertEqual(["success"], self.trace)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, review.main([str(output)]))
        del self.receipt["review_execution"]["reviewed_selections"]
        with self.assertRaisesRegex(execution.EvidenceError, "selection adoption mismatch"):
            execution.validate_bundle(self.receipt["review_execution"], self.receipt)

    def test_renumbered_pr_requires_disposition_but_cannot_supply_the_current_role(self):
        self.fixture.request.update(task="other", pr_number=17)
        other = self.fixture.run_review(TEST_FINDINGS="1")
        finding = other["findings"][0]
        output = self.fixture.root / "renumbered.json"

        def adopt(row, expected):
            errors = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errors):
                rc = execution.main(["adopt", "--task", row["task"], "--receipt", str(self.receipt_path),
                                     "--requirements", str(self.fixture.root / "requirements.json"),
                                     "--reviewed-limitations", row["report_digest"], "--output", str(output)])
            self.assertEqual(expected, rc, errors.getvalue())
            self.assertEqual(expected == 0, output.exists())
            return errors.getvalue()

        self.assertIn(finding["finding_id"], adopt(self.row, 1))
        receipt = json.loads(self.receipt_path.read_bytes())
        receipt["dispositions"] = [dict(finding_id=finding["finding_id"], severity=finding["severity"],
                                        disposition="rejected", evidence="Independently checked fixture")]
        receipt["reviewed_findings_digest"] = execution.seal({k: receipt[k] for k in ("findings", "dispositions")})
        fixed = dict(receipt, dispositions=[dict(receipt["dispositions"][0], disposition="fixed")])
        fixed["reviewed_findings_digest"] = execution.seal({k: fixed[k] for k in ("findings", "dispositions")})
        self.receipt_path.write_text(json.dumps(fixed))
        self.assertIn(finding["finding_id"], adopt(self.row, 1))
        self.receipt_path.write_text(json.dumps(receipt))
        self.assertIn("execution target pr_number", adopt(other, 1))
        adopt(self.row, 0)
        self.receipt = json.loads(output.read_bytes())
        self.assertEqual([self.row], self.receipt["review_execution"]["history"])
        rc, _, errors = self.controller()
        self.assertEqual(0, rc, errors)
        self.assertEqual(["success"], self.trace)

    def test_no_scan_rejects_report_inputs(self):
        for flag in ("--reviewed-report", "--confirmed-execution"):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = execution.main(["adopt", "--receipt", str(self.receipt_path), "--task", "merge",
                                     "--requirements", str(self.fixture.root / "requirements.json"),
                                     flag, "unexpected", "--output", str(self.fixture.root / "unused")])
            self.assertEqual(rc, 1)
            self.assertIn("unexpected native scan", err.getvalue())

    def test_native_scan_must_be_verified_before_adoption(self):
        directory = self.fixture.root / "scan"
        directory.mkdir()
        validator = self.fixture.root / "validate_scan_contract.py"
        validator.write_text("""import json, sys
from pathlib import Path
root = Path(sys.argv[2])
print(json.dumps(dict(status="valid", manifestPath=str(root/"scan-manifest.json"),
                      findingsPath=str(root/"findings.json"), reportPath=str(root/"report.md"))))
""")
        requirements = self.fixture.root / "requirements.json"
        inputs = json.loads(requirements.read_bytes())
        inputs["security_diff_scan"] = dict(required=True, rationale="Required separate tool")
        requirements.write_text(json.dumps(inputs))
        scan = dict(id="fixture", status="completed", completedAt="2026-01-01T00:00:00Z",
                    producer=dict(name="codex-security-plugin", version="fixture"), mode="branch_diff",
                    target=dict(kind="git_diff", remote="https://github.com/test/repo",
                                baseRevision=self.target["merge_base_sha"], headRevision=self.target["head_sha"],
                                snapshotDigest="codex-security-snapshot/v1:sha256:" + "a"*64), review=dict(excludedPaths=[]),
                    scope=dict(includePaths=["."], excludePaths=[]))
        findings = dict(scanId="fixture", findings=[])
        manifest = directory / "scan-manifest.json"
        output = self.fixture.root / "new-adoption"
        args = ["adopt", "--task", "merge", "--receipt", str(self.receipt_path),
                "--requirements", str(requirements), "--output", str(output),
                "--reviewed-limitations", self.row["report_digest"]]

        report = directory / "report.md"
        reviewed = execution.digest(b"private report")
        validator_source = validator.read_text()

        def run(case, value, result, expected):
            validator.write_text(validator_source.replace('root/"report.md"', 'root/"wrong.md"')
                                 if case == "wrong-path" else validator_source)
            report_hash = execution.digest(b" ") if case == "blank" else reviewed
            if case != "no-file":
                report.write_bytes({"mixed": b"another report", "blank": b" "}.get(case, b"private report"))
            content = json.dumps(result).encode()
            (directory / "findings.json").write_bytes(content)
            value = dict(value, artifacts=[dict(path="findings.json", sha256=execution.digest(content))])
            if case in ("sealed-mismatch", "sealed"):
                value["artifacts"].append(dict(path="report.md", sha256=reviewed if case == "sealed" else "0"*64))
            manifest.write_text(json.dumps(dict(schemaVersion="1.0", documentType="codex-security.scan-manifest", scan=value)))
            extra = ["--scan-dir", str(directory), "--scan-validator", str(validator),
                     "--reviewed-scan", execution.digest(manifest.read_bytes())]
            confirmation = extra[-1] + ":" + report_hash
            if case == "extra-note" or ("limitations" in value["scope"] and case != "unread"):
                extra.extend(["--reviewed-limitations", extra[-1]])
            if case != "unconfirmed":
                extra.extend(["--confirmed-coverage", extra[-1]])
            if case != "no-digest":
                extra.extend(["--reviewed-report", report_hash])
            if case != "no-confirmation":
                extra.extend(["--confirmed-execution", confirmation if case != "stale" else confirmation[:-2] + "xx"])
            if case == "missing":
                extra = []
            if case == "old":
                extra[5] = "a"*64
            original_validate = execution.validate_bundle

            def validate(bundle, receipt):
                original_validate(bundle, receipt)
                if case == "late-change":
                    report.write_bytes(b"changed after review")

            with mock.patch.object(execution, "validate_bundle", validate), contextlib.redirect_stderr(io.StringIO()) as err, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(expected, execution.main(args + extra), (case, err.getvalue()))
            self.assertEqual(output.exists(), expected == 0, case)
            if case in ("partial", "deferred", "excluded", "warning"):
                self.assertIn("scan coverage unresolved", err.getvalue())
            if case == "coverage-ref":
                self.assertIn("legacy scan coverage needs separate review", err.getvalue())
            if case == "unread":
                reason = "unresolved failed-attempt finding" if result["findings"] else "review coverage unresolved"
                self.assertIn(reason, err.getvalue())
                self.assertNotIn("Synthetic coverage note", err.getvalue())
            if case == "other-pr-unresolved":
                self.assertIn(other_id, err.getvalue())
            if case == "old":
                self.assertIn("wrong reviewed scan manifest", err.getvalue())

            if case in ("no-confirmation", "stale"):
                self.assertIn("native execution confirmation missing or stale", err.getvalue())
            if case in ("no-digest", "mixed", "blank"):
                self.assertIn("wrong reviewed scan report", err.getvalue())
            if case == "sealed-mismatch":
                self.assertIn("sealed report mismatch", err.getvalue())
            if case == "late-change":
                self.assertIn("native scan file changed", err.getvalue())
            if case == "wrong-path":
                self.assertIn("wrong native report path", err.getvalue())
            if case == "synthetic":
                self.assertIn("synthetic or unsupported scan provenance", err.getvalue())

        for case in ("no-file", "wrong-path", "late-change", "no-digest", "no-confirmation", "stale", "mixed", "blank", "sealed-mismatch"):
            run(case, scan, findings, 1)
        run("sealed", scan, findings, 0)
        output.rename(self.fixture.root / "sealed-result")
        for changes in (dict(extensions={"mock": True}), dict(extensions={"mock": 0}),
                        dict(extensions=None), dict(scope=dict(scan["scope"], runtimeStatus="mock")),
                        dict(extensions={"mock": False}, scope=dict(scan["scope"], runtimeStatus="mock")),
                        dict(scope=dict(scan["scope"], runtimeStatus="unknown"))):
            run("synthetic", dict(scan, **changes), dict(findings, findings=[{"id": "fictional"}]), 1)
        self.assertFalse(list(self.fixture.state.glob("scan-*.json")))
        run("missing", scan, findings, 1)
        run("unconfirmed", scan, findings, 1)
        run("old", scan, findings, 1)
        run("failed", dict(scan, status="interrupted"), findings, 1)
        run("other", dict(scan, target=dict(scan["target"], headRevision="f"*40)), findings, 1)
        local = dict(scan, target={k: v for k, v in scan["target"].items() if k != "remote"},
                     scope=dict(scan["scope"], limitations=["Synthetic coverage note"]))
        run("unconfirmed", local, findings, 1)
        run("wrong-base", dict(local, target=dict(local["target"], baseRevision="e"*40)), findings, 1)
        run("wrong-head", dict(local, target=dict(local["target"], headRevision="f"*40)), findings, 1)
        for remote in ("https://github.com/test/other", "", None, 1):
            run("wrong-repo", dict(local, target=dict(local["target"], remote=remote)), findings, 1)
        run("partial", dict(scan, review=dict(excludedPaths=["example"])), findings, 1)
        run("deferred", dict(scan, reviewState=dict(deferred=["work"])), findings, 1)
        run("coverage-ref", dict(scan, coverageRef="legacy"), findings, 1)
        run("excluded", dict(local, scope=dict(local["scope"], excludePaths=["file"])), findings, 1)
        run("warning", dict(local, warnings=["Incomplete"]), findings, 1)
        run("extra-note", scan, findings, 1)
        run("unread", local, findings, 1)
        for invalid in (None, "text", ["  "], [1]):
            run("malformed", dict(local, scope=dict(local["scope"], limitations=invalid)), findings, 1)
        change_origin = ["git", "-C", str(self.fixture.repo), "remote", "set-url", "origin"]
        subprocess.run(change_origin + ["https://github.com/test/other"], check=True)
        try:
            run("wrong-origin", local, findings, 1)
        finally:
            subprocess.run(change_origin + ["https://github.com/test/repo.git"], check=True)
        run("local", local, findings, 0)
        bound = json.loads(output.read_bytes())["review_execution"]["native_scan"]
        self.assertEqual((bound["repository_binding"], bound["limitations_count"]), ("origin-and-commits", 1))
        self.assertEqual(bound["report_digest"], reviewed)
        self.assertNotIn("private report", output.read_text())
        for change in (dict(contract="native-diff-scan/v1"), dict(report_digest="0"*64),
                       dict(confirmed_execution=None)):
            with self.assertRaises(execution.EvidenceError):
                execution.validate_scan(dict(bound, **change), self.target, [])
        for name in ("scan-manifest.json", "report.md", "findings.json"):
            path = directory / name
            original_bytes = path.read_bytes()
            path.write_bytes(original_bytes + b" ")
            with self.assertRaisesRegex(execution.EvidenceError, "native scan file changed"):
                execution.check_scan_files(directory, bound)
            path.write_bytes(original_bytes)
        output.rename(self.fixture.root / "local-result")
        flagged = dict(findings, findings=[{"id": "open"}])
        original = self.receipt_path.read_bytes()
        run("mixed", local, flagged, 1)
        self.assertEqual(len(list(self.fixture.state.glob("scan-*.json"))), 1)
        run("unread", local, flagged, 1)
        self.assertEqual(len(list(self.fixture.state.glob("scan-*.json"))), 1)
        partial = json.loads(original)
        del partial["dispositions"]
        self.receipt_path.write_text(json.dumps(partial))
        run("partial-receipt", dict(scan, status="interrupted"), flagged, 1)
        self.assertEqual(len(list(self.fixture.state.glob("scan-*.json"))), 2)
        self.receipt_path.write_bytes(original)
        run("interrupted", dict(scan, status="interrupted"), flagged, 1)
        self.assertEqual(len(list(self.fixture.state.glob("scan-*.json"))), 2)
        target = dict(self.target, pr_number=174)
        with self.assertRaisesRegex(execution.EvidenceError, "incomplete scan"):
            execution.read_scan(directory, validator, execution.digest(manifest.read_bytes()), target, self.fixture.state)
        with self.assertRaisesRegex(execution.EvidenceError, "unresolved failed-attempt finding"):
            execution.collect_history(self.fixture.state, target)
        run("unresolved", scan, flagged, 1)
        run("clean-with-prior", scan, findings, 1)
        record = next(p for p in self.fixture.state.glob("scan-*.json")
                      if json.loads(p.read_bytes())["target"]["pr_number"] == self.target["pr_number"])
        finding = json.loads(record.read_bytes())["findings"][0]
        receipt = json.loads(self.receipt_path.read_bytes())
        receipt["dispositions"] = [dict(finding_id=finding["finding_id"], severity="SHOULD-FIX",
                                        disposition="rejected", evidence="Controlled synthetic finding only")]
        receipt["reviewed_findings_digest"] = execution.seal({k: receipt[k] for k in ("findings", "dispositions")})
        self.receipt_path.write_text(json.dumps(receipt))
        other = next(json.loads(p.read_bytes()) for p in self.fixture.state.glob("scan-*.json")
                     if json.loads(p.read_bytes())["target"]["pr_number"] == 174)
        other_id = other["findings"][0]["finding_id"]
        self.assertNotEqual(other_id, finding["finding_id"])
        run("other-pr-unresolved", scan, flagged, 1)
        receipt["dispositions"].append(dict(receipt["dispositions"][0], finding_id=other_id))
        receipt["reviewed_findings_digest"] = execution.seal({k: receipt[k] for k in ("findings", "dispositions")})
        self.receipt_path.write_text(json.dumps(receipt))
        repeated = dict(findings, findings=[dict(id="open", occurrenceId=n) for n in ("a", "b")])
        run("same-finding", scan, repeated, 0)
        ids = json.loads(output.read_bytes())["review_execution"]["native_scan"]["finding_ids"]
        self.assertEqual([finding["finding_id"]], ids)
        output.rename(self.fixture.root / "same-finding")
        run("complete", scan, flagged, 0)
        self.assertEqual(json.loads(output.read_bytes())["review_execution"]["native_scan"]["repository_binding"],
                         "remote")
        output.rename(self.fixture.root / "remote-result")
        run("with-notes", local, flagged, 0)
        self.receipt = json.loads(output.read_bytes())
        self.assertNotIn(str(directory), json.dumps(self.receipt))
        verified = self.receipt["review_execution"].pop("native_scan")
        rc, file, errors = self.controller()
        self.assertEqual((rc, file.exists(), self.trace[-1]), (1, False, "failure"), errors)
        self.assertIn("required execution missing", errors)
        self.receipt["receipt_sequence"] += 1
        self.receipt["review_execution"]["native_scan"] = verified
        notes = self.receipt["review_execution"]["reviewed_limitations"]
        notes.remove(verified["manifest_digest"])
        rc, file, errors = self.controller()
        self.assertEqual((rc, file.exists(), self.trace[-1]), (1, False, "failure"), errors)
        self.assertIn("review coverage unresolved", errors)
        self.receipt["receipt_sequence"] += 1
        notes.append(verified["manifest_digest"])
        notes.sort()
        rc, file, errors = self.controller()
        self.assertEqual((rc, file.exists(), self.trace[-1]), (0, True, "success"), errors)

    def test_entire_verification_omission_is_rejected_at_formal_entry(self):
        del self.receipt["review_execution"]
        rc, output, errors = self.controller()
        self.assertEqual(1, rc)
        self.assertEqual(["failure"], self.trace)
        self.assertFalse(output.exists())
        self.assertIn("required current review execution verification is missing", errors)

    def test_cross_task_or_failed_readback_is_rejected_at_formal_entry(self):
        original = copy.deepcopy(self.receipt)
        for kind in ("cross-task", "failed-readback"):
            with self.subTest(kind=kind):
                current = copy.deepcopy(original)
                row = current["review_execution"]["executions"][0]
                if kind == "cross-task":
                    row["target"]["pr_number"] = 174
                else:
                    row["runtime"]["exit_code"] = 1
                row["result_digest"] = execution.seal({k: v for k, v in row.items() if k != "result_digest"})
                self.receipt = current
                rc, output, errors = self.controller()
                self.assertEqual(1, rc)
                self.assertEqual("failure", self.trace[-1])
                self.assertFalse(output.exists())
                self.assertIn("execution verification failed", errors)
                self.check = {}


if __name__ == "__main__":
    unittest.main()
