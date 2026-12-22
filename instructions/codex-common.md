## Codex-Specific

按动作读取主源 [Reference 索引](../references/INDEX.md)中的适用章节。

- `references/codex/codex-usage-guidance.md` 中，工具异常、截断、证据不足、历史或终态核实与恢复读 §§2–3。敏感或批量来源、异步、MCP 验证、限次或付费及正式验收前读 §2.3–2.5。跨任务历史、公开检索、限定取证和界面操作读 §6。
- Git、工作树、审查、集成与清理按 `references/shared/git-workspace-lifecycle.md` 及关联章节。计划、用户决定与恢复读 `references/codex/plan-mode-durability.md`。派发、原生线程与异常重启读 `references/codex/phase-session-workflow.md`。现行 Codex、OpenAI 或模型事实用 openai-docs。

<!-- CODEGRAPH_START -->
## CodeGraph

有可靠索引时先用只读 `codegraph_explore`，只读任务禁用可写 CLI。获准开发作者按 Git 生命周期和 `references/codex/git-workspace-codex.md` §4.3 在开始、恢复、创建或切换检出以及延后后首次出现支持源码时执行配置的单写者 ensure。
<!-- CODEGRAPH_END -->

仅实际运行 GPT-6.2 Sol 时，首次输出前读 `{{ROOT}}/references/shared/gpt-6-2-sol.md`。其他型号跳过。
