from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from tests.test_exact_head_merge_review import valid_v2_payload, review

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("execution_tests", ROOT / "scripts/review_execution.py")
execution = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(execution)


def fixture_row(payload, *, task="merge", role=None, findings=False):
    receipt = payload["receipt"]
    row = dict(contract=execution.CONTRACT, task=task, generation=1, nonce="a" * 32,
               prior_digest=None, target=dict(repository=receipt["repository"], pr_number=receipt["pr_number"],
               base_sha=receipt["reviewed_base_sha"], head_sha=receipt["reviewed_head_sha"],
               merge_base_sha=receipt["reviewed_merge_base_sha"],
               range_identity_digest=receipt["reviewed_range_identity_digest"],
               diff_digest="d" * 64),
               role=role or receipt["review_mode"], model=execution.default_profile(role or receipt["review_mode"])["model"], effort=execution.default_profile(role or receipt["review_mode"])["effort"], qualification=execution.default_profile(role or receipt["review_mode"]), limitations=dict(present=True, digest=execution.seal("Synthetic fixture")),
               runtime=dict(name="codex-cli", version="0.179.0", binary_digest="b" * 64,
                            execution_digest=execution.digest(task.encode()), sandbox="read-only", approval="never",
                            exit_code=0, completion_digest="c" * 64),
               input_digest="1" * 64, report_digest="2" * 64,
               status="FINDINGS" if findings else "PASSED",
               findings=[dict(finding_id=task + ".1.F1", severity="SHOULD-FIX", detail_digest="f" * 64)] if findings else [],
               pre_digest="3" * 64, post_digest="3" * 64, started_ns=1, completed_ns=2)
    row["result_digest"] = execution.seal(row)
    return row


def v3_fixture():
    payload = valid_v2_payload()
    payload["contract"] = review.V3_CONTRACT
    payload["receipt"]["review_execution"] = dict(
        contract=execution.BUNDLE,
        dispositions_digest=execution.seal(payload["receipt"]["dispositions"]), reviewed_limitations=["2"*64],
        requirements=dict(range_digest=payload["receipt"]["reviewed_range_identity_digest"], merge_review=payload["receipt"]["review_mode"],
                          security_review=dict(required=False, rationale="Fixture has no security review requirement"),
                          security_diff_scan=dict(required=False, rationale="Fixture contains only prose")),
        executions=[fixture_row(payload)])
    payload["receipt"]["review_execution"]["history"] = payload["receipt"]["review_execution"]["executions"]
    payload["platform_snapshot"]["receipt_digest"] = review.canonical_receipt_digest(payload["receipt"])
    return payload


