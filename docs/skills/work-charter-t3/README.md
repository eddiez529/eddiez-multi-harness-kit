# Work Charter for T3 Code

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/work-charter-t3/SKILL.md) · [Versions](../../../release/README.md)

**Work Charter T3** is the protocol I use to organize multi-agent development in T3 Code. It works with Codex, Antigravity, Claude Code, OpenCode, and DeepSeek Harness (DSH) hosted by T3. Use it on its own or with the kit's [role selection and quota management](../../../references/shared/task-routing.md). For older standalone Codex installations, see the [historical guide](../work-charter/README.md).

Once every module has passed its tests, who integrates the pieces and checks the workflow the way a user would? I settle that question before dividing the work. The owner needs to know who is still editing the code, which requests have gone out, and which findings still need review.

## Direct and Team

The choice depends on whether coordination and delivery belong to the same owner.

| Arrangement | Responsibilities | When to use it |
|---|---|---|
| **Direct** | D investigates, implements, tests, repairs, and delivers. D can delegate bounded subtasks. | One owner can follow the change all the way through acceptance, even across files or modules. |
| **Team** | O agrees on the overall plan with the user and coordinates assignments, integration, and acceptance. D proposes and revises the stage plan, confirms it with O, then implements, tests, and repairs the result. | Coordination and implementation need separate owners, or parallel work needs agreement on interfaces, write order, and the integration baseline. |

Both arrangements support an independent reviewer **R**. Authors check ordinary reversible work. Core behavior, security, permissions, data protection, production effects, and explicit review requirements call for independent review. Decisions and final acceptance reserved to the user stay with the user.

Consider a change to backend retries, console status, and delivery verification for alerts. All three modules can pass their tests without proving that the recipient gets one notification. In Team, O arranges a complete check covering both duplicate delivery after a timeout and accidental suppression of the next distinct event. Agree on that outcome before dividing the work.

Suppose the first release sends private alerts to the user, with group delivery planned for a later release. D proposes separating event ownership, delivery destinations, and viewing permissions. O checks that the design can support groups later and that the current release will neither collect nor store group messages. They agree to enable only private messages now. Group delivery and menu actions can wait. Routine repairs within the plan need no further round of approval.

When the user needs to choose, explain the consequences first. “Some data is missing. I recommend pausing just this report and letting the others run. Fetching the missing data would use our last query today. Should we spend it on this report?” If the user has already chosen to pause it, simply report the outcome.

```text
$work-charter-t3
Update the alert service under our existing agreement. Verify delivery at a test recipient.
A timeout and retry should deliver the same event once. The next distinct event must still arrive.
If you split implementation, define the interface, write scopes, and integration owner.
Do not send messages to real users.
```

## Assignments across harnesses

O can coordinate from one harness and assign implementation and review to other authorized instances. Identify the required tools and permitted data recipients first. Then select a model based on demonstrated capability for the role, reasoning level, and available quota. Each Team role and any independent R uses a single model. A Direct delivery owner can also use an Orchestrator with separate planning and execution phases.

To find out whether the alert service sent the same notification twice, three agents can check separate sources. The sender’s log shows how many requests it made. Receipts show how many notifications arrived. The design record tells us which fields define “the same event.” For a first pass, use lightweight agents with the necessary access to locate records in parallel and flag contradictions or gaps. The owner checks the original evidence against the same event ID. If design revisions conflict, use deeper analysis to establish which decision still applies.

When the user specifies a model, instance or reasoning level in the project, use known defaults for missing fields and skip automatic selection and its candidate list. Permissions, host capabilities, reviewer independence, existing bindings and pauses still apply. Otherwise, use the project's current routing policy. Before sending more work to an existing thread, check its model, reasoning level, and eligibility for the role it actually performs. A standalone installation uses the host’s available capabilities and the user’s agreements.

Under the [public policy](../../../routing/policy.toml), Astra defaults to XHigh when O regularly makes complex technical decisions. You can request Max explicitly for that role. If you manually switch a routine coordinator to Max, you can still talk to it in the same session. An automatic follow-up assignment from another thread will fail the eligibility check for routine coordination.

Three details matter in parallel work.

- **Workspace.** A separate worktree starts from a specified commit. Supply a complete, controlled snapshot when work depends on uncommitted changes. R needs to see the same version as the sender, including new files.
- **Write scope.** Give one party write access to any overlapping code, configuration, or data at a time. If two delivery owners need to change the same interface, agree on the contract and the integration owner first. Even in separate worktrees, two tasks may share a delivery queue or the last authorized retry. Agents can read logs in parallel while one owner coordinates any resend.
- **Reporting.** Distinguish a queued request, a completed thread, and an accepted result. Choose one return path per task and check the artifacts, verification records, and remaining gaps.

