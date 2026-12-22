# Role-Model Configuration

Read this file only for a selected Charter model policy. Model defaults remain
in [role-models.default.yaml](../assets/role-models.default.yaml).
This policy selects delivery inputs; role and effect authority follow the agreement.

## Resolution Order

1. Keep the complete provider/model/parameters combination frozen for this delivery.
2. Otherwise use a complete explicitly confirmed task/role combination.
3. Otherwise use the contract's exact override file, else an existing
   ~/.config/work-charter/role-models.yaml, else the package defaults.

A selected missing or unreadable file stops that delivery. Validate the entire
selected file, including unused entries, before using it; validate package defaults
when consulted. Load configuration as data.

Determine the agreement semantics before choosing a role selector. For a new arrangement-v3 using the existing configuration schema:

| Actual responsibility | Existing selector |
|---|---|
| Direct owner or any Team delivery owner, including Data or Support | `direct.primary` |
| Independent review of a delivery owner's product | `direct.reviewer` |
| Team O | `phased.orchestrator` |
| Independent review of O's planning product | `phased.reviewer` |

Only apply the selectors when the user, an applicable agreement or an explicit
host policy selects this configuration. For older agreements check
[the read-only mapping](#read-only-selection-migration). Resolve each
review against its actual author and outcome under the [T3 review rules](t3-sessions.md).
Preserve existing approved reviewer bindings. If a frozen selection conflicts
with independence or author-group coverage, resolve it with the decision owner
before the affected review.

Use the existing lookup order and complete-object rules. For schema v1 use the Direct L0/L1/L2 agreement test for delivery and delivery review, and the existing L4 mapping for O and planning review. A thread's display name does not choose a model or confer authority. Contract format and model configuration schema are separate. Preserve frozen selections.

## Complete Objects And Schema v2

A complete object contains nonempty provider and model strings and optionally
a parameters mapping. Each object replaces the whole previous object.
Omitted or empty parameters means no parameters; fields never merge across objects.

Schema v2 requires integer schema_version: 2 and at least one complete object.
Only roles, arrangement_overrides and legacy_level_overrides are additional keys.
General roles are primary, orchestrator, planner, executor, reviewer.
Allowed arrangement roles: direct primary/reviewer; team planner/executor/reviewer;
phased orchestrator/planner/executor/reviewer. Supplied empty maps are allowed
alongside at least one complete object.

Reject duplicate/unknown keys, wrong types, unsupported schema versions, tags,
anchors, aliases, merge keys, expressions, credentials, endpoints, commands and
environment interpolation. This preserves data-only selection. main is a host
alias, not an accepted YAML key.

## Source Priority And Lookup

Exhaust the selected user source before consulting package defaults. In each v2
source use arrangement_overrides.<arrangement>.<role>, then roles.<role>.
During migration check the recorded level override first to recover the previous selection.
A user general-role object outranks a package arrangement object.

Use the first present complete object. Only primary may fall back to the host
selection if neither source supplies an object and no compatibility ambiguity
remains. Record requested combination UNSPECIFIED and runtime UNKNOWN until
observed. A required non-primary role without an object stops delivery.
Use the primary's own object rather than borrowing executor/planner.

## Read-only Selection Migration

Use this section only to reconstruct a previously selected policy. Match the actual
responsibility and original agreement before looking up the configuration.

| Recorded responsibility | Arrangement selector in schema v2 | Level in schema v1 |
|---|---|---|
| Arrangement-v2 Team P, E and R | team.planner, team.executor, team.reviewer | l3 |
| Arrangement-v1 Phased P, E and R | phased.planner, phased.executor, phased.reviewer | l4 |
| O and review of O's planning product | phased.orchestrator, phased.reviewer | l4 |
| Arrangement-v2 Direct D and delivery R, including under O | direct.primary, direct.reviewer | use the recorded level or the l0/l1/l2 comparison below |

For an old level contract look up that exact role in the recorded level first.
In schema v1 fall back to its general role within the same source. In schema v2
use legacy_level_overrides first, then the corresponding arrangement override
and general role. Preserve complete frozen combinations. Compare the effective
values with the original selection before handing responsibility to a current
role. A conflict or unverifiable mapping stops only that assignment. The table
does not enable legacy dispatch.

Schema v1 has integer schema_version: 1 and only roles and level_overrides;
at least one must be present. Its historically empty role maps fall through.
Both v1 level_overrides and v2 legacy_level_overrides use this matrix:

| Level | Roles |
|---|---|
| l0, l1, l2 | primary, reviewer |
| l3 | planner, executor, reviewer |
| l4 | orchestrator, planner, executor, reviewer |

Use the previous level, arrangement and general entries only to reconstruct the effective old selection. For O and review of planning use l4 orchestrator and reviewer. Never launch the old roles.
For each v3 delivery or delivery-review selector, including one within a Team, and Direct without a recorded level in schema v1, compare effective l0/l1/l2 objects in that source:
level override, else general role, else missing. Continue only when all three are
structurally equal in provider/model/parameters or all missing. All missing moves
to the next source. A difference or present/missing mix needs one consolidated
user decision for the affected roles, before package fallback.

Keep each old value. For an explicitly authorized v1 conversion, preserve general
roles and every old level object, derive only unambiguous arrangement objects,
and compare all effective old selections including inherited fallback values.
Where new arrangement objects would shadow an old fallback, preserve that old
selection as a complete compatibility object in the approved conversion.
Alternatively retain v1 and use task-local choices. Project adoption and package
install, update, rollback or uninstall leave the user's model file intact.

## Native Delivery And Evidence

Use the actual host schema to express the complete required combination.
An unsupported required value stops the dispatch; do not omit it or substitute
a model. Record source and selector, requested pair, tool acceptance and separately
the runtime identity actually exposed.

New source settings apply to newly resolved deliveries. Existing tasks keep
their settings and frozen combinations. The host owns loading and native effects.
