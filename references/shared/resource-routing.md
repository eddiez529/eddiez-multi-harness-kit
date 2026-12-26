# 本地额度和能力登记

在仓库根执行示例，把 PROJECT 换成实际项目 ID。工具只做决策支持，不会登录账号、修改 Provider 或启动任何模型。T3 的场景先区分普通工作、独立方案和正式审查，再按[角色表](task-routing.md)及已有授权操作。

策略变更、跨项目审计、续派和有限尝试见[运行手册](routing-operations.md)。

## 每次派发

1. 确认目标、写面、现有绑定、预算、可披露数据与必需工具。解析器无法替你核实人的决定、登录主体、线程贡献史或当前运行时的实际能力。明确指定的路线不可用时说明差额。
2. 本地状态读取全局和项目两层，项目的普通偏好覆盖全局偏好。两个范围的禁用、用尽和保留条件取交集。实时读数独立生效。不要用偏好解除限制。修改只影响下一次新派，不重新绑定在途工作。
3. 普通任务先看额度是否紧张，再按有效偏好和角色候选顺序排序。仅对 `evidence` 和 `research`，如果当前策略排在首位的 `go` 候选合格且额度正常，`chatgpt` 或 `gemini` 偏好会保留它，仍可调整后续主力候选的顺序。预留或紧张的池不享受这项优先权。单次点名、本机策略将主力排在前面、资格和跨端限制均按原规则处理。`implementation` 和 `testing` 仍按普通偏好排序。R 按[审查对象和独立性](task-routing.md#独立审查)选型。方案比较只核实实际出案的席位，保持指定的家族和材料范围。
4. 核对返回的 `target` 与宿主目录。派给 T3 时仅传已确认的完整组合，不能自动继承不适用的参数。无可用组合时报告缺口。由实际执行者检查在途状态和消耗。发起后遇到不确定结果须先对账。

## 人工状态和用量快照

```sh
python -B routing/preferences.py --project-id PROJECT --set go
python -B routing/quota.py set gemini reserved --allow coordination complex_coordination --global
python -B routing/quota.py set chatgpt tight --project-id PROJECT
python -B routing/quota.py show --project-id PROJECT
python -B routing/quota.py set gemini normal --global
```

池名来自登记。只有明确全局要求才使用 `--global`。保留项 `--allow` 用实际任务键，审查和方案比较分别为 `review` 和 `proposals`。若只保留给 O，双案不能借 O 身份使用该池。状态包括 normal、tight、reserved、disabled、exhausted、unknown。紧张仅后移，缺读数仍按已有策略，不推断余额。带时区的 `--until` 只设该范围该池的临时限制，不带期限只设长期限制。全局和项目各层与在效观测共同生效。预留取交集，临时 normal 或 tight 不解除长期禁用。明确取消临时限制用 `quota.py set POOL --project-id PROJECT --clear-temporary`。有效的临时预留、禁用或耗尽也不能被更短或更宽的临时规则静默替换。仅在明确获准放宽指定范围、池和期限时，才随新状态及 `--until` 加 `--replace-temporary`（批量字段 `replace_temporary`）。整池预留不能代替单个 D 的交接。[迁移与回退](routing-operations.md#settings)。

额度评估采用用户本次提供的周剩余量，缺少影响选择的值时集中询问。保留窗口、剩余或已用的口径与时间，缺项为未知。默认不读取 Usage，不请求供应商。报数只支持建议，不自动改配置、写观测或通知。明确要求调整项目偏好时无需先报数。

仅对另有授权且可核实的计量数据，按真实池和窗口维护已有观测。以下数值仅作演示。

```sh
python -B routing/quota.py observe go weekly --remaining 24 --demand 30 --until 2099-01-01T00:00:00Z
```

每个窗口使用相同单位的剩余值和到下次重置前的需求预测。根据近期消耗速度、剩余时长、尚未计入的在途任务和预留职责估计需求。单窗口剩余为零则排除，剩余不超过预测则后移。多个窗口取最严格结果。更新同名窗口会替换旧观测，失效时间不晚于重置时间。过期降为未知，不取消人工限制。没有后台抓取订阅账户。无新数据时保留原偏好，不能用未知状态开通付费。

## 登记已通过验证的路线

局部实施统一用 `implementation`。既有能力清单或额度保留名单中的旧名 `batch` 在读取时忽略，其他角色原样生效。仅允许旧名的保留池仍处于保留状态，核实适用范围后才能显式加入 `implementation`。历史预占和结算记录不改写。

与偏好库同目录的 `routing-local.toml` 仅留本机。没有该文件时使用公开默认值。应用前检查文件归属，受管 Provider ID 必须唯一。示例仅演示格式。

```toml
[verified]
claudeAgent = ["implementation", "testing"]

[routes.extra]
harness = "codex"
models = ["high", "xhigh"]
verified = ["backend"]
pool = "second"
billing = "subscription"
```

`extra` 是独立且已验证的 T3 Provider 实例 ID。models 使用策略中的组合键，家族由完整型号登记，同一 Harness 的独立实例必须显式列出合格组合。若共用同一份计量，务必填写同一个 pool。不能把同一 Provider 实例背后的多个账号视作可自动切换的入口。新增不同 Harness 还须适配参数、工具、权限与分发。禁止写凭据。撤销登记前先结清在途费用并清除引用该池的偏好。

OpenCode、Claude Code 和 DSH 初始均不开放任何目标角色。同一个 Go 订阅下，`opencode` 和 `claudeAgent` 共用 `go` 池，分别用 `variant` 和 `effort` 指定档位。以实际模型识别家族，逐实例登记 `[verified]`。该清单记录允许派发的职责。按角色区分自动和手动候选，优先 Go 不会启用手动入口。

T3 DSH 使用独立的 `dsh` 实例，通过 OpenCode Go 计入同一 `go` 池。仅将已验证的组合按角色登记。当前 DSH 候选仅限明确指定的 `evidence`，不改变默认顺序。GLM-5.3 的 ACP 模型号是 JSON 数组字符串 `["opencode-go","opencode-go/glm-5.3"]`。只有模型选项时传空 `options`，续派的 `--effort default` 仅用于核对绑定。不要传其他端的档位或从默认值推断推理强度。目录、模型或选项发生变化后重新核验。

逐项核实公开资料授权、工作区继承、冷启动、压缩恢复、实际型号与档位、必要工具和相同任务行为，再按实际通过的职责登记。迁移时如用户明确批准特定职责沿用已有证据，应在本机分列本端实测和授权沿用的范围，不能把后者标成新端实测。改版本或失效后撤下受影响角色。仅支持推理档位不代表具有浏览器或搜索工具。工作台预览仅证明文件计划。

## 有界按量调用

默认排除 metered。必须有明确的项目、额度和费用授权，且实际执行端能保证单次费用上界。不能界定时不派单。示例假定 extra 登记为 metered，池为 second，具有独立服务端限额。整数字段使用该池一致的最小计费单位。不能把订阅溢出自动转余额。

```sh
python -B routing/quota.py authorize second --project-id PROJECT --cap 100 --until 2099-01-01T00:00:00Z
python -B routing/resolve.py backend --current codex --cross --harness extra --project-id PROJECT --request UNIQUE --bound 12
python -B routing/quota.py settle second --project-id PROJECT --request UNIQUE --actual 8
```

每池一次仅绑定一个获准项目和累计上限。重新授权不冲销已花费或预占。普通查询不写入，显式预占使用串行事务与唯一业务请求号。回执或调用效果未明时保留占用，禁止换号重提。核实未调用可按零结算，超出上界记录实际费用并撤销后续授权。此账本只约束通过本入口的预占，不拦截外部直接调用。
