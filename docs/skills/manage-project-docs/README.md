# Project Knowledge & Docs

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/manage-project-docs/SKILL.md) · [Versions](../../../release/README.md)

**Project Knowledge & Docs** maintains knowledge that needs to survive releases and sessions. Use it to find the right place for a verified conclusion, check which guides a change affects, and help a new owner recover a project independently.

## One decision, several records

A retry limit can appear in configuration, tests, a developer guide, and an operations manual. A maintainer needs to know which source controls the service and which sources explain or verify it.

| Question | Primary source | What other records should retain |
|---|---|---|
| When are retries allowed, and who can change the limit? | Approved rules or project agreement | Scope and decision source |
| How many times will this environment retry? | Implementation, configuration, and precedence | How to read the effective value, with a generated comparison if useful |
| Why choose this policy? | Design decision record | Rejected alternatives, costs, and reasons to revisit it |
| How do we verify the behavior? | Tests and verification guide | Reproducible inputs, actual entry point, and expected results |
| Did the last request take effect? | Runtime records and receipts | Request identifier, effect, open questions, and evidence location |

Link to frequently changing values or generate them from configuration. Keep operating instructions, prerequisites, and interpretation in the manual. If a program fails to enforce an approved protection, record the implementation defect and retain the constraint.

## Revising a plan and its dependencies

Suppose you split work package A into three phases. B needs only the interface from phase one. C needs the complete result of phase three, which in turn depends on B’s output. If B and C both say “wait for A to finish,” the plan now contains a cycle.

When revising the plan, check what each downstream task needs, when it needs it, and which phase supplies it. Carry forward confirmed goals and acceptance criteria. Incorporate new decisions into the current plan. Keep drafts and independent assessments for reference, and preserve the historical record of what people decided at the time.

## Deciding whether knowledge still applies

A model name, time limit, or retry count in an old task template may just reflect a former default. Trace it to a decision, the problem it addressed, and the environments where it applied. Three files quoting one table still amount to one source.

Once a historical default is known to be obsolete, follow the current decision. Preserve restrictions on data access, confidentiality, production changes, and compatibility commitments while their original basis is uncertain. Before changing, relaxing, or retiring a standing rule, show the user the original, the proposed change, and its implications for confirmation.

After correcting a document, check the scripts, initialization templates, and scheduled inputs that can regenerate it. Historical records retain the facts of their time. Current entry points should lead to the active version.

## Recovering from existing documentation

A small project may need only a few sections in one README. Keep existing architecture decision records, working guides, or indexes when they serve the project well. As the project grows, separate records by how often they change.

```text
AGENTS.md              Where to start, applicable rules, and ownership of records
docs/
  STATE.md             Current version, owner, work in flight, and next action
  DESIGN.md            Trade-offs, assumptions, and reasons to reopen decisions
  RUNBOOK.md           Procedures, script paths, parameters, and recovery steps
  VERIFICATION.md      Acceptance criteria, sample inputs, and links to evidence
```

To check the project instructions, pick a rule near the end of the file that changes what an agent should do. See whether a fresh session can state it accurately before opening the file. For example, a failed export may require checking the original request first. If agents consistently have to reopen the file to find that rule, move it and the recovery link closer to the top. Keep detailed steps in `RUNBOOK.md`.

The [current status entry](../../../skills/manage-project-docs/references/maintain-and-recover.md#current-entry) summarizes progress, the blocker, and the next action in at most 300 characters and six nonempty lines. Leave detailed evidence at its source. For an export submitted without a receipt, retain the original request location, attempts used, and who will reconcile the result. The next session checks that request before considering another submission. A renamed task still carries its acceptance goal and any active stop.

```text
$manage-project-docs
Review the documentation from the perspective of a new maintainer.
Which conclusions can I reuse, and which need verification? Identify conflicting entry
points, the sources responsible for them, and the readers affected.
Keep an adequate existing structure. Propose any standing rule changes before applying them.
```

[Starter template](../../../skills/manage-project-docs/assets/templates/project-doc-starter.md) · [Continuity anchor](../../../skills/manage-project-docs/assets/templates/continuity-anchor.md) · [Maintenance and recovery](../../../skills/manage-project-docs/references/maintain-and-recover.md) · [Reuse](../../../skills/manage-project-docs/references/learn-and-reuse.md) · [Audit](../../../skills/manage-project-docs/references/audit-and-adopt.md)

Use [Retrospective and Rules](../retrospective-and-rules/README.md) to investigate recurring failures and policy changes. Use [Project Reassessment](../project-reassessment/README.md) for questions about direction and further investment.

The original repository's [design notes](../../../archive/standalone/manage-project-docs/DESIGN.md) and [verification record](../../../archive/standalone/manage-project-docs/VERIFICATION.md) explain choices made in the earlier release.

## Install and check

Look for `manage-project-docs-v` on the [releases page](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/manage-project-docs/`](../../../skills/manage-project-docs/). Keep the whole folder together and confirm that a new session can discover and read `manage-project-docs`.

Historical reference · [v0.7.0](../../../archive/standalone/manage-project-docs/v0.7.0.md) is an earlier version. The current source includes later changes.
