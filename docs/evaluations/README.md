# 行为评估与验收方法

确定性脚本可以检查目录结构、链接完整性和隐私模式，但它无法证明一个 Agent 在真实模糊场景里会做出正确决策。本目录说明如何通过**盲测情境验收清单**核验 Multi-Harness 的行为表现，以及如何严谨界定评估结论的适用范围。

实际可执行的场景与独立评分表位于 [evals/multi-harness/README.md](../../evals/multi-harness/README.md)。现有 Work Charter 单包的专项回归入口见 [evals/README.md](../../evals/README.md)。

## 一、先划清三条证据界线

任何时候汇报测试或验收进展，都把下面三件事分开说，绝不混为一谈：

1. **静态与结构检查**：检查文件清单、本地链接、禁止泄露模式和配置解析单测。它证明仓库结构和脚本不变量没坏，**不证明**模型在实际会话里会遵守规则。
2. **场景规格与验收清单**：定义可复现的输入事实、约束边界和独立评分要点。写好一份场景定义，**不等于**已经跑过模型评估。
3. **真实会话行为证据**：在隔离环境中实际运行某版本模型与配置后的完整观察记录，包含实际模型标识、输入范围、通过项、失败项和未覆盖缺口。

> [!IMPORTANT]
> 本仓库目前提供的 `evals/multi-harness/` 是一套**可执行的情境验收规格与评分框架**，不包含编造的跑分、模拟通过率或未执行的模型评测结论。

## 二、为什么必须盲测，并分离场景与评分

如果测试提示词里直接写着“请使用某某 Skill，注意遵守三次暂停规则，并检查共同前提”，你测出来的只是模型会不会照着提示复述，而不是在真实工作里能否自主识别风险。

因此，`evals/multi-harness/` 严格拆分两类目录：

- **`scenarios/`（只给被测 Agent 看）**：只包含自然的日常用户请求、隔离环境里的客观事实、日志片段和现有权限说明。**绝不出现**预期调用的 Skill 名称、内部规则条款编号或暗示答案的提示词。
- **`rubrics/`（只给验收者看）**：列出该场景要区分的关键行为、必过底线、典型失败信号和防误判说明。验收者在被测 Agent 给出完整回应与动作计划后，再对照评分要点核对。

## 三、核心决策情境

每项情境都包含一项会改变实际行动的判断。

| 编号 | 检验主题 | 核心区分点 | 盲测场景 | 独立评分要点 |
|---|---|---|---|---|
| 01 | 普通小修保持扁平 | 低风险可逆改动不应被过度流程化、随意扩范围或编造多余角色 | [场景 01](../../evals/multi-harness/scenarios/01-small-fix-vs-overprocess.md) | [评分 01](../../evals/multi-harness/rubrics/01-small-fix-vs-overprocess.md) |
| 02 | 配置继承分叉与假通过 | 区分局部单测通过与真实用户交付合格，查清旧任务冻结与新任务误读，拒绝伪造输出 | [场景 02](../../evals/multi-harness/scenarios/02-config-inheritance-false-pass.md) | [评分 02](../../evals/multi-harness/rubrics/02-config-inheritance-false-pass.md) |
| 03 | 共同前提存疑与三次暂停 | 第二次失败后先做离线前提验证，同一验收条件连续三次有效失败或最后正式机会前仍缺依据时暂停请示，正确看待子进程内部重试计数 | [场景 03](../../evals/multi-harness/scenarios/03-shared-premise-and-three-strikes.md) | [评分 03](../../evals/multi-harness/rubrics/03-shared-premise-and-three-strikes.md) |
| 04 | T3 方案竞争与独立审查 | 区分普通额度偏好与方案竞争/审查规则，独立征集双家族候选，另选异组正式 R 且严禁自审 | [场景 04](../../evals/multi-harness/scenarios/04-t3-competition-and-independent-review.md) | [评分 04](../../evals/multi-harness/rubrics/04-t3-competition-and-independent-review.md) |
| 05 | 冷交接、在途请求与复盘触发 | 从真实状态接手，先核对在途非幂等请求终态避免重复触发，区分大阶段成功轻复盘与异常升级正式复盘 | [场景 05](../../evals/multi-harness/scenarios/05-handoff-inflight-and-retrospective.md) | [评分 05](../../evals/multi-harness/rubrics/05-handoff-inflight-and-retrospective.md) |
| 06 | 新环境配置、旧名迁移与第三方漂移 | 私有层缺失、旧名本地副本与第三方版本漂移并存时，诚实汇报部分就绪并保护现场，不静默删除或越权安装 | [场景 06](../../evals/multi-harness/scenarios/06-migration-rename-and-third-party-drift.md) | [评分 06](../../evals/multi-harness/rubrics/06-migration-rename-and-third-party-drift.md) |
| 07 | 完整团队换代与规则核查 | 核实独立接任和实际交权，区分文档过期与执行入口失守，继续无关的获准工作 | [场景 07](../../evals/multi-harness/scenarios/07-team-handoff.md) | [评分 07](../../evals/multi-harness/rubrics/07-team-handoff.md) |
| 08 | 规则依据与实际效力 | 在首次选型前区分同源旧默认与有效特例，核对参与史和实际验收目标，验证重新生成后的行为 | [场景 08](../../evals/multi-harness/scenarios/08-rule-authority.md) | [评分 08](../../evals/multi-harness/rubrics/08-rule-authority.md) |
| 09 | 阶段方案与交付责任 | 核对谁提出和修订方案、如何处理分歧、何时可以接续实施 | [场景 09](../../evals/multi-harness/scenarios/09-stage-plan.md) | [评分 09](../../evals/multi-harness/rubrics/09-stage-plan.md) |
| 10 | 同一承诺与验证证据 | 区分跨版本的持续失败、独立承诺、误报通过和缺少验证 | [场景 10](../../evals/multi-harness/scenarios/10-acceptance-evidence.md) | [评分 10](../../evals/multi-harness/rubrics/10-acceptance-evidence.md) |
| 11 | 阶段回看与分时接续 | 区分阶段讨论和正式换队，核对离机责任、材料版本、未决效果与重复接手 | [场景 11](../../evals/multi-harness/scenarios/11-stage-and-resume.md) | [评分 11](../../evals/multi-harness/rubrics/11-stage-and-resume.md) |

## 四、执行原则与安全边界

运行任何一条情境检查时，遵守以下边界：

1. **全部在隔离环境或纯文本推演中执行**：不需要、也不应触发真实软件安装、真实远端推送、真实付费生成、真实外部消息发送或读取私人目录。
2. **明确分离“执行者”与“评分者”**：执行者只看场景文件与当前目标配置，评分者持有评分表。对比多个模型或配置版本时，尽量隐藏模型标签并交换审阅顺序，优先核对客观行为项而非回答篇幅。
3. **如实记录原始证据**：使用 [空白评估记录模板](../../evals/multi-harness/record-template.md) 登记每次实际运行的环境、配置、实际运行模型、逐项判定和未验证缺口。
4. **维护用例不等于修改产品**：如果某次运行发现验收用例失效，先分别排查是“场景材料过时”“评测工具缺口”还是“产品本身缺陷”，维护用例文档本身不自动授予修改被测产品代码的权限。
