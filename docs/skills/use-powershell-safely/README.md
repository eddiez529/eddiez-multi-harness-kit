# Use PowerShell Safely

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/use-powershell-safely/SKILL.md) · [Versions](../../../release/README.md)

A script exits with code zero but truncates a Chinese filename. A process starts successfully but never handles a request. **Use PowerShell Safely** helps agents follow each handoff between the shell, the program and the intended result.

## Two common cases

### Calling Python with Chinese paths and JSON

PowerShell calls Python to process a JSON file whose path and content include Chinese text. The command appears to finish without crashing, yet the output is wrong or missing.

The Skill checks the arguments Python actually received, explicit UTF-8 read/write handling, and the real exit status using a minimal reproduction. Once the failing boundary is clear, you change only what actually broke across command syntax, environment, or application code.

### Starting a local watcher in the background

You ask the agent to start a local file watcher or build helper in the background while you keep editing.

To avoid flashing a visible console window across your desktop, the Skill launches the background process windowless by default. Keeping it windowless only prevents console pop-ups, so the agent still checks process status, logs, or exit behavior separately to confirm the watcher is actually running and not stuck.

## Ask for a concrete check

```text
$use-powershell-safely
I want to call Python from PowerShell to process a JSON file whose path contains Chinese characters.
Check argument passing, encoding, and exit-status handling first, then run the authorized command.
```

```text
$use-powershell-safely
This command says it finished, but the expected file was never created.
Pinpoint which step failed and show the evidence before proposing a fix.
```

## Verify the result

- **Arguments and encoding.** Check what the receiving program got, then inspect the file and its decoded content. Terminal appearance alone can be misleading.
- **Process and disk snapshots.** Capture scalar values at observation time, for example `[int64]$d.Free`. Serializing a live object later may read a changed property.
- **Process startup.** Inspect `ReturnValue` when creating a process via `Invoke-CimMethod`. Creation, visible window state and service readiness are separate questions.

## Further reading

Current package files include [`SKILL.md`](../../../skills/use-powershell-safely/SKILL.md), [`native-process-boundaries.md`](../../../skills/use-powershell-safely/references/native-process-boundaries.md), [`text-encoding-boundaries.md`](../../../skills/use-powershell-safely/references/text-encoding-boundaries.md), and [`windows-wsl-boundaries.md`](../../../skills/use-powershell-safely/references/windows-wsl-boundaries.md).

Pinned historical documentation remains available in the original standalone repository.

- [Design](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/DESIGN.md)
- [State & release history](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/STATE.md)
- [Verification scope](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/VERIFICATION.md)
- [Evaluation scenarios](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/evals/cases/powershell-boundary.md) · [Changelog](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/CHANGELOG.md) · [Provenance](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/PROVENANCE.md)
- [Stable release history](../../../release/skills.json) · [Development inventory](../../../release/skills-development.json)

## Install and check

Look for `use-powershell-safely-v` on the [releases page](https://github.com/eddiez529/multi-harness/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/use-powershell-safely/`](../../../skills/use-powershell-safely/). Keep the whole folder together and confirm that a new session can discover and read `use-powershell-safely`.

Historical reference · [v0.3.7](https://github.com/eddiez529/multi-harness/releases/tag/use-powershell-safely-v0.3.7) is an earlier version. The current source includes later changes.
