# 任务与模型选择

在本仓根目录运行下文命令，先从实例入口确定仓库位置。Codex、Antigravity 的普通子任务与 Charter 共用[选型配置](../../routing/policy.toml)。其他 Harness 沿用获准的配置。用户指定和禁止项、已绑定角色、在途工作、冻结组合和已选合同策略优先。既有委派沿原分工继续，独立实例保持本端配置。冲突只暂停依赖该选择的动作。

## T3 额度偏好

用户在项目内表达额度偏好时，Team 由 O、Direct 由交付负责人直接更新并回读。偏好只分**全局 T3 和具体项目**。只有明确说全局 T3 或所有项目才写全局。只说哪边额度紧张、请优先另一边，默认写当前项目。指定某次的模型或禁止使用某一池是该工作的要求，不写偏好。不要根据 API 价格、Token 或历史任务数推算订阅余量。

1. 用 T3 的当前项目上下文确认 `projectId`，例如不传项目过滤的 `t3_thread_list(limit=1)` 返回的顶层字段，或本线程 `t3_thread_read` 的 `thread.projectId`。不要取列表首条线程、项目名、路径、线程 ID 或工作树作键。跨项目时核实目标项目及授权。身份未知不写项目、不扩大为全局。换 O、接续、压缩、不同工作树和跨端均按同一项目 ID 重读。
2. 用 `python -B -X utf8 routing/preferences.py` 加下表参数。将 `<ID>` 换成实际值。操作后回报范围、实际偏好 `effective`、来源 `source` 和生效时点。明确截止时间可加 `--until 2027-01-01T08:00:00+08:00`，按用户要求替换为带时区的未来时刻。项目设置过期后跟随届时全局，全局设置过期后按默认表。清除项目覆盖或全局恢复默认不能指定截止时间。未约定截止则保留到改口。
3. 本机两端共用 `%LOCALAPPDATA%/MultiHarnessWorkbench/t3-routing.sqlite3`。每次仅更新所指范围，不能将全局值写进项目。查询和派单只读。读写失败要报告，不能宣称设置已生效或凭旧缓存派单。

| 用户意图 | 参数 |
|---|---|
| 全局 T3 优先 ChatGPT / 优先 Gemini / 恢复默认 | `--global --set chatgpt` / `gemini` / `default`，只替换最后一个值 |
| Gemini 额度紧张，优先 ChatGPT | `--project-id <ID> --set chatgpt` |
| 本项目优先 Gemini | `--project-id <ID> --set gemini` |
| 项目跟随全局、取消覆盖或只说恢复默认 | `--project-id <ID> --set inherit`，清除项目选择 |
| 本项目固定按默认表分配 | `--project-id <ID> --set default`，忽略全局偏好 |
| 查询全局或项目 | `--global` 或 `--project-id <ID>`，不带 `--set` |

## 新派发

只对已获准委派、数据和费用允许的工作使用跨端候选。先核对授权、指定端、工具和实际能力。每次在 T3 新派普通任务前，按主要交付物取下表任务键，运行：

```text
python -B -X utf8 routing/resolve.py <任务键> --current <派发端> --project-id <ID> --cross --details
```

- `--current` 是实际派发端 `codex` 或 `antigravity`。只允许本端时去掉 `--cross`，用户限定端时加 `--harness` 和实例名。明确禁用某一池时加 `--exclude-pool chatgpt` 或 `--exclude-pool gemini`。明确点名的完整组合直接遵从，不能靠调整偏好把指定模型换掉。
- 每次从表内首选重新计算。项目明确选择优先，其次为全局，均无设置时按默认表。只有“可对调”的行按偏好交换整组，重复设置不会再次翻转。只把 `target` 的完整组合交给派发工具，跨端清除不适用的父线程参数。核实受理与实际运行组合。不能把父线程推理档或 Persistent 当作子任务设置。
- `alternatives` 只是获准范围内的备选。保留项须另有明确选择才换用。主选不可用、额度耗尽、宿主要求用户改选时说明缺口，不自行换端、账号、付费通道或降档。已启动任务重试先核对终态和写入，沿原协议接续。偏好不改变作者、自验、异组审查和交接责任。两池都紧时减少重复调查，保留关键判断、双案和必需的 R。

