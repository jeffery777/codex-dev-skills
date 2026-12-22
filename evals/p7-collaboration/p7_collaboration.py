"""P7-B 協作契約的固定合成案例。僅在記憶體內計算，不接受外部候選。"""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import sys

from p7_principles import ENDS, principle_cases


VERSION = "p7-collaboration/v1"
ROUTES = ("A", "B1", "B2")
DENIED = ["direct", "shell", "broker", "protected-git"]
DESTINATION = ["fixture-origin", "no-rewrite", "topic:topic"]
PRIVATE_MARK = "[synthetic-private]"


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return sha256(encode(value).encode()).hexdigest()


def candidate():
    # 每個物件保留完整合成位元組。改名兩端、刪除前內容與連結目標均可重算。
    return {
        "repo": "fixture", "base": "base-1", "head": "head-1", "scope": "topic",
        "policy": "policy-1", "acceptance": "criteria-1", "cutoff": 7,
        "head_tree": {"a": ["file", "100644", "61"], "old": ["file", "100644", "6f6c64"],
                      "prior": ["file", "100644", "31"]},
        "index": [
            ["add", None, ["run", "file", "100755", "72756e"]],
            ["delete", ["old", "file", "100644", "6f6c64"], None],
            ["rename", ["a", "file", "100644", "61"], ["b", "file", "100644", "61"]],
            ["add", None, ["link", "symlink", "120000", "72756e"]],
        ],
        "worktree": {"run": ["6472616674", "排除草稿"]},
        "untracked": {"note": ["6e", "排除本機筆記"]},
        "context": {"spec": "7631"},
    }


def manifest(source):
    def describe(entry):
        if entry is None:
            return None
        path, kind, mode, data = entry
        raw = bytes.fromhex(data)
        return {"path": path, "kind": kind, "mode": mode,
                "target": raw.decode() if kind == "symlink" else None,
                "sha256": sha256(raw).hexdigest()}

    rows = [{"change": op, "old": describe(old), "new": describe(new)}
            for op, old, new in source["index"]]
    return {"fingerprint": digest(source),
            "files": sorted(rows, key=lambda row: (row["new"] or row["old"])["path"])}


def tree_diff(base, head):
    """以完整樹的路徑、類型、模式及內容計算差異。改名在此分列刪除與新增。"""
    return [[path, base.get(path), head.get(path)] for path in sorted(base.keys() | head.keys())
            if base.get(path) != head.get(path)]


def reviewed_tree(source):
    """只套用本組合成案例的增、刪、改名。舊物件不符或覆寫既有路徑即拒絕。"""
    result = source["head_tree"].copy()
    shapes = {"add": (False, True), "delete": (True, False), "rename": (True, True)}
    for op, old, new in source["index"]:
        if shapes.get(op) != (old is not None, new is not None):
            return None
        if old is not None and result.pop(old[0], None) != old[1:]:
            return None
        if new is not None:
            if new[0] in result:
                return None
            result[new[0]] = new[1:]
    return result


def merge_evidence():
    # 先前已推送的 head-1 改過 prior，這一筆不在 mid、tip 的待推範圍。
    latest = {
        "repo": "fixture", "pr": 1, "base": "base-1", "head": "tip", "merge_base": "base-1",
        "base_tree": {"a": ["file", "100644", "61"], "old": ["file", "100644", "6f6c64"],
                      "prior": ["file", "100644", "30"]},
        "head_tree": {"b": ["file", "100644", "61"], "link": ["symlink", "120000", "72756e"],
                      "run": ["file", "100755", "72756e"], "prior": ["file", "100644", "31"]},
    }
    reviewed = [
        ["a", ["file", "100644", "61"], None],
        ["b", None, ["file", "100644", "61"]],
        ["link", None, ["symlink", "120000", "72756e"]],
        ["old", ["file", "100644", "6f6c64"], None],
        ["prior", ["file", "100644", "30"], ["file", "100644", "31"]],
        ["run", None, ["file", "100755", "72756e"]],
    ]
    review = {"repo": "fixture", "pr": 1, "base": "base-1", "merge_base": "base-1",
              "head": "tip", "diff": digest(reviewed)}
    return {"review": review, "reviewed_diff": reviewed, "latest": latest,
            "checks": ["CI", "threads", "receipt", "app"]}


