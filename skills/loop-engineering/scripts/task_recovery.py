"""Pure replay for pinned recovery scenarios. No execution or authorization."""
from collections import defaultdict

import evidence_graph as eg
import task_coordination as tc
import task_graph

VERSION = "loop-recovery/v2"
require = eg.require


def identifier(value):
    require(isinstance(value, str) and eg.ID.fullmatch(value))
    return value


def replay(events, cutoff):
    """One ordered history. A readback covers the latest outstanding attempt."""
    seen, operations, identities, workers = {}, {}, {}, {}
    receipts = set()
    occupied = {}
    previous = None
    for event in eg.bounded(events, 10000):
        eg.exact(event, "id sequence at task kind data")
        key = identifier(event["id"])
        fingerprint = eg.digest(event)
        if key in seen:
            require(seen[key] == fingerprint)
            continue
        require(tc.number(event["sequence"]) == len(seen) + 1)
        instant = tc.instant(event["at"])
        require((previous is None or previous <= instant) and instant <= cutoff)
        previous = instant
        seen[key] = fingerprint
        task = identifier(event["task"])
        kind, data = event["kind"], event["data"]
        if kind != "attempt":
            eg.sha(data["receipt"])
            require(data["receipt"] not in receipts)
            receipts.add(data["receipt"])
        if kind in ("attempt", "readback"):
            eg.exact(data, "operation destination subject target intent content members" +
                     (" attempt outcome receipt completed" if kind == "readback" else ""))
            op = identifier(data["operation"])
            identity = tuple(data[f] for f in ("destination", "subject", "target", "intent", "content"))
            for value in identity:
                eg.sha(value)
            members = eg.bounded(data["members"], 128)
            require(members and members == sorted(set(map(identifier, members))))
            require(identities.setdefault(identity, op) == op)
            prior = operations.get(op)
            if prior:
                require(prior[:2] == (task, identity) and prior[4] == members)
            if kind == "attempt":
                require(not prior or prior[3] == "absent")
                operations[op] = (task, identity, key, "unknown", members, [])
            else:
                require(prior and prior[2] == data["attempt"] and prior[3] in ("unknown", "partial"))
                require(data["outcome"] in ("success", "partial", "absent", "unknown"))
                completed = eg.bounded(data["completed"], len(members))
                require(completed == sorted(set(map(identifier, completed))))
                # Unknown reports add no evidence and cannot erase an earlier confirmation.
                if data["outcome"] == "unknown":
                    require(not completed)
                    completed = prior[5]
                require(set(prior[5]) <= set(completed) <= set(members))
                if data["outcome"] == "success":
                    require(completed == members)
                elif data["outcome"] == "partial":
                    require(0 < len(completed) < len(members))
                elif data["outcome"] == "absent":
                    require(not completed)
                operations[op] = (*prior[:3], data["outcome"], members, completed)
            continue
        lost = kind in ("lost", "timeout", "interrupted")
        extra = " paths locks" if lost else " successor" if kind == "handoff" else ""
        eg.exact(data, "owner receipt" + extra)
        owner = identifier(data["owner"])
        prior = workers.get(task)
        if lost:
            paths = eg.bounded(data["paths"], 32)
            require(all(isinstance(path, str) and len(path) <= 1024 for path in paths))
            locks = eg.bounded(data["locks"], 32)
            occupied[task] = (tc.paths({"scope": paths}, {}),
                              {identifier(lock).lower() for lock in locks})
            require(not prior or prior == ("handoff", owner))
        else:
            required = {"stopped": "lost", "observed": "stopped", "handoff": "observed"}
            require(kind in required and prior == (required[kind], owner))
            if kind == "handoff":
                require(identifier(data["successor"]) != owner)
                owner = data["successor"]
                del occupied[task]
        workers[task] = ("lost" if kind in ("timeout", "interrupted") else kind, owner)
    return list(seen.values()), operations, workers, occupied


def dependencies(facts):
    return task_graph.topology({k: {"dependencies": v["parents"]} for k, v in facts.items()})


