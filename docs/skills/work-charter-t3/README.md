# Work Charter for T3 Code

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/work-charter-t3/SKILL.md) · [Versions](../../../release/README.md)

**Work Charter T3** is the protocol I use to organize multi-agent development in T3 Code. It works with Codex, Antigravity, Claude Code, OpenCode, and DeepSeek Harness (DSH) hosted by T3. Use it on its own or with the kit's [role selection and quota management](../../../references/shared/task-routing.md). For older standalone Codex installations, see the [historical guide](../work-charter/README.md).

Once every module has passed its tests, who integrates the pieces and checks the workflow the way a user would? I settle that question before dividing the work. The owner needs to know who is still editing the code, which requests have gone out, and which findings still need review.

## Three ways to work

Choose who you want to discuss the design with and who will be accountable for getting the result to its users.

| Arrangement | Responsibilities | When to use it |
|---|---|---|
| **Direct** | D investigates, implements, tests, repairs, and delivers. D can delegate bounded subtasks. | A small, routine change exempt from independent review, a one-off investigation, a single-step delivery, or a task for which you explicitly choose a two-phase model. |
| **Team** | O agrees on the overall plan with the user and coordinates assignments, integration, and acceptance. D proposes and revises the stage plan, confirms it with O, then implements, tests, and repairs the result. | Coordination and implementation need separate owners, or parallel work needs agreement on interfaces, write order, and the integration baseline. |
| **Team with Architect (Team+A)** | The user and A discuss the design. O owns delivery. D proposes and implements the stage plan. | You want to shape architectural decisions and leave everyday implementation to the team. |

Prefer Team or Team+A for work that spans modules and stages, or if you expect to need the same independent reviewer for several rounds. In all three modes, you can keep the project's independent reviewer **R** if they remain eligible. The impact of the change determines whether to request a review. Authors check ordinary reversible work. Core behavior, security, permissions, data protection, production effects, and explicit review requirements from the project or user call for independent review. Decisions and final acceptance reserved to the user stay with the user.

