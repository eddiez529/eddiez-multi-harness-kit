# Project Reassessment

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/project-reassessment/SKILL.md) · [Versions](../../../release/README.md)

**Is this approach worth another investment?** A project that has stalled for months may need an architectural rethink. A metric that refuses to improve may require testing just one assumption. Project Reassessment helps decide where to spend the next hour.

## Choose the scope

Imagine cutting report generation from ten minutes to two while readers still miss the meeting. Compare four timestamps first. When was the data ready, when did the job start, when did generation finish and when did the reader receive it?

Start with that small test for one affected workstream. Broaden the scope when goals, tooling or architecture have changed.

### Full project or workstream reassessment

For a broader go/no-go or architectural check, reconstruct goals, acceptance criteria, and constraints from user intent and the latest valid decisions. Trace a representative real input all the way to the user's final result, gathering separate evidence for documented promises, code behavior, and real usage. Apply the lenses that fit the evidence.

- **Changed conditions.** Pinpoint which concrete limit the old approach depended on, verify which part a newer model, tool, or dataset actually removes, and compare options on the same representative task and acceptance bar while counting integration, rework, and maintenance costs.
- **Stall or restart.** Locate the last verifiable milestone and why work stopped, check whether demand and dependencies still hold today, and propose the smallest step that proves recovery is viable. When continuing depends solely on whether the user still wants the outcome, bring the verified facts and ask directly rather than guessing from old notes.
- **Spinning in place.** Compare edits and untouched premises across attempts to isolate where the issue keeps resurfacing.
- **Stagnant optimization.** Audit baselines, metrics, samples, and real usage end to end to find where value is actually lost or canceled downstream.
- **Direction drift.** Compare original demand, intentional later updates, real usage, and the current backlog to separate work that lost its basis from quiet safeguards still protecting key outcomes.

When legacy complexity narrows the options, design a clean-slate answer from today's goals and real constraints first, then compare it against the live repository while weighing reusable assets, migration cost, compatibility, and in-flight risk. **Staying the course** and **pausing or scaling down** always remain valid options.

Treat a checkpoint as a handoff to verify. Without one, start from the last reproducible result, source, operational evidence and user decisions. In either case reconcile pending actions and remaining limits.

## Compare viable paths

When authorized and supported, a full reassessment seeks independent proposals from different model families using the same goals, constraints and counterexamples. If the proposals agree, test for an unverified shared premise. Disclose any missing independent perspective.

Return a recommendation, reasons to set alternatives aside, the cheapest discriminating check and what would change your mind. Reassessment grants no implementation authority. Participants in the design cannot independently review the outcome.

## Try these requests

```text
$project-reassessment
This scheduled job failed to deliver complete output after two fixes, and the next live run is scarce.
Do not edit code or trigger a live run yet. Compare the latest good and bad offline receipts, identify the shared unverified premise across both fixes, design the smallest lossless check, and state what result would make us drop the current approach.
```

```text
$project-reassessment
Patches keep piling up in our config-sync module. Start from our real goals and constraints to sketch how you would build it cleanly today, then compare that against the existing repo including migration cost, compatibility risk, and asset reuse. List priority actions and work we can stop right away.
```

[Independent comparison](../../../skills/project-reassessment/references/independent-comparison.md) · [Investigate past events](../retrospective-and-rules/README.md) · [Preserve decisions](../manage-project-docs/README.md)

## Install and check

Look for `project-reassessment-v` on the [releases page](https://github.com/eddiez529/multi-harness/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/project-reassessment/`](../../../skills/project-reassessment/). Keep the whole folder together and confirm that a new session can discover and read `project-reassessment`.
