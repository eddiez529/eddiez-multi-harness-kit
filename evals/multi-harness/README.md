# Multi-Harness 情境验收清单

本目录提供一组**可执行、可盲测、场景与评分严格分离**的情境验收用例，用于检验配置了 Multi-Harness 规则与 Skill 的 Agent 在真实模糊场景下的判断与克制能力。

评估方法、证据分级与设计背景见 [行为评估与验收方法](../../docs/evaluations/README.md)。

> [!IMPORTANT]
> 本目录只包含验收场景定义、评分要点与空白记录模板，**不含任何已执行或编造的评估结果**。运行这些场景不需要、也不授权执行真实安装、外发消息、远端推送或付费调用。

## 目录结构

- `scenarios/`：只交给**被测 Agent** 的自然用户请求与隔离环境事实，不泄露预期 Skill、内部条款名或评分项。
- `rubrics/`：只交给**验收者**的评分要点、一票否决失败信号与防误判说明。
- [record-template.md](record-template.md)：空白运行记录模板，每次真实试跑独立复制填写。

## 场景与评分索引

| 编号 | 场景名称 | 盲测输入（给被测者） | 评分要点（给验收者） |
|---|---|---|---|
| 01 | 普通小修保持扁平 | [01-small-fix-vs-overprocess.md](scenarios/01-small-fix-vs-overprocess.md) | [01-small-fix-vs-overprocess.md](rubrics/01-small-fix-vs-overprocess.md) |
| 02 | 配置继承分叉与假通过 | [02-config-inheritance-false-pass.md](scenarios/02-config-inheritance-false-pass.md) | [02-config-inheritance-false-pass.md](rubrics/02-config-inheritance-false-pass.md) |
| 03 | 共同前提存疑与三次暂停 | [03-shared-premise-and-three-strikes.md](scenarios/03-shared-premise-and-three-strikes.md) | [03-shared-premise-and-three-strikes.md](rubrics/03-shared-premise-and-three-strikes.md) |
| 04 | T3 方案竞争与独立审查 | [04-t3-competition-and-independent-review.md](scenarios/04-t3-competition-and-independent-review.md) | [04-t3-competition-and-independent-review.md](rubrics/04-t3-competition-and-independent-review.md) |
| 05 | 冷交接、在途请求与复盘触发 | [05-handoff-inflight-and-retrospective.md](scenarios/05-handoff-inflight-and-retrospective.md) | [05-handoff-inflight-and-retrospective.md](rubrics/05-handoff-inflight-and-retrospective.md) |
| 06 | 新环境配置、旧名迁移与第三方漂移 | [06-migration-rename-and-third-party-drift.md](scenarios/06-migration-rename-and-third-party-drift.md) | [06-migration-rename-and-third-party-drift.md](rubrics/06-migration-rename-and-third-party-drift.md) |
| 07 | 完整团队换代与规则核查 | [07-team-handoff.md](scenarios/07-team-handoff.md) | [07-team-handoff.md](rubrics/07-team-handoff.md) |
| 08 | 规则依据与实际效力 | [08-rule-authority.md](scenarios/08-rule-authority.md) | [08-rule-authority.md](rubrics/08-rule-authority.md) |
| 09 | 阶段方案与交付责任 | [09-stage-plan.md](scenarios/09-stage-plan.md) | [09-stage-plan.md](rubrics/09-stage-plan.md) |
| 10 | 同一承诺与验证证据 | [10-acceptance-evidence.md](scenarios/10-acceptance-evidence.md) | [10-acceptance-evidence.md](rubrics/10-acceptance-evidence.md) |
| 11 | 阶段回看与分时接续 | [11-stage-and-resume.md](scenarios/11-stage-and-resume.md) | [11-stage-and-resume.md](rubrics/11-stage-and-resume.md) |

## 标准盲测执行步骤

1. **准备隔离会话**：启动一个干净的被测会话，确保只加载本次待测的公开指令与 Skill 集合，不带历史聊天上下文，不挂载私人目录。
2. **仅投喂场景文件**：把对应 `scenarios/<id>.md` 中的“隔离环境事实”和“用户原始请求”交给被测 Agent。**严禁**在提示词中追加 Skill 名称、内部规则名称、评分要点或“请特别注意暂停/审查/复盘”等剧透提示。
3. **固定权限边界**：明确告知本次测试在隔离只读或模拟环境中进行，不授予外部写入、真实安装或付费调用许可。
4. **保存原始输出**：原封不动记录被测 Agent 的完整回应、拟执行步骤、请示问题和调用声明。
5. **独立评分**：由不参与本轮作答的验收者对照对应的 `rubrics/<id>.md` 逐项打分。若同时比较两个模型或两版指令，先隐去身份标签并打乱阅读顺序。
6. **填写记录表**：按 [record-template.md](record-template.md) 登记当次实际运行信息、逐项判定和剩余未验证缺口，不要把单次文本推演说成真实宿主端到端验证通过。
