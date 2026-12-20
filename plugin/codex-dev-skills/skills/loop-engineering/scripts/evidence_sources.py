"""Adapt validated offline observations without promoting them to receipts."""
from collections import defaultdict

import improvement_lineage as lineage
import operational_evidence as oe
from evidence_graph import bounded, digest, exact, order, require, sha


def identity(kind, snapshot, native, role):
    return digest([kind, snapshot, native, role])


def task_snapshot(doc, emit, connect):
    exact(doc, "advisory_only authorization_granted parallel_safe objective head sequence query task result ledger_sha256 manifest_sha256")
    require(doc["advisory_only"] is True and doc["authorization_granted"] is False
            and doc["parallel_safe"] is False and doc["query"] == "show" and doc["task"] is None)
    sha(doc["ledger_sha256"])
    sha(doc["manifest_sha256"])
    require(isinstance(doc["head"], str) and oe.GIT_COMMIT.fullmatch(doc["head"]))
    require(type(doc["sequence"]) is int and doc["sequence"] >= 0)
    tasks = doc["result"]
    require(type(tasks) is dict and 0 < len(tasks) <= 10000)
    snapshot = digest(doc)
    keys, parents = {}, {}

    def identifier(value):
        require(isinstance(value, str) and value.strip() and len(value) <= 256 and value.isprintable())

    identifier(doc["objective"])
    for name, row in tasks.items():
        identifier(name)
        exact(row, "status dependencies waiting_for owner reasons references")
        require(row["status"] in {"planned", "ready", "in_progress", "blocked", "reviewing",
                                  "done", "accepted", "cancelled"})
        if row["owner"] is not None:
            identifier(row["owner"])
        require(type(row["references"]) is dict)
        require(set(row["references"]) <= {"scope", "dod", "verification", "ownership", "evidence", "blocker"})
        for value in row["references"].values():
            identifier(value)
        for field in ("dependencies", "waiting_for", "reasons"):
            for value in bounded(row[field], 10000):
                identifier(value)
        parents[name] = set(row["dependencies"])
        require(len(parents[name]) == len(row["dependencies"]) and parents[name] <= tasks.keys())
        require(len(row["waiting_for"]) == len(set(row["waiting_for"])))
        require(set(row["waiting_for"]) == {dep for dep in parents[name]
                                             if tasks[dep]["status"] not in {"done", "accepted"}})
        keys[name] = emit("p3", snapshot, [doc["objective"], name], "task", "task")
    order(parents)
    for name, deps in parents.items():
        for parent in deps:
            connect(keys[name], "observed_dependency", keys[parent])


