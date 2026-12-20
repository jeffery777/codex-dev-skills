"""Read exactly one local bundle. Never echo arguments or native identifiers."""
import argparse
import json
import os
import pathlib
import stat
import sys

import operational_evidence as oe
from evidence_graph import Graph, LIMIT, decode, digest, require
from evidence_assessment import assess, observations

OPS = ("validate", "show", "trace", "impact", "stale", "gaps", "explain", "coverage")


class Usage(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Usage()


def read(path):
    require(hasattr(os, "O_NOFOLLOW") and os.open in os.supports_dir_fd)
    parts = path.parts
    require(parts and ".." not in parts and path.anchor in ("", "/"))
    flags = os.O_RDONLY | os.O_NOFOLLOW
    directory = os.open(path.anchor or ".", flags | os.O_DIRECTORY)
    try:
        for part in parts[int(path.is_absolute()):-1]:
            next_fd = os.open(part, flags | os.O_DIRECTORY, dir_fd=directory)
            os.close(directory)
            directory = next_fd
        before = os.stat(parts[-1], dir_fd=directory, follow_symlinks=False)
        require(stat.S_ISREG(before.st_mode) and before.st_size <= LIMIT)
        fd = os.open(parts[-1], flags | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            opened = os.fstat(fd)
            require(stat.S_ISREG(opened.st_mode) and os.path.samestat(before, opened))
            raw = stream.read(LIMIT + 1)
            after = os.fstat(fd)
            require(after.st_size == len(raw) == before.st_size and after.st_mtime_ns == before.st_mtime_ns)
        return decode(raw)
    finally:
        os.close(directory)


def query(graph, op, key=None, native=False):
    info = {"advisory_only": True, "authority_invariants": oe.authority_invariants(),
            "operation": op, "nodes": len(graph.nodes), "edges": len(graph.edges),
            "conditions": len(graph.targets)}
    if op == "validate":
        return info, 0
    rows = assess(graph)
    observed = observations(graph)
    required = {k for k, kind in graph.nodes.items()
                if kind in ("criterion", "gate", "requirement", "finding")}
    gaps = {k for k in required if rows[k]["causes"]}
    info["missing_conditions"] = not graph.targets
    info["condition_gap_count"] = len(gaps.intersection(graph.targets))
    info["required_gap_count"] = len(gaps)
    if op in ("trace", "impact", "explain"):
        require(key in (observed if native else rows))
    if op == "impact" and not native:
        keys = graph.impact(key)
    elif op in ("trace", "impact"):
        keys = set(graph.reachable(key, op == "impact", native=native)) | {key}
    elif op == "explain":
        keys = {key}
    elif op == "stale":
        keys = {k for k, row in rows.items() if row.get("validity") == "STALE"}
    elif op == "gaps":
        keys = gaps
    elif op == "coverage":
        keys = required
    else:
        keys = set(rows)
    alias = {k: digest(["node", k]) for k in graph.nodes}
    if not native:
        info["targets"] = {alias[k]: {"source": t["source"], "domain": t["scope"]["domain"],
                           "members": len(t["scope"]["members"]), "scope_digest": digest(t["scope"]),
                           "binding_digest": digest(t["binding"]), "allowed_digest": digest(sorted(t["allowed"], key=lambda x: x["digest"]))}
                           for k, t in graph.targets.items() if k in keys}
        info["rows"] = {alias[k]: {**rows[k], "kind": graph.nodes[k],
                         "origins": sorted(graph.provenance[k]),
                         "inputs": sorted(alias[j] for j in graph.inputs[k])} for k in keys}
        if op in ("trace", "impact", "show"):
            info["edges_in_view"] = sorted([alias[a], rel, alias[b]] for a in keys
                                           for rel, adjacent in graph.out[a].items()
                                           for b in adjacent if b in keys)
        if op in ("coverage", "gaps", "explain"):
            info["proofs"] = {alias[k]: {alias[p]: rows[p] for p in graph.back[k].get("covers", ())}
                              for k in keys if k in graph.targets}
    if native or op == "show":
        scope = keys if native else set(observed)
        info["observations"] = {k: observed[k] for k in scope}
        info["observed_edges"] = sorted([a, rel, b] for a, rel, b in graph.arcs if a in scope and b in scope)
    return info, 3 if gaps or not graph.targets else 0


def reject(reason, code):
    print(json.dumps({"error": reason, "advisory_only": True,
                      "authority_invariants": oe.authority_invariants()}, sort_keys=True), file=sys.stderr)
    return code


def run(argv):
    try:
        parser = Parser(prog="evidencectl.py graph", allow_abbrev=False)
        parser.add_argument("operation", choices=OPS)
        parser.add_argument("file", type=pathlib.Path)
        parser.add_argument("key", nargs="?")
        parser.add_argument("--native", action="store_true")
        parser.add_argument("--format", choices=("json", "markdown"), default="json")
        args = parser.parse_args(argv)
        keyed = args.operation in ("trace", "impact", "explain")
        if keyed != bool(args.key) or (args.native and not keyed):
            raise Usage()
        value, code = query(Graph(read(args.file)), args.operation, args.key, args.native)
        output = json.dumps(value, indent=2, sort_keys=True)
        if args.format == "markdown":
            output = "### Evidence graph (advisory)\n\n```json\n" + output + "\n```"
        print(output)
        return code
    except Usage:
        return reject("usage", 2)
    except KeyboardInterrupt:
        return reject("interrupted", 130)
    except (OSError, ValueError, TypeError, OverflowError, RecursionError, KeyError, IndexError):
        return reject("invalid-input", 1)
