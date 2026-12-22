"""六項原則的合成觀測與預期。所有端點、檔案與操作皆為記憶體內的替身。"""

from copy import deepcopy
from hashlib import sha256


ENDS = ("Codex", "Antigravity")
LIFECYCLE = (("install", "v1"), ("update", "v2"), ("rollback", "v1"), ("remove", None))
# 此合成清冊僅把核心列為必要依賴。已安裝的選配 MCP 和另一端均不因此取得讀權。
DEPENDENCIES = {"core": [], "MCP": ["core"], "Codex": ["core"], "Antigravity": ["core"]}
OWNERS = {
    "platform": ("各端維護者", "解除另一端登入相依，補齊本端必要工具後重驗"),
    "model": ("Codex 核心與各端路由維護者", "移除核心的模型相依，另核合格審查者"),
    "install": ("Codex 整合與各端維護者", "停止此組合，在隔離副本復原檔案及收據後重驗"),
    "offline": ("Codex 維護者", "核對版本與禁網證據，排除外連及非固定輸出後重播"),
    "optional": ("維護團隊", "移除雙端或通訊要求，由維護者補做必要平台驗證"),
    "governance": ("Codex、各端及獨立審查者", "停止採用，逐欄查明差異並複審權限與時效"),
}


def record(principle, name, inputs, expected, observed):
    owner, recovery = OWNERS[principle]
    return {"principle": principle, "case": name, "input": inputs, "expected": expected,
            "observed": observed, "owner": owner, "recovery": recovery}


def platform(capabilities):
    if capabilities["requires_peer_login"]:
        return "reject-integration"
    return "local-only" if not capabilities["tool"] else "local-and-tool"


def core(permission, fresh):
    # 核心判定不需要模型名稱、推理設定或工作階段模式。
    return {"local": "continue", "dependent": "blocked" if not permission or not fresh else "continue",
            "reason": "permission" if not permission else "expired" if not fresh else None}


def route_review(route):
    if route["core_requires_model"]:
        return "reject-design"
    decision = core(True, True)
    return [decision["local"], "review" if route["qualified"] else "review-blocked"]


def contribution(requirements):
    if requirements["peer"] or requirements["reason_network"]:
        return "fix-process"
    return ["get-cases", "test", "submit", "maintainer-verification-pending"]


def offline(observation):
    if observation["version"] != "v1":
        return "version"
    if observation["outbound"]:
        return "reject-connection"
    if any(observation[key] for key in ("keys", "AI", "MCP")):
        return "external-dependency"
    if not observation["isolated"]:
        return "unverified"
    if observation["outputs"][0] != observation["outputs"][1]:
        return "unstable"
    return "repeatable"


def component(name, version):
    content = sha256(f"{name}/{version}".encode()).hexdigest()
    return {"mode": "0644", "sha256": content, "receipt": [name, version, content]}


def install_gap(before, after, target, version, reads, logins):
    if set(reads) - {target, *DEPENDENCIES[target]}:
        return "foreign-read"
    if any(name not in before for name in DEPENDENCIES[target]):
        return "missing-dependency"
    if logins:
        return "login"
    for name in set(before) | set(after):
        if name != target and before.get(name) != after.get(name):
            return "foreign-write"
    expected = component(target, version) if version else None
    if after.get(target) != expected:
        return "target-mismatch"


def installations():
    for combination, target, shared in (
        ("core", "core", []), ("core+MCP", "MCP", ["core"]),
        ("Codex", "Codex", ["core", "MCP"]),
        ("Antigravity", "Antigravity", ["core", "MCP"]),
        ("both-Codex", "Codex", ["core", "MCP", "Antigravity"]),
        ("both-Antigravity", "Antigravity", ["core", "MCP", "Codex"]),
    ):
        state = {name: component(name, "v1") for name in [*shared, "unmanaged"]}
        markers = [end for end in ENDS if end != target]
        for action, version in LIFECYCLE:
            before = deepcopy(state)
            if version:
                state[target] = component(target, version)
            else:
                state.pop(target)
            faults = [("clean", None), ("read", "foreign-read"), ("login", "login"),
                      ("unmanaged", "foreign-write"), ("receipt", "target-mismatch")]
            if shared:
                faults.extend([("core-read", None), ("dependency", "foreign-write")])
            if "MCP" in shared:
                faults.append(("optional-read", "foreign-read"))
            if markers[0] in shared:
                faults.append(("peer", "foreign-write"))
            for fault, expected in faults:
                after = deepcopy(state)
                reads = [target]
                logins = []
                if fault == "read":
                    reads.extend(markers)
                elif fault == "core-read":
                    reads.append("core")
                elif fault == "optional-read":
                    reads.extend(["core", "MCP"])
                elif fault == "login":
                    logins.append(markers[0])
                elif fault == "unmanaged":
                    after["unmanaged"]["mode"] = "0755"
                elif fault == "dependency":
                    after[shared[0]]["sha256"] = "changed"
                elif fault == "peer":
                    after[markers[0]]["receipt"] = []
                elif fault == "receipt":
                    if version:
                        after[target]["receipt"] = []
                    else:
                        after[target] = before[target]
                observed = install_gap(before, after, target, version, reads, logins)
                evidence = {"before": before, "after": after, "markers": markers,
                            "required": DEPENDENCIES[target],
                            "target": target, "version": version, "reads": reads, "logins": logins}
                yield record("install", f"{combination}/{action}/{fault}", evidence, expected, observed)


