# Retrospective and Rules

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/retrospective-and-rules/SKILL.md) · [Versions](../../../release/README.md)

**Retrospective and Rules** examines an incident, a period of development, or a proposed change to a standing rule. A retrospective reconstructs both the technical behavior and the decisions behind it. One explains how the problem occurred. The other explains why the team continued, stopped, or changed direction given what it knew at the time.

## When to run a retrospective

| Scope | Trigger | Questions to answer |
|---|---|---|
| Brief review | Completion of a major phase or milestone | Which step produced useful evidence? Did success depend on a workaround or manual intervention? Stop if there is no material finding. |
| Focused review | Substantial rework, an ineffective acceptance test, or inconsistent entry points | Is the problem in the product, the test method, or stale guidance? What is the smallest change that prevents recurrence? |
| Formal retrospective | Unexpected resource use, drift, user intervention to correct course, or three consecutive failures against the same acceptance condition | What justified further work? Why did existing safeguards fail? What would justify resuming, switching approaches, or pausing? |

The owner initiates the appropriate review after a major milestone or material incident. A user can also ask to assess a rule directly without starting from an incident.

## Engineering causes and decision evidence

A scheduler may launch one job while execution records show more than a dozen model requests. Both counts can be correct. Reconstruct two sequences.

- **Execution.** Where did the loop send each request? Which rejection condition came back? Who could see it? Which component could stop the next call?
- **Decisions.** What did the owner know before continuing? Which obstacle did the fix address, and what evidence made another attempt more likely to succeed? Separate facts learned later.

If rejection details only become visible at process exit, an outer coordinator who knows the stopping rule may still be unable to interrupt the loop in time. Record the rejection and enforce retry limits at the request site. Simulate consecutive rejections and check whether the next request is blocked.

Keep unfinished stops in force during review. Count internal and parallel retries toward the same acceptance goal. Check shared assumptions after the second failure. After the third, pause related work for a user decision. Restore visibility when the cause is unclear. Preserve the last authorized attempt for its intended purpose.

## When the rule itself needs scrutiny

A guide, automation template, and handoff summary can all repeat an old configuration. Repetition establishes that it persisted. Check especially whether the rule also limits who may investigate, what evidence they can consult, or how success is defined.

Within existing permissions, check the original decision, actual risk, and scope. Preserve protective constraints while their basis remains uncertain. Trace an obsolete default to its owner and test whether task generation or session recovery can reintroduce it.

When reviewing a proposal, inspect both the readers it affects and other configuration controlling the same behavior. Compare an ordinary task and an edge case for added overhead and avoided errors. If the existing rule suffices, repair the execution path first. Where standing rules need to change, present the wording, overlapping clauses to consolidate or retire, and the effects for user confirmation.

```text
$retrospective-and-rules
Review this phase's repeated submissions. Reconstruct the evidence for each decision
to continue using only the information available at that point.
Identify where execution could have stopped. Separate the proposed changes to code,
project documentation, and standing rules. Include a test reproducing the original
failure and keep rule changes as proposals.
```

Use [Project Reassessment](../project-reassessment/README.md) for future technical direction. Keep reusable knowledge with [Project Knowledge & Docs](../manage-project-docs/README.md).

[Retrospective method](../../../skills/retrospective-and-rules/references/retrospect.md) · [Rule review](../../../skills/retrospective-and-rules/references/change-rules.md)

## Install and check

Look for `retrospective-and-rules-v` on the [releases page](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/retrospective-and-rules/`](../../../skills/retrospective-and-rules/). Keep the whole folder together and confirm that a new session can discover and read `retrospective-and-rules`.
