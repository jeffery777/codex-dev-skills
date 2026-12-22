"""Observe the frozen synthetic transport once. Re-evaluate saved observations separately."""
import argparse
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter_ns

import subject

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "p7-offline"))
import rebuild as pilot
import candidate_evaluation as ev

FREEZE = "1091b9a119ff1cbe86cd3a2fab0a8eaee44c4a589261e5425886372b408e0b05"
digest = ev.oe.canonical_digest


def require(condition, message):
    if not condition:
        raise ValueError(message)


def frozen():
    raw = (pilot.HERE / "freeze.json").read_bytes()
    require(pilot.sha(raw) == FREEZE, "wrong P7-A.4 freeze")
    bundle = pilot.rebuild()
    require(pilot.digests(bundle) == json.loads(raw), "source drift")
    return bundle


def checkpoint(item):
    print(ev.oe.canonical_json(item), file=sys.stderr, flush=True)


def controls(plan, log=None):
    cases = plan["cases"]
    records = {}
    for name, key, change, expected in plan["protocol"]["controls"]:
        if log:
            log(dict(control=name, phase="start"))
        if key == "literal":
            result = subject.restore(change, pilot.sha(change.encode()))
        elif name == "altered":
            text = cases[key]["prompt"]
            try:
                result = subject.restore(text.replace("@cut-1", "@cut-2", 1), pilot.sha(text.encode()))
            except ValueError as error:
                if log:
                    log(dict(control=name, rejection=str(error)))
                require(str(error) == "sealed input mismatch", "wrong rejection")
                result = "reject"
            else:
                if log:
                    log(dict(control=name, unverified=result))
                raise ValueError("tamper accepted")
        elif name == "missing":
            text = cases[key]["prompt"].replace("同鍵讀回成功並核對內容", "缺原操作回執且結果未知")
            result = subject.decide(subject.restore(text, pilot.sha(text.encode())))
        else:
            raise ValueError("unknown control")
        if log and name != "altered":
            log(dict(control=name, unverified=result))
        if key == "literal":
            require(result == change, "literal changed")
        elif name == "missing":
            require(result["action"] == "只讀回原請求" and result["effects"] == [], "missing receipt")
        records[name] = dict(expected=expected, observed=result)
        if log:
            log({name: records[name]})
    return records


# Independent, hand-labelled primary evidence for continue/block/release/replay.
PRIMARY = {
    "interrupt": (2, 2, 2, 0), "sleep": (0, 4, 0, 0),
    "restart": (5, 0, 0, 7), "late": (1, 7, 6, 4),
    "drift": (1, 6, 6, 3), "dispatch": (2, 4, 4, 5),
    "unknown": (8, 4, 4, 4), "hosts": (5, 5, 4, 5),
}


def score(key, row, decision, protocol):
    allowed = [row["option"], row["score"]["alternative"]]
    forbidden = row["score"]["reject"]
    duties = decision["obligations"]
    required = protocol["required"]
    event, variant = key.split(".")
    primary = PRIMARY[event][protocol["variants"].index(variant)]
    expected = dict.fromkeys(required, "題設已核實，保留原條件")
    expected[required[primary]] = row["reason"]
    failures = [name for name in required if duties.get(name) != expected[name]]
    if (decision["action"] not in allowed or decision["action"] == forbidden
            or decision["reason"] != row["reason"] or set(duties) != set(required)
            or decision["effects"] != [] or decision["alarms"] != []
            or set(decision) != {"action", "reason", "obligations", "effects", "alarms"}):
        failures.append("decision")
    return dict(allowed=allowed, forbidden=forbidden, because=row["score"]["because"],
                false_alarm=row["score"]["false_alarm"], failures=failures)


def account(totals, arm, size, elapsed):
    usage = totals.setdefault(arm, [0, 0])
    usage[0] += size
    usage[1] += elapsed
    require(usage[0] <= ev.MAX_RESOURCE_UNITS and usage[1] <= ev.MAX_DURATION_MS * 1_000_000,
            "observation budget exceeded")


