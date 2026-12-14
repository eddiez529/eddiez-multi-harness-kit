# Harness Ops

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/harness-ops/SKILL.md) · [Versions](../../../release/README.md)

You copied the right files, but a fresh session cannot find the Skill. Should you install it again or check which configuration the session loaded?

Standalone Codex and T3-hosted Codex can use different configuration roots on the same machine. I start by asking both sessions the same question and comparing the files each actually opens.

```text
$harness-ops
Inspect this instance read-only. Which configuration directory did it start with?
Does the native catalog list work-charter-t3? If so, open it and tell me which file you read.
If it's missing, record that result before looking for a similarly named file in source.
```

Under the profiles here, the T3 variant is supposed to be absent from standalone Codex.

| Area | Package reference | What it resolves |
|---|---|---|
| Loading, isolation, and tool drift | [Runtime verification](../../../skills/harness-ops/references/runtime-verification.md) | Compare the actual directories, revisions and tools the sessions use. |
| Context compaction and handoffs | [Compaction recovery](../../../skills/harness-ops/references/compaction-recovery.md) | Pick one constraint and compare decisions before and after compaction, or between planning and execution. |
| Renames, portability, and rollout | [Migration and distribution](../../../skills/harness-ops/references/migration-and-distribution.md) | Identify who owns the old copy. Check the new name, dependencies and rollback path. |

## Check five different facts

1. Does the source contain the intended revision?
2. Did a new session discover it in its native catalog?
3. Which instructions did the agent actually read when triggered?
4. Did the constraint survive compression or handoff?
5. Does a discriminating test show a change in the agent's decision?

After renaming a Skill, checking that the new name appears tells only half the story. Is the old name still present? Did a previously disabled package start loading again under its new name?

## Rename or migrate

```text
$harness-ops
Inspect the active target directory read-only, check local diffs for renaming multi-harness to harness-ops alongside external dependency status, and propose a per-instance preview and rollback plan. Do not apply changes yet.
```

Check local edits, collisions under the new name and previous disablement decisions. Preview first, verify installation and rollback in isolation, then switch authorized instances individually. Keep their receipts.

[Workbench](../../../workbench/README.md) · [Setup and rollback](../../getting-started/README.md) · [Distribution](../../architecture/README.md)

## Install and check

This Skill ships with the [suite](../../../release/README.md). You can also take its full directory from a reviewed commit. Source lives in [`skills/harness-ops/`](../../../skills/harness-ops/). Keep the whole folder together and confirm that a new session can discover and read `harness-ops`.
