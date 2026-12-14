# Eddiez Multi-Harness Kit

[English](README.md) · **简体中文**　｜　[安装与回退](docs/getting-started/README.md) · [九个 Skill](#九个-skill) · [角色与模型](references/shared/task-routing.md) · [版本](release/README.md)

这不是又一个 Multi-Harness Wrapper，而是一套运行在已有编排器（目前以 T3 Code 托管的 Codex / Antigravity 及独立实例为主）之上的**工程化工作流、Skill 集、路由策略与确定性分发套件**。

当 AI 辅助开发从单次代码生成进入跨月、多模块、多模型协作阶段，瓶颈往往不再是单次补全质量，而是五个系统问题：**职责与验收失真、局部优化导致的方向偏航、同类故障反复踩坑、多模型与多订阅池难以调度、以及多实例配置漂移与不可逆部署**。Eddiez Multi-Harness Kit 把这些问题收口为一套可复用、可验证、可持续自我迭代的实战体系。

## 整体架构与闭环

```mermaid
flowchart TB
    CP["控制面 · T3 Code / 独立 Harness"] --> GOV["编排与治理 · Direct / Team · 异构提案 · 跨家族 R"]
    GOV --> COR["纠偏与熔断 · 主动重评 · 双旗舰比较 · 三次失败暂停"]
    COR --> RET["分级复盘与自迭代 · 根因审计 · 文档/规则分流"]
    RET -->|已审规则更新| SRC["单一主源 · Shared / Charter / Profiles / Routing"]
    SRC --> DIST["统一分发与运维 · 预览-应用锁 · 改名保护 · 回执回滚"]
    DIST --> CP
    POL["策略路由 · routing/policy.toml · 项目级额度偏好"] -.->|解析模型与档位| CP
```

这套体系不是静态的 prompt 集合，而是一条闭合的工程回路：**执行与独立验收 → 偏航时主动纠偏 / 连续失败熔断 → 复盘根因并分流沉淀 → 经审查的规则更新回到主源 → 确定性分发到所有 Harness 实例**。

## 核心能力与设计取舍

### 1. 编排分工、异构提案与跨家族验收

将任务按复杂度分成两种运行形态：单线闭环改动走 **Direct**（单一交付负责人调查、实施、自验并交付）；多条并行工作线走 **Team**（统筹者 O 定义验收与集成，执行者 D 负责实现、测试与修复）。两种模式下均维护单一写入面与明确的交接边界，并用真实输入与约定入口做验收，不接受人工补件或代理指标替代通过。

关键设计在于把两类容易混淆的跨模型协作拆开：

- **决策前的异构提案比较**：面对重大架构取舍，给不同家族模型相同事实与约束，各自独立输出方案；若两边结论一致，先排查是否隐含了同一条未经验证的共同前提。比较本身不授予执行权，允许全盘不采纳。
- **稳定版本后的跨家族只读审查（R）**：参与设计、融合或实施的线程不得审查同一成果。在综合能源测算软件开发中，跨家族独立审查拦住了“替换政策文件后界面仍显示已核适用”的状态残留，并顺势拆出另一条隐式边界——**即使政策文件未变，项目地区或交易主体变更同样会让原结论失效**。代码改动记在 Git 里，协作与文档机制要留住的是这类判断前提。

[Work Charter T3](docs/skills/work-charter-t3/README.zh-CN.md) · [日常工作流](docs/workflows/README.md) · [项目知识与文档](docs/skills/manage-project-docs/README.zh-CN.md)

### 2. 主动纠偏与失败熔断

多 Agent 系统最昂贵的损耗，往往不是单次出错，而是在错误前提下持续产出“局部绿灯”。体系里设置了两道不同层级的刹车：

- **主动纠偏（Project Reassessment）**：当局部指标持续改善但端到端主路径仍停滞、核心假设存疑、反复返工、或下一步尝试稀缺且代价高昂时，暂停局部修补，重新评估方向、架构与继续投入的价值，并默认拉起异构双旗舰独立方案比较，在扩大投入前校验路线是否偏航。
- **刚性失败熔断**：同一验收条件第二次有效失败后，先排查两次尝试共用的隐含前提；连续三次有效失败直接暂停相关修复、重试与派单，带证据和选项交用户决定。一次外层调用内部发起的多次业务提交同样计入上限，且关键失败条件不可见时须先补观测，禁止盲目重提。

[项目与工作线重评](docs/skills/project-reassessment/README.zh-CN.md) · [场景验例](evals/multi-harness/README.md)

### 3. 分级复盘与体系自我迭代

只停留在“停下来”还不够，同类故障如果不回流进工程约束，换一个会话或项目还会重演。体系通过**分级复盘 + 归属分流**实现自我迭代：

- **按信号轻重分级**：重要阶段顺利完成后做轻复盘，检查返工、绕行与隐性假设，无实质发现则不写冗余报告；一旦出现异常损耗、方向偏移、人工救回或三次有效失败，自动触发正式复盘，同时审计**工程根因**与**当时的决策依据**。
- **按唯一主维护者分流**：运行时真相归代码与配置，设计取舍、否决路线与接续状态归项目文档，跨项目或跨 Harness 的通用约束沉淀为规则提案。
- **受控合入主源**：实质性的长期规则变动须经独立审查与用户确认后再写入主源，随后经统一分发链推送到各实例，形成完整的自我进化闭环，而非任由 Agent 静默改写自身约束。

[工作复盘与规则改进](docs/skills/retrospective-and-rules/README.zh-CN.md) · [项目知识与文档](docs/skills/manage-project-docs/README.zh-CN.md)

### 4. 跨实例统一分发、运行态诊断与可回滚运维

同时维护独立 Codex、T3 Codex、独立 Antigravity 与 T3 Antigravity 四个实例时，手工复制 `AGENTS.md` 或 Skill 目录必然带来漂移与残留。本套件把规则和 Skill 当作确定性发布件来管理：

- **单一主源组装**：[`skill_sources.py`](skill_sources.py) 按目标宿主组合共享指令、宿主片段与 T3 Charter 核心条款，使 T3 与独立实例各用其入口而互不污染。
- **三层来源隔离**：[`profiles/`](profiles) 分别管理公开自有包、可选本机私有层与[第三方外部依赖](external/README.md)，同名来源冲突先阻断再安装。
- **安全迁移与可回退应用**：[`publish_skills.py`](publish_skills.py) 支持[改名表](profiles/common.toml)、旧副本摘要比对、写入锁内重算计划（预览过期即停止）及按实例回执回滚，并配有 [Windows 工作台](workbench/README.md) 与[分发回归测试](test_distribution.py)。在将飞书 Skill 从 `feishu` 改名为 `feishu-bot-messaging` 的模拟升级中，早期发布器因只遍历新清单而遗漏了旧目录清理；随后补齐改名追踪与 Codex 禁用态检查，防止用户在旧路径禁用的包因换名被静默重新启用。
- **运行态五层核验**：区分“主源正确 / 原生清单发现 / 会话实际读取 / 压缩后恢复 / 行为验证”五层，避免把文件复制成功误判为约束生效。

[安装与回退](docs/getting-started/README.md) · [Harness 配置、分发与诊断](docs/skills/harness-ops/README.zh-CN.md) · [系统架构](docs/architecture/README.md)

### 5. 策略驱动的模型路由与额度调度

模型迭代频率远高于工作流协议。本套件把“谁对结果负责”留在工作约定里，把“该任务派给哪个 Harness、模型与推理档位”收口在 [`routing/policy.toml`](routing/policy.toml)，切换模型或调整档位无需逐一修改九份 Skill。

实际派发时传入 T3 的 `--project-id` 读取项目级额度偏好，且额度偏好**仅调整可互换新任务的优先级**；已有角色绑定、异构方案比较与跨家族独立审查仍严格遵循各自约束。

在仓库根目录用 Python 3.12 运行两条只读命令即可验证解析行为（不启动模型，不修改状态）：

```sh
python -B -X utf8 routing/resolve.py matrix
python -B -X utf8 routing/resolve.py delivery --current codex --cross --details
```

第二条从 Codex 视角解析一项跨模块交付任务：未指定 `--project-id` 时按全局偏好解析，默认策略返回 Antigravity 上的 Gemini 作为 `target`，并将 Codex 上的 GPT 列入 `alternatives`。策略表反映本机工作负载与订阅池结构，建议结合[评估方法](docs/evaluations/README.md)按自身项目实测调整。

[角色与模型选型](references/shared/task-routing.md) · [路由设计取舍](docs/decisions/t3-coordination-and-routing.md)

## 九个 Skill

上述能力拆分为九个模块化 Skill。可以按单包独立安装，也可以按实例档案整套部署：

| 使用指南 | 职责定位 | 发行方式 |
|---|---|---|
| [Work Charter T3](docs/skills/work-charter-t3/README.zh-CN.md) | T3 托管环境下的 Direct / Team 编排、独立审查与长程接续 | 可单独发版 |
| [Work Charter](docs/skills/work-charter/README.zh-CN.md) | 独立 Codex 下的单人交付与团队协作协议 | 可单独发版 |
| [项目知识与文档](docs/skills/manage-project-docs/README.zh-CN.md) | 维护唯一真相源、决策记录与跨会话接续入口 | 可单独发版 |
| [项目与工作线重评](docs/skills/project-reassessment/README.zh-CN.md) | 识别局部优化陷阱与路线偏航，组织前提检验与双旗舰重评 | 可单独发版 |
| [工作复盘与规则改进](docs/skills/retrospective-and-rules/README.zh-CN.md) | 分级工程/决策复盘，将根因分流沉淀至文档与长期规则 | 可单独发版 |
| [飞书机器人消息与互动](docs/skills/feishu-bot-messaging/README.zh-CN.md) | 消息与附件送达对账，排查菜单、卡片及回调边界 | 可单独发版 |
| [PowerShell 执行与排错](docs/skills/use-powershell-safely/README.zh-CN.md) | 处理 Windows PowerShell 引号、编码、进程退出与 WSL 边界 | 可单独发版 |
| [Harness 配置、分发与诊断](docs/skills/harness-ops/README.zh-CN.md) | 核对多实例加载、压缩恢复、换名迁移与回退验证 | 随套件 |
| [GPT-6.2 Sol 执行提示](docs/skills/gpt-6-2-sol-guidance/README.zh-CN.md) | 仅在实际运行型号为 GPT-6.2 Sol 时生效的运行时执行校准 | 随套件 |

**采用方式**：
- **按需单装**：进入对应指南，从 [GitHub Releases](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) 获取带包名的独立版本标签，或取已核验提交的完整 `skills/<name>/` 目录。
- **整套接入**：按[安装与回退指南](docs/getting-started/README.md)预览各实例差异后应用；发行策略与版本对照见[版本记录](release/README.md)（主分支可能包含尚未正式发版的改动）。

## 深入了解

[系统架构](docs/architecture/README.md) · [Windows 工作台](workbench/README.md) · [案例](docs/case-studies/README.md) · [评估方法](docs/evaluations/README.md) · [外部依赖](external/README.md) · [借鉴与致谢](ACKNOWLEDGEMENTS.md) · [来源](PROVENANCE.md) · [MIT 许可](LICENSE)
