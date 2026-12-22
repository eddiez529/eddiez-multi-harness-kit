# Design decisions

[交付、文档与套件发行 · Integrated delivery and distribution](charter-suite.md)

**English** · [简体中文](README.md)

These notes explain the constraints, trade-offs, and conditions for revisiting architectural decisions. Model catalogs, subscriptions, and local settings change independently. Use these documents for the selection method and its owner. Check the effective configuration and the project's current query for the actual route.

## Decision records

| Decision | Trade-off | Where to check |
|---|---|---|
| [Coordinate harnesses through T3](t3-coordination-and-routing.en.md) | Preserve delivery ownership while selecting a capable combination within available resources | [Public defaults](../../routing/policy.toml) · [Policy revisions and query results](../../references/shared/routing-operations.md#selection-evidence) |
| [Separate proposals from formal review](t3-coordination-and-routing.en.md#review-independence) | Proposals need independent reasoning. R must be independent of the work under review. | [Participation checks](../../skills/work-charter-t3/references/coordination-and-recovery.md#check-reviewer-participation) |
| [Skill identifiers and migration](naming-migration-and-third-party.en.md) | Improve discovery while protecting existing installations, local edits, and disabled state | [Rename map](../../profiles/common.toml) and installation receipts |
| [Third-party dependencies](naming-migration-and-third-party.en.md#external-dependencies) | Reuse upstream capabilities with explicit sources, versions, licenses, and maintenance ownership | [External catalog](../../external/README.md) · [Acknowledgements](../../ACKNOWLEDGEMENTS.md) |

## Verifying implementation

A decision record explains why a choice was made. Skills, shared instructions, and project agreements define the current working rules. Code and configuration determine what the tools enforce. Actual execution needs runtime evidence.

For example, the migration map records three Skill renames. Confirming a migration on one machine requires the previous directory's ownership, an upgrade receipt, and discovery in a fresh session. Similarly, a candidate in public policy may still lack local eligibility for a particular role.

[Architecture](../architecture/README.en.md) · [Workflow](../workflows/README.en.md) · [Cases and limitations](../case-studies/README.md) · [Evaluation](../evaluations/README.md)
