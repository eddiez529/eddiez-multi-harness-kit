# Project Reassessment

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/project-reassessment/SKILL.md) · [Versions](../../../release/README.md)

An index rebuild used to take ten minutes. Now it takes two. Developers still wait fifteen minutes before a new symbol shows up in search. Would you keep optimizing the indexer?

I'd record four timestamps first. When did the file change, when did the watcher fire, when did indexing finish and when did the query see the new version? A faster indexer buys little if most of the wait is in the queue.

**Project Reassessment** tests your understanding of a problem before you invest another round of work.

## Sometimes one assumption is enough

| Situation | First check |
|---|---|
| A new model, tool or framework | Re-run the same cases against the original constraint. Does it still apply? |
| A dormant project | Find the last reproducible result. Is it still needed? Do its dependencies still work? |
| Repeated fixes | Compare the patches, then look for what neither one changed. |
| A better metric that users can't feel | Time the full user path as in the indexing example. |
| A growing backlog far from the original goal | Revisit the request and subsequent decisions. What could stop today? |

With a checkpoint, test one consequential claim against current code or runtime evidence. Without one, start with the last working revision. Reconcile in-flight work and consumed limits before resuming.

If the findings challenge the architecture, widen the scope. How would you design it from scratch today? The old approach may still be cheaper once you count migration, compatibility and retesting.

## Compare viable paths

When authorized and supported, a full reassessment seeks independent proposals from different model families using the same goals, constraints and counterexamples. If the proposals agree, test for an unverified shared premise. Disclose any missing independent perspective.

Return a recommendation, reasons to set alternatives aside, the cheapest discriminating check and what would change your mind. Reassessment grants no implementation authority. Participants in the design cannot independently review the outcome.

## Try these requests

```text
$project-reassessment
Rebuilds are five times faster but a new symbol takes just as long to show up.
Trace the timestamps from one edit before changing code.
Where would you spend the next hour, and what evidence would change your mind?
```

```text
$project-reassessment
Patches keep piling up in our config-sync module. Start from our real goals and constraints to sketch how you would build it cleanly today, then compare that against the existing repo including migration cost, compatibility risk, and asset reuse. List priority actions and work we can stop right away.
```

[Independent comparison](../../../skills/project-reassessment/references/independent-comparison.md) · [Investigate past events](../retrospective-and-rules/README.md) · [Preserve decisions](../manage-project-docs/README.md)

## Install and check

Look for `project-reassessment-v` on the [releases page](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/project-reassessment/`](../../../skills/project-reassessment/). Keep the whole folder together and confirm that a new session can discover and read `project-reassessment`.
