# 这个项目如何使用 Multi-Harness

[Multi-Harness 公开仓库](https://github.com/eddiez529/eddiez-multi-harness-kit) · [采用与适配指南（公开主分支）](https://github.com/eddiez529/eddiez-multi-harness-kit/blob/main/docs/architecture/single-vs-suite.md)

我用 Multi-Harness 协调 AI 辅助开发、验证和项目交接。它来自我在几个长期项目里的实践，主要配合 T3 Code 使用。本页介绍共用方法，初次了解时按需阅读。

说明修订日期 2026-12-31 · 适用于四个公开 Skill 的套件布局

## 从哪里开始

- **只想用这个软件**　按所在项目的安装和运行说明操作。是否需要额外工具取决于这个项目的实际依赖。
- **准备修改或维护项目**　先找到项目入口，通常是 `AGENTS.md`。按项目声明，在启动、压缩恢复或接任时完整读取适用的必读文件或章节。其余资料按任务查阅。具体目标、保护、贡献要求与验收标准以所在项目的有效约定为准。外部贡献者按项目的正常贡献流程参与，无需取得维护者的私人配置。
- **想借鉴这套方法**　可用自己的人员、工单、评审和自动化工具承担相同职责。维护者的私人配置、历史授权和角色绑定只适用于原有范围。

一个人可以负责完整交付。组队时，O 统筹交付和集成，D 提出阶段方案并负责实施、自验和修复，R 独立审查。采用 Team+A 时，用户与架构师 A 商定方向，A 主笔总体方案，交付期间由 O 将 A 的定稿和交付记录写入项目。通常从 `WORK-CHARTER.md` 了解当前约定，从 `PROJECT-PLAN.md` 看路线，从 `WORK-PACKAGES.md` 看依赖，从 `docs/history/README.md` 追溯旧决定。已有项目可能把这些内容放在其他文件的指定章节。

## 去哪里查具体方法

以下列出常用功能和方法位置。路径从 **Multi-Harness 套件根目录** 算起。公开主分支可能与所用版本不同，核对版本时请查所采用的套件或对应发行标签。

| 想解决的问题 | 查阅位置 |
|---|---|
| 如何按角色分工、做独立审查 | 从 `skills/work-charter-t3/SKILL.md#role-index` 找到各角色指南，审查标准见该 Skill 的 `references/role-r.md#review-rubric` |
| 如何检查工作包依赖、保留历史、做项目体检 | 上述 Skill 的 `references/plan-and-allocation.md`、`project-docs.md`、`project-health.md` |
| 如何比较独立方案、重评方向、复盘和调整规则 | 同目录的 `independent-comparison.md`、`reassessment.md`、`retrospective-and-rules.md` |
| 如何刷新规则、恢复上下文、交接职责 | 同目录的 `team-handoff.md` 和 `t3-sessions.md` |
| 如何在转交时按新版约定全面检查项目 | 明确提出「采纳新版并体检」，见同目录的 `upgrade-and-assess.md`。普通交接和单独体检仍可分别使用 |
| 如何按职责、能力和已知额度选模型 | `references/shared/task-routing.md` 和 `resource-routing.md` |
| 如何管理工具依赖、检查实际加载、分发与回退 | `references/shared/environment-setup.md` 和 `skills/harness-ops/SKILL.md` |
| 如何使用 PowerShell 和飞书专项工具 | `skills/use-powershell-safely/SKILL.md` 和 `skills/feishu-bot-messaging/SKILL.md` |

## 查看帮助

打开套件里的 `docs/commands.md`，或在套件根目录用终端运行 `python -B scripts/mh_help.py list`。这两种方式均可离线查看公开用法，无需模型。在对话中发送“功能清单”则会使用模型。

如果当前 T3 Code 实例已选装 `mh-help`，也可以在输入框键入半角 `:mh`，选中 `mh-help`，直接在草稿里看速查表。看完后删去速查文字，再输入自己的请求。

阅读本页、查阅示例和查看帮助都不会授予操作权限。请按实际环境和本次授权判断哪些方法可以使用。
