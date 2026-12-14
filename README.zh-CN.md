# Multi-Harness

[English](README.md) · **简体中文**　｜　[安装与回退](docs/getting-started/README.md) · [九个 Skill](#九个-skill) · [角色与模型](references/shared/task-routing.md) · [版本](release/README.md)

我用 T3 Code 协调 Codex 和 Antigravity，一起开发和维护几个长期项目。这里放着我用的工作流、按任务选择模型的配置，以及把指令和 Skill 分发到各个实例的工具。

## 文件换了，怎么还显示“已核适用”？

我在开发一套综合能源测算软件。做电力市场试算时，使用者可以选一份政策文件，核对条款，确认它适用于当前项目。

一次独立审查发现，把文件从 V1 换成 V2，界面上还写着 **“已核适用”**。

在旧版里复现这个问题很容易。难的是，换了文件，到底该让用户重新核对多少东西？每改一处就清空整页，用户连没动过的条款都得重填。只盯着文件名也不行，同一份文件，项目换了地区，原来的判断还算数吗？

最后我们把两种情况分开了。

| 用户改了什么 | 软件怎么处理 |
|---|---|
| 某一条依据的文件、条款或日期 | 只撤销这一条的确认，填写内容保留，方便对照 |
| 项目地区或交易主体 | 所有依据都要重新核对，原文仍然保留 |

如果交接里只留一句“修复了替换文件后状态未更新的问题”，下一位接手的人多半会记得测 V1 换 V2。我更想留下的是第二行。**文件没变，结论也可能已经失效。**

这也是我反复调整 Agent 工作流的原因。代码有 Git 记录，判断背后的前提却很容易留在某个再也不会打开的会话里。

## 我怎么安排一次开发

小改动通常由一个 Agent 查完、改完、测完，这叫 **Direct**。几条线需要并行时才用 **Team**。统筹者 O 定义验收条件并负责集成，执行者 D 负责实现、自测和修复。两种模式下，遇到需要独立审查的改动，我都会把稳定版本交给没参与设计和实现的 R。

我把两种容易混淆的讨论分开了。

- **还没决定怎么做时**，给不同家族的模型同样的事实和约束，让它们先各自提方案。如果都同意，先找找两边有没有默认同一个未经验证的前提。
- **已经做出一个版本时**，让审查者找出什么操作能让它出错。前面那个“换地区、不换文件”的例子，就很适合留作回归测试。

反复失败也有代价。我的约定是，第二次失败后先查两次尝试共用的前提，同一验收条件连续三次有效失败就暂停，请用户决定。一个脚本启动一次，在内部提交了三次请求，三次都失败了，也得算三次。要让这个限制管用，执行重试的那一层就得能计数、记录原因并停下来。

[Work Charter T3](docs/skills/work-charter-t3/README.zh-CN.md) · [日常工作流](docs/workflows/README.md) · [复盘与规则改进](docs/skills/retrospective-and-rules/README.zh-CN.md)

## 一套规则怎么发到四个实例

给这个仓库做迁移时，我把飞书 Skill 从 `feishu` 改名为 `feishu-bot-messaging`。演练时我模拟了一台还装着旧版的机器。预览里只有“新增”，没有“移除”。旧发布器只遍历新配置，清单里删掉了 `feishu`，它也就再没去看过 `feishu/` 这个目录。

现在，[发布器](publish_skills.py)通过[改名表](profiles/common.toml)找到旧副本，再和上一次安装记录里的文件摘要逐一比对。如果旧副本被人改过，或新旧两份同时存在，发布就会停下来。对 Codex 还得多查一件事。用户在配置里禁用的是旧路径，改名会不会顺手把它又启用了？[这组回归测试](test_distribution.py)覆盖了这几个情况。

```mermaid
flowchart TB
    S["共享指令 + 宿主片段"] --> C["组装规则入口"]
    T["T3 Charter 核心条款"] -->|仅 T3| C
    C --> E["AGENTS.md / GEMINI.md"]
    P["实例档案 + Skill 来源"] --> D["比对安装记录和现有目录"]
    D --> V["CLI 和工作台共用预览"]
    V -->|CLI 应用| F["实例的 skills 目录"]
```

- **指令**由 [`skill_sources.py`](skill_sources.py) 组装。两个 T3 入口都从同一份 Charter 提取常驻条款。独立 Codex 用原版 Charter，独立 Antigravity 沿用自己的工作方式。
- **安装内容**由 [`profiles/`](profiles) 选择。自有包、可选的本机配置和[第三方依赖](external/README.md)分别管理。同名包有多个来源时，先解决冲突。
- **应用与恢复**按实例进行。[工作台](workbench/README.md)可以看现役差异，也可以在隔离副本里演练。CLI 在写入锁内重新计算计划，和预览不一致就停止。保留每次应用的回执，可以按实例恢复。

## 看看任务会派给谁

我经常换模型，不想每次都去改九份 Skill。谁对结果负责，写在工作约定里。给这次任务选哪个 Harness、模型和推理档位，放在 [`routing/policy.toml`](routing/policy.toml)。

在仓库根目录用 Python 3.12 跑这两条命令就能看到区别。它们只读配置，不会启动模型。

```sh
python -B -X utf8 routing/resolve.py matrix
python -B -X utf8 routing/resolve.py delivery --current codex --cross --details
```

第二条从 Codex 的角度查询一项跨模块开发任务。不指定项目时读全局偏好。按默认策略，`target` 是 Antigravity 上的 Gemini，`alternatives` 里有 Codex 上的 GPT。实际派发时还要传 T3 的 `--project-id`，让选型器读到该项目的额度偏好。

这张[选型表](references/shared/task-routing.md)反映的是我自己的任务和两个订阅池的使用情况。我建议拿你自己的任务[跑一轮对照](docs/evaluations/README.md)，再决定要不要沿用。只有允许互换的新任务才随额度偏好改变顺序。已有绑定、方案比较和独立审查各有自己的约定。

## 九个 Skill

| 使用指南 | 解决的问题 | 发行方式 |
|---|---|---|
| [Work Charter T3](docs/skills/work-charter-t3/README.zh-CN.md) | 在 T3 分配交付与审查职责，接续长程任务 | 可单独发版 |
| [Work Charter](docs/skills/work-charter/README.zh-CN.md) | 在独立 Codex 里选择单人交付或团队协作 | 可单独发版 |
| [项目知识与文档](docs/skills/manage-project-docs/README.zh-CN.md) | 让下个会话找得到决策依据、操作方法和未完成的验收 | 可单独发版 |
| [项目与工作线重评](docs/skills/project-reassessment/README.zh-CN.md) | 判断一条反复返工的路线还值不值得继续 | 可单独发版 |
| [工作复盘与规则改进](docs/skills/retrospective-and-rules/README.zh-CN.md) | 查清故障为何发生、为何没能更早停手 | 可单独发版 |
| [飞书机器人消息与互动](docs/skills/feishu-bot-messaging/README.zh-CN.md) | 核对消息和附件送达，排查菜单、卡片及回调 | 可单独发版 |
| [PowerShell 执行与排错](docs/skills/use-powershell-safely/README.zh-CN.md) | 处理引号、编码、进程退出与 WSL 边界 | 可单独发版 |
| [Harness 配置、分发与诊断](docs/skills/harness-ops/README.zh-CN.md) | 分清已安装、会话发现和实际生效，核对迁移和恢复 | 随套件 |
| [GPT-6.2 Sol 执行提示](docs/skills/gpt-6-2-sol-guidance/README.zh-CN.md) | 只在实际运行 GPT-6.2 Sol 时使用的补充提示 | 随套件 |

只用一个 Skill，按对应指南安装完整目录即可。整套使用时，先按[安装指南](docs/getting-started/README.md)预览每个实例的差异。独立发行的包有自己的版本标签，另两个随套件取用。请核对[版本记录](release/README.md)和 [GitHub Releases](https://github.com/eddiez529/multi-harness/releases)。主分支可能包含尚未发版的修改。

## 深入了解

[系统架构](docs/architecture/README.md) · [Windows 工作台](workbench/README.md) · [案例](docs/case-studies/README.md) · [评估方法](docs/evaluations/README.md) · [外部依赖](external/README.md) · [借鉴与致谢](ACKNOWLEDGEMENTS.md) · [来源](PROVENANCE.md) · [MIT 许可](LICENSE)