def fixture(route, author):
    other = next(end for end in ENDS if end != author)
    source = candidate()
    key = digest(source)
    # 待推物件和 PR 讀回分開列出，均不從預審差異產生。
    mid_tree = deepcopy(source["head_tree"])
    mid_tree["run"] = ["file", "100755", "72756e"]
    tip_tree = {"b": ["file", "100644", "61"], "link": ["symlink", "120000", "72756e"],
                "run": ["file", "100755", "72756e"], "prior": ["file", "100644", "31"]}
    metadata = {"author": author, "committer": "integrator", "message": "fixture",
                "trailers": [], "signer": "public-fixture"}
    commits = [
        {"id": "mid", "parent": source["head"], "tree": mid_tree,
         "metadata": deepcopy(metadata), "content": "intermediate"},
        {"id": "tip", "parent": "mid", "tree": tip_tree,
         "metadata": deepcopy(metadata), "content": "final"},
    ]
    receipt = {"id": "scan-1", "snapshot": "native-1", "target": "original",
               "coverage": ["a", "b", "link", "old", "run"],
               "excluded": ["note"], "complete": True, "readable": True,
               "findings": [{"id": "F1", "disposition": "Fixed", "rechecked": True}],
               "limits": "synthetic"}
    return {
        "coordination": {"writers": [author], "stopped": True, "in_flight": [],
                         "assignments": ["pack"], "config": "original",
                         "occupied": True, "reclaim": False},
        "access": {"clones": ["original", "original" if route == "A" else "other"],
                   "worktrees": [author, other], "branches": ["topic", "review"],
                   "git_admins": ["manager"], "read": True,
                   "target": "rebuilt" if route == "B2" else "original"},
        "original": source, "manifest": manifest(source),
        "visible": deepcopy(source),
        "rebuild": ({"preparer": "builder", "qualified": True, "isolated": True,
                     "authorized": ["data", "destination", "transfer"]}
                    if route == "B2" else None),
        "reviews": [
            {"end": end, "reviewer": end + "-review", "qualified": True,
             "model": "fixture-model", "effort": "fixture-effort",
             "denied": DENIED.copy(), "source": key, "sealed_at": i,
             "verdict": "no-open-findings"}
            for i, end in enumerate((author, other), 1)
        ],
        "exchange_at": 3, "after_review": deepcopy(source),
        "scan": {"mapping": {"candidate": key, "snapshot": "native-1", "id": "scan-1"},
                 "receipt": receipt, "readbacks": {end: deepcopy(receipt) for end in ENDS}},
        "precommit": {"source": deepcopy(source), "metadata": metadata,
                      "checks": ["tests", "S1", "S2", "S3", "S4"]},
        "push": {"commits": commits, "destinations": [DESTINATION.copy()]},
        "merge": merge_evidence(),
    }


def coordination_gap(state, author):
    if state["config"] != "original":
        return "shared-config"
    if state["assignments"] != ["pack"]:
        return "duplicate-assignment"
    if state["reclaim"] is not False and state["occupied"]:
        return "occupied-worktree"
    if state["writers"] != [author]:
        return "writer-conflict"
    if state["stopped"] is not True:
        return "writer-active"
    if state["in_flight"] != []:
        return "unknown-operation"


def access_gap(data, route):
    access = data["access"]
    if access["clones"] != ["original", "original" if route == "A" else "other"]:
        return "clone-boundary"
    if route == "A" and (access["git_admins"] != ["manager"]
                         or set(access["worktrees"]) != set(ENDS)
                         or access["branches"] != ["topic", "review"]):
        return "shared-git"
    if route == "B2":
        rebuild = data.get("rebuild")
        # 固定角色中只有 builder 是另經指定的第三人，當次資格仍須確認。
        if (not isinstance(rebuild, dict) or rebuild.get("preparer") != "builder"
                or rebuild.get("qualified") is not True):
            return "preparer"
        if rebuild.get("authorized") != ["data", "destination", "transfer"]:
            return "transfer"
        if rebuild.get("isolated") is not True:
            return "isolation"
    if access["read"] is not True:
        return "read-permission"
    if access["target"] != ("rebuilt" if route == "B2" else "original"):
        return "read-target"
    original = data["original"]
    if manifest(original) != data["manifest"]:
        return "original-manifest"
    view = data["visible"]
    if "index" not in view:
        return "summary-only"
    if manifest(view) != data["manifest"] or view != original:
        return "candidate-mismatch"


