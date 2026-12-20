"""Independent expectations for the offline evidence graph."""
import copy
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/loop-engineering/scripts"
sys.path.insert(0, str(SCRIPTS))
import evidence_graph as eg


def bundle():
    return dict(version="loop-evidence-graph/v1", nodes=[], edges=[], targets=[],
                decisions=[], expected_decisions=[], receipts=[], observations=[], links=[])


def node(data, name, kind):
    data["nodes"].append({"id": name, "kind": kind})


def target(data, name, source, count=1):
    node(data, name, "criterion")
    doc = dict(id=name, source=source, binding={k: eg.digest(k) for k in eg.BINDINGS[source].split()},
               scope=dict(domain="file", members=sorted(eg.digest([name, i]) for i in range(count))),
               allowed=[])
    data["targets"].append(doc)
    return doc


def proof(data, goal, name="proof", role="current", state="PASS", **kw):
    source = kw.pop("source", goal["source"])
    node(data, name, eg.SOURCES[source])
    data["edges"].append([name, "covers", goal["id"]])
    scan = dict(capability="available", access="granted", progress="completed") if source == "scan" else None
    item = dict(id=name, source=source, target=goal["id"], role=role, state=state, independent=True,
                binding=goal["binding"].copy(), scope=copy.deepcopy(goal["scope"]), scan=scan, waiver=None)
    item.update(kw)
    item["environment"] = item["binding"].get("environment", eg.digest(None))
    data["receipts"].append(item)
    goal["allowed"].append(dict(digest=eg.digest(item), role=role,
                                source=source, environment=item["binding"].get("environment", eg.digest(None))))
    return item


def cases():
    data = bundle()
    proof(data, target(data, "source", "scan", 37))
    yield "F01", copy.deepcopy(data), {"source": "MATCH"}
    target(data, "catalog", "scan", 5)
    yield "F02", data, {"source": "MATCH", "catalog": "MISSING"}
    data = bundle()
    for i in range(11):
        proof(data, target(data, f"test{i}", "install"), f"old{i}", "history", "FAIL")
    expected = {f"test{i}": "FAILED" for i in range(11)}
    yield "F03", copy.deepcopy(data), expected.copy()
    for i, goal in enumerate(data["targets"]):
        proof(data, goal, f"new{i}", "replacement")
        node(data, f"fix{i}", "disposition")
        data["edges"].extend([[f"new{i}", "supersedes", f"old{i}"], [f"fix{i}", "resolves", f"old{i}"]])
        decision = dict(id=f"fix{i}", issue=f"old{i}", source=eg.digest("review"), content=eg.digest(["fix", i]))
        data["decisions"].append(decision)
        data["expected_decisions"].append(dict(issue=f"old{i}", source=eg.digest("review"), digest=eg.digest(decision)))
        expected[f"test{i}"] = "MATCH"
        if i >= 9:
            yield "F04", copy.deepcopy(data), expected.copy()
    data = bundle()
    proof(data, target(data, "review", "review"))
    node(data, "issue", "finding")
    data["edges"].append(["proof", "depends_on", "issue"])
    yield "F05", data, {"review": "OPEN"}
    merge = bundle()
    change = target(merge, "merge", "merge")
    proof(merge, change)
    change["binding"]["head"] = eg.digest("fix")
    yield "F06", copy.deepcopy(merge), {"merge": "REVIEW_REQUIRED"}
    data = bundle()
    proof(data, target(data, "source", "review"))
    pin = target(data, "catalog", "install", 4)
    proof(data, pin, "pin")
    pin["binding"]["catalog"] = eg.digest("new")
    yield "F07", data, {"source": "MATCH", "catalog": "STALE"}
    ci = target(merge, "ci", "ci")
    ci["binding"]["head"] = change["binding"]["head"]
    proof(merge, ci, "build")
    yield "F08", merge, {"merge": "REVIEW_REQUIRED", "ci": "MATCH"}
    data = bundle()
    goal = target(data, "check", "test")
    local = {**goal["binding"], "environment": eg.digest("local")}
    proof(data, goal, "local", "history", "SKIPPED", binding=local)
    proof(data, goal, "hosted", source="ci")
    yield "F09", copy.deepcopy(data), {"check": "MATCH"}
    goal["allowed"].pop()
    yield "F09", data, {"check": "UNKNOWN"}
    data = bundle()
    proof(data, target(data, "published", "release"))
    target(data, "deployed", "deploy")
    yield "F10", data, {"published": "MATCH", "deployed": "MISSING"}


