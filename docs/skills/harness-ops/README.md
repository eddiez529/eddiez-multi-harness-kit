# Harness Ops

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/harness-ops/SKILL.md) · [Versions](../../../release/README.md)

You copied the right files, but a fresh session cannot find the Skill. Should you install it again or check which configuration the session loaded?

**Harness Ops** compares standalone and hosted agents, verifies migrations and checks recovery and tool discovery. Identify the actual host, instance, working directory and configuration root first. The same program can use different homes.

## Start with a read-only question

```text
$harness-ops
The same Skill behaves differently in standalone Codex and T3 Codex.
Record each instance's config root, launch arguments, and native discovery list first, then outline a minimal read-only verification with unique markers to separate version drift, discovery rules, and missed loads. Do not modify active configs.
```

| Area | Package reference | What it resolves |
|---|---|---|
| Loading, isolation, and tool drift | [Runtime verification](../../../skills/harness-ops/references/runtime-verification.md) | Separates missing installs, discovery rules, cold-start host overwrites, shared auth or state roots, and same-name tool side effects |
| Context compaction and handoffs | [Compaction recovery](../../../skills/harness-ops/references/compaction-recovery.md) | Separates post-compaction reread gaps from internal plan-to-execute handoff drops using a two-layer layout and blind compaction tests |
| Renames, portability, and rollout | [Migration and distribution](../../../skills/harness-ops/references/migration-and-distribution.md) | Audits third-party or cross-harness Skill portability, runs explicit rename mappings, tracks external dependencies, and stages per-instance rollout and rollback |

## Check five different facts

1. Does the source contain the intended revision?
2. Did a new session discover it in its native catalog?
3. Which instructions did the agent actually read when triggered?
4. Did the constraint survive compression or handoff?
5. Does a discriminating test show a change in the agent's decision?

For example, give the session a timeout case with an existing message ID but unknown delivery. See whether it checks the ledger or proposes replaying the batch. No real message needs to be sent.

## Rename or migrate

```text
$harness-ops
Inspect the active target directory read-only, check local diffs for renaming multi-harness to harness-ops alongside external dependency status, and propose a per-instance preview and rollback plan. Do not apply changes yet.
```

Check local edits, collisions under the new name and previous disablement decisions. Preview first, verify installation and rollback in isolation, then switch authorized instances individually. Keep their receipts.

[Workbench](../../../workbench/README.md) · [Setup and rollback](../../getting-started/README.md) · [Distribution](../../architecture/README.md)

## Install and check

This Skill ships with the [suite](../../../release/README.md). You can also take its full directory from a reviewed commit. Source lives in [`skills/harness-ops/`](../../../skills/harness-ops/). Keep the whole folder together and confirm that a new session can discover and read `harness-ops`.