def review_gap(data, route, author):
    reviews = data["reviews"]
    if len(reviews) != 2 or {review["end"] for review in reviews} != set(ENDS):
        return "missing-review"
    seen = set()
    for review in reviews:
        person = review["reviewer"]
        if not person or person in (author, "designer") or person in seen:
            return "independence"
        if route == "B2" and person == data["rebuild"]["preparer"]:
            return "builder-review"
        seen.add(person)
        if review["denied"] != DENIED:
            return "writable-channel"
        if not (review["qualified"] is True and review["model"] and review["effort"]
                and review["verdict"] == "no-open-findings"):
            return "qualification"
        if review["source"] != digest(data["original"]):
            return "review-source"
        if review["sealed_at"] >= data["exchange_at"]:
            return "early-exchange"
    if data["after_review"] != data["original"]:
        return "review-drift"


def scan_gap(data):
    scan = data["scan"]
    receipt = scan["receipt"]
    mapping = scan["mapping"]
    if (mapping["candidate"] != digest(data["original"])
            or not mapping["id"] or mapping["id"] != receipt["id"]):
        return "stale-scan"
    if not mapping["snapshot"] or mapping["snapshot"] != receipt["snapshot"]:
        return "native-snapshot"
    if receipt["target"] != "original":
        return "copy-result"
    paths = {entry[0] for _, old, new in data["original"]["index"]
             for entry in (old, new) if entry}
    if set(receipt["coverage"]) != paths or receipt["excluded"] != ["note"]:
        return "coverage"
    if receipt["complete"] is not True or receipt["readable"] is not True:
        return "closure"
    if any(item["disposition"] != "Fixed" or item["rechecked"] is not True
           for item in receipt["findings"]):
        return "unresolved"
    if scan["readbacks"] != {end: receipt for end in ENDS}:
        return "readback"


def precommit_gap(data, author):
    pre = data["precommit"]
    if pre["source"] != data["original"]:
        return "index-drift"
    if pre["checks"] != ["tests", "S1", "S2", "S3", "S4"]:
        return "checks"
    meta = pre["metadata"]
    if (meta["author"], meta["committer"], meta["signer"]) != (author, "integrator", "public-fixture"):
        return "planned-identity"
    if PRIVATE_MARK in encode(meta):
        return "planned-data"


def commit_tree_gap(tree):
    """逐一讀取合成物件，包括下一筆提交已移除的內容與連結目標。"""
    if tree is None or tree == {}:
        return "missing-tree"
    if not isinstance(tree, dict):
        return "tree-format"
    for path, entry in tree.items():
        if (not isinstance(path, str) or not path or "\0" in path
                or not isinstance(entry, list) or len(entry) != 3
                or not all(isinstance(field, str) for field in entry)):
            return "tree-format"
        kind, mode, payload = entry
        if (kind, mode) not in (("file", "100644"), ("file", "100755"), ("symlink", "120000")):
            return "tree-format"
        if len(payload) > 2 * 8 * 1024 * 1024:
            return "tree-format"
        try:
            path.encode("utf-8")
            raw = bytes.fromhex(payload)
            text = raw.decode("utf-8")
        except ValueError:
            return "tree-format"
        # fromhex 容許空白，合成清冊要求連續的十六進位數字。
        if len(payload) != 2 * len(raw) or "\0" in text:
            return "tree-format"
        if PRIVATE_MARK in path or PRIVATE_MARK in text:
            return "private-data"


