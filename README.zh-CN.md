# Multi-Harness

[English](README.md) · **简体中文**

用 T3 Code 协调多个 Harness，让同一个项目在换模型、换人或换线程后仍能交付。只需要其中一种方法时，可以独立安装对应的 Skill。

## 从一个交付问题开始

每天的自动报告通过了单元测试，读者却没收到。先查约定的触发入口和收件端。局部缺陷由一名负责人直接修复。需要跨模块协作时，O 统筹，D 实施和自验，独立 R 审查稳定结果。若最后一次正式运行很宝贵，先比较两套无损诊断方法。交接时带上真实尝试次数、在途动作与尚未通过的验收。

- [日常工作流](docs/workflows/README.md)说明如何分工、何时暂停以及如何接续。
- [为什么选用 T3](docs/decisions/t3-coordination-and-routing.md)解释跨端选型、额度偏好与独立审查。[完整模型表](references/shared/task-routing.md)由策略生成。
- [脱敏案例](docs/case-studies/README.md)与[独立验例](evals/multi-harness/README.md)展示如何发现只完成局部目标的问题。

## 选一条使用路径

整套安装先读[发布与回退指南](docs/getting-started/README.md)。只想了解选型，可用 Python 3.12 在仓库根运行 `python -B -X utf8 routing/resolve.py matrix`，不会发起模型调用。另见[整体架构](docs/architecture/README.md)、[范围](SCOPE.md)和[工作台](workbench/README.md)。

独立安装时选定标签或已核验提交，将完整目录交给宿主安装。使用 Codex 安装稳定版 Work Charter 的示例如下。

```text
$skill-installer 从 eddiez529/multi-harness 安装 --ref work-charter-v0.13.1 --path skills/work-charter。
```

| Skill | 适用场景 | 已登记稳定版 |
|---|---|---|
| [Work Charter](docs/skills/work-charter/README.zh-CN.md) | 独立 Codex 交付、审查与接续 | [v0.13.1](https://github.com/eddiez529/multi-harness/releases/tag/work-charter-v0.13.1) |
| [Work Charter for T3 Code](skills/work-charter-t3/SKILL.md) | T3 跨端协作、持续执行与独立审查 | 开发中 |
| [项目知识与文档](docs/skills/manage-project-docs/README.zh-CN.md) | 决策、可靠事实、方法归属和冷恢复 | [v0.7.0](https://github.com/eddiez529/manage-project-docs/releases/tag/v0.7.0) |
| [PowerShell 执行与排错](docs/skills/use-powershell-safely/README.zh-CN.md) | 进程、编码、路径与 WSL | [v0.3.7](https://github.com/eddiez529/multi-harness/releases/tag/use-powershell-safely-v0.3.7) |
| [项目与工作线重评](skills/project-reassessment/SKILL.md) | 卡住、方向偏移、方法变化后重新决定投入 | 开发中 |
| [工作复盘与规则改进](skills/retrospective-and-rules/SKILL.md) | 主动复盘工程原因与关键决策 | 开发中 |
| [Harness 配置、分发与诊断](skills/harness-ops/SKILL.md) | 安装、加载、压缩恢复与运行验证 | 开发中 |
| [飞书机器人消息与互动](skills/feishu-bot-messaging/SKILL.md) | 消息、回调和收件端核实 | 开发中 |
| [GPT-6.2 Sol 执行提示](skills/gpt-6-2-sol-guidance/SKILL.md) | 仅适用于实际运行此型号的会话 | 开发中 |

主分支内容可能领先于稳定版。参见[历史发行清单](release/skills.json)、[开发包清单](release/skills-development.json)、[外部依赖](external/README.md)和[来源](PROVENANCE.md)。公开预设不授予访问私有资料、委派代理或生产操作的权限。
