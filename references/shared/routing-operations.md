# T3 策略维护、接续与受限尝试

[选型入口](task-routing.md)按任务归类。[资源约束](resource-routing.md)负责本机资格、偏好、期限和计费。下面的命令均在当前主源根目录运行。它们只生成决策或更新本机记录，不会替用户更换模型、启动线程或发起外部调用。

## 先分清要改什么

| 意图 | 维护位置 |
|---|---|
| 某订阅暂时紧张、用尽或需要预留 | 资源约束中的 quota 命令。全局与项目硬限制都生效 |
| 在可替代路线中临时偏向某池 | preferences 命令。项目显式设置优先，项目选择 default 也会覆盖全局 |
| 持续改变一个角色的候选顺序 | 仓外的 `routing/policy.local.toml`。由指定的维护者预览并启用 |
| 资格、实例、额外合格组合变化 | 在获得相应决定并核实后更改本机 `routing-local.toml`，检查受影响的策略 |
| 调整独立性规则、专审门槛、角色含义或宿主协议 | 按治理流程审查职责和实现，普通偏好不能代替授权 |

## 维护者操作

先运行 `python -B routing/strategy.py audit`。查看当前版本、有效角色表、所有已记录的项目覆盖、全局和项目限制、未知池与未获资格的组合。没有覆盖的项目继承全局，无需逐条登记。审计仅涵盖本机资料，输出可能含项目标识，保留在本机。普通项目只查询自己的决策。

仓外文件只写差额。以下是格式示例，使用前应核实角色、候选键和批准范围。

```toml
schema = 1
[choices]
research = ["terra", "claude_ds"]

[review]
ordinary = ["high", "neon"]
```

候选键取自[公开策略](../../routing/policy.toml)。未覆盖的职责继承公开策略。已覆盖的职责允许重排或缩小自动候选。审查只能在同档内重排，不能削弱专审、独立性和异组限制。若确需扩展，只有标记 `extend` 的职责才可在本机资格文件的 `[eligible]` 表按角色登记额外组合键数组，先验收并获得授权，再在差额文件启用。`extend = true` 沿用普通扩展检查，数组形式的 `extend` 仅允许列出的额外组合。例如 `summary` 只可额外登记 `high`，登记后仍需预览并启用本机差额才会改变新派顺序。该表不代替实例的角色资格。手动入口、限量专审和跨模块保护不能借此自动放开。新协议、模型目录和其他硬约束变化仍需维护公开引擎。

```sh
python -B routing/strategy.py preview --file PATH
python -B routing/strategy.py apply --file PATH --expect HASH
python -B routing/strategy.py audit
python -B routing/strategy.py preview --to REV
python -B routing/strategy.py rollback --to REV --expect HASH
```

PATH 指向本机差额文件。核对 changes、unavailable、scopes 和实际项目授权，使用当次 preview 值替换 HASH。只有启用或回退才写入策略，过期预览会被拒绝。回退将选中版本的差额按当前目录重新验证并记为新版本，0 表示继承公开策略。它不会还原或清空偏好、账本、资格、线程和历史记录。空差额可以用仅含 schema 的文件。管理文件与版本库保留在本机，不向仅用公开包的执行端注入私人正文。

公开表描述缺省配置。每次派发调用当前主源、新进程的解析命令，以生效版本为准。资格撤销后检查 blocked_current 并修正受影响的差额，无关职责照常查询。检查 revision 和综合策略、资格、项目偏好与限制的 decision_version，排队跨越策略变化时重新查询。回执记录角色、版本、请求组合、实际受理组合和仍未知的能力。发现旧项目沿用提示词内的模型表，先恢复到此入口。首次迁移需让旧会话读取新规则。解析器不拦截绕过它的宿主调用。

<a id="selection-evidence"></a>
## 选型差异与核实范围

普通新派用 `--details`，建线和续派自动附带明细。检查 `query_constraints` 的实际派发端、跨端范围、目标实例、排除池、升档和审查要求。额外限制可附 `--constraint-source user|agreement|data|tool|host|binding` 声明类别，在原工作记录保留可查依据。程序不验证权限或授权原文。`current_only` 表示未声明跨端，先确认这是否符合实际授权。