class FormalExecutionTests(unittest.TestCase):
    def refresh(self, payload):
        for row in payload["receipt"]["review_execution"]["executions"]:
            row["result_digest"] = execution.seal({k: v for k, v in row.items() if k != "result_digest"})
        payload["platform_snapshot"]["receipt_digest"] = review.canonical_receipt_digest(payload["receipt"])
        return payload

    def test_limitations_accepts_native_string_array_without_losing_content(self):
        for value in ("static only", ["static only", "not executed"]):
            report = dict(status="PASSED", findings=[], summary="review", limitations=value)
            self.assertEqual(value, execution.parse_report(json.dumps(report).encode())["limitations"])
        with self.assertRaises(execution.EvidenceError):
            execution.parse_report(json.dumps(dict(status="PASSED", findings=[], summary="review", limitations=[{}])).encode())

    def test_v3_validation_remains_offline(self):
        payload = v3_fixture()
        with mock.patch("subprocess.run", side_effect=AssertionError("unexpected process")), \
             mock.patch("socket.socket", side_effect=AssertionError("unexpected network")):
            self.assertEqual(("jeffery777/codex-dev-skills", 185), review.validate_readiness_payload(payload))

    def test_current_v3_and_explicit_history(self):
        self.assertEqual(("jeffery777/codex-dev-skills", 185), review.validate_readiness_payload(v3_fixture()))
        review.validate_payload(valid_v2_payload())
        with self.assertRaisesRegex(ValueError, "requires v3"):
            review.validate_readiness_payload(valid_v2_payload())

    def test_omitting_entire_verification_is_rejected(self):
        payload = v3_fixture()
        del payload["receipt"]["review_execution"]
        payload["platform_snapshot"]["receipt_digest"] = review.canonical_receipt_digest(payload["receipt"])
        with self.assertRaisesRegex(ValueError, "verification is missing"):
            review.validate_readiness_payload(payload)

    def test_wrong_range_decision_missing_ack_or_different_diff(self):
        payload = v3_fixture()
        bundle = payload["receipt"]["review_execution"]
        bundle["requirements"]["range_digest"] = "8"*64
        with self.assertRaisesRegex(ValueError, "requirements for another range"):
            review.validate_readiness_payload(self.refresh(payload))
        bundle["requirements"]["range_digest"] = payload["receipt"]["reviewed_range_identity_digest"]
        bundle["reviewed_limitations"] = []
        with self.assertRaisesRegex(ValueError, "review coverage unresolved"):
            review.validate_readiness_payload(self.refresh(payload))
        bundle["requirements"]["security_review"]["required"] = True
        other = fixture_row(payload, task="security", role="security-review")
        other["target"]["diff_digest"] = "8"*64
        bundle["executions"].append(other)
        with self.assertRaisesRegex(ValueError, "reviewed diffs differ"):
            review.validate_readiness_payload(self.refresh(payload))

    def test_wrong_target_or_runtime_never_counts(self):
        mutations = (
            lambda r: r["target"].update(head_sha="f" * 40),
            lambda r: r["target"].update(pr_number=999),
            lambda r: r["runtime"].update(exit_code=1),
            lambda r: r["runtime"].update(approval="on-request"),
            lambda r: r.update(status="NOT_RUN"),
            lambda r: r.update(post_digest="4" * 64),
            lambda r: r.update(generation=2),
        )
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                payload = v3_fixture()
                mutate(payload["receipt"]["review_execution"]["executions"][0])
                with self.assertRaises(ValueError):
                    review.validate_readiness_payload(self.refresh(payload))

    def test_resume_requires_same_execution_and_unique_generation(self):
        payload = v3_fixture()
        bundle = payload["receipt"]["review_execution"]
        first = bundle["executions"][0]
        second = copy.deepcopy(first)
        second.update(generation=2, prior_digest=first["result_digest"], nonce="b" * 32)
        second["result_digest"] = execution.seal({k: v for k, v in second.items() if k != "result_digest"})
        bundle.update(executions=[second], history=[first, second])
        with self.assertRaisesRegex(ValueError, "resume lacks a new execution"):
            review.validate_readiness_payload(self.refresh(payload))
        second.update(input_digest="9"*64, started_ns=3, completed_ns=4)
        second["runtime"]["completion_digest"] = "8"*64
        review.validate_readiness_payload(self.refresh(payload))
        second["runtime"]["execution_digest"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "resume history missing or mismatched"):
            review.validate_readiness_payload(self.refresh(payload))
        second["runtime"]["execution_digest"] = first["runtime"]["execution_digest"]
        duplicate = copy.deepcopy(second)
        duplicate["nonce"] = "c" * 32
        duplicate["result_digest"] = execution.seal({k: v for k, v in duplicate.items() if k != "result_digest"})
        bundle["history"].append(duplicate)
        with self.assertRaisesRegex(ValueError, "duplicate history execution or generation"):
            review.validate_readiness_payload(self.refresh(payload))

    def test_role_requirements_and_duplicate_execution(self):
        payload = v3_fixture()
        bundle = payload["receipt"]["review_execution"]
        bundle["requirements"]["security_diff_scan"] = dict(required=True, rationale="Executable changed")
        with self.assertRaisesRegex(ValueError, "required execution missing"):
            review.validate_readiness_payload(self.refresh(payload))
        bundle["executions"].append(fixture_row(payload, task="scan", role="security-diff-scan"))
        with self.assertRaisesRegex(ValueError, "static CLI"):
            review.validate_readiness_payload(self.refresh(payload))
        bundle["requirements"]["security_diff_scan"]["required"] = False
        bundle["requirements"]["security_review"]["required"] = True
        bundle["executions"][1] = fixture_row(payload, task="security", role="security-review")
        review.validate_readiness_payload(self.refresh(payload))
        bundle["executions"][1]["runtime"]["execution_digest"] = bundle["executions"][0]["runtime"]["execution_digest"]
        with self.assertRaisesRegex(ValueError, "reused"):
            review.validate_readiness_payload(self.refresh(payload))

    def test_findings_are_retained_until_explicit_disposition(self):
        payload = v3_fixture()
        payload["receipt"]["review_execution"]["executions"] = [fixture_row(payload, findings=True)]
        payload["receipt"]["review_execution"]["history"] = payload["receipt"]["review_execution"]["executions"]
        with self.assertRaisesRegex(ValueError, "unresolved current-head execution finding"):
            review.validate_readiness_payload(self.refresh(payload))
        payload["receipt"]["dispositions"] = [dict(finding_id="merge.1.F1", severity="SHOULD-FIX", disposition="rejected", evidence="Independent reproduction shows no defect")]
        payload["receipt"]["reviewed_findings_digest"] = review.canonical_digest(dict(findings=payload["receipt"]["findings"], dispositions=payload["receipt"]["dispositions"]))
        payload["platform_snapshot"]["findings_digest"] = payload["receipt"]["reviewed_findings_digest"]
        with self.assertRaisesRegex(ValueError, "dispositions changed after adoption"):
            review.validate_readiness_payload(self.refresh(payload))
        payload["receipt"]["review_execution"]["dispositions_digest"] = execution.seal(payload["receipt"]["dispositions"])
        review.validate_readiness_payload(self.refresh(payload))
        self.assertEqual("FINDINGS", payload["receipt"]["review_execution"]["executions"][0]["status"])
        receipt = payload["receipt"]
        receipt["dispositions"][0].update(disposition="deferred", evidence="Follow-up #42, team A, low impact, risk: stale help, test help before next release")
        receipt["review_execution"]["dispositions_digest"] = execution.seal(receipt["dispositions"])
        receipt["reviewed_findings_digest"] = review.canonical_digest(dict(findings=receipt["findings"], dispositions=receipt["dispositions"]))
        payload["platform_snapshot"]["findings_digest"] = receipt["reviewed_findings_digest"]
        review.validate_readiness_payload(self.refresh(payload))
        receipt["dispositions"][0]["severity"] = "NIT"
        with self.assertRaisesRegex(ValueError, "unresolved current-head execution finding"):
            review.validate_readiness_payload(self.refresh(payload))

    def test_scan_disposition_uses_adjudicated_severity(self):
        finding = dict(finding_id="scan.test", severity=None)
        decision = dict(finding_id="scan.test", severity="NIT", disposition="deferred", evidence="Follow-up #42")
        execution.require_failed_dispositions([finding], [decision])
        for changes in (dict(severity="MUST-FIX"), dict(evidence=" "), dict(severity=None)):
            with self.assertRaises(execution.EvidenceError):
                execution.require_failed_dispositions([finding], [dict(decision, **changes)])

    def test_cli_requires_explicit_historical_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "envelope.json"
            path.write_text(json.dumps(valid_v2_payload()))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(1, review.main([str(path)]))
                self.assertEqual(0, review.main(["--historical", str(path)]))