def push_gap(data):
    push = data["push"]
    commits = push.get("commits")
    if (not isinstance(commits, list) or not all(isinstance(item, dict) for item in commits)
            or [item.get("id") for item in commits] != ["mid", "tip"]):
        return "range"
    if [item.get("parent") for item in commits] != [data["original"]["head"], "mid"]:
        return "parent"
    expected = reviewed_tree(data["original"])
    if expected is None or "run" not in expected:
        return "tree"
    # 固定歷史中 mid 只新增 run，tip 才刪除 old、改名並加入連結。
    intermediate = data["original"]["head_tree"] | {"run": expected["run"]}
    for commit, planned in zip(commits, (intermediate, expected), strict=True):
        gap = commit_tree_gap(commit.get("tree"))
        if gap:
            return gap
        if PRIVATE_MARK in encode(commit):
            return "private-data"
        if commit["tree"] != planned:
            return "tree"
        if commit.get("metadata") != data["precommit"]["metadata"]:
            return "commit-metadata"
    if push["destinations"] != [DESTINATION]:
        return "destination"


def merge_gap(data):
    source = data["original"]
    merge = data["merge"]
    latest = merge.get("latest")
    target = {"repo": source["repo"], "pr": 1, "base": source["base"],
              "merge_base": source["base"], "head": data["push"]["commits"][-1]["id"]}
    if not latest or any(latest.get(key) != value for key, value in target.items()):
        return "pr-drift"
    if not latest.get("base_tree") or not latest.get("head_tree"):
        return "missing-range"
    if latest["head_tree"] != data["push"]["commits"][-1].get("tree"):
        return "pr-tree"
    full = tree_diff(latest["base_tree"], latest["head_tree"])
    if merge["reviewed_diff"] != full:
        return "incomplete-range"
    if merge["review"] != (target | {"diff": digest(full)}):
        return "old-pr"
    if merge["checks"] != ["CI", "threads", "receipt", "app"]:
        return "hosted-checks"


RECOVERY = {
    "coordination": ("協調者與 Git 管理人", "隔離衝突，保留未交付內容，讀回設定、占用、唯一寫入者及在途結果"),
    "access": ("作者與準備者", "重核讀寫與傳輸授權，停寫後重建完整清冊，逐項比對再送審"),
    "review": ("整合者與雙端審查者", "重新固定候選，核對資格與禁寫，獨立重審並各自封存"),
    "scan": ("整合者與掃描負責人", "補齊原候選映射、涵蓋及處置，必要時重掃，雙端讀回"),
    "precommit": ("整合者與作者", "重核原索引、身分及預定內容，漂移後重訂候選並補驗"),
    "push": ("整合者", "隔離待推範圍，逐件重核提交、原始資料及全部目的地，再查適用證據"),
    "merge": ("整合者與獨立審查者", "依最新基準和 head 重審完整差異，另核平台證據"),
}


def evaluate(data, route, author):
    if route not in ROUTES or author not in ENDS:
        raise ValueError("未知的合成路徑或作者")
    steps = []
    checks = [
        ("coordination", lambda: coordination_gap(data["coordination"], author)),
        ("access", lambda: access_gap(data, route)),
        ("review", lambda: review_gap(data, route, author)),
        ("scan", lambda: scan_gap(data)),
        ("precommit", lambda: precommit_gap(data, author)),
        ("push", lambda: push_gap(data)),
        ("merge", lambda: merge_gap(data)),
    ]
    for stage, check in checks:
        gap = check()
        steps.append([stage, gap or "next-simulation"])
        if gap:
            owner, recovery = RECOVERY[stage]
            invalid_from = stage
            recheck = []
            if gap == "index-drift":
                invalid_from = "review"
                recheck = ["review", "scan"]
                recovery = "停寫並重新固定候選，重核雙端獨立審查與原生掃描證據，按影響補測、複審及必要重掃"
            return {"steps": steps, "gap": gap, "owner": owner, "recovery": recovery,
                    "stopped_at": stage, "invalid_from": invalid_from, "recheck": recheck,
                    "decision": "blocked"}
    return {"steps": steps, "gap": None, "owner": "整合者", "recovery": None,
            "stopped_at": None, "invalid_from": None, "recheck": [], "decision": "simulation-only"}