The [role guide](../../../skills/work-charter-t3/SKILL.md#role-index) covers the architect (A), coordinator (O), delivery owner (D), and independent reviewer (R). In Direct, D also checks the [duties specific to Direct](../../../skills/work-charter-t3/references/role-d.md#direct-mode).

In Team+A, A, O and the standing independent reviewer each work in their own top-level thread. O assigns D as needed. If the user makes a decision directly with O, O also shares it with A. A can point out a deviation and ask O to check it. Only O assigns work to D.

After each agreed major stage, O presents the results and the remaining gaps. A and the user revisit the original goal and decide what comes next. A positive review still leaves room for design changes. Existing permission to continue applies within its scope. A discussion that has yet to happen stays open.

Consider a change to backend retries, console status, and delivery verification for alerts. All three modules can pass their tests without proving that the recipient gets one notification. In Team, O arranges a [complete check](../../../skills/work-charter-t3/references/engineering-guardrails.md) covering both duplicate delivery after a timeout and accidental suppression of the next distinct event. Agree on that outcome before dividing the work.

Suppose the first release sends alerts only to you, and the next stage must support group chats. D proposes separating event ownership, delivery destinations, and viewing permissions. O checks that the first release includes the interface for group chats and that it neither receives nor stores group messages yet. The sender, retry queue, and recipient use [one shared definition](../../../skills/work-charter-t3/references/architecture-and-chassis.md#spine) of “the same event.” Trace one alert through all three to verify delivery. Before dropping or deferring an agreed interface, explain the impact and ask the user to decide on each change. Routine repairs within the plan need no further round of approval.

When the user needs to choose, explain the consequences first. “Some data is missing. I recommend pausing just this report and letting the others run. Fetching the missing data would use our last query today. Should we spend it on this report?” If the user has already chosen to pause it, simply report the outcome.

```text
$work-charter-t3
Update the alert service under our existing agreement. Verify delivery at a test recipient.
A timeout and retry should deliver the same event once. The next distinct event must still arrive.
If you split implementation, define the interface, write scopes, and integration owner.
Do not send messages to real users.
```

## Assignments across harnesses

O can coordinate from one harness and assign implementation and review to other authorized instances. Identify the required tools and permitted data recipients first. Then select a model based on demonstrated capability for the role, reasoning level, and available quota. All roles in either team mode and any independent R use a single model. A Direct delivery owner can also use an Orchestrator with separate planning and execution phases.

To find out whether the alert service sent the same notification twice, three agents can check separate sources. The sender’s log shows how many requests it made. Receipts show how many notifications arrived. The design record tells us which fields define “the same event.” For a first pass, use lightweight agents with the necessary access to locate records in parallel and flag contradictions or gaps. The owner checks the original evidence against the same event ID. If design revisions conflict, use deeper analysis to establish which decision still applies.

When the user names a model, instance or reasoning level, skip automatic ranking and the default candidate list. [Check the registered instance, full model ID and billing pool](../../../references/shared/task-routing.md#明确指定与自动选型). Ask for approval if the combination is unregistered or metered. Fill in missing details from a unique registration and ask if several match. Permissions, host capabilities, reviewer independence, existing bindings and pauses still apply. Otherwise, use the project's current routing policy. Before sending more work to an existing thread, check its model, reasoning level, and eligibility for the role it actually performs. A standalone installation uses the host’s available capabilities and the user’s agreements.

Under the [public policy](../../../routing/policy.toml), Astra defaults to XHigh when O regularly makes complex technical decisions. You can request Max explicitly for that role. If you manually switch a routine coordinator to Max, you can still talk to it in the same session. An automatic follow-up assignment from another thread will fail the eligibility check for routine coordination.

Three details matter in parallel work.

- **Workspace.** A separate worktree starts from a specified commit. Supply a complete, controlled snapshot when work depends on uncommitted changes. R needs to see the same version as the sender, including new files.
- **Write scope.** Give one party write access to any overlapping code, configuration, or data at a time. If two delivery owners need to change the same interface, agree on the contract and the integration owner first. Even in separate worktrees, two tasks may share a delivery queue or the last authorized retry. Agents can read logs in parallel while one owner coordinates any resend.
- **Reporting.** Distinguish a queued request, a completed thread, and an accepted result. Choose one return path per task and check the artifacts, verification records, and remaining gaps.

[Threads and workspaces](../../../skills/work-charter-t3/references/t3-sessions.md) · [Agreement template](../../../skills/work-charter-t3/assets/work-charter.md) · [Optional routing policy](../../../references/shared/task-routing.md)

## Design alternatives and independent review

If retries can produce duplicate alerts, should the sender keep a record of each request, or should the recipient detect duplicate events? Before spending more time on either option, ask models from different families to compare them independently.

In Team+A, the user decides when to invite additional design proposals and can specify the models and reasoning levels. Before returning to a contributor, check the original assignment and its parent thread. Keep the rationale and dissent when changing modes. A and the other design contributors cannot become O.

| Request in T3 | Default arrangement |
|---|---|
| Compare proposals (方案竞争) | Obtain two independent designs. If the lead is running a qualifying flagship model at the required reasoning level and has written a proposal before seeing anyone else’s, invite one other family. Otherwise, invite both. |
| Three-way comparison (三旗舰方案竞争) | Compare the existing draft with two independent assessments. For a draft led by GPT, for example, ask Gemini and Claude to assess it separately. Without a draft, the qualified lead must write an independent proposal before seeing the other two. Otherwise, request three independent proposals. |
| Fresh independent comparison (三旗舰独立方案竞争) | The lead coordinates and synthesizes. By default, three model families start fresh sessions. Ask for original designs or say “Have all three assess the current draft independently.” |

Set the question, constraints, and acceptance criteria first. For critique, provide the same revision and decision context to everyone. For original designs, preserve confirmed requirements and keep earlier drafts and assessments out of the initial round. Identify any missing perspectives if a required model is unavailable. Comparing proposals grants no additional implementation authority.

When the user adds a constraint, the original author can revise their proposal if the host supports it. You can also go back to the thread that delegated the assessment and ask, “Have the same two reviewers check the revised draft separately. If the alert arrived but the acknowledgment was lost, would a retry send the user a second alert?”

Once the previous round is complete, each reviewer can assess the same revision in their original thread if the host supports it and the thread still qualifies. Neither sees the other’s comments from this round. Naming the same models alone doesn’t guarantee you’ll get the same threads.

Use fresh sessions for a new independent assessment of the combined draft. A contributor to the design remains ineligible to formally review it even after switching threads.

### What the reviewer checks

Identify the stable revision and the main risk. In the alert console, a retry that writes two records is a code issue. Whether users can tell “sent” from “delivered” and avoid acting on the wrong status is a user experience issue.

Under the kit’s policy, when quota constraints are comparable, choose a model with strong defect detection for code. For design and user experience, favor a different family from the one that led the work. The sender and R independently check participation records. User instructions, existing assignments, and required specialist reviews take precedence.

From the first review, R uses the [same criteria](../../../skills/work-charter-t3/references/role-r.md#review-rubric) to explain how each problem can occur, whether existing safeguards prevent it, and which actions it affects.

- **Block the affected action.** If the actual workflow can send an alert to an unauthorized recipient, pause the affected deliveries as soon as you confirm the risk, even if it is rare. Apply the same rule to any other unmet acceptance criterion.
- **Gather more evidence.** The sender's log alone may leave it unclear whether the receiving system treats a failure as a success. Pause actions that depend on the answer and check the receiving system. Missing evidence alone does not count as a product failure.
- **Defer the improvement.** An internal check can go on the backlog if the malformed input falls outside the agreed scope, every actual entry point rejects it, the receiving system handles it safely, and all other commitments still hold.

If the first review ends early, R lists what remains unchecked. On follow-up, R checks the fix, affected consumers even if their code stayed the same, evidence that no longer holds, and anything left unchecked. If the primary reviewer missed a path with serious consequences, a second independent reviewer may check that path once with authorization. After the repair, the primary reviewer verifies it using the reported reproduction steps.

D submits work in Direct. O coordinates reviews in both team modes. R checks both whether the plan meets the user's original goal and whether the result meets the plan. A reviewer who only inspected a stable proposal and raised counterexamples may remain eligible. Anyone who helped design, revise, or select the approach cannot review that work independently. The original author handles repairs until responsibility transfers, and the successor then handles the transferred scope.

- **Standing R.** Reuse the agreed review thread if the reviewer is still eligible. A new standing reviewer thread requires user authorization. The handoff section below explains what a full transfer authorizes.
- **Delegated R.** A follow-up review starts in a new session by default. To request the original reviewer, say “Have the reviewer who found the issue check this fix.” The owner checks the [conditions for reusing the thread](../../../skills/work-charter-t3/references/t3-sessions.md#独立线程和子任务). Both the sender and R confirm that R is still independent. If the user authorized only one check, another round needs approval.

[Checking participation on both sides](../../../skills/work-charter-t3/references/coordination-and-recovery.md#check-reviewer-participation) · [Proposal selection](../../../references/shared/task-routing.md#方案竞争)

### Shared infrastructure

Before changing shared permissions, check who can make the change and which steps depend on a reply. Report the outcome under the original change. When the service owner sees a change without a matching handoff, first check whether testing or delivery is still in progress, then follow up according to the impact.

When connecting to a service or testing recovery, compare the project's actual dependencies with recent changes. A read-only `设施交接检查` inquiry sends no messages. Verify notification, execution and acceptance separately. See [shared infrastructure handoffs](../../../skills/work-charter-t3/references/plan-and-allocation.md#共享设施交接).

Suppose you ask whether backups can still be restored after an upgrade. A successful sign-in proves only that sign-in works. Keep the question, reply and outstanding recovery check together in the original task. When either team changes hands, pass on what remains open and who will follow up. For a simple notification, the agreed proof of delivery is enough.

## Long-running work and stopping conditions

Persistent sessions retain their goals, authority, and stopping conditions. At each milestone, check what has changed for the final user. If peripheral improvements keep passing but the main workflow is still blocked, revisit the approach and its assumptions.

Track work returned for revision separately from failed acceptance checks. If several reviewers report the same unmet criterion in one round, count one failure. A different trigger for the same failure leaves the count intact. When a finding affects whether to continue, explain the cost of another fix and verification.

Whoever obtained an authorization manages the remaining allowance and its transfer. O usually controls shared team resources. Count attempts against the same acceptance condition across threads, parallel tasks, and internal retries. Restore visibility before retrying an opaque failure. After two consecutive failures, test shared assumptions. After a third, pause related repairs, retries, and assignments, review the incident, and ask the user to decide. **If the user approves resuming after the third failure, pause again after each further failure until that same condition passes.** Intervene earlier when chances are scarce or consequences significant.

[Coordination and recovery](../../../skills/work-charter-t3/references/coordination-and-recovery.md) · [Reassessment](../project-reassessment/README.md) · [Retrospectives](../retrospective-and-rules/README.md)

## Replacing a team

Choose the request that matches what you want to change.

- **New rules, same team.** Ask to [refresh the rules](../../../skills/work-charter-t3/references/team-handoff.md#先确认接续范围) (刷新规则). You can usually do this without compacting the conversation first. The owner checks the installed instructions, Skills, and references and explains what changes for the next step and what has yet to take effect. Assignments, progress, and completed reviews stay in place. Rereading an outdated installation cannot upgrade it.
  You can also ask to “compact first, then refresh” (先压缩再刷新). If only the user can trigger compaction, the owner explains how. After compaction, [recover](../../../skills/work-charter-t3/references/maintain-and-recover.md#recover) the complete required material within the allowed scope, then finish any interrupted refresh. A completed refresh still stands.
- **A new subscription preference.** By default it applies to the next new task. The original D finishes the current deliverable and repairs. You can ask to change D at the next checkpoint or immediately. For an immediate switch, stop new assignments in that scope, check background writes and outstanding requests, and transfer responsibility before the successor continues.
- **Still deciding whether to replace anyone?** Request an assessment (接续评估) based on the current team's work and the needs of the next stage.
- **Replacing one lead.** Replacing A ends the use of A’s original proposal contributors. O and D can continue. Replacing O means assigning new delivery agents. A can stay. Keep an eligible independent top-level R whenever reachable.
- **Changing modes.** Move directly between any two modes. Close out the old arrangement and set up the necessary new roles. Assign a new D even on the first move from Direct to a team. A return to Direct also starts with a new D.

| Request | What the owner does |
| --- | --- |
| Prepare a checkpoint (形成 Checkpoint) | Check recent decisions and withdrawals, match work to the corresponding records and report where writing has stopped and what remains open. Stop there if this is the entire request. |
| Resume from a checkpoint (从 Checkpoint 接续) | Check whether someone has already taken over and which roles exist. Verify the workspace, transferred scope and unresolved effects. Confirm responsibility and fill only the gaps. |
| Hand over the work (工作转交) | Complete both steps. Keep the current mode unless the user requests a change. |
| Hand over the work and assess the project under the new rules ([采纳新版并体检](../../../skills/work-charter-t3/references/upgrade-and-assess.md#upgrade-assess)) | Use this only when you explicitly want both a handoff under the new rules and a full project assessment. An ordinary handoff, a rules refresh, a standalone health check, or a question about usage won't trigger it. The request does not install an update. |

For this combined request, the outgoing team hands over results and risks and keeps its self-assessment separate. The incoming team first confirms who will handle time-sensitive duties and pending requests, and pauses routine new assignments. It checks the actual results independently before reading the outgoing team's assessment. If required reading and the assessment cannot be separated, the team still reads all required material and explains how this limits its judgment.

You receive a one-page assessment covering project direction, the capabilities you agreed to preserve, consistency of results across steps, who drafts and records each document, and any permissions or responsibilities still to confirm. Once you confirm the assessment, the team updates the documents to reflect your decisions, then resumes authorized work that isn't on hold. Stages already approved and underway need no fresh approval.

A fixed model in a project guide might reflect a user decision or an old default. Check its source before selecting a successor so a stale template cannot preselect its own replacement. Retire confirmed obsolete defaults from use. Preserve data isolation and production safeguards while their basis is uncertain. Substantive changes to standing rules require separate confirmation.

### Switching computers

You might say, “Prepare a checkpoint. I'll continue from home.” Suppose a request to cancel a scheduled send is still pending. If the message will go out unless someone intervenes before a deadline, make sure the risk has passed or someone can act in time before you disconnect.

On the other computer, try “Resume from the checkpoint in Team and check what happened to the last request first.” The incoming owner checks both the code and the matching records. Check the receipt for a timed-out request before considering a retry. Previous attempts, withdrawals and unresolved review objections carry over. Authorized local fixes can proceed even without permission to send.

The two computers can be online at different times. A checkpoint alone cannot move files or prevent two offline computers from writing at once. Resolve unclear ownership first. If you use T3 Connect to control the same development machine, the existing team can continue. See [handoff steps](../../../skills/work-charter-t3/references/team-handoff.md) and [resuming existing work](../../../skills/work-charter-t3/references/t3-sessions.md#session-recovery).

## Documentation and setup

In Team+A, A writes the overall plan. During delivery, O commits A's final text verbatim to Git before assigning any affected work and records the plan revision in the working agreement. O maintains progress and handoff records and drafts the project's `AGENTS.md`. A checks the draft for instructions that apply only to the coordinator, without editing the text. When independent review is required, A checks the draft first, then R reviews it. If the review leads to edits, A rechecks the changed lines before O saves the file. Standing rules still require the user's confirmation of their exact wording and scope.

D maintains module contracts and test evidence. R reviews the documents without editing them. See [who drafts and records each document](../../../skills/work-charter-t3/references/plan-and-allocation.md#同一次交付维护文档) for the other modes. A request for historical evidence, reassessment, or a retrospective alone grants no permission to change the project. See [commands](../../commands.md) and [setup](../../getting-started/README.md).
