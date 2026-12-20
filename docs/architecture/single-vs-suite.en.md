# Selective adoption, standalone Skills, and suite deployment

**English** · [简体中文](single-vs-suite.md)

Suppose a deployment request times out just before a handoff. How will the next person know whether the new version went live? If your deployment service tracks status by request ID, adding the ID and a status link to the ticket may be enough.

The [architecture overview](README.en.md#source-layout-and-runtime) points to the source for each component. The [design decisions](../decisions/README.en.md) explain the trade-offs.

## Four ways to use the kit

| Approach | Where to start | How to check the result |
|---|---|---|
| Selective adoption | Compare your workflow with the kit. Decide what to reuse, adapt, replace, or skip. | In the handoff example, can the next person verify the outcome without resubmitting? |
| Standalone Skill | Get the [standalone release](../../release/README.md) or the complete `skills/<name>/` directory from a verified commit. Keep the license. | In a fresh session, find the Skill, read its instructions and relevant references, and try a real task. |
| Public suite | Prepare the source or ZIP, Python 3.12, a stable source directory, and the target instance's configuration root. | Preview changes before applying them. Check the entry point, Skills, and behavior on each instance. |
| Suite with a private layer | Keep local additions outside the repository. Select authorized recipients using the [host profiles](../../profiles/hosts.toml). | Verify that authorized instances can read the additions and public-only instances receive none. |

**Which Charter applies?** Use [Work Charter T3](../../skills/work-charter-t3/SKILL.md) only in T3 Code sessions and [Work Charter](../../skills/work-charter/SKILL.md) only in standalone Codex. In standalone Claude Code, skip both packages. You can still adapt their assignment and review practices using your host's tools for delegation, continuation, and permission checks. Check the requirements of [other Skills](../../README.md#nine-skills) individually.

## Using your existing systems

| Capability | What you can keep | What to verify after adapting it |
|---|---|---|
| [Assignment and independent review](../../skills/work-charter-t3/references/coordination-and-recovery.md#check-reviewer-participation) | Use issues and reviews to trace design, integration, and implementation work. | Does reviewer selection exclude someone who contributed to the design but committed no code? |
| [Planning and handoffs](../../skills/manage-project-docs/SKILL.md) | Mark architecture decision records (ADRs) as draft or accepted. Track prerequisites, the current writer, pending requests, and attempts used in tickets. | If a prerequisite splits into two phases, can downstream teams tell which phase supplies what they need and when? |
| [Model selection and quotas](../../references/shared/task-routing.md) | Let your scheduler choose models by role and pool usage by subscription. | Do preferences affect only new assignments? Does resuming work preserve bindings and recheck limits? Simulate quota exhaustion to check for self-review, unauthorized data transfers, or unapproved metered charges during fallback. |
| [Deployment and rollback](../../publish_skills.py) | Use your configuration manager to track the source, version, and local edits for each instance. | Can you preserve local edits during an upgrade and roll back just the affected instance? |

You can use a standalone Charter with your own documentation system. [Project Knowledge & Docs](../../skills/manage-project-docs/references/maintain-and-recover.md#update-a-living-plan) explains how to trace the downstream effects of a plan change. If you skip that Skill, identify who performs this check.

If you reuse the suite's configuration and instructions, update references to any components you replace. For documentation, check where the [common manifest](../../profiles/common.toml) and [shared instructions](../../instructions/shared.md#shared-reading) refer to `manage-project-docs`. For a custom scheduler, replace the pre-dispatch call to `routing/resolve.py` in the [T3 instructions](../../instructions/t3-common.md) with the equivalent query.

## Deployment and upgrades

The public suite works without a private layer. Installation grants no operational authority. Before dispatching across harnesses, check each instance's tools, data permissions, and [role eligibility](../../references/shared/resource-routing.md). Rehearsals in the [Windows workbench](../../workbench/README.md) change only a copy. Follow the [setup and rollback guide](../getting-started/README.md) to preview, apply, or reverse changes on a live instance.

Before upgrading or renaming, check [ownership and local edits](../decisions/naming-migration-and-third-party.en.md). Preserve installed copies if a source is temporarily unavailable. Repeat the preview if the target changes and keep each instance's backups and receipts.

[Editing and verification](layers.md) · [External capabilities](../../external/README.md) · [Harness Ops](../skills/harness-ops/README.md)