def propagate(facts, changed, unsatisfied):
    parents, _, order = dependencies(facts)
    visited = []
    for name in order:
        if name in changed:
            visited.append(name)
            unsatisfied.discard(name)
            if facts[name]["pending"] or any(p in unsatisfied for p in parents[name]):
                unsatisfied.add(name)
    return visited


def recalculate(old, current):
    facts = current["facts"]
    previous = old["facts"] if old else {}
    require(type(previous) is dict and len(previous) <= tc.LIMIT)
    for name, item in previous.items():
        identifier(name)
        eg.exact(item, "parents pending signature")
        eg.sha(item["signature"])
        require(type(item["pending"]) is bool)
        if not item["pending"]:
            require(name in old["original_roles"])
        for parent in eg.bounded(item["parents"], tc.LIMIT):
            identifier(parent)
    # Reconstruct old dependency state, never trust supplied eligibility.
    unsatisfied = set()
    propagate(previous, previous, unsatisfied)
    changed = {k for k in previous.keys() | facts.keys() if previous.get(k) != facts.get(k)}
    reasons = ["initial"] if not old else sorted(
        k for k, v in current["global"].items() if old["global"][k] != v)
    if reasons:
        changed.update(facts)
    children = defaultdict(set)
    for graph in (previous, facts):
        for name, row in graph.items():
            for parent in row["parents"]:
                children[parent].add(name)
    queue = list(changed)
    while queue:
        for child in children[queue.pop()] - changed:
            changed.add(child)
            queue.append(child)
    unsatisfied.intersection_update(facts)
    visited = propagate(facts, changed, unsatisfied)
    if not reasons:
        reasons = ["dependency-change" if changed else "unchanged"]
    return unsatisfied, dict(recomputed=visited, dependency_reused=sorted(facts.keys() - changed),
                             reasons=reasons,
                             removed=sorted(previous.keys() - facts.keys()),
                             mode="full" if len(visited) == len(facts) else "local",
                             baseline_nodes=len(previous), global_nodes=len(facts))


def definition_digests(originals, manifest_sha):
    """Bind complete task definitions, including fields omitted from the graph projection."""
    def json_keys(value):
        if isinstance(value, dict):
            return all(isinstance(k, str) and json_keys(v) for k, v in value.items())
        return not isinstance(value, list) or all(json_keys(v) for v in value)

    result = {}
    for name, task in originals.items():
        try:
            if json_keys(task):
                result[name] = eg.digest(["task", task])
                continue
        except (TypeError, ValueError):
            pass
        # YAML dates and non-string mapping keys cannot be bound losslessly as JSON.
        result[name] = eg.digest(["manifest", manifest_sha])
    return result


def decisions(report, previous, tasks, bindings):
    """Keep dependency work counters separate from observable decision changes."""
    current = {name: eg.digest([bindings[name], row]) for name, row in tasks.items()}
    prior = previous["decisions"] if previous else {}
    report["checkpoint"]["decisions"] = current
    report["affected"] = sorted(k for k in prior.keys() | current.keys() if prior.get(k) != current.get(k))
    report["retained"] = sorted(current.keys() - set(report["affected"]))


def validate_roles(roles, names):
    require(type(roles) is dict and roles.keys() <= names)
    require(all(role in ("reader", "writer", "reviewer") for role in roles.values()))


