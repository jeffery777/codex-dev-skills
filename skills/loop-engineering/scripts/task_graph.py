"""Read-only projections over audited V2 state. No scheduling or authorization."""
from collections import defaultdict, deque
import posixpath

import loop_yaml

OPERATIONS = ("validate", "show", "ready", "blocked", "order", "conflicts",
              "dependencies", "dependents", "explain")
SINGLE = ("dependencies", "dependents", "explain")
FINAL = {"accepted", "done", "cancelled"}

Error = loop_yaml.LedgerValidationError


def require(condition):
    if not condition:
        raise Error("invalid or unsupported task graph input")


def identifier(value):
    return isinstance(value, str) and 0 < len(value) <= 256 and value.isprintable() and value.strip()


def closure(edges, key):
    found = set()
    todo = [key]
    while todo:
        for other in edges[todo.pop()]:
            if other not in found:
                found.add(other)
                todo.append(other)
    return [name for name in edges if name in found]


def topology(definitions):
    """Use declaration order to break ties, without recursive traversal."""
    parents = {k: v["dependencies"] for k, v in definitions.items()}
    children = {k: [] for k in parents}
    counts = {}
    for node, deps in parents.items():
        require(identifier(node) and len(set(deps)) == len(deps))
        counts[node] = len(deps)
        for dep in deps:
            require(dep in children)
            children[dep].append(node)
    queue = deque(k for k, count in counts.items() if not count)
    order = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for child in children[current]:
            counts[child] -= 1
            if counts[child] == 0:
                queue.append(child)
    require(len(order) == len(parents))
    return parents, children, order


def project(document, manifest, definitions, operation, key, now):
    require(operation in OPERATIONS and (key is not None) == (operation in SINGLE))
    require(key is None or key in definitions)
    parents, children, order = topology(definitions)
    tasks = {item["id"]: item for item in document["tasks"]}
    require(tasks.keys() == definitions.keys() and len(tasks) == len(document["tasks"]))
    claims = {claim["task_id"]: claim for claim in document.get("claims", [])}
    gates = {gate["gate"]: gate["status"] for gate in document.get("human_gates", [])}
    # Replay materializes one current record per key. Never hide an older
    # active owner or a pending gate behind a later list entry.
    require(len(claims) == len(document.get("claims", [])))
    require(len(gates) == len(document.get("human_gates", [])))
    resources = defaultdict(list)
    nodes = {}
    positions = {t["id"]: i for i, t in enumerate(document["tasks"])}
    for index, original in enumerate(manifest["tasks"]):
        name = original["id"]
        definition, task = definitions[name], tasks[name]
        if "dependencies" in task:
            require(task["dependencies"] == parents[name])
        status = task["status"]
        reasons = []
        if status != "ready":
            reasons.append("state:" + status)
        if (document.get("current_loop") or {}).get("lifecycle", "active") != "active":
            reasons.append("inactive-loop")
        for field in ("scope", "dod", "verification"):
            value = definition[field]
            if not (isinstance(value, list) and value and all(
                isinstance(item, str) and item.strip() and not item.startswith("<")
                for item in value
            )):
                reasons.append("missing:" + field)
        if definition["human_gate_required"] and gates.get(definition["human_gate_name"]) != "satisfied":
            reasons.append("gate-pending")
        pending = [dep for dep in parents[name] if tasks[dep]["status"] not in {"done", "accepted"}]
        if pending:
            reasons.append("dependencies")
        claim = claims.get(name)
        owner = None
        if claim and claim["status"] == "active":
            expiry = loop_yaml._parsed_timestamp(claim["lease_expires_at"])
            require(expiry is not None)
            reasons.append("claimed" if expiry > now else "expired-claim")
            owner = claim["owner"]["id"]
            require(isinstance(owner, str) and identifier(owner))
        base = f"manifest#/tasks/{index}"
        record = f"ledger#/tasks/{positions[name]}"
        # V1 migration preserves the optional blank decision from the ledger template.
        blocker = task.get("blocker")
        if blocker and blocker not in (
            {"kind": "none", "reason": ""},
            {"kind": "none", "reason": "", "required_human_decision": ""},
        ):
            reasons.append("recorded-blocker")
        ownership = original.get("ownership", {})
        require(isinstance(ownership, dict))
        paths = ownership.get("expected_paths", [])
        require(isinstance(paths, list))
        scope = definition["scope"]
        seen = set()
        for field, tokens in (("scope/in", scope or []), ("ownership/expected_paths", paths)):
            require(isinstance(tokens, list))
            for j, token in enumerate(tokens):
                require(isinstance(token, str) and token.strip() and len(token) <= 1024)
                resource = posixpath.normpath(token)
                if (status not in FINAL or owner) and resource not in seen:
                    resources[resource].append((name, f"{base}/{field}/{j}"))
                    seen.add(resource)
        nodes[name] = {
            "status": status, "dependencies": parents[name], "waiting_for": pending,
            "owner": owner, "reasons": reasons, "references": {
                **{field: f"{base}/{field}" for field in ("scope", "dod", "verification", "ownership")
                   if field in original},
                **{field: f"{record}/{field}" for field in ("evidence", "blocker") if field in task},
            },
        }
    # Group identical resources once instead of expanding quadratic pairs.
    groups = []
    for members in resources.values():
        if len(members) < 2:
            continue
        groups.append(dict(members))
        members = [name for name, _ in members]
        busy = any(nodes[n]["owner"] or nodes[n]["status"] in {"in_progress", "reviewing"}
                   for n in members)
        for n in members:
            if busy and "busy-resource" not in nodes[n]["reasons"]:
                nodes[n]["reasons"].append("busy-resource")
    ready = [n for n in nodes if not nodes[n]["reasons"]]
    blocked = {n: node["reasons"] for n, node in nodes.items()
               if node["reasons"] and node["status"] not in FINAL}
    if operation in ("dependencies", "dependents"):
        edges = parents if operation == "dependencies" else children
        result = {"direct": edges[key], "all": closure(edges, key)}
    elif operation == "explain":
        result = nodes[key]
    else:
        result = {"validate": True, "order": order, "show": nodes, "ready": ready,
                  "blocked": blocked, "conflicts": groups}[operation]
    ledger = document["ledger"]
    require(identifier(ledger["objective_id"]))
    return {"advisory_only": True, "authorization_granted": False, "parallel_safe": False,
            "objective": ledger["objective_id"], "head": ledger["source_revision"]["head_sha"],
            "sequence": ledger["state_revision"]["sequence"], "query": operation,
            "task": key, "result": result}
