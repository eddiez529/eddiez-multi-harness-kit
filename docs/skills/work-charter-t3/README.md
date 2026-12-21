# Work Charter for T3 Code

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/work-charter-t3/SKILL.md) · [Versions](../../../release/README.md)

**Work Charter T3** is the protocol I use to organize multi-agent development in T3 Code. It works with Codex, Antigravity, Claude Code, OpenCode, and DeepSeek Harness (DSH) hosted by T3. Use it on its own or with the kit's [role selection and quota management](../../../references/shared/task-routing.md). For Codex outside T3, use [Work Charter](../work-charter/README.md).

Dividing a task by module makes it easy for each agent to explain what it changed and which tests passed. It can also leave the integrated result without an owner. Projects that run for months have another problem. Write access, pending reviews, and quota already spent must survive a change of team.

**Several threads can contribute to one deliverable. Someone still has to own the result.** This agreement covers assignments, write access, acceptance, and handoff together.

## Direct and Team

The choice depends on whether coordination and delivery belong to the same owner.

| Arrangement | Responsibilities | When to use it |
|---|---|---|
| **Direct** | D investigates, implements, tests, repairs, and delivers. D can delegate bounded subtasks. | One owner can follow the change all the way through acceptance, even across files or modules. |
| **Team** | O owns the plan, assignments, integration, and overall acceptance. One or more delivery owners (D) implement, test, and repair their parts. | Coordination and implementation need separate owners, or parallel work needs agreement on interfaces, write order, and the integration baseline. |

Both arrangements support an independent reviewer **R**. Authors check ordinary reversible work. Core behavior, security, permissions, data protection, production effects, and explicit review requirements call for independent review. Decisions and final acceptance reserved to the user stay with the user.

Consider a change to backend retries, console status, and delivery verification for alerts. All three modules can pass their tests without proving that the recipient gets one notification. In Team, O arranges a complete check covering both duplicate delivery after a timeout and accidental suppression of the next distinct event. Agree on that outcome before dividing the work.

```text
$work-charter-t3
Update the alert service under our existing agreement. Verify delivery at a test recipient.
A timeout and retry should deliver the same event once. The next distinct event must still arrive.
If you split implementation, define the interface, write scopes, and integration owner.
Do not send messages to real users.
```

## Assignments across harnesses

O can coordinate from one harness and assign implementation and review to other authorized instances. Identify the required tools and permitted data recipients first. Then select a model based on demonstrated capability for the role, reasoning level, and available quota. Each Team role and any independent R uses a single model. A Direct delivery owner can also use an Orchestrator with separate planning and execution phases.

With the suite installed, query the current project for each new assignment, launch, and continuation. Use eligible candidates for new work. For repairs or follow-up review, verify the original assignment and current eligibility. Subscription preferences leave active work in place. A standalone installation uses the host's available capabilities and the user's agreements.

Three details matter in parallel work.

- **Workspace.** A separate worktree starts from a specified commit. Supply a complete, controlled snapshot when work depends on uncommitted changes. R needs to see the same version as the sender, including new files.
- **Write scope.** Give one party write access to any overlapping code, configuration, or data at a time. If two delivery owners need to change the same interface, agree on the contract and the integration owner first.
- **Reporting.** Distinguish a queued request, a completed thread, and an accepted result. Choose one return path per task and check the artifacts, verification records, and remaining gaps.

[Threads and workspaces](../../../skills/work-charter-t3/references/t3-sessions.md) · [Agreement template](../../../skills/work-charter-t3/assets/work-charter.md) · [Optional routing policy](../../../references/shared/task-routing.md)

## Design alternatives and independent review

Compare proposals when choosing a direction. If a consequential trade-off remains unresolved, successive fixes leave the outcome unchanged, or the next experiment is costly, seek independent judgments before committing more resources. Give different model families the same facts, constraints, and criteria. When they agree, check for a shared untested assumption. Comparing designs grants no additional implementation authority.

In T3, `方案竞争` normally asks for two independent proposals. A qualified lead can contribute one before seeing the others. `三方方案竞争` adds two independent critiques to an existing draft. `独立方案竞争` normally brings in three fresh contributors. Specify whether they should critique the same revision or develop solutions from the original problem.

