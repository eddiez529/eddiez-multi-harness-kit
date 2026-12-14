# Retrospective and Rules

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/retrospective-and-rules/SKILL.md) · [Versions](../../../release/README.md)

A scheduled submission was rejected and the script kept resubmitting it. The outer run recorded one launch. Fixing the loop addresses the immediate fault. One question remains. Why did the owner continue after the available evidence stopped justifying another attempt?

**Retrospective and Rules** looks at both what happened and what informed the decisions. You can also use it to examine a proposed change or retirement of a standing rule.

## How much review is useful?

| Occasion | Minimum useful result |
|---|---|
| A major milestone went well | Check for rework, temporary workarounds and manual rescue. Finish quietly if nothing material emerged. |
| A significant rework or a failed runbook | Locate the problem in documentation, tooling or the product and specify a verifiable fix. |
| Repeated failure, unexpected consumption, drift or user rescue | Reconstruct the timeline, examine technical causes and decisions, and state when to continue, change course or pause. |

After three consecutive effective failures at one acceptance condition, pause related work for a user decision. Include real business retries inside scripts. After a second failure, test the shared premise. If the critical rejection reason is missing or only one formal attempt remains, seek a diagnostic that preserves the opportunity.

## Apply the findings

### Check the technical failure and the decisions behind it

Reconstruct what was knowable at the time from a small set of primary artifacts and audit two lines independently.

- **Engineering chain** inspects default entry points, configuration, scripts, code, tool limits, regression tests, runtime environments, and receipts. It asks what makes the default path succeed when the date, batch, or operator changes, and exposes ad-hoc bypasses or forked scripts.
- **Decision chain** inspects real user impact, priority order, problem framing, unverified assumptions, investigation sequence, and why stopping came late. For repeated bounces or re-checks, it compares adjacent handoffs to see which step added new failure reachability or evidence and flags redundant loops.
- When an acceptance test fails, classify the cause clearly as **stale documentation**, a **test-tool gap**, or a **product defect**.

For the scheduled job, cap submissions and record the cause where retries actually happen. Simulate rejection to check that the loop stops. If an existing instruction should have prevented this, find out whether the session loaded it. Propose a new rule only for a remaining decision gap and check what can be combined or retired.

## Try these requests

```text
$retrospective-and-rules
The core module for this milestone passed acceptance. Run a quick light check on rework, manual rescues, and verification payoff.
If there are no substantive findings, confirm briefly and close without writing a retrospective report.
```

```text
$retrospective-and-rules
I want to update our standing rule for temporary scripts and clean up duplicate clauses at the same time.
Use the direct rule-review entry, compare behavior on one routine task and one edge case, check related docs for conflicts, and present the exact diff at the single canonical owner plus normal and counterexample checks for my approval.
```

Keep proposals separate until the user confirms a material rule change. Use [Project Reassessment](../project-reassessment/README.md) when the approach itself is in question. Return verified lessons to their project owner through [Project Knowledge & Docs](../manage-project-docs/README.md).

[Retrospective method](../../../skills/retrospective-and-rules/references/retrospect.md) · [Rule changes](../../../skills/retrospective-and-rules/references/change-rules.md)

## Install and check

Look for `retrospective-and-rules-v` on the [releases page](https://github.com/eddiez529/multi-harness/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/retrospective-and-rules/`](../../../skills/retrospective-and-rules/). Keep the whole folder together and confirm that a new session can discover and read `retrospective-and-rules`.
