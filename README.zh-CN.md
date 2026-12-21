# Eddiez Multi-Harness Kit

[English](README.md) · **简体中文**　｜　[选择性采用与适配](docs/architecture/single-vs-suite.md) · [安装与回退](docs/getting-started/README.md) · [九个 Skill](#九个-skill) · [角色与模型](references/shared/task-routing.md) · [版本与下载](release/README.md)

**Eddiez Multi-Harness Kit** 是我在几个长期软件项目里共用的一套 AI 辅助开发工具。我主要用 T3 Code 协调 Codex、Antigravity、Claude Code、OpenCode 和 DeepSeek Harness（DSH），同时维护独立运行的 Codex 和 Antigravity。

同一个项目里，谁负责集成、按什么标准验收，几个月都可能不变。下一项工作用哪个模型、开多高的推理档位，则要看具体任务和当时的订阅余量。

比如，我可以让一个项目本周的新任务优先使用 Gemini。已经写了一半的模块仍由原作者完成，负责复审的人也不变。到了约定时间，项目恢复原来的选型偏好。这些调整都在一处完成。

## 整体架构

这套工具首先服务于我自己的开发工作。我把经常一起使用、调整频率却不同的三部分分开维护。

- **Work Charter** 约定谁负责设计、实施、集成和验收，以及换人时如何交接。
- **路由策略** 根据任务、实例能力和资源限制，选出可用的 Harness、模型和推理档位。
- **分发工具** 从同一份源码组装各端的指令和 Skill，保留每个实例的安装和回退记录。

项目、工作树、线程管理和跨端派发由 T3 Code 提供。

```mermaid
flowchart TD
    A["项目目标与交付约定"] --> B["Work Charter · 分工、授权与验收"]
    B --> D["T3 Code · 建立线程、委派与续派"]
    C["角色策略 · 实例资格 · 额度"] --> D
    D --> E["各 Harness · 实施与独立审查"]
    E --> F["按实际使用路径验收"]
    F -->|按需| G["项目重评与工作复盘"]
    G -->|项目内的取舍| A
    G -->|审查确认后| H["共享指令与 Skill"]
    H -->|生成与校验| I["按实例组装、分发与回退"]
    I --> E
```

如果团队已有模型网关，可以保留自己的调度服务，借鉴这里的分工和审查方法。同时使用几套编码工具时，也可以只采用配置分发与回退脚本。各部分的依赖和适配建议见[选择性采用与适配](docs/architecture/single-vs-suite.md)。

## 核心能力与设计取舍

### 1. 多 Agent 分工与交付责任

**Direct** 由一位交付负责人 D 完成调查、实施、自验和修复。即使只有一位负责人，也可以把能独立完成的调查交给其他 Agent。

**Team** 适合多条工作线需要并行推进、统一集成的项目。统筹者 O 确定交付范围、接口和验收条件，执行者 D 分别完成实施、自验与修复。同一处代码、配置或共享数据在同一时刻只由一方负责写入。

做综合能源测算软件时，我们发现单项目净现值复算正确，方案比较图上的累计现金流却提前转正。逐期对照现金流量表才发现，比较页漏掉了建设投资。

排查这类问题时，一位 Agent 可以检查净现值的计算过程，另一位核对比较页读了哪些字段，还可以请第三位查当初约定建设期口径的记录。只要各方有权读取相应资料，也具备所需工具，这些调查就可以同时做。负责人拿到结论和证据位置，再回查影响判断的原文。

开发时也可以把“比较页依赖财务模块”说得更具体。画曲线需要先确定每期的起止时间、现金流的正负号，以及建设投资记在哪一期。接口稳定后，前端就能用样例数据开发。后端调整分期时，要把变化告诉正在做比较页的人。

验收时仍要用真实项目核对整条曲线。**分工可以按模块拆，验收要沿用户实际使用的路径走。**

[Work Charter T3](docs/skills/work-charter-t3/README.zh-CN.md) · [独立版 Work Charter](docs/skills/work-charter/README.zh-CN.md) · [日常工作流](docs/workflows/README.md)

### 2. 跨模型方案比较与独立审查

查清一次错误，可以把材料分给几个人读。决定是否要改造整个计算模块时，我会请不同家族的模型根据**同一组事实和约束**，各自判断问题出在哪一层、值得改到什么程度。

安装 Work Charter T3 后，可以直接在项目对话里提出三种请求。具体能请到哪些模型，取决于当前授权和可用额度。

| 请求 | 参与方式 |
|---|---|
| 方案竞争 | 通常比较两个家族的方案。主持人符合选型要求，且在看到其他意见前已经独立出案，就只需另请一家。 |
| 三方方案竞争 | 已有一份方案，按它的实际主导家族另请两家评议。 |
| 独立方案竞争 | 主持人只组织和综合，默认请三个家族各开新会话，独立判断。 |

第三种既可以让三方从头设计，也可以说「独立方案竞争，三家评现稿」。评现稿时，各方读同一版本。重新设计时，保留用户已确认的要求，把旧稿和其他人的判断留到首轮之后。即使几方意见一致，也要查它们有没有共用一个未经验证的假设。

改完方案，我会说「让刚才那两位分别再看一遍，上次的反例还成立吗？」如果我怀疑问题根本不在计算模块，我会另开新会话，先不给改造方案，只提供现金流量表、比较图和约定的计算口径，请各方查清两边从哪一期开始对不上。

**正式审查**另看实际参与记录。参与设计、融合或实施的人不能审自己的成果。审查者都合格、额度压力相当时，代码审查优先考虑发现缺陷的能力，方案和界面体验则优先请与作者不同家族的模型审。

例如，替换一份政策文件后，原来的适用性确认还能不能保留？在测算软件里，替换文件要撤销对应条款的确认。改变项目地区或交易主体则要重核全部依据。两种操作都能让原结论失效，影响范围却不同。只测文件替换，很容易漏掉后一种情况。

[方案比较与审查的设计依据](docs/decisions/t3-coordination-and-routing.md) · [独立比较方法](skills/project-reassessment/references/independent-comparison.md)

### 3. 按角色选择模型、推理档位和订阅

按[公开策略](routing/policy.toml)，点名 Astra 做局部实施、后端开发和复杂分析，默认推理档位分别是 Medium、High 和 XHigh。用户只说「让 AS 做后端」，路由就能按后端职责补齐入口和档位。明确指定的条件无法同时满足时，会列出限制原因。

模型在哪个 Harness 里运行也很重要。不同实例能看到的项目指令、能用的工具和验证过的任务类型可能不同。OpenCode、Claude Code 和 DSH 接入同一份 OpenCode Go 订阅时，**三个入口共用额度，各自验证能力**。

| 想调整的内容 | 对后续工作的影响 |
|---|---|
| [某个角色通常先用哪个模型](references/shared/routing-operations.md) | 在本机预览并启用新的候选顺序。接入统一路由的项目在下次派发前读取，无需重新发布套件。 |
| [某个项目本周优先使用哪份订阅](references/shared/routing-operations.md#settings) | 只调整有合格替代项的普通新任务。临时偏好到期后，按届时有效的项目或全局设置重新计算。 |
| [哪些任务能使用预留额度](references/shared/resource-routing.md) | 所有生效中的限制必须同时满足。例如，某池只留给审查时，临时把它标为紧张也不会让开发任务取得使用资格。 |
| [正在进行的任务是否换人](skills/work-charter-t3/references/team-handoff.md#额度调整与-d-接管) | 默认由原负责人收尾。需要提前换人时，先确认现有改动和未决请求，交权后由接任者负责该范围的返修。 |

### 4. 长期项目的接续与团队换代

更新了协作规则，当前团队仍然适合继续做，可以在原会话里说「**刷新规则**」。负责人核对已安装的版本，补读影响下一步的变化，保留当前分工和进度。

决定换一支团队时，在 T3 统筹会话中说「**工作转交**」。新 O 在独立线程里先做只读核查，确认工作树、运行状态、未决请求和已用次数。原 O 明确交接范围并停止相应写入，新 O 确认接任后再组织后续工作。只想换统筹者，可以直接说「只换 O」。

**规则依据的核查从选接任者之前就开始。** 如果旧项目模板预先指定了某个 Harness，路由程序可能每次都正常返回，却从未比较过其他合格候选。即使旧表同时出现在项目指南、任务模板和交接记录里，也要回查它来自用户决定、数据限制还是历史默认值。

项目方案也需要持续维护。路线调整后，直接修订受影响的章节，检查工作包之间的依赖和相关接口约定。旧方案为什么被放弃，保留在决策记录里。接手者应当能从现行方案看出项目准备做什么、做到哪一步、接下来可以开展哪些工作。

[换代请求示例](docs/skills/work-charter-t3/README.zh-CN.md#发起换代) · [项目知识与文档](docs/skills/manage-project-docs/README.zh-CN.md)

### 5. 路线重评、有限重试与复盘

继续投入之前，需要分别判断技术路线是否有效、下一次尝试是否有依据。即使每次修改都解决了一个真实问题，只要最终交付仍无改善，负责人就要重新检查共同前提和工作优先级。全面重评时，在授权与资源允许的范围内，默认由两个家族的旗舰模型独立比较方案。

同一验收条件连续两次有效失败，先检验共同假设。连续第三次失败，暂停相关修复、重试与派发，主动复盘，带着证据和备选路线请用户决定。关键失败原因不可见、下一步代价很高或正式机会稀缺时，应更早停下来。

如果用户只同意“再试一次”，恢复时就只放行一次。

假如这次请求超时，接手的人得先查原请求的结果。服务端可能已经处理成功，只是回执还没送到。接入[尝试账本](references/shared/routing-operations.md)的执行入口会保留这次占用，换人、换线程都不会多出一次机会。脚本内部还有自动重试的，执行器也要限制实际调用次数。

重要阶段完成后做轻量回顾。出现异常消耗、用户介入纠偏或方向偏移时，正式复盘同时追查工程原因和当时的决策依据。程序能防止的错误优先在程序里解决。项目特有的判断回到设计和验证记录。确实值得跨项目复用的改进，经过必要审查和用户确认后再写入共享规则。

[项目与工作线重评](docs/skills/project-reassessment/README.zh-CN.md) · [工作复盘与规则改进](docs/skills/retrospective-and-rules/README.zh-CN.md) · [尝试账本](routing/attempts.py)

### 6. 七种宿主配置的分发、验证与回退

[组装工具](skill_sources.py)按[实例档案](profiles/hosts.toml)选择共享指令、宿主适配、Charter 和完整的 Skill 目录。自有包、可选的仓外私有资料与[第三方依赖](external/README.md)分别管理。各端保留自己的原生配置入口。

[分发工具](publish_skills.py)先预览差异，取得写入锁后重新计算计划，发现现场已变就中止。旧副本的归属、摘要、禁用状态和按实例恢复的记录都需要保留。飞书 Skill 改名时，单看新清单会漏掉旧目录，还可能让原先禁用的包重新启用。这也是[迁移表](profiles/common.toml)和[分发回归测试](test_distribution.py)要覆盖的情况。

有一次，T3 下的 Antigravity 启动新会话时，磁盘上的指令文件有 29,566 字节，模型实际只看到了前 23,959 字节。要求派发前查询路由的那一段，恰好在被截掉的部分。

现在，套件会在受管指令的首尾标出实例名称。会话看到了开头却没看到对应的结尾，或宿主明确提示截断时，Agent 会先从该实例的配置目录补读指令。

验证时要分清哪些内容在启动时就已可见，哪些是后来补读的。上下文压缩后能否恢复、实际派发时有没有查询路由，还得分别核对。

[系统架构](docs/architecture/README.md) · [Harness 配置、分发与诊断](docs/skills/harness-ops/README.zh-CN.md) · [Windows 工作台](workbench/README.md)

## 核对项目的实际选型

在仓库根目录用 Python 3.12 运行。以下以 T3 Codex 为发起端，将 `PROJECT` 换为真实项目 ID。已获准跨端派发时才保留 `--cross`。

```sh
python -B -X utf8 routing/resolve.py matrix
python -B -X utf8 routing/resolve.py status --current codex --project-id PROJECT --cross
python -B -X utf8 routing/resolve.py backend --current codex --project-id PROJECT --cross --model AS --effort xhigh --details
```

- `matrix` 列出公开策略的默认组合。
- `status` 在同一份配置快照上列出 13 类普通任务的首选，以及项目偏好、来源、期限、预计恢复值和限制。它回答的是按当前条件再派一项任务会选谁。
- 第三条查询明确指定 Astra XHigh 做后端时的结果。用 `query_constraints` 核对传入条件，用 `baseline_diff` 查看这次点名改变了哪些候选。

三条命令只查询本机配置，不启动模型，也不向供应商查询余额。已在运行的任务由宿主记录确认。解析器无法拦截绕过它的调用，[尝试账本](references/shared/routing-operations.md)也只保护已接入的提交点。

## 九个 Skill

[GitHub Releases](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) 提供整套 ZIP 和七个独立发行包。各包按内容变化独立更新，版本号可以与套件不同。

| 中文指南 | 主要用途 | 发行方式 |
|---|---|---|
| [Work Charter T3](docs/skills/work-charter-t3/README.zh-CN.md) | 在 T3 组织跨端协作、独立审查与团队接续 | 独立包或套件 |
| [Work Charter](docs/skills/work-charter/README.zh-CN.md) | 在独立 Codex 中安排工作、核对授权和验收 | 独立包或套件 |
| [项目知识与文档](docs/skills/manage-project-docs/README.zh-CN.md) | 维护现行方案，追踪依赖变更，保留决策依据、验证记录和交接信息 | 独立包或套件 |
| [项目与工作线重评](docs/skills/project-reassessment/README.zh-CN.md) | 复核架构假设、比较路线与后续投入 | 独立包或套件 |
| [工作复盘与规则改进](docs/skills/retrospective-and-rules/README.zh-CN.md) | 复盘工程故障和决策过程，修订长期规则 | 独立包或套件 |
| [飞书机器人消息与互动](docs/skills/feishu-bot-messaging/README.zh-CN.md) | 处理机器人消息、附件和回调，核对送达结果 | 独立包或套件 |
| [PowerShell 执行与排错](docs/skills/use-powershell-safely/README.zh-CN.md) | 排查 Windows 命令、编码、进程与 WSL 交互 | 独立包或套件 |
| [Harness 配置、分发与诊断](docs/skills/harness-ops/README.zh-CN.md) | 诊断多端加载、压缩恢复、换名迁移和回退 | 随套件 |
| [GPT-6.2 Sol 执行提示](docs/skills/gpt-6-2-sol-guidance/README.zh-CN.md) | 针对指定型号的执行提示 | 随套件 |

想把其中一部分用到自己的项目里，先看[选择性采用与适配](docs/architecture/single-vs-suite.md)。单装时取对应发行包，或从核验过的提交中取出完整的 `skills/<name>/` 目录并保留许可文件。整套部署见[安装与回退指南](docs/getting-started/README.md)。

[版本记录](release/README.md) · [案例](docs/case-studies/README.md) · [评估方法](docs/evaluations/README.md) · [借鉴与致谢](ACKNOWLEDGEMENTS.md) · [来源](PROVENANCE.md) · [MIT 许可](LICENSE)
