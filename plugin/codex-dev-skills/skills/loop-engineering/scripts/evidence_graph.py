"""Offline advisory evidence graph. Input trust never confers authority."""
import hashlib
import json
import re
from graphlib import TopologicalSorter, CycleError

VERSION = "loop-evidence-graph/v1"
LIMIT = 32 * 1024 * 1024
ID = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]{0,63}")
SHA = re.compile(r"[0-9a-f]{64}")
SOURCES = {
    "test": "verification", "ci": "verification", "review": "review",
    "merge": "review", "scan": "security", "privacy": "verification",
    "api": "verification", "install": "verification", "release": "release",
    "deploy": "deployment", "platform": "verification",
}
BINDINGS = {
    "merge": "repo pr base head merge_base diff mode dod commands results findings dispositions risk coherence",
    "ci": "repo head environment suite",
    "platform": "repo pr head checks discussions receipt app",
    "install": "revision catalog package environment",
    "release": "revision catalog tag",
    "deploy": "revision catalog environment receipt",
    "api": "revision environment permissions",
    "privacy": "revision destination identity",
    "review": "revision diff policy",
    "scan": "revision diff snapshot policy",
    "test": "repo head environment suite",
}
KINDS = set(SOURCES.values()) | set("requirement task criterion revision change artifact finding disposition gate".split())
PROOFS = set(SOURCES.values())
RULES = {
    "implements": ({"task"}, {"requirement"}),
    "changes": ({"change"}, {"revision", "artifact", "task"}),
    "verifies": ({"verification"}, {"artifact", "change", "task"}),
    "reviews": ({"review", "security"}, {"change", "revision"}),
    "covers": (PROOFS, {"criterion"}),
    "depends_on": (KINDS, KINDS),
    "invalidates": ({"change"}, PROOFS),
    "supersedes": (PROOFS, PROOFS),
    "resolves": ({"disposition"}, {"finding"} | PROOFS),
    "deployed_from": ({"deployment"}, {"release"}),
}
STATES = {
    "PASS": "PASS", "PASSED": "PASS", "VERIFIED": "PASS", "FAIL": "FAIL",
    "BLOCKED": "FAIL", "NEEDS_HUMAN_DECISION": "FAIL", "NOT_RUN": "NOT_RUN",
    "REVIEW_REQUIRED": "NOT_RUN", "UNVERIFIED": "NOT_RUN", "NOT_CONFIGURED": "NOT_RUN",
    "SKIPPED": "NOT_RUN", "PENDING": "NOT_RUN", "NOT_APPLICABLE": "NOT_RUN",
}


class Invalid(ValueError):
    pass


def execution(item):
    if item["scan"] is not None and item["scan"]["progress"] != "completed":
        return "NOT_RUN"
    return STATES[item["state"]]


def require(ok):
    if not ok:
        raise Invalid("invalid-graph")


def exact(obj, names):
    require(type(obj) is dict and obj.keys() == set(names.split()))


def bounded(items, limit):
    require(type(items) is list and len(items) <= limit)
    return items


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def sha(value):
    require(isinstance(value, str) and SHA.fullmatch(value))


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def check_native_sizes(raw, objects, data):
    # Identify native documents by their envelope, never by user-chosen task IDs.
    require(isinstance(data, dict))
    native = set()
    for entry in bounded(data.get("observations"), 256):
        require(isinstance(entry, dict))
        payload = entry.get("payload")
        require(isinstance(payload, dict))
        if entry.get("kind") == "operational":
            native.update(map(id, bounded(payload.get("documents"), 256)))
        elif entry.get("kind") == "lineage":
            native.update(map(id, bounded(payload.get("records"), 128)))
        elif entry.get("kind") == "projection":
            native.add(id(payload))
    if not native:
        return
    # The JSON decoder invokes object_pairs_hook in closing-brace order.
    positions = []
    quoted = escaped = False
    for index, byte in enumerate(raw):
        if quoted:
            if escaped:
                escaped = False
            elif byte == 92:
                escaped = True
            elif byte == 34:
                quoted = False
        elif byte == 34:
            quoted = True
        elif byte == 123:
            positions.append(index)
        elif byte == 125:
            obj = next(objects)
            start = positions.pop()
            if id(obj) in native:
                require(index + 1 - start <= 131072)


def decode(raw, *, native_root=None):
    objects = []
    value = decode_json(raw, objects=objects)
    if len(raw) > 131072:
        require(native_root is None or isinstance(value, dict))
        check_native_sizes(raw, iter(objects), value if native_root is None else value.get(native_root))
    return value