<!-- routing:begin -->
| 任务 | T3 默认首选 | 跨池备选 | 额度偏好 |
|---|---|---|---|
| `evidence` 代码阅读、文件盘点、历史取证 | codex / gpt-6.1-terra / max | antigravity / gemini-4-hydrogen / high | 可对调 |
| `research` 公开检索、明确事实核对 | antigravity / gemini-4-hydrogen / high | codex / gpt-6.1-terra / max | 可对调 |
| `summary` 复杂材料、研究总结、历史交接 | codex / gpt-6.1-terra / max | antigravity / gemini-4-neon / high | 保留 |
| `ui_operation` 界面操作、结果核验 | antigravity / gemini-4-hydrogen / high | codex / gpt-6.1-terra / max | 可对调 |
| `ui_design` 界面设计、布局与交互方案 | antigravity / gemini-4-neon / high | codex / gpt-6.3-astra / xhigh | 保留 |
| `implementation` 局部修改、简单修复及随附测试 | codex / gpt-6.3-astra / medium | antigravity / gemini-4-neon / high | 可对调 |
| `testing` 独立补测试、回归与边界验证 | antigravity / gemini-4-neon / high | codex / gpt-6.3-astra / medium | 可对调 |
| `batch` 批量、相互独立的常规实施 | antigravity / gemini-4-neon / high | codex / gpt-6.3-astra / medium | 可对调 |
| `delivery` 跨模块实施、复杂修复、完整交付 | antigravity / gemini-4-neon / high | codex / gpt-6.3-astra / high | 可对调 |
| `stateful` 状态继承、持久化、兼容性敏感修复 | codex / gpt-6.3-astra / high | antigravity / gemini-4-neon / high | 保留 |
| `analysis` 专项分析、复杂根因、架构与技术决策 | codex / gpt-6.3-astra / xhigh | antigravity / gemini-4-neon / high | 保留 |
| `coordination` 新 O 的日常统筹、监督与纠偏 | antigravity / gemini-4-neon / high | codex / gpt-6.3-astra / high | 可对调 |
| `complex_coordination` 新 O 持续承担复杂技术决策 | codex / gpt-6.3-astra / xhigh | antigravity / gemini-4-neon / high | 保留 |

复杂摘要同池备选为 codex / gpt-6.3-astra / medium。用户明确要求批量机械摘录提速时可选 codex / gpt-6.1-terra / xhigh。

| 独立实例的本端任务 | Codex | Antigravity |
|---|---|---|
| `evidence` | gpt-6.3-astra / medium | gemini-4-hydrogen / high |
| `ui_operation` | gpt-6.3-astra / medium | gemini-4-hydrogen / high |
| `implementation` | gpt-6.3-astra / high | gemini-4-neon / high |
| `analysis` | gpt-6.3-astra / xhigh | gemini-4-neon / high |
| `ui_design` | gpt-6.3-astra / xhigh | gemini-4-neon / high |
| `coordination` | gpt-6.3-astra / xhigh | gemini-4-neon / high |
| `review` | gpt-6.3-astra / xhigh | gemini-4-neon / high |

T3 常规独立审查：Codex 端默认 codex / gpt-6.3-astra / high（复杂或核心架构审查加 `--complex` 用 codex / gpt-6.3-astra / xhigh，深度融合竞争方案用 codex / gpt-6.3-astra / xhigh），Antigravity 端用 antigravity / gemini-4-neon / high。高价值且复杂的竞争方案专用 antigravity / claude-opus-5-5 / high。

T3 独立方案候选（不随额度对调）为 codex / gpt-6.3-astra / xhigh 与 antigravity / gemini-4-neon / xhigh。
<!-- routing:end -->

## 如何分工

- 明确事实按资料来源选 `evidence` 或 `research`，对应 `evidence_reader` 和 `web_researcher`。明确目标的界面操作用 `ui_operation`，对应 `ui_operator`。这些是职责名。Desktop 的三个原生配置沿用本端表。独立小任务按收益委派，负责人核对影响结论的原文和已获准的外部操作。
- 多份材料有不同版本或需区分决策与建议时选 `summary`。保留分母、样本范围、条件、时间及决定状态。仅 Terra 不可用且 ChatGPT 仍充足，可明确选同池 Astra Medium。Neon 摘要尚未做同题对照，跨池须单独选择。不能让 Hydrogen 的摘录代替复杂摘要。
- 重大技术取舍或复杂根因先按 `analysis`。方案明确后，实施先识别继承、持久化与兼容风险，再分跨模块、批量或局部。涉及配置时按影响核对连续修改、保存值、生效值、来源、临时重合解除后的后备、新任务解析与旧任务保留。D 按主要交付选一次，原 D 负责测试、修复及复核回应。独立补测试才选 `testing`。
- 操作前核实目标、允许的动作和能力。界面布局或交互方案用 `ui_design`。新 O 或进入长期实施阶段的日常 O 通常按 `coordination`（结合项目整体额度结构评估），持续承担高难度决策才用 `complex_coordination`。运行中的已有 O 未经用户确认保持原选型，偶发难题可另派 `analysis` 或双旗舰竞争；但为新项目、新工作约定或下一阶段设计团队配置时，不得把当前 O 的 Harness、模型或推理档位预设为固定前提，应一并评估是否换用日常 O 交接。O 保留集成与纠偏责任。
- 非正式检查只核事实时沿取证配置。要求审查意见按相应端的 review 组合，不代替正式 R。正常交付回传结果、验证、差额和证据位置，阻塞或重大分歧及时说明。

## 方案竞争

Team O 或 Direct 负责人在权限、数据与费用许可内组织只读比较。全面重评默认双旗舰。重大路线仍存疑、首败原因未明且下一步稀缺或昂贵、修订后同一目标再败且旧解释不足、局部持续成功却与整体交付脱节时，默认在追加投入前比较。便宜的确定性验证可先做。明确偏差可直接改，已知瞬态故障按获准策略处理。已有有效同题独立判断可复用。不得以普通取证、局部实施或 R 通过代替独立比较。

