# 关键设计决策

[交付、文档与套件发行 · Integrated delivery and distribution](charter-suite.md)

[English](README.en.md) · **简体中文**

本目录记录架构选择背后的约束、代价和重新评估条件。模型目录、订阅情况和本机配置会独立变化，因此文档保留选择方法和维护入口。某个项目下一次会采用哪条路线，以当前配置和该项目的查询结果为准。

## 设计记录

| 决策 | 主要取舍 | 核对位置 |
|---|---|---|
| [以 T3 协调多个 Harness](t3-coordination-and-routing.md) | 保持交付责任稳定，按能力和可用资源选择实际执行组合 | [公开默认策略](../../routing/policy.toml) · [策略版本与查询结果](../../references/shared/routing-operations.md#selection-evidence) |
| [方案比较与正式审查分开](t3-coordination-and-routing.md#review-independence) | 方案需要独立构思，正式 R 需要与被审成果保持独立 | [审查参与史核对](../../skills/work-charter-t3/references/coordination-and-recovery.md#check-reviewer-participation) |
| [Skill 技术名与迁移](naming-migration-and-third-party.md) | 改善发现与触发，同时兼容旧安装、用户修改和禁用状态 | [新旧名对应表](../../profiles/common.toml)及目标实例的安装记录 |
| [第三方依赖](naming-migration-and-third-party.md#external-dependencies) | 复用上游能力，明确来源、版本、许可和维护归属 | [外部能力登记](../../external/README.md) · [借鉴与致谢](../../ACKNOWLEDGEMENTS.md) |

## 如何核对一项决定是否已落实

设计记录说明当初为什么这样选。当前执行规则由相应的 Skill、共享指令和项目约定维护。代码与配置决定工具能控制的行为。实际是否发生，需要现场记录。

例如，迁移表已经登记了三个 Skill 的新旧名称。要确认一台机器完成了迁移，还要查看旧目录的归属、升级回执和新会话的发现结果。同样，公开策略里列出某个候选，不足以证明它在本机取得了相关职责的资格。

[架构总览](../architecture/README.md) · [日常工作流](../workflows/README.md) · [案例与边界](../case-studies/README.md) · [行为评估](../evaluations/README.md)
