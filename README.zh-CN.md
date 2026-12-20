# Eddiez Multi-Harness Kit

[English](README.md) · **简体中文**　｜　[选择性采用与适配](docs/architecture/single-vs-suite.md) · [安装与回退](docs/getting-started/README.md) · [九个 Skill](#九个-skill) · [角色与模型](references/shared/task-routing.md) · [版本与下载](release/README.md)

**Eddiez Multi-Harness Kit** 是我在几个长期软件项目中持续使用和改进的一套 AI 辅助开发工具。这里有多 Agent 分工、交接和独立审查的约定，按任务和订阅额度选择模型的路由策略，以及跨 Harness 分发、验证和回退配置的脚本。

我主要用 T3 Code 协调 Codex、Antigravity、Claude Code、OpenCode 和 DeepSeek Harness（DSH），同时维护独立运行的 Codex 和 Antigravity。

这些做法可以分开用。如果你的团队已经有模型网关，可以保留自己的调度服务，只借鉴这里的分工和审查方法。

一套交付和审查约定可以沿用几个月，适合某个角色的模型、推理档位和可用额度却可能调整多次。如果把这些选择都写进每个项目的指令，调整一次就要修改多处，还很难保证长期运行的会话读到的是同一版本。

## 整体架构

因此，项目协作、模型选型和宿主配置分别维护。**Work Charter** 约定谁负责交付和验收。**路由策略**根据任务、实例能力与资源限制选择执行组合。**分发工具**从同一份源码组装各端的指令和 Skill。项目、工作树、线程管理及跨端派发沿用 T3 Code 的能力。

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

调整角色的候选顺序后，接入统一路由的项目会在下次派发前查询新策略。修改一条跨项目的审查规则，则要检查生成后的独立包、各端入口和会话实际行为。这两类改动可以分别验证，调整本机排序无需重新发布套件。

## 核心能力与设计取舍

### 1. 多 Agent 分工与交付责任

**Direct** 适合一位负责人可以完成的工作。负责人可以委派局部调查或测试，保留对完整结果的责任。**Team** 适合多条工作线需要并行推进、统一集成的项目。统筹者 O 确定交付范围、接口和验收条件，执行者 D 分别完成实施、自验与修复。同一处代码、配置或共享数据在同一时刻只由一方负责写入。

任务可以按模块拆，验收要沿用户实际使用的路径走。自动化功能要从正常输入和触发入口跑到最终消费方。各模块单测通过、人工补出一份正确结果，都不足以证明整个工作流可用。

[Work Charter T3](docs/skills/work-charter-t3/README.zh-CN.md) · [独立版 Work Charter](docs/skills/work-charter/README.zh-CN.md) · [日常工作流](docs/workflows/README.md)

### 2. 跨模型方案比较与独立审查

这两项工作需要的独立性不同。

**比较方案时**，不同模型家族拿到相同的目标、证据、约束和验收标准，先各自判断，再讨论有实质影响的分歧。两案结论一致时，最值得查的是双方是否依赖了同一个未经验证的前提。负责人可以先做一项小规模验证，也可以放弃两案。

**审查成果时**，独立审查者 R 检查稳定版本和受影响的调用方。送审者和 R 分别核对实际参与记录。起草、融合或实施过被审方案的线程不能担任它的正式 R。普通审查允许同家族的独立线程，能力和额度相近时优先跨家族。已有绑定和专项审查要求继续有效。

对综合能源测算软件做独立审查时，我们发现替换政策文件后，系统仍保留原来的适用性确认。进一步核查发现，确认结果还依赖于项目本身。**换一份文件只影响该条依据，项目地区或交易主体发生变化则需要重核全部依据。** 仅测试文件替换，很容易漏掉后一种情况。

[方案比较与审查的设计依据](docs/decisions/t3-coordination-and-routing.md) · [独立比较方法](skills/project-reassessment/references/independent-comparison.md)

### 3. 按角色选择模型、推理档位和订阅

同一个 Harness 可以接入不同模型，同一个模型也可能通过多个入口使用。路由分别记录角色、实例、模型、推理档位和计量池。两个入口共用一份订阅时，共用额度记录。一个模型在某端完成过只读取证，也不能据此推断它适合在另一端做跨模块实施。

| 变更 | 维护位置 | 对已有工作的影响 |
|---|---|---|
| 调整公开角色及默认候选 | [公开策略](routing/policy.toml) | 随套件提供，项目无需抄录选型表 |
| 长期调整本机候选顺序 | [本机策略版本](references/shared/routing-operations.md) | 预览后启用，可回退，接入查询的项目在下次派发时读取 |
| 某个订阅暂时紧张、用尽或需要预留 | [资源限制与偏好](references/shared/resource-routing.md) | 普通偏好只重排可替换的新任务。全局和项目硬限制同时生效，续派也要检查 |
| 继续原作者的修复或原 R 的复审 | [续派核对](references/shared/routing-operations.md) | 核对实际绑定和当前资格，不能借续派另选一个身份 |

因此，统筹者使用的模型不会限定整支团队的选型。每次新派、建线和续派都按真实项目查询。普通偏好不能放宽数据权限、费用限制或独立审查要求。

### 4. 长期项目的接续与团队换代

在 T3 中，用户可以用一次委托发起[完整团队换代](skills/work-charter-t3/references/team-handoff.md)。新 O 先在独立线程只读核对工作树、运行现场、未决请求和已用次数。原 O 根据核验结果明确交接范围并停止相应写入，新 O 确认接任后再组织后续工作。原来仍需收尾的子任务、复审和外部请求逐项保留责任人。

**规则依据的核查从选接任者之前就开始。** 如果旧项目模板预先指定了某个 Harness，路由程序可能每次都正常返回，却从未比较过其他合格候选。即使旧表同时出现在项目指南、任务模板和交接记录里，也要回查它来自用户决定、数据限制还是历史默认值。

[换代请求示例](docs/skills/work-charter-t3/README.zh-CN.md#发起换代) · [项目知识与文档](docs/skills/manage-project-docs/README.zh-CN.md)

### 5. 路线重评、有限重试与复盘

继续投入之前，需要分别判断技术路线是否有效、下一次尝试是否有依据。即使每次修改都解决了一个真实问题，只要最终交付仍无改善，负责人就要重新检查共同前提和工作优先级。全面重评时，在授权与资源允许的范围内，默认由两个家族的旗舰模型独立比较方案。

同一验收条件连续两次有效失败，先检验共同假设。连续第三次失败，暂停相关修复、重试与派发，主动复盘，带着证据和备选路线请用户决定。关键失败原因不可见、下一步代价很高或正式机会稀缺时，应更早停下来。脚本内部和并行任务的实际重试合并计算。

重要阶段完成后做轻量回顾。出现异常消耗、用户介入纠偏或方向偏移时，正式复盘同时追查工程原因和当时的决策依据。程序能防止的错误优先在程序里解决。项目特有的判断回到设计和验证记录。确实值得跨项目复用的改进，经过必要审查和用户确认后再写入共享规则。

[项目与工作线重评](docs/skills/project-reassessment/README.zh-CN.md) · [工作复盘与规则改进](docs/skills/retrospective-and-rules/README.zh-CN.md) · [尝试账本](routing/attempts.py)

### 6. 七种宿主配置的分发、验证与回退

[组装工具](skill_sources.py)按[实例档案](profiles/hosts.toml)选择共享指令、宿主适配、Charter 和完整的 Skill 目录。自有包、可选的仓外私有资料与[第三方依赖](external/README.md)分别管理。各端保留自己的原生配置入口。

[分发工具](publish_skills.py)先预览差异，取得写入锁后重新计算计划，发现现场已变就中止。旧副本的归属、摘要、禁用状态和按实例恢复的记录都需要保留。飞书 Skill 改名时，单看新清单会漏掉旧目录，还可能让原先禁用的包重新启用。这也是[迁移表](profiles/common.toml)和[分发回归测试](test_distribution.py)要覆盖的情况。

发布后分别验证源文件、宿主发现、会话实际读取、上下文压缩后的恢复和真实任务行为。文件摘要相同只能证明内容一致。

[系统架构](docs/architecture/README.md) · [Harness 配置、分发与诊断](docs/skills/harness-ops/README.zh-CN.md) · [Windows 工作台](workbench/README.md)

## 核对项目的实际选型

在仓库根目录用 Python 3.12 运行。第一条列出公开默认值。第二条以 T3 Codex 为例，查询一个已定方案的跨模块交付任务的实际候选。将 `PROJECT` 换为真实的项目 ID，只有已获准跨端派发时才保留 `--cross`。

```sh
python -B -X utf8 routing/resolve.py matrix
python -B -X utf8 routing/resolve.py delivery --current codex --cross --project-id PROJECT --details
```

两条命令只读，不开启线程或调用模型。查看 `query_constraints` 可以核对带入了哪些限制，`baseline_diff` 显示同等许可范围内首选和后备的变化。解析器不能核实授权原文，也无法拦截绕过入口的派发。[尝试账本](references/shared/routing-operations.md)只对已接入的执行点提供程序保护。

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
