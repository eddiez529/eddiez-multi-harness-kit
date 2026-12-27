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

## Why preferences and restrictions work differently

Suppose a project normally favors Gemini and temporarily favors ChatGPT this week. With one preference row per project, the temporary value would overwrite the old one. Knowing the temporary preference had expired would tell us nothing about what to restore.

Both the project and the global scope now retain a base preference and a temporary one. New ordinary tasks check the temporary project preference first, then the project base, then the temporary global preference, and finally the global base. A project set to `default` uses the role table directly. A project set to `inherit` follows the global preference.

To predict what happens at expiry, evaluate the whole snapshot as of the cutoff. Suppose the global base favors Go, with a temporary preference for Gemini through Saturday. One project has no base preference and favors ChatGPT through Sunday. When that project preference expires, Go takes priority because the global Gemini preference has also expired.

**All active restrictions apply together.** If a pool is reserved globally for coordination and review, and the project allows only implementation and review, only review is eligible. Marking the pool as tight temporarily leaves that restriction in place. Even within the temporary layer, shortening a block or expanding an allowlist requires explicit authorization.

Before changing several projects at once, the [maintenance tool](../../references/shared/routing-operations.md#settings) shows the current values, proposed changes, and expected choices after expiry. On confirmation, it acquires the write lock and checks settings and eligibility again. If an instance has lost its eligibility for implementation, or a temporary preference conceals a change to the base value, the entire batch is rejected.

## Interpreting a selection

Use `status` to inspect the first choice for all 13 ordinary roles under one snapshot. Supply the current project ID, the calling instance, and the authorized cross-harness scope. Different conditions can produce different candidates.

Follow an explicit project instruction for the model, instance or reasoning level directly, subject to the [remaining constraints](../../references/shared/task-routing.md#明确指定与自动选型). For automatic selection, use `--details` for ordinary new work, `--mode launch` for a top-level thread, and `--mode continue` to check the actual binding for author repairs or follow-up review. Supply the real project ID in each case. Independent proposals use the dedicated `proposals` route.

A project template can restrict the harness before calling the resolver. If the restricted harness is also today's first choice, checking the final model name may reveal nothing. The alternatives can show that an eligible route was excluded.

| Result | Interpretation |
|---|---|
| `revision` and `decision_version` | Distinguish the local policy revision from the decision version incorporating eligibility, preferences, and limits. Query again if conditions change while queued. |
| `query_constraints` | Inspect the scope, selected instance, excluded pools, and review requirements. The resolver records the declared source category but cannot authenticate the user's instructions. |
| `baseline_diff` | Compare the effect of constraints such as a specified instance on the first choice and alternatives within one snapshot. Cross-harness permission, eligibility, disabled pools, and independence requirements remain in force. |
| `target` or `modelSelection` | Check the actual authorized combination. The comparison is explanatory and grants no extra authority. |
| `attempts` | Inspect paused and unresolved conditions in this project and check whether they refer to the same acceptance goal. |

The host record establishes the accepted model, reasoning level, and tools. The resolver cannot intercept calls that bypass it. See [selection evidence](../../references/shared/routing-operations.md#selection-evidence).

To replace D early, reconcile the actual changes and pending requests, then transfer write ownership. The successor takes over repairs in that scope. The original author remains in the participation record.

## Independent proposal development

A full reassessment normally uses flagship candidates from two model families. Compare before investing further in a major unresolved trade-off, a costly attempt after an unexplained failure, or a sequence of local improvements that misses the final goal. Authorization, data restrictions, and spending limits take precedence.

Consider a draft led by GPT. In a three-way comparison (三旗舰方案竞争), keep the draft and ask Gemini and Claude to assess it independently. If earlier discussion might bias the assessment, ask for a fresh three-family critique (三旗舰独立方案竞争，三家评现稿). GPT, Gemini, and Claude each assess the draft in a new session while the original lead coordinates and synthesizes their findings.

The same three families can also design solutions from scratch in new sessions. In that case, share the problem, evidence, and confirmed constraints while keeping previous drafts and assessments separate. In the default two-proposal comparison, a qualified lead counts as a contributor only after independently producing a proposal before seeing other opinions.

If everyone shares a blind spot, compare preserving compatibility with a fresh design. Account for migration, verification, and rollback costs. The lead can reject every proposal. Identify gaps when a perspective is missing. Comparing proposals grants no implementation rights.

<a id="review-independence"></a>
## Reviewer independence depends on actual participation

R must be independent of the people or agents who designed, combined, or implemented the work. The sender checks project records and R independently verifies eligibility. A result of `declared_participants_only` covers only the participants supplied to the resolver. Starting a new thread or changing model families does not establish who contributed.

Under the public policy, when reviewers are eligible, quota pressure is comparable, and no other assignment is required, Astra is the first choice for code review even if the author used Astra. For design and user experience, favor a different family from the one that led the work. Among eligible alternatives from other families, favor Neon for user experience.

High-value, complex proposals developed through comparison normally receive specialist review by Opus. If GPT, Gemini, and Claude have each delivered an independent judgment supported by evidence on the same decision and scope, the requirement to bring in Opus solely for a third perspective can be waived. An existing draft or a dispatch request alone cannot establish that a judgment was delivered. Formal review still requires an independent R whenever it applies. Explicit assignments and existing agreements remain in force.

For deeply integrated work with no identifiable lead family, follow the [specialist review rules](../../references/shared/task-routing.md#独立审查). Fill gaps in participation records first. When a required route is unavailable, keep the decision open and explain the impact.

[Design decisions](README.en.md) · [Workflow](../workflows/README.en.md) · [Team handoff](../../skills/work-charter-t3/references/team-handoff.md)
