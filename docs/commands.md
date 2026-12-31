# Multi-Harness · 常用口令速查

公开目录 2026-12-31.1 · 本版用法。部署、启用状态和授权另行确认。

只查帮助不执行列出的动作。按真实意图、对象和范围办理，示例、引用和否定不触发。

- **在输入框里查**　在 T3 Code [选装 `mh-help`](getting-started/README.md#选装输入框速查) 后，输入半角 `:mh` 并选中 `mh-help`。展开到草稿的精简版列出口令名称和几组容易混淆的用法。
- **在本页或终端查**　下表列出每项的作用、别名和方法位置。在套件根目录运行 `python -B scripts/mh_help.py list` 查看列表，或用 `python -B scripts/mh_help.py help 方案竞争` 查某一项。
- **结合项目询问**　把「功能清单」发给 Agent，请它结合当前项目解释适用的功能。发送消息会调用模型。仅查看草稿、本页或终端结果无需模型。

## 常用入口

| 分类 | 关键词 | 效果 | 说明 | 方法 |
|---|---|---|---|---|
| 交付 | 按 Work Charter 推进 | 交付 | 按当前团队和授权交付，维护受影响的文档、状态和历史。无需另外提醒同步 | [日常交付](../skills/work-charter-t3/SKILL.md#日常交付) |
| 交付 | 协作模式 / Direct / Team / Team+A / Team with Architect | 查询 | Direct 由 D 交付，Team 由 O 统筹，Team+A 由用户与 A 谈方向、O 管交付。询问不切换 | [日常交付](../skills/work-charter-t3/SKILL.md#日常交付) · [设计与交付](../skills/work-charter-t3/references/plan-and-allocation.md#设计与交付) |
| 导航 | 功能清单 | 查询 | 由 Agent 解释功能与缺口。发送消息会使用模型 | [work-charter](../skills/work-charter-t3/SKILL.md#work-charter) |
| 工作管理 | 工作包检查 | 检查 | 检查拆分、先后顺序、循环、后续扩展和验收缺口 | [分期与依赖](../skills/work-charter-t3/references/plan-and-allocation.md#分期与依赖) |
| 文档管理 | 历史回查 | 查询 | 找到旧稿、当时的决定和仍适用的条件。只读 | [覆盖前和恢复](../skills/work-charter-t3/references/plan-and-allocation.md#覆盖前和恢复) |
| 文档管理 | 文档同步 | 获准写入 | 在已决定且有写权的范围内留版、更新主文。未定事项保留提案性质 | [maintain-truth-and-reuse](../skills/work-charter-t3/references/project-docs.md#maintain-truth-and-reuse) |
| 方案 | 方案竞争 | 可能派发 | 默认双旗舰。合格主持人事先独立出案才占一席 | [方案竞争与派发](../skills/work-charter-t3/SKILL.md#方案竞争与派发) · [方案竞争](../references/shared/task-routing.md#方案竞争) · [1-先立标准再独立构思](../skills/work-charter-t3/references/independent-comparison.md#1-先立标准再独立构思) |
| 方案 | 三旗舰方案竞争 / 三方方案竞争 | 可能派发 | 现稿或合格主持人占一席，另请两家。无稿须在看回件前独立写定本方方案，否则另请三家 | [方案竞争与派发](../skills/work-charter-t3/SKILL.md#方案竞争与派发) · [方案竞争](../references/shared/task-routing.md#方案竞争) · [1-先立标准再独立构思](../skills/work-charter-t3/references/independent-comparison.md#1-先立标准再独立构思) |
| 方案 | 三旗舰独立方案竞争 / 独立方案竞争 | 可能派发 | 主持人只组织和综合，另请三个家族独立评现稿或从头构思 | [方案竞争与派发](../skills/work-charter-t3/SKILL.md#方案竞争与派发) · [方案竞争](../references/shared/task-routing.md#方案竞争) · [1-先立标准再独立构思](../skills/work-charter-t3/references/independent-comparison.md#1-先立标准再独立构思) |
| 方案 | 项目重评 | 可能派发 | 全面重评沿既有规则默认双旗舰。只想评一处可点明局部范围 | [独立比较](../skills/work-charter-t3/references/reassessment.md#独立比较) · [还原事实独立判断](../skills/work-charter-t3/references/reassessment.md#还原事实独立判断) |
| 质量 | 项目复盘 | 分析 | 核实工程和决策原因，提出改进 | [主动轻重分级与暂停止损](../skills/work-charter-t3/references/retrospective-and-rules.md#主动轻重分级与暂停止损) · [复盘方法](../skills/work-charter-t3/references/retrospect.md#复盘方法) |
| 质量 | 规则审议 | 提案 | 查原有维护处、正反例与影响。实质变化先确认 | [尊重授权与一份记录跟到底](../skills/work-charter-t3/references/retrospective-and-rules.md#尊重授权与一份记录跟到底) · [规则融合方法](../skills/work-charter-t3/references/change-rules.md#规则融合方法) |
| 质量 | 独立审查 | 按审查约定 | 核实参与史和既定审查路线，优先复用合格的原审查者 | [check-reviewer-participation](../skills/work-charter-t3/references/coordination-and-recovery.md#check-reviewer-participation) · [独立审查](../references/shared/task-routing.md#独立审查) · [交接时让接收方真正能开工](../skills/work-charter-t3/references/t3-sessions.md#交接时让接收方真正能开工) |
| 接续 | 接续评估 | 查询 | 评估继续、刷新、换人或换模式的收益与代价，只给建议 | [先确认接续范围](../skills/work-charter-t3/references/team-handoff.md#先确认接续范围) |
| 接续 | 形成 Checkpoint / 形成交接点 | 收尾 | 整理成果和未决事项，核实停写范围。只形成时不启动接任或自动推送 | [形成-checkpoint](../skills/work-charter-t3/references/team-handoff.md#形成-checkpoint) |
| 接续 | 从 Checkpoint 接续 / 从交接点接续 | 可能接任 | 先查已有接任、后续变化与未决效果，再按所选模式接手，可分时或跨机 | [从-checkpoint-接续](../skills/work-charter-t3/references/team-handoff.md#从-checkpoint-接续) |
| 接续 | 刷新规则 | 原地刷新 | 原地核对并补读规则，保留进度、约定和已耗次数 | [先确认接续范围](../skills/work-charter-t3/references/team-handoff.md#先确认接续范围) |
| 接续 | 工作转交 | 可能交权 | 连办收尾和接续。正式换模式重新组队。只换 O 也新派 D，合规顶层 R 优先保留 | [先确认接续范围](../skills/work-charter-t3/references/team-handoff.md#先确认接续范围) |
| 模型与额度 | 额度策略 / 查看本项目额度策略 | 查询 | 查看本项目偏好、限制与生效范围。也可说“查看本项目额度策略” | [t3-额度偏好](../references/shared/task-routing.md#t3-额度偏好) |
| 模型与额度 | 额度评估 | 建议 | 按提供的周剩余量提出建议，不改配置、不主动查询供应商 | [人工状态和用量快照](../references/shared/resource-routing.md#人工状态和用量快照) |
| 模型与额度 | 调整派单偏好 / 额度调整 | 获准写入 | 明确要求后按范围设置并回读。仅本次不改长期偏好。原池不可用先停受影响的新派任务 | [t3-额度偏好](../references/shared/task-routing.md#t3-额度偏好) · [额度调整与-d-接管](../skills/work-charter-t3/references/team-handoff.md#额度调整与-d-接管) |
| 执行环境 | 存量治理 | 检查 | 核实版本、消费者及恢复依赖，默认只查不清理 | [存量治理](../references/shared/environment-setup.md#存量治理) |
| 宿主 | 分发预览 | 预览 | 查看目标差异、归属与冲突，不应用 | [变更与发布约束](../skills/harness-ops/SKILL.md#变更与发布约束) |

## 其他可以点名的功能

| 分类 | 关键词 | 效果 | 说明 | 方法 |
|---|---|---|---|---|
| 接续 | 采纳新版并体检 | 可能交权 | 仅按明确要求依新规转交工作并全面体检。先接住未决责任，用户定案并归位文档后恢复日常派单 | [upgrade-assess](../skills/work-charter-t3/references/upgrade-and-assess.md#upgrade-assess) |
| 执行环境 | 设施交接检查 | 检查 | 只读对照共享设施变化、交接回执和使用方验证，列出待核项与覆盖缺口 | [设施交接检查](../references/shared/environment-setup.md#设施交接检查) · [共享设施交接](../skills/work-charter-t3/references/plan-and-allocation.md#共享设施交接) |
| 工作管理 | 工作规划 | 提案 | 区分目标、当期交付、共用底座和后置项 | [分期与依赖](../skills/work-charter-t3/references/plan-and-allocation.md#分期与依赖) |
| 工作管理 | 进度核查 | 检查 | 核实已交付、待验和阻塞项 | [日常交付](../skills/work-charter-t3/SKILL.md#日常交付) |
| 方案 | 方案评估 | 分析 | 评指定稿，局部问题不自动派出旗舰 | [还原事实独立判断](../skills/work-charter-t3/references/reassessment.md#还原事实独立判断) |
| 方案 | 方向检查 | 分析 | 判断当前动作还是否服务用户目标 | [执行中局部偏航质疑](../skills/work-charter-t3/references/reassessment.md#执行中局部偏航质疑) |
| 文档管理 | 文档审计 | 检查 | 检查现行依据、冲突和遗漏 | [audit-or-repair](../skills/work-charter-t3/references/audit-and-adopt.md#audit-or-repair) · [build-the-responsibility-map](../skills/work-charter-t3/references/audit-and-adopt.md#build-the-responsibility-map) |
| 体检 | 指令体检 | 检查 | 核查指定指令文件与导航 | [指令体检](../skills/work-charter-t3/references/project-health.md#指令体检) |
| 体检 | 项目体检 | 检查 | 兼查计划、状态、依赖和历史回查线索 | [项目体检](../skills/work-charter-t3/references/project-health.md#项目体检) |
| 模型与额度 | 模型选型 | 建议 | 只选型，不自动派发或改变绑定 | [每次选择模型](../references/shared/task-routing.md#每次选择模型) |
| 宿主 | 宿主诊断 / 环境诊断 | 检查 | 按实际实例定位加载和能力问题 | [先分清职责与现状](../skills/harness-ops/SKILL.md#先分清职责与现状) |
| 宿主 | 配置核查 | 检查 | 区分主源、安装、发现和实际生效 | [先分清职责与现状](../skills/harness-ops/SKILL.md#先分清职责与现状) |
| 宿主 | 版本核查 | 检查 | 查现役版本与旧副本，不升级或清理 | [证据与交付](../skills/harness-ops/SKILL.md#证据与交付) |
| 执行环境 | PowerShell 检查 | 检查 | 核查命令、权限和进程边界，不执行示例 | [select-before-the-first-risk-command](../skills/use-powershell-safely/SKILL.md#select-before-the-first-risk-command) |
| 执行环境 | 软件依赖检查 / 依赖检查 | 检查 | 确认软件依赖和适用安装范围 | [选择环境](../references/shared/environment-setup.md#选择环境) |
| 飞书 | 飞书诊断 | 检查 | 检查回调、菜单和连接，不发送测试消息 | [入站连接菜单与追问](../skills/feishu-bot-messaging/SKILL.md#入站连接菜单与追问) |
| 飞书 | 飞书消息核查 / 消息核查 | 检查 | 核对送达与分片，不重发 | [发出什么怎样验收](../skills/feishu-bot-messaging/SKILL.md#发出什么怎样验收) |
