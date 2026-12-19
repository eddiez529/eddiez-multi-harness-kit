# 任务与模型选择

在本仓根目录运行下文命令，先从实例入口确定仓库位置。T3 Codex、Antigravity、OpenCode、Claude Code 和 DSH 的普通子任务与 Charter 共用[选型配置](../../routing/policy.toml)。其他 Harness 沿用获准的配置。保留已核实且仍适用的用户指定和禁止项、实际绑定、在途工作、冻结组合和获批合同策略。既有委派沿原分工继续，独立实例保持本端配置。冲突只暂停依赖该选择的动作。

## 每次选择模型

首次建线前就核对影响人选的限制。先由真实交付物确定职责，再查特殊要求的来源、范围和现时效力。旧模板、同源副本或“必须使用”字样不能单独证明用户指定。不要据此限定 `--harness`、遗漏已获准的跨端选择、改用手动入口或换任务键。数据、工具、费用及真实权限边界继续生效，不能把未经核实的跨端选择视为已授权。

普通项目只查本项目。额外收窄候选时对照[选型差异](routing-operations.md#selection-evidence)，记录依据和范围。能核实为失效默认的按当前策略执行。真实强制要求之间无法协调时只停相关动作，向用户说明差异。已绑定的实例须按原角色核对续派，不能靠新派绕过。

先看[策略维护与接续](routing-operations.md)。新派使用 `--details`，新建顶层线程使用 `--mode launch`，原作者续派或复审传实际绑定并用 `--mode continue`。方案比较走专用入口。查当前策略版本及硬限制，按目标端支持的参数调用。模型表仅供查看公开默认值，已知绑定和实际资格以本机核验为准。

## T3 额度偏好

用户在项目内表达额度偏好时，Team 由 O、Direct 由交付负责人直接更新并回读。偏好只分**全局 T3 和具体项目**。只有明确说全局 T3 或所有项目才写全局。只说哪边额度紧张、请优先另一边，默认写当前项目。指定某次的模型或禁止使用某一池是该工作的要求，不写偏好。不要根据 API 价格、Token 或历史任务数推算订阅余量。

1. 用 T3 的当前项目上下文确认 `projectId`，例如不传项目过滤的 `t3_thread_list(limit=1)` 返回的顶层字段，或本线程 `t3_thread_read` 的 `thread.projectId`。不要取列表首条线程、项目名、路径、线程 ID 或工作树作键。跨项目时核实目标项目及授权。身份未知不写项目、不扩大为全局。换 O、接续、压缩、不同工作树和跨端均按同一项目 ID 重读。
2. 用 `python -B -X utf8 routing/preferences.py` 加下表参数。将 `<ID>` 换成实际值。操作后回报范围、实际偏好 `effective`、来源 `source` 和生效时点。明确截止时间可加 `--until 2027-01-01T08:00:00+08:00`，按用户要求替换为带时区的未来时刻。项目设置过期后跟随届时全局，全局设置过期后按默认表。清除项目覆盖或全局恢复默认不能指定截止时间。未约定截止则保留到改口。
3. 本机 T3 各端共用 `%LOCALAPPDATA%/MultiHarnessWorkbench/t3-routing.sqlite3`。每次仅更新所指范围，不能将全局值写进项目。查询和派单只读。读写失败要报告，不能宣称设置已生效或凭旧缓存派单。

| 用户意图 | 参数 |
|---|---|
| 全局 T3 优先 ChatGPT / 优先 Gemini / 优先 Go / 恢复默认 | `--global --set chatgpt` / `gemini` / `go` / `default`，只替换最后一个值 |
| 优先 ChatGPT | `--project-id <ID> --set chatgpt` |
| 本项目优先 Gemini | `--project-id <ID> --set gemini` |
| 项目跟随全局、取消覆盖或只说恢复默认 | `--project-id <ID> --set inherit`，清除项目选择 |
| 本项目固定按默认表分配 | `--project-id <ID> --set default`，忽略全局偏好 |
| 查询全局或项目 | `--global` 或 `--project-id <ID>`，不带 `--set` |

## 新派发

只对已获准委派、数据和费用允许的工作使用跨端候选。先核对授权、指定端、工具和实际能力。每次在 T3 新派普通任务前，按主要交付物取下表任务键，运行：

```text
python -B -X utf8 routing/resolve.py <任务键> --current <派发端> --project-id <ID> --cross --details
```

- T3 的普通任务、竞争、审查都要传真实项目 ID。每次新派重读状态。用 `--current` 标明实际派发实例，`--cross` 须已获准跨端。用 `--harness` 限定已核实的目标实例，`--exclude-pool` 排除本次禁用池（可重复，合并生效）。指定型号、既有绑定、权限、工具和数据范围在派前核对，不能满足时报告，不自行换账号或通道。无项目 ID 的本端查询仅用于独立实例。
- 仅限手动的入口必须得到明确指定后才传 `--harness`。已有绑定走续派检查，偏好、额度不足或其他候选不可用均不自动启用手动入口。
- 先排除不符合许可、独立性、工具、硬限制的路线，再让紧张池后移。普通偏好只重排合格候选。返回 `target` 是建议，不执行调用。按实际目录核实实例和参数，跨端清除无关继承项。不在途换人。额度调整不重置次数，不替代用户对付费和已有绑定的决定。
- 详见[本地额度和能力登记](resource-routing.md)。OpenCode、Claude Code 和 DSH 各自未验收的职责不可派发，表中顺序与本机可用结果不同的原因见 `--details` 的排除记录。

<!-- routing:begin -->
| T3 职责 | 按通常顺序列出候选 | 显式升级 | 仅限明确指定实例 |
|---|---|---|---|
| `evidence` 基础代码阅读、历史取证、文件盘点 | claudeAgent / opencode-go/deepseek-v4.1-flash / high → codex / gpt-6.1-terra / max | — | opencode / opencode-go/deepseek-v4.1-flash / high、dsh / ["opencode-go","opencode-go/glm-5.3"] / default |
| `research` 公开资料研究、事实核对 | claudeAgent / opencode-go/deepseek-v4.1-flash / high → codex / gpt-6.1-terra / max | — | opencode / opencode-go/deepseek-v4.1-flash / high |
| `summary` 复杂材料与历史交接 | codex / gpt-6.1-terra / max → codex / gpt-6.3-astra / medium | — | — |
| `ui_operation` 界面操作与核验 | codex / gpt-6.1-terra / max → claudeAgent / opencode-go/deepseek-v4.1-flash / high | — | opencode / opencode-go/deepseek-v4.1-flash / high |
| `ui_design` 界面设计 | antigravity / gemini-4-neon / high → codex / gpt-6.3-astra / xhigh | — | — |
| `implementation` 已定方案的局部实施（含可独立验收的批量工作）、前端及常规数据处理 | claudeAgent / opencode-go/deepseek-v4.1-flash / high → codex / gpt-6.3-astra / medium | — | opencode / opencode-go/deepseek-v4.1-flash / high |
| `testing` 独立补测、回归与简单修复 | claudeAgent / opencode-go/deepseek-v4.1-flash / high → codex / gpt-6.3-astra / medium | — | opencode / opencode-go/deepseek-v4.1-flash / high |
| `delivery` 已定方案的跨模块交付 | codex / gpt-6.3-astra / high | — | — |
| `stateful` 状态、持久化与兼容性 | codex / gpt-6.3-astra / high | codex / gpt-6.3-astra / xhigh | — |
| `backend` 后端模块 | codex / gpt-6.3-astra / high | codex / gpt-6.3-astra / xhigh | — |
| `analysis` 架构与复杂根因 | codex / gpt-6.3-astra / xhigh → antigravity / gemini-4-neon / xhigh | codex / gpt-6.3-astra / max | — |
| `coordination` 日常统筹 | antigravity / gemini-4-neon / high → codex / gpt-6.3-astra / high | — | — |
| `complex_coordination` 持续复杂技术决策 | codex / gpt-6.3-astra / xhigh → antigravity / gemini-4-neon / xhigh | — | — |

| 审查 | 通常顺序 |
|---|---|
| `ordinary` | codex / gpt-6.3-astra / high → antigravity / gemini-4-neon / high |
| `complex` | codex / gpt-6.3-astra / xhigh → antigravity / gemini-4-neon / xhigh |
| `critical` | codex / gpt-6.3-astra / max → antigravity / claude-opus-5-5 / high |
| `mixed` | codex / gpt-6.3-astra / xhigh |
| `special` | antigravity / claude-opus-5-5 / high |

独立方案候选为 codex / gpt-6.3-astra / max 与 antigravity / gemini-4-neon / xhigh。

| 独立实例本端任务 | Codex | Antigravity |
|---|---|---|
| `evidence` | gpt-6.3-astra / medium | gemini-4-hydrogen / high |
| `ui_operation` | gpt-6.3-astra / medium | gemini-4-hydrogen / high |
| `implementation` | gpt-6.3-astra / high | gemini-4-neon / high |
| `analysis` | gpt-6.3-astra / xhigh | gemini-4-neon / high |
| `ui_design` | gpt-6.3-astra / xhigh | gemini-4-neon / high |
| `coordination` | gpt-6.3-astra / xhigh | gemini-4-neon / high |
| `review` | gpt-6.3-astra / xhigh | gemini-4-neon / high |
<!-- routing:end -->

## 如何分工

- 明确事实按资料来源选 `evidence` 或 `research`，对应 `evidence_reader` 和 `web_researcher`。明确目标的界面操作用 `ui_operation`，对应 `ui_operator`。这些是职责名。Desktop 的三个原生配置沿用本端表。独立小任务按收益委派，负责人核对影响结论的原文和已获准的外部操作。
- 只允许读取指定文件时，列出准确路径和可用工具。例如，让接收方直接读取列出的文件，引用原文位置，缺证据时报告缺口，避免全仓搜索。限定线程取证时传准确的目标 ID 和读取上限，核对返回 ID，不用父线程或项目 ID 推定自身身份。需要技术隔离时先核实宿主的实际可读范围。
- 公开研究只发送可公开的检索词，关键术语和数字回查原文。界面操作按授权限定页签和控件。例如核对日期时，直接读取日期控件的值和选中状态，避免遍历表单或读取无关隐藏字段。
- 多份材料有不同版本或需区分决策与建议时选 `summary`。保留分母、样本范围、条件、时间及决定状态。仅 Terra 不可用且 ChatGPT 仍充足，可明确选同池 Astra Medium。
- 重大技术取舍或复杂根因先按 `analysis`。方案明确后，先识别继承、持久化与兼容风险 `stateful`，再识别后端模块 `backend`。需要跨模块联动验收的交付用 `delivery`，拆成多个步骤仍按跨模块交付选型。只有能独立验收的常规局部实施才用 `implementation`。显式提高 `analysis`、`stateful`、`backend` 档位用 `--upgrade`，同池升级不解决额度不足。涉及配置时按影响核对连续修改、保存值、生效值、来源、临时重合解除后的后备、新任务解析与旧任务保留。
- 批量工作按每项实际职责选型。例如按同一规范分别修改多个可独立验收的页面，每项都用 `implementation`。Team 由 O 决定如何拆分、并行和集成，Direct 由交付负责人安排。原 D 负责自验、修复及复核回应，独立补测才另选 `testing`。T3 旧派单名 `batch` 按 `implementation` 解析，[旧能力和额度记录](resource-routing.md#登记已通过验证的路线)不自动扩权。
- 操作前核实目标、允许的动作和能力。界面布局或交互方案用 `ui_design`。新 O 或进入长期实施阶段的日常 O 通常按 `coordination`（结合项目整体额度结构评估），持续承担高难度决策才用 `complex_coordination`。运行中的已有 O 未经用户确认保持原选型，偶发难题可另派 `analysis` 或双旗舰竞争；但为新项目、新工作约定或下一阶段设计团队配置时，不得把当前 O 的 Harness、模型或推理档位预设为固定前提，应一并评估是否换用日常 O 交接。O 保留集成与纠偏责任。
- 非正式检查只核事实时沿取证配置。要求审查意见按相应端的 review 组合，不代替正式 R。正常交付回传结果、验证、差额和证据位置，阻塞或重大分歧及时说明。

## 方案竞争

Team O 或 Direct 负责人在权限、数据与费用许可内组织只读比较。全面重评默认双旗舰。重大路线仍存疑、首败原因未明且下一步稀缺或昂贵、修订后同一目标再败且旧解释不足、局部持续成功却与整体交付脱节时，默认在追加投入前比较。便宜的确定性验证可先做。明确偏差可直接改，已知瞬态故障按获准策略处理。已有有效同题独立判断可复用。不得以普通取证、局部实施或 R 通过代替独立比较。

以本页工具表的 `proposals` 解析专用候选（当前负责人使用旗舰型号时须传入实际推理档位 `--leader-effort`，其他型号可选），不按额度偏好对调。仅当前负责人本身已运行在对应旗舰型号与合格推理档位（按当前策略的 `leader_qualifications` 核对，Persistent 不自动抵算）时才自出一案、只另派异组；处于常规推理档位（如 Neon High、Astra High）或其他型号的负责人，在获准后分别征集双旗舰两案，不以常规档位顶替旗舰。按实际模型家族和可用能力核对，子任务不继承 Persistent。用户的单方限制优先，缺少一方时说明缺口，不暗降档；用户要求双案齐备时暂停依赖结论。

先确定统一验收标准，给各方相同目标、约束、反例和可披露证据，先不提供前任方案的辩护。要求独立回答真正障碍、继续或放弃的理由、最小对照和推翻判断的证据。原因不明时比较诊断策略，禁止以诊断名义消耗最后一次机会。两案相似时可再分别考察最小迁移成本与从零恢复能力。取舍时核实实质分歧，可全部不采纳。记录主导家族和依据。比较不能代替授权或 R；即使双方同意，也先验证共同前提再扩展。

## 独立审查

是否需要 R 沿适用 Charter 和用户约定判定。竞争与审查分别判断。独立实例获准本端审查时用本端审查配置和独立会话，包括独立 Codex 的 `codex review`。复用合适的已绑定 R，遵守冻结组合和指定路线。

T3 正式审查按待审对象分配。用实际型号认定 GPT、Gemini、Claude 家族，同端也能异组。按最终采用的核心路线、关键假设、接口和实质整合判断主导方。采纳他人起草的核心方案按其实际贡献归属，单纯取证、提供反例或最后整理不决定归属。方案、实现和集成分别判断。任何参与候选设计、编写或融合的线程都不能担任该项独立 R。

- **优先的限量例外**。已开展方案竞争，且被审方案同时高价值、复杂时，使用 `special` 指定的独立审查组合。高价值看选错会否造成显著业务损失或高昂返工，复杂看是否存在相互制约的重大技术取舍。记录依据，核实可用额度及已授权的投入。常规审查、普通竞争、单纯耗时长或仅仅调用重评 Skill 均不自动使用 Opus。若 Claude 已主导该成果或所需额度、权限、独立性无法满足，交用户决定，不自动改派。
- **常规选择**。普通与复杂 R 按各自档次选择，额度压力相同时优先异组。同族可以不同线程独立审查。显式异组要求加 `--different-family`。特别重大风险用 `--critical`，仅获准时加 `--allow-opus` 允许限量备选。上述专审优先。确实深度融合且难分主导的竞争用 mixed，缺作者证据先补齐。配置冲突或无合规路线时交用户决定。
- 送审方对照设计、实现和融合的一手记录，R 接审第一步独立核对自身参与情况，涉入时拒审。工具只比对申报的身份。指定 `--reviewer` 时用可重复的 `--participant` 列出全部候选设计、编写、融合线程。未提供身份的查询只能选型，不能证明独立。既有合规绑定优先，核对其对应计量池、项目硬限制和权限，无法使用先报告，不以普通候选排序改绑。
- **多项成果**。可拆分时按各自作者分别送审，适用条件相同的工作复用合适的 R。多位 R 共用集成版本和接口证据，集成项的 R 覆盖整体影响，其他 R 核查各自范围及尚未覆盖的依赖。Team 的 O 明确分工并收齐裁定。其他未归组、无合规路线或约定冲突的情况交用户决定。

## 工具

从仓库根运行 `python -B -X utf8 routing/resolve.py` 加以下参数。工具不启动模型。T3 均须传项目 ID。确认实际授权和参与历史后再派单。

| 用途 | 参数示例 |
|---|---|
| 普通派单 | `delivery --current codex --project-id <ID> --cross --details`。省略 `--details` 仅返回首选组合 |
| 明确指定 Terra | 取证、摘要、操作加 `--terra`。用户明确要求快速机械摘录时给 `evidence` 加 `--terra-xhigh` |
| 列出尚需征集的候选 | `proposals --project-id <ID> --current codex --leader-model gpt-6.3-astra --leader-effort xhigh --cross`，示例中的 Astra XHigh 仍需征集两案。实际调用传负责人真实型号与档位，只有符合本方资格时才只征集另一方 |
| T3 常规 R | `review --project-id <ID> --current codex --author gemini --cross`（复杂或核心架构审查加 `--complex`）。作者用 `gpt`、`gemini`、`claude`、`deepseek` 或已登记的完整型号。旧式 `codex`、`antigravity` 仅兼容原 GPT、Gemini 两组的普通审查 |
| 竞争方案的 R | `review --project-id <ID> --current codex --author mixed --competition --cross`。有主导方时用实际家族替换 `mixed`。同时高价值且复杂时加 `--high-value --complex` |
| 独立实例获准的本端审查 | `review --current codex --standalone` 或对应的 Antigravity 命令。T3 不用此选项 |

公开默认配置变更后运行 `python -B scripts/sync_layers.py` 更新派生文件，运行 `python -B -m unittest discover -s routing`。