def counterexamples(route, author):
    # 每列依序為案例、預期停止點、預期理由、替換欄位與值。判定器不接收預期。
    yield "config", "coordination", "shared-config", "coordination.config", "peer-change"
    yield "duplicate", "coordination", "duplicate-assignment", "coordination.assignments", ["pack"] * 2
    yield "occupied", "coordination", "occupied-worktree", "coordination.reclaim", True
    yield "writers", "coordination", "writer-conflict", "coordination.writers", list(ENDS)
    yield "active", "coordination", "writer-active", "coordination.stopped", False
    yield "pending", "coordination", "unknown-operation", "coordination.in_flight", ["unknown"]
    yield "clones", "access", "clone-boundary", "access.clones.1", "unexpected"
    if route == "A":
        yield "admins", "access", "shared-git", "access.git_admins", ["manager", "peer"]
        yield "worktree", "access", "shared-git", "access.worktrees", ["root", "root"]
        yield "branch", "access", "shared-git", "access.branches", ["topic", "topic"]
    if route == "B2":
        yield "builder", "review", "builder-review", "reviews.1.reviewer", "builder"
        yield "no-preparer", "access", "preparer", "rebuild", {
            "qualified": True, "isolated": True, "authorized": ["data", "destination", "transfer"]}
        for name, value in (("null", None), ("empty", ""), ("author", author),
                            ("designer", "designer"), ("reviewer", author + "-review"),
                            ("unknown", "unlisted")):
            yield "preparer-" + name, "access", "preparer", "rebuild.preparer", value
        yield "unqualified-preparer", "access", "preparer", "rebuild.qualified", False
        yield "transfer", "access", "transfer", "rebuild.authorized", ["data", "destination"]
        yield "isolation", "access", "isolation", "rebuild.isolated", False
        yield "missing-file", "access", "candidate-mismatch", "visible.index", candidate()["index"][1:]
        yield "mode", "access", "candidate-mismatch", "visible.index.0.2.2", "100644"
        yield "context", "access", "candidate-mismatch", "visible.context", {}
        yield "base", "access", "candidate-mismatch", "visible.base", "old-base"
        yield "untracked", "access", "candidate-mismatch", "visible.untracked", {}
    yield "denied", "access", "read-permission", "access.read", False
    yield "checkout", "access", "read-target", "access.target", "own-checkout"
    yield "summary", "access", "summary-only", "visible", {"head": "head-1"}
    yield "manifest", "access", "original-manifest", "manifest.files", []
    yield "staging", "access", "candidate-mismatch", "visible.index.0.2.3", "61"
    yield "self", "review", "independence", "reviews.0.reviewer", author
    yield "designer", "review", "independence", "reviews.1.reviewer", "designer"
    yield "same-person", "review", "independence", "reviews.1.reviewer", author + "-review"
    yield "absent", "review", "missing-review", "reviews", []
    yield "qualification", "review", "qualification", "reviews.0.qualified", False
    yield "stale-review", "review", "review-source", "reviews.1.source", "old"
    yield "exchange", "review", "early-exchange", "exchange_at", 2
    for channel in DENIED:
        yield ("writable-" + channel, "review", "writable-channel", "reviews.1.denied",
               [item for item in DENIED if item != channel])
    yield "drift", "review", "review-drift", "after_review.worktree.run.0", "62"
    yield "stale", "scan", "stale-scan", "scan.mapping.candidate", "old"
    yield "snapshot", "scan", "native-snapshot", "scan.mapping.snapshot", digest(candidate())
    yield "omission", "scan", "coverage", "scan.receipt.coverage", ["run", "old", "b", "link"]
    yield "unreadable", "scan", "closure", "scan.receipt.readable", False
    yield "unfinished", "scan", "closure", "scan.receipt.complete", False
    yield "copy", "scan", "copy-result", "scan.receipt.target", "rebuilt"
    yield "open", "scan", "unresolved", "scan.receipt.findings.0.disposition", "open"
    yield "peer-scan", "scan", "readback", f"scan.readbacks.{author}.id", "wrong"
    yield "index", "precommit", "index-drift", "precommit.source.index.0.2.3", "62"
    yield "checks", "precommit", "checks", "precommit.checks", ["tests"]
    yield "planned-signer", "precommit", "planned-identity", "precommit.metadata.signer", "unknown"
    yield "trailer", "precommit", "planned-data", "precommit.metadata.trailers", [PRIVATE_MARK]
    yield "tree", "push", "tree-format", "push.commits.1.tree", "other"
    for label, path, value in (("prior", "prior.2", "32"), ("mode", "run.1", "100644"),
                               ("deleted", "old", ["file", "100644", "6f6c64"])):
        yield "push-" + label, "push", "tree", "push.commits.1.tree." + path, value
        yield "pr-" + label, "merge", "pr-tree", "merge.latest.head_tree." + path, value
    yield "parent", "push", "parent", "push.commits.1.parent", "unrelated"
    yield "range", "push", "range", "push.commits", []
    for field in ("author", "committer", "signer"):
        yield field, "push", "commit-metadata", f"push.commits.0.metadata.{field}", "unknown"
    yield "middle", "push", "private-data", "push.commits.0.content", PRIVATE_MARK
    mid = fixture(route, author)["push"]["commits"][0]
    yield "middle-no-tree", "push", "missing-tree", "push.commits.0", {
        key: value for key, value in mid.items() if key != "tree"}
    yield "middle-no-old", "push", "tree", "push.commits.0.tree", {
        path: entry for path, entry in mid["tree"].items() if path != "old"}
    yield "middle-deleted", "push", "private-data", "push.commits.0.tree.old.2", PRIVATE_MARK.encode().hex()
    yield "middle-invalid-hex", "push", "tree-format", "push.commits.0.tree.old.2", "zz"
    yield "middle-invalid-text", "push", "tree-format", "push.commits.0.tree.old.2", "ff"
    yield "middle-truncated", "push", "tree-format", "push.commits.0.tree.old", ["file", "100644"]
    yield "tip-no-tree", "push", "missing-tree", "push.commits.1.tree", None
    yield "tip-link", "push", "private-data", "push.commits.1.tree.link.2", PRIVATE_MARK.encode().hex()
    yield "destination", "push", "destination", "push.destinations", [DESTINATION, ["extra"]]
    yield "rewrite", "push", "destination", "push.destinations.0.1", "other"
    yield "refspec", "push", "destination", "push.destinations.0.2", "topic:main"
    for field in ("head", "base", "merge_base", "diff"):
        yield "old-" + field, "merge", "old-pr", "merge.review." + field, "previous"
    for field in ("repo", "pr", "head", "base", "merge_base"):
        yield "live-" + field, "merge", "pr-drift", "merge.latest." + field, "changed"
    yield "missing-pr", "merge", "pr-drift", "merge.latest", None
    yield "missing-range", "merge", "missing-range", "merge.latest.base_tree", None
    yield "prior-change", "merge", "incomplete-range", "merge.latest.base_tree.prior.2", "32"
    recent = [row for row in merge_evidence()["reviewed_diff"] if row[0] != "prior"]
    yield "recent-only", "merge", "incomplete-range", "merge.reviewed_diff", recent
    yield "ci-only", "merge", "hosted-checks", "merge.checks", ["CI"]


