# Eddiez Multi-Harness Kit architecture

**English** · [简体中文](README.md)

Coordination, routing and host configuration have separate owners and ship together. Preference changes can affect only new assignments. Check current work and handoffs before changing the collaboration rules.

[Home](../../README.md) · [Standalone and suite](single-vs-suite.en.md) · [Setup and rollback](../getting-started/README.md) · [Editing and verification](layers.md)

## Source layout and runtime

| Component | Source | Responsibility |
|---|---|---|
| Collaboration | [Work Charter](../../skills/work-charter-t3) and [Work Charter T3](../../skills/work-charter-t3) | Delivery ownership, assignments, review, acceptance, and handoff |
| Resident instructions | [Shared and host-specific fragments](../../instructions) | Constraints available at startup and routes to instructions loaded as needed |
| Roles and resources | [Policy and resolver](../../routing) | Eligible candidates for a role under actual resource and capability constraints, including whether an existing assignment can continue |
| Host adaptation | [Profiles](../../profiles/hosts.toml) and [distribution manifests](../../profiles) | Native entry points, layout, package selection, access to private material, and rehearsal support |
| Installation and recovery | [Instruction publisher](../../publish_instructions.py), [Skill publisher](../../publish_skills.py), and [workbench](../../workbench/README.md) | Preview, drift detection, managed copies, receipts, and per-instance rollback |
| Environment inventory | [Local CLI](../../workbench/inventory.en.md) | Compare snapshots of selected sources, trace references, and identify potential rollback dependencies |
| Release and verification | [Versions](../../release/README.md), [provenance](../../PROVENANCE.md), and [evaluation](../evaluations/README.md) | Package contents, origins, verification methods, and limits of the evidence |

The root [AGENTS.md](../../AGENTS.md) guides maintainers of this repository. Hosts load global instructions assembled from [instructions](../../instructions) and related sources. Suite installations use an instance profile. For one Skill, take its complete directory and required license files.

## Resident rules and on-demand methods

[Resident duties](../../instructions/t3-charter.md) cover the first action. [Work Charter T3](../../skills/work-charter-t3/SKILL.md) handles delivery, project records, history, reassessment, retrospectives and rule review. Use the [command guide](../commands.md) to locate each method.

For a suite installation, the [assembler](../../skill_sources.py) selects shared fragments, host differences, and the appropriate Charter core. Frequently needed authorization, stopping, and recovery conditions remain visible at startup. Skills and references supply detailed methods and examples. When checking for duplication, distinguish independently edited copies from distribution copies generated from a single source.

## Configuration and state

- **Public repository** maintains four core Skills, resident rules, defaults and tools for installation and verification. The suite also includes an [optional composer guide](../getting-started/README.md#optional-composer-guide).
- **The optional private layer** holds local instructions, infrastructure records, and adaptations outside the repository. Only authorized instances receive them. The public suite works independently.
- **Third-party dependencies** have their sources, requirements, and verification methods in the [external catalog](../../external/README.md). Originals and personal adaptations stay outside the repository.
- **Runtime state** includes the active local policy revision, eligibility, project preferences, attempts, pending requests, and receipts. A deployment must preserve this state, including existing responsibilities and restrictions.

## Assessing the effect of a change

| Change | What to verify |
|---|---|
| Model priority | Compare the active policy, decisions for the same project, and existing assignments. Preferences must preserve reviewer eligibility and resource limits. |
| Shared protection | Inspect resident rules, method links and command navigation. Check startup and recovery separately. |
| Project rule | Trace the business agreement, the implementation, and task templates that use it. Check whether other projects are affected. |
| Skill migration | Establish ownership, modifications, and disabled state. Verify clean installation, upgrade, and recovery separately. |

Static checks can establish directory contents, digests, references, and resolver output. Actual session reads, recovery after compaction, and who received a task need runtime evidence.

[Development workflow](../workflows/README.en.md) · [Design decisions](../decisions/README.en.md) · [Cases and limitations](../case-studies/README.md) · [Scenario checks](../../evals/multi-harness/README.md) · [Work Charter evaluations](../../evals/README.md)
