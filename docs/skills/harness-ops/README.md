# Harness Ops

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/harness-ops/SKILL.md) · [Versions](../../../release/README.md)

**Harness Ops** compares instructions, Skills, MCP services, and tools across agent environments. Use it to locate loading differences and verify upgrades, migrations, and rollback.

Standalone Codex and T3 Codex on one machine can use different configuration roots, entry files and Skill directories. Standalone instances may retain older installations. For each T3 instance, check the version of `work-charter-t3` it actually loaded.

## From source to behavior

| Evidence | How to check |
|---|---|
| Source version | Compare the commit, file digests, and distribution manifest for the target instance. |
| Host discovery | Start a fresh session on the target and inspect its native inventory. Reading a file from the repository proves only that the source exists. |
| Session loading | Trigger the relevant task and check which instructions and references the session actually read. Look for duplicate names and inherited configuration. |
| Context recovery | Check whether the same constraint remains readable and effective after compaction or a phase handoff. |
| Behavior | Choose an input that distinguishes old behavior from new. Inspect the actual call, dispatch, or stop record. |

If the tool list stays the same after you save a setting, check which process and session loaded it. If a restart is necessary and authorized, keep the setting in place through the restart. Check the target tool, the tools you meant to keep and the other clients that use them. An empty list cannot tell you whether you disabled only the intended tool.

Suppose most projects adopt a new routing policy but one always picks the previous entry point. Check the installed version and whether the project constrained the harness before calling the resolver. [Selection details](../../../references/shared/routing-operations.md#selection-evidence) can reveal changes in the candidate set. The actual project agreement determines whether the constraint still applies.

```text
$harness-ops
Compare standalone Codex and T3 Codex read-only. Check the configuration root,
native inventory, and Charter actually loaded by each session. For each difference,
first check whether the profile intends it. Trace any unexpected difference to its
source and leave the installed directories untouched.
```

## Five active and two frozen profiles

The [host inventory](../../../profiles/hosts.toml) covers standalone Codex and Antigravity plus Codex, Antigravity, OpenCode, Claude Code, and DSH under T3. OpenCode, Claude Code and DSH default to public content. With a [shared selection](../../getting-started/README.md#shared-selection), check that the selected handbook appears and unrelated cached tools stay out of the plan. An independent installation of this Skill can inspect the actual environment without the suite inventory.

The [Windows workbench](../../../workbench/README.md) scans rules across five T3 profiles. Rehearsal and MCP scanning cover two. Check the standalone hosts against their frozen snapshots. These checks reveal configuration differences between the suite and the instance. Project-specific rule authority still requires separate verification.

To see whether an old version is still in use, check selected directories, launch scripts, and deployment receipts with the suite’s [local inventory tool](../../../workbench/inventory.en.md). This check covers different sources from the workbench’s rule scan. If you installed this Skill on its own, you can check the same evidence manually.

## Renames, upgrades, and rollback

Check ownership of the old directory, local edits, name collisions, and disabled status. A newly discovered name can coexist with an obsolete one. Pay particular attention to packages a user disabled before the rename.

Preview read-only, validate in isolation according to risk, then switch authorized instances individually. Retain prior versions, entry points, and receipts. When rolling back one instance, preserve the others, project preferences, and unresolved work.

Suppose one deployment updates only package A and the next updates only B. Restoring both packages to their original versions requires receipts and backups from both deployments. Keeping only the latest backup leaves you without the files needed to restore A.

[Runtime verification](../../../skills/harness-ops/references/runtime-verification.md) · [Compaction recovery and handoff](../../../skills/harness-ops/references/compaction-recovery.md) · [Migration and deployment](../../../skills/harness-ops/references/migration-and-distribution.md) · [Setup and rollback](../../getting-started/README.md) · [Architecture](../../architecture/README.en.md)

## Install and check

This Skill ships with the [suite](../../../release/README.md). You can also take its full directory from a reviewed commit. Source lives in [`skills/harness-ops/`](../../../skills/harness-ops/). Keep the whole folder together and confirm that a new session can discover and read `harness-ops`.