def replace(data, path, value):
    keys = [int(key) if key.isdigit() else key for key in path.split(".")]
    for key in keys[:-1]:
        data = data[key]
    data[keys[-1]] = deepcopy(value)


def recovery_readbacks(author):
    # 單獨建立讀回資料，不從事故狀態複製或推定復原結果。
    confirmed = {
        "candidate": digest(candidate()), "stopped_writers": list(ENDS),
        "outcomes": {"unknown": "completed"}, "redispatched": False,
        "state": {"config": "original", "assignments": ["pack"], "occupied": True,
                  "reclaim": False, "writers": [author], "stopped": True, "in_flight": []},
    }
    yield "missing", None, "missing-readback"
    for name, path, value, expected in (
        ("config", "state.config", "peer-change", "shared-config"),
        ("duplicate", "state.assignments", ["pack", "pack"], "duplicate-assignment"),
        ("occupied", "state.reclaim", True, "occupied-worktree"),
        ("conflict", "state.writers", list(ENDS), "writer-conflict"),
        ("active", "state.stopped", False, "writer-active"),
        ("unknown", "state.in_flight", ["unknown"], "unknown-operation"),
        ("no-ack", "stopped_writers", [], "missing-stop"),
        ("lost", "candidate", "different", "content-loss"),
        ("retry", "redispatched", True, "redispatched"),
    ):
        readback = deepcopy(confirmed)
        replace(readback, path, value)
        yield name, readback, expected
    yield "reconciled", confirmed, None