[Threads and workspaces](../../../skills/work-charter-t3/references/t3-sessions.md) · [Agreement template](../../../skills/work-charter-t3/assets/work-charter.md) · [Optional routing policy](../../../references/shared/task-routing.md)

## Design alternatives and independent review

If retries can produce duplicate alerts, should the sender keep a record of each request, or should the recipient detect duplicate events? Before spending more time on either option, ask models from different families to compare them independently.

| Request in T3 | Default arrangement |
|---|---|
| Compare proposals (方案竞争) | Obtain two independent designs. If the lead is running a qualifying flagship model at the required reasoning level and has written a proposal before seeing anyone else’s, invite one other family. Otherwise, invite both. |
| Three-way comparison (三方方案竞争) | Compare the existing draft with two independent assessments. For a draft led by GPT, for example, ask Gemini and Claude to assess it separately. |
| Fresh independent comparison (独立方案竞争) | The lead coordinates and synthesizes. By default, three model families start fresh sessions. Ask for original designs or say “Have all three assess the current draft independently.” |

Set the question, constraints, and acceptance criteria first. For critique, provide the same revision and decision context to everyone. For original designs, preserve confirmed requirements and keep earlier drafts and assessments out of the initial round. Identify any missing perspectives if a required model is unavailable. Comparing proposals grants no additional implementation authority.

When the user adds a constraint, the original author can revise their proposal if the host supports it. You can also go back to the thread that delegated the assessment and ask, “Have the same two reviewers check the revised draft separately. If the alert arrived but the acknowledgment was lost, would a retry send the user a second alert?”

Once the previous round is complete, each reviewer can assess the same revision in their original thread if the host supports it and the thread still qualifies. Neither sees the other’s comments from this round. Naming the same models alone doesn’t guarantee you’ll get the same threads.

Use fresh sessions for a new independent assessment of the combined draft. A contributor to the design remains ineligible to formally review it even after switching threads.

### What the reviewer checks

Identify the stable revision and the main risk. In the alert console, a retry that writes two records is a code issue. Whether users can tell “sent” from “delivered” and avoid acting on the wrong status is a user experience issue.

Under the kit’s policy, when quota constraints are comparable, choose a model with strong defect detection for code. For design and user experience, favor a different family from the one that led the work. The sender and R independently check participation records. User instructions, existing assignments, and required specialist reviews take precedence.

Starting with the first review, R should explain how a problem can occur, what safeguards already apply, the likely impact, and whether acceptance requires a fix now. If every entry point rejects an invalid parameter, improving an internal check can go on the backlog. A real path that sends an alert to the wrong recipient can block delivery even if it rarely occurs.

If the primary reviewer missed a path with serious consequences, a second independent reviewer may check that path once with authorization. After the repair, the primary reviewer verifies it using the reported reproduction steps.

D submits work in Direct. O coordinates reviews in Team. R checks both whether the plan meets the user's original goal and whether the result meets the plan. A reviewer who only inspected a stable proposal and raised counterexamples may remain eligible. Anyone who helped design, revise, or select the approach cannot review that work independently. The original author handles repairs until responsibility transfers, and the successor then handles the transferred scope.

