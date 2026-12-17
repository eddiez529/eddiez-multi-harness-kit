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

常规工具调用按工具契约处理。结果明确且无上述专项条件时，直接使用结果。Codex usage §2 负责失败恢复。

Apply the [shared browser interaction preference](#browser-interaction-preference).
For requested browser work use T3's supported browser tools in the order specified
by the current host. Respect the user's browser, tab and interaction constraints.

<!-- CODEGRAPH_START -->
## CodeGraph

For code lookup with a reliable index, first use trusted read-only CodeGraph MCP
(`codegraph_explore` with file or symbol, discover if deferred). Otherwise read
source. No write-capable CLI in read-only work or review.

Authorized developers run the configured single-writer ensure at start, recovery,
checkout creation or switch and on the first supported source after deferral.
See `references/shared/git-workspace-lifecycle.md` and `references/codex/git-workspace-codex.md` §4.3.
<!-- CODEGRAPH_END -->


# T3 Work Charter

{{T3_CORE}}

这份常驻指令包含 Charter 核心条款。命中时按原生清单的 `work-charter-t3` 入口读取完整 Skill 并遵循其中的 Reference 路由。首次派发、识别长程模式、选择 Harness 或恢复跨线程工作读取 `references/t3-sessions.md`。涉及授权冲突、失败、审查分歧或换人时读取 `references/coordination-and-recovery.md`。两条路径均相对当前选中的 Skill 根目录。