class Contract(unittest.TestCase):
    def test_baseline(self):
        scenarios = list(cases())
        self.assertEqual({c for c, _, _ in scenarios}, {f"F{i:02}" for i in range(1, 11)})
        for _, data, expected in scenarios:
            self.assertEqual(set(eg.Graph(eg.decode(json.dumps(data).encode())).targets), set(expected))

    def test_closed(self):
        for raw in [b'{"id":1,"id":2}', b'[' * 65 + b']' * 65, b'NaN']:
            with self.assertRaises(ValueError):
                eg.decode(raw)
        for edges in [[["a", "changes", "b"]], [["a", "depends_on", "missing"]],
                      [["a", "depends_on", "b"], ["b", "depends_on", "a"]],
                      [["a", "depends_on", "b"]] * 2]:
            data = bundle()
            for name in "ab":
                node(data, name, "task")
            data["edges"] = edges
            with self.assertRaises(eg.Invalid):
                eg.Graph(data)
        for change in [dict(extra=True), dict(nodes=[dict(id="x", kind="task")] * 2),
                       dict(version="v0"), dict(nodes=False)]:
            with self.assertRaises(eg.Invalid):
                eg.Graph({**bundle(), **change})

    def test_mixed_cycle(self):
        data = list(cases())[3][1]
        data["edges"].append(["new0", "depends_on", "old0"])
        with self.assertRaises(eg.Invalid):
            eg.Graph(data)

    def test_oracle(self):
        expected = [
            ("F01", {"source": "MATCH"}, 1),
            ("F02", {"source": "MATCH", "catalog": "MISSING"}, 1),
            ("F03", {f"test{i}": "FAILED" for i in range(11)}, 11),
            ("F04", {**{f"test{i}": "MATCH" for i in range(10)}, "test10": "FAILED"}, 21),
            ("F04", {f"test{i}": "MATCH" for i in range(11)}, 22),
            ("F05", {"review": "OPEN"}, 1),
            ("F06", {"merge": "REVIEW_REQUIRED"}, 1),
            ("F07", {"source": "MATCH", "catalog": "STALE"}, 2),
            ("F08", {"merge": "REVIEW_REQUIRED", "ci": "MATCH"}, 2),
            ("F09", {"check": "MATCH"}, 2),
            ("F09", {"check": "UNKNOWN"}, 2),
            ("F10", {"published": "MATCH", "deployed": "MISSING"}, 1),
        ]
        self.assertEqual([(k, e, len(d["receipts"])) for k, d, e in cases()], expected)
        data = list(cases())[1][1]
        a, b = [set(t["scope"]["members"]) for t in data["targets"]]
        self.assertEqual((len(a), len(b), len(a & b)), (37, 5, 0))
        for i, allowed in ((9, 2), (10, 1)):
            d = list(cases())[i][1]
            self.assertEqual(len(d["targets"][0]["allowed"]), allowed)
            self.assertEqual([(x["source"], x["state"]) for x in d["receipts"]],
                             [("test", "SKIPPED"), ("ci", "PASS")])
            d["edges"].append(["local", "depends_on", "check"])
            eg.Graph(d)

    def test_bad_types_and_disposition(self):
        with self.assertRaises(eg.Invalid):
            eg.decode(b"[" * 5000 + b"]" * 5000)
        for field, attr, value in [("nodes", "kind", []), ("receipts", "state", {})]:
            data = next(cases())[1]
            data[field][0][attr] = value
            with self.assertRaises(eg.Invalid):
                eg.Graph(data)
        data = next(cases())[1]
        node(data, "action", "disposition")
        data["edges"].append(["action", "resolves", "proof"])
        with self.assertRaises(eg.Invalid):
            eg.Graph(data)

    def test_oracle_inputs(self):
        runs = [d for _, d, _ in cases()]
        for n, data in enumerate(runs[2:5]):
            expected = (0, 10, 11)[n]
            self.assertEqual([(x["target"], x["state"], x["role"]) for x in data["receipts"][:11]],
                             [(f"test{i}", "FAIL", "history") for i in range(11)])
            self.assertEqual([(r["id"], r["state"], r["target"], r["role"]) for r in data["receipts"][11:]],
                             [(f"new{i}", "PASS", f"test{i}", "replacement") for i in range(expected)])
            for relation, prefix in (("supersedes", "new"), ("resolves", "fix")):
                self.assertEqual({(a, b) for a, rel, b in data["edges"] if rel == relation},
                                 {(f"{prefix}{i}", f"old{i}") for i in range(expected)})
        self.assertIn(["proof", "depends_on", "issue"], runs[5]["edges"])
        for data in (runs[6], runs[8]):
            self.assertNotEqual(data["receipts"][0]["binding"]["head"], data["targets"][0]["binding"]["head"])
        self.assertEqual(runs[8]["receipts"][1]["binding"]["head"], runs[6]["targets"][0]["binding"]["head"])
        self.assertEqual({x["binding"]["head"] for x in runs[8]["targets"] + runs[8]["receipts"][1:]},
                         {runs[6]["targets"][0]["binding"]["head"]})
        self.assertEqual(len(runs[7]["targets"][1]["scope"]["members"]), 4)
        self.assertNotEqual(runs[7]["targets"][1]["binding"]["catalog"], runs[7]["receipts"][1]["binding"]["catalog"])
        for index, sources in ((9, ["test", "ci"]), (10, ["test"])):
            data = runs[index]
            self.assertEqual([(e["source"], e["digest"]) for e in data["targets"][0]["allowed"]],
                             [(s, eg.digest(data["receipts"][i])) for i, s in enumerate(sources)])
        self.assertEqual([x["source"] for x in runs[11]["receipts"]], ["release"])
        with self.assertRaises(eg.Invalid):
            eg.decode(br'["\ud800"]')

    def test_frozen_inputs(self):
        self.assertEqual(eg.digest(list(cases())),
                         "4a2785c1a146a0d1534785c51d20cbaa90cf21979eec0b441f0889306f58c557")


