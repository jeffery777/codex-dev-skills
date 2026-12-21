"""Conditional offline comparison only. Never dispatch or certify authority."""
import datetime as dt
import re

import evidence_graph as eg
from evidence_assessment import assess
import loop_core
import loop_yaml
import task_graph

ACTIVE = {"in_progress", "reviewing"}
PATH = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*")
LIMIT = 256
VERSION = "loop-coordination/v1"


def instant(value):
    eg.require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value))
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def number(value):
    eg.require(type(value) is int and 0 <= value <= 10**9)
    return value


def remaining(values):
    if values is None:
        return None
    eg.require(len(eg.bounded(values, 4)) == 4)
    total, used, active, reserved = map(number, values)
    return total - used - active - reserved


def history(events, expected, receipts):
    eg.require((loop_core.protected_history_digest(events) or "none") == expected)
    protected = [e for e in events if loop_core.protected_event_action(e)]
    eg.require(len(eg.bounded(receipts, 10000)) == len(protected))
    for event, receipt in zip(protected, receipts):
        eg.exact(receipt, "event_hash action authorization_receipt_sha256")
        eg.require(receipt["event_hash"] == event["event_hash"])
        loop_core._require_live_authorization(event, trusted_authority=receipt)


def paths(definition, original):
    values = (definition["scope"] or []) + original.get("ownership", {}).get("expected_paths", [])
    eg.require(len(values) <= 32)
    if not values or any(not PATH.fullmatch(v) or any(part in {".", ".."} for part in v.split("/"))
                         for v in values):
        return None
    return {v.lower() for v in values}


def intersects(left, right):
    a, b = left["paths"], right["paths"]
    if not a or not b or left["locks"] & right["locks"]:
        return True
    if left["role"] == right["role"] == "writer":
        return True
    return any(x == y or x.startswith(y + "/") or y.startswith(x + "/") for x in a for y in b)


def inspect_task(item, node, resources, graph, evidence, *, review_task=False):
    eg.exact(item, "role permission qualified available independent read_only aliases locks cost required")
    role = item["role"]
    eg.require(role in ("reader", "writer", "reviewer"))
    blocked, unknown = set(node["reasons"]), set()
    if review_task and role != "reviewer":
        blocked.add("review-role")
    for field in ("permission", "qualified", "available", "independent", "read_only", "aliases"):
        value = item[field]
        eg.require(value is None or type(value) is bool)
        if field == "independent" and role != "reviewer" and not review_task:
            continue
        required = not (field == "read_only" and role == "writer" and not review_task)
        if value is not required:
            (unknown if value is None else blocked).add(field)
    if not resources or item["aliases"] is not True:
        unknown.add("paths")
        resources = None
    locks = eg.bounded(item["locks"], 32)
    eg.require(all(isinstance(k, str) and eg.ID.fullmatch(k) for k in locks))
    refs = item["required"]
    gaps, details, next_checks = set(), {}, {}
    if refs is None or (not refs and node["status"] in {"done", "accepted"}):
        gaps.add("missing-list")
    if refs is not None:
        for key in eg.bounded(refs, 128):
            eg.require(isinstance(key, str) and eg.ID.fullmatch(key))
            if key not in graph.targets:
                details[key] = ["missing-target"]
                next_checks[key] = None
                gaps.add("missing-target")
            else:
                details[key] = evidence[key]["causes"]
                pending = sorted(source for source in graph.inputs[key]
                                 if evidence[source]["causes"])
                next_checks[key] = eg.digest(["node", pending[0]]) if pending else None
                gaps.update(details[key])
        eg.require(len(refs) == len(set(refs)))
    for cause in gaps:
        dest = unknown if cause in {"missing-list", "missing-target", "MISSING", "UNKNOWN"} else blocked
        dest.add("evidence:" + cause)
    if item["cost"] is None:
        unknown.add("cost")
    else:
        number(item["cost"])
    return dict(role=role, paths=resources, locks={k.lower() for k in locks},
                cost=item["cost"], criteria=details, next_checks=next_checks,
                blocked=blocked, unknown=unknown, gaps=gaps)


