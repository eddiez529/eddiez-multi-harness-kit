# Retrospective and Rules

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/retrospective-and-rules/SKILL.md) · [Versions](../../../release/README.md)

**Why did one job launch produce a dozen model calls?**

The scheduler and the usage record can both be right. A script retries each rejection internally. The scheduler learns about the failure only when the process exits.

Ask two questions separately. Why didn't the loop stop? What could the owner see at the time that justified another attempt? Fixing the loop alone leaves room for the same decision in a different script.

## How much review is useful?

| Occasion | Minimum useful result |
|---|---|
| A major milestone went well | Check for rework, temporary workarounds and manual rescue. Finish quietly if nothing material emerged. |
| A significant rework or a failed runbook | Locate the problem in documentation, tooling or the product and specify a verifiable fix. |
| Repeated failure, unexpected consumption, drift or user rescue | Reconstruct the timeline, examine technical causes and decisions, and state when to continue, change course or pause. |

After three consecutive effective failures at one acceptance condition, pause related work for a user decision. Include real business retries inside scripts. After a second failure, test the shared premise. If the critical rejection reason is missing or only one formal attempt remains, seek a diagnostic that preserves the opportunity.

## Reconstruct the moment of the decision

Compare two adjacent failures. What changed in the input, the rejection reason and the evidence available before the next call? Rewording a prompt without knowing which condition failed is a poor basis for resubmission.

Here I'd put a counter and rejection logging inside the loop that calls the model. Have a test double reject every call in the same way. Check exactly when the loop stops and what the scheduler learns.

If a stop rule already existed, did the agent read it? Could it interrupt the loop? Stronger wording can't expose state that's invisible until the process exits.

Sometimes an outdated runbook is all that needs fixing. Distinguish product behavior, test tooling and documentation before proposing another standing rule.

## Try these requests

```text
$retrospective-and-rules
The core module for this milestone passed acceptance. Run a quick light check on rework, manual rescues, and verification payoff.
If there are no substantive findings, confirm briefly and close without writing a retrospective report.
```

```text
$retrospective-and-rules
I want to update our standing rule for temporary scripts and clean up duplicate clauses at the same time.
Test two examples. Does a routine task get more complicated? Which file would the new rule save from deletion?
Show where the rule belongs and which old clauses we can retire. Leave the files unchanged for now.
```

Keep proposals separate until the user confirms a material rule change. Use [Project Reassessment](../project-reassessment/README.md) when the approach itself is in question. Return verified lessons to their project owner through [Project Knowledge & Docs](../manage-project-docs/README.md).

[Retrospective method](../../../skills/retrospective-and-rules/references/retrospect.md) · [Rule changes](../../../skills/retrospective-and-rules/references/change-rules.md)

## Install and check

Look for `retrospective-and-rules-v` on the [releases page](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/retrospective-and-rules/`](../../../skills/retrospective-and-rules/). Keep the whole folder together and confirm that a new session can discover and read `retrospective-and-rules`.
