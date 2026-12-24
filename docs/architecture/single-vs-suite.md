# 选择性采用、独立安装与整套部署

[English](single-vs-suite.en.md) · **简体中文**

想先了解开发方式，可以直接打开[项目通用说明](../MULTI-HARNESS.md)。开源和闭源项目可以共用同一份离线副本。项目自己的约束、贡献要求和运行依赖仍由该项目维护。

假如部署请求在交接前超时，接手的人怎么知道新版本有没有上线？如果部署系统支持按请求编号查状态，可能只需在交接工单里留下编号和查询入口。

[架构总览](README.md#源码结构与运行环境)列出各组件的源码位置，[设计记录](../decisions/README.md)解释当初的取舍。

## 四种采用方式

| 用法 | 从哪里入手 | 如何确认有效 |
|---|---|---|
| 选择性吸收 | 对照已有流程，决定哪些做法可以直接用、改写、替换或跳过。 | 以上面的交接为例，接手者能否先查明结果，避免重复提交？ |
| 提取一个模块 | 从核实过的套件版本取出所需方法和许可，适配引用、授权与工具。 | 从新会话验证读取、实际操作和回退。 |
| 公开套件 | 准备套件源码或 ZIP、Python 3.12、固定的源目录和目标实例的配置根。 | 先预览差异，应用后逐端核对入口、Skill 和实际行为。 |
| 套件加私有层 | 从[共享清单](../getting-started/README.md#shared-selection)选择接收本机指引和私人包的实例。第三方工具单独选择。 | 确认获准实例能读到补充，公开专用实例没有收到私有内容。 |

**适用范围**　[Work Charter T3](../../skills/work-charter-t3/SKILL.md)用于 T3 托管会话。独立 Codex 和独立 Antigravity 保留原快照。其他环境可以按需改造[四个核心 Skill](../../README.zh-CN.md#四个核心-skill)。

## 用现有系统承担相同职责

| 要复用的能力 | 可以沿用什么 | 替换后核对什么 |
|---|---|---|
| [分工与独立审查](../../skills/work-charter-t3/references/coordination-and-recovery.md#check-reviewer-participation) | 用工单和评审记录核对谁参与了设计、整合与实施。 | 能否排除参与了设计、却没提交过代码的审查人选？ |
| [方案维护与交接](../../skills/work-charter-t3/references/project-docs.md) | 用架构决策记录（ADR）区分草案和定案，用工单记录前置条件、写入人、未决请求和已用次数。 | 前置任务拆成两期后，下游能否看出哪一步需要哪一期的产出？ |
| [模型选型与额度](../../references/shared/task-routing.md) | 调度服务按角色选择模型，合并计算同一订阅下的用量。 | 偏好变更是否只影响新派，续派是否保留原绑定并复核限制？模拟额度耗尽，检查回退会不会导致自审、越权传输数据或未经授权的按量计费。 |
| [多端分发与回退](../../publish_skills.py) | 用已有配置管理工具记录各实例的来源、版本和本地修改。 | 升级能否保留本地改动？能否只恢复受影响的实例？ |

采用自己的文档体系时，明确谁负责[方案变更后追踪下游依赖](../../skills/work-charter-t3/references/maintain-and-recover.md#update-a-living-plan)，谁负责历史备查。

替换文档方法时核对 Charter 的入口和[口令目录](../../catalog/commands.toml)。如有自用调度服务，在 [T3 入口](../../instructions/t3-common.md)接入相应的派前查询。

## 部署与升级

公开套件无需私有层，安装本身不授予操作权限。跨端派发前分别核对各实例的工具、数据权限和[角色资格](../../references/shared/resource-routing.md)。[Windows 工作台](../../workbench/README.md)的演练只改副本。现役实例的预览、应用和逐端回退见[安装与回退指南](../getting-started/README.md)。

升级或改名前先核对[旧副本的归属和本地修改](../decisions/naming-migration-and-third-party.md)。来源暂时缺失时保留已有副本。预览后目标发生变化就重新预览，保留各端的备份和回执。

[修改与验证分工](layers.md) · [外部能力](../../external/README.md) · [分发诊断](../skills/harness-ops/README.zh-CN.md)
