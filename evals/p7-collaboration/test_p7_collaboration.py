"""只使用標準函式庫與固定案例，不呼叫其他程序。"""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import BytesIO, StringIO, TextIOWrapper
from itertools import product
import json
import unittest
from unittest.mock import patch

import p7_collaboration as replay
import p7_principles as principles


STAGES = ["coordination", "access", "review", "scan", "precommit", "push", "merge"]
ENDS = ["Codex", "Antigravity"]
REQUIRED = {
    "coordination": "config duplicate occupied writers active pending",
    "access": "clones denied checkout summary manifest staging",
    "review": ("self designer same-person absent qualification stale-review exchange "
               "writable-direct writable-shell writable-broker writable-protected-git drift"),
    "scan": "stale snapshot omission unreadable unfinished copy open peer-scan",
    "precommit": "index checks planned-signer trailer",
    "push": ("tree parent range author committer signer middle destination rewrite refspec "
             "push-prior push-mode push-deleted middle-no-tree middle-no-old middle-deleted "
             "middle-invalid-hex middle-invalid-text middle-truncated tip-no-tree tip-link"),
    "merge": ("old-head old-base old-merge_base old-diff ci-only live-repo live-pr live-head "
              "live-base live-merge_base missing-pr missing-range prior-change recent-only "
              "pr-prior pr-mode pr-deleted"),
}


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def checksum(value):
    return sha256(canonical_bytes(value)).hexdigest()


def capture_cli(args):
    raw = BytesIO()
    with TextIOWrapper(raw, encoding="utf-8", newline="") as out, redirect_stdout(out):
        status = replay.main(args)
        out.flush()
        return status, raw.getvalue()


class CollaborationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = replay.report()

    def test_each_direction_reaches_only_simulated_steps(self):
        runs = self.result["routes"]
        self.assertCountEqual([(r["route"], r["author"]) for r in runs],
                              product(["A", "B1", "B2"], ENDS))
        self.assertFalse(self.result["authorized"])
        self.assertEqual(self.result["evidence"], "synthetic-only")
        self.assertEqual(self.result["unverified"]["platforms"], ENDS)
        self.assertIn("network-isolation", self.result["unverified"]["controls"])
        for run in runs:
            evidence = run["input"]
            self.assertEqual(evidence["coordination"]["writers"], [run["author"]])
            self.assertEqual(evidence["reviews"][0]["end"], run["author"])
            self.assertCountEqual([r["end"] for r in evidence["reviews"]], ENDS)
            self.assertEqual(evidence["access"]["target"],
                             "rebuilt" if run["route"] == "B2" else "original")
            self.assertEqual(run["observed"]["decision"], "simulation-only")
            self.assertEqual(run["observed"]["steps"], [[s, "next-simulation"] for s in STAGES])
            self.assertEqual(set(evidence["scan"]["readbacks"]), set(ENDS))
            self.assertNotEqual(evidence["scan"]["mapping"]["snapshot"],
                                evidence["manifest"]["fingerprint"])
            self.assertEqual(evidence["manifest"]["fingerprint"], checksum(evidence["original"]))

    def test_full_counterexample_inventory_and_first_stop(self):
        for run in self.result["routes"]:
            stages = {name: stage for stage, names in REQUIRED.items() for name in names.split()}
            if run["route"] == "A":
                stages.update(dict.fromkeys(["worktree", "branch", "admins"], "access"))
            if run["route"] == "B2":
                stages.update(dict.fromkeys(["transfer", "isolation", "missing-file", "mode",
                                             "context", "base", "untracked", "no-preparer",
                                             "preparer-null", "preparer-empty", "preparer-author",
                                             "preparer-designer", "preparer-reviewer",
                                             "preparer-unknown", "unqualified-preparer"], "access"))
                stages["builder"] = "review"
            self.assertCountEqual([c["case"] for c in run["counterexamples"]], list(stages))
            for case in run["counterexamples"]:
                with self.subTest(run=run["route"], author=run["author"], case=case["case"]):
                    stage = stages[case["case"]]
                    result = case["observed"]
                    self.assertEqual(result["decision"], "blocked")
                    self.assertEqual(result["stopped_at"], stage)
                    if case["case"] == "index":
                        self.assertEqual(result["invalid_from"], "review")
                        self.assertEqual(result["recheck"], ["review", "scan"])
                    else:
                        self.assertEqual(result["invalid_from"], stage)
                    self.assertEqual([s for s, _ in result["steps"]], STAGES[:STAGES.index(stage)+1])
                    self.assertEqual(result["steps"][-1], case["expected"])
                    self.assertTrue(result["owner"] and result["recovery"] and result["gap"])
                    if stage == "coordination":
                        recovery = case["isolation"]
                        self.assertNotEqual(recovery["before"], run["input"]["coordination"])
                        attempts = {a["case"]: a for a in recovery["attempts"]}
                        names = {"missing", "config", "duplicate", "occupied", "conflict",
                                 "active", "unknown", "no-ack", "lost", "retry", "reconciled"}
                        if case["case"] == "pending":
                            names.add("no-outcome")
                        self.assertEqual(set(attempts), names)
                        self.assertEqual([k for k, a in attempts.items() if a["observed"] is None],
                                         ["reconciled"])
                        for attempt in attempts.values():
                            self.assertEqual(attempt["observed"], attempt["expected"])
                        confirmed = attempts["reconciled"]["readback"]
                        self.assertFalse(confirmed["redispatched"])
                        self.assertEqual(confirmed["candidate"], run["input"]["manifest"]["fingerprint"])
                        self.assertEqual(confirmed["state"]["writers"], [run["author"]])
                        self.assertTrue(confirmed["state"]["occupied"])
                        self.assertFalse(confirmed["state"]["reclaim"])

    def test_full_pr_diff_and_current_readback_are_independent_of_push(self):
        data = replay.fixture("B1", "Codex")
        merge = data["merge"]
        latest = merge["latest"]
        commits = data["push"]["commits"]
        self.assertIsNone(replay.merge_gap(data))
        self.assertNotEqual(merge["review"]["diff"], checksum(commits))
        self.assertEqual(merge["review"]["diff"], checksum(merge["reviewed_diff"]))
        self.assertEqual([row[0] for row in merge["reviewed_diff"]],
                         ["a", "b", "link", "old", "prior", "run"])
        self.assertEqual(data["original"]["head_tree"]["prior"], commits[-1]["tree"]["prior"])
        self.assertNotEqual(latest["base_tree"]["prior"], commits[-1]["tree"]["prior"])
        # 即使遺漏舊範圍的審查自行重算摘要，仍與最新完整樹不符。
        partial = deepcopy(data)
        rows = partial["merge"]["reviewed_diff"]
        rows.pop(4)
        partial["merge"]["review"]["diff"] = checksum(rows)
        self.assertEqual(replay.merge_gap(partial), "incomplete-range")
        latest["base_tree"]["prior"][1] = "100755"
        self.assertEqual(replay.merge_gap(data), "incomplete-range")
        latest["head"] = "tip-2"
        merge["review"]["head"] = "tip-2"
        self.assertEqual(replay.merge_gap(data), "pr-drift")

    def test_same_id_cannot_hide_a_different_full_tree(self):
        data = replay.fixture("B1", "Codex")
        original = deepcopy(data["original"])
        expected = {"b": ["file", "100644", "61"], "link": ["symlink", "120000", "72756e"],
                    "prior": ["file", "100644", "31"], "run": ["file", "100755", "72756e"]}
        self.assertEqual(replay.reviewed_tree(data["original"]), expected)
        self.assertEqual(data["original"], original)
        for path, changed in (("prior", ["file", "100644", "32"]),
                              ("old", ["file", "100644", "6f6c64"]),
                              ("run", ["file", "100644", "72756e"])):
            with self.subTest(path=path):
                case = deepcopy(data)
                tip = case["push"]["commits"][-1]
                merge = case["merge"]
                latest = merge["latest"]
                self.assertEqual(latest["head"], tip["id"])
                latest["head_tree"][path] = changed
                # 即使最新審查與變造後的 PR 完全相符，仍需核對待推物件。
                base, head = latest["base_tree"], latest["head_tree"]
                rows = [[p, base.get(p), head.get(p)] for p in sorted(set(base) | set(head))
                        if base.get(p) != head.get(p)]
                merge["reviewed_diff"] = rows
                merge["review"]["diff"] = checksum(rows)
                self.assertEqual(replay.evaluate(case, "B1", "Codex")["gap"], "pr-tree")
                tip["tree"][path] = changed
                self.assertEqual(replay.evaluate(case, "B1", "Codex")["gap"], "tree")
        for path in ("a", "old"):
            invalid = deepcopy(original)
            invalid["head_tree"][path][1] = "100755"
            self.assertIsNone(replay.reviewed_tree(invalid))

    def test_b2_requires_a_qualified_third_party_in_both_directions(self):
        for author in ENDS:
            data = replay.fixture("B2", author)
            self.assertIsNone(replay.access_gap(data, "B2"))
            self.assertEqual(data["rebuild"]["preparer"], "builder")
            self.assertTrue(data["rebuild"]["qualified"])
            for person in [author, "designer", "integrator", None, "", " ", "unknown",
                           *(r["reviewer"] for r in data["reviews"])]:
                case = deepcopy(data)
                case["rebuild"]["preparer"] = person
                self.assertEqual(replay.evaluate(case, "B2", author)["gap"], "preparer")
            for key in ("qualified", "preparer"):
                case = deepcopy(data)
                case["rebuild"].pop(key)
                self.assertEqual(replay.evaluate(case, "B2", author)["gap"], "preparer")
            for reviewer in data["reviews"]:
                reviewer["reviewer"] = "builder"
                self.assertEqual(replay.evaluate(data, "B2", author)["gap"], "builder-review")
                reviewer["reviewer"] = reviewer["end"] + "-review"

    def test_index_drift_invalidates_prior_evidence_at_precommit(self):
        data = replay.fixture("A", "Codex")
        data["precommit"]["source"]["worktree"]["run"][0] = "63"
        result = replay.evaluate(data, "A", "Codex")
        self.assertEqual(result["steps"][-1], ["precommit", "index-drift"])
        self.assertEqual(result["stopped_at"], "precommit")
        self.assertEqual(result["invalid_from"], "review")
        self.assertEqual(result["recheck"], ["review", "scan"])
        self.assertIn("雙端", result["recovery"])
        self.assertIn("掃描", result["recovery"])

    def test_readback_cannot_clear_unmatched_incident(self):
        data = replay.fixture("A", "Antigravity")
        data["coordination"].update(writers=ENDS, stopped=False, in_flight=["unseen"])
        before = deepcopy(data)
        confirmed = next(r for label, r, _ in replay.recovery_readbacks("Antigravity")
                         if label == "reconciled")
        original = deepcopy(confirmed)
        self.assertEqual(replay.isolation_replay(data, "Antigravity", confirmed), "missing-outcome")
        self.assertEqual(data, before)
        self.assertEqual(confirmed, original)
        confirmed["outcomes"]["unseen"] = "completed"
        self.assertIsNone(replay.isolation_replay(data, "Antigravity", confirmed))
        confirmed["stopped_writers"] = ["Antigravity"]
        self.assertEqual(replay.isolation_replay(data, "Antigravity", confirmed), "missing-stop")
        confirmed["stopped_writers"] = ENDS
        confirmed["state"]["stopped"] = "unknown"
        self.assertEqual(replay.isolation_replay(data, "Antigravity", confirmed), "writer-active")
        confirmed["state"].pop("stopped")
        self.assertEqual(replay.isolation_replay(data, "Antigravity", confirmed), "missing-readback")

    def test_manifest_paths_modes_and_equal_head(self):
        data = replay.fixture("B2", "Codex")
        rows = data["manifest"]["files"]
        self.assertEqual([(r["new"] or r["old"])["path"] for r in rows], ["b", "link", "old", "run"])
        self.assertEqual(rows[0]["old"]["path"], "a")
        self.assertEqual(rows[1]["new"]["target"], "run")
        self.assertIsNone(rows[2]["new"])
        self.assertEqual(rows[3]["new"]["mode"], "100755")
        for path, bad in (("index.2.1.0", "wrong"), ("index.3.2.3", "62"),
                          ("index.1.1.1", "wrong"), ("worktree.run.1", ""), ("policy", "old")):
            view = deepcopy(data)
            replay.replace(view["visible"], path, bad)
            self.assertEqual(view["visible"]["head"], data["original"]["head"])
            self.assertEqual(replay.evaluate(view, "B2", "Codex")["gap"], "candidate-mismatch")

    def test_independent_readbacks_and_full_history(self):
        data = replay.fixture("B1", "Antigravity")
        data["scan"]["readbacks"]["Codex"]["complete"] = False
        self.assertTrue(data["scan"]["receipt"]["complete"])
        self.assertEqual(replay.scan_gap(data), "readback")
        data["push"]["commits"][0]["content"] = replay.PRIVATE_MARK
        self.assertNotIn(replay.PRIVATE_MARK.encode(), canonical_bytes(data["push"]["commits"][-1]))
        self.assertEqual(replay.push_gap(data), "private-data")
        self.assertEqual(replay.evaluate(data, "B1", "Antigravity")["gap"], "readback")
        with self.assertRaises(ValueError):
            replay.evaluate(data, "B3", "Antigravity")

    def test_deleted_object_is_checked_before_it_disappears(self):
        for route, author in product(("A", "B1", "B2"), ENDS):
            with self.subTest(route=route, author=author):
                data = replay.fixture(route, author)
                mid, tip = data["push"]["commits"]
                self.assertEqual(set(mid["tree"]), {"a", "old", "prior", "run"})
                self.assertEqual(bytes.fromhex(mid["tree"]["old"][2]), b"old")
                self.assertNotIn("old", tip["tree"])
                self.assertIsNone(replay.push_gap(data))
                mid["tree"]["old"][2] = replay.PRIVATE_MARK.encode().hex()
                self.assertNotIn(replay.PRIVATE_MARK.encode(), canonical_bytes(mid))
                self.assertEqual(replay.push_gap(data), "private-data")
                self.assertEqual(replay.evaluate(data, route, author)["steps"][-1],
                                 ["push", "private-data"])
                del mid["tree"]
                self.assertEqual(replay.push_gap(data), "missing-tree")

    def test_validate_each_tree_before_comparing_snapshots(self):
        data = replay.fixture("A", "Codex")
        for position, path in ((0, "old"), (1, "run"), (1, "link")):
            with self.subTest(position=position, path=path):
                case = deepcopy(data)
                commit = case["push"]["commits"][position]
                tree = commit["tree"]
                original = tree[path]
                for bad in (None, [], ["file", "100644"], ["file", "100644", None],
                            ["file", "120000", "61"], ["other", "100644", "61"]):
                    tree[path] = bad
                    self.assertEqual(replay.push_gap(case), "tree-format")
                for payload in ("0", "zz", "61 62", "ff", "6100"):
                    tree[path] = [*original[:2], payload]
                    self.assertEqual(replay.push_gap(case), "tree-format")
                tree[path] = [*original[:2], f"前{replay.PRIVATE_MARK}後".encode().hex().upper()]
                self.assertEqual(replay.push_gap(case), "private-data")
                tree[path] = [*original[:2], "6162"]
                self.assertEqual(replay.push_gap(case), "tree")
                del tree[path]
                self.assertEqual(replay.push_gap(case), "tree")
                commit["tree"] = {}
                self.assertEqual(replay.push_gap(case), "missing-tree")
                del commit["tree"]
                self.assertEqual(replay.push_gap(case), "missing-tree")
        self.assertIsNone(replay.push_gap(data))

    def test_principle_inventory(self):
        groups = {}
        for case in self.result["principles"]:
            group = groups.setdefault(case["principle"], {})
            self.assertNotIn(case["case"], group)
            group[case["case"]] = case
            self.assertTrue(case["owner"] and case["recovery"])
            self.assertEqual(case["expected"], case["observed"], case["case"])
        self.assertEqual({k: len(v) for k, v in groups.items()},
                         {"platform": 6, "model": 6, "install": 184,
                          "offline": 8, "optional": 9, "governance": 9})
        for end in ENDS:
            caps = groups["platform"][end + "/solo"]["input"]
            self.assertEqual(caps["installed"], [end])
            self.assertFalse(any(caps[k] for k in ("peer_credentials", "peer_account", "peer_subscription")))
            self.assertEqual(groups["platform"][end + "/missing"]["observed"], "local-only")
            self.assertEqual(groups["model"][end + "/unqualified"]["observed"], ["continue", "review-blocked"])
        self.assertEqual(groups["offline"]["missing-isolation"]["observed"], "unverified")
        self.assertEqual(groups["offline"]["outbound"]["observed"], "reject-connection")
        for dependency in ("keys", "AI", "MCP"):
            self.assertEqual(groups["offline"][dependency]["observed"], "external-dependency")
        self.assertEqual(groups["optional"]["no-AI/solo"]["observed"][-1], "maintainer-verification-pending")
        self.assertEqual(groups["optional"]["Codex/reason_network"]["observed"], "fix-process")
        for name in ("revoked", "expired"):
            self.assertEqual(groups["governance"][name + "/decision-drift"]["observed"], "stop")
            same = groups["governance"][name + "/same"]
            self.assertEqual(same["observed"]["dependent"], "blocked")
            controls = same["input"]["controls"]
            self.assertEqual(set(controls), {"S1", "S2", "S3", "S4"})
            for check in controls.values():
                self.assertEqual(check["dependent"], dict.fromkeys(ENDS, "blocked"))
            drift = groups["governance"][name + "/reason-drift"]
            self.assertEqual(list(drift["input"]["differences"]), ["reason"])
            self.assertEqual(drift["observed"], "recheck")
        both_wrong = dict.fromkeys(ENDS, principles.core(True, True))
        self.assertEqual(principles.compare_decisions(
            {"permission": False, "fresh": True}, both_wrong), ("stop", {}))
        self.assertEqual(principles.core(False, True)["local"], "continue")

    def test_install_lifecycle_and_isolation(self):
        cases = {case["case"]: case for case in self.result["principles"]
                 if case["principle"] == "install"}
        for combination in ("core", "core+MCP", *ENDS, "both-Codex", "both-Antigravity"):
            previous = None
            for action, version in zip(("install", "update", "rollback", "remove"), ("v1", "v2", "v1", None)):
                prefix = f"{combination}/{action}/"
                clean = cases[prefix + "clean"]
                inputs = clean["input"]
                target = inputs["target"]
                self.assertIsNone(clean["observed"])
                if previous is not None:
                    self.assertEqual(previous, inputs["before"])
                previous = inputs["after"]
                if version:
                    self.assertEqual(previous[target]["receipt"][1], version)
                else:
                    self.assertNotIn(target, previous)
                self.assertTrue(set(inputs["markers"]).isdisjoint(inputs["reads"]))
                for fault in ("read", "login", "unmanaged", "receipt"):
                    self.assertIsNotNone(cases[prefix + fault]["observed"])
                if target != "core":
                    valid = cases[prefix + "core-read"]
                    self.assertEqual(valid["input"]["reads"], [target, "core"])
                    self.assertEqual(valid["input"]["required"], ["core"])
                    self.assertIsNone(valid["observed"])
                if target in ENDS:
                    extra = cases[prefix + "optional-read"]
                    self.assertIn("MCP", extra["input"]["before"])
                    self.assertEqual(extra["observed"], "foreign-read")
                if combination.startswith("both"):
                    self.assertEqual(cases[prefix + "peer"]["observed"], "foreign-write")
                    self.assertEqual(cases[prefix + "dependency"]["observed"], "foreign-write")

    def test_dependency_read_does_not_grant_write_access(self):
        before = {"core": principles.component("core", "v1")}
        after = before | {"Codex": principles.component("Codex", "v1")}
        reads = ["core", "Codex"]
        self.assertIsNone(principles.install_gap(before, after, "Codex", "v1", reads, []))
        self.assertEqual(principles.install_gap({}, after, "Codex", "v1", reads, []),
                         "missing-dependency")
        for extra in ("MCP", "unmanaged", "Antigravity"):
            self.assertEqual(principles.install_gap(before, after, "Codex", "v1", reads + [extra], []),
                             "foreign-read")
        after["core"] = principles.component("core", "v2")
        self.assertEqual(principles.install_gap(before, after, "Codex", "v1", reads, []),
                         "foreign-write")

    def test_cli_canonical_bytes_and_unknown_version(self):
        expected = {"version": "p7-collaboration/v1", "sha256": checksum(self.result),
                    "mismatches": [], "evidence": "synthetic-only", "routes": 6,
                    "counterexamples": 482, "principle_cases": 222,
                    "unverified": self.result["unverified"]}
        for args in ([], ["--version", "p7-collaboration/v1", "--full"]):
            status, raw = capture_cli(args)
            self.assertEqual(status, 0)
            envelope = expected | {"report": self.result} if "--full" in args else expected
            self.assertEqual(raw, canonical_bytes(envelope) + b"\n")
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
            replay.main(["--version", "unknown"])
        self.assertEqual(error.exception.code, 2)

    def test_cli_reports_false_allow_and_false_block(self):
        broken = deepcopy(self.result)
        run = broken["routes"][0]
        run["observed"]["decision"] = "blocked"
        run["counterexamples"][0]["observed"]["decision"] = "simulation-only"
        broken["principles"][0]["observed"] = "wrong"
        with patch.object(replay, "report", return_value=broken):
            status, raw = capture_cli([])
        self.assertEqual(status, 1)
        self.assertEqual(len(json.loads(raw)["mismatches"]), 3)


if __name__ == "__main__":
    unittest.main()