def compare(frame, doc, manifest, definitions, view, history_sha, now, *, recovery=None):
    eg.exact(frame, "version head ledger manifest repo diff policy observed expires receipts evidence tasks slots budget external")
    eg.require(frame["version"] == VERSION)
    for field in ("repo", "diff", "policy", "ledger", "manifest"):
        eg.sha(frame[field])
    eg.require(frame["head"] == view["head"] and frame["ledger"] == view["ledger_sha256"]
               and frame["manifest"] == view["manifest_sha256"])
    observed = instant(frame["observed"])
    eg.require(observed <= now < instant(frame["expires"]))
    source_time = loop_yaml._parsed_timestamp(doc["ledger"]["source_revision"]["updated_at"])
    eg.require(source_time is not None and source_time <= observed)
    for event in doc["events"]:
        event_time = loop_yaml._parsed_timestamp(event["occurred_at"])
        eg.require(event_time is not None and event_time <= observed)
    history(doc["events"], history_sha, frame["receipts"])
    nodes = view["result"]
    eg.require(isinstance(frame["tasks"], dict) and frame["tasks"].keys() == nodes.keys()
               and 0 < len(nodes) <= LIMIT)
    graph = eg.Graph(frame["evidence"])
    for target in graph.targets.values():
        for k, v in target["binding"].items():
            if k in {"repo", "diff", "policy"}:
                eg.require(v == frame[k])
            if k in {"revision", "head"}:
                eg.require(v == eg.digest(frame["head"]))
    expired = set()
    if recovery is not None:
        packet, tail = recovery
        deadlines = packet["deadlines"]
        eg.require(isinstance(deadlines, dict) and deadlines.keys() == graph.targets.keys())
        expired = {key for key, value in deadlines.items() if value is not None and instant(value) <= now}
    evidence = assess(graph, expired=expired)
    originals = {t["id"]: t for t in manifest["tasks"]}
    rows, busy = {}, {}
    for name, node in nodes.items():
        eg.require(eg.ID.fullmatch(name))
        resources = paths(definitions[name], originals[name])
        row = inspect_task(frame["tasks"][name], node, resources, graph, evidence,
                           review_task=originals[name].get("kind") == "review")
        rows[name] = row
        if node["owner"] or node["status"] in ACTIVE:
            busy[name] = row

    parents, _, order = task_graph.topology(definitions)
    unsatisfied = set()
    if recovery is not None:
        import task_recovery
        bindings = task_recovery.definition_digests(originals, frame["manifest"])
        unsatisfied, report = task_recovery.prepare(
            packet, frame, nodes, rows, busy, parents, tail,
            eg.digest(doc["ledger"]["objective_id"]), expired, bindings)
    else:
        for name in order:
            node, row = nodes[name], rows[name]
            if (node["status"] not in {"done", "accepted"} or row["gaps"]
                    or set(node["reasons"]) - {"state:done", "state:accepted"}
                    or any(p in unsatisfied for p in parents[name])):
                unsatisfied.add(name)
    slots, budget = remaining(frame["slots"]), remaining(frame["budget"])
    if slots is not None:
        eg.require(frame["slots"][2] >= len(busy))
    external = frame["external"]
    if external is None:
        slots = None
    else:
        for index, item in enumerate(eg.bounded(external, LIMIT)):
            eg.exact(item, "role paths locks")
            eg.require(item["role"] in ("reader", "writer", "reviewer"))
            names = eg.bounded(item["paths"], 32)
            eg.require(all(isinstance(v, str) and len(v) <= 1024 for v in names))
            locks = eg.bounded(item["locks"], 32)
            eg.require(all(isinstance(k, str) and eg.ID.fullmatch(k) for k in locks))
            busy[f"external/{index}"] = dict(role=item["role"], paths=paths({"scope": names}, {}),
                                              locks={k.lower() for k in locks})
        if slots is not None:
            eg.require(frame["slots"][2] == len(busy))
    selected, result = [], {}
    for name in sorted(nodes):
        node, row = nodes[name], rows[name]
        blocked, unknown, later = row["blocked"], row["unknown"], set()
        unmet = sorted(unsatisfied.intersection(parents[name]))
        if unmet:
            blocked.add("prerequisite")
        occupied = sorted(k for k, other in busy.items() if other is not row and intersects(row, other))
        competing = [k for k in selected if intersects(row, rows[k])]
        before = [slots, budget]
        if occupied:
            blocked.add("occupied")
        if competing:
            later.add("competition")
        if slots is None or budget is None:
            unknown.add("capacity")
        elif slots < 1 or budget < 1 or (row["cost"] is not None and row["cost"] > budget):
            later.add("capacity")
        status = node["status"]
        if status in task_graph.FINAL:
            state = "closed"
        elif status in ACTIVE:
            state = "active"
        elif blocked:
            state = "blocked"
        elif unknown:
            state = "unknown"
        elif later:
            state = "defer"
        else:
            state = "selected"
            selected.append(name)
            slots -= 1
            budget -= row["cost"]
        result[name] = dict(state=state, role=row["role"], reasons=sorted(blocked | unknown | later),
                            source="snapshot#/tasks/" + name, references=node["references"],
                            cost=row["cost"], criteria=row["criteria"], next_checks=row["next_checks"],
                            occupied=occupied,
                            unmet=unmet, competing=competing, before=before, after=[slots, budget])
    output = dict(version=VERSION, advisory_only=True, authorization_granted=False, parallel_safe=False,
                runtime_verified=False, selected=selected, tasks=result,
                slots_left=slots, budget_left=budget, snapshot=eg.digest(frame))
    if recovery is not None:
        for name, operation in packet["pending"].items():
            result[name]["pending_operation"] = operation
        task_recovery.decisions(report, packet["before"], result, bindings)
        report["invalidated"] = {
            k: dict(criteria=row["criteria"], reasons=sorted(row["gaps"]))
            for k, row in rows.items() if row["gaps"]
        }
        output.update(version=task_recovery.VERSION, recovery=report)
    return output
