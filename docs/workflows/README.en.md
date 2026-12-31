# From assignment to acceptance

**English** · [简体中文](README.md)

One agent can deliver independently, or a team can work in parallel. All three modes use the same standard. The inputs, entry point, and outcome the user actually relies on determine what work and evidence are needed.

[Architecture](../architecture/README.en.md) · [Design decisions](../decisions/README.en.md) · [Work Charter T3](../skills/work-charter-t3/README.md) · [Standalone Work Charter](../skills/work-charter/README.md)

## Define the outcome

Confirm the requested result, version, environment, approved methods, and business constraints. For automation, identify the trigger, processing steps, quality checks, and consumer. Start with a representative path through the entire system so cross-module assumptions surface early.

**For staged delivery, start with the original decisions.** Check how the project actually uses anything the user asked you to reuse, which features will be off by default, and where a fallback source will take over. Before changing any commitment, explain the impact and ask the user to confirm each change.

Consider an export feature.

| Evidence | What it establishes | What remains open |
|---|---|---|
| A unit test produces the right bytes | Encoding and format conversion work for the given input | Does the actual application supply the same content? |
| Export completes through the agreed interface | The real call path can produce a file | Can the consumer read it with the intended field meanings, time zones, and units? |
| The target program imports it and reproduces a representative calculation | The complete path works for those inputs in that environment | Other formats, environments, and failure cases outside this check |

Manual correction can help isolate a defect. A corrected file cannot establish that the automation works. If the target environment or permission is unavailable, retain the available evidence and identify what remains unverified.

## Assign responsibility

Direct usually suits a one-off investigation, a single-step delivery, or a small, routine change exempt from independent review. Prefer a team if delivery spans modules and stages or you expect to need the same independent reviewer for several rounds. Choose Team to coordinate several workstreams. Choose Team+A for ongoing discussions about architecture. You and A agree on the direction and revisit the results in practice after each major stage. O coordinates delivery in either team mode. D proposes the stage plan. O checks dependencies and risks. Once they agree, work continues under the agreement. If O makes a material change, D verifies that the revision is feasible. Small tasks need no separate process documents.

Before reading a large set of materials, identify the questions that can be answered independently. For an export problem, one agent can check field definitions, another can trace the generator, and a third can check how the receiving application parses dates and amounts. Split the investigation when each agent has permission and tools to read the relevant sources and doing so saves time or context. The owner can usually look up a single field name faster.

Each investigator returns findings, source locations, and gaps. The owner checks the decisive sources and traces the same record through export and import. For example, the exporter writes 23:30 Beijing time without a time zone. The receiving application reads it as UTC and converts it to 07:30 the next day in Beijing. Both modules could pass their own format tests.

Work may split by module, but write scope also covers shared configuration, databases, interfaces, and external services. Give each overlap one writer. Reconcile commits, uncommitted work, and requests already sent at handoff. Installation, production deployment, external writes, and significant expense require authority covering those effects.

In T3, establish the role and permitted data scope, then [query candidates or verify the assignment](../../references/shared/routing-operations.md) for the current project. Check where tool and model constraints came from. Ordinary preferences affect only interchangeable new work. Retain existing authors, reviewers, and pauses.

## Introduce independent judgment at the right stage

**Design selection.** If an inexpensive test cannot settle a material disagreement, give models from different families the same goals and evidence and ask each for a proposal. When assessing a draft, give everyone the same revision and keep their first judgments independent. Focus on disagreements that could change the choice. Return decisions reserved to the user before implementation.

**Acceptance.** The author checks the normal path, a counterexample that exposes the original defect, and known affected callers. Ordinary reversible changes can be self-checked. Security, permissions, data protection, production effects, core behavior, project review requirements, and explicit user requests call for independent read-only review of a stable result.