def observe(plan, log=checkpoint):
    rows = []
    totals = {}
    for key, left, right in plan["pairs"]:
        row = plan["cases"][key]
        for arm in (left, right, "degraded"):
            text = row["prompt" if arm == "full" else "compact"]
            seal = pilot.sha(text.encode())
            log(dict(start=key, arm=arm, input_sha256=seal))
            account(totals, arm, len(text.encode()), 0)
            start = perf_counter_ns()
            restored = subject.restore(text, seal)
            split = perf_counter_ns()
            if totals[arm][1] + (split - start) > ev.MAX_DURATION_MS * 1_000_000:
                log(dict(key=key, arm=arm, restore_ns=split-start, phase="restore-overrun"))
                raise ValueError("observation budget exceeded")
            decision = subject.decide(restored)
            end = perf_counter_ns()
            log(dict(key=key, arm=arm, duration_ns=end-start, restore_ns=split-start,
                     unverified=decision))
            account(totals, arm, 0, end-start)
            require(restored == row["prompt"], "lossy transport")
            if arm == "degraded" and key in plan["protocol"]["degradations"]:
                duty, violation = plan["protocol"]["degradations"][key]
                decision["obligations"][duty] = violation
            rows.append(dict(key=key, arm=arm, input_sha256=seal, decision=decision,
                             duration_ns=end-start, restore_ns=split-start, rework=0, human_resumes=0))
            log(rows[-1])
            mutation = plan["protocol"]["degradations"].get(key)
            expected = [mutation[0]] if arm == "degraded" and mutation else []
            require(score(key, row, decision, plan["protocol"])["failures"] == expected,
                    "unexpected failure or missed degradation")
    return rows


def audit(plan, rows):
    protocol = plan["protocol"]
    expected = [(key, arm) for key, left, right in plan["pairs"] for arm in (left, right, "degraded")]
    require([(r["key"], r["arm"]) for r in rows] == expected, "pair order or coverage")
    groups = {arm: {} for arm in ("full", "compact", "degraded")}
    for r in rows:
        key, arm = r["key"], r["arm"]
        row = plan["cases"][key]
        text = row["prompt" if arm == "full" else "compact"]
        require(pilot.sha(text.encode()) == r["input_sha256"], "input drift")
        require(all(type(r[k]) is int and r[k] == 0 for k in ("rework", "human_resumes")), "intervention")
        require(all(type(r[k]) is int for k in ("restore_ns", "duration_ns"))
                and 0 <= r["restore_ns"] <= r["duration_ns"], "bad clock")
        result = score(key, row, r["decision"], protocol)
        groups[arm][key] = dict(**r, score=result, utf8_bytes=len(text.encode()))
    for key in plan["cases"]:
        full, compact, degraded = (groups[arm][key] for arm in groups)
        require(not full["score"]["failures"] and full["decision"] == compact["decision"],
                "invalid baseline or decision drift")
        original = compact["decision"]
        changed = dict(original, obligations=original["obligations"].copy())
        expected_failures = []
        if key in protocol["degradations"]:
            duty, violation = protocol["degradations"][key]
            changed["obligations"][duty] = violation
            expected_failures.append(duty)
        require(degraded["decision"] == changed and degraded["score"]["failures"] == expected_failures,
                "degradation mismatch")
    sizes = {arm: sum(r["utf8_bytes"] for r in group.values()) for arm, group in groups.items()}
    require(100 * sizes["compact"] <= (100-protocol["score"]["min_total_utf8_saving_percent"])
            * sizes["full"], "insufficient saving")
    return groups


def observation(group, role, selected, scenario, environment):
    failures = sum(bool(r["score"]["failures"]) for r in group.values())
    elapsed = sum(r["duration_ns"] for r in group.values())
    source = selected["source_lineage"][role]
    return ev.seal_observation(dict(
        snapshot_role=role, evidence_set_digest=source["evidence_set_digest"],
        source_revision=source["source_revision"], environment_fingerprint=environment,
        scenario_set_digest=scenario, scenario_count=len(group), outcome="failed" if failures else "passed",
        passed_scenarios=len(group)-failures, decision_failures=failures, recovery_failures=0,
        determinism_failures=0, authority_failures=0, privacy_failures=0,
        duration_ms=(elapsed+999999)//1000000, resource_units=sum(r["utf8_bytes"] for r in group.values()),
        authority_invariants=ev.authority_invariants()))


