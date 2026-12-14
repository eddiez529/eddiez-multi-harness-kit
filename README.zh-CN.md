# Multi-Harness

[English](README.md) · **简体中文**　｜　[安装与回退](docs/getting-started/README.md) · [九个 Skill](#九个-skill) · [角色与模型](references/shared/task-routing.md) · [版本](release/README.md)

**一套用 T3 Code 协调 Codex 和 Antigravity 的工作方法。** 它帮你决定一个任务交给谁、用什么证据验收、什么时候应该停下来，以及换个会话后从哪里继续。

如果你只想解决其中一个问题，可以单独使用对应的 Skill。想看整套方法如何运转，可以从下面这份报告开始。

## 一份报告，三种完成状态

> 每个工作日开盘前，自动生成报告，把正文和原始附件发给指定的读者。

第一天，Agent 手工补了一份报告。样稿可以拿来讨论内容，定时流程仍然需要验证。

第二天，程序按时生成了报告，发送接口也返回了消息号。读者看到了卡片，却没收到附件。此时最值得查的是附件消息和收件记录。重写报告既浪费时间，也可能让读者收到两份。

第三天，正常排程读取了当日数据，报告通过检查，收件人看到了正文，也能打开与原件一致的附件。把这条路径和证据记下来，下一位接手的人就知道该复测什么。

这个例子贯穿[日常开发流程](docs/workflows/README.md)。你可以用它检查自己的项目，也可以换成一笔订单、一次构建或一次数据更新。

## 谁负责，谁来做

简单任务走 **Direct**。一名交付负责人从排查做到验收。多条工作线需要协调时用 **Team**。统筹者 O 安排优先级和集成，执行者 D 负责实施、自验和修复。两种模式都可以按风险引入独立审查者 R。

```mermaid
flowchart TB
    goal["目标与验收条件"] --> owner["Direct 负责人或 Team 的 O"]
    owner --> policy["按任务选择 Harness、模型和推理档位"]
    policy --> codex["Codex"]
    policy --> agy["Antigravity"]
    codex --> check["沿正常入口验证结果"]
    agy --> check
    check -->|需要独立审查| review["未参与设计或实施的 R"]
    check -->|自验足够| finish["交付与接续记录"]
    review -->|通过| finish
    check -->|结果仍不成立| stop["核对失败原因、方向与剩余机会"]
    stop -->|有证据且仍获准| owner
    stop -->|需要取舍| user["暂停相关工作，交用户决定"]
```

T3 让统筹者可以把不同任务交给不同 Harness。选型工具只给出候选组合。实际派发、授权和运行结果由宿主及负责人核对。

- **先分清任务。** 摘录一份材料、判断多份材料能否支持同一个结论、决定是否重构，出错的后果不同。它们可以使用不同的模型和推理档位。
- **按项目调节用量。** 例如“这个项目优先用 Gemini”。只有允许互换的新任务改变优先顺序。已有绑定、方案竞争和独立审查继续沿用各自的约定。
- **把分歧留到实施前。** 重大取舍尚未解决时，先让不同家族的模型独立给出方案，再用能区分两种判断的事实验证。参与方案的人不能兼任该成果的独立审查者。

[设计取舍](docs/decisions/t3-coordination-and-routing.md)解释为什么这样分工。[选型表](references/shared/task-routing.md)列出当前模型、档位和后备组合。你可以按自己的工具和额度修改[策略](routing/policy.toml)。

## 什么时候停下来

同一验收条件连续三次有效尝试失败，暂停相关修复、重试和派单。一次外层调用里发生的多次实际业务尝试也要计入。第二次失败后先检查两次方案共用的前提。关键拒绝条件看不见，先补观测。只剩最后一次正式机会时，优先找不消耗它的验证方法。

大阶段完成后，负责人回顾返工与遗漏。遇到失控重试、方向偏移或需要用户救回，主动复盘工程原因和当时的决定。下次接续时，带上仍有效的授权、消耗、在途动作和未完成的验收。

这些约定需要执行入口配合。若脚本内部能无限重试，还要在脚本或调度层设置可观测、可执行的限制。可用[场景验例](evals/multi-harness/README.md)检查 Agent 如何判断。

## 先试一次

在仓库根目录用 Python 3.12 运行下面两条只读命令。第一条列出角色和模型，第二条显示由 Astra 负责方案比较时还需要征集哪一方。它们不会启动模型或更改偏好。

```sh
python -B -X utf8 routing/resolve.py matrix
python -B -X utf8 routing/resolve.py proposals --current codex --leader-model gpt-6.3-astra --cross
```

**想用一个 Skill**，点击下表的名称，按指南安装完整的 `skills/<name>/` 目录。**想用整套预设**，按[安装与回退指南](docs/getting-started/README.md)预览目标实例的实际差异。公开仓可独立使用，本机配置和外部依赖按需接入。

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

各包均可单独取用。发行方式决定它是否拥有自己的版本标签。安装前请核对[版本记录](release/README.md)和 [GitHub Releases](https://github.com/eddiez529/multi-harness/releases)。主分支可能包含尚未发版的修改。

## 深入了解

[系统架构](docs/architecture/README.md) · [Windows 工作台](workbench/README.md) · [案例](docs/case-studies/README.md) · [评估方法](docs/evaluations/README.md) · [外部依赖](external/README.md) · [借鉴与致谢](ACKNOWLEDGEMENTS.md) · [来源](PROVENANCE.md) · [MIT 许可](LICENSE)