def decode_json(raw, *, objects=None):
    """Strict JSON for non-evidence documents. Evidence envelopes use decode."""
    require(len(raw) <= LIMIT)
    try:
        def remember(pairs):
            obj = unique(pairs)
            if objects is not None:
                objects.append(obj)
            return obj

        value = json.loads(raw.decode("utf8"), object_pairs_hook=remember,
                           parse_constant=lambda _: require(False))
    except (ValueError, RecursionError):
        raise Invalid("invalid-json") from None
    stack = [(value, 1)]
    while stack:
        obj, depth = stack.pop()
        require(depth <= 64)
        if isinstance(obj, dict):
            stack.extend((key, depth) for key in obj)
        if isinstance(obj, (list, dict)):
            stack.extend((x, depth + 1) for x in (obj.values() if isinstance(obj, dict) else obj))
        elif type(obj) not in (int, bool, type(None)):
            require(isinstance(obj, str))
            try:
                obj.encode("utf8")
            except UnicodeError:
                raise Invalid("invalid-string") from None
    return value


def scope(value):
    exact(value, "domain members")
    require(value["domain"] in ("file", "case", "group", "control"))
    items = bounded(value["members"], 10000)
    for item in items:
        sha(item)
    require(items and items == sorted(set(items)))


def binding(value, source):
    exact(value, BINDINGS[source])
    for item in value.values():
        sha(item)


def order(dependencies):
    try:
        return list(TopologicalSorter(dependencies).static_order())
    except CycleError:
        raise Invalid("cycle") from None


