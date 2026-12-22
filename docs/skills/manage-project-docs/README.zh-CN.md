# 项目知识与文档

[English](README.md) · **简体中文**　｜　[Skill 正文](../../../skills/manage-project-docs/SKILL.md) · [版本与安装](../../../release/README.md)

**项目知识与文档**（Project Knowledge & Docs）用于维护软件项目中需要跨版本、跨会话复用的知识。它处理三类常见工作。为结论找到合适的维护位置，在规则或实现变化后核对相关说明，以及让接手者能够独立恢复项目。

## 一项决定，几种不同的记录

例如，一个服务的重试上限可能同时出现在配置文件、开发指南、测试和部署手册里。维护者要能分清哪一处决定运行结果，哪几处只是在解释或验证它。

| 要核对的事实 | 主要维护位置 | 其他地方保留什么 |
|---|---|---|
| 哪些情况可以重试，谁能改变上限 | 用户确认的规则或项目约定 | 适用范围和决定出处 |
| 这个环境实际重试几次 | 实现、配置及其覆盖顺序 | 如何读取生效值，必要时生成对照表 |
| 为什么选择当前策略 | 设计决策记录 | 被否决的方案、代价和重新评估的条件 |
| 如何验证行为 | 测试与验证手册 | 可复现的输入、执行入口和预期结果 |
| 最近一次是否已执行 | 当前运行记录与回执 | 请求标识、效果、未决事项和证据位置 |

频繁变化的值直接引用配置或从配置生成。手册保留操作方法、适用前提和判断依据。若程序没有遵守已确认的保护要求，应记录实现缺陷，保留原有约束。

## 修订现行方案与工作包依赖

假设工作包 A 拆成了三个阶段。B 只需要第一阶段交付的接口，C 需要第三阶段的完整结果，而第三阶段本身还依赖 B 的输出。如果两处仍然笼统地写着“等待 A 完成”，整个计划就会出现循环依赖。

修订方案时，逐项核对下游需要什么、什么时候需要、由哪个阶段提供。已经确认的目标和验收条件继续保留。新决定合入现行方案，讨论稿和独立评议保留作参考，历史记录仍然反映当时的判断。

## 判断一条知识能否继续使用

旧任务模板中的模型名称、时间限制或重试次数，可能只记录了当时的默认设置。先看它依据哪项决定、解决过什么问题、适用于哪些环境。同一份旧表被三个文件转引，仍然只有一个来源。

查明历史默认已失效，可以按当前决定执行。旧资料中涉及数据访问、保密、生产变更和兼容承诺的限制，暂时找不到原决定时先保留。实质修改、放宽或退役长期规则，要把原文、建议改动及影响交给用户确认。

纠正一处文档后，继续检查会重新生成它的脚本、初始化模板和排期输入。历史记录保留当时的事实，当前使用入口指向生效版本。

## 从已有文档恢复项目

小项目可以在同一份 README 里分节。已有 ADR、工作指南或文档索引时沿用原结构。项目扩大以后，可以按维护频率分开存放。

```text
AGENTS.md              项目入口、适用约定和各类资料的维护位置
docs/
  STATE.md             当前版本、负责人、在途工作和下一步
  DESIGN.md            设计取舍、适用前提与重新评估条件
  RUNBOOK.md           操作方法、脚本路径、参数和恢复步骤
  VERIFICATION.md      验收条件、代表性输入和历史证据
```

验收项目入口时，挑一条写在文件末尾、会改变实际操作的约束，看看新会话在打开文件之前能否准确说出来。比如，导出失败后必须先核对原请求。如果这条要求总要靠补读才能找到，就把它和恢复入口放到前面，详细步骤留在 `RUNBOOK.md`。

[当前状态入口](../../../skills/manage-project-docs/references/maintain-and-recover.md#current-entry)用不超过 300 个字符、6 个非空行概括进展、阻塞点和下一步，详细证据留在原处。一次导出任务已提交、回执尚未返回，就留下原请求的位置、已用次数和负责核对的人。新会话先查原请求，再决定是否需要补交。任务换了名字，原验收目标和暂停条件仍要一并核对。

```text
$manage-project-docs
请从新维护者的角度核对当前文档。哪些结论可以直接复用，哪些仍需要查证？
找出互相矛盾的入口，注明实际维护位置和会受影响的读者。
已有文档足够时保留原结构，涉及长期规则变化的部分先给出建议。
```

[项目工作指南模板](../../../skills/manage-project-docs/assets/templates/project-doc-starter.md) · [接续导航模板](../../../skills/manage-project-docs/assets/templates/continuity-anchor.md) · [维护与恢复](../../../skills/manage-project-docs/references/maintain-and-recover.md) · [经验复用](../../../skills/manage-project-docs/references/learn-and-reuse.md) · [文档审计](../../../skills/manage-project-docs/references/audit-and-adopt.md)

反复失败的原因和规则调整由[工作复盘](../retrospective-and-rules/README.zh-CN.md)分析。涉及路线和继续投入的取舍时，可使用[项目重评](../project-reassessment/README.zh-CN.md)。

原独立仓的 [设计记录](../../../archive/standalone/manage-project-docs/DESIGN.md) 和 [验证记录](../../../archive/standalone/manage-project-docs/VERIFICATION.md) 保留了早期版本的取舍。

## 安装与核对

在 [发布页](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) 按 `manage-project-docs-v` 查找独立包。若还没有目标版本，可选定已核验的仓库提交。源码位于 [`skills/manage-project-docs/`](../../../skills/manage-project-docs/)。保留完整目录结构，安装后在新会话中确认能发现并读取 `manage-project-docs`。

历史参考 · [v0.7.0](../../../archive/standalone/manage-project-docs/v0.7.0.md)。当前源文件已包含该版之后的改动。
