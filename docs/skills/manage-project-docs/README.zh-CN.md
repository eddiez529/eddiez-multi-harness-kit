# 项目知识与文档

[English](README.md) · **简体中文**　｜　[Skill 正文](../../../skills/manage-project-docs/SKILL.md) · [版本与安装](../../../release/README.md)

一次排障花了两个小时，结论散在聊天记录里。三周后，同一个问题换了人又从头查起。**项目知识与文档**帮助 Agent 判断哪些经验值得留下来，应该改哪一份文档，以及后来的人如何验证它还适用。

## 把同一个问题写到正确的地方

假设服务端修改了重试次数，测试和排障手册却还在使用旧值。

| 读者想知道什么 | 应该看哪里 |
|---|---|
| 哪些情况允许重试，谁能改变上限 | 已确认的项目约定 |
| 当前实际上会重试几次 | 决定运行行为的代码或配置 |
| 怎么确认修改已经生效 | 使用说明或验证手册中的真实入口、代表性输入和判断方法 |
| 当时为什么选择这个值 | 决策记录中的依据、代价和重新评估条件 |

把重复的表格从配置生成，或者直接链接到配置。手册保留运行命令和判断方法。这样下一次数字变化时，维护者知道从哪改起，也能找到受影响的读者。

## 一套好接手的文档长什么样

新会话顺着一个入口，就能看清目前做到哪、哪些决定已经拍板、下一步该验什么。随着项目扩大，可以按用途组织这些资料。

```text
AGENTS.md              从哪读起、适用哪些规则、去哪里更新
docs/
  STATE.md             当前进展、阻塞项、当前负责人和下一步
  DESIGN.md            设计取舍、已否决路线的原因以及重新打开的条件
  RUNBOOK.md           可重复操作步骤、前置条件以及脚本路径与参数
  VERIFICATION.md      代表性输入、检查方法与历史证据链接
```

小项目完全可以把这些内容写成一份工作指南里的几个章节。仓库里若已有顺手的 README、ADR 或文档索引，沿用原入口即可，关键在于每条事实有唯一主维护点，并且当前快照与冻结历史分开存放。

需要从头整理时可参考[项目工作指南模板](../../../skills/manage-project-docs/assets/templates/project-doc-starter.md)，已有入口只需补强导航时可使用[接续导航模板](../../../skills/manage-project-docs/assets/templates/continuity-anchor.md)。

## 可以这样用

```text
$manage-project-docs
这套部署前检查步骤刚刚在真实环境验证通过，也暴露了环境变量覆盖的边界条件。
请更新到现有的项目运维手册和入口导航里，保留原来的目录结构，不要另建零散笔记。
```

```text
$manage-project-docs
这项任务要暂停到下周再继续。请按当前代码、未提交改动和最新验证证据更新状态快照，
写清已定事项、在途动作、阻塞点和下一安全步骤，把历史尝试留在原证据文件并做好链接。
```

一次交接可以只留下几行。如果排程已经提交、结果还没回来，下个会话最有用的第一步是查原任务状态。把重新提交写成默认动作，反而可能重复执行。

遇到现有文档已经够用的项目，可以直接保留原状。长期规则有实质变化时，先让用户确认具体改动。涉及反复失败的归因，交给[工作复盘](../retrospective-and-rules/README.zh-CN.md)。涉及项目方向的取舍，交给[项目重评](../project-reassessment/README.zh-CN.md)。

[维护与恢复](../../../skills/manage-project-docs/references/maintain-and-recover.md) · [经验复用](../../../skills/manage-project-docs/references/learn-and-reuse.md) · [文档审计](../../../skills/manage-project-docs/references/audit-and-adopt.md)

下列外部链接指向原独立仓库 `eddiez529/manage-project-docs` 在 `v0.7.0` 时的历史快照（提交 `f8b431c52ab46b6085fae36f645eda3983de95ee`），仅作为历史背景参考，与当前主源 `v0.8.0` 预备内容存在差异。

- [历史发布 v0.7.0（旧仓）](https://github.com/eddiez529/manage-project-docs/releases/tag/v0.7.0)
- [历史设计与理由（旧仓 v0.7.0）](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/docs/skills/manage-project-docs/DESIGN.md)
- [历史状态与生命周期（旧仓 v0.7.0）](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/docs/skills/manage-project-docs/STATE.md)
- [历史验证范围（旧仓 v0.7.0）](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/docs/skills/manage-project-docs/VERIFICATION.md)
- [历史评估场景（旧仓 v0.7.0）](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/evals/README.md) · [历史更新日志（旧仓 v0.7.0）](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/CHANGELOG.md) · [历史来源映射（旧仓 v0.7.0）](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/PROVENANCE.md)

当前主源的来源边界、许可与清单见[主仓总览](../../../README.zh-CN.md)、[来源说明](../../../PROVENANCE.md)和[许可证](LICENSE)。

## 安装与核对

在 [发布页](https://github.com/eddiez529/multi-harness/releases) 按 `manage-project-docs-v` 查找独立包。若还没有目标版本，可选定已核验的仓库提交。 源码位于 [`skills/manage-project-docs/`](../../../skills/manage-project-docs/)。保留完整目录结构，安装后在新会话中确认能发现并读取 `manage-project-docs`。

历史参考 · [v0.7.0](https://github.com/eddiez529/manage-project-docs/releases/tag/v0.7.0)。当前源文件已包含该版之后的改动。
