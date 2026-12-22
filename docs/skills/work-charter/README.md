# Work Charter

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/work-charter/SKILL.md) · [Versions](../../../release/README.md)

**Work Charter** organizes delivery, collaboration, and acceptance in standalone Codex. The working agreement records the goal, authority, owners, and verification method. Reuse an existing agreement when it already covers the work. For Codex hosted by T3 Code, use [Work Charter T3](../work-charter-t3/README.md).

## Choosing an arrangement

In **Direct**, one owner investigates, implements, checks, repairs, and delivers. For a small change, stay in the current session and identify the behavior to verify.

Use **Team** when coordination and implementation belong to different threads. Even with one delivery owner, the coordinator (O) sets the goals, priorities, integration order, and acceptance method. Delivery owners choose how to implement their parts within scope. Refer design trade-offs and changes to existing commitments to whoever holds that decision.

Both arrangements support independent review. Assign one writer at a time to overlapping code, configuration, or shared data. Use isolated candidates for parallel work and check inputs and scope before integration.

When planning parallel work, identify the exact output each downstream task needs and the step that needs it. Once an interface is stable, the UI team can start with sample data and keep the real integration test on the acceptance checklist. If the interface or delivery order changes, tell the people working on the affected tasks and check which results still hold.

## Separating the first release from long-term requirements

Suppose a report goes only to its owner during a trial. The next release must support other recipients and group chats. You can limit the trial to private messages while walking through the next release’s delivery flow before finalizing the interface.

If the recipient ID determines ownership, who owns a report sent to a group? Model the report owner, delivery destination, and read permissions separately. Keep delivery restricted to the owner for now. Group delivery and menu actions can wait.

If future requirements are uncertain or the implementation is easy to replace, keep it simple.

## Expressing business semantics in an acceptance test

A settings page can implement “Restore defaults” by copying today's default into the user's settings or by deleting the user's override. Both look identical immediately after the reset. To test inheritance, change the upstream default again.

Suppose the global default is A and the user chose B. The agreement says a reset restores inheritance while scheduled jobs retain the value captured at creation.

| Operation | Current user setting | Job frozen before reset |
|---|---|---|
| Before reset | B | B |
| Restore defaults and reopen the page | A | B |
| Change the global default to C | C | B |

The last step tests both directions. New settings should follow upstream changes. Existing jobs should remain isolated. Checking the form and a successful save response alone misses both.

```text
$work-charter
Repair inheritance after “Restore defaults.” Trace the form payload, backend storage,
and the value used by the scheduler. Check that new jobs follow the global setting
and frozen jobs retain their values. If you divide the work, name the interface owner,
integration owner, and person responsible for verifying the final behavior.
```

If the user only confirms that new jobs should follow the global setting, check the existing agreement before changing older jobs. If it leaves that question open, explain the consequences of each option, recommend one, and ask the user to decide.

## Checking agreements and reviewer eligibility

If an old manual says to write the current value on reset, establish whether it describes an earlier implementation or a compatibility requirement the user approved. Tests, documentation, and handoff notes may all derive from the same code. Follow the current agreement when a historical fact is obsolete. Relaxing safeguards or changing standing rules requires confirmation of the specific change.

Authors check ordinary reversible work. When security, permissions, data loss prevention, production impact, core behavior, or a project agreement requires independent review, use an R who did not design, integrate, or implement the result. The sender and R [check participation separately](../../../skills/work-charter/references/coordination-and-recovery.md#check-reviewer-participation). An agent who wrote no code may have designed the inheritance policy. R examines a stable version and its affected callers read-only. Design findings go to O and implementation findings to the author.

## Resuming work and deciding whether to continue

After two consecutive failed attempts at the same acceptance condition, test the shared assumptions. Intervene earlier when the cause is unknown, opportunities are scarce, or costs rise materially. After a third failure, pause related fixes, retries, and assignments, review the incident, and ask the user to decide. Attempts and stops survive changes of owner and workspace.

On resumption, reconcile compatibility requirements, the actual version, outstanding effects, and unmet conditions. Reuse valid review results. Focus further checks on what the change can affect. Persistent sessions retain the original authorization and stopping conditions.

[Agreement template](../../../skills/work-charter/assets/work-charter.md) · [Coordination and recovery](../../../skills/work-charter/references/coordination-and-recovery.md) · [Optional role selection](../../../skills/work-charter/references/role-model-configuration.md) · [Design](DESIGN.md) · [Verification](VERIFICATION.md)

## Install and check

Look for `work-charter-v` on the [releases page](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/work-charter/`](../../../skills/work-charter/). Keep the whole folder together and confirm that a new session can discover and read `work-charter`.

Historical reference · [v0.13.1](https://github.com/eddiez529/eddiez-multi-harness-kit/releases/tag/work-charter-v0.13.1) is an earlier version. The current source includes later changes.