def prepare(packet, frame, nodes, rows, busy, parents, tail, objective, expired, bindings):
    eg.exact(packet, "version snapshot before events deadlines pending original_roles")
    require(packet["version"] == VERSION and packet["snapshot"] == eg.digest(frame))
    observed = tc.instant(frame["observed"])
    hashes, operations, workers, occupied = replay(packet["events"], observed)
    eg.sha(tail)
    require(tail == eg.digest(hashes))
    closed = {name for name, node in nodes.items() if node["status"] in {"done", "accepted"}}
    original = packet["original_roles"]
    validate_roles(original, closed)
    require(original.keys() == closed)
    old = packet["before"]
    if old is not None:
        eg.exact(old, "version repo objective snapshot observed count tail global facts decisions original_roles")
        require(old["version"] == VERSION and old["repo"] == frame["repo"])
        require(old["objective"] == objective)
        eg.sha(old["snapshot"])
        eg.exact(old["global"], "head diff policy slots budget external evidence")
        for digest in old["global"].values():
            eg.sha(digest)
        require(type(old["facts"]) is dict)
        require(isinstance(old["decisions"], dict) and old["decisions"].keys() == old["facts"].keys())
        prior = old["original_roles"]
        validate_roles(prior, old["facts"].keys())
        # A continuing result cannot acquire a new origin at handoff.
        require(all(original[k] == prior[k] for k in closed & prior.keys()))
        for digest in old["decisions"].values():
            eg.sha(digest)
        count = tc.number(old["count"])
        require(count <= len(hashes) and eg.digest(hashes[:count]) == old["tail"])
        require(tc.instant(old["observed"]) <= observed)
        for event in packet["events"]:
            if event["sequence"] > count:
                require(tc.instant(event["at"]) >= tc.instant(old["observed"]))
    holds = defaultdict(set)
    pending_ops = packet["pending"]
    require(type(pending_ops) is dict and pending_ops.keys() <= rows.keys())
    for task, op in pending_ops.items():
        require(identifier(op) in operations and operations[op][0] == task)
    for op, (task, _, _, outcome, _, _) in operations.items():
        if outcome == "success" and (task not in rows or (
                task in pending_ops and pending_ops[task] != op)):
            continue
        if outcome != "absent":
            require(task in rows)
            holds[task].add("operation-" + outcome)
    for task, (stage, owner) in workers.items():
        # Closed results have their own verified origin, even when an ID is reused.
        if stage == "handoff" and (task not in rows or (task in closed and not nodes[task]["owner"])):
            continue
        require(task in rows and rows[task]["role"] == "writer")
        if nodes[task]["owner"]:
            require(nodes[task]["owner"] == owner)
        if stage != "handoff":
            holds[task].add("await-handoff")
            # A missing worker still occupies one writer slot, even after expiry.
            paths, locks = occupied[task]
            row = rows[task]
            row["paths"] = paths | row["paths"] if paths and row["paths"] else None
            row["locks"].update(locks)
            busy[task] = row
    facts = {}
    for name, row in rows.items():
        row["blocked"].update(holds[name])
        node = nodes[name]
        if name in closed:
            if original[name] != row["role"]:
                row["blocked"].add("original-role")
                row["gaps"].add("original-role")
            # Reconfirm the original role, not capacity for a new assignment.
            conditions = {"qualified", "review-role", "independent", "read_only"}
            row["gaps"].update(conditions & (row["blocked"] | row["unknown"]))
        # Explicit remaining work can be considered again, but cannot count as done.
        outstanding = name in pending_ops and operations[pending_ops[name]][3] != "success"
        if outstanding and node["status"] in {"done", "accepted"}:
            row["blocked"].add("outstanding-operation")
        pending = bool(outstanding or holds[name] - {"operation-success"}
                       or node["status"] not in {"done", "accepted"}
                       or row["gaps"] or set(node["reasons"]) - {"state:done", "state:accepted"})
        facts[name] = dict(parents=parents[name], pending=pending,
                           signature=eg.digest([bindings[name], frame["tasks"][name], node, sorted(holds[name]),
                                                row["criteria"], sorted(row["paths"] or [])]))
    shared = {k: frame[k] for k in ("head", "diff", "policy", "slots", "budget", "external", "evidence")}
    checkpoint = dict(version=VERSION, repo=frame["repo"], objective=objective, snapshot=packet["snapshot"],
                      original_roles=dict(original), observed=frame["observed"], count=len(hashes), tail=tail, facts=facts)
    checkpoint["global"] = {k: eg.digest(v) for k, v in shared.items()}
    unsatisfied, report = recalculate(old, checkpoint)
    report.update(checkpoint=checkpoint, operations={k: v[3] for k, v in operations.items()},
                  completed={k: v[5] for k, v in operations.items()},
                  expired=sorted(map(eg.digest, expired)),
                  workers={k: v[0] for k, v in workers.items()},
                  readback=sorted(k for k, v in operations.items() if v[3] in ("unknown", "partial")))
    return unsatisfied, report
