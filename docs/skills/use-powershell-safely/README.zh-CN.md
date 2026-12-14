# Use PowerShell Safely

[English](README.md) | **简体中文**

**最新正式版：** [v0.3.7](https://github.com/eddiez529/multi-harness/releases/tag/use-powershell-safely-v0.3.7) · [全部发布](https://github.com/eddiez529/multi-harness/releases) · [设计说明](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/DESIGN.md) · [当前状态](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/STATE.md)

**帮助 AI 在 Windows 上把命令执行对。**

在 Windows 上用编程 Agent，最常见的摩擦几乎都出在命令行交界处：PowerShell 把传给 Python 的引号吞掉、中文路径或 JSON 写出来乱码、子进程明明失败了终端却显示“已完成”，或者启动后台进程时不断弹出黑框打断工作。

**Use PowerShell Safely** 是面向 Codex 的 Windows 命令执行与排障 Skill。它专门盯住 PowerShell、外部程序、文本文件、后台进程和 WSL 之间容易踩坑的连接处，帮 Agent 在执行前查清关键条件、出错后定位真正原因、执行后核对实际结果。

## 它能帮你做什么

- **执行前查清关键条件。** 结合 PowerShell 5.1 与 PowerShell 7 的差异，以及参数引号、路径、编码和权限，选出稳妥的命令写法。
- **后台启动默认无可见窗口（`main`）。** 启动本地 watcher 或非交互后台辅助进程时，不弹出可见控制台窗口、不抢占焦点。
- **把问题定位到具体环节。** 分清是业务代码出错，还是命令解析、参数传递、输出流或 WSL 边界导致的异常，避免改错地方。
- **核对真正的执行结果。** 单独确认进程是否真正退出或稳定运行、退出状态是否可靠，以及生成的文件和文本内容是否符合预期。

## 两个常见场景

### PowerShell 调用 Python 处理中文路径和 JSON

PowerShell 调用 Python 处理包含中文路径和中文内容的 JSON 文件。命令看起来顺利跑完了，输出文件却内容错乱甚至根本没生成。

Skill 会用最小复现依次核对 Python 实际收到的参数、文件读写的显式 UTF-8 编码以及真实的进程退出状态。定位出是哪一层出问题之后，再针对性地改命令、环境还是代码。

### 在后台启动本地 watcher（`main`）

你让 Agent 在后台起一个本地文件 watcher 或构建监听进程，同时自己继续改代码。

Skill 默认采用无可见窗口的方式拉起后台进程，避免桌面上弹出终端黑框干扰操作。无窗口只解决弹窗问题，不代表进程不会卡住或提前退出——Agent 仍会单独核对进程状态、日志或退出结果，确认它真的跑起来了。

## 开始使用

执行复杂命令之前：

```text
$use-powershell-safely
我要用 PowerShell 调用 Python，处理包含中文路径的 JSON 文件。
请先检查参数传递、编码和退出状态的处理，再执行已授权的操作。
```

遇到“看似成功、结果不对”的问题之后：

```text
这条命令显示已经结束，但没有得到预期文件。
请先定位失败环节，并说明依据，再提出修正方案。
```

## 安装与验证

可安装的 Skill 包位于 [`skills/use-powershell-safely/`](../../../skills/use-powershell-safely)。

检出已发布的版本标签（如 [`use-powershell-safely-v0.3.7`](https://github.com/eddiez529/multi-harness/releases/tag/use-powershell-safely-v0.3.7)）并核对提交后，使用 [`scripts/use-powershell-safely/manage_install.py`](https://github.com/eddiez529/multi-harness/blob/use-powershell-safely-v0.3.7/scripts/use-powershell-safely/manage_install.py) 安装。变更类命令默认只做 dry-run 预演；确认版本、目标路径以及从 GitHub Release 独立核对的 package tree 无误后，再在命令末尾加上 `--apply` 执行：

```text
python -B scripts/use-powershell-safely/manage_install.py install --source . --destination "<destination>" --expected-version 0.3.7 --trusted-target-package-tree <verified-release-package-tree>
```

更新、回退、卸载与仓库验证命令详见[当前状态](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/STATE.md)与[验证范围](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/VERIFICATION.md)。

## 更多资料

- [设计说明](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/DESIGN.md)
- [当前状态与版本记录](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/STATE.md)
- [验证范围](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/VERIFICATION.md)
- [评估场景](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/evals/cases/powershell-boundary.md) · [更新日志](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/CHANGELOG.md) · [来源映射](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/PROVENANCE.md)
