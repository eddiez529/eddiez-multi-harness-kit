# PowerShell 执行与排错

[English](README.md) · **简体中文**　｜　[Skill 正文](../../../skills/use-powershell-safely/SKILL.md) · [版本与安装](../../../release/README.md)

一个脚本退出码为零，中文文件名却被截断了。另一个进程创建成功，服务却没有开始处理请求。**PowerShell 执行与排错**让 Agent 沿着命令经过的每一层找证据。

## 两个常见场景

### PowerShell 调用 Python 处理中文路径和 JSON

PowerShell 调用 Python 处理包含中文路径和中文内容的 JSON 文件。命令看起来顺利跑完了，输出文件却内容错乱甚至根本没生成。

Skill 会用最小复现依次核对 Python 实际收到的参数、文件读写的显式 UTF-8 编码以及真实的进程退出状态。定位出是哪一层出问题之后，再针对性地修改命令写法、运行环境或业务代码。

### 在后台启动本地 watcher

你让 Agent 在后台起一个本地文件 watcher 或构建监听进程，同时自己继续改代码。

Skill 默认采用无可见窗口的方式拉起后台进程，避免桌面上弹出终端黑框干扰操作。无窗口只解决弹窗问题，不代表进程不会卡住或提前退出，Agent 仍会单独核对进程状态、日志或退出结果，确认它真的跑起来了。

## 在动手前给 Agent 一个具体任务

```text
$use-powershell-safely
我要用 PowerShell 调用 Python，处理包含中文路径的 JSON 文件。
请先检查参数传递、编码和退出状态的处理，再执行已授权的操作。
```

```text
$use-powershell-safely
这条命令显示已经结束，但没有得到预期文件。
请先定位失败环节，并说明证据，再提出修正方案。
```

## 如何核实结果

- **参数和编码。** 先核实接收程序实际拿到的参数，再看文件原始内容与读取结果。终端里看起来正常还不够。
- **进程和磁盘快照。** 比较前后状态时，采样当下就取出数值。例如记录 `[int64]$d.Free`，避免稍后序列化对象时读到更新后的属性。
- **进程启动。** 调用 `Invoke-CimMethod` 创建进程时，检查返回对象的 `ReturnValue`。进程创建、是否有可见窗口和服务是否就绪是三个独立问题。

## 按问题查阅

当前包内文件包括 [`SKILL.md`](../../../skills/use-powershell-safely/SKILL.md)、[`native-process-boundaries.md`](../../../skills/use-powershell-safely/references/native-process-boundaries.md)、[`text-encoding-boundaries.md`](../../../skills/use-powershell-safely/references/text-encoding-boundaries.md) 与 [`windows-wsl-boundaries.md`](../../../skills/use-powershell-safely/references/windows-wsl-boundaries.md)。

稳定历史资料继续保留在原独立仓库固定提交下，方便对照历史演进。

- [设计说明](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/DESIGN.md)
- [当前状态与版本记录](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/STATE.md)
- [验证范围](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/VERIFICATION.md)
- [评估场景](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/evals/cases/powershell-boundary.md) · [更新日志](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/CHANGELOG.md) · [来源映射](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/PROVENANCE.md)
- [历史发行清单](../../../release/skills.json) · [开发包清单](../../../release/skills-development.json)

## 安装与核对

在 [发布页](https://github.com/eddiez529/multi-harness/releases) 按 `use-powershell-safely-v` 查找独立包。若还没有目标版本，可选定已核验的仓库提交。 源码位于 [`skills/use-powershell-safely/`](../../../skills/use-powershell-safely/)。保留完整目录结构，安装后在新会话中确认能发现并读取 `use-powershell-safely`。

历史参考 · [v0.3.7](https://github.com/eddiez529/multi-harness/releases/tag/use-powershell-safely-v0.3.7)。当前源文件已包含该版之后的改动。