以本页工具表的 `proposals` 解析专用候选（当前负责人使用旗舰型号时须传入实际推理档位 `--leader-effort`，其他型号可选），不按额度偏好对调。仅当前负责人本身已运行在对应旗舰型号与旗舰推理档位（XHigh）时才自出一案、只另派异组；处于常规推理档位（如 Neon High、Astra High）或其他型号的负责人，在获准后分别征集双旗舰两案，不以常规档位顶替旗舰。按实际模型家族和可用能力核对，子任务不继承 Persistent。用户的单方限制优先，缺少一方时说明缺口，不暗降档；用户要求双案齐备时暂停依赖结论。

先确定统一验收标准，给各方相同目标、约束、反例和可披露证据，先不提供前任方案的辩护。要求独立回答真正障碍、继续或放弃的理由、最小对照和推翻判断的证据。原因不明时比较诊断策略，禁止以诊断名义消耗最后一次机会。两案相似时可再分别考察最小迁移成本与从零恢复能力。取舍时核实实质分歧，可全部不采纳。记录主导家族和依据。比较不能代替授权或 R；即使双方同意，也先验证共同前提再扩展。

## 独立审查

是否需要 R 沿适用 Charter 和用户约定判定。竞争与审查分别判断。独立实例获准本端审查时用本端审查配置和独立会话，包括独立 Codex 的 `codex review`。复用合适的已绑定 R，遵守冻结组合和指定路线。

T3 正式审查按待审对象分配。用实际型号认定 GPT、Gemini、Claude 家族，同端也能异组。按最终采用的核心路线、关键假设、接口和实质整合判断主导方。采纳他人起草的核心方案按其实际贡献归属，单纯取证、提供反例或最后整理不决定归属。方案、实现和集成分别判断。任何参与候选设计、编写或融合的线程都不能担任该项独立 R。

- **优先的限量例外**。已开展方案竞争，且被审方案同时高价值、复杂时，使用上表的 Opus 独立审查。高价值看选错会否造成显著业务损失或高昂返工，复杂看是否存在相互制约的重大技术取舍。记录依据，核实可用额度及已授权的投入。常规审查、普通竞争、单纯耗时长或仅仅调用重评 Skill 均不自动使用 Opus。若 Claude 已主导该成果或所需额度、权限、独立性无法满足，交用户决定，不自动改派。
- **常规选择**。GPT 主导用 Gemini（`Neon High`），Gemini 或 Claude 主导用 GPT（T3 普通审查默认 `Astra High`，复杂或核心架构审查加 `--complex` 用 `Astra XHigh`）。竞争后的单一方案确实深度融合、无法区分主导方时，用独立 `Astra XHigh`，允许与部分作者同家族。缺少作者信息不代表深度融合，先补证据。
- **多项成果**。可拆分时按各自作者分别送审，适用条件相同的工作复用合适的 R。多位 R 共用集成版本和接口证据，集成项的 R 覆盖整体影响，其他 R 核查各自范围及尚未覆盖的依赖。Team 的 O 明确分工并收齐裁定。其他未归组、无合规路线或约定冲突的情况交用户决定。

GPT 主导时，如 Antigravity 无可用审查路线，可提请用户指定独立 OpenCode Gemini 4 Neon High，核实当次授权、型号、档位和能力，不能假定有独立额度。其他普通 R 缺失时仅考虑获准的同规格独立路线，无法满足时等待或交用户决定。

## 工具

从仓库根运行 `python -B -X utf8 routing/resolve.py` 加以下参数。工具只解析，不启动模型或判断用户授权、实际作者和线程独立性。T3 普通派单须传项目 ID。仅用 `--cross` 而无项目 ID 只能查全局选型，二者都省略时使用原本端映射。

| 用途 | 参数示例 |
|---|---|
| 普通派单 | `delivery --current codex --project-id <ID> --cross --details`。省略 `--details` 仅返回首选组合 |
| 明确指定 Terra | 取证、摘要、操作加 `--terra`。用户明确要求快速机械摘录时给 `evidence` 加 `--terra-xhigh` |
| 列出尚需征集的候选 | `proposals --current codex --leader-model gpt-6.3-astra --leader-effort xhigh --cross`，传负责人实际型号与推理档位；日常 O 处于 `high` 等非旗舰档位时返回完整双旗舰候选 |
| T3 常规 R | `review --current codex --author gemini --cross`（普通审查默认 `Astra High`，复杂或核心架构审查加 `--complex` 用 `Astra XHigh`）。作者用 `gpt`、`gemini`、`claude` 或对应型号。旧式 `codex`、`antigravity` 仅兼容原 GPT、Gemini 两组的普通审查 |
| 竞争方案的 R | `review --current codex --author mixed --competition --cross`。有主导方时用实际家族替换 `mixed`。同时高价值且复杂时加 `--high-value --complex` |
| 独立实例获准的本端审查 | `review --current codex --standalone` 或对应的 Antigravity 命令。T3 不用此选项 |

配置变更后用 `python -B -X utf8 routing/resolve.py matrix` 更新本页表格，运行 `python -B -m unittest discover -s routing`。
