# Project Knowledge & Docs

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/manage-project-docs/SKILL.md) · [Versions](../../../release/README.md)

A two-hour investigation ends with an answer buried in chat. Three weeks later, a new session starts the same investigation from scratch. **Project Knowledge & Docs** helps an agent decide what is worth retaining, where it belongs and how the next reader can tell whether it still applies.

## Put each answer where it belongs

Suppose a service changes its retry count while tests and troubleshooting instructions still assume the old value.

| Reader's question | Source to consult |
|---|---|
| When may we retry and who can change the limit? | Approved project agreement |
| How many times will the service actually retry? | Code or configuration controlling execution |
| How can I verify the change? | Guide with the normal entry point, sample inputs and acceptance check |
| Why choose that value? | Decision record with trade-offs and conditions for reconsideration |

Generate repeated tables from configuration or link to the source directly. Keep the command and interpretation in the guide. A future maintainer can find both the value and everyone who depends on it.

## What good project docs look like

A fresh session should find where things stand, why key choices were made, and what to check next from one entry point. In a growing repository, those responsibilities often map out like this.

```text
AGENTS.md              Where to start, which rules apply, and where updates belong
docs/
  STATE.md             Current progress, blockers, active writer, and next step
  DESIGN.md            Design tradeoffs, rejected routes, and what would reopen them
  RUNBOOK.md           Repeatable steps, prerequisites, and script paths with flags
  VERIFICATION.md      Representative inputs, check steps, and links to evidence
```

Smaller projects can fold these into sections of one working guide. If your repository already has a clear README, ADRs, or docs index, keep those entry points and ensure each mutable fact has one maintenance owner while current state stays separate from frozen history.

Start from the [working guide template](../../../skills/manage-project-docs/assets/templates/project-doc-starter.md) when you have a real gap, or merge the [continuity anchor template](../../../skills/manage-project-docs/assets/templates/continuity-anchor.md) into an existing entry file.

## Try these requests

```text
$manage-project-docs
We just verified this pre-deploy check in staging and hit an environment-variable override edge case.
Update the existing runbook and entry guide so the next session can reuse it, keeping our current folder layout intact.
```

```text
$manage-project-docs
This task is pausing until next week. Update our current status snapshot against the live checkout, dirty files, and latest receipts.
Record decided items, in-flight effects, blockers, and the next safe action while linking older attempts at their original evidence paths.
```

A handoff can be just a few lines. If a scheduled job is still running, checking that job is the most useful first step. Telling the next agent to submit it again risks duplication.

Keep a working documentation layout. Get the user's confirmation of material changes to standing rules. Use [Retrospective and Rules](../retrospective-and-rules/README.md) to investigate recurring failure and [Project Reassessment](../project-reassessment/README.md) to reconsider direction.

[Maintain and recover](../../../skills/manage-project-docs/references/maintain-and-recover.md) · [Reuse](../../../skills/manage-project-docs/references/learn-and-reuse.md) · [Audit](../../../skills/manage-project-docs/references/audit-and-adopt.md)

The external links below point to the frozen `v0.7.0` snapshot in the legacy repository `eddiez529/manage-project-docs` at commit `f8b431c52ab46b6085fae36f645eda3983de95ee`. They remain useful for historical context and do not reflect the `v0.8.0` preparation changes in `eddiez529/multi-harness`.

- [Legacy release v0.7.0](https://github.com/eddiez529/manage-project-docs/releases/tag/v0.7.0)
- [Legacy design and rationale (v0.7.0)](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/docs/skills/manage-project-docs/DESIGN.md)
- [Legacy state and lifecycle (v0.7.0)](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/docs/skills/manage-project-docs/STATE.md)
- [Legacy verification scope (v0.7.0)](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/docs/skills/manage-project-docs/VERIFICATION.md)
- [Legacy evaluation scenarios (v0.7.0)](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/evals/README.md) · [Legacy changelog (v0.7.0)](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/CHANGELOG.md) · [Legacy provenance (v0.7.0)](https://github.com/eddiez529/manage-project-docs/blob/f8b431c52ab46b6085fae36f645eda3983de95ee/PROVENANCE.md)

For current main-source provenance and licensing, see the [repository overview](../../../README.md), [provenance](../../../PROVENANCE.md), and [LICENSE](LICENSE).

## Install and check

Look for `manage-project-docs-v` on the [releases page](https://github.com/eddiez529/multi-harness/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/manage-project-docs/`](../../../skills/manage-project-docs/). Keep the whole folder together and confirm that a new session can discover and read `manage-project-docs`.

Historical reference · [v0.7.0](https://github.com/eddiez529/manage-project-docs/releases/tag/v0.7.0) is an earlier version. The current source includes later changes.
