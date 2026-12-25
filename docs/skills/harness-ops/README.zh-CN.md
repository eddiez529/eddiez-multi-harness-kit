# Harness 配置、分发与诊断

[English](README.md) · **简体中文**　｜　[Skill 正文](../../../skills/harness-ops/SKILL.md) · [版本与安装](../../../release/README.md)

**Harness 配置、分发与诊断**用于比较多个 Agent 运行环境的指令、Skill、MCP 和工具配置，定位加载差异，验证升级、迁移与回退。

同一台机器上的独立 Codex 和 T3 Codex 可以使用不同的配置根、入口文件和 Skill 目录。独立端可能保留旧版安装。核对 T3 实例时，检查实际加载的 `work-charter-t3` 和对应版本。

## 从源文件到实际行为

| 证据 | 核对方法 |
|---|---|
| 主源版本 | 对照提交、文件摘要和目标实例的分发清单，确认应该安装什么。 |
| 宿主发现 | 从目标实例启动新会话，查看原生清单。仓库里能打开文件，只能证明源文件存在。 |
| 会话实际读取 | 触发对应任务，核对读到的正文、引用和真实路径，留意同名包及上级目录的配置。 |
| 上下文恢复 | 在压缩或阶段交接前后，检查同一项约束是否仍可读取并正确沿用。 |
| 执行结果 | 选一个能区分新旧行为的输入，核对实际调用、派发或停止记录。 |

保存了工具设置，列表却没变，先查哪个进程、哪个会话加载了它。需要重启并已获准时，保留待测配置到重启后再核对。既看目标工具有没有变化，也看其他工具和相关客户端还能不能用。整张列表都空了，不能证明只停用了指定工具。

比如，选型程序已经更新，多数项目也开始使用新模型，仍有一个项目总是选回原来的入口。除了检查安装版本，还要看这次查询有没有预先指定 Harness。[选型明细](../../../references/shared/routing-operations.md#selection-evidence)可以显示候选变化。该限制是否有有效的项目依据，需要结合实际约定判断。

```text
$harness-ops
请只读比较独立 Codex 与 T3 Codex。分别核对配置根、原生清单和当前会话读取的 Charter。
遇到差异时，先说明按实例档案是否应当不同，再定位异常来源。不要直接覆盖目录。
```

## 五个 T3 档案与两个冻结档案

[宿主清单](../../../profiles/hosts.toml)覆盖独立 Codex、独立 Antigravity 和 T3 下的 Codex、Antigravity、OpenCode、Claude Code、DSH。T3 OpenCode、Claude Code 和 DSH 默认使用公开包。启用[共享清单](../../getting-started/README.md#shared-selection)后，核对所选手册已列入计划、未选择的第三方缓存没有随之安装。单装本 Skill 时，按实际环境核对，不依赖上述清单。

[Windows 工作台](../../../workbench/README.md)的规则扫描覆盖五个 T3 档案，演练和 MCP 扫描覆盖其中两个。独立端按其原快照核查。扫描结果能说明套件与实例配置的差异，不能裁定业务项目里的每条规则是否有效。

如果要查某个旧版本是否仍被使用，可以用套件的[本地对账工具](../../../workbench/inventory.md)检查指定目录、启动脚本和发布回执。工作台的规则扫描和环境对账各有自己的检查范围，单装本 Skill 时可按相同思路核对已有记录。

## 换名、升级与回退

换名需要同时核对原目录归属、手工修改、新目录冲突和已有禁用状态。新名称出现在清单上，旧名称也可能仍在被发现。用户禁用过的包尤其需要检查，避免迁移后重新启用。

先只读预览，按风险在隔离目录验证，再逐实例切换。保留原版本、入口和回执。一个实例需要回退时，保留其他实例的状态、项目偏好和未决任务。

假设连续两次发布，第一次只更新 A，第二次只更新 B。要把两个包都退回最初版本，就得找到两次发布各自留下的回执和备份。只保留第二次的备份，A 就缺了恢复所需的文件。

[运行诊断与验证](../../../skills/harness-ops/references/runtime-verification.md) · [压缩恢复与交接](../../../skills/harness-ops/references/compaction-recovery.md) · [迁移与发布](../../../skills/harness-ops/references/migration-and-distribution.md) · [安装与回退](../../getting-started/README.md) · [分发架构](../../architecture/README.md)

## 安装与核对

此包随 [Multi-Harness 套件](../../../release/README.md) 发行，单独使用时也可以从一个已核验提交取出完整目录。源码位于 [`skills/harness-ops/`](../../../skills/harness-ops/)。保留完整目录结构，安装后在新会话中确认能发现并读取 `harness-ops`。