`baseline_diff` 在同一快照内对照本职责的通常候选，去掉实例点选、手动入口及指定档位，保留跨端许可范围、资格、禁用池、审查等级和独立性要求。比较首选与增减候选，首选相同也可能缩小了后备范围。对照值仅用于解释，不能据此放开实际的数据或工具限制。只派实际获准的顶层 `target` 或 `modelSelection`。没有合规候选时停止，续派和按量请求不重新比选，不另行预占费用。竞争走专用双案入口。

审查结果中的 `declared_participants_only` 只表示已核对申报的参与者，未报身份时为 `verify_before_binding`。双方仍须核实实际参与史。

## 新派、建线与续派

```sh
python -B routing/resolve.py implementation --current codex --project-id PROJECT --cross --details
python -B routing/resolve.py coordination --current codex --project-id PROJECT --cross --mode launch
python -B routing/resolve.py implementation --current codex --project-id PROJECT --cross --mode continue --thread THREAD --harness INSTANCE --model MODEL --effort EFFORT
python -B routing/resolve.py review --current codex --project-id PROJECT --cross --mode continue --thread REVIEWER --reviewer REVIEWER --participant AUTHOR --author FAMILY --harness INSTANCE --model MODEL --effort EFFORT
```

新派使用 target。已获准建线时使用 modelSelection，项目、工作目录、角色、授权和工具能力另核实。续派必须从宿主读回原线程、实例和准确的登记型号与推理档，含复审档次和原竞争条件。运行时短名要与原派单完整组合对账。复审逐一列出全部参与者。已有手动组合可续用，普通偏好不改绑。全局或项目禁止、缺资格、身份冲突或无精确组合时停止受影响调用，不以新派绕过。解析器只能校验传入的身份，不能认证宿主中的角色关系。两方方案比较按原专用入口加 `--details` 可查版本及仍需征集的组合。

## 有限机会与高代价重试

对可控的高代价工作，授权管理者把同一验收条件固定为稳定的 KEY，在实际发出每一次业务提交的执行点接入以下命令。保持授权、项目和条件不变。普通自验不建账。账本不是业务授权，也不替代更小的资源上限。

```sh
python -B routing/attempts.py list --project-id PROJECT
python -B routing/attempts.py status --project-id PROJECT --condition KEY
python -B routing/resolve.py implementation --current codex --project-id PROJECT --cross --condition KEY --details
python -B routing/attempts.py begin --project-id PROJECT --condition KEY --ticket REQUEST --evidence BASIS --goal "ACCEPTANCE"
python -B routing/attempts.py failed --project-id PROJECT --condition KEY --ticket REQUEST --evidence RESULT
python -B routing/attempts.py resume --project-id PROJECT --condition KEY --ticket DECISION --evidence APPROVAL
```

接任或高代价重试前用 `list` 只读查看本项目验收条件、暂停、未决票号、累计次数及首末证据引用。用稳定的 KEY 指向实际目标，`begin` 可加 `--goal` 登记非敏感短名，同键复用原名。旧记录无短名时对照原始回执。无账本或未登记都不证明尚未尝试。

派发明细的 `attempts` 仅列本项目的暂停键和未决键，不回显证据。换名、拆分和换线程时按实际验收目标核对，同一目标沿原键执行，不凭新键返回了候选就重提。可能重叠时先对账，无关工作不受牵连。工具无法识别两条任意文本是否指向同一目标。单装时在交接记录中核对。

先核对既有授权、次数、成本、共同前提和真实阻塞。用不含敏感内容的短标识引用证据。每个新尝试只在 begin 成功后执行一步。并发占用、重复票号、连续三败或查询错误时不得继续。将 failed 换成 passed 表示真实通过，cancelled 仅在核清该步没有产生业务尝试时使用。registrations 记录登记数，total 统计已核实提交，cancelled 单列。效果未知保留占用，先对账。第二败后的共同前提检验、提前止损与实际余量由责任人核验。三败后主动复盘，只有收到用户明确放行才能用新的决定标识 resume。累计结果保留。只有明确接入的执行点才有程序保护，无法限制内部循环时拆分为单步。
