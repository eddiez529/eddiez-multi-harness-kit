# Work Charter for T3 Code

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/work-charter-t3/SKILL.md) · [Versions](../../../release/README.md)

An alert service needs a backend retry, a console status and a test proving that a timeout cannot send a duplicate. Each agent could pass its own tests. Who verifies that the reader gets exactly one notification?

**Work Charter for T3 Code** names that owner and defines what each thread can change, where to take disagreements and how to return results. Use it in a T3-hosted session, including Codex, Antigravity, Claude Code and OpenCode instances inside T3. For standalone Codex, use [Work Charter](../work-charter/README.md).

## Start with one request

```text
$work-charter-t3
An alert sometimes arrives twice after a timeout. Trace one reproducible notification to find the retry.
If backend and console work split, agree on how both identify the same alert and who tests the whole path.
Use a test recipient. Do not send to real users.
```

**Direct** works well for debugging one path. The delivery owner (D) can request bounded help and remains responsible for the outcome. A confirmed Persistent session can continue across stages while preserving assumptions, stop conditions and open checks. Choose settings separately for each child.

**Team** fits the alert service. The orchestrator (O) first defines what identifies the same notification. Separate delivery owners handle backend and UI work. If both need one shared configuration, assign the writer and integrator. O checks the actual delivery path and the recipient evidence. Preserve the responsibilities in any existing [agreement](../../../skills/work-charter-t3/assets/work-charter.md).

| T3 situation | What to check |
|---|---|
| Moving from a prototype to Team | Direct can use a two-stage Orchestrator model. Team roles and independent reviewers require single models. Confirm any required change of owner or model. |
| Two threads editing related code | Bind the actual workspaces and writing boundaries. A separate worktree starts at the chosen commit and omits uncommitted edits. |
| A request is queued | Check the receiving run's outcome and output. Choose one return route. |
| A new coordinator takes over | Reconcile pending tasks, existing effects and remaining attempts before transferring write ownership. Old delegation relationships do not transfer automatically. |

## Bring in a second perspective

The backend counts one send and the recipient has two alerts. Was the backend counting job launches or outbound requests? If two proposed fixes both assume a job ID uniquely identifies one message, test that assumption first.

If ownership of retries is still a consequential open question, ask models from different families for independent diagnoses within authority. The owner can reject both. Pause when the choice belongs to the user.

An independent reviewer (R) inspects a stable result and affected callers read-only. Authors, proposal participants and integrators cannot review their own outcome. Reuse an appropriate approved reviewer and confirm before creating a standing review thread.

Pause and investigate after three consecutive failures at the same acceptance condition. Count actual submissions inside loops. Recover missing observations early and preserve the last formal opportunity.

## Hand off a session

```text
Take over the alert fix without resending. A test from the previous session might still be running.
Check its status, the delivery receipts and the remaining attempts. Who is editing what, and what can we safely do next?
```

### Hand the project to a new team

Send this request to the current coordinator. Use the example above for a single task.

```text
Use Work Charter T3 to replace the team and audit project rules. Start a fresh top-level O and hand over directly. I authorize the new O to assign fresh Ds and create an independent top-level R for review and rechecks as needed. Continue the work already approved.
```

During a [team handoff](../../../skills/work-charter-t3/references/team-handoff.md), the incoming O checks the live state before the outgoing O transfers responsibility. If a notification is still in flight, the new team can fix an unrelated UI issue while it waits for delivery evidence before deciding whether to resend. Attempt counts and approved project exceptions carry over.

[Threads and workspaces](../../../skills/work-charter-t3/references/t3-sessions.md) · [Failure and recovery](../../../skills/work-charter-t3/references/coordination-and-recovery.md) · [Optional routing policy](../../../references/shared/task-routing.md)

A standalone installation uses approved host choices. The [T3 profiles](../../getting-started/README.md) add suite configuration.

## Install and check

Look for `work-charter-t3-v` on the [releases page](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/work-charter-t3/`](../../../skills/work-charter-t3/). Keep the whole folder together and confirm that a new session can discover and read `work-charter-t3`.

Reviewers must not have designed, written or integrated the target. Subject to explicit bindings and required review routes, prioritize quota and fitness, preferring a different family when comparable.