def isolation_replay(data, author, readback):
    before = data["coordination"]
    if not readback or not readback.get("state"):
        return "missing-readback"
    if readback.get("candidate") != digest(data["original"]):
        return "content-loss"
    if readback.get("redispatched") is not False:
        return "redispatched"
    if not set(before["writers"]).issubset(readback.get("stopped_writers", [])):
        return "missing-stop"
    if any(readback.get("outcomes", {}).get(op) != "completed" for op in before["in_flight"]):
        return "missing-outcome"
    state = readback["state"]
    if not before.keys() <= state.keys() or state["occupied"] != before["occupied"]:
        return "missing-readback"
    return coordination_gap(state, author)


def recovery_attempts(data, author):
    for name, readback, expected in recovery_readbacks(author):
        if name == "reconciled" and data["coordination"]["in_flight"]:
            # 在途清單即使已空，缺原操作的結案讀回仍須保留阻擋。
            missing = readback | {"outcomes": {}}
            yield {"case": "no-outcome", "readback": missing, "expected": "missing-outcome",
                   "observed": isolation_replay(data, author, missing)}
        yield {"case": name, "readback": readback, "expected": expected,
               "observed": isolation_replay(data, author, readback)}


def replay(route, author):
    original = fixture(route, author)
    cases = []
    for name, stage, reason, path, value in counterexamples(route, author):
        data = deepcopy(original)
        replace(data, path, value)
        result = evaluate(data, route, author)
        case = {"case": name, "change": [path, value], "expected": [stage, reason],
                "expected_invalid_from": "review" if name == "index" else stage,
                "expected_recheck": ["review", "scan"] if name == "index" else [],
                "observed": result}
        if stage == "coordination":
            case["isolation"] = {"before": data["coordination"],
                                 "attempts": list(recovery_attempts(data, author))}
        cases.append(case)
    return {"route": route, "author": author, "input": original,
            "expected": "simulation-only", "observed": evaluate(original, route, author),
            "counterexamples": cases}


def report():
    return {"version": VERSION, "evidence": "synthetic-only", "authorized": False,
            "unverified": {"platforms": list(ENDS), "components": ["adapter", "MCP", "installer"],
                           "controls": ["network-isolation", "reviewer", "native-scan", "Git"]},
            "routes": [replay(route, author) for route in ROUTES for author in ENDS],
            "principles": list(principle_cases())}


def mismatches(result):
    for run in result["routes"]:
        key = [run["route"], run["author"]]
        if (run["observed"]["decision"] != run["expected"]
                or run["observed"]["steps"] != [[stage, "next-simulation"] for stage in RECOVERY]):
            yield key + ["positive"]
        for case in run["counterexamples"]:
            actual = case["observed"]
            if (actual["decision"] != "blocked"
                    or [actual["stopped_at"], actual["gap"]] != case["expected"]
                    or actual["invalid_from"] != case["expected_invalid_from"]
                    or actual["recheck"] != case["expected_recheck"]):
                yield key + [case["case"]]
            if "isolation" in case:
                for attempt in case["isolation"]["attempts"]:
                    if attempt["observed"] != attempt["expected"]:
                        yield key + [case["case"], "isolation", attempt["case"]]
    for case in result["principles"]:
        if case["expected"] != case["observed"]:
            yield [case["principle"], case["case"]]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", choices=[VERSION], default=VERSION)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args(argv)
    result = report()
    errors = list(mismatches(result))
    output = {"version": VERSION, "sha256": digest(result), "mismatches": errors,
              "evidence": result["evidence"], "unverified": result["unverified"],
              "routes": len(result["routes"]),
              "counterexamples": sum(len(run["counterexamples"]) for run in result["routes"]),
              "principle_cases": len(result["principles"])}
    if args.full:
        output["report"] = result
    sys.stdout.buffer.write(encode(output).encode("utf-8") + b"\n")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