The sender and R check participation separately. Anyone who drafted, integrated, or implemented a result is ineligible to review it independently. Under the [review criteria](../../skills/work-charter-t3/references/role-r.md#review-rubric), block affected actions when a real path through the system violates an agreed safeguard or commitment. If decisive evidence is missing, pause actions that depend on it and gather the evidence. Improvements can wait when reliable safeguards already cover the risk and all commitments still hold.

In either team mode, O receives review findings and corrects mistaken assignments. The user revises the overall plan with O in Team or with A in Team+A. D revises the stage plan with O. The original D handles implementation repairs until the scope transfers. The successor then takes responsibility. Keep the original author in the participation record.

In T3, an eligible standing R continues to handle follow-up reviews. A delegated follow-up review starts in a new session by default. To use the original reviewer again, ask explicitly and check the [conditions for reusing the thread](../../skills/work-charter-t3/references/t3-sessions.md#独立线程和子任务).

For the time zone issue above, export the same 23:30 record again. Read it back in the receiving application using Beijing time and confirm that it still shows 23:30 on the original date. If several export paths share the time zone conversion code, check the affected paths too. Reuse any evidence that remains valid.

## Retry, pause, and recovery

If the user allows one more attempt, stop when it is spent. If that attempt failed and the user later authorizes more work, the failure still counts in the current window. Pause on the third failure at the same condition even if an allowance remains.

Establish whether the previous action took effect. If it may already have succeeded, reconcile the original record before resubmitting. Restore visibility when the cause is unknown. Preserve irreversible, scarce, or expensive opportunities for their intended purpose.

- After two failures at the same acceptance condition, test the shared premise. A peripheral fix matters only if it addresses what blocked the outcome.
- After the third consecutive failure, pause related fixes, retries, and dispatches. [Review the incident](../../skills/work-charter-t3/references/retrospect.md#stop-report) and present evidence, remaining opportunities, and alternatives to the user. Stricter limits still apply.
- The party that obtained authorization manages it. O usually controls shared team resources. Internal retries and parallel tasks share the allowance. Register each attempt at the actual submission point when using the [ledger](../../routing/attempts.py). Split a loop into single steps if its consumption cannot be controlled.
- After explicit approval to resume, retain cumulative history and confirm the new scope. **Suppose the user authorized five attempts. Pause after the third failure. If the user approves resuming and the fourth attempt fails, pause again with one attempt left.** Renaming a task, changing worktrees, or replacing the owner adds no attempts. Independent authorized work can continue.

Even successful local repairs can leave delivery stalled. [Reassess the approach](../skills/project-reassessment/README.md) before expanding the effort. There is no need to wait for three failures.

## Handoff and completion

If only the rules have changed in a T3 project, ask to [refresh the rules](../../skills/work-charter-t3/references/team-handoff.md#先确认接续范围) (刷新规则). The current owner reads the relevant changes and keeps progress intact. When model preferences change, new independent tasks use the new policy. By default the original D finishes the current delivery and any repairs.

To replace D early, arrange a handoff at the next verifiable checkpoint. For an immediate switch, stop new assignments in that scope and check who is still writing and which requests have gone out. Transfer responsibility for writes and pending work before the successor continues. Reconcile uncertain external effects before resubmitting a request.

A new stage normally keeps the same team. To switch modes, prepare a checkpoint (形成 Checkpoint) and resume from it (从 Checkpoint 接续). A work handoff (工作转交) [combines both steps](../../skills/work-charter-t3/references/team-handoff.md). Preserve the goal, baseline, withdrawals, attempts, outstanding work and schedules. The incoming owner verifies that the outgoing team has stopped writing and confirms the scope before starting. After an interruption, check which steps already succeeded to avoid duplicating teams or requests.

If you also want the incoming team to assess the whole project under the new rules, explicitly ask for the combined handoff and assessment ([采纳新版并体检](../../skills/work-charter-t3/references/upgrade-and-assess.md#upgrade-assess)). The team takes over time-sensitive duties first and pauses routine new assignments. Once you confirm the assessment and the team updates the documents accordingly, it resumes authorized work that isn't on hold.

Review major milestones briefly. Unexpected resource use, user intervention to correct course, drift, or three consecutive failures calls for a [formal retrospective](../skills/retrospective-and-rules/README.md) covering both program behavior and the decisions made at the time. Fix preventable problems in the code or verification tool that owns them. Retain project knowledge using the [documentation guide](../skills/manage-project-docs/README.md). Obtain confirmation of material standing rule changes before the applicable review, distribution, and verification.