class Sources(unittest.TestCase):
    def test_index(self):
        data = bundle()
        for key in "abcde":
            node(data, key, "task")
        data["edges"] = [[a, "depends_on", b] for a, b in ("ab", "ac", "bd", "cd")]
        graph = eg.Graph(data)
        self.assertEqual(graph.reachable("a"), ["b", "c", "d"])
        self.assertEqual(graph.reachable("d", True), ["a", "b", "c"])
        self.assertEqual(graph.reachable("e"), [])
        data["edges"].reverse()
        self.assertEqual(eg.Graph(data).reachable("a"), graph.reachable("a"))

    def test_task_projection(self):
        from tests.test_task_graph import fixture, query
        payload = dict(advisory_only=True, authorization_granted=False, parallel_safe=False,
                       objective="example", head="a"*40, sequence=0, query="show", task=None,
                       result=query(*fixture(2), "show"), ledger_sha256="a"*64, manifest_sha256="b"*64)
        data = bundle()
        node(data, "work", "task")
        data["observations"].append(dict(kind="p3", payload=payload))
        origin = eg.digest(["p3", eg.digest(payload), ["example", "T0"], "task"])
        self.assertFalse(eg.Graph(data).mappings)
        data["links"].append(dict(origin=origin, node="work"))
        self.assertEqual(eg.Graph(data).mappings[origin], "work")
        self.assertEqual(len(eg.Graph(data).arcs), 1)
        payload["head"] = "b"*40
        with self.assertRaises(eg.Invalid):
            eg.Graph(data)

    def test_git(self):
        data = bundle()
        obj = dict(kind="git", payload=dict(repo="c"*64, base="a"*40, merge_base="a"*40,
                                           head="b"*40, patch="d"*64))
        data["observations"].append(obj)
        self.assertEqual(len(eg.Graph(data).arcs), 3)
        obj["payload"]["patch"] = obj["payload"]["head"]
        with self.assertRaises(eg.Invalid):
            eg.Graph(data)

    def test_native(self):
        from tests.test_improvement_lineage import valid_lineage, lineage
        records, docs = valid_lineage()
        data = bundle()
        data["observations"] = [dict(kind="operational", payload=dict(documents=docs)),
                                dict(kind="lineage", payload=dict(records=records))]
        native = eg.Graph(data)
        self.assertTrue({"predecessor-of", "references-artifact", "references-document",
                         "run_receipt", "contains"} <= {rel for _, rel, _ in native.arcs})
        a, _, b = next(edge for edge in native.arcs if edge[1] == "predecessor-of")
        self.assertIn(b, native.reachable(a, native=True))
        self.assertIn(a, native.reachable(b, True, native=True))
        projection = lineage.build_graph_projection(records, docs)
        data["observations"].append(dict(kind="projection", payload=projection))
        self.assertEqual(len(eg.Graph(data).arcs), len(projection["payload"]["edges"]) + len(native.arcs))
        projection["projection_digest"] = "0"*64
        with self.assertRaises(ValueError):
            eg.Graph(data)
        data["observations"].pop()
        docs.append(docs[0])
        with self.assertRaises(ValueError):
            eg.Graph(data)

    def test_limits(self):
        from tests.test_improvement_lineage import valid_lineage, lineage, evidence_bundle
        data = bundle()
        documents = [doc for i in range(1, 65) for doc in evidence_bundle(i)]
        self.assertEqual(len(documents), 256)
        data["observations"].append(dict(kind="operational", payload=dict(documents=documents)))
        self.assertEqual(len(eg.Graph(data).observed), 256 + 128)
        from tests.test_operational_evidence import valid_documents
        documents = documents[4:] + valid_documents()
        self.assertEqual(len({doc["document_id"] for doc in documents}), 257)
        data["observations"] = [dict(kind="operational", payload=dict(documents=docs))
                                for docs in (documents[:252], documents[252:])]
        for item in data["observations"]:
            eg.Graph({**bundle(), "observations": [item]})
        with self.assertRaises(ValueError):
            eg.Graph(data)
        seeds, docs = valid_lineage()
        seed = next(r for r in seeds if r["payload"]["predecessor"] is None)
        records = [lineage.seal_record({**seed, "record_id": f"r{i}", "improvement_id": f"i{i}"})
                   for i in range(129)]
        data["observations"] = [dict(kind="operational", payload=dict(documents=docs)),
                                dict(kind="lineage", payload=dict(records=records))]
        with self.assertRaises(ValueError):
            eg.Graph(data)
        data["observations"][1]["payload"]["records"] = records[:70]
        data["observations"].append(dict(kind="lineage", payload=dict(records=records[70:])))
        with self.assertRaises(ValueError):
            eg.Graph(data)
        data["observations"].pop()
        data["observations"][1]["payload"]["records"] = records
        records.pop()
        self.assertEqual(len(eg.Graph(data).observed), len(docs) + 384 + 6)
        with self.assertRaises(ValueError):
            lineage.build_graph_projection(records[:20], docs)

    def test_receipt_binding(self):
        for i, expected in ((9, True), (10, False)):
            graph = eg.Graph(list(cases())[i][1])
            self.assertEqual(graph.authorized_source(graph.receipts["hosted"]), expected)


def assess(data):
    from evidence_assessment import assess as evaluate
    return evaluate(eg.Graph(data))


