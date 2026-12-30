# Use PowerShell Safely

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/use-powershell-safely/SKILL.md) · [Versions](../../../release/README.md)

A path containing Chinese characters and a space looks right in PowerShell, but Python can't find the file. My first step is to ask Python what it received.

```powershell
$inputPath = '样例目录/第一 批.json'
python -X utf8 -c 'import sys; print(repr(sys.argv[1:]))' $inputPath
```

This doesn't open the file. Expect a list containing one string, including the space. If the argument has already split in two, changing the JSON decoder won't help.

## Find the first discrepancy

| Symptom | First check |
|---|---|
| A parse error occurs before Python or another tool starts, or a path breaks at a curly quote | Pass external paths and text via environment variables, stdin or file arguments. Keep them out of PowerShell source. Check for Bash heredocs, backslash-escaped quotes and unquoted braces. |
| An empty JSON array passes a check, or projections and groups of ordered dictionaries have blank values | Check that the key exists and its value is a non-null array. In PowerShell 7, use `-NoEnumerate` when you need to preserve a top-level `[]`. Cast each dictionary to `[pscustomobject]` or select keys explicitly. |
| Right filename, unreadable contents | Separate the raw bytes, the encoding used for reading and writing, and terminal rendering. |
| The command finished but the file is missing | Capture `$LASTEXITCODE` immediately after the native program, then check the output path and contents. |
| A watcher started but ignored a change | Modify a test file and check the log and downstream output. A hidden window says little about readiness. |
| Free space looks identical before and after cleanup | Capture a scalar such as `[int64]$d.Free` at each observation. Serializing two saved live objects later can read the same updated value. |

The interface matters too. When calling `Win32_Process.Create` through `Invoke-CimMethod`, inspect the returned object's `ReturnValue`. After creation, verify service readiness separately.

## Try it

```text
$use-powershell-safely
The export works with an ASCII path but produces no file when the path contains Chinese characters and spaces.
Reproduce with harmless arguments. Check arguments, encoding and exit status. Where does it first go wrong?
```

## Further reading

Current package files include [`SKILL.md`](../../../skills/use-powershell-safely/SKILL.md), [`native-process-boundaries.md`](../../../skills/use-powershell-safely/references/native-process-boundaries.md), [`text-encoding-boundaries.md`](../../../skills/use-powershell-safely/references/text-encoding-boundaries.md), [`windows-wsl-boundaries.md`](../../../skills/use-powershell-safely/references/windows-wsl-boundaries.md) and the on-demand [`windows-automation-boundaries.md`](../../../skills/use-powershell-safely/references/windows-automation-boundaries.md) for COM/Office, shortcuts, scheduled tasks, cloud-synced files and launching between PowerShell 5.1 and 7.

The [standalone archive](../../../archive/standalone/README.md) preserves the documents at the original pinned commit.

- [Design](../../../archive/standalone/use-powershell-safely/DESIGN.md)
- [State & release history](../../../archive/standalone/use-powershell-safely/STATE.md)
- [Verification scope](../../../archive/standalone/use-powershell-safely/VERIFICATION.md)
- [Evaluation scenarios](../../../archive/standalone/use-powershell-safely/powershell-boundary.md) · [Changelog](../../../archive/standalone/use-powershell-safely/CHANGELOG.md) · [Provenance](../../../archive/standalone/use-powershell-safely/PROVENANCE.md)
- [Stable release history](../../../release/skills.json) · [Development inventory](../../../release/skills-development.json)

## Install and check

Look for `suite-v` on the [releases page](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) to find the latest suite, or select a reviewed commit. For historical standalone packages, search for `use-powershell-safely-v`. Source lives in [`skills/use-powershell-safely/`](../../../skills/use-powershell-safely/). Keep the whole folder together and confirm that a new session can discover and read `use-powershell-safely`.

Historical reference · [v0.3.7](https://github.com/eddiez529/eddiez-multi-harness-kit/releases/tag/use-powershell-safely-v0.3.7) is an earlier version. The current source includes later changes.
