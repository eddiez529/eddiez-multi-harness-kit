# Multi-Harness

**English** · [简体中文](README.zh-CN.md)

Give a long-running project a clear owner, route work across coding agents in T3 Code, and pick up where the last session stopped. The same Skills can be installed independently.

## Follow one task

Suppose a scheduled report passes local tests but never reaches its reader. Start with the normal trigger and the evidence of delivery. A Direct owner can fix a small defect. A Team coordinator can assign the implementation to another harness and reserve an independent reviewer. If the next run would spend the last opportunity, compare diagnostic plans before committing it. Keep the failed attempts and outstanding review in the handoff.

[Walk through the workflow](docs/workflows/README.md) · [Why T3 and how models are chosen](docs/decisions/t3-coordination-and-routing.md) · [Try the evaluation cases](evals/multi-harness/README.md)

## Try the preset

With Python 3.12 and a checkout, inspect the task matrix without dispatching an agent.

```sh
python -B -X utf8 routing/resolve.py matrix
```

[Installation, preview and rollback](docs/getting-started/README.md) · [Architecture](docs/architecture/README.md) · [Scope](SCOPE.md) · [Windows workbench](workbench/README.md)

## Install one Skill

Pick one directory under [skills](skills). Use an approved installer or copy the entire directory into the host's Skill root after checking for existing changes. Pin a release or a reviewed commit. For example, the published standalone Work Charter can be installed in Codex with this request.

```text
$skill-installer Install Work Charter from eddiez529/multi-harness with --ref work-charter-v0.13.1 --path skills/work-charter.
```

| Current source | Job | Latest recorded stable release |
|---|---|---|
| [Work Charter](docs/skills/work-charter/README.md) | Direct or Team delivery in standalone Codex | [v0.13.1](https://github.com/eddiez529/multi-harness/releases/tag/work-charter-v0.13.1) |
| [Work Charter for T3 Code](skills/work-charter-t3/SKILL.md) | T3 sessions, handoffs and independent review | Development |
| [Project Knowledge & Docs](docs/skills/manage-project-docs/README.md) | Keep project knowledge and recovery instructions current | [v0.7.0](https://github.com/eddiez529/manage-project-docs/releases/tag/v0.7.0) |
| [PowerShell](docs/skills/use-powershell-safely/README.md) | Windows process, quoting and encoding issues | [v0.3.7](https://github.com/eddiez529/multi-harness/releases/tag/use-powershell-safely-v0.3.7) |
| [Project reassessment](skills/project-reassessment/SKILL.md) | Decide whether to continue, simplify or change direction | Development |
| [Retrospective and rules](skills/retrospective-and-rules/SKILL.md) | Investigate a failure or propose a durable change | Development |
| [Harness operations](skills/harness-ops/SKILL.md) | Verify installation and runtime behavior | Development |
| [Feishu bot messaging](skills/feishu-bot-messaging/SKILL.md) | Diagnose bot messages, actions and delivery | Development |
| [Sol guidance](skills/gpt-6-2-sol-guidance/SKILL.md) | Optional guidance specific to GPT-6.2 Sol | Development |

Current source may differ from a stable tag. [Stable history](release/skills.json) and [development inventory](release/skills-development.json) are tracked separately. The preset supplies no credentials, delegation rights or production permissions. Review [external dependencies](external/README.md) and [provenance](PROVENANCE.md) before distribution.
