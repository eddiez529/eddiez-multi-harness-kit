# Selective adoption, standalone Skills, and suite deployment

**English** · [简体中文](single-vs-suite.md)

For an introduction to the workflow, see the [portable project guide (Chinese)](../MULTI-HARNESS.md). Public and private projects can use the same offline copy. Each project maintains its own constraints, contribution process and runtime requirements.

Suppose a deployment request times out just before a handoff. How will the next person know whether the new version went live? If your deployment service tracks status by request ID, adding the ID and a status link to the ticket may be enough.

The [architecture overview](README.en.md#source-layout-and-runtime) points to the source for each component. The [design decisions](../decisions/README.en.md) explain the trade-offs.

## Four ways to use the kit

| Approach | Where to start | How to check the result |
|---|---|---|
| Selective adoption | Compare your workflow with the kit. Decide what to reuse, adapt, replace, or skip. | In the handoff example, can the next person verify the outcome without resubmitting? |
| Extract one module | Select the method and license at a verified suite version. Adapt its links, permissions and tools. | Check discovery, behavior and recovery in a new session. |
| Public suite | Prepare the source or ZIP, Python 3.12, a stable source directory, and the target instance's configuration root. | Preview changes before applying them. Check the entry point, Skills, and behavior on each instance. |
| Suite with a private layer | Keep local content outside Git and select recipients via the [shared list](../getting-started/README.md#shared-selection). Choose third-party tools separately. | Verify that authorized instances can read the additions and public-only instances receive none. |

[Work Charter T3](../../skills/work-charter-t3/SKILL.md) targets T3 Code. Keep standalone Codex and Antigravity on their respective snapshots. Adapt the [four core Skills](../../README.md#four-core-skills) to other environments as needed.

## Using your existing systems

| Capability | What you can keep | What to verify after adapting it |
|---|---|---|
| [Assignment and independent review](../../skills/work-charter-t3/references/coordination-and-recovery.md#check-reviewer-participation) | Use issues and reviews to trace design, integration, and implementation work. | Does reviewer selection exclude someone who contributed to the design but committed no code? |
| [Planning and handoffs](../../skills/work-charter-t3/references/project-docs.md) | Mark architecture decision records (ADRs) as draft or accepted. Track prerequisites, the current writer, pending requests, and attempts used in tickets. | If a prerequisite splits into two phases, can downstream teams tell which phase supplies what they need and when? |
| [Model selection and quotas](../../references/shared/task-routing.md) | Let your scheduler choose models by role and pool usage by subscription. | Do preferences affect only new assignments? Does resuming work preserve bindings and recheck limits? Simulate quota exhaustion to check for self-review, unauthorized data transfers, or unapproved metered charges during fallback. |
| [Deployment and rollback](../../publish_skills.py) | Use your configuration manager to track the source, version, and local edits for each instance. | Can you preserve local edits during an upgrade and roll back just the affected instance? |

If you keep your own documentation system, specify who [checks downstream dependencies](../../skills/work-charter-t3/references/maintain-and-recover.md#update-a-living-plan) and maintains the decision history.

When replacing documentation methods, update the Charter entry and [command catalog](../../catalog/commands.toml). Adapt the pre-dispatch query in the [T3 entry](../../instructions/t3-common.md) to your scheduler.

## Deployment and upgrades

The public suite works without a private layer. Installation grants no operational authority. Before dispatching across harnesses, check each instance's tools, data permissions, and [role eligibility](../../references/shared/resource-routing.md). Rehearsals in the [Windows workbench](../../workbench/README.md) change only a copy. Follow the [setup and rollback guide](../getting-started/README.md) to preview, apply, or reverse changes on a live instance.

Before upgrading or renaming, check [ownership and local edits](../decisions/naming-migration-and-third-party.en.md). Preserve installed copies if a source is temporarily unavailable. Repeat the preview if the target changes and keep each instance's backups and receipts.

[Editing and verification](layers.md) · [External capabilities](../../external/README.md) · [Harness Ops](../skills/harness-ops/README.md)
