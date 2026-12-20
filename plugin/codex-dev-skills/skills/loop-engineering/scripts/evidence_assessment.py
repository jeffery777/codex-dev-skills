"""Assess consistency of supplied snapshots only. Never authorize an action."""
from evidence_graph import execution, digest

PRIORITY = ("OPEN", "FAILED", "CONFLICT", "REVIEW_REQUIRED", "STALE", "UNKNOWN",
            "NOT_RUN", "PARTIAL", "NONE", "MISSING", "DEPENDENCY")


def result(reasons):
    return next((code for code in PRIORITY if code in reasons), "MATCH")


def coverage(expected, actual):
    if actual is None or expected["domain"] != actual["domain"]:
        return "UNKNOWN"
    members = set(expected["members"])
    intersection = members.intersection(actual["members"])
    if not intersection:
        return "NONE"
    return "FULL" if members == intersection else "PARTIAL"


def inspect_receipt(graph, key):
    item = graph.receipts[key]
    goal = graph.targets[item["target"]]
    source = item["source"]
    native = item["state"]
    status = execution(item)
    scope = coverage(goal["scope"], item["scope"])
    unknown = (not graph.authorized_source(item) or
               (source in ("review", "merge", "scan") and not item["independent"]))
    changed = sorted(k for k, v in goal["binding"].items() if item["binding"][k] != v)
    stale = bool(changed or graph.back[key].get("invalidates"))
    validity = "STALE" if stale else "UNKNOWN" if unknown else "VALID"
    reasons = set()
    if stale:
        reasons.add("REVIEW_REQUIRED" if source == "merge" else "STALE")
    if unknown:
        reasons.add("UNKNOWN")
    if scope != "FULL":
        reasons.add(scope)
    if status == "FAIL":
        reasons.add("FAILED")
    if status == "NOT_RUN":
        reasons.add("NOT_RUN")
    if native == "REVIEW_REQUIRED":
        reasons.add("REVIEW_REQUIRED")
    applicability = "REQUIRED"
    if native == "NOT_APPLICABLE":
        waiver = item["waiver"]
        if (waiver["policy"] == goal["binding"]["policy"]
                and waiver["scope"] == digest(goal["scope"]) and not waiver["reason"] == "0"*64):
            applicability = "NOT_APPLICABLE"
            reasons.discard("NOT_RUN")
        else:
            reasons.add("UNKNOWN")
    elif source == "scan" and item["scan"] != {
        "capability": "available", "access": "granted", "progress": "completed"
    }:
        reasons.add("NOT_RUN")
    return dict(native=native, result=status, validity=validity, coverage=scope, changed=changed,
                applicability=applicability, waiver=item["waiver"], scan=item["scan"], source=source, role=item["role"], receipt=digest(item)), reasons


def assess(graph, *, expired=frozenset()):
    """Evaluate the combined dependency DAG once, including replacement edges."""
    issues, details, closed = {}, {}, set()
    for key in graph.sequence:
        outgoing, incoming = graph.out[key], graph.back[key]
        reasons = {"EXPIRED", "STALE"} if key in expired else set()
        for parent in outgoing.get("depends_on", ()):
            if issues[parent]:
                reasons.update(issues[parent])
                reasons.add("DEPENDENCY")
        kind = graph.nodes[key]
        if kind in ("gate", "requirement") and not outgoing.get("depends_on"):
            reasons.add("MISSING")
        if kind in ("task", "change", "artifact", "revision"):
            reasons.add("UNKNOWN")
        if kind == "disposition":
            decision = graph.decisions.get(key)
            if not decision or graph.expected_decisions.get(decision["issue"]) != (decision["source"], digest(decision)):
                reasons.add("UNKNOWN")
        inherited = reasons.copy()
        decisions = incoming.get("resolves", ())
        resolved = len(decisions) == 1 and not issues[next(iter(decisions))]
        if kind == "finding":
            if not resolved:
                reasons.add("OPEN")
            elif not reasons:
                closed.add(key)
        if key in graph.receipts:
            receipt, current = inspect_receipt(graph, key)
            details[key] = receipt
            reasons.update(current)
            if receipt["role"] == "history" and receipt["result"] != "FAIL":
                reasons.add("MISSING")
            replacements = incoming.get("supersedes", ())
            if len(replacements) > 1:
                reasons.add("CONFLICT")
            elif replacements and resolved and graph.authorized_source(graph.receipts[key]):
                new = next(iter(replacements))
                if (not issues[new] and details[new]["result"] == "PASS"
                        and details[new]["validity"] == "VALID" and details[new]["coverage"] == "FULL"
                        and coverage(graph.receipts[key]["scope"] or {"domain": None},
                                     graph.receipts[new]["scope"]) == "FULL"):
                    closed.add(key)
                    reasons = inherited
        if key in graph.targets:
            active, outcomes = [], set()
            exemption = False
            for proof in incoming.get("covers", ()):
                item = graph.receipts[proof]
                if item["role"] == "history":
                    if execution(item) == "FAIL":
                        reasons.update(issues[proof])
                    continue
                active.append(proof)
                exemption |= details[proof]["applicability"] == "NOT_APPLICABLE"
                outcomes.add(item["state"] if item["waiver"] else details[proof]["result"])
                reasons.update(issues[proof])
            if exemption and not reasons:
                details[key] = {"applicability": "NOT_APPLICABLE"}
            if not active:
                reasons.add("MISSING")
            if len(outcomes) > 1:
                reasons.add("CONFLICT")
        issues[key] = reasons
    rows = {key: {"reason": result(reasons), "causes": sorted(reasons),
                  "closed": key in closed and not reasons, **details.get(key, {})}
            for key, reasons in issues.items()}
    for row in rows.values():
        if not row["causes"] and row.get("applicability") == "NOT_APPLICABLE":
            row["reason"] = "NOT_APPLICABLE"
    return rows


def observations(graph):
    """Unknown freshness persists with or without a matching local node."""
    return {key: {"source": kind, "role": role, "validity": "UNKNOWN",
                  "mapped": key in graph.mappings}
            for key, (kind, role, _) in graph.observed.items()}
