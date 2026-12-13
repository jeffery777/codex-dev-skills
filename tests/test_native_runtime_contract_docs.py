from __future__ import annotations

import json
import pathlib
import re
import subprocess
import tempfile
import unittest

import yaml


ROOT = pathlib.Path(__file__).resolve().parents[1]

ACTIVE_CANONICAL_GUIDANCE_FILES = (
    "docs/desktop-runtime-wrapper-v1-deprecation.md",
    "docs/native-runtime-capabilities.md",
    "docs/release-readiness.md",
    "docs/roadmap.md",
    "docs/runtime-compatibility.md",
    "docs/skill-selection-guide.md",
    "docs/source-classification.md",
)

RETIRED_WRAPPER_RUNNABLE_REFERENCE = re.compile(
    r"(?:"
    r"(?:python(?:3)?|project-python)(?:[^\n]|\\\n){0,240}"
    r"(?:scripts[/\\.]?)?desktop[_-]?runtime[_-]"
    r"|(?:from|import)\s+(?:scripts\.)?desktop[_-]?runtime[_-]"
    r"|(?:\./)?scripts/desktop[_-]?runtime[_-]"
    r")",
    re.IGNORECASE,
)


def read(relative_path: str) -> str:
    return (ROOT / relative_path).read_text(encoding="utf-8")


def read_skill(relative_path: str) -> str:
    """Read the entry and its reachable operation references, not every file."""
    entry = ROOT / relative_path
    pending = [entry]
    visited: set[pathlib.Path] = set()
    documents: list[str] = []
    while pending:
        path = pending.pop()
        if path in visited:
            continue
        visited.add(path)
        text = read_scanned_guidance(path)
        documents.append(text)
        for link in re.findall(r"\]\(([^)#]+\.md)(?:#[^)]*)?\)", text):
            target = (path.parent / link).resolve()
            if target.is_relative_to(entry.parent / "references"):
                pending.append(target)
    return "\n".join(documents)


def read_scanned_guidance(path: pathlib.Path, root: pathlib.Path = ROOT) -> str:
    relative_path = path.relative_to(root).as_posix()
    if path.is_symlink():
        raise ValueError(f"active guidance must not be a symlink: {relative_path}")
    try:
        resolved_path = path.resolve(strict=True)
    except FileNotFoundError as exc:
        raise ValueError(f"active guidance path is missing: {relative_path}") from exc
    if not resolved_path.is_relative_to(root.resolve()):
        raise ValueError(
            f"active guidance must resolve inside the repository: {relative_path}"
        )
    return resolved_path.read_text(encoding="utf-8")


def collect_active_guidance(
    active_roots: tuple[pathlib.Path, ...],
    repo_root: pathlib.Path = ROOT,
) -> list[pathlib.Path]:
    collected: list[pathlib.Path] = []
    for active_root in active_roots:
        relative_root = active_root.relative_to(repo_root).as_posix()
        if active_root.is_symlink():
            raise ValueError(
                f"active guidance root must not be a symlink: {relative_root}"
            )
        if not active_root.exists():
            continue
        resolved_root = active_root.resolve(strict=True)
        if not resolved_root.is_relative_to(repo_root.resolve()):
            raise ValueError(
                "active guidance root must resolve inside the repository: "
                f"{relative_root}"
            )
        collected.extend(
            path
            for path in active_root.rglob("*")
            if path.is_file() or path.is_symlink()
        )
    return collected


def is_untracked_python_bytecode_cache(path: pathlib.Path) -> bool:
    return (
        not path.is_symlink()
        and path.is_file()
        and path.suffix == ".pyc"
        and "__pycache__" in path.parts
    )