class Graph:
    def __init__(self, data):
        try:
            self._build(data)
        except (TypeError, KeyError, RecursionError):
            raise Invalid("invalid-graph") from None

    def _build(self, data):
        exact(data, "version nodes edges targets receipts observations links decisions expected_decisions")
        self.decisions = {}
        require(data["version"] == VERSION)
        self.nodes = {}
        for node in bounded(data["nodes"], 10000):
            exact(node, "id kind")
            key = node["id"]
            require(isinstance(key, str) and ID.fullmatch(key) and key not in self.nodes)
            require(node["kind"] in KINDS)
            self.nodes[key] = node["kind"]
        self.edges = set()
        self.inputs = {key: set() for key in self.nodes}
        self.out = {key: {} for key in self.nodes}
        self.back = {key: {} for key in self.nodes}
        for row in bounded(data["edges"], 100000):
            require(len(bounded(row, 3)) == 3)
            a, rel, b = row
            require(a != b and rel in RULES and tuple(row) not in self.edges)
            left, right = RULES[rel]
            require(self.nodes.get(a) in left and self.nodes.get(b) in right)
            self.edges.add(tuple(row))
            self.out[a].setdefault(rel, set()).add(b)
            self.back[b].setdefault(rel, set()).add(a)
            if rel == "depends_on":
                self.inputs[a].add(b)
            elif rel in ("invalidates", "supersedes", "resolves"):
                self.inputs[b].add(a)
        self.targets = {}
        self.claims = {}
        for target in bounded(data["targets"], 10000):
            exact(target, "id source binding scope allowed")
            key, source = target["id"], target["source"]
            require(self.nodes.get(key) == "criterion" and key not in self.targets and source in SOURCES)
            binding(target["binding"], source)
            scope(target["scope"])
            self.targets[key] = target
            for entry in bounded(target["allowed"], 10000):
                exact(entry, "digest role source environment")
                require(entry["source"] == source or (source == "test" and entry["source"] == "ci"))
                sha(entry["environment"])
                sha(entry["digest"])
                require(entry["role"] in ("current", "history", "replacement"))
                require(entry["digest"] not in self.claims)
                self.claims[entry["digest"]] = (key, entry["role"], entry["source"], entry["environment"])
        require(set(self.targets) == {k for k, v in self.nodes.items() if v == "criterion"})
        self.receipts = {}
        for item in bounded(data["receipts"], 10000):
            self.add_receipt(item)
        for key, kind in self.nodes.items():
            if kind in PROOFS:
                require(key in self.receipts)
        for a, rel, b in self.edges:
            if rel == "deployed_from":
                deployment = self.receipts[a]["binding"]
                release = self.receipts[b]["binding"]
                require(all(deployment[k] == release[k] for k in ("revision", "catalog")))
            if rel == "resolves" and b in self.receipts:
                require(self.receipts[b]["role"] == "history" and self.receipts[b]["state"] == "FAIL" and execution(self.receipts[b]) == "FAIL")
            if rel == "supersedes":
                new, old = self.receipts[a], self.receipts[b]
                require(new["target"] == old["target"] and new["role"] == "replacement")
                require(old["role"] == "history" and old["state"] == "FAIL" and execution(old) == "FAIL")
                require(old["scan"] is None or old["scan"]["progress"] == "completed")
        for key, item in self.receipts.items():
            if item["role"] == "replacement":
                require(len(self.out[key].get("supersedes", ())) == 1)
        self.expected_decisions = {}
        for entry in bounded(data["expected_decisions"], 10000):
            exact(entry, "issue source digest")
            issue = entry["issue"]
            require(issue not in self.expected_decisions and issue in self.nodes)
            receipt = self.receipts.get(issue)
            require(self.nodes[issue] == "finding" or
                    (receipt and receipt["role"] == "history" and receipt["state"] == "FAIL"
                     and execution(receipt) == "FAIL"))
            sha(entry["source"])
            sha(entry["digest"])
            self.expected_decisions[issue] = (entry["source"], entry["digest"])
        for decision in bounded(data["decisions"], 10000):
            exact(decision, "id issue source content")
            key, issue = decision["id"], decision["issue"]
            require(self.nodes.get(key) == "disposition" and key not in self.decisions)
            require(self.out[key].get("resolves") == {issue})
            for field in ("source", "content"):
                sha(decision[field])
            self.decisions[key] = decision
        self.sequence = order(self.inputs)
        self.observations = bounded(data["observations"], 256)
        self.links = bounded(data["links"], 10000)
        from evidence_sources import adapt
        self.observed, self.arcs, self.mappings = adapt(self)
        self.provenance = {key: set() for key in self.nodes}
        for origin, key in self.mappings.items():
            self.provenance[key].add(origin)
        self.native_out = {key: set() for key in self.observed}
        self.native_back = {key: set() for key in self.observed}
        for a, rel, b in self.arcs:
            self.native_out[a].add(b)
            self.native_back[b].add(a)
            if a in self.mappings and b in self.mappings:
                left, right = self.mappings[a], self.mappings[b]
                self.out[left].setdefault(rel, set()).add(right)
                self.back[right].setdefault(rel, set()).add(left)

    def add_receipt(self, item):
        exact(item, "id target source role binding scope state independent scan waiver environment")
        key, target, source = item["id"], item["target"], item["source"]
        require(key not in self.receipts and target in self.targets)
        expected = self.targets[target]["source"]
        require(source == expected or (expected == "test" and source == "ci"))
        require(self.nodes.get(key) == SOURCES[source])
        require(self.out[key].get("covers") == {target})
        require(item["role"] in ("current", "history", "replacement"))
        require(type(item["independent"]) is bool)
        binding(item["binding"], source)
        sha(item["environment"])
        require(item["environment"] == item["binding"].get("environment", item["environment"]))
        if item["scope"] is not None:
            scope(item["scope"])
        state = item["state"]
        require(state in STATES)
        if state in ("VERIFIED", "UNVERIFIED", "NOT_CONFIGURED"):
            require(source == "platform")
        if state in ("NEEDS_HUMAN_DECISION", "REVIEW_REQUIRED"):
            require(source in ("merge", "review"))
        if source == "scan":
            scan = item["scan"]
            exact(scan, "capability access progress")
            require(scan["capability"] in ("available", "unavailable", "unknown"))
            require(scan["access"] in ("granted", "denied", "unknown"))
            require(scan["progress"] in ("not_run", "running", "completed"))
            require(state != "BLOCKED" or scan["progress"] == "completed")
        else:
            require(item["scan"] is None)
        if state == "NOT_APPLICABLE":
            require(source == "scan")
            exact(item["waiver"], "policy reason scope")
            for field in item["waiver"].values():
                sha(field)
        else:
            require(item["waiver"] is None)
        # A cover is navigational. Only actual decision inputs constrain order.
        if item["role"] != "history" or execution(item) == "FAIL":
            self.inputs[target].add(key)
        self.receipts[key] = item

    def authorized_source(self, item):
        """Compare to the supplied expectation, never grant operation authority."""
        expected = (item["target"], item["role"], item["source"],
                    item["environment"])
        return self.claims.get(digest(item)) == expected

    def impact(self, start):
        """Keep reverse references separate from downstream decision effects."""
        references = set(self.reachable(start, reverse=True))
        dependents = {}
        for consumer, inputs in self.inputs.items():
            for source in inputs:
                dependents.setdefault(source, []).append(consumer)
        # Starting a second walk only at the requested node avoids expanding
        # through siblings or unrelated consumers of a reverse reference.
        affected, stack = {start}, [start]
        while stack:
            for consumer in dependents.get(stack.pop(), ()):
                if consumer not in affected:
                    affected.add(consumer)
                    stack.append(consumer)
        return references | affected

    def reachable(self, start, reverse=False, *, native=False):
        if native:
            require(start in self.observed)
            index = self.native_back if reverse else self.native_out
            found, stack = {start}, [start]
            while stack:
                for key in index[stack.pop()]:
                    if key not in found:
                        found.add(key)
                        stack.append(key)
            return sorted(found - {start})
        require(start in self.nodes)
        index = self.back if reverse else self.out
        found, stack = {start}, [start]
        while stack:
            for adjacent in index[stack.pop()].values():
                for key in adjacent:
                    if key not in found:
                        found.add(key)
                        stack.append(key)
        return sorted(found - {start})