FAKE_CLI = '''#!PYTHON
import json, os, sys, uuid
prompt=sys.stdin.buffer.read()
session=os.environ.get("TEST_SESSION") or (sys.argv[sys.argv.index("resume")+1] if "resume" in sys.argv else str(uuid.uuid4()))
report=dict(status=os.environ.get("TEST_STATUS") or ("FINDINGS" if os.environ.get("TEST_FINDINGS") else "PASSED"),findings=[dict(id="F1",severity="SHOULD-FIX",detail="Reproducible test finding")] if os.environ.get("TEST_FINDINGS") else [], summary="Fixture review",limitations="Synthetic runtime for deterministic tests")
raw=json.dumps(report).encode()
sys.stdout.buffer.write(raw+b"\\n")
model=sys.argv[sys.argv.index("-m")+1]
effort=[x.split("=",1)[1].strip('"') for x in sys.argv if x.startswith("model_reasoning_effort=")][0]
header=("OpenAI Codex v0.179.0\\nmodel: "+model+"\\nreasoning effort: "+effort+"\\nsandbox: read-only\\napproval: never\\nsession id: "+session+"\\nuser\\n").encode()
if os.environ.get("TEST_WRONG_MODEL"):header=header.replace(model.encode(),b"wrong-model")
sys.stderr.buffer.write(header+prompt.rstrip()+b"\\ncodex\\n"+raw+b"\\n")
sys.exit(int(os.environ.get("TEST_RC","0")))
'''


