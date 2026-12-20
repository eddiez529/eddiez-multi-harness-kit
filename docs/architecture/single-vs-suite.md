# 选择性采用、独立安装与整套部署

[English](single-vs-suite.en.md) · **简体中文**

假如部署请求在交接前超时，接手的人怎么知道新版本有没有上线？如果部署系统支持按请求编号查状态，可能只需在交接工单里留下编号和查询入口。

[架构总览](README.md#源码结构与运行环境)列出各组件的源码位置，[设计记录](../decisions/README.md)解释当初的取舍。

## 四种采用方式

| 用法 | 从哪里入手 | 如何确认有效 |
|---|---|---|
| 选择性吸收 | 对照已有流程，决定哪些做法可以直接用、改写、替换或跳过。 | 以上面的交接为例，接手者能否先查明结果，避免重复提交？ |
| 单装 Skill | 下载[独立发行包](../../release/README.md)，或从已核验的提交取出完整的 `skills/<name>/` 目录。保留许可文件。 | 在新会话中找到 Skill，读取正文和所需参考页，试一项真实任务。 |
| 公开套件 | 准备套件源码或 ZIP、Python 3.12、固定的源目录和目标实例的配置根。 | 先预览差异，应用后逐端核对入口、Skill 和实际行为。 |
| 套件加私有层 | 在仓外维护自己的补充指令和资料，按[宿主档案](../../profiles/hosts.toml)选择允许接收的实例。 | 确认获准实例能读到补充，公开专用实例没有收到私有内容。 |

**哪版 Charter 适用？** [Work Charter T3](../../skills/work-charter-t3/SKILL.md) 仅适用于 T3 Code 托管的会话，[Work Charter](../../skills/work-charter/SKILL.md) 仅适用于独立运行的 Codex。单独运行 Claude Code 时，两版都应跳过。你仍可以借鉴其中的分工与审查方法，把委派、接续和权限检查改写成目标宿主支持的操作。[其他 Skill](../../README.zh-CN.md#九个-skill) 按各自的适用条件选用。

## 用现有系统承担相同职责

| 要复用的能力 | 可以沿用什么 | 替换后核对什么 |
|---|---|---|
| [分工与独立审查](../../skills/work-charter-t3/references/coordination-and-recovery.md#check-reviewer-participation) | 用工单和评审记录核对谁参与了设计、整合与实施。 | 能否排除参与了设计、却没提交过代码的审查人选？ |
| [方案维护与交接](../../skills/manage-project-docs/SKILL.md) | 用架构决策记录（ADR）区分草案和定案，用工单记录前置条件、写入人、未决请求和已用次数。 | 前置任务拆成两期后，下游能否看出哪一步需要哪一期的产出？ |
| [模型选型与额度](../../references/shared/task-routing.md) | 调度服务按角色选择模型，合并计算同一订阅下的用量。 | 偏好变更是否只影响新派，续派是否保留原绑定并复核限制？模拟额度耗尽，检查回退会不会导致自审、越权传输数据或未经授权的按量计费。 |
| [多端分发与回退](../../publish_skills.py) | 用已有配置管理工具记录各实例的来源、版本和本地修改。 | 升级能否保留本地改动？能否只恢复受影响的实例？ |

单装 Charter 时可以沿用自己的文档体系。[项目知识与文档](../../skills/manage-project-docs/references/maintain-and-recover.md#update-a-living-plan)给出了方案变更后追踪下游依赖的方法。省去这个包时，要明确由谁在现有流程中逐项核对。

如果沿用套件的配置和指令，还要调整组件的调用入口。替换文档工具时，检查[公共清单](../../profiles/common.toml)和[共享指令](../../instructions/shared.md#shared-reading)对 `manage-project-docs` 的引用。使用自有调度服务时，把 [T3 入口](../../instructions/t3-common.md)中派发前调用 `routing/resolve.py` 的步骤换成相应的查询。

## 部署与升级

公开套件无需私有层，安装本身不授予操作权限。跨端派发前分别核对各实例的工具、数据权限和[角色资格](../../references/shared/resource-routing.md)。[Windows 工作台](../../workbench/README.md)的演练只改副本。现役实例的预览、应用和逐端回退见[安装与回退指南](../getting-started/README.md)。

升级或改名前先核对[旧副本的归属和本地修改](../decisions/naming-migration-and-third-party.md)。来源暂时缺失时保留已有副本。预览后目标发生变化就重新预览，保留各端的备份和回执。

[修改与验证分工](layers.md) · [外部能力](../../external/README.md) · [分发诊断](../skills/harness-ops/README.zh-CN.md)