Suppose an agent has traced the full call chain and the user adds a new constraint. If the host supports it, ask the original agent to continue the analysis and explain which conclusions change. For an independent attempt to disprove a proposal, choose someone who had no part in it. A fresh session can reduce the influence of earlier conclusions, but it cannot erase a contributor’s role in the design or implementation.

Formal review covers a stable design, implementation, or integrated result. The sender checks who designed, combined, and implemented it. R independently checks that history before accepting. **An agent that wrote no code may still have authored the design.** The resolver can only check the participants it was given.

D submits work in Direct. O coordinates submissions in Team. Reuse a suitable independent review thread, send fixes to the author or the successor for transferred work, and return to the original R for follow-up if still eligible. Obtain user approval before creating a standing reviewer thread. A full handoff request includes that approval only for a continuing need with no suitable reviewer. At equal quota pressure, prioritize defect detection for code and a different family for design or experience. Explicit assignments and specialist review requirements take precedence.

[Checking participation on both sides](../../../skills/work-charter-t3/references/coordination-and-recovery.md#check-reviewer-participation) · [Proposal selection](../../../references/shared/task-routing.md#方案竞争)

## Long-running work and stopping conditions

Persistent sessions retain their goals, authority, and stopping conditions. At each milestone, check what has changed for the final user. If peripheral improvements keep passing but the main workflow is still blocked, revisit the approach and its assumptions.

Whoever obtained an authorization manages the remaining allowance and its transfer. O usually controls shared team resources. Count attempts against the same acceptance condition across threads, parallel tasks, and internal retries. Restore visibility before retrying an opaque failure. After two consecutive failures, test shared assumptions. After a third, pause related repairs, retries, and assignments, review the incident, and ask the user to decide. Intervene earlier when chances are scarce or consequences significant.

[Coordination and recovery](../../../skills/work-charter-t3/references/coordination-and-recovery.md) · [Reassessment](../project-reassessment/README.md) · [Retrospectives](../retrospective-and-rules/README.md)

## Replacing a team

A long-running project can move to a fresh context while retaining verified results, decisions still in force, and outstanding responsibilities. The incoming O can independently assess whether the next phase should follow the current approach.

| Stage | Outgoing O | Incoming O |
|---|---|---|
| Preparation | Check selection constraints before launch. Record the worktree, uncommitted changes, active work, authority, and reviews. | Start in a separate thread using the handoff and primary evidence. |
| First turn | Keep responsibility and reconcile new results as they arrive. | Inspect the checkout, runtime, and relevant rules read-only. Report what can transfer and what remains uncertain. |
| Transfer | Stop writing and authorizing resource use within the transferred scope. Specify when ownership changes and what the old team retains. | Acknowledge the explicit transfer and any exceptions. |
| Second turn | Verify acceptance of the handoff and collect outstanding results from existing subtasks. | Assess current rules and direction, organize D and independent R for new work, and resume the first unfinished authorized action. |

A fixed model in a project guide might reflect a user decision or an old default. The outgoing O must check before creating the successor thread so a stale template cannot preselect its own replacement. Retire confirmed obsolete defaults from use. Preserve data isolation and production safeguards while their basis is uncertain. Substantive changes to standing rules require separate confirmation.

Use `刷新规则` to reread applicable changes in place while keeping the team and progress. A direct `工作转交` instruction requests the full handoff. Limit it to O explicitly if desired. Direct work transfers to a single successor.

Schedules, outstanding requests, and cumulative consumption stay with the work. The original parent thread closes out its own subagents. The incoming O assigns further implementation after the transfer of write responsibility. An eligible existing R finishes pending follow-up reviews.

### Requesting a handoff

If you want to replace the entire team and authorize new coordination and review threads, send the following to the current O.

```text
Use Work Charter T3 to replace the team and audit the project rules.
Launch a separate O as successor. I authorize a direct handoff between you.
The new O may assign new delivery agents as needed and create an independent top-level
review thread for initial and follow-up reviews. Continue the work already authorized.
```

For a single task, a coordinator-only change, or a rules audit, specify that narrower scope. See the [nine steps for team replacement](../../../skills/work-charter-t3/references/team-handoff.md) and [resuming existing work](../../../skills/work-charter-t3/references/t3-sessions.md#session-recovery).

## Install and check

Look for `work-charter-t3-v` on the [releases page](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/work-charter-t3/`](../../../skills/work-charter-t3/). Keep the whole folder together and confirm that a new session can discover and read `work-charter-t3`.
