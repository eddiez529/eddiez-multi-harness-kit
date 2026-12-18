# From assignment to acceptance

**English** · [简体中文](README.md)

One agent can deliver independently, or a team can work in parallel. Both arrangements use the same standard. The inputs, entry point, and outcome the user actually relies on determine what work and evidence are needed.

[Architecture](../architecture/README.en.md) · [Design decisions](../decisions/README.en.md) · [Work Charter T3](../skills/work-charter-t3/README.md) · [Standalone Work Charter](../skills/work-charter/README.md)

## Define the outcome

Confirm the requested result, version, environment, approved methods, and business constraints. For automation, identify the trigger, processing steps, quality checks, and consumer. Start with a representative path through the entire system so cross-module assumptions surface early.

Consider an export feature.

| Evidence | What it establishes | What remains open |
|---|---|---|
| A unit test produces the right bytes | Encoding and format conversion work for the given input | Does the actual application supply the same content? |
| Export completes through the agreed interface | The real call path can produce a file | Can the consumer read it with the intended field meanings, time zones, and units? |
| The target program imports it and reproduces a representative calculation | The complete path works for those inputs in that environment | Other formats, environments, and failure cases outside this check |

Manual correction can help isolate a defect. A corrected file cannot establish that the automation works. If the target environment or permission is unavailable, retain the available evidence and identify what remains unverified.

## Assign responsibility

Use Direct when one owner can investigate, implement, verify, and repair. Use Team when different threads coordinate and implement the work. O defines priorities, interfaces, integration, and overall acceptance. Each D owns an agreed result. Reuse valid agreements and avoid introducing separate process documents for small tasks.

Work may split by module, but write scope also covers shared configuration, databases, interfaces, and external services. Give each overlap one writer. Reconcile commits, uncommitted work, and requests already sent at handoff. Installation, production deployment, external writes, and significant expense require authority covering those effects.

In T3, establish the role and permitted data scope, then [query candidates or verify the assignment](../../references/shared/routing-operations.md) for the current project. Check where tool and model constraints came from. Ordinary preferences affect only interchangeable new work. Retain existing authors, reviewers, and pauses.

## Introduce independent judgment at the right stage

**Design selection.** For a material disagreement that a cheap test cannot settle, give different model families the same facts and preserve their initial independent conclusions. Focus discussion on conditions that could change the choice. Resolve decisions reserved to the user before implementation.

**Acceptance.** The author checks the normal path, a counterexample that exposes the original defect, and known affected callers. Ordinary reversible changes can be self-checked. Security, permissions, data protection, production effects, core behavior, project review requirements, and explicit user requests call for independent read-only review of a stable result.

The sender and R check participation separately. Anyone who drafted, combined, or implemented a design cannot review that same result. Return design findings to O and implementation findings to the actual author. Reuse valid evidence on follow-up and check whether the fix introduced a new condition or invalidated an earlier conclusion.

## Retry, pause, and recovery

Establish whether the previous action took effect. If it may already have succeeded, reconcile the original record before resubmitting. Restore visibility when the cause is unknown. Preserve irreversible, scarce, or expensive opportunities for their intended purpose.

- After two failures at the same acceptance condition, test the shared premise. A peripheral fix matters only if it addresses what blocked the outcome.
- After the third consecutive failure, pause related fixes, retries, and dispatches. Review the incident and present evidence, remaining opportunities, and alternatives to the user. Stricter limits still apply.
- The party that obtained authorization manages it. O usually controls shared team resources. Internal retries and parallel tasks share the allowance. Register each attempt at the actual submission point when using the [ledger](../../routing/attempts.py). Split a loop into single steps if its consumption cannot be controlled.
- After explicit approval to resume, retain cumulative history and confirm the new scope. Renaming a task, changing worktrees, or replacing the owner adds no attempts. Independent authorized work can continue.

Even successful local repairs can leave delivery stalled. [Reassess the approach](../skills/project-reassessment/README.md) before expanding the effort. There is no need to wait for three failures.

## Handoff and completion

A routine handoff retains the goal, version, applicable decisions, consumed resources, unresolved effects, and next check. The successor compares the record with primary evidence and the runtime. Keep verification that still applies. A full team replacement uses a [two-turn handoff](../../skills/work-charter-t3/references/team-handoff.md), starting with read-only reconciliation and followed by explicit transfer and acknowledgment.

Review major milestones briefly. Unexpected resource use, user intervention to correct course, drift, or three consecutive failures calls for a [formal retrospective](../skills/retrospective-and-rules/README.md) covering both program behavior and the decisions made at the time. Fix preventable problems in the code or verification tool that owns them. Retain project knowledge using the [documentation guide](../skills/manage-project-docs/README.md). Obtain confirmation of material standing rule changes before the applicable review, distribution, and verification.
