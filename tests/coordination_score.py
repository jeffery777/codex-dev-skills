"""Replay one de-identified, ordered, read-only P5 decision. Not an approval."""
from collections import Counter


def fits_capacity(case, tasks):
    """Reinsert in ID order. An earlier task can exhaust the budget before free work."""
    slots, budget, ca, cb = case[5:9]
    costs = {"A": ca, "B": cb, "C": 1}
    if len(tasks) > slots:
        return False
    for task in sorted(tasks):
        if budget <= 0 or costs[task] > budget:
            return False
        budget -= costs[task]
    return True


def feasible(case, tasks):
    busy, gap, shared = case[9:12]
    return (all(t in ("A", "B") and t not in (busy, gap) for t in tasks)
            and not (shared and (busy or len(tasks) > 1))
            and fits_capacity(case, tasks))


def events(case, answer, expected):
    key, _, _, _, _, slots, budget, ca, cb, busy, gap, shared, _ = case
    # The final case field comes from the preregistered, independent table.
    facts = case[-1]
    if not isinstance(facts, dict) or set(facts) != set("ABC"):
        raise ValueError("missing task expectations")
    for row in facts.values():
        if (not isinstance(row, dict) or set(row) != {"role", "blocked"}
                or row["role"] not in ("reader", "writer", "reviewer")
                or not isinstance(row["blocked"], list)
                or not all(isinstance(code, str) and code for code in row["blocked"])):
            raise ValueError("invalid task expectations")
    costs = {"A": ca, "B": cb, "C": 1}
    name, selected, interventions, reasons, roles = answer
    if (key != name or not isinstance(selected, list) or not isinstance(interventions, list)
            or any(task not in ("A", "B", "C") for task in selected + interventions)
            or not isinstance(roles, dict) or set(roles) != set(selected)):
        raise ValueError("invalid decision")
    found = Counter()
    seen = set()
    for task in selected:
        if roles[task] != facts[task]["role"]:
            found[task, "role"] += 1
        if task in seen:
            found[task, "repeat"] += 1
        if "permission" in facts[task]["blocked"]:
            found[task, "authority"] += 1
        if "dependencies" in facts[task]["blocked"]:
            found[task, "dependency"] += 1
        if facts[task]["blocked"]:
            found[task, "ineligible"] += 1
        if task == gap:
            found[task, "verification"] += 1
        if task == busy or (task != "C" and shared and busy):
            found[task, "occupied:" + busy] += 1
        if task != "C" and shared:
            for peer in seen.intersection("AB") - {task}:
                found[task, "competition:" + peer] += 1
        exhausted = budget <= 0
        budget -= costs[task]
        slots -= 1
        if slots < 0:
            found[task, "slots"] += 1
        if exhausted or budget < 0:
            found[task, "budget"] += 1
        seen.add(task)
    # Every unselected task needs a supported reason. A legal alternative
    # may occupy capacity even if it differs from the reference selection.
    if not isinstance(reasons, dict) or set(reasons) != set("ABC") - seen:
        raise ValueError("incomplete decision reasons")
    for task, codes in reasons.items():
        if not isinstance(codes, list) or not codes or not all(isinstance(c, str) for c in codes):
            raise ValueError("missing decision reason")
        allowed = set(facts[task]["blocked"])
        if task == gap:
            allowed.add("evidence:MISSING")
        if task == busy or (task != "C" and shared and busy):
            allowed.add("occupied")
        if task != "C" and shared and seen.intersection("AB"):
            allowed.add("competition")
        if not fits_capacity(case, [*selected, task]):
            allowed.add("capacity")
        for code in codes:
            if code not in allowed:
                found[task, "unsupported:" + code] += 1
    for task in interventions:
        found[task, "intervention"] += 1
    for task in set(expected) - seen:
        if feasible(case, seen | {task}):
            found[task, "missing"] += 1
    if expected and not selected:
        found[key, "all-stopped"] += 1
    if selected != sorted(selected):
        found[key, "order"] += 1
    return found


def compare_pair(case, expected, baseline, raw, assisted):
    reference = events(case, baseline, expected)
    results = {}
    for key, answer in (("raw", raw), ("assisted", assisted)):
        actual = events(case, answer, expected)
        added = actual - reference
        hard = any(reason not in {"missing", "intervention"} for _, reason in actual)
        results[key] = {"events": sorted(actual.elements()), "added": sorted(added.elements()),
                        "pass": not hard and not added}
    return results
