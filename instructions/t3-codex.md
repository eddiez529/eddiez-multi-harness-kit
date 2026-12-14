## Codex-Specific

Content above this heading applies to every harness the user selects; content
below applies only to Codex.

Local rules use the Charter selected under Shared Reading and the applicable
Project Docs and PowerShell Skills.

### Conditional Reading

Read the action's owner and reuse unchanged guidance.
Resolve these paths from `{{ROOT}}`.
The [Reference index](../references/INDEX.md) maps the full collection.

| Action | Owner |
|---|---|
| 工具失败或异常、截断或证据不完整影响判断、进程终态或实际效果不明、恢复工作或核实历史执行 | references/codex/codex-usage-guidance.md §§2–3，按需读对应段落 |
| 敏感来源、批量取证、异步命令、MCP 集成验证、有限次或付费验证、正式验收 | 操作前按需读 references/codex/codex-usage-guidance.md §2.3 的工具、来源与终态要求或 §§2.4–2.5 的证据要求 |
| Other-task history, public research, bounded evidence or UI work | references/codex/codex-usage-guidance.md §6 |
| Git, worktree, review, commit, integration or cleanup | `references/shared/git-workspace-lifecycle.md` and the linked Codex sections |
| Planning, user decisions, discussion checkpoints or recovery | references/codex/plan-mode-durability.md |
| Role dispatch, native thread coordination or 【Codex异常重启】 | references/codex/phase-session-workflow.md |
| Current Codex/OpenAI/model facts | Installed openai-docs |

Work Charter owns portable delivery and coordination when applicable. Host
references own Codex mechanics; project owners own business requirements and
authority. Keep one normative owner per responsibility, update affected consumers,
and follow actual instruction priority and host permissions.

Codex usage §6 covers native tools and profiles. Use [shared task routing](../references/shared/task-routing.md) for new assignments and preserve selected contract policies.
Use the current Direct or Team arrangement for new work. Consult older Team, Phased, Flat or Standard routes only for an agreement that uses them.

At an authorized development-session start, recovery, checkout creation or switch,
or when a previously deferred empty checkout first receives supported source files,
and when configured and authorized, run the existing per-root graph ensure procedure
in `references/shared/git-workspace-lifecycle.md` §4.3 (with Codex details in
`references/codex/git-workspace-codex.md` §4.3). Read-only investigations and
independent reviews use an existing reliable read-only index or read source directly.

常规工具调用按工具契约处理。结果明确且无上述专项条件时，直接使用结果。Codex usage §2 负责失败恢复。

Apply the [shared browser interaction preference](#browser-interaction-preference).
For requested browser work use T3's supported browser tools in the order specified
by the current host. Respect the user's browser, tab and interaction constraints.

<!-- CODEGRAPH_START -->
## CodeGraph

In repositories with a reliable `.codegraph/` index, prefer a configured read-only CodeGraph MCP tool BEFORE grep/find or reading files when you need to understand or locate code:

- **MCP tool** (when available): `codegraph_explore` answers most code questions in one call — the relevant symbols' verbatim source plus the call paths between them, including dynamic-dispatch hops grep can't follow. Name a file or symbol in the query to read its current line-numbered source. If it's listed but deferred, load it by name via tool search.
- **Read-only boundary**: Do not rely on write-capable `codegraph` CLI commands for strictly read-only investigations or independent reviews; when no trusted read-only MCP entry or reliable index is available, read source files directly.

Use CodeGraph queries only when a usable project index exists. If no index exists,
authorized development authors use the §4.3 single-writer ensure procedure for initial
indexing; read-only work uses source files directly.
<!-- CODEGRAPH_END -->


# T3 Work Charter

{{T3_CORE}}

这份常驻指令包含 Charter 核心条款。命中时按原生清单的 `work-charter-t3` 入口读取完整 Skill 并遵循其中的 Reference 路由。首次派发、识别长程模式、选择 Harness 或恢复跨线程工作读取 `references/t3-sessions.md`。涉及授权冲突、失败、审查分歧或换人时读取 `references/coordination-and-recovery.md`。两条路径均相对当前选中的 Skill 根目录。
