# Coordination and routing across T3 harnesses

**English** · [简体中文](t3-coordination-and-routing.md)

T3 Code manages worktrees, sessions from different providers, and task results within one project. The kit uses these capabilities and brings responsibilities, route selection, and quota management under a common policy. Tasks can use different models while preserving the thread relationships needed for author repairs, follow-up review, and work across phases.

## Why model, instance, and subscription are separate

| Factor | Question it answers |
|---|---|
| Role and acceptance criteria | What capabilities does this investigation, public research, local fix, cross-module delivery, or review require? |
| Harness and instance | Are workspace isolation, tools, permissions, context recovery, and native parameters suitable? |
| Model and reasoning level | Is the combination actually available on this instance and verified for the role? |
| Subscription and billing | Do two routes share a quota? Are there reserves, limits, or extra charges? |
| Prior decisions | Does a user-specified method, active assignment, or data restriction still apply? |

Verifying each role on the actual combination prevents two common errors. The same model in another harness may have different tools and parameters. An alternative route to the same subscription provides no additional quota.

## Changes that affect the public repository

[Public policy](../../routing/policy.toml) defines defaults and the scope of local customization. Changes to role semantics, independence requirements, host protocols, or permitted extensions belong in the corresponding rules and implementation. Day-to-day adjustments have a narrower scope.

- **Persistent ranking changes.** Keep local overrides outside the repository. Preview affected roles and activate the changes as a revision. Rollback creates another active revision without clearing eligibility, ledgers, project preferences, or threads.
- **Temporary quota allocation.** Global and project limits apply together. Explicit project preferences take precedence over global preferences. They reorder only interchangeable candidates for ordinary new work.
- **Eligibility changes.** Check each instance and role. Retest affected responsibilities after model updates, toolchain changes, or repeated omissions on similar work. Success on one task does not qualify a route for other roles.

Projects using the shared resolver read the active policy before the next assignment. Sessions still selecting models from an old prompt must first return to the shared entry point. Maintenance tools do not switch running threads.

[Local policy versions and rollback](../../references/shared/routing-operations.md) · [Capability records and resource limits](../../references/shared/resource-routing.md)

## Interpreting a selection

Use `--details` for ordinary new work, `--mode launch` for a top-level thread, and `--mode continue` to check the actual binding for author repairs or follow-up review. Supply the real project ID in each case. Independent proposals use the dedicated `proposals` route.

A project template can restrict the harness before calling the resolver. If the restricted harness is also today's first choice, checking the final model name may reveal nothing. The alternatives can show that an eligible route was excluded.

| Result | Interpretation |
|---|---|
| `revision` and `decision_version` | Distinguish the local policy revision from the decision version incorporating eligibility, preferences, and limits. Query again if conditions change while queued. |
| `query_constraints` | Inspect the scope, selected instance, excluded pools, and review requirements. The resolver records the declared source category but cannot authenticate the user's instructions. |
| `baseline_diff` | Compare the effect of constraints such as a specified instance on the first choice and alternatives within one snapshot. Cross-harness permission, eligibility, disabled pools, and independence requirements remain in force. |
| `target` or `modelSelection` | Check the actual authorized combination. The comparison is explanatory and grants no extra authority. |
| `attempts` | Inspect paused and unresolved conditions in this project and check whether they refer to the same acceptance goal. |

The host record establishes the accepted model, reasoning level, and tools. The resolver cannot intercept calls that bypass it. See [selection evidence](../../references/shared/routing-operations.md#selection-evidence).

For a new assignment, supply only the requested model, instance or effort. Eligibility determines the remaining fields. Continuations verify the actual binding. The `status` query ranks ordinary roles on a single project snapshot under the stated dispatch conditions. Temporary preferences expire back to the applicable base. All active restrictions intersect. A preference change leaves current owners in place. For an early handoff, reconcile pending effects and transfer write ownership and repairs together.

## Independent proposal development

A full reassessment normally uses flagship candidates from two model families. Compare before investing further in a major unresolved trade-off, a costly attempt after an unexplained failure, or a sequence of local improvements that misses the final goal. Authorization, data restrictions, and spending limits take precedence.

In the default pair, a qualified lead counts only after drafting independently before seeing other opinions. A panel adds two families to an existing draft based on its actual lead. A fresh independent comparison normally requests three families. Select materials separately. Use the same revision for critique and isolate previous drafts for original proposals. Present disagreements and counterexamples before the coordinator's judgment.

If both share a blind spot, compare preserving compatibility with a fresh design. Account for migration, verification, and rollback costs. Both proposals may be rejected. Identify gaps when one side is unavailable. Comparing proposals grants no implementation rights.

<a id="review-independence"></a>
## Reviewer independence depends on actual participation

R must be independent of the people or agents who designed, combined, or implemented the work. The sender checks project records and R independently verifies eligibility. A result of `declared_participants_only` covers only the participants supplied to the resolver. Starting a new thread or changing model families does not establish who contributed.

For ordinary review, require independence and competence first, then consider available quota. At equal quota pressure prioritize defect detection for code and another family for design and user experience. Effective independent judgments from all three families on the same decision can waive a redundant specialist designation. Required review and explicit agreements remain in force. Apply [specialist review requirements](../../references/shared/task-routing.md) to high-value, complex competing designs and deeply integrated results with no identifiable lead family. Fill gaps in participation records first. When a required route is unavailable, retain the open decision and explain its impact.

[Design decisions](README.en.md) · [Workflow](../workflows/README.en.md) · [Team handoff](../../skills/work-charter-t3/references/team-handoff.md)
