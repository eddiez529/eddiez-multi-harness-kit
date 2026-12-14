# Use PowerShell Safely

**English** | [简体中文](README.zh-CN.md)

**Latest release:** [v0.3.7](https://github.com/eddiez529/multi-harness/releases/tag/use-powershell-safely-v0.3.7) · [Releases](https://github.com/eddiez529/multi-harness/releases) · [Design](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/DESIGN.md) · [State](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/STATE.md)

**Help AI run commands reliably on Windows.**

Anyone who runs coding agents on Windows knows the usual friction: PowerShell mangling quotes on the way to Python, Chinese paths turning into garbled text, commands reporting "done" even though a child process failed, or a background helper popping up console windows in the middle of your work.

**Use PowerShell Safely** is a Windows command-execution and troubleshooting Skill for Codex. It focuses on the error-prone seams between PowerShell, external programs, text files, background processes, and WSL—helping the agent check key conditions before running, pinpoint what actually failed, and verify real results afterward.

## How it helps

- **Check key conditions before running.** Pick a safe command form based on PowerShell 5.1 vs. PowerShell 7, quoting rules, file paths, encodings, and permissions.
- **Keep background launches windowless (`main`).** Start local watchers and non-interactive helpers without popping up visible console windows that steal focus.
- **Pinpoint the failing step.** Separate application-code bugs from PowerShell parsing, argument passing, stream redirection, and WSL boundary issues so fixes hit the real cause.
- **Verify the real outcome.** Check separately whether the process actually finished or stayed healthy, whether its exit status is trustworthy, and whether output files and text contents match expectations.

## Everyday scenarios

### Calling Python with Chinese paths and JSON

PowerShell calls Python to process a JSON file whose path and content include Chinese text. The command appears to finish without crashing, yet the output is wrong or missing.

The Skill checks the arguments Python actually received, explicit UTF-8 read/write handling, and the real exit status using a minimal reproduction. Once the failing boundary is clear, you change only what actually broke—command syntax, environment, or code.

### Starting a local watcher in the background (`main`)

You ask the agent to start a local file watcher or build helper in the background while you keep editing.

Instead of flashing a visible console window across your desktop, the Skill launches the background process windowless by default. Keeping it windowless only prevents console pop-ups—the agent still checks process status, logs, or exit behavior separately to confirm the watcher is actually running and not stuck.

## Get started

Before running a tricky command:

```text
$use-powershell-safely
I want to call Python from PowerShell to process a JSON file whose path contains Chinese characters.
Check argument passing, encoding, and exit-status handling first, then run the authorized command.
```

After something silently goes wrong:

```text
This command says it finished, but the expected file was never created.
Pinpoint which step failed and show the evidence before proposing a fix.
```

## Install and verify

The installable Skill package lives in [`skills/use-powershell-safely/`](../../../skills/use-powershell-safely).

To install from a verified checkout of a published tag (such as [`use-powershell-safely-v0.3.7`](https://github.com/eddiez529/multi-harness/releases/tag/use-powershell-safely-v0.3.7)), run [`scripts/use-powershell-safely/manage_install.py`](https://github.com/eddiez529/multi-harness/blob/use-powershell-safely-v0.3.7/scripts/use-powershell-safely/manage_install.py). Mutating commands are dry-runs by default—review the version, destination, and independently verified package tree from the GitHub Release, then add `--apply` when ready:

```text
python -B scripts/use-powershell-safely/manage_install.py install --source . --destination "<destination>" --expected-version 0.3.7 --trusted-target-package-tree <verified-release-package-tree>
```

Update, rollback, uninstall, and repository test commands are documented in [State](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/STATE.md) and [Verification](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/VERIFICATION.md).

## More details

- [Design](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/DESIGN.md)
- [State & release history](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/STATE.md)
- [Verification scope](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/docs/skills/use-powershell-safely/VERIFICATION.md)
- [Evaluation scenarios](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/evals/cases/powershell-boundary.md) · [Changelog](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/CHANGELOG.md) · [Provenance](https://github.com/eddiez529/use-powershell-safely/blob/2f706f427340a976619cd60da6695af7a4e2f59e/PROVENANCE.md)
