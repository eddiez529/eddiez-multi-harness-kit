# Project Reassessment

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/project-reassessment/SKILL.md) · [Versions](../../../release/README.md)

**Project Reassessment** helps decide whether the next phase of work is worth pursuing. It can examine one assumption or cover a project's goals, architecture, implementation, and migration costs.

For an established project, the difficult choice is often between continued repair, partial replacement, and a new design. Past effort helps estimate migration costs. For the next decision, it matters how much existing work remains useful, which constraint still limits the outcome, and what removing it would actually improve.

## Choosing the scope

| Trigger | First check |
|---|---|
| A local metric improves but the user sees no change | Trace the path from normal input to the consumer. Is the optimized component still on the critical path? |
| Repeated fixes for one problem | Compare changes and observations. Look for an assumption that every attempt left untested. |
| A new tool, model, or data source | Check whether it removes the specific constraint that ruled out a previous option. Include integration, review, and maintenance costs. |
| Resuming a dormant project | Start with the last reproducible version. Reconcile goals, dependencies, decisions, and pending effects. |
| Rising maintenance and compatibility costs | Estimate the remaining costs of keeping, simplifying, refactoring, or replacing the design. |

Make a local decision when a focused check is enough. Expand the scope when the evidence points to cross-module dependencies, upstream constraints, or the architecture as a whole. Routine session recovery does not require a full reassessment.

## Rechecking the success criterion

Suppose an index rebuild now takes two minutes instead of ten, yet a developer still waits fifteen minutes to find a new symbol. For one edit, compare the timestamps for saving the file, triggering the watcher, writing the index, and making the change visible to queries. If most of the time goes into queuing, test the queue next.

Establish whether “rebuild in one minute” was a user commitment or an early internal optimization target. Keep the former as a separate acceptance criterion. Reconsider the latter in light of new evidence. A roadmap, acceptance checklist, and handoff summary citing the same old analysis add no independent evidence.

## Comparing options on equal terms

For a full reassessment, independently consider what you would design from scratch today. Then bring reusable assets, migration costs, backward compatibility, parallel validation, and rollback requirements back into the comparison. Keeping the system, narrowing scope, and pausing investment are all possible conclusions.

Where authority, data access, budget, and host capabilities permit, a full reassessment defaults to independent proposals from flagship models in two different families. Give both the same facts and criteria. Check for shared assumptions when conclusions converge. If one side is missing, identify the perspective left untested.

When asking models for independent designs, give each the same facts, confirmed user requirements, and acceptance criteria. Leave room for each to develop its own approach. When asking them to assess an existing design, provide the full proposal and the context behind the decisions.

If the user adds an important requirement or new evidence could change the choice, invite the original authors to revise their proposals separately. Look for what changed in their assessments, why it changed, and which remaining disagreements still affect the decision.

A useful recommendation explains the strongest objection, the evidence that could change the decision, and the least expensive check that distinguishes the options. Reassessment grants no additional implementation authority. A designer cannot serve as the independent reviewer of that result.

```text
$project-reassessment
Assess the next investment in configuration synchronization. First decide independently
what you would retain if designing it today. Then compare that with the current version,
including compatibility, migration, additional tests, and rollback costs.
Explain the case for maintenance, partial refactoring, or replacement and identify
the check most likely to change your conclusion.
```

[Independent comparison](../../../skills/project-reassessment/references/independent-comparison.md) · [Review past incidents](../retrospective-and-rules/README.md) · [Record decisions](../manage-project-docs/README.md)

## Install and check

Look for `project-reassessment-v` on the [releases page](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/project-reassessment/`](../../../skills/project-reassessment/). Keep the whole folder together and confirm that a new session can discover and read `project-reassessment`.