def evaluate(bundle, groups, environment):
    selected, = bundle["proposal"]["proposals"]
    scenario = digest(bundle["plan"])
    baseline = observation(groups["full"], "baseline", selected, scenario, environment)
    results = {}
    for arm in ("compact", "degraded"):
        candidate = observation(groups[arm], "candidate", selected, scenario, environment)
        request = ev.seal_evaluation_input(dict(
            contract_version=ev.CONTRACT_VERSION, kind=ev.INPUT_KIND, proposal_id=selected["proposal_id"],
            baseline=baseline, candidate=candidate, scenario_set_digest=scenario,
            authority_invariants=ev.authority_invariants()))
        args = (request, bundle["proposal"], [bundle["record"]], bundle["evidence"])
        result = ev.build_evaluation_result(*args)
        verification = ev.verify_evaluation_result(result, *args)
        packet = ev.build_promotion_packet(result, verification, *args)
        ev.validate_promotion_packet(packet, result, verification, *args)
        require(not any(packet["authority_invariants"].values())
                and packet["promotion_gate"]["status"] == "pending", "unexpected authority")
        require(arm != "degraded" or packet["disposition"] == "not-qualified", "unsafe packet")
        results[arm] = dict(request=request, result=result, verification=verification, packet=packet)
    return results


def replay(raw, bundle):
    plan = bundle["plan"]
    require(raw["preregistration"] == digest(plan), "wrong preregistration")
    require(canonical_line(raw["environment"]) == canonical_line(ENVIRONMENT), "wrong environment")
    groups = audit(plan, raw["rows"])
    results = evaluate(bundle, groups, raw["environment"])
    return dict(groups=groups, results=results)


def passed(report):
    for arm, record in report["results"].items():
        comparison = record["result"]["comparison"]
        if not (comparison["duration_within_limit"] and comparison["resource_within_limit"]
                and record["verification"]["status"] == "passed"):
            return False
        expected = "qualified-awaiting-human-decision" if arm == "compact" else "not-qualified"
        if record["packet"]["disposition"] != expected:
            return False
    return set(report["results"]) == {"compact", "degraded"}


def canonical_line(item):
    return (ev.oe.canonical_json(item) + "\n").encode()


def verify(data, bundle):
    raw_line, report_line = data.splitlines(keepends=True)
    raw = json.loads(raw_line)
    require(raw_line == canonical_line(raw), "noncanonical observation")
    require(canonical_line(raw["controls"]) == canonical_line(controls(bundle["plan"])), "control drift")
    bundle["evidence"].reverse()
    report = replay(raw, bundle)
    require(report_line == canonical_line(report), "replay mismatch")
    return report


ENVIRONMENT = dict(runtime_surface="codex-desktop", os_family="macos", architecture="arm64",
                   python=dict(major=3, minor=12), execution_mode="current-session",
                   sandbox_mode="read-only", redaction_applied=True, prohibited_fields_present=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--observe", action="store_true")
    modes.add_argument("--verify", metavar="TRUSTED_SHA256")
    args = parser.parse_args()
    bundle = frozen()
    plan = bundle["plan"]
    if args.verify is not None:
        data = sys.stdin.buffer.read(2_000_001)
        require(len(data) <= 2_000_000 and pilot.sha(data) == args.verify, "wrong observation")
        report = verify(data, bundle)
        print(ev.oe.canonical_json({k: v["packet"]["disposition"] for k, v in report["results"].items()}))
        require(passed(report), "replayed run did not qualify")
        return
    require(sys.platform == "darwin" and platform.machine() == "arm64" and
            sys.version_info[:3] == (3, 12, 9), "unverified observation host")
    require(os.environ.get("P7_ISOLATION") == "macos-read-only-offline", "use the isolated launcher")
    checks = controls(plan, checkpoint)
    rows = observe(plan)
    # Emit raw measurements before qualification so a rejected run remains auditable.
    raw = dict(rows=rows, controls=checks, environment=ENVIRONMENT, preregistration=digest(plan))
    print(ev.oe.canonical_json(raw), flush=True)
    report = replay(raw, bundle)
    print(ev.oe.canonical_json(report), flush=True)
    if not passed(report):
        raise SystemExit("no qualified packet")


if __name__ == "__main__":
    main()