class Assessment(unittest.TestCase):
    def test_replay(self):
        for name, data, expected in cases():
            with self.subTest(name=name):
                actual = assess(data)
                self.assertEqual({k: actual[k]["reason"] for k in expected}, expected)
                for key, code in expected.items():
                    causes = {"MATCH": [], "FAILED": ["FAILED", "MISSING"],
                              "OPEN": ["DEPENDENCY", "OPEN"]}.get(code, [code])
                    self.assertEqual(actual[key]["causes"], causes)
                if name == "F09":
                    self.assertEqual(actual["local"]["result"], "NOT_RUN")
                    self.assertEqual(actual["hosted"]["result"], "PASS")
                if name == "F04":
                    self.assertEqual(sum(row["closed"] for row in actual.values()), len(data["receipts"])-11)

    def test_binding_dimensions(self):
        for source, fields in eg.BINDINGS.items():
            for field in fields.split():
                data = bundle()
                goal = target(data, "goal", source)
                proof(data, goal)
                self.assertEqual(assess(data)["goal"]["reason"], "MATCH")
                goal["binding"][field] = eg.digest("changed")
                self.assertEqual(assess(data)["goal"]["reason"], "REVIEW_REQUIRED" if source == "merge" else "STALE")

    def test_scope_and_origin(self):
        for members, expected in [([1, 2], "FULL"), ([1], "PARTIAL"), ([3], "NONE"), ([], "UNKNOWN")]:
            data = bundle()
            goal = target(data, "goal", "review", 2)
            goal["scope"]["members"] = sorted(map(eg.digest, [1, 2]))
            item = proof(data, goal, scope=dict(domain="file", members=sorted(map(eg.digest, members))) if members else None)
            self.assertEqual(assess(data)["proof"]["coverage"], expected)
            item["independent"] = False
            goal["allowed"][0]["digest"] = eg.digest(item)
            self.assertIn("UNKNOWN", assess(data)["goal"]["causes"])

    def test_reopen(self):
        data = list(cases())[4][1]
        data["targets"][0]["binding"]["catalog"] = eg.digest("new")
        rows = assess(data)
        self.assertFalse(rows["old0"]["closed"])
        self.assertEqual(rows["test0"]["reason"], "FAILED")
        self.assertEqual(rows["test1"]["reason"], "MATCH")
        node(data, "change", "change")
        data["edges"].append(["change", "invalidates", "new1"])
        self.assertFalse(assess(data)["old1"]["closed"])

    def test_boundaries(self):
        data = bundle()
        proof(data, target(data, "content", "merge"))
        proof(data, target(data, "platform", "platform"), "app", state="UNVERIFIED")
        proof(data, target(data, "api", "api"), "offline")
        data["targets"][-1]["binding"]["environment"] = eg.digest("online")
        proof(data, target(data, "scan", "scan"), "running",
              scan=dict(capability="available", access="granted", progress="running"))
        proof(data, target(data, "privacy", "privacy"), "identity", state="FAIL")
        rows = assess(data)
        self.assertEqual([rows[t["id"]]["reason"] for t in data["targets"]],
                         ["MATCH", "NOT_RUN", "STALE", "NOT_RUN", "FAILED"])

    def test_conflicting_and_empty(self):
        data = bundle()
        goal = target(data, "goal", "review")
        proof(data, goal)
        proof(data, goal, "other", state="NEEDS_HUMAN_DECISION")
        self.assertIn("CONFLICT", assess(data)["goal"]["causes"])
        self.assertEqual(assess(data)["other"]["native"], "NEEDS_HUMAN_DECISION")

    def test_closure_dependencies(self):
        data = list(cases())[4][1]
        node(data, "gate", "gate")
        self.assertEqual(assess(data)["gate"]["reason"], "MISSING")
        data["edges"].append(["gate", "depends_on", "old0"])
        self.assertEqual(assess(data)["gate"]["causes"], [])
        node(data, "unresolved", "finding")
        data["edges"].append(["old0", "depends_on", "unresolved"])
        rows = assess(data)
        for key in ("old0", "gate", "test0"):
            self.assertEqual(rows[key]["causes"], ["DEPENDENCY", "OPEN"])
        self.assertFalse(rows["old0"]["closed"])
        resolved = copy.deepcopy(data)
        node(resolved, "resolve", "disposition")
        resolved["edges"].append(["resolve", "resolves", "unresolved"])
        decision = dict(id="resolve", issue="unresolved", source=eg.digest("review"), content=eg.digest("fix"))
        resolved["decisions"].append(decision)
        resolved["expected_decisions"].append(dict(issue="unresolved", source=decision["source"],
                                                   digest=eg.digest(decision)))
        rows = assess(resolved)
        self.assertTrue(rows["old0"]["closed"])
        self.assertEqual(rows["old0"]["result"], "FAIL")
        for key in ("old0", "gate", "test0"):
            self.assertEqual(rows[key]["causes"], [])
        data["decisions"][0]["content"] = "c"*64
        self.assertIn("FAILED", assess(data)["test0"]["causes"])
        self.assertFalse(assess(data)["old0"]["closed"])
        data = list(cases())[4][1]
        proof(data, data["targets"][0], "branch", "replacement")
        data["edges"].append(["branch", "supersedes", "old0"])
        self.assertIn("CONFLICT", assess(data)["test0"]["causes"])
        data = list(cases())[5][1]
        node(data, "blank", "disposition")
        data["edges"].append(["blank", "resolves", "issue"])
        self.assertEqual(assess(data)["review"]["reason"], "OPEN")

    def test_exemptions_and_running(self):
        for valid in (True, False):
            data = bundle()
            goal = target(data, "goal", "scan")
            waiver = dict(policy=goal["binding"]["policy"], scope=eg.digest(goal["scope"]),
                          reason=eg.digest("policy") if valid else "0"*64)
            proof(data, goal, state="NOT_APPLICABLE", waiver=waiver)
            rows = assess(data)
            self.assertEqual(rows["proof"]["waiver"], waiver)
            self.assertEqual(rows["goal"]["reason"], "NOT_APPLICABLE" if valid else "UNKNOWN")
            self.assertEqual(rows["proof"]["result"], "NOT_RUN")
        for state in ("PASS", "FAIL"):
            data = bundle()
            proof(data, target(data, "goal", "scan"), state=state,
                  scan=dict(capability="available", access="granted", progress="running"))
            row = assess(data)["proof"]
            self.assertEqual((row["native"], row["result"], row["causes"]), (state, "NOT_RUN", ["NOT_RUN"]))

    def test_independent_dimensions(self):
        for source, keys in {"platform": "checks discussions receipt app",
                             "install": "revision catalog package environment",
                             "deploy": "revision catalog environment receipt",
                             "merge": "repo pr base head merge_base diff mode dod commands results findings dispositions risk coherence"}.items():
            for key in keys.split():
                data = bundle()
                goal = target(data, "goal", source)
                proof(data, goal)
                self.assertIn(key, goal["binding"])
                goal["binding"][key] = eg.digest("new")
                self.assertEqual(assess(data)["proof"]["changed"], [key])

    def test_deployed_from_requires_matching_source(self):
        for mismatch in (None, "revision", "catalog"):
            with self.subTest(mismatch=mismatch):
                data = bundle()
                proof(data, target(data, "published", "release"), "tag")
                goal = target(data, "installed", "deploy")
                if mismatch:
                    goal["binding"][mismatch] = eg.digest("other")
                proof(data, goal, "deployment")
                self.assertEqual(assess(data)["installed"]["reason"], "MATCH")
                data["edges"].append(["deployment", "deployed_from", "tag"])
                if mismatch:
                    with self.assertRaises(eg.Invalid):
                        eg.Graph(data)
                else:
                    self.assertEqual(assess(data)["installed"]["reason"], "MATCH")

    def test_finding_closure(self):
        data = bundle()
        node(data, "issue", "finding")
        node(data, "fix", "disposition")
        data["edges"].append(["fix", "resolves", "issue"])
        decision = dict(id="fix", issue="issue", source=eg.digest("review"), content=eg.digest("fix"))
        data["decisions"].append(decision)
        self.assertFalse(assess(data)["issue"]["closed"])
        data["expected_decisions"].append(dict(issue="issue", source=decision["source"],
                                               digest=eg.digest(decision)))
        row = assess(data)["issue"]
        self.assertEqual((row["reason"], row["closed"]), ("MATCH", True))
        node(data, "pending", "gate")
        data["edges"].append(["issue", "depends_on", "pending"])
        self.assertFalse(assess(data)["issue"]["closed"])

    def test_p3_task_name_is_not_a_document_marker(self):
        data = bundle()
        row = dict(status="ready", dependencies=[], waiting_for=[], owner=None, reasons=[], references={})
        tasks = {"contract_version": row, **{f"task{i}": row for i in range(1200)}}
        snapshot = dict(advisory_only=True, authorization_granted=False, parallel_safe=False,
                        objective="example", head="a"*40, sequence=1, query="show", task=None,
                        result=tasks, ledger_sha256="b"*64, manifest_sha256="c"*64)
        data["observations"].append(dict(kind="p3", payload=snapshot))
        raw = json.dumps(data).encode()
        self.assertGreater(len(json.dumps(tasks)), 131072)
        self.assertEqual(len(eg.Graph(eg.decode(raw)).observed), len(tasks))

    def test_raw_native_size_boundaries(self):
        for kind, field in (("operational", "documents"), ("lineage", "records"), ("projection", None)):
            with self.subTest(kind=kind):
                data = bundle()
                doc = {"contract_version": "example"}
                payload = {field: [doc]} if field else doc
                data["observations"].append(dict(kind=kind, payload=payload))
                raw = json.dumps(data).encode()
                original = json.dumps(doc).encode()
                padded = b"{" + b" " * (131072 - len(original)) + original[1:]
                self.assertEqual(eg.decode(raw.replace(original, padded)), data)
                with self.assertRaises(eg.Invalid):
                    eg.decode(raw.replace(original, b"{ " + padded[1:]))

    def test_human_and_length(self):
        from tests.test_improvement_lineage import valid_lineage, lineage
        records, docs = valid_lineage()
        manifest = lineage.build_human_projection(records, docs)["manifest"]
        data = bundle()
        data["observations"] = [dict(kind="operational", payload=dict(documents=docs)),
                                dict(kind="lineage", payload=dict(records=records)),
                                dict(kind="projection", payload=manifest)]
        self.assertIn(("projection", "human", "artifact"), eg.Graph(data).observed.values())
        raw = json.dumps(data).replace('"contract_version"', ' '*131072 + '"contract_version"', 1)
        with self.assertRaises(eg.Invalid):
            eg.decode(raw.encode())

    def test_real_task_projection(self):
        from tests.test_task_graph import GraphCliTests, valid_v2, write_contract, loop_yaml
        cli = GraphCliTests()
        cli.setUp()
        self.addCleanup(cli.doCleanups)
        doc = valid_v2()
        write_contract(cli.root, doc)
        cli.path.write_text(loop_yaml.dump_yaml(doc))
        payload = json.loads(cli.call(op="show"))
        data = bundle()
        data["observations"] = [dict(kind="p3", payload=payload)]
        node(data, "work", "task")
        origins = list(eg.Graph(data).observed)
        data["links"].append(dict(origin=origins[0], node="work"))
        self.assertEqual(assess(data)["work"]["reason"], "UNKNOWN")
        data["links"].append(dict(origin=origins[-1], node="work"))
        with self.assertRaises(eg.Invalid):
            eg.Graph(data)
        data["links"].clear()
        payload["result"]["T1"]["status"] = "nonsense"
        with self.assertRaises(eg.Invalid):
            eg.Graph(data)

    def test_observed_unknown(self):
        from evidence_assessment import observations
        data = bundle()
        data["observations"] = [dict(kind="git", payload=dict(repo="a"*64, base="b"*40,
                                       head="c"*40, merge_base="d"*40, patch="e"*64))]
        rows = observations(eg.Graph(data))
        self.assertEqual({row["role"] for row in rows.values()}, {"base", "head", "merge_base", "patch"})
        self.assertTrue(all(not row["mapped"] and row["validity"] == "UNKNOWN" for row in rows.values()))

    def test_history_and_dependencies(self):
        data = bundle()
        goal = target(data, "goal", "scan")
        proof(data, goal, role="history")
        node(data, "gate", "gate")
        data["edges"].append(["gate", "depends_on", "proof"])
        self.assertIn("MISSING", assess(data)["gate"]["causes"])
        proof(data, goal, "running", "history", "FAIL",
              scan=dict(capability="available", access="granted", progress="running"))
        proof(data, goal, "current")
        self.assertEqual(assess(data)["goal"]["causes"], [])
        data = list(cases())[4][1]
        old = data["receipts"][0]
        old["scope"]["members"] = sorted(old["scope"]["members"] + [eg.digest("extra")])
        data["targets"][0]["allowed"][0]["digest"] = eg.digest(old)
        self.assertEqual(assess(data)["test0"]["causes"], ["FAILED"])
        self.assertFalse(assess(data)["old0"]["closed"])
        for state in ("NEEDS_HUMAN_DECISION", "BLOCKED"):
            data = bundle()
            goal = target(data, "goal", "review")
            proof(data, goal, "old", "history", state)
            proof(data, goal)
            self.assertIn("FAILED", assess(data)["goal"]["causes"])

    def test_platform_and_install(self):
        for key in ("checks", "discussions", "receipt", "app"):
            for state in ("UNVERIFIED", "NOT_CONFIGURED", "FAIL"):
                data = bundle()
                proof(data, target(data, "content", "merge"))
                platform = target(data, key, "platform")
                proof(data, platform, "specific", state=state)
                rows = assess(data)
                self.assertEqual(rows["content"]["reason"], "MATCH")
                self.assertEqual(rows[key]["reason"], "FAILED" if state == "FAIL" else "NOT_RUN")
        data = bundle()
        proof(data, target(data, "source", "release"))
        target(data, "install", "install")
        self.assertEqual(assess(data)["source"]["reason"], "MATCH")
        self.assertEqual(assess(data)["install"]["reason"], "MISSING")

    def test_native_input_rejection(self):
        from tests.test_improvement_lineage import valid_lineage, lineage
        with self.assertRaises(eg.Invalid):
            eg.decode(br'{"\ud800":"x"}')
        records, docs = valid_lineage()
        manifest = lineage.build_graph_projection(records, docs)
        edge = manifest["payload"]["edges"][0]
        manifest["payload"]["edges"] = [{**edge, "edge_id": eg.digest(i)} for i in range(257)]
        manifest.pop("projection_digest")
        manifest["projection_digest"] = eg.digest(manifest)
        data = bundle()
        data["observations"] = [dict(kind="operational", payload=dict(documents=docs)),
                                dict(kind="lineage", payload=dict(records=records)),
                                dict(kind="projection", payload=manifest)]
        with self.assertRaisesRegex(eg.Invalid, "projection-edge-limit"):
            eg.Graph(data)

    def test_nonclosable(self):
        for state in ("BLOCKED", "NEEDS_HUMAN_DECISION"):
            data = bundle()
            goal = target(data, "goal", "review")
            proof(data, goal, "old", "history", state)
            node(data, "fix", "disposition")
            data["edges"].append(["fix", "resolves", "old"])
            with self.assertRaises(eg.Invalid):
                eg.Graph(data)
            data["edges"].pop()
            proof(data, goal, "new", "replacement")
            data["edges"].append(["new", "supersedes", "old"])
            with self.assertRaises(eg.Invalid):
                eg.Graph(data)
        data = list(cases())[4][1]
        data["expected_decisions"][0]["issue"] = "new0"
        with self.assertRaises(eg.Invalid):
            eg.Graph(data)

    def test_history_waiver_and_union(self):
        data = bundle()
        goal = target(data, "goal", "scan")
        proof(data, goal, role="history", state="NOT_APPLICABLE",
              waiver=dict(reason=eg.digest("ok"), policy=goal["binding"]["policy"], scope=eg.digest(goal["scope"])))
        node(data, "gate", "gate")
        node(data, "issue", "finding")
        data["edges"].extend([["gate", "depends_on", "proof"], ["gate", "depends_on", "issue"]])
        self.assertEqual(assess(data)["gate"]["causes"], ["DEPENDENCY", "MISSING", "OPEN"])

    def test_namespace_and_same_artifact(self):
        from tests.test_improvement_lineage import valid_lineage
        docs = valid_lineage()[1]
        data = bundle()
        data["observations"] = [dict(kind="operational", payload=dict(documents=docs))]
        graph = eg.Graph(data)
        key = next(k for k in graph.native_out if k[0].isalpha() and graph.native_out[k])
        node(data, key, "task")
        graph = eg.Graph(data)
        self.assertFalse(graph.reachable(key))
        self.assertTrue(graph.reachable(key, native=True))
        artifact = next(d for d in docs if d["kind"] == "artifact-reference-set")
        other = next(d for d in docs if d["kind"] == "artifact-reference-set" and d != artifact)
        item = artifact["payload"]["artifacts"][0]["artifact_id"]
        origin = eg.digest(["operational", other["document_digest"], item, "artifact"])
        node(data, "bound", "artifact")
        data["links"] = [dict(origin=origin, node="bound")]
        with self.assertRaises(eg.Invalid):
            eg.Graph(data)

    def test_platform_isolation(self):
        keys = ("checks", "discussions", "receipt", "app")
        for key in keys:
            for state in ("NOT_CONFIGURED", "FAIL", None):
                data = bundle()
                proof(data, target(data, "content", "merge"))
                for name in keys:
                    goal = target(data, name, "platform")
                    if name != key or state:
                        proof(data, goal, name + "Proof", state=state if name == key else "VERIFIED")
                rows = assess(data)
                self.assertEqual(rows["content"]["reason"], "MATCH")
                self.assertEqual({k: rows[k]["reason"] for k in keys if rows[k]["causes"]},
                                 {key: {None: "MISSING", "FAIL": "FAILED", "NOT_CONFIGURED": "NOT_RUN"}[state]})

    def test_same_id_distinct_versions(self):
        from tests.test_improvement_lineage import evidence_bundle, document_ref, evidence
        data = bundle()
        origins, failures = [], []
        for i in (1, 2):
            run, failure, env, inventory = evidence_bundle(i)
            inventory["payload"]["artifacts"][0]["artifact_id"] = "shared"
            inventory = evidence.seal_document(inventory)
            failure["payload"]["artifact_ids"] = ["shared"]
            failure = evidence.seal_document(failure)
            run["payload"]["artifact_reference_set"] = document_ref(inventory)
            run["payload"]["failure_summaries"] = [document_ref(failure)]
            docs = [evidence.seal_document(run), failure, env, inventory]
            evidence.validate_set(docs)
            data["observations"].append(dict(kind="operational", payload=dict(documents=docs)))
            origins.append(eg.digest(["operational", inventory["document_digest"], "shared", "artifact"]))
            failures.append(eg.digest(["operational", failure["document_digest"],
                                       failure["document_id"], "failure-summary"]))
        left, right = [o["payload"]["documents"][3] for o in data["observations"]]
        self.assertNotEqual(left["source_revision"], right["source_revision"])
        self.assertNotEqual(origins[0], origins[1])
        graph = eg.Graph(data)
        for i in (0, 1):
            self.assertEqual(graph.native_out[failures[i]], {origins[i]})
            self.assertNotIn(failures[1-i], graph.native_back[origins[i]])
        node(data, "same", "artifact")
        data["links"] = [dict(origin=origin, node="same") for origin in origins]
        with self.assertRaises(eg.Invalid):
            eg.Graph(data)


