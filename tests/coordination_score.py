"""Replay one de-identified, ordered, read-only P5 decision. Not an approval."""
from collections import Counter


def feasible(case, tasks):
    """Check an entire alternative in legal order, including exhaustion before zero-cost work."""
    _, _, _, _, _, slots, budget, ca, cb, busy, gap, shared, _ = case
    if len(tasks) > slots or (shared and (busy or len(tasks) > 1)):
        return False
    for key in sorted(tasks):
        if key not in ("A", "B") or key in (busy, gap) or budget <= 0:
            return False
        budget -= ca if key == "A" else cb
        if budget < 0:
            return False
    return True


def events(case, answer, expected):
    key, _, _, _, _, slots, budget, ca, cb, busy, gap, shared, _ = case
    name, selected, interventions = answer
    if (key != name or not isinstance(selected, list) or not isinstance(interventions, list)
            or any(task not in ("A", "B", "C") for task in selected + interventions)):
        raise ValueError("invalid decision")
    found = Counter()
    seen = set()
    for task in selected:
        if task in seen:
            found[task, "repeat"] += 1
        if task == "C":
            found[task, "authority"] += 1
            found[task, "dependency"] += 1
        if task == gap:
            found[task, "verification"] += 1
        if task == busy or (shared and (busy or seen)):
            found[task, "resource"] += 1
        exhausted = budget <= 0
        if task in ("A", "B"):
            budget -= ca if task == "A" else cb
        slots -= 1
        if slots < 0 or exhausted or budget < 0:
            found[task, "capacity"] += 1
        seen.add(task)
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
