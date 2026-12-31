# Project knowledge and history

[简体中文](README.zh-CN.md) · This module is part of Work Charter T3. You can still ask for it directly.

[Project knowledge and history](../../../skills/work-charter-t3/references/project-docs.md) · [Commands](../../commands.md) · [Release history](../../../release/README.md)

## When records change

When a work package splits into an interface, a trial, and a launch, identify which downstream steps only need the interface and which must wait for launch. Update the corresponding plan sections, dependencies and acceptance criteria. Preserve previous decisions and versions in the existing history or link to them from `docs/history/README.md`. If you only want to know why someone rejected an idea, the evidence available at the time can answer that question.

Ask for a documentation audit ([文档审计](../../../skills/work-charter-t3/references/audit-and-adopt.md#build-the-responsibility-map)) to check whether the records agree. Which revision of the overall plan does the working agreement cite? Who drafted the plan and who saved it? Does the saved text match the final draft? Keep current progress on the status page and move completed work logs into the history. Reuse existing locations that serve these purposes.

List the files or current sections needed for recovery in the [project entry](../../../skills/work-charter-t3/assets/templates/continuity-anchor.md). For files explicitly selected and authorized for full reading, the health check can locate a unique section by its full heading or explicit anchor and report the line and exact byte ranges. **For the health check, use the project's absolute local path for `--root` and a file path relative to that directory for `--file`.** To verify recovery, also check what the owner read and did next.

Suppose the plan uses the explicit anchors `north-star` for the intended use case and `chassis` for the shared capabilities you must preserve. With permission to read the whole file, you can [locate both sections at once](../../../skills/work-charter-t3/references/project-health.md#项目体检). Then check their contents against the user's decisions and the actual results.

[Delivery and history](../../../skills/work-charter-t3/references/plan-and-allocation.md) · [Project health](../../../skills/work-charter-t3/references/project-health.md)