class NativeRuntimeContractDocsTests(unittest.TestCase):
    def test_orchestrator_reporting_survives_packaging_and_handoff(self):
        for root in (ROOT, ROOT / "plugin/codex-dev-skills"):
            policy = (root / "policies/context-continuity-policy.md").read_text()
            section = policy.split("## Orchestrator reporting", 1)[1].split("\n## ", 1)[0]
            text = " ".join(section.split())
            for rule in (
                "Decision needed", "Recommend one", "Objective unfinished",
                "next concrete step or development item", "why it comes first",
                "Objective complete", "say explicitly that the task is complete",
                "Until acceptance, the source reports", "the successor owns reporting",
            ):
                self.assertIn(rule, text)
            for name in ("project-orchestrator", "project-delivery", "task-continuation",
                         "milestone-continuation", "loop-engineering"):
                with self.subTest(root=root, skill=name):
                    skill = (root / "skills" / name / "SKILL.md").read_text()
                    self.assertIn("context-continuity-policy.md", skill)
                    self.assertIn("Orchestrator reporting", skill.split("## Output", 1)[1])
            templates = root / "templates/orchestration"
            for name, marker in (
                ("current-task-summary", "If verified complete"),
                ("next-session-prompt", "Last user update"),
                ("task-continuation-report", "preferred-option-and-why"),
            ):
                self.assertIn(marker, (templates / (name + ".template.md")).read_text())

    def test_contract_covers_capability_families_and_authority(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")

        for heading in (
            "## Authority Mapping",
            "### Native goal",
            "### Shared subagents",
            "### Scheduler",
            "### Desktop thread control plane",
            "### Hooks",
            "### Sequential fallback",
        ):
            with self.subTest(heading=heading):
                self.assertIn(heading, contract)

        self.assertIn("completion authority", contract)
        self.assertIn("clientThreadId", contract)
        self.assertIn("explicit user request", contract)
        self.assertIn("callable schema", contract)
        self.assertIn("call-site validation", contract)
        self.assertIn("private-state boundaries", contract)
        self.assertIn("external-write authorization", contract)
        self.assertIn("fail-closed handling", contract)
        self.assertIn("default non-execution", contract)

    def test_subagent_delegation_is_cross_runtime(self) -> None:
        policy = read("policies/runtime-compatibility-policy.md")
        loop_skill = read("skills/loop-engineering/SKILL.md")
        desktop_delivery = read("skills/desktop-project-delivery/SKILL.md")
        combined = "\n".join((policy, loop_skill, desktop_delivery))

        self.assertIn("Subagent delegation is shared", combined)
        self.assertIn("Ordinary subagent delegation is not Desktop-only", desktop_delivery)
        self.assertNotRegex(
            combined,
            re.compile(r"Desktop-only behavior includes[^\n]*worker delegation", re.IGNORECASE),
        )

    def test_desktop_skills_are_thin_adapters(self) -> None:
        thread_skill = read_skill("skills/desktop-thread-delegation/SKILL.md")
        delivery_skill = read("skills/desktop-project-delivery/SKILL.md")

        self.assertIn("thin Desktop UX adapter", thread_skill)
        self.assertIn("thin UX adapter", delivery_skill)
        self.assertRegex(thread_skill, re.compile(r"shared\s+subagent delegation"))
        self.assertIn("shared `project-delivery` workflow", delivery_skill)
        self.assertIn("Creating a new or background Desktop task requires an explicit user request", thread_skill)

    def test_desktop_thread_adapter_does_not_own_task_selection(self) -> None:
        readme = read("README.md")
        guide = read("docs/skill-selection-guide.md")
        thread_skill = read_skill("skills/desktop-thread-delegation/SKILL.md")
        example = read("examples/desktop-thread-delegation.md")
        combined = "\n".join((readme, guide, thread_skill, example))

        self.assertIn("already selected by shared orchestration", combined)
        self.assertNotIn(
            "desktop-thread-delegation to choose the next safe task",
            combined,
        )
        self.assertNotIn(
            "Desktop should choose the next safe task",
            combined,
        )
        self.assertNotIn("- Candidate tasks and statuses", thread_skill)
        self.assertNotIn("- Selected next safe task", thread_skill)

    def test_desktop_wait_observation_is_host_aware_and_non_authoritative(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        adapter = read("docs/runtime-adapter-v2.md")
        thread_skill = read_skill("skills/desktop-thread-delegation/SKILL.md")
        combined = "\n".join((contract, adapter, thread_skill))

        self.assertIn("wait_threads", combined)
        self.assertIn("hostId", combined)
        self.assertIn("afterCursor", combined)
        self.assertIn("one to eight", combined)
        self.assertIn("compact progress snapshots", combined)
        self.assertRegex(combined, re.compile(r"snapshot never proves\s+completion"))

    def test_desktop_fork_preserves_remote_host_identity(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        adapter = read("docs/runtime-adapter-v2.md")
        thread_skill = read_skill("skills/desktop-thread-delegation/SKILL.md")
        example = read("examples/desktop-thread-delegation.md")
        evidence = read(
            "docs/codex-runtime-compatibility-evidence-2026-08-12.md"
        )
        combined = "\n".join(
            (contract, adapter, thread_skill, example, evidence)
        )

        for expected in (
            "source task anchors the host",
            "no caller-supplied `hostId`",
            "supported registry",
            "destinationHostId",
            "unresolved remote child",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, combined)

        self.assertRegex(
            combined,
            re.compile(
                r"(?:does not|doesn't)\s+guarantee\s+`hostId`",
                re.IGNORECASE,
            ),
        )

    def test_chatgpt_desktop_name_preserves_runtime_layers(self) -> None:
        readme = read("README.md")
        compatibility = read("docs/runtime-compatibility.md")
        evidence = read("docs/codex-runtime-compatibility-evidence-2026-07-31.md")
        contract = read("docs/native-runtime-capabilities.md")
        combined = "\n".join((readme, compatibility, evidence, contract))

        self.assertIn("ChatGPT desktop app", combined)
        self.assertIn("compatibility labels", combined)
        self.assertIn("shared reasoning or subagent delegation", combined)
        self.assertIn("thin adapters", evidence)
        self.assertIn("App-server remains a separate JSON-RPC contract family", evidence)

    def test_historical_runtime_evidence_preserves_live_observation_limits(self) -> None:
        evidence = read("docs/codex-runtime-compatibility-evidence-2026-09-11.md")

        for expected in (
            "0.154.0",
            "26.903.71938",
            "8576",
            "0.153.4",
            "codex mcp-server",
            "deprecated",
            "codex exec",
            "Codex app-server",
            "version",
            "list_projects",
            "create_thread",
            "fork_thread",
            "wait_threads",
            "automation_update",
            "startingState",
            "threadId",
            "clientThreadId",
            "external MCP servers",
            "native Desktop task/thread tools",
            "create_sidebar_section",
            "move_thread_to_sidebar_section",
            "reorder_sidebar_sections",
            "desktop-sidebar-organization",
            "set_thread_archived",
            "get_usage_limits",
            "load_workspace_dependencies",
            "observed and locally qualified public-help surface",
            "Production adapter hardening",
            "stage=child-identity; errno=1",
            "CODEX_PUBLIC_HELP_EXECUTABLE",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, evidence)

        self.assertNotIn("all MCP server support is deprecated", evidence)
        self.assertIn(
            "These descriptions are current-session evidence, not a published stable schema",
            evidence,
        )
        self.assertIn("must not collapse", evidence)

    def test_latest_runtime_evidence_links_preserve_separate_runtime_boundaries(self) -> None:
        evidence_path = "docs/codex-runtime-compatibility-evidence-2026-09-16.md"
        evidence = read(evidence_path)
        for expected in (
            "0.154.0", "26.908.70816", "9275", "0.154.0-alpha.6.2",
            "schemaVersion 2", "schemaVersion 4", "thin adapters",
            "沒有 live model start／resume／fork", "root usage",
            "stage=child-identity; errno=1", "公開 help PASS 不代表執行成功",
            "current-session evidence, not a published stable schema",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, evidence)

        for relative_path in (
            "README.md",
            "docs/runtime-compatibility.md",
            "docs/native-runtime-capabilities.md",
            "docs/runtime-adapter-v2.md",
        ):
            with self.subTest(maintained_pointer=relative_path):
                self.assertIn(
                    pathlib.Path(evidence_path).name,
                    read(relative_path),
                )

        self.assertTrue(
            (ROOT / "docs/codex-runtime-compatibility-evidence-2026-07-31.md").is_file()
        )
        self.assertTrue(
            (ROOT / "docs/codex-runtime-compatibility-evidence-2026-08-12.md").is_file()
        )
        self.assertTrue(
            (ROOT / "docs/codex-runtime-compatibility-evidence-2026-08-18.md").is_file()
        )
        self.assertTrue(
            (ROOT / "docs/codex-runtime-compatibility-evidence-2026-08-19.md").is_file()
        )
        self.assertTrue(
            (ROOT / "docs/codex-runtime-compatibility-evidence-2026-08-25.md").is_file()
        )
        self.assertTrue(
            (ROOT / "docs/codex-runtime-compatibility-evidence-2026-08-28.md").is_file()
        )
        self.assertTrue(
            (ROOT / "docs/codex-runtime-compatibility-evidence-2026-08-31.md").is_file()
        )
        self.assertTrue(
            (ROOT / "docs/codex-runtime-compatibility-evidence-2026-09-01.md").is_file()
        )
        self.assertTrue(
            (ROOT / "docs/codex-runtime-compatibility-evidence-2026-09-04.md").is_file()
        )

    def test_desktop_sidebar_organization_skill_is_separate_and_fail_closed(self) -> None:
        skill = read("skills/desktop-sidebar-organization/SKILL.md")

        self.assertIn("Runtime compatibility: desktop", skill)
        self.assertIn("separate", skill)
        self.assertIn("desktop-thread-delegation", skill)
        self.assertIn("list_threads", skill)
        self.assertIn("list_projects", skill)
        self.assertIn("fresh", skill)
        self.assertIn("dry-run plan", skill)
        self.assertIn("exact-target authority", skill)
        self.assertIn("response shape", skill)
        self.assertIn("post-mutation readback", skill)
        self.assertIn("exact deleted `sectionId` is absent", skill)
        self.assertIn("every member observed in preflight", skill)
        self.assertIn("perform no compensating", skill)
        self.assertIn("fail closed", skill)

        for callable_name in (
            "create_sidebar_section",
            "rename_sidebar_section",
            "delete_sidebar_section",
            "move_thread_to_sidebar_section",
            "move_project_to_sidebar_section",
            "reorder_section",
            "reorder_sidebar_projects",
            "reorder_sidebar_sections",
        ):
            with self.subTest(callable_name=callable_name):
                self.assertIn(callable_name, skill)

        for requirement in (
            "pinned",
            "chats",
            "threads",
            "clientThreadId",
            "untrusted display input",
            "Duplicate names",
            "complete-list reorder preconditions",
            "exactly once",
            "partial-list semantics",
            "high-risk human gate",
            "destructive human gate",
            "live sidebar mutation",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, skill)

        for disallowed in (
            "Desktop databases",
            "codex app-server",
            "wrapper daemon",
            "UI scraping",
        ):
            with self.subTest(disallowed=disallowed):
                self.assertIn(disallowed, skill)

    def test_sidebar_heading_reorder_does_not_require_builtin_custom_identity(self) -> None:
        skill = read("skills/desktop-sidebar-organization/SKILL.md")
        for marker in (
            "every current custom `sectionId` exactly once",
            "`pinned`、",
            "`orbit`（Your dot）",
            "`agents`、`chats`、`projects`",
            "省略者保留原位置",
            "自訂區塊不可省略",
            "整份 payload 不可有重複 ID",
            "`threads` 與 `null` 不屬於此排序操作",
            "registry 分類也不是排序 payload 清單",
            "不能因此取得 rename／delete 權限",
            "不把 registry 分類順序當作成功",
            "不補送另一輪排序",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, skill)
        self.assertNotIn("`sectionId` before deletion, rename, or reorder", skill)
        self.assertIn('["section-b", "section-a"]', skill)
        self.assertIn("省略 `section-a`、重複 `projects` 或加入 `threads` 都不能送出", skill)

    def test_sidebar_preferences_have_an_action_scoped_reference(self) -> None:
        entry = read("skills/desktop-sidebar-organization/SKILL.md")
        relative = "skills/desktop-sidebar-organization/references/preferences.md"
        body = read(relative)
        self.assertIn("references/preferences.md", entry)
        self.assertIn("不套用\ncomplete-list reorder 前置", entry)
        self.assertIn("Runtime compatibility: desktop", body)
        for path in ("README.md", "docs/runtime-adapter-v2.md"):
            with self.subTest(path=path):
                self.assertIn(relative, read(path))
        for path in ("docs/native-runtime-capabilities.md", "docs/runtime-adapter-v2.md"):
            with self.subTest(path=path):
                self.assertIn("update_sidebar_preferences", read(path))
        for entrypoint in ("cli-session-handoff", "desktop-thread-delegation"):
            self.assertNotIn("references/preferences.md", read(f"skills/{entrypoint}/SKILL.md"))

    def test_sidebar_preference_payload_examples_match_the_callable(self) -> None:
        body = read("skills/desktop-sidebar-organization/references/preferences.md")
        examples = [json.loads(block) for block in re.findall(r"```json\n(.*?)\n```", body, re.S)]
        # The public operation updates shared sorting or one surface's grouping;
        # these examples must not replay a snapshot or supply object identifiers.
        self.assertEqual([
            {"sorting": {"chats": "updated_at"}},
            {"grouping": {"mode": "connection", "surface": "work"}},
        ], examples)
        for example in examples:
            with self.subTest(example=example):
                self.assertTrue(set(example) <= {"sorting", "grouping"})
                if "sorting" in example:
                    self.assertTrue(set(example["sorting"]) <= {"chats", "projects", "pinned"})
                    self.assertTrue(set(example["sorting"].values()) <= {"manual", "updated_at"})
                    if {"chats", "projects"} <= set(example["sorting"]):
                        self.assertEqual(example["sorting"]["chats"], example["sorting"]["projects"])
                if "grouping" in example:
                    self.assertEqual({"mode", "surface"}, set(example["grouping"]))
                    self.assertIn(example["grouping"]["mode"], {"project", "connection", "list"})
                    self.assertIn(example["grouping"]["surface"], {"codex", "work"})

    def test_sidebar_preference_contract_preserves_scope_and_uncertainty(self) -> None:
        body = read("skills/desktop-sidebar-organization/references/preferences.md")
        for marker in (
            "共用於 Codex／Work", "不是專案項目的排列", "省略欄位保持不變",
            "不把完整 snapshot", "只改 Codex 的排序、Work 保持不變",
            "本 adapter 在 grouping payload 明確傳入", "不能僅由執行環境叫 Codex",
            "`list_threads` 沒有 surface selector", "不能拿它\n   當 Work 的 snapshot",
            "不在另一部分尚未釐清時先套用一半", "回報 `no-op`", "不呼叫 mutation",
            "不得為 reorder 自動切換 sorting", "不假定固定外層 envelope",
            "未指定欄位出現漂移", "回報 `unverified`", "不自動重送、不補償性還原",
            "不證明兩個 UI 已完成重新渲染", "不證明 live mutation",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, body)
        for marker in (
            "Recents 與專案內任務共用", "`sorting.chats` 的別名",
            "當次 schema 不接受\n`priority`", "同時提供時必須一致",
            "優先只送 `sorting.chats`", "不要求它一定存在",
            "兩者\n   都存在卻不同時", "要求只改專案內排序、Recents",
            "不以別名假裝隔離作用範圍",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, body)
        evidence = "codex-runtime-compatibility-evidence-2026-09-25.md"
        for path in ("README.md", "docs/runtime-compatibility.md", "docs/runtime-adapter-v2.md"):
            self.assertIn(evidence, read(path))
        self.assertIn("Issue #301", read(f"docs/{evidence}"))

    def test_updated_desktop_contracts_preserve_source_and_backing_kind_boundaries(self) -> None:
        worktree = read("skills/desktop-project-delivery/references/current-worktree.md")
        self.assertNotIn("省略 `ref` 從 repository 的 remote default branch", worktree)
        self.assertNotIn("不改變目前\ntask 的 cwd", worktree)
        for path in (
            "skills/desktop-thread-delegation/references/create-fork.md",
            "docs/native-runtime-capabilities.md",
            "docs/runtime-adapter-v2.md",
        ):
            body = read(path)
            with self.subTest(path=path):
                for marker in ("ChatGPT", "local executor", "Codex", "threadId",
                               "codexCloud", "environmentConfigId", "list_cloud_environments"):
                    self.assertIn(marker, body)
        for path in ("docs/native-runtime-capabilities.md", "docs/runtime-adapter-v2.md"):
            body = read(path)
            with self.subTest(path=path):
                self.assertIn("attach_worktree", body)
                self.assertIn("sourceRoot", body)
                self.assertNotIn("An omitted `ref` means the remote", body)
                self.assertNotIn("省略 `ref` 從 remote default branch", body)

    def test_current_task_worktree_has_an_independent_desktop_reference(self) -> None:
        entry = read("skills/desktop-project-delivery/SKILL.md")
        reference_path = "skills/desktop-project-delivery/references/current-worktree.md"
        body = read(reference_path)
        self.assertIn("references/current-worktree.md", entry)
        self.assertIn(reference_path, read("README.md"))
        for marker in (
            "`create_worktree`",
            "必填 `allowAsync: true` 與明確 `ref`",
            "`sourceRoot`",
            "detached HEAD",
            "`allowAsync: true`",
            "`list_attachments({})`",
            "`attachments`",
            "舊 host 可能僅回 PR",
            "工作樹不存在、沒有 owner 或可以重建",
            "工具接受範圍不等於使用者授權",
            "`attach_worktree`",
            "unrelated chat",
            "後續回合的 cwd",
            "`restore_worktree`",
            "`operationId`",
            "`get_worktree_creation_status`",
            "`completed`",
            "未提交修改不會複製",
            "不執行 environment setup scripts",
            "不能假設當輪所有工具已自動切換 cwd",
            "不會自動授予 sandbox permissions",
            "後續工具明確使用回傳目錄",
            "不要為登錄失敗再次呼叫 `create_worktree`",
            "不猜測未公開的 response 欄位名稱",
            "不是新 task、history fork 或 handoff",
            "scripts/project-python",
            "不自動建立 live 工作樹",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, body)
        # Checkout isolation does not add a user-task dispatch mode or payload.
        thread_entry = read("skills/desktop-thread-delegation/SKILL.md")
        self.assertNotIn("current-worktree.md", thread_entry)
        self.assertIn("不新增共享任務模式", entry)
        self.assertIn("CLI 依其 Git／shell 路徑處理", body)

    def test_desktop_cloud_targets_require_current_schema_support(self) -> None:
        for path in (
            "skills/desktop-thread-delegation/references/create-fork.md",
            "docs/native-runtime-capabilities.md",
            "docs/runtime-adapter-v2.md",
        ):
            body = read(path)
            with self.subTest(path=path):
                self.assertIn("schema accepts only `project` and `projectless`", " ".join(body.split()))
                self.assertIn("alone does not establish cloud creation support", body)
                self.assertIn("not a substituted destination", body)
                self.assertNotIn("`project`, `projectless`, `codexCloud`, or `chatgptWorkCloud` union", body)

    def test_desktop_history_listing_keeps_query_and_sidebar_boundaries(self) -> None:
        for path in (
            "skills/desktop-thread-delegation/references/observe-handoff.md",
            "docs/native-runtime-capabilities.md",
            "docs/runtime-adapter-v2.md",
        ):
            body = " ".join(read(path).split())
            with self.subTest(path=path):
                for marker in ('mode: "recent"', 'mode: "history"', "`source`", "`archived`",
                               "`hostId` only for Codex", "`threads` and `nextCursor`",
                               "same source, host, project, and archived", "empty page", "no cursor remains",
                               "current sidebar membership", "complete-list reorder evidence",
                               "`projectId` filters active ChatGPT history only",
                               '`source: "chatgpt"`, and `archived: false`',
                               "private project ID returned by `list_projects`",
                               "Omit it for Codex, recent, and archived queries",
                               "Keep project IDs private",
                               "omit `cursor` and start from the first page"):
                    self.assertIn(marker, body)

    def test_cli_0174_approval_guidance_preserves_explicit_executor_controls(self) -> None:
        body = " ".join(read("skills/cli-session-handoff/references/non-interactive.md").split())
        for marker in (
            "Resume and fork inherit the source approval policy and reviewer independently",
            "Interactive approval requests are rejected",
            "The executor uses the fixed config argument",
            'approval_policy="never"',
            "is not forwarded to exec in this version",
            "Do not add caller-controlled config",
            "overrides can persist in the resulting session",
            "not saved-policy inheritance or sandbox enforcement",
            "do not transfer qualification between these routes",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, body)

    def test_cli_dashboard_deletion_keeps_separate_manual_authority(self) -> None:
        body = read("skills/cli-session-handoff/references/dashboard-queue.md")
        for marker in (
            "hide、archive、delete",
            "managed-worktree",
            "Task delete 與 managed-worktree delete 分開核對精確",
            "preview 與復原方式",
            "取得明確刪除授權",
            "clean 不代表可",
            "不擴大 private-clone executor",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, body)

    def test_checkout_selection_keeps_preference_and_execution_isolation_distinct(self) -> None:
        policy = read("skills/project-orchestrator/SKILL.md")
        for marker in (
            "user's and repository's preferences",
            "writer ownership", "actual isolation needs",
            "Explain a departure", "not a universal worktree policy",
            "Placement selection does not authorize a new conversation",
            "private clone is a separate execution",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, policy)
        self.assertIn("優先沿用 local checkout", read("AGENTS.md"))
        cli = read_skill("skills/cli-session-handoff/SKILL.md")
        for marker in (
            "Do not import Desktop `create_thread` defaults",
            "local preference never removes clone isolation or the clean-source checks",
            "this manual adapter does not create it",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, cli)

    def test_recipient_verification_precedes_transfer_on_both_surfaces(self) -> None:
        policy = read("policies/context-continuity-policy.md")
        section = policy.split("### Recipient verification", 1)[1].split("### ", 1)[0]
        section = " ".join(section.split())
        for marker in (
            "recipient and turn", "self-report alone cannot establish a match",
            "required value is missing or mismatched, withhold acceptance",
            "Never start an unverified writer", "For a preference alone",
            "keep the source stopped", "Resolve the original destination",
            "exclusive ownership", "integration with the parent",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, section)
        for path, boundary in (
            ("project-orchestrator/SKILL.md", "Reuse existing authority"),
            ("cli-session-handoff/references/fresh-continuation.md", "original ledger entry"),
            ("desktop-thread-delegation/references/fresh-rollover.md", "keep acceptance pending"),
        ):
            with self.subTest(path=path):
                body = " ".join(read("skills/" + path).split())
                self.assertIn("Recipient verification", body)
                self.assertIn("model and reasoning effort", body)
                self.assertIn(boundary, body)

    def test_desktop_local_rollover_keeps_checkpoint_and_writer_checks(self) -> None:
        body = read("skills/desktop-thread-delegation/references/fresh-rollover.md")
        for marker in (
            "clean saved checkout", "checkpoint branch/HEAD",
            "exclusive ownership", "do not pass `startingState`",
            "silently switch branches", "explicitly requested",
            '"onMissing":"error"', "source performs no further repository writes",
            "Only an exact match activates it as the sole writer",
            "without dispatch", "resolve identity",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, body)

    def test_active_desktop_guidance_does_not_restore_old_placement_or_history_contract(self) -> None:
        paths = (
            "README.md", "docs/runtime-compatibility.md", "docs/runtime-adapter-v2.md",
            "examples/desktop-thread-delegation.md", "examples/runtime-adapter-boundary.md",
            "skills/desktop-thread-delegation/references/create-fork.md",
        )
        for path in paths:
            body = " ".join(read(path).split())
            with self.subTest(path=path):
                self.assertIn("interrupted active turn", body)
                self.assertNotIn("Git project defaults to `worktree`", body)
                self.assertNotIn("Git projects default to worktree", body)
                self.assertNotIn("worktree creation by default", body)
                self.assertNotIn("project worktree by default", body)
                self.assertNotIn("project local only", body)
                self.assertNotIn("only completed source history", body)
                self.assertNotIn("explicitly requests the saved project checkout", body)

    def test_sidebar_authority_and_discovery_are_action_scoped(self) -> None:
        skill = read("skills/desktop-sidebar-organization/SKILL.md")
        self.assertIn("the user does not need to provide raw IDs or callable names", skill)
        self.assertIn("Obtain one fresh snapshot from the registry needed", skill)
        self.assertIn("Read both only when the action needs", skill)
        self.assertIn("Existing authority", skill)
        self.assertIn("routine reversible create/rename/move/reorder", skill)
        self.assertIn("`delete_sidebar_section` retains its destructive", skill)
        self.assertIn("changed scope/membership/effect", skill)
        self.assertNotIn("exact full ordered ID list", skill)
        self.assertNotIn("Immediately before planning and immediately again", skill)

    def test_thread_discovery_distinguishes_absence_from_unknown(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        rows = {line.split("|")[1].strip(): line for line in contract.splitlines()
                if line.startswith("| `")}
        cases = {
            "initial-present": ("available", "初始 callable"),
            "initial-missing/deferred-present": ("available", "正式搜尋"),
            "searched-no-result": ("unavailable", "完整覆蓋"),
            "unobservable": ("unknown", "schema"),
            "incompatible": ("不相容", "payload"),
        }
        for state, expected in cases.items():
            with self.subTest(state=state):
                for value in expected:
                    self.assertIn(f"`{value}`" if value in ("available", "unavailable", "unknown") else value, rows[f"`{state}`"])
        for skill in ("cli-session-handoff", "desktop-thread-delegation", "project-orchestrator"):
            entry = read(f"skills/{skill}/SKILL.md")
            for boundary in ("Thread Capability Discovery", "unknown", "namespace/schema"):
                self.assertIn(boundary, entry)
        self.assertIn("Skill progressive disclosure", contract)
        self.assertIn("runtime deferred discovery", contract)
        self.assertIn("不可虛構 `tool_search`", contract)
        self.assertIn("搜尋失敗、截斷", contract)

    def test_tui_payload_and_turn_contract_is_separate(self) -> None:
        entry = read("skills/cli-session-handoff/SKILL.md")
        self.assertIn("references/native-tui.md", entry)
        tui = read("skills/cli-session-handoff/references/native-tui.md")
        rows = {line.split("|")[1].strip(): [cell.strip() for cell in line.split("|")[2:-1]]
                for line in tui.splitlines() if line.startswith("| `codex_tui.")}
        self.assertEqual(["`prompt`", "`title`, `model`"], rows["`codex_tui.create_thread`"][:2])
        self.assertEqual(["無", "`threadId`"], rows["`codex_tui.fork_thread`"][:2])
        self.assertIn("立即啟動", rows["`codex_tui.create_thread`"][2])
        self.assertIn("fork 不啟動", rows["`codex_tui.fork_thread`"][2])
        for response_field in ("threadId", "sourceThreadId", "environment", "continuation"):
            self.assertIn(f"`{response_field}`", rows["`codex_tui.fork_thread`"][2])
        self.assertIn('`{"type":"same-directory"}`', tui)
        self.assertIn("不能倒灌成 fork 輸入", tui)
        for boundary in ("未知欄位會被拒絕", "`target`", "`projectId`", "`environment`",
                         "`thinking`", "`hostId`", "單一 writer", "授權", "不重複 create",
                         "不發明 `clientThreadId`", "recursive session dispatch"):
            self.assertIn(boundary, tui)
        self.assertNotIn("Automated operations require a clean worktree", entry)
        desktop = read("skills/desktop-thread-delegation/references/create-fork.md")
        self.assertIn("TUI 同名 create/fork 必須回到 CLI adapter", desktop)

    def test_tui_prompt_examples_count_utf8_bytes(self) -> None:
        tui = read("skills/cli-session-handoff/references/native-tui.md")
        self.assertIn('len(prompt.encode("utf-8"))', tui)
        # Validate the documented boundary examples without running a native tool.
        for count, suffix, byte_count in ((333, "a", 1000), (334, "", 1002)):
            prompt = "中" * count + suffix
            with self.subTest(byte_count=byte_count):
                self.assertEqual(byte_count, len(prompt.encode("utf-8")))
                self.assertLess(len(prompt), 1000)
                self.assertIn(f"{byte_count:,}", tui)
        self.assertIn("不得截斷掉 scope、authority", tui)
        self.assertIn("不可自動拆成多次 send", tui)

    def test_tui_prompt_escape_expansion_has_a_separate_limit(self) -> None:
        tui = read("skills/cli-session-handoff/references/native-tui.md")
        self.assertIn("必要而非充分", tui)
        self.assertIn("1,256 UTF-8 bytes", tui)
        self.assertIn("送入工具的仍是原始 prompt", tui)
        # Point-in-time upstream envelope: this fixture never dispatches a tool.
        source_id = "00000000-0000-0000-0000-000000000000"
        cases = (("&" * 224, 1252), ("&" * 225, 1257), ("&" * 300, 1632),
                 ("<" * 281, 1256), (">" * 282, 1260), ("中" * 333 + "a", 1132))
        for prompt, expected in cases:
            with self.subTest(expected=expected):
                escaped = prompt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                envelope = (f"<codex_delegation>\n  <source_thread_id>{source_id}</source_thread_id>"
                            f"\n  <input>{escaped}</input>\n</codex_delegation>")
                self.assertLessEqual(len(prompt.encode("utf-8")), 1000)
                self.assertEqual(expected, len(envelope.encode("utf-8")))
        for documented_count in ("1,252", "1,257", "1,632"):
            self.assertIn(documented_count, tui)

    def test_runtime_operation_references_are_reachable_and_preserve_boundaries(self) -> None:
        expected = {
            "cli-session-handoff": {
                "non-interactive.md": ("private clone", "exact UUID", "--example"),
                "fresh-continuation.md": ("checkpoint digest", "no recursive handoff", "no second session call"),
                "interactive-fork.md": ("exclusive", "tui.resume_cwd", "manual interactive"),
                "dashboard-queue.md": ("argv token", "canonical UUID", "dispatch/wakeup evidence"),
            },
            "desktop-thread-delegation": {
                "create-fork.md": ("clientThreadId", "observed `projectId`", "source task must stop writing"),
                "fresh-rollover.md": ("sole writer", "onMissing", "Exact replay"),
                "observe-handoff.md": ("afterCursor", "hostId", "snapshot never proves completion"),
                "share.md": ("complete thread", "audience", "exposes no revoke operation"),
            },
        }
        for skill_name, references in expected.items():
            entry = read(f"skills/{skill_name}/SKILL.md")
            for reference, boundaries in references.items():
                with self.subTest(skill=skill_name, reference=reference):
                    self.assertIn(f"references/{reference}", entry)
                    body = read(f"skills/{skill_name}/references/{reference}")
                    for boundary in boundaries:
                        self.assertIn(boundary, body)
        for skill_name in expected:
            body = read_skill(f"skills/{skill_name}/SKILL.md")
            self.assertIn("recursive session dispatch", body)
            self.assertIn("private", body)

    def test_installed_invocation_does_not_assume_source_checkout(self) -> None:
        cli = read("skills/cli-session-handoff/references/non-interactive.md")
        self.assertIn('"$HANDOFF_PYTHON" "$HANDOFF_SKILL_DIR/scripts/', cli)
        self.assertIn("Only while maintaining a source checkout", cli)
        self.assertIn("installed `loop-engineering` dependency", cli)
        for name in ("memory-operation-v0", "memory-qualification-v0", "memory-sqlite-v0"):
            with self.subTest(reference=name):
                body = read(f"skills/loop-engineering/references/{name}.md")
                self.assertIn('"$LOOP_PYTHON" "$LOOP_SKILL_DIR/scripts/', body)
                self.assertIn("already", body)
                self.assertIn("pinned resolver", body)
                self.assertNotIn("./scripts/project-python <installed-loop-engineering>", body)

    def test_active_runtime_example_has_no_retired_helper_teaching(self) -> None:
        example = read("examples/runtime-adapter-boundary.md")
        self.assertIn("native tools directly after call-site validation", example)
        self.assertIn("non-executable historical example", example)
        for retired_operation in (
            "normalize-runtime-capability-metadata",
            "plan-thread-action",
            "preflight-create-thread-runtime-call",
            "preflight-read-thread-runtime-call",
            "compare-runtime-contract-evidence",
        ):
            self.assertNotIn(retired_operation, example)
        historical = read("docs/history/runtime-adapter-v1-example.md")
        self.assertIn("Historical, non-executable record", historical)
        self.assertIn("Every helper and helper-shaped JSON contract below is", historical)
        self.assertIn("retired", historical)

    def test_cli_queue_and_desktop_share_preserve_runtime_layers(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        compatibility = read("docs/runtime-compatibility.md")
        cli_skill = read_skill("skills/cli-session-handoff/SKILL.md")
        desktop_skill = read_skill("skills/desktop-thread-delegation/SKILL.md")
        human_gate = read("policies/human-gate-policy.md")
        combined = "\n".join(
            (contract, compatibility, cli_skill, desktop_skill, human_gate)
        )

        for expected in (
            "codex agents",
            "codex queue",
            "canonical UUID",
            "argv token",
            "dispatch/wakeup evidence",
            "share_thread",
            "immutable",
            "sensitive-content review",
            "data controls",
            "completion authority",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, combined)

        self.assertRegex(
            cli_skill,
            re.compile(r"private-clone executor\s+does not automate"),
        )
        self.assertIn("exposes no revoke operation", desktop_skill)
        self.assertIn(
            "user to confirm review of the complete thread",
            desktop_skill,
        )
        self.assertNotIn("CLI `share_thread`", combined)

    def test_desktop_post_create_visibility_contract(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        adapter = read("docs/runtime-adapter-v2.md")
        thread_skill = read_skill("skills/desktop-thread-delegation/SKILL.md")
        example = read("examples/desktop-thread-delegation.md")
        boundary_example = read("examples/runtime-adapter-boundary.md")
        combined = "\n".join(
            (contract, adapter, thread_skill, example, boundary_example)
        )

        for expected in (
            '::created-thread{threadId="..."}',
            '::created-thread{clientThreadId="..."}',
            "navigate_to_codex_page",
            "Registry presence does not prove sidebar rendering",
            "must never trigger duplicate creation",
            "Pinning changes placement only",
            "codex://threads/<threadId>",
            "Chronological",
            "Archived chats",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, combined)

        self.assertRegex(
            thread_skill,
            re.compile(r"Do not navigate automatically after creation"),
        )
        self.assertRegex(
            combined,
            re.compile(r"local chat", re.IGNORECASE),
        )
        self.assertIn("required `prompt` and", boundary_example)
        self.assertIn("`target`", boundary_example)
        self.assertNotIn(
            '"required_request_fields": ["thread_id"]',
            boundary_example,
        )

    def test_desktop_target_selection_preserves_project_and_worktree_intent(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        adapter = read("docs/runtime-adapter-v2.md")
        skill = read_skill("skills/desktop-thread-delegation/SKILL.md")
        example = read("examples/desktop-thread-delegation.md")
        combined = "\n".join((contract, adapter, skill, example))

        for expected in (
            "same-directory",
            '"type": "local"',
            '"type": "worktree"',
            "projectless",
            "existing worktree",
            "Do not create a new worktree",
            "source task must stop writing",
            "defaults to project-local",
            "explicit user request",
            "non-Git projects",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, combined)

        self.assertRegex(
            combined,
            re.compile(
                r"(?:does not|doesn't|never)\s+imply\s+`?projectless`?",
                re.IGNORECASE,
            ),
        )

    def test_desktop_create_title_and_project_association_are_distinct(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        adapter = read("docs/runtime-adapter-v2.md")
        skill = read_skill("skills/desktop-thread-delegation/SKILL.md")
        example = read("examples/desktop-thread-delegation.md")
        boundary = read("examples/runtime-adapter-boundary.md")
        combined = "\n".join((contract, adapter, skill, example, boundary))

        for expected in (
            "concise non-empty safe `title`",
            "callable keeps `title` optional",
            "ordinary descriptive titles",
            "user-approved objective",
            "Do not copy sensitive prompt excerpts",
            "preview",
            "display evidence only",
            "observed `projectId`",
            "selected project",
            "never create a duplicate",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, combined)

        self.assertIn("required `prompt` and", boundary)
        self.assertIn("`target`", boundary)

        self.assertIn("private runtime state", combined)
        self.assertIn("external write", combined)
        self.assertIn("explicit user request", combined)

    def test_worktree_python_environment_contract_covers_desktop_and_cli(self) -> None:
        agents = read("AGENTS.md")
        readme = read("README.md")
        contract = read("docs/native-runtime-capabilities.md")
        compatibility = read("docs/runtime-compatibility.md")
        desktop = read_skill("skills/desktop-thread-delegation/SKILL.md")
        cli = read_skill("skills/cli-session-handoff/SKILL.md")
        evidence = read("docs/codex-runtime-compatibility-evidence-2026-08-12.md")
        combined = "\n".join(
            (agents, readme, contract, compatibility, desktop, cli, evidence)
        )

        for expected in (
            "scripts/project-python",
            ".python-version",
            "disposable private clone",
            "bare system Python",
            ".worktreeinclude",
            "Do not copy `.venv`",
            "shared, not Desktop-only",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, combined)

    def test_desktop_callable_contract_covers_new_boundaries(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        adapter = read("docs/runtime-adapter-v2.md")
        policy = read("policies/runtime-compatibility-policy.md")
        combined = "\n".join((contract, adapter, policy))

        for expected in (
            "chatgptWorkCloud",
            "projectless.directoryName",
            "isGitRepository",
            "get_handoff_status",
            "Cloud handoff is unsupported",
            "heartbeat",
            "cron automation",
            "automation_update",
            "notificationPolicy",
            "startingState",
            "branchName",
            "create-branch",
            "list_archived_threads",
            "open_in_codex",
            "read_thread_terminal",
            "untrusted",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, combined)

        self.assertRegex(
            combined,
            re.compile(r"`clientThreadId` is not a `threadId`"),
        )
        self.assertIn("Cloud fields are valid only when the active schema exposes them", " ".join(combined.split()))
        self.assertRegex(
            combined,
            re.compile(
                r"cross-host\s+handoff requires\s+additional explicit authorization",
                re.IGNORECASE,
            ),
        )

    def test_plugins_imports_and_runtime_memories_keep_separate_authority(self) -> None:
        readme = read("README.md")
        compatibility = read("docs/runtime-compatibility.md")
        contract = read("docs/native-runtime-capabilities.md")
        policy = read("policies/runtime-compatibility-policy.md")
        evidence = read("docs/codex-runtime-compatibility-evidence-2026-08-18.md")
        combined = "\n".join((readme, compatibility, contract, policy, evidence))

        for expected in (
            "/plugins",
            "/import",
            "/memories",
            "universal plugin",
            "Computer History",
            "loop-memory-sqlite/v0",
            "advisory context",
            "not `cli-session-handoff` operations",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, combined)

        self.assertRegex(
            combined,
            re.compile(r"(?:never|not).*completion authority", re.IGNORECASE),
        )

    def test_cli_and_desktop_entry_paths_remain_distinct(self) -> None:
        readme = read("README.md")
        shared = read("skills/project-orchestrator/SKILL.md")
        cli = read_skill("skills/cli-session-handoff/SKILL.md")
        desktop = read("skills/desktop-project-delivery/SKILL.md")

        self.assertIn("### CLI And Desktop Entry Paths", readme)
        self.assertIn("Codex CLI enters the shared layer directly", readme)
        self.assertIn("`/app`", readme)
        self.assertIn("Runtime compatibility: shared", shared)
        self.assertIn("Runtime compatibility: cli", cli)
        self.assertIn("Runtime compatibility: desktop", desktop)
        self.assertIn("thin CLI control-plane adapter", cli)
        self.assertIn("thin UX adapter", desktop)

    def test_cli_session_adapter_uses_stable_public_surface(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        skill = read_skill("skills/cli-session-handoff/SKILL.md")
        policy = read("policies/runtime-compatibility-policy.md")
        implementation = read(
            "skills/cli-session-handoff/scripts/cli_session_handoff.py"
        )
        combined = "\n".join((contract, skill, policy))

        for expected in (
            "codex exec --json",
            "codex exec resume",
            "codex exec fork",
            "parent integration",
            "permission widening",
            "private session",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, combined)

        self.assertIn('"codex-cli-session-handoff/v0"', implementation)
        self.assertIn("shell=False", implementation)
        self.assertIn('shell_environment_policy.inherit="core"', implementation)
        self.assertIn("ProcessTreeTracker", implementation)
        self.assertIn("_prepare_isolated_workspace", implementation)
        self.assertIn("_apply_isolated_patch", implementation)
        self.assertIn("OMITTED_FINAL_SUMMARY", implementation)
        self.assertIn(
            'ALLOWED_OPERATIONS = {"start", "resume", "fork", "fresh-continuation"}',
            implementation,
        )
        self.assertIn("loop-context-continuity/v1", combined)
        self.assertIn("clean", combined)
        self.assertIn("non-interactive", combined)
        self.assertIn("private clone", combined)
        self.assertIn("documented stable non-interactive start/resume", combined)
        self.assertIn("observed and locally qualified public-help", combined)
        self.assertNotIn("shell=True", implementation)
        self.assertNotIn("desktop_runtime_", implementation)
        self.assertNotIn("create_thread", implementation)

    def test_cli_interactive_fork_is_manual_and_reuses_selected_directory(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        adapter = read("docs/runtime-adapter-v2.md")
        skill = read_skill("skills/cli-session-handoff/SKILL.md")
        example = read("examples/cli-session-handoff.md")
        evidence = read("docs/codex-runtime-compatibility-evidence-2026-07-31.md")
        implementation = read(
            "skills/cli-session-handoff/scripts/cli_session_handoff.py"
        )
        combined = "\n".join((contract, adapter, skill, example, evidence))

        for expected in (
            "codex fork <SESSION_ID>",
            "tui.resume_cwd",
            '"current"',
            '"session"',
            "exact UUID",
            "manual interactive",
            "existing worktree",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, combined)

        self.assertRegex(
            combined,
            re.compile(r"does not create (?:a|another) Git worktree", re.IGNORECASE),
        )
        self.assertIn(
            "A prepared interactive-fork command is a handoff artifact",
            skill,
        )
        self.assertNotIn("codex fork", implementation)

    def test_desktop_worktree_fork_preserves_lineage_and_queued_identity(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        adapter = read("docs/runtime-adapter-v2.md")
        skill = read_skill("skills/desktop-thread-delegation/SKILL.md")
        example = read("examples/desktop-thread-delegation.md")
        combined = "\n".join((contract, adapter, skill, example))

        for expected in (
            "desktop-worktree-fork",
            '`environment: {"type": "worktree"}`',
            "interrupted active turn",
            "clientThreadId",
            "conversation lineage",
            "usable `threadId`",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, combined)

    def test_cli_session_skill_group_separation(self) -> None:
        catalog = yaml.safe_load(read("catalog.yaml"))
        groups = catalog["groups"]

        def transitive_skill_sources(group_name: str) -> set[str]:
            pending = [group_name]
            visited: set[str] = set()
            sources: set[str] = set()
            while pending:
                current = pending.pop()
                if current in visited:
                    continue
                visited.add(current)
                group = groups[current]
                sources.update(entry["source"] for entry in group.get("skills", []))
                pending.extend(group.get("depends_on", []))
            return sources

        cli_sources = transitive_skill_sources("codex-cli-session-handoff")
        delivery_sources = transitive_skill_sources("codex-delivery-workflow")
        desktop_sources = transitive_skill_sources("desktop-delivery-workflow")

        self.assertEqual("cli", groups["codex-cli-session-handoff"]["runtime"])
        self.assertIn("codex-delivery-workflow", groups["codex-cli-session-handoff"]["depends_on"])
        self.assertIn("skills/cli-session-handoff", cli_sources)
        self.assertNotIn("skills/cli-session-handoff", delivery_sources)
        self.assertIn("skills/cli-session-handoff", desktop_sources)
        self.assertIn("codex-cli-session-handoff", groups["desktop-delivery-workflow"]["depends_on"])

    def test_legacy_desktop_gates_are_compatibility_aliases(self) -> None:
        routes = {
            "skills/desktop-spec-plan-gate/SKILL.md": "`planning`",
            "skills/desktop-implementation-gate/SKILL.md": "`code-review`",
            "skills/desktop-pr-merge-gate/SKILL.md": "`merge-readiness-gate`",
        }

        for path, route in routes.items():
            with self.subTest(path=path):
                skill = read(path)
                self.assertIn("Compatibility status: deprecated compatibility alias", skill)
                self.assertIn(route, skill)
                self.assertIn("does not use a Desktop callable", skill)

        workflow = read("workflows/desktop-delivery-workflow.md")
        self.assertIn("deprecated compatibility aliases", workflow)
        self.assertRegex(workflow, re.compile(r"do\s+not add Desktop callable behavior"))

    def test_catalog_alias_metadata_is_typed_and_resolvable(self) -> None:
        catalog = yaml.safe_load(read("catalog.yaml"))
        entries = [
            entry
            for group in catalog["groups"].values()
            for entry in group.get("skills", [])
        ]
        sources = {entry["source"] for entry in entries}
        aliases = [
            entry
            for entry in entries
            if entry.get("status") == "deprecated-compatibility-alias"
        ]

        self.assertEqual(3, len(aliases))
        for entry in aliases:
            with self.subTest(source=entry["source"]):
                self.assertIsInstance(entry.get("routes_to"), list)
                self.assertTrue(entry["routes_to"])
                self.assertLessEqual(set(entry["routes_to"]), sources)

    def test_hooks_are_optional_incomplete_guardrails(self) -> None:
        contract = read("docs/native-runtime-capabilities.md")
        loop_skill = read("skills/loop-engineering/SKILL.md")
        policy = read("policies/runtime-compatibility-policy.md")

        self.assertIn("Hooks are not a complete enforcement boundary", contract)
        self.assertIn("Hooks are optional guardrails and must not be described as complete enforcement", policy)
        self.assertIn("Hooks are optional guardrails and are not complete enforcement", loop_skill)

    def test_native_core_does_not_depend_on_legacy_desktop_helpers(self) -> None:
        loop_root = ROOT / "skills" / "loop-engineering"
        python_sources = "\n".join(
            path.read_text(encoding="utf-8")
            for path in sorted(loop_root.rglob("*.py"))
        )

        self.assertNotRegex(
            python_sources,
            re.compile(r"(?:^|\n)\s*(?:from|import)\s+desktop_runtime_", re.MULTILINE),
        )
        self.assertNotIn("desktop_runtime_", python_sources)
        self.assertNotIn("scripts.desktop_runtime_", python_sources)

        for relative_path in (
            "skills/loop-engineering/SKILL.md",
            "skills/desktop-thread-delegation/SKILL.md",
            "skills/desktop-project-delivery/SKILL.md",
        ):
            with self.subTest(relative_path=relative_path):
                skill = read(relative_path)
                self.assertIn("native-runtime-capabilities.md", skill)
                self.assertIn("call-site validation", skill)
                if relative_path == "skills/loop-engineering/SKILL.md":
                    self.assertIn("must not be imported, executed, or", skill)
                    self.assertIn("recommended", skill)
                else:
                    self.assertIn("App Server fallback", skill)
                    self.assertIn("Other repository-local helper", skill)
                self.assertNotIn("desktop_runtime_", skill)

    def test_retired_desktop_wrapper_cannot_be_reintroduced(self) -> None:
        retired_artifact_name = re.compile(
            r"^(?:test[_-])?desktop[_-]?runtime[_-]",
            re.IGNORECASE,
        )
        tracked = subprocess.run(
            ["git", "ls-files", "-z", "--", "scripts", "tests"],
            cwd=ROOT,
            check=True,
            stdout=subprocess.PIPE,
        ).stdout.split(b"\0")
        tracked_paths = {
            value.decode("utf-8", errors="strict") for value in tracked if value
        }
        reintroduced_artifacts = {
            relative
            for root in (ROOT / "scripts", ROOT / "tests")
            for path in root.rglob("*")
            if retired_artifact_name.match(path.name)
            for relative in (path.relative_to(ROOT).as_posix(),)
            if relative in tracked_paths
            or not is_untracked_python_bytecode_cache(path)
        }
        self.assertEqual([], sorted(reintroduced_artifacts))

        active_guidance_files = (
            ROOT / "README.md",
            ROOT / "CONTRIBUTING.md",
            ROOT / "catalog.yaml",
            ROOT / "install.sh",
            ROOT / "plugin/codex-dev-skills/.codex-plugin/plugin.json",
            *(ROOT / path for path in ACTIVE_CANONICAL_GUIDANCE_FILES),
        )
        active_guidance_roots = (
            ROOT / ".agents",
            ROOT / ".codex",
            ROOT / "examples",
            ROOT / "policies",
            ROOT / "skills",
            ROOT / "templates/hooks",
            ROOT / "workflows",
            ROOT / "plugin/codex-dev-skills/docs",
            ROOT / "plugin/codex-dev-skills/skills",
        )
        active_guidance = list(active_guidance_files)
        active_guidance.extend(collect_active_guidance(active_guidance_roots))

        for path in active_guidance:
            relative_path = path.relative_to(ROOT).as_posix()
            with self.subTest(relative_path=relative_path):
                try:
                    guidance = read_scanned_guidance(path)
                except UnicodeDecodeError:
                    continue
                self.assertNotRegex(guidance, RETIRED_WRAPPER_RUNNABLE_REFERENCE)

    def test_only_regular_untracked_bytecode_cache_is_inventory_noise(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = pathlib.Path(temp_dir)
            cache_root = temp_root / "__pycache__"
            cache_root.mkdir()

            bytecode = cache_root / "desktop_runtime_probe.cpython-312.pyc"
            bytecode.write_bytes(b"synthetic bytecode cache")
            source = cache_root / "desktop_runtime_probe.py"
            source.write_text("raise RuntimeError\n", encoding="utf-8")
            fake_bytecode_directory = cache_root / "desktop_runtime_probe.pyc"
            fake_bytecode_directory.mkdir()
            bytecode_symlink = cache_root / "desktop_runtime_link.pyc"
            bytecode_symlink.symlink_to(bytecode)
            out_of_cache_bytecode = temp_root / "desktop_runtime_probe.pyc"
            out_of_cache_bytecode.write_bytes(b"synthetic bytecode outside cache")

            self.assertTrue(is_untracked_python_bytecode_cache(bytecode))
            for forbidden in (
                source,
                fake_bytecode_directory,
                bytecode_symlink,
                out_of_cache_bytecode,
            ):
                with self.subTest(forbidden=forbidden.name):
                    self.assertFalse(is_untracked_python_bytecode_cache(forbidden))

    def test_active_canonical_docs_reject_runnable_wrapper_guidance(self) -> None:
        self.assertIn(
            "docs/runtime-compatibility.md",
            ACTIVE_CANONICAL_GUIDANCE_FILES,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = pathlib.Path(temp_dir)
            canonical_doc = repo_root / "docs/runtime-compatibility.md"
            canonical_doc.parent.mkdir()
            canonical_doc.write_text(
                "Run ./scripts/desktop_runtime_probe.py for compatibility.",
                encoding="utf-8",
            )

            guidance = read_scanned_guidance(canonical_doc, repo_root)
            self.assertRegex(guidance, RETIRED_WRAPPER_RUNNABLE_REFERENCE)

    def test_active_guidance_scan_rejects_out_of_repo_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = pathlib.Path(temp_dir)
            repo_root = temp_root / "repo"
            repo_root.mkdir()
            external = temp_root / "external.txt"
            external.write_text(
                "synthetic marker ./scripts/desktop_runtime_probe.py",
                encoding="utf-8",
            )
            guidance_link = repo_root / "guidance.md"
            guidance_link.symlink_to(external)

            with self.assertRaisesRegex(
                ValueError,
                r"must not be a symlink: guidance\.md",
            ) as raised:
                read_scanned_guidance(guidance_link, repo_root)

            self.assertNotIn("synthetic marker", str(raised.exception))

    def test_active_guidance_scan_rejects_symlink_roots(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = pathlib.Path(temp_dir)
            repo_root = temp_root / "repo"
            repo_root.mkdir()
            external_root = temp_root / "external"
            external_root.mkdir()

            root_targets = (
                ("external-root", external_root),
                ("broken-root", temp_root / "missing"),
            )
            for name, target in root_targets:
                with self.subTest(name=name):
                    active_root = repo_root / name
                    active_root.symlink_to(target, target_is_directory=True)
                    with self.assertRaisesRegex(
                        ValueError,
                        rf"root must not be a symlink: {name}",
                    ) as raised:
                        collect_active_guidance((active_root,), repo_root)
                    self.assertNotIn(str(target), str(raised.exception))


if __name__ == "__main__":
    unittest.main()