class ProducerTests(unittest.TestCase):
    def setUp(self):
        # In-process CLI calls set a private umask for the rest of the process.
        original_umask = os.umask(0o077)
        os.umask(original_umask)
        self.addCleanup(os.umask, original_umask)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.DEVNULL).decode().strip()
        git("init", "-q")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "--allow-empty", "-qm", "fixture")
        git("remote", "add", "origin", "https://github.com/test/repo.git")
        head = git("rev-parse", "HEAD")
        self.state = self.root / "private"
        self.state.mkdir(mode=0o700)
        self.cli = self.root / "cli"
        self.cli.write_text(FAKE_CLI.replace("PYTHON", sys.executable))
        self.cli.chmod(0o700)
        self.brief = self.root / "brief"
        self.brief.write_text("Check this synthetic empty change.")
        self.request = dict(task="merge", repository_dir=str(self.repo), repository="test/repo", pr_number=173, base_sha=head, head_sha=head, merge_base_sha=head, role="merge-review-deep", model=execution.default_profile("merge-review-deep")["model"], effort=execution.default_profile("merge-review-deep")["effort"], version="0.179.0", binary=str(self.cli), binary_digest=execution.file_digest(self.cli), brief=str(self.brief), timeout=30)

    def run_review(self, **env):
        with mock.patch.dict(os.environ, env):
            return execution.execute(self.state, self.request)

    def test_reviewed_attributes_cannot_hide_plain_text(self):
        (self.repo / ".gitattributes").write_text("labels.txt -diff\n")
        (self.repo / "labels.txt").write_text("Trial label: blue\n")
        execution.git(self.repo, "add", ".gitattributes", "labels.txt")
        execution.git(self.repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                      "commit", "-qm", "plain text")
        self.request["head_sha"] = execution.git(self.repo, "rev-parse", "HEAD").decode().strip()
        _, patch, _ = execution.snapshot(self.request)
        self.assertIn(b"+Trial label: blue", patch)
        self.assertNotIn(b"GIT binary patch", patch)

    def test_unsupported_attribute_source_stops_before_dispatch(self):
        real_run = subprocess.run

        def older_git(args, **kwargs):
            if any(arg.startswith("--attr-source=") for arg in args):
                return subprocess.CompletedProcess(args, 129, b"", b"unknown option")
            return real_run(args, **kwargs)

        with mock.patch.object(subprocess, "run", side_effect=older_git):
            with self.assertRaisesRegex(execution.EvidenceError, "Git read failed"):
                self.run_review()
        self.assertFalse((self.state / "merge").exists())

    def test_interrupted_registration_recovery_preserves_prior_findings(self):
        task = self.state / "merge"
        save = execution.save

        def interrupt(path, *args, **kwargs):
            if path == task / "ledger.json":
                raise OSError("interrupted ledger update")
            return save(path, *args, **kwargs)

        def contents(path):
            return {p.relative_to(path): p.read_bytes() for p in path.rglob("*") if p.is_file()}

        for resume in (False, True):
            with self.subTest(resume=resume):
                before = contents(task)
                with mock.patch.object(execution, "save", side_effect=interrupt):
                    with self.assertRaisesRegex(OSError, "interrupted ledger update"):
                        execution.execute(self.state, self.request, resume=resume)
                extra = task / "2" if resume else task
                intact = contents(extra)
                self.assertFalse(((extra if resume else extra / "1") / "input").exists())
                reason = "missing registered generation" if resume else "missing ledger"
                with self.assertRaisesRegex(execution.EvidenceError, reason):
                    execution.collect_history(self.state, self.request)
                preserved = self.root / ("saved-resume" if resume else "saved-initial")
                extra.rename(preserved)
                self.assertEqual(intact, contents(preserved))
                self.assertEqual(before, contents(task))
                if not resume:
                    self.request["task"] = "retry"
                    task = self.state / "retry"
                    first = self.run_review(TEST_FINDINGS="1")
        second = execution.execute(self.state, self.request, resume=True)
        self.assertEqual([first, second], execution.collect_history(self.state, second["target"]))
        with self.assertRaisesRegex(execution.EvidenceError, "retry.1.F1"):
            execution.collect_history(self.state, dict(second["target"], pr_number=17))

    def test_interrupted_registration_never_publishes_partial_request(self):
        other = self.state / "other"
        other.mkdir()
        path = other / "request.json"
        with mock.patch.object(execution.os, "link", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                execution.save(path, dict(self.request, pr_number=174))
        self.assertFalse(path.exists())
        row = self.run_review()
        self.assertEqual([row], execution.collect_history(self.state, row["target"]))
        path.write_bytes(b'{"pr_number":174,')
        with self.assertRaises(FileExistsError):
            execution.save(path, self.request)
        self.assertEqual(b'{"pr_number":174,', path.read_bytes())
        with self.assertRaisesRegex(execution.EvidenceError, "unreadable registered request for task other"):
            execution.collect_history(self.state, row["target"])

    def test_run_and_idempotent_adoption(self):
        row = self.run_review()
        self.assertEqual(row, execution.recheck(self.state, "merge"))
        self.assertEqual(row, execution.recheck(self.state, "merge"))
        self.assertEqual(1, len(list((self.state / "merge").glob("*/result.json"))))

    def test_no_verification_failure_and_readback_mismatch_reject(self):
        with self.assertRaisesRegex(execution.EvidenceError, "missing execution verification"):
            execution.recheck(self.state, "merge")
        for mode in (dict(TEST_RC="1"), dict(TEST_WRONG_MODEL="1")):
            with self.subTest(mode=mode):
                self.request["task"] = "trial" + str(len(list(self.state.iterdir())))
                with self.assertRaises(execution.EvidenceError):
                    self.run_review(**mode)
                with self.assertRaisesRegex(execution.EvidenceError, "not completed"):
                    execution.recheck(self.state, self.request["task"])

    def test_old_known_session_rejected_and_resume_invalidates_old_generation(self):
        session = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
        first = self.run_review(TEST_SESSION=session)
        self.request["task"] = "other"
        with self.assertRaisesRegex(execution.EvidenceError, "old execution reused"):
            self.run_review(TEST_SESSION=session)
        self.request["task"] = "merge"
        second = execution.execute(self.state, self.request, resume=True)
        self.assertEqual(2, second["generation"])
        self.assertEqual(first["result_digest"], second["prior_digest"])
        self.assertNotEqual(first["input_digest"], second["input_digest"])
        self.assertEqual(second, execution.recheck(self.state, "merge"))
        self.assertNotEqual(first, execution.recheck(self.state, "merge"))

    def test_failed_resume_never_reuses_prior_success(self):
        self.run_review()
        with mock.patch.dict(os.environ, {"TEST_RC": "1"}):
            with self.assertRaises(execution.EvidenceError):
                execution.execute(self.state, self.request, resume=True)
        with self.assertRaisesRegex(execution.EvidenceError, "not completed"):
            execution.recheck(self.state, "merge")
        with self.assertRaisesRegex(execution.EvidenceError, "completed prior"):
            execution.execute(self.state, self.request, resume=True)

    def test_report_argv_post_and_target_drift_fail_closed(self):
        self.run_review(TEST_FINDINGS="1")
        run = self.state / "merge" / "1"
        for filename, replacement in (("argv.json", b'[]'), ("post.json", b'{}'), ("stdout", b'{}')):
            with self.subTest(filename=filename):
                original = (run / filename).read_bytes()
                (run / filename).write_bytes(replacement)
                with self.assertRaises((ValueError, KeyError)):
                    execution.recheck(self.state, "merge")
                (run / filename).write_bytes(original)
        row = execution.recheck(self.state, "merge")
        self.assertEqual("FINDINGS", row["status"])
        self.assertEqual("merge.1.F1", row["findings"][0]["finding_id"])
        (self.repo / "changed").write_text("drift")
        with self.assertRaisesRegex(execution.EvidenceError, "dirty"):
            execution.recheck(self.state, "merge")

    def test_history_retains_findings_after_resume_rerun_or_omitted_task(self):
        first = self.run_review(TEST_FINDINGS="1")
        second = execution.execute(self.state, self.request, resume=True)
        self.assertEqual("PASSED", second["status"])
        self.request["task"] = "replacement"
        third = self.run_review()
        history = execution.collect_history(self.state, third["target"])
        self.assertEqual(3, len(history))
        receipt = dict(repository=self.request["repository"], pr_number=173, reviewed_base_sha=self.request["base_sha"], reviewed_head_sha=self.request["head_sha"], reviewed_merge_base_sha=self.request["merge_base_sha"], reviewed_range_identity_digest=third["target"]["range_identity_digest"], review_mode="merge-review-deep", dispositions=[])
        bundle = dict(contract=execution.BUNDLE, dispositions_digest=execution.seal([]), reviewed_limitations=[history[-1]["report_digest"]], requirements=dict(range_digest=receipt["reviewed_range_identity_digest"], merge_review="merge-review-deep", security_review=dict(required=False, rationale="Fixture"), security_diff_scan=dict(required=False, rationale="Fixture")), executions=[third], history=history)
        with self.assertRaisesRegex(execution.EvidenceError, "unresolved current-head execution finding"):
            execution.validate_bundle(bundle, receipt)
        receipt["dispositions"] = [dict(finding_id=first["findings"][0]["finding_id"], severity="SHOULD-FIX", disposition="fixed", evidence="Claimed fixed on unchanged head")]
        with self.assertRaisesRegex(execution.EvidenceError, "unresolved current-head execution finding"):
            execution.validate_bundle(bundle, receipt)
        receipt["dispositions"][0].update(disposition="rejected", evidence="Independently reproduced and adjudicated")
        bundle["dispositions_digest"] = execution.seal(receipt["dispositions"])
        execution.validate_bundle(bundle, receipt)
        self.assertEqual("FINDINGS", bundle["history"][0]["status"])
        stale = copy.deepcopy(bundle)
        stale["executions"] = [first]
        with self.assertRaisesRegex(execution.EvidenceError, "not current history"):
            execution.validate_bundle(stale, receipt)

    def test_configured_roles_use_trusted_instructions_and_live_settings(self):
        for role, change in (("merge-review", dict(model="fixture-next")),
                             ("merge-review-deep", dict(effort="medium")),
                             ("security-review", dict(model="fixture-new", effort="high"))):
            with self.subTest(role=role):
                profile = execution.default_profile(role)
                self.request.update(role=role, task=role, model=profile["model"], effort=profile["effort"])
                self.request.update(change)
                preview = execution.execute(self.state, self.request, preview=True)
                self.assertFalse((self.state / role).exists())
                row = execution.execute(self.state, self.request, confirmation=preview["confirmation"])
                self.assertEqual(profile, row["qualification"])
                self.assertEqual(execution.CONFIGURED, row["contract"])
                self.assertEqual(row, execution.recheck(self.state, role))
                for key, value in change.items():
                    self.assertEqual(value, row[key])
                self.assertEqual("read-only", row["runtime"]["sandbox"])
                self.assertEqual("never", row["runtime"]["approval"])

    def test_preview_is_not_authority_for_changed_inputs(self):
        self.request.update(model="fixture-next")
        token = execution.execute(self.state, self.request, preview=True)["confirmation"]
        for values in (dict(role="security-review"), dict(task="other"), dict(pr_number=174),
                       dict(version="1.0.0"), dict(model="other"), dict(effort="low")):
            with self.subTest(values=values), self.assertRaisesRegex(execution.EvidenceError, "confirmation mismatch"):
                execution.execute(self.state, dict(self.request, **values), confirmation=token)
        self.brief.write_text("changed")
        with self.assertRaisesRegex(execution.EvidenceError, "confirmation mismatch"):
            execution.execute(self.state, self.request, confirmation=token)
        self.assertFalse(list(self.state.iterdir()))

    def test_selection_replay_or_downgrade_fails_on_resume(self):
        self.request.update(model="fixture-next")
        token = execution.execute(self.state, self.request, preview=True)["confirmation"]
        first = execution.execute(self.state, self.request, confirmation=token)
        with self.assertRaisesRegex(execution.EvidenceError, "reused nonce"):
            execution.execute(self.state, self.request, resume=True, confirmation=token)
        fresh = execution.execute(self.state, self.request, resume=True, preview=True)["confirmation"]
        second = execution.execute(self.state, self.request, resume=True, confirmation=fresh)
        self.assertEqual(second, execution.recheck(self.state, "merge"))
        self.assertEqual(first["runtime"]["execution_digest"], second["runtime"]["execution_digest"])
        self.assertNotEqual(first["confirmed_selection"], second["confirmed_selection"])
        for change in (dict(confirmed_selection=first["confirmed_selection"]),
                       dict(prior_digest="5"*64), dict(generation=3), dict(nonce="f"*32),
                       dict(model="unknown"), dict(pre_digest="7"*64, post_digest="7"*64)):
            row = dict(second, **change)
            row.pop("result_digest")
            row["result_digest"] = execution.seal(row)
            with self.subTest(change=change), self.assertRaisesRegex(execution.EvidenceError, "confirmation mismatch"):
                execution.validate_row(row, historical=True)
        row = dict(second, contract=execution.CONTRACT)
        del row["confirmed_selection"]
        with self.assertRaisesRegex(execution.EvidenceError, "selection contract mismatch"):
            execution.validate_row(row)

    def test_non_default_cannot_relax_role_or_fallback(self):
        for value in (None, "", "--help", "a\nmodel: b", "a b", ["m"]):
            with self.subTest(value=value), self.assertRaisesRegex(execution.EvidenceError, "model identifier"):
                execution.execute(self.state, dict(self.request, model=value), preview=True)
        with self.assertRaisesRegex(execution.EvidenceError, "cannot perform"):
            execution.execute(self.state, dict(self.request, role="security-diff-scan"), preview=True)
        self.request.update(model="fixture-next")
        token = execution.execute(self.state, self.request, preview=True)["confirmation"]
        profile = dict(execution.default_profile(self.request["role"]), profile_digest="7"*64)
        with mock.patch.object(execution, "default_profile", return_value=profile):
            with self.assertRaisesRegex(execution.EvidenceError, "profile drift"):
                execution.execute(self.state, self.request, confirmation=token)
        with mock.patch.dict(os.environ, {"TEST_WRONG_MODEL": "1"}):
            with self.assertRaisesRegex(execution.EvidenceError, "runtime readback mismatch"):
                execution.execute(self.state, self.request, confirmation=token)
        with self.assertRaisesRegex(execution.EvidenceError, "not completed"):
            execution.recheck(self.state, "merge")

    def test_qualification_and_incomplete_result_cannot_count(self):
        self.request["effort"] = "low"
        with self.assertRaisesRegex(execution.EvidenceError, "require independent confirmation"):
            self.run_review()
        self.request["effort"] = execution.default_profile(self.request["role"])["effort"]
        with mock.patch.dict(os.environ, {"TEST_STATUS": "INCOMPLETE"}):
            with self.assertRaisesRegex(execution.EvidenceError, "coverage incomplete"):
                execution.execute(self.state, self.request)
        with self.assertRaisesRegex(execution.EvidenceError, "not completed"):
            execution.recheck(self.state, "merge")

    def test_failed_and_incomplete_attempt_findings_survive_clean_retry(self):
        for task, mode in (("incomplete", dict(TEST_STATUS="INCOMPLETE", TEST_FINDINGS="1")), ("failed", dict(TEST_RC="1", TEST_FINDINGS="1"))):
            with self.subTest(task=task):
                self.request["task"] = task
                with self.assertRaises(execution.EvidenceError):
                    self.run_review(**mode)
        self.request["task"] = "retry"
        current = self.run_review()
        with self.assertRaisesRegex(execution.EvidenceError, "unresolved failed-attempt finding"):
            execution.collect_history(self.state, current["target"])
        dispositions = [dict(finding_id=task + ".1.F1", severity="SHOULD-FIX", disposition="rejected", evidence="Independently checked the failed report finding") for task in ("incomplete", "failed")]
        history = execution.collect_history(self.state, current["target"], dispositions)
        self.assertEqual(["retry"], [row["task"] for row in history])
        self.assertTrue((self.state / "failed/1/stdout").is_file())
        self.assertTrue((self.state / "incomplete/1/stdout").is_file())
        dispositions[0]["disposition"] = "fixed"
        with self.assertRaisesRegex(execution.EvidenceError, "unresolved failed-attempt finding"):
            execution.collect_history(self.state, current["target"], dispositions)

    def test_partial_restore_and_repository_case_cannot_hide_findings(self):
        first = self.run_review(TEST_FINDINGS="1")
        target = dict(first["target"], repository=first["target"]["repository"].upper())
        with self.assertRaisesRegex(execution.EvidenceError, "unresolved failed-attempt finding"):
            execution.collect_history(self.state, target)
        (self.state / "merge/1").rename(self.root / "outside")
        for head in (target["head_sha"], "1" * 40):
            with self.assertRaisesRegex(execution.EvidenceError, "missing registered generation"):
                execution.collect_history(self.state, dict(target, head_sha=head))

    def test_renumbered_attempts_and_scan_require_dispositions_only_for_matching_heads(self):
        for task, mode in (("failed", dict(TEST_RC="1")), ("incomplete", dict(TEST_STATUS="INCOMPLETE"))):
            self.request["task"] = task
            with self.assertRaises(execution.EvidenceError):
                self.run_review(TEST_FINDINGS="1", **mode)
        self.request.update(task="current", pr_number=17)
        current = self.run_review()
        target = current["target"]
        execution.save(self.state / "scan-fixture.json", dict(target=dict(target, pr_number=173),
                       findings=[dict(finding_id="scan.fixture", severity=None, detail_digest="a"*64)]))
        dispositions = [dict(finding_id=key, severity="SHOULD-FIX", disposition="rejected",
                             evidence="Checked fixture") for key in ("failed.1.F1", "incomplete.1.F1", "scan.fixture")]
        for item in dispositions:
            with self.subTest(omitted=item["finding_id"]), self.assertRaisesRegex(
                    execution.EvidenceError, item["finding_id"]):
                execution.collect_history(self.state, target, [d for d in dispositions if d != item])
        self.assertEqual([current], execution.collect_history(self.state, target, dispositions))
        self.assertEqual([], execution.collect_history(self.state, dict(target, pr_number=18, head_sha="1"*40)))

    def test_missing_request_cannot_hide_a_registered_review(self):
        first = self.run_review(TEST_FINDINGS="1")
        (self.state / "merge/request.json").rename(self.root / "lost-request")
        for pr in (173, 17):
            with self.assertRaisesRegex(execution.EvidenceError, "missing registered request"):
                execution.collect_history(self.state, dict(first["target"], pr_number=pr))

    def test_stderr_only_completion_survives_failed_attempt(self):
        with self.assertRaises(execution.EvidenceError):
            self.run_review(TEST_RC="1", TEST_FINDINGS="1")
        run = self.state / "merge/1"
        (run / "stdout").write_bytes(b"")
        (run / "stderr").write_bytes(b"metadata\nuser\n" + (run / "input").read_bytes().rstrip()
                                     + b"\ncodex\ncompletion pending reconciliation")
        self.request["task"] = "retry"
        current = self.run_review()
        for raw in (b"", b"  \n"):
            (run / "stdout").write_bytes(raw)
            with self.assertRaisesRegex(execution.EvidenceError, "unresolved failed-attempt finding merge.1.unconfirmed"):
                execution.collect_history(self.state, current["target"])
        (run / "stderr").write_bytes(b"x" * (execution.MAX_BYTES + 1))
        with self.assertRaisesRegex(execution.EvidenceError, "unresolved failed-attempt finding merge.1.oversize"):
            execution.collect_history(self.state, current["target"])

    def test_base_movement_retains_head_findings_without_reusing_old_range(self):
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.repo), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args], stderr=subprocess.DEVNULL).decode().strip()
        base = self.request["base_sha"]
        git("commit", "--allow-empty", "-qm", "reviewed head")
        self.request["head_sha"] = git("rev-parse", "HEAD")
        first = self.run_review(TEST_FINDINGS="1")
        moved_base = git("commit-tree", base + "^{tree}", "-p", base, "-m", "base moved")
        self.request.update(task="new-base", base_sha=moved_base)
        current = self.run_review()
        history = execution.collect_history(self.state, current["target"])
        self.assertEqual([first, current], history)
        receipt = dict(repository=self.request["repository"], pr_number=173, reviewed_base_sha=moved_base, reviewed_head_sha=self.request["head_sha"], reviewed_merge_base_sha=self.request["merge_base_sha"], reviewed_range_identity_digest=current["target"]["range_identity_digest"], review_mode="merge-review-deep", dispositions=[])
        bundle = dict(contract=execution.BUNDLE, dispositions_digest=execution.seal([]), reviewed_limitations=[history[-1]["report_digest"]], requirements=dict(range_digest=receipt["reviewed_range_identity_digest"], merge_review="merge-review-deep", security_review=dict(required=False, rationale="Fixture"), security_diff_scan=dict(required=False, rationale="Fixture")), executions=[current], history=history)
        with self.assertRaisesRegex(execution.EvidenceError, "unresolved current-head execution finding"):
            execution.validate_bundle(bundle, receipt)
        receipt["dispositions"] = [dict(finding_id=first["findings"][0]["finding_id"], severity="SHOULD-FIX", disposition="rejected", evidence="Independently checked against unchanged head")]
        bundle["dispositions_digest"] = execution.seal(receipt["dispositions"])
        execution.validate_bundle(bundle, receipt)
        bundle["executions"] = [first]
        with self.assertRaisesRegex(execution.EvidenceError, "execution target base_sha"):
            execution.validate_bundle(bundle, receipt)

    def test_profile_update_does_not_erase_history_or_requalify_it(self):
        old = self.run_review(TEST_FINDINGS="1")
        profile = dict(old["qualification"], profile_digest="7"*64)
        with mock.patch.object(execution, "default_profile", return_value=profile):
            with self.assertRaisesRegex(execution.EvidenceError, "qualification changed"):
                execution.recheck(self.state, "merge")
            self.assertEqual(execution.collect_history(self.state, old["target"]), [old])

    def test_output_conflict_does_not_run(self):
        output = self.root / "occupied"
        output.write_text("prior")
        with mock.patch.object(execution, "execute") as run, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(1, execution.main(["resume", "--output", str(output), "--request", "irrelevant"]))
            run.assert_not_called()
            self.assertIn("output exists", err.getvalue())
            self.assertEqual(output.read_text(), "prior")

    def test_preflight_failure_does_not_reserve_task(self):
        self.brief.rename(self.root / "held")
        with self.assertRaises(FileNotFoundError):
            self.run_review()
        self.assertFalse((self.state / self.request["task"]).exists())
        (self.root / "held").rename(self.brief)
        self.assertEqual("PASSED", self.run_review()["status"])

    def test_changed_head_and_patch_allow_verified_fix(self):
        old = self.run_review(TEST_FINDINGS="1")
        with self.assertRaisesRegex(execution.EvidenceError, "task already registered"):
            self.run_review()
        (self.repo / "fix").write_text("changed")
        git = ["git", "-C", str(self.repo)]
        subprocess.run(git + ["add", "fix"], check=True)
        subprocess.run(git + ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                              "commit", "-qm", "fix"], check=True)
        self.request.update(task="after", head_sha=subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip())
        new = self.run_review()
        disposition = dict(finding_id=old["findings"][0]["finding_id"], severity="SHOULD-FIX",
                           disposition="fixed", evidence="Changed patch tested and reviewed")
        self.assertEqual([new], execution.collect_history(self.state, new["target"], [disposition]))
        with self.assertRaisesRegex(execution.EvidenceError, "unresolved"):
            execution.collect_history(self.state, new["target"])

    def test_empty_commit_cannot_erase_same_pr_findings(self):
        row = self.run_review(TEST_FINDINGS="1")
        subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=Fixture", "-c",
                        "user.email=fixture@example.invalid", "commit", "--allow-empty", "-qm", "second"], check=True)
        self.request.update(task="next", head_sha=subprocess.check_output(
            ["git", "-C", str(self.repo), "rev-parse", "HEAD"], text=True).strip())
        new = self.run_review()
        self.assertEqual(new["target"]["diff_digest"], row["target"]["diff_digest"])
        with self.assertRaisesRegex(execution.EvidenceError, "unresolved failed-attempt"):
            execution.collect_history(self.state, new["target"])
        disposition = dict(finding_id=row["findings"][0]["finding_id"], severity="SHOULD-FIX",
                           disposition="rejected", evidence="Synthetic only")
        self.assertEqual([new], execution.collect_history(self.state, new["target"], [disposition]))
        (self.state / "merge" / "1" / "stdout").write_bytes(b"")
        with self.assertRaises(execution.EvidenceError):
            execution.collect_history(self.state, new["target"])

    def test_worktree_binding_stays_private_and_rejects_same_head_elsewhere(self):
        row = self.run_review()
        private = execution.load(self.state / "merge" / "1" / "private.json")
        self.assertNotIn("worktree_digest", row["target"])
        self.assertNotIn(private["worktree_digest"], json.dumps(row))
        other = self.root / "second"
        subprocess.run(["git", "-C", str(self.repo), "worktree", "add", "-q", "--detach", str(other), "HEAD"], check=True)
        request = dict(self.request, repository_dir=str(other))
        self.assertEqual(row["target"], execution.snapshot(request)[0])
        (self.state / "merge" / "request.json").write_text(json.dumps(request))
        with self.assertRaisesRegex(execution.EvidenceError, "worktree changed after review"):
            execution.recheck(self.state, "merge")

    def test_unregistered_session_field_and_wrong_worktree_rejected(self):
        self.request["session"] = "old-id"
        with self.assertRaisesRegex(execution.EvidenceError, "request fields"):
            self.run_review()
        del self.request["session"]
        self.request["repository_dir"] = str(self.root)
        with self.assertRaises(execution.EvidenceError):
            self.run_review()


if __name__ == "__main__":
    unittest.main()
