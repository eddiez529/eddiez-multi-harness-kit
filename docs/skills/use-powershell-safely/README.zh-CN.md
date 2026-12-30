# PowerShell 执行与排错

[English](README.md) · **简体中文**　｜　[Skill 正文](../../../skills/use-powershell-safely/SKILL.md) · [版本与安装](../../../release/README.md)

从 PowerShell 调 Python，带空格的中文路径在终端里显示得好好的，Python 却说找不到文件。我通常先让 Python 把它收到的参数打印出来。

```powershell
$inputPath = '样例目录/第一 批.json'
python -X utf8 -c 'import sys; print(repr(sys.argv[1:]))' $inputPath
```

这条命令不打开文件。预期结果是一个只含一项的列表，空格前后的内容都在同一个字符串里。如果参数已经拆成两段，再怎么改 JSON 解码也没用。

## 先找出哪一步和预期不同

| 现象 | 第一个值得做的检查 |
|---|---|
| 命令还没进 Python 或工具就报解析错，或带中文弯引号路径断链 | 外部路径与文本改走环境变量、stdin 或文件参数，不拼进 PowerShell 源码；勿直接照搬 Bash 的 heredoc、反斜杠引号或未加引号的花括号。 |
| JSON 空数组检查意外通过，或有序字典投影、分组全是空值 | 先确认键存在、值非空且确为数组（PowerShell 7 解析顶层 `[]` 按需加 `-NoEnumerate`）；有序字典先转 `[pscustomobject]` 或按显式键表达式投影。 |
| 文件名对，内容是乱码 | 分开检查原始字节、读写时指定的编码和终端显示。 |
| PowerShell 执行完了，却没生成文件 | 在调用外部程序后立即读取 `$LASTEXITCODE`，再核对预期输出路径和内容。 |
| 后台 watcher 启动成功，改了文件却没反应 | 用一份测试文件触发变更，确认日志和下游产物都有更新。无窗口运行只说明桌面上没有弹窗。 |
| 清理前后磁盘剩余空间看起来完全相同 | 采样时就记录 `[int64]$d.Free` 这样的数值。事后才序列化两次保存的对象，可能读到同一个新值。 |

返回值也要看调用的是什么。用 `Invoke-CimMethod` 调用 `Win32_Process.Create` 时，检查返回对象的 `ReturnValue`。进程成功创建后，还得单独确认服务就绪。

## 交给 Agent 排查

```text
$use-powershell-safely
同一条导出命令，英文路径能跑，换成带空格的中文路径就没有文件。
用无敏感内容的参数重现，告诉我参数、编码和进程退出状态里，最先出错的是哪一步。
```

## 按问题查阅

当前包内文件包括 [`SKILL.md`](../../../skills/use-powershell-safely/SKILL.md)、[`native-process-boundaries.md`](../../../skills/use-powershell-safely/references/native-process-boundaries.md)、[`text-encoding-boundaries.md`](../../../skills/use-powershell-safely/references/text-encoding-boundaries.md)、[`windows-wsl-boundaries.md`](../../../skills/use-powershell-safely/references/windows-wsl-boundaries.md) 与按需加载的 [`windows-automation-boundaries.md`](../../../skills/use-powershell-safely/references/windows-automation-boundaries.md)（COM/Office、快捷方式、计划任务、云同步文件与 5.1/7 跨版本边界）。

[独立仓历史资料](../../../archive/standalone/README.md)保留了原固定提交对应的文档及发行记录。

- [设计说明](../../../archive/standalone/use-powershell-safely/DESIGN.md)
- [当前状态与版本记录](../../../archive/standalone/use-powershell-safely/STATE.md)
- [验证范围](../../../archive/standalone/use-powershell-safely/VERIFICATION.md)
- [评估场景](../../../archive/standalone/use-powershell-safely/powershell-boundary.md) · [更新日志](../../../archive/standalone/use-powershell-safely/CHANGELOG.md) · [来源映射](../../../archive/standalone/use-powershell-safely/PROVENANCE.md)
- [历史发行清单](../../../release/skills.json) · [开发包清单](../../../release/skills-development.json)

## 安装与核对

在 [发布页](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) 按 `suite-v` 查找最新套件，或选定已核验的仓库提交；历史独立包可按 `use-powershell-safely-v` 查找。源码位于 [`skills/use-powershell-safely/`](../../../skills/use-powershell-safely/)。保留完整目录结构，安装后在新会话中确认能发现并读取 `use-powershell-safely`。

历史参考 · [v0.3.7](https://github.com/eddiez529/eddiez-multi-harness-kit/releases/tag/use-powershell-safely-v0.3.7)。当前源文件已包含该版之后的改动。