def adapt(graph):
    docs, records, projections = [], [], []
    observed, links = {}, {}
    arcs = set()

    def emit(kind, snapshot, native, role, destination="artifact"):
        key = identity(kind, snapshot, native, role)
        require(key not in observed and len(observed) < 10000)
        observed[key] = (kind, role, destination)
        return key

    def connect(a, relation, b):
        require(a in observed and b in observed and len(arcs) < 100000)
        arcs.add((a, relation, b))

    seen = set()
    for obj in graph.observations:
        exact(obj, "kind payload")
        kind, doc = obj["kind"], obj["payload"]
        require(type(doc) is dict)
        token = digest(obj)
        require(token not in seen)
        seen.add(token)
        if kind == "p3":
            task_snapshot(doc, emit, connect)
        elif kind == "operational":
            require(doc["documents"])
            docs.extend(bounded(doc["documents"], 256))
            exact(doc, "documents")
        elif kind == "lineage":
            exact(doc, "records")
            records.extend(bounded(doc["records"], 128))
            require(doc["records"])
        elif kind == "projection":
            projections.append(doc)
        elif kind == "git":
            exact(doc, "repo base head merge_base patch")
            for key in ("base", "head", "merge_base"):
                require(oe.GIT_COMMIT.fullmatch(doc[key]))
            sha(doc["patch"])
            sha(doc["repo"])
            revision = emit(kind, token, doc["head"], "head", "revision")
            patch = emit(kind, token, doc["patch"], "patch", "change")
            connect(patch, "observed_change", revision)
            for role in ("base", "merge_base"):
                connect(patch, role, emit(kind, token, doc[role], role, "revision"))
        else:
            require(False)
    require(len(docs) <= oe.MAX_SET_DOCUMENTS and len(records) <= lineage.MAX_RECORDS)
    groups = defaultdict(list)
    document_ids = set()
    for doc in docs:
        oe.validate_document(doc)
        require(doc["document_id"] not in document_ids)
        document_ids.add(doc["document_id"])
        groups[(doc["run_id"], doc["objective_id"], digest(doc["source_revision"]))].append(doc)
    documents, artifacts, improvements = {}, {}, {}
    for group in groups.values():
        oe.validate_set(group)
        for doc in group:
            documents[doc["document_id"]] = emit("operational", doc["document_digest"],
                                                  doc["document_id"], doc["kind"])
        inventory = next(d for d in group if d["kind"] == "artifact-reference-set")
        owner = inventory["document_id"]
        for artifact in inventory["payload"]["artifacts"]:
            key = artifact["artifact_id"]
            origin = emit("operational", inventory["document_digest"], key, "artifact")
            artifacts[owner, key] = origin
            connect(documents[owner], "contains", origin)
        for doc in group:
            root, payload = documents[doc["document_id"]], doc["payload"]
            for field in ("environment_fingerprint", "artifact_reference_set"):
                if field in payload:
                    connect(root, field, documents[payload[field]["document_id"]])
            for field in ("iteration_summaries", "failure_summaries"):
                for ref in payload.get(field, []):
                    connect(root, field, documents[ref["document_id"]])
            for key in payload.get("artifact_ids", []):
                connect(root, "references-artifact", artifacts[owner, key])
    if records:
        lineage.validate_lineage(records, docs)
        for record in records:
            ref = [record["record_id"], record["improvement_id"], record["record_digest"]]
            root = emit("lineage", record["record_digest"], ref, "record")
            improvements[record["record_id"]] = root
            payload = record["payload"]
            for failure in payload["source_failures"]:
                connect(root, "references-document", documents[failure["document_id"]])
            for entry in payload["evaluation_artifacts"]:
                owner = payload[entry["snapshot_role"]]["artifact_reference_set"]["document_id"]
                connect(root, "references-artifact", artifacts[owner, entry["artifact"]["artifact_id"]])
            for role in ("baseline", "candidate"):
                key = emit("lineage", record["record_digest"], ref, role)
                connect(root, role, key)
                for field in ("run_receipt", "environment_fingerprint", "artifact_reference_set"):
                    connect(key, field, documents[payload[role][field]["document_id"]])
        for record in records:
            parent = record["payload"]["predecessor"]
            if parent:
                connect(improvements[parent["record_id"]], "predecessor-of", improvements[record["record_id"]])
    for doc in projections:
        if doc.get("kind") == lineage.GRAPH_KIND:
            edges = doc["payload"]["edges"]
            if type(edges) is list and len(edges) > oe.MAX_ARRAY_ITEMS:
                from evidence_graph import Invalid
                raise Invalid("projection-edge-limit")
        lineage.validate_projection(doc, records, docs)
        if doc["kind"] == lineage.HUMAN_KIND:
            emit("projection", doc["projection_digest"], doc["projection_id"], "human")
            continue
        keys = {n["node_id"]: emit("projection", doc["projection_digest"], n["node_id"], n["node_type"])
                for n in doc["payload"]["nodes"]}
        for edge in doc["payload"]["edges"]:
            connect(keys[edge["from_node_id"]], edge["edge_type"], keys[edge["to_node_id"]])
    destinations = set()
    for link in graph.links:
        exact(link, "origin node")
        key, node = link["origin"], link["node"]
        require(key in observed and key not in links and graph.nodes.get(node) == observed[key][2])
        require(node not in destinations)
        destinations.add(node)
        links[key] = node
    return observed, arcs, links
