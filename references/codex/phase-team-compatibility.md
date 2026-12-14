# Team 与旧 Flat / Standard 条件分支

仅为已记录的 arrangement-v2 或更早的 Team、Phased、Flat、Standard 合同解释原路由。新 Team 从 [现行会话流程](phase-session-workflow.md#新任务的-direct-和-team) 接续。
共同保护引用 [AGENTS](../../instructions/shared.md#shared-protections)，可移植分工沿适用 Charter；
消息和下一回合能力沿 [Phase §7.7](phase-session-workflow.md#77-native_thread_delivery)。

## 合同与责任

P 持有合同、范围内 finding 处置和稳定验收；E 实施、检查、修复并交付；
R 独立只读审查。O 协调目标、优先级、跨线取舍和项目约定结果。
旧 O→P→E 合同的执行路线仍经 P；O 的规划产物审查与 E 的执行审查分开。

已批准 Definition/Delivery 或 delegated Mandate 覆盖的角色创建、双向消息、
tranche 和同范围纠正直接按合同执行。缺少角色创建或效果授权时只请求该缺口。
E 内部 slices 由 E 连续推进；独立有用结果、权限/效果/回退边界才划分 tranche。
旧 Subphase / SUBPHASE_* 记录仍定位原工作包。

## 生命周期与验收

Definition 使用 draft → proposed → approved → completed；被有效新合同替代时记
superseded。执行进展、R finding、P/O verdict 和 integration 状态各在原 owner 记录。
approved 的 Definition 在实施期间保持该批准状态。

Team 的普通路径：
E 完成作者检查 → R 审查 → 原 E 修复/验证 → 同一有效 R 复审 → P 接受稳定结果。
旧合同明确逐轮经 P 时保留原路径。P/O 核对合同和必要覆盖，复用 R 的技术结论。

P 的 checkpoint verdict 为 ACCEPTED、CORRECTION_REQUIRED 或 DECISION_REQUIRED。
后者附具体选择和有权 owner；可核实技术事实先读证据。只有无用户可决定事项的阻断，
直接报告阻断和恢复条件。真实验收依赖必须把绑定 checkpoint 的 disposition 送给
下一动作负责人；纯事实和机械记录结束无需接受回执。

completed 需约定结果验收、获准 closeout/治理记录完成，且必要未决选择已关闭。
Flat 下一 Definition、Standard 下一 Mandate 沿实际用户批准点；用户已明确预批的
有界阶段序列复用原批准。内部步骤、修复轮次和 tranche 名称由执行者安排。

## 条件载荷

| 名称 | 内容及接收方动作 |
|---|---|
| PHASE_PLANNER_BOOTSTRAP | 获批 Definition 或 planning Mandate、准确 workspace、规划/验收责任及第一动作；P 核对后路由已获准 E |
| SUBPHASE_EXECUTOR_BOOTSTRAP | 整个获准工作包、合同/当前入口、工作区和 closeout 约定、检查/停止/回传路线；E 连续完成包内工作 |
| EXECUTOR_COMPLETION_PACKET | baseline→result、实际结果、验证/终态、R 覆盖、dirty/commit 状态、文档影响和剩余问题；正文用紧凑 Notice |
| PLANNER_VERDICT_RETURN | checkpoint、verdict、依据、下一已获准动作或具体阻断、writer 处置；送给依赖该裁定的 E |
| EXECUTOR_CORRECTION | 原 finding、证据、差额和必要验证；新 Team 的中间修复 R→E→R，旧合同沿原路 |
| NEXT_SUBPHASE | 前包已接受，下一获批包的差额、依赖和验收；可与 verdict 合并 |
| ROLE_RECOVERY_OR_SUCCESSOR | 同角色 checkpoint、有效授权、writer/dirty owner、未完工作和下一动作 |

Flat 初始规划 owner 负责初始合同；获批的独立 P/E 角色沿合同创建，
该规划 owner 保持原职责。冷载荷给来源和边界，warm 给差额，recovery 恢复当前状态。
具体标题、model、workspace 和投递能力依 Phase §7。

## Standard 项目层

用户明确要求按标准流程或等价请求时启用。已有 P/E 先建立实际分工的纳入检查点，
再按批准职责接续。O 提前处理方向、跨 Phase 依赖和总成本取舍；
普通修复在 P/E 路线收束，O 按 Mandate 接受约定结果。

Mandate 在已有路线图/合同 owner 记录稳定 ID、基线、状态和以下实际内容：
固定成果/接口/验收/约束，P 的阶段裁量，E 的可调方法，获准执行/投递/成本/效果，
以及需 O/用户决定的例外。明确是 planning-only，还是授权 P 定稿并派发。
Definition 引用 Mandate 的现有内容。

Mandate 由用户批准。已明确 delegated-finalization-and-dispatch 时，P 核对固定
要求、成本、效果和验收边界，记录 conformance 后批准 Definition 并派发。
仅 planning-only 或仍有用户保留选择时，先完成该决定再进入实施。

P 接受整个 Phase 后给 O 一份完整结果。O 返回一次 checkpoint-bound disposition；
纠正交回 P 映射，范围外效果交用户。记录完已有 verdict 即完成机械收尾。

Standard 载荷复用上表和 Phase §7.7：
- PROJECT_ORCHESTRATOR_BOOTSTRAP：治理范围、当前路线图和第一 Mandate 目标。
- ORCHESTRATOR_TO_PHASE_PLANNER：已批准 Mandate、planning-only 或定稿派发权、
  固定要求、可调方法、workspace/writer 和结果路径。
- PHASE_COMPLETION_TO_ORCHESTRATOR：P verdict、验收/验证/R 证据、integration、
  残余决定和 writer 状态。
- ORCHESTRATOR_CORRECTION_TO_PLANNER：绑定 checkpoint 的差额、依据和返回路径。

## 中途纳入与旧合同

在可安全交接的检查点记录当前 repo/worktree/branch、角色/writer、目标、已接受结果、
在途工作、未关 finding/决定/审批和建议调整。复用可恢复的现有角色及有效结果。
owner 或范围冲突停止依赖交接，先由原责任者调和；由有权用户确认新增分工。
被冻结的旧批准点继续生效，旧合同具体兼容在适用 Charter 分支查询。
