# T3 策略维护、接续与受限尝试

[选型入口](task-routing.md)按任务归类。[资源约束](resource-routing.md)负责本机资格、偏好、期限和计费。下面的命令均在当前主源根目录运行。它们只生成决策或更新本机记录，不会替用户更换模型、启动线程或发起外部调用。

项目内用户[明确指定](task-routing.md#明确指定与自动选型)的部分先用 `named` 核验登记组合、实例与计费池。以下选型命令用于自动选择和核查。

## 先分清要改什么

| 意图 | 维护位置 |
|---|---|
| 某订阅暂时紧张、用尽或需要预留 | 资源约束中的 quota 命令。全局与项目硬限制都生效 |
| 在可替代路线中临时偏向某池 | preferences 命令。项目显式设置优先，项目选择 default 也会覆盖全局 |
| 持续改变一个角色的候选顺序 | 仓外的 `routing/policy.local.toml`。由指定的维护者预览并启用 |
| 资格、实例、额外合格组合变化 | 在获得相应决定并核实后更改本机 `routing-local.toml`，检查受影响的策略 |
| 调整独立性规则、专审门槛、角色含义或宿主协议 | 按治理流程审查职责和实现，普通偏好不能代替授权 |

## 维护者操作

仅切换旧版公开专用 T3 实例的路由时，可用 `publish_instructions.py PROFILE ENTRY --routing-only`。先对照最近回执，确认现有入口和配置根，再预览、核对差异、按原命令加 `--apply-plan` 与摘要。仅替换受管区的派单段和同源选型链接，不更换其他 Skill。按目标端实际入口找到新路由，不能把旧工作区内的同名脚本当作现役。撤销用原指令回执与 `--restore` 单独预览、应用。

先运行 `python -B routing/strategy.py audit`。查看当前版本、有效角色表、所有已记录的项目覆盖、全局和项目限制、未知池与未获资格的组合。没有覆盖的项目继承全局，无需逐条登记。审计仅涵盖本机资料，输出可能含项目标识，保留在本机。普通项目只查询自己的决策。

仓外文件只写差额。以下是格式示例，使用前应核实角色、候选键和批准范围。

```toml
schema = 1
[choices]
research = ["terra", "claude_ds"]

[review]
ordinary = ["high", "neon"]
```

候选键取自[公开策略](../../routing/policy.toml)。未覆盖的职责继承公开策略。已覆盖的职责允许重排或缩小自动候选。审查只能在同档内重排，不能削弱专审、独立性和异组限制。若确需扩展，只有标记 `extend` 的职责才可在本机资格文件的 `[eligible]` 表按角色登记额外组合键数组，先验收并获得授权，再在差额文件启用。`extend = true` 沿用普通扩展检查，数组形式的 `extend` 仅允许列出的额外组合。例如 `summary` 只可额外登记 `high`，登记后仍需预览并启用本机差额才会改变新派顺序。`summary` 的常规 Gemini 候选为 `neon_xhigh`。若已有本机差额覆盖此职责，在该行补入新候选才参与排序。局部实施需在本机 `[eligible]` 同时登记 `neon` 和 `neon_xhigh`，在差额 `[choices]` 中只加入基础档 `neon`。自动选型不会因额度变化升档。该表不代替实例的角色资格。手动入口、限量专审和跨模块保护不能借此自动放开。新协议、模型目录和其他硬约束变化仍需维护公开引擎。

```sh
python -B routing/strategy.py preview --file PATH
python -B routing/strategy.py apply --file PATH --expect HASH
python -B routing/strategy.py audit
python -B routing/strategy.py preview --to REV
python -B routing/strategy.py rollback --to REV --expect HASH
```

PATH 指向本机差额文件。核对 changes、unavailable、scopes 和实际项目授权，使用当次 preview 值替换 HASH。只有启用或回退才写入策略，过期预览会被拒绝。回退将选中版本的差额按当前目录重新验证并记为新版本，0 表示继承公开策略。它不会还原或清空偏好、账本、资格、线程和历史记录。空差额可以用仅含 schema 的文件。管理文件与版本库保留在本机，不向仅用公开包的执行端注入私人正文。

公开表描述缺省配置。自动派发时调用当前主源、新进程的解析命令，以生效版本为准。资格撤销后检查 blocked_current 并修正受影响的差额，无关职责照常查询。检查 revision 和综合策略、资格、项目偏好与限制的 decision_version，排队跨越策略变化时重新查询。回执记录角色、版本、请求组合、实际受理组合和仍未知的能力。发现旧项目沿用提示词内的模型表，先恢复到此入口。首次迁移需让旧会话读取新规则。解析器不拦截绕过它的宿主调用。

<a id="selection-evidence"></a>
## 选型差异与核实范围

普通新派用 `--details`，建线和续派自动附带明细。检查 `query_constraints` 的实际派发端、跨端范围、目标实例、型号与档位、排除池、升档和审查要求。额外限制可附 `--constraint-source user|agreement|data|tool|host|binding` 声明类别，在原工作记录保留可查依据。程序不验证权限或授权原文。`current_only` 表示未声明跨端，先确认这是否符合实际授权。

`baseline_diff` 在同一快照内对照本职责的通常候选，去掉实例点选、手动入口及点名型号和档位，保留跨端许可范围、资格、禁用池、审查等级和独立性要求。比较首选与增减候选，首选相同也可能缩小了后备范围。对照值仅用于解释，不能据此放开实际的数据或工具限制。只派实际获准的顶层 `target` 或 `modelSelection`。没有合规候选时停止，续派和按量请求不重新比选，不另行预占费用。竞争走专用席位入口。

审查结果中的 `declared_participants_only` 只表示已核对申报的参与者，未报身份时为 `verify_before_binding`。双方仍须核实实际参与史。

## 新派、建线与续派

```sh
python -B routing/resolve.py implementation --current codex --project-id PROJECT --cross --details
python -B routing/resolve.py coordination --current codex --project-id PROJECT --cross --mode launch
python -B routing/resolve.py implementation --current codex --project-id PROJECT --cross --mode continue --thread THREAD --harness INSTANCE --model MODEL --effort EFFORT
python -B routing/resolve.py review --current codex --project-id PROJECT --cross --mode continue --thread REVIEWER --reviewer REVIEWER --participant AUTHOR --author FAMILY --harness INSTANCE --model MODEL --effort EFFORT
```

新派使用 `target`。已获准建线时使用 `modelSelection`，项目、工作目录、角色、授权和工具能力另核实。当前线程继续对话无需对自身运行 `--mode continue`。向已有线程投递时，按原职责核对宿主读回的线程、实例、准确登记型号与推理档。运行时短名要与原派单完整组合对账。策略登记的手动入口和升档组合可按原资格续用，普通偏好不改绑。用户本次点名按[明确指定](task-routing.md#明确指定与自动选型)处理，保留真实绑定和硬限制。全局或项目禁止、缺资格、身份冲突或无精确组合时停止受影响调用，不以新派绕过。

委派评议、审查和复核默认新开。用户明确要求续用原评议者或审查者时，先按[会话方法](../../skills/work-charter-t3/references/t3-sessions.md#独立线程和子任务)核对父线程、交付状态与宿主能力。解析器只核对申报值，无法认证线程关系或实际参与史。

- 原竞争作者修订自己的方案或用户指定原评议者续评，用 `proposals --current codex --project-id PROJECT --cross --mode continue --thread THREAD --harness INSTANCE --model MODEL --effort EFFORT`。一次只核对原席位，获准使用 Opus 时仍须加 `--allow-opus`，不重排其他席位，不新增独立判断。
- 正式 R 复核用上例的 `review --mode continue`，补齐原审查档次和竞争条件。逐一列出参与者，重核独立性和已获授权的复核范围。

<a id="settings"></a>
## 分层设置与整批预览

在同一项目或全局范围，`preferences.py` 带 `--until` 只换临时偏好，`--clear-temporary` 只清临时，`--base-only` 只改长期（可搭配项目 `inherit` 或全局 `default` 清长期）。三项互斥。未指定时写长期并清临时。到期读时重算，`layers` 显示各层，空长期层表示无可恢复记录，`after_expiry` 按同一快照预测。明确日期而无时刻的「到周日」到本地周一零时，回执写明日期及时区。限制另按[资源规则](resource-routing.md)取交集。

多项目同批使用仓外 JSON 数组。每项明确 `project_id`，只有授权全局才用 `null`。同批每个范围的一项偏好或同一池规则只写一次。

```json
[{"project_id":"A","mode":"chatgpt","until":"2099-01-01T00:00:00+08:00"},
 {"project_id":"B","mode":"inherit","base_only":true},
 {"project_id":"B","pool":"go","state":"reserved","roles":["review"]}]
```

用 `python -B routing/strategy.py settings --file PATH` 预览原值、生效范围及到期恢复。核实授权后原命令加 `--expect HASH`。写锁内复查预览、期限、实例和额外组合资格，过期或冲突整批不写，重新预览有差异时按授权处理。核对 `readback`，通知和实际交接另行报告。单项目只查本项目，维护侧全局总览用 `audit` 按真实 ID 关联项目清单和继承者。

**旧库与回退**。读操作兼容旧表且不建库。切换前核查既有策略、观测及旧调用方，保留设置回执。`strategy.py migrate` 只预览，加 `--expect HASH` 或首次获准设置时在同一事务升级两表。过期行失效，旧限时行没有长期值可推断。新版的范围字段和列数使旧端读写明确失败，先切换调用者。保留兼容端，若必须退回且没有同键双层，核实 `strategy.py restore-layout` 预览后加 `--expect HASH` 无损交回。双层重叠时拒绝降级，不用旧库覆盖票号、尝试、预占或结算。

## 有限机会与高代价重试

先核实用户决定、授权管理者、实际验收目标和业务入口。`attempts.py` 专用于高代价、收费、不可逆或有硬性外部次数上限的真实运行，防止超时重发。已有可靠业务记录时直接使用项目自己的记录。普通本地写码、自验与 R 审查不强制建电子账。按项目记录核对有效失败，另核 R 裁定首行的累计退回次数，两者分计。

下列可选工具只管理**本机已登记的单个验收条件**。它看不到未接入的业务请求、模型内部重试、其他机器或项目自有配额。它不证明用户已授权。

### 接手与只读诊断

```sh
python -B routing/attempts.py list --project-id PROJECT
python -B routing/attempts.py status --project-id PROJECT --condition KEY
python -B routing/resolve.py evidence --current codex --project-id PROJECT --cross --condition KEY --diagnose
```

先对照业务回执与在途任务。项目列表里的 `scope=recorded_attempts_only` 表示仅覆盖本账本。`ledger_present` 只表示存在事件表，空列表或 `recorded=false` 均不能证明没有提交。改名、换人和压缩后用同一个稳定的 KEY。可选的 `--goal` 是首次登记的非敏感短名。工具不能判断不同名称是否代表同一目标。

带 `--condition` 的普通选型在该目标暂停或有未结票号时拒绝。已获准的只读调查显式加 `--diagnose`，仅限 `evidence`、`research`、`summary`、`analysis`、`review`。结果自带明细和 `diagnostic_only=true`。查询保留暂停和未决提示，仍检查资格、费用、审查独立性及绑定，不接受按量预占。向接收者明确传达只读范围。程序不能限制模型实际可执行的工具。此选项不放行修复、提交或重试，无关工作的派发不受影响。

### 登记与结算

以下示例中，用户初次只批一次正式机会。将大写占位符换成真实项目、稳定条件、唯一票号与不含秘密的证据引用。授权管理者在执行前用 `grant --allow N` 登记有限余额。未指定有限次数时省去该命令，仍遵守实际授权和全部停止条件。不要为同一次分配换号重记。

```sh
python -B routing/attempts.py grant --project-id PROJECT --condition KEY --ticket DECISION --evidence APPROVAL --allow 1
python -B routing/resolve.py implementation --current codex --project-id PROJECT --cross --condition KEY --details
python -B routing/attempts.py begin --project-id PROJECT --condition KEY --ticket REQUEST --evidence BASIS --goal "ACCEPTANCE"
```

在实际发出请求前用 `begin` 预占一步，同一条件同时只允许一个未决票号。只有登记成功才可执行这一步，结果不明先查原票。分配、暂停和恢复使用项目内互不重复的决定票号。多个条件共享外部上限时，沿项目自己的计量或由唯一管理者串行放行，不能给各个条件分别复制整笔余额。只看到内层调用的执行器负责限制实际消耗，无法控制时拆成单步。

等待超时或效果未知时保留原票。可用 `unsettled` 对同票登记一次观测。观察不增加连败、释放占用或返还次数。迟到的终态仍结算原票。交接时可从本机列表核对授权引用 `decision_ref`、人工暂停依据 `pause_ref`、在途依据 `pending_ref` 和未决观测 `unsettled_ref`。这些引用不进入派发明细。以下两条演示先超时、后来确认失败。

```sh
python -B routing/attempts.py unsettled --project-id PROJECT --condition KEY --ticket REQUEST --evidence OBSERVATION
python -B routing/attempts.py failed --project-id PROJECT --condition KEY --ticket REQUEST --evidence RESULT --effect final
```

| 查实的结果 | 结算方式 | 对次数的影响 |
|---|---|---|
| 真实通过 | `passed --effect final` | 计入实耗，只清连败和本轮失败数 |
| 有效失败 | `failed --effect final` | 计入实耗和连败 |
| 核实没有发生业务尝试 | `cancelled --effect not-submitted` | 仅退回该次预占，单列取消次数 |

三个终态都需要匹配的 `--effect` 和原始证据引用。声明由调用方核实，工具不验证回执真伪。仅收到受理、超时或退出码时，不得猜测终态。`registrations` 统计登记，`total` 只统计已核实的提交。

### 暂停与恢复

高代价、收费、不可逆或有硬性外部次数上限的真实运行仍在 `begin` 预占，不登记隔离的本地开发调试。项目记录里的有界恢复窗口同样按正式候选与受限运行计次，不把[限额内的本地笔误或接线自调](../../skills/work-charter-t3/references/retrospect.md#本地自调边界)逐次扣作恢复机会。

`pause` 可在三次前暂停，使用独立决定票号和依据。暂停不撤销在途动作，收齐结果也不解除人工暂停。第二败后检验共同前提，原因未明、机会稀缺或代价显著时更早停止。三败后按[停线复盘](../../skills/work-charter-t3/references/retrospect.md#stop-report)办理。获准只读排查或比较时不执行 `resume`，不消耗恢复次数。仅在收到明确恢复执行的决定且已核清未决效果后，以新决定票号 `resume`。

```sh
python -B routing/attempts.py pause --project-id PROJECT --condition KEY --ticket STOP --evidence STOP_REF
python -B routing/attempts.py resume --project-id PROJECT --condition KEY --ticket NEW_DECISION --evidence NEW_APPROVAL --allow 1
```

- `streak` 保留自上次真实通过以来的连续失败，累计 `failures` 不清零。连续第三败暂停，此后同一承诺未通过前，每次有效失败都重新暂停，即使仍有余额也须另获恢复决定。带该条件的普通选型和新 `begin` 均受此限制。
- `window_failures` 记录本轮有效失败数。三败及以后获准恢复，只清本轮失败数，保留连败。第三败前提前暂停或普通中断不会重开计数。取消只退回预占，未决继续占用。真实通过才清连败和本轮失败数。
- `remaining` 是已扣除预占的有限余额。已有余额时，更窄的放行次数记录在 `resume_remaining`，取两者较小值。达到任一上限即停。空值表示该项没有登记数字限制。通过验收不会补回消耗。
- 明确恢复执行但未指定次数时省略 `--allow`，原有上限和停止条件仍有效。有限总额用尽须核实新增授权并明确传入次数。例如初次批准五次，连续失败三次后暂停，尚余两次。获准继续后第四次仍失败，暂停并保留最后一次。
- 保留原决定与交接记录。账本只保存引用。用户批准、外部可用次数、失败机制是否已改变仍由责任人核实。

### 与旧工具交接

旧记录可只读查询。旧未决票号按原值精确结算，保留首尾空格。新票号不含首尾空格。旧版 `resume` 未记录可用次数，`legacy_unverified=true` 时先核清原授权与其后消耗，结清未决票号，核实准许继续的实际剩余次数后才用新决定票号和 `resume --allow N` 恢复。不得把旧历史补成三次新授权。

从 v1 迁移时，首次成功写入在同一事务升级本机尝试事件表，拒绝 v1 写入。三败后每次再败即停沿用 v2 事件格式，按原顺序重放，不改历史票号或消耗。旧 v2 程序仍能读写该表，却可能在第四败后继续放行。切换时一并核实所有读写和派发入口使用新版，按原票核销在途结果。回退程序时停止受影响的执行，保留最新账本，使用符合停线要求的程序核对后再恢复。不要以旧库覆盖后续消耗。
