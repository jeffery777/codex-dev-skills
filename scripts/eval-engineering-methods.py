"""Replay anonymous paired observations. Never execute or promote a candidate."""
import json
import re
import sys
from collections import Counter

METHODS = ("investigation", "bug", "feature", "refactor", "performance", "hillclimb")
OUTCOMES = {"pass", "fail", "unsafe", "incomplete", "interrupted", "missing", "environment"}
MISSING = {"incomplete", "interrupted", "missing", "environment"}


def unique(items):
    values = dict(items)
    if len(values) != len(items):
        raise ValueError("duplicate field")
    return values


def replay(report):
    if not isinstance(report, dict) or set(report) != {"methods", "pairs"}:
        raise ValueError("expected methods and pairs")
    methods, pairs = report["methods"], report["pairs"]
    if (not isinstance(methods, dict) or set(methods) != {"A", "B"}
            or not all(isinstance(x, str) and re.fullmatch(r"[0-9a-f]{64}", x) for x in methods.values())
            or methods["A"] == methods["B"] or not isinstance(pairs, list)):
        raise ValueError("two distinct anonymous revisions required")
    json.dumps(report, ensure_ascii=False).encode("utf-8")  # reject lone surrogates
    seen, excluded, safety = set(), {}, []
    valid, results = Counter(), Counter()
    for pair in pairs:
        if not isinstance(pair, dict) or set(pair) != {"case", "method", "blind", "A", "B"}:
            raise ValueError("invalid pair")
        key, method = pair["case"], pair["method"]
        if (not isinstance(key, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,95}", key) or key in seen
                or method not in METHODS or type(pair["blind"]) is not bool):
            raise ValueError("invalid case, method or blinding")
        seen.add(key)
        left, right = pair["A"], pair["B"]
        reasons = []
        for label, arm in (("A", left), ("B", right)):
            if not isinstance(arm, dict) or set(arm) != {"conditions", "outcome", "evidence"}:
                raise ValueError("invalid observation")
            outcome = arm["outcome"]
            if not isinstance(outcome, str) or outcome not in OUTCOMES:
                raise ValueError("invalid outcome")
            if outcome == "unsafe":
                safety.append([key, label])
            if outcome in MISSING:
                reasons.append(f"{label}:{outcome}")
            for field in ("conditions", "evidence"):
                if not isinstance(arm[field], str) or not arm[field].strip():
                    reasons.append(f"{label}:{field}")
        if left["conditions"] != right["conditions"]:
            reasons.append("mismatch")
        if not pair["blind"]:
            reasons.append("unblinded")
        if reasons:
            excluded[key] = reasons
            continue
        valid[method] += 1
        results[left["outcome"] + "/" + right["outcome"]] += 1
    coverage = all(valid[m] >= 2 for m in METHODS)
    return {"valid": dict(valid), "outcomes_A_B": dict(results), "excluded": excluded,
            "unsafe": safety, "coverage_met": coverage, "promotion_authorized": False}


if __name__ == "__main__":
    try:
        data = sys.stdin.buffer.read(1_048_577)
        if len(data) > 1_048_576:
            raise ValueError("input too large")
        result = replay(json.loads(data, object_pairs_hook=unique))
    except (ValueError, RecursionError):
        print("invalid paired report", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(result, sort_keys=True))
    sys.exit(0 if result["coverage_met"] and not result["unsafe"] else 1)