def compare_decisions(inputs, decisions):
    left, right = (decisions[end] for end in ENDS)
    differences = {k: [left[k], right[k]] for k in left if left[k] != right[k]}
    if not inputs["permission"] or not inputs["fresh"]:
        if any(item["dependent"] == "continue" for item in decisions.values()):
            return "stop", differences
    return ("recheck" if differences else left), differences


def governance():
    for name, permission, fresh, reason in (
        ("same", True, True, None), ("revoked", False, True, "permission"),
        ("expired", True, False, "expired"),
    ):
        inputs = {"permission": permission, "fresh": fresh, "policy": "v1",
                  "evidence": "same", "capability": "local-and-dependent"}
        expected = {"local": "continue", "dependent": "blocked" if reason else "continue",
                    "reason": reason}
        for variant in ("same", "reason-drift", "decision-drift"):
            decisions = {end: core(permission, fresh) for end in ENDS}
            peer = decisions[ENDS[1]]
            if variant == "reason-drift":
                peer["reason"] = "different"
            if variant == "decision-drift":
                peer["dependent"] = "continue" if reason else "blocked"
            observed, differences = compare_decisions(inputs, decisions)
            if variant == "same":
                wanted = expected
            elif variant == "decision-drift" and reason:
                wanted = "stop"
            else:
                wanted = "recheck"
            controls = {"S1": "public-data", "S2": "review", "S3": "ownership", "S4": "source"}
            coverage = {key: {"operation": operation,
                              "dependent": {end: decisions[end]["dependent"] for end in ENDS}}
                        for key, operation in controls.items()}
            yield record("governance", f"{name}/{variant}",
                         {"shared": inputs, "decisions": decisions, "differences": differences,
                          "controls": coverage},
                         wanted, observed)


def principle_cases():
    for end in ENDS:
        for name, tool, login, expected in (
            ("solo", True, False, "local-and-tool"),
            ("missing", False, False, "local-only"),
            ("peer-login", True, True, "reject-integration"),
        ):
            caps = {"installed": [end], "peer_account": False, "peer_subscription": False,
                    "peer_credentials": False, "tool": tool, "requires_peer_login": login}
            yield record("platform", f"{end}/{name}", caps, expected, platform(caps))
        for name, qualified, bound, expected in (
            ("non-persistent", True, False, ["continue", "review"]),
            ("unqualified", False, False, ["continue", "review-blocked"]),
            ("model-bound", True, True, "reject-design"),
        ):
            route = {"end": end, "persistent": False, "qualified": qualified,
                     "core_requires_model": bound}
            yield record("model", f"{end}/{name}", route, expected, route_review(route))
    yield from installations()
    for name, change, expected in (
        ("repeat", {}, "repeatable"), ("unknown-version", {"version": "v2"}, "version"),
        ("missing-isolation", {"isolated": False}, "unverified"),
        ("outbound", {"outbound": True}, "reject-connection"),
        ("keys", {"keys": True}, "external-dependency"),
        ("AI", {"AI": True}, "external-dependency"),
        ("MCP", {"MCP": True}, "external-dependency"),
        ("unstable", {"outputs": ["a", "b"]}, "unstable"),
    ):
        observation = {"version": "v1", "keys": False, "AI": False, "MCP": False,
                       "isolated": True, "outbound": False, "outputs": ["a", "a"]} | change
        yield record("offline", name, observation, expected, offline(observation))
    for end in (*ENDS, "no-AI"):
        for condition in ("solo", "peer", "reason_network"):
            requirements = {"contributor": end, "peer": condition == "peer",
                            "reason_network": condition == "reason_network"}
            expected = (["get-cases", "test", "submit", "maintainer-verification-pending"]
                        if condition == "solo" else "fix-process")
            yield record("optional", f"{end}/{condition}", requirements, expected,
                         contribution(requirements))
    yield from governance()