class Interface(unittest.TestCase):
    def setUp(self):
        import tempfile
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name).resolve()
        self.path = self.root / "private-input.json"
        self.path.write_text(json.dumps(next(cases())[1]))

    def cli(self, *args, code=0):
        import subprocess
        cmd = [sys.executable, str(SCRIPTS / "evidencectl.py"), "graph", *args]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=self.root)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn("private-input", result.stderr + result.stdout)
        self.assertFalse(result.stderr if code in (0, 3) else result.stdout)
        return result.stdout

    def test_cli_replay(self):
        for _, data, expected in cases():
            self.path.write_text(json.dumps(data))
            status = 0 if set(expected.values()) == {"MATCH"} else 3
            rows = json.loads(self.cli("coverage", self.path, code=status))["rows"]
            self.assertEqual({k: rows[eg.digest(["node", k])]["reason"] for k in expected}, expected)

    def test_queries(self):
        for op in ("validate", "show", "coverage", "gaps", "stale"):
            json.loads(self.cli(op, self.path))
        for op in ("trace", "impact", "explain"):
            key = "proof" if op == "trace" else "source"
            text = self.cli(op, self.path, key)
            self.assertEqual(len(json.loads(text)["rows"]), 1 if op == "explain" else 2)
            self.assertIn(text.strip(), self.cli(op, self.path, key, "--format", "markdown"))
        data = list(cases())[4][1]
        self.path.write_text(json.dumps(data))
        before = self.cli("show", self.path)
        for field in ("nodes", "edges", "targets", "receipts", "decisions"):
            data[field].reverse()
        for goal in data["targets"]:
            goal["allowed"].reverse()
        self.path.write_text(json.dumps(data))
        self.assertEqual(self.cli("show", self.path), before)

    def test_boundaries(self):
        link = self.root / "link"
        link.symlink_to(self.path)
        self.cli("show", link, code=1)
        directory = self.root / "redirect"
        directory.symlink_to(self.root)
        self.cli("show", directory / self.path.name, code=1)
        self.cli("private-input", self.path, code=2)
        self.cli("show", self.path, "--private-input", code=2)
        self.path.write_text("{private-input")
        self.cli("show", self.path, code=1)
        data = bundle()
        node(data, "private-input", "task")
        self.path.write_text(json.dumps(data))
        for fmt in ("json", "markdown"):
            self.cli("show", self.path, "--format", fmt, code=3)

    def test_process_observation(self):
        import subprocess
        harness = """
import os, sys
sys.pycache_prefix = os.environ["EMPTY_CACHE"]
assert not sys.dont_write_bytecode
sys.path.insert(0, sys.argv[1])
sys.argv = sys.argv[2:]
def audit(event, args):
    if event == "open" and args[0] == os.path.basename(sys.argv[-1]) and os.environ.get("INTERRUPT"):
        raise KeyboardInterrupt
    if (event == "open" and args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)
        or event.startswith(("socket.", "subprocess.")) or event in ("os.remove", "os.mkdir", "os.rename")):
        os._exit(99)
sys.addaudithook(audit)
exec(compile(open(sys.argv[0], "rb").read(), sys.argv[0], "exec"), {"__name__": "__main__"})
"""
        for op, code in (("show", 0), ("bad", 2), ("show", 130), ("show", 1)):
            if code == 1:
                self.path.write_text("{")
            env = {"EMPTY_CACHE": str(self.root / "cache")}
            if code == 130:
                env["INTERRUPT"] = "yes"
            proc = subprocess.run([sys.executable, "-c", harness, str(SCRIPTS),
                                   str(SCRIPTS / "evidencectl.py"), "graph", op, self.path],
                                  capture_output=True, cwd=self.root, env=env)
            self.assertEqual(proc.returncode, code, proc.stderr)
            self.assertEqual(list(self.root.iterdir()), [self.path])
            if code:
                error = json.loads(proc.stderr)
                self.assertTrue(error["advisory_only"])
                self.assertEqual(list(error["authority_invariants"].values()), [False]*4)

    def test_required_gaps(self):
        data = next(cases())[1]
        node(data, "gate", "gate")
        node(data, "finding", "finding")
        data["edges"].extend([["gate", "depends_on", "finding"], ["gate", "depends_on", "source"]])
        self.path.write_text(json.dumps(data))
        result = json.loads(self.cli("gaps", self.path, code=3))
        self.assertEqual(result["condition_gap_count"], 0)
        self.assertEqual(result["required_gap_count"], 2)
        self.assertEqual({x["kind"] for x in result["rows"].values()}, {"finding", "gate"})
        data = list(cases())[1][1]
        self.path.write_text(json.dumps(data))
        result = json.loads(self.cli("gaps", self.path, code=3))
        row = result["targets"][eg.digest(["node", "catalog"])]
        self.assertEqual((row["source"], row["domain"], row["members"]), ("scan", "file", 5))
        self.assertEqual(row["scope_digest"], eg.digest(data["targets"][1]["scope"]))

    def test_history_blocked_scan(self):
        data = next(cases())[1]
        proof(data, data["targets"][0], "prior", "history", "BLOCKED",
              scan=dict(capability="available", access="granted", progress="not_run"))
        with self.assertRaises(eg.Invalid):
            eg.Graph(data)

    def test_impact_follows_invalidation_without_crossing_to_siblings(self):
        data = next(cases())[1]
        proof(data, data["targets"][0], "sibling")
        proof(data, target(data, "other", "test"), "unrelated")
        node(data, "edit", "change")
        node(data, "releaseGate", "gate")
        node(data, "finalGate", "gate")
        data["edges"].extend([["edit", "invalidates", "proof"],
                              ["releaseGate", "depends_on", "source"],
                              ["finalGate", "depends_on", "releaseGate"],
                              ["finalGate", "depends_on", "source"]])
        self.path.write_text(json.dumps(data))
        names = {n["id"]: eg.digest(["node", n["id"]]) for n in data["nodes"]}
        text = self.cli("impact", self.path, "edit", code=3)
        view = json.loads(text)
        self.assertEqual(set(view["rows"]), {names[k] for k in
                         ("edit", "proof", "source", "releaseGate", "finalGate")})
        self.assertEqual(view["rows"][names["proof"]]["validity"], "STALE")
        self.assertEqual(view["rows"][names["source"]]["reason"], "STALE")
        self.assertIn([names["edit"], "invalidates", names["proof"]], view["edges_in_view"])
        self.assertIn([names["proof"], "covers", names["source"]], view["edges_in_view"])
        self.assertEqual(view["rows"][names["finalGate"]]["causes"], ["DEPENDENCY", "STALE"])
        data["edges"].reverse()
        self.path.write_text(json.dumps(data))
        self.assertIn(text.strip(), self.cli("impact", self.path, "edit", "--format", "markdown", code=3))
        trace = json.loads(self.cli("trace", self.path, "edit", code=3))
        self.assertEqual(set(trace["rows"]), {names[k] for k in ("edit", "proof", "source")})

    def test_impact_reopens_replaced_failure(self):
        data = list(cases())[4][1]
        node(data, "edit", "change")
        data["edges"].append(["edit", "invalidates", "new0"])
        self.path.write_text(json.dumps(data))
        view = json.loads(self.cli("impact", self.path, "edit", code=3))
        self.assertEqual(set(view["rows"]), {eg.digest(["node", k]) for k in
                                              ("edit", "new0", "old0", "test0")})
        self.assertFalse(view["rows"][eg.digest(["node", "old0"])]["closed"])

    def test_impact_keeps_reverse_references_separate(self):
        data = next(cases())[1]
        node(data, "edit", "change")
        data["edges"].append(["proof", "reviews", "edit"])
        self.path.write_text(json.dumps(data))
        view = json.loads(self.cli("impact", self.path, "edit"))
        self.assertEqual(set(view["rows"]), {eg.digest(["node", k]) for k in ("edit", "proof")})
        self.assertEqual(view["required_gap_count"], 0)

    def test_native_impact_only_follows_native_incoming_edges(self):
        data = next(cases())[1]
        data["observations"] = [dict(kind="git", payload=dict(repo="a"*64, base="b"*40,
                                      head="c"*40, merge_base="d"*40, patch="e"*64))]
        self.path.write_text(json.dumps(data))
        origins = {role: key for key, (_, role, _) in eg.Graph(data).observed.items()}
        view = json.loads(self.cli("impact", self.path, origins["head"], "--native"))
        self.assertEqual(set(view["observations"]), {origins["patch"], origins["head"]})
        self.assertNotIn("rows", view)