- **Standing R.** Reuse the agreed review thread if the reviewer is still eligible. A new standing reviewer thread requires user authorization. The handoff section below explains what a full transfer authorizes.
- **Delegated R.** A follow-up review starts in a new session by default. To request the original reviewer, say “Have the reviewer who found the issue check this fix.” The owner checks the [conditions for reusing the thread](../../../skills/work-charter-t3/references/t3-sessions.md#独立线程和子任务). Both the sender and R confirm that R is still independent. If the user authorized only one check, another round needs approval.

[Checking participation on both sides](../../../skills/work-charter-t3/references/coordination-and-recovery.md#check-reviewer-participation) · [Proposal selection](../../../references/shared/task-routing.md#方案竞争)

### Shared infrastructure

Before changing shared permissions, check who can make the change and which steps depend on a reply. Report the outcome under the original change. When the service owner sees a change without a matching handoff, first check whether testing or delivery is still in progress, then follow up according to the impact.

When connecting to a service or testing recovery, compare the project's actual dependencies with recent changes. A read-only `设施交接检查` inquiry sends no messages. Verify notification, execution and acceptance separately. See [shared infrastructure handoffs](../../../skills/work-charter-t3/references/plan-and-allocation.md#共享设施交接).

Suppose you ask whether backups can still be restored after an upgrade. A successful sign-in proves only that sign-in works. Keep the question, reply and outstanding recovery check together in the original task. When either team changes hands, pass on what remains open and who will follow up. For a simple notification, the agreed proof of delivery is enough.

## Long-running work and stopping conditions

Persistent sessions retain their goals, authority, and stopping conditions. At each milestone, check what has changed for the final user. If peripheral improvements keep passing but the main workflow is still blocked, revisit the approach and its assumptions.

Reviewers distinguish what they reproduced from what users can encounter and explain the consequences of leaving a problem unresolved. A new trigger for the same problem still counts against the original acceptance condition. When a finding changes the decision to continue, weigh the cost of fixing and verifying it. Routine improvements can wait.

Whoever obtained an authorization manages the remaining allowance and its transfer. O usually controls shared team resources. Count attempts against the same acceptance condition across threads, parallel tasks, and internal retries. Restore visibility before retrying an opaque failure. After two consecutive failures, test shared assumptions. After a third, pause related repairs, retries, and assignments, review the incident, and ask the user to decide. Intervene earlier when chances are scarce or consequences significant.

[Coordination and recovery](../../../skills/work-charter-t3/references/coordination-and-recovery.md) · [Reassessment](../project-reassessment/README.md) · [Retrospectives](../retrospective-and-rules/README.md)

## Replacing a team

Choose the request that matches what you want to change.

- **New rules, same team.** Ask to refresh the rules (刷新规则). You can usually do this without compacting the conversation first. The owner checks the installed instructions, Skills, and references and explains what changes for the next step and what has yet to take effect. Assignments, progress, and completed reviews stay in place. Rereading an outdated installation cannot upgrade it.
  You can also ask to “compact first, then refresh” (先压缩再刷新). If only the user can trigger compaction, the owner explains how. After compaction, [recover](../../../skills/work-charter-t3/references/maintain-and-recover.md#recover) the complete required material within the allowed scope, then finish any interrupted refresh. A completed refresh still stands.
- **A new subscription preference.** By default it applies to the next new task. The original D finishes the current deliverable and repairs. You can ask to change D at the next checkpoint or immediately. For an immediate switch, stop new assignments in that scope, check background writes and outstanding requests, and transfer responsibility before the successor continues.
- **A new owner or team.** Give the current O an explicit work handoff request (工作转交) to start the steps below. Replacing only O preserves the rest of the agreement. Direct work transfers to a single successor and stays Direct.

| Stage | Outgoing O | Incoming O |
|---|---|---|
| Preparation | Check selection constraints before launch. Record the worktree, uncommitted changes, active work, authority, and reviews. | Start in a separate thread using the handoff and primary evidence. |
| First turn | Keep responsibility and reconcile new results as they arrive. | Inspect the checkout, runtime, and relevant rules read-only. Report what can transfer and what remains uncertain. |
| Transfer | Stop writing and authorizing resource use within the transferred scope. Specify when ownership changes and what the old team retains. | Acknowledge the explicit transfer and any exceptions. Check the opening summary, responsibilities, next action and schedule ownership so the project no longer says the handoff is pending. |
| Second turn | Verify acceptance of the handoff and collect outstanding results from existing subtasks. | Assess current rules and direction, organize D and independent R for new work, and resume the first unfinished authorized action. |

A fixed model in a project guide might reflect a user decision or an old default. The outgoing O must check before creating the successor thread so a stale template cannot preselect its own replacement. Retire confirmed obsolete defaults from use. Preserve data isolation and production safeguards while their basis is uncertain. Substantive changes to standing rules require separate confirmation.

Schedules, outstanding requests, and cumulative consumption stay with the work. The original parent thread closes out its own subagents. The incoming O assigns further implementation after the transfer of write responsibility. If the assigned standing R is still eligible, they finish any pending reviews.

### Requesting a handoff

You can simply tell the current O “工作转交” or specify the scope more precisely.

```text
Hand the work over to a new coordinator. Have the incoming O discuss the next
phase with me first. Keep pending follow-up reviews with the original R.
```

A full transfer authorizes direct coordination between the outgoing and incoming owners. The new O assigns D as work arises. Reuse an eligible independent top-level R first. The request authorizes creating a new top-level R only if ongoing review is necessary and no suitable reviewer is available. Replacing only O keeps the team the same size. Asking whether a handoff would help starts a discussion.

See the [nine steps for team replacement](../../../skills/work-charter-t3/references/team-handoff.md) and [resuming existing work](../../../skills/work-charter-t3/references/t3-sessions.md#session-recovery).

## Documentation and setup

Delivery includes the [current plan and decision history](../../../skills/work-charter-t3/references/plan-and-allocation.md). Requests for historical evidence, reassessment or a retrospective can stand alone. See [commands](../../commands.md) and [setup](../../getting-started/README.md).
