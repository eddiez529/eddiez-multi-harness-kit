# Work Charter

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/work-charter/SKILL.md) · [Versions](../../../release/README.md)

**Take a task from agreement to verified delivery in standalone Codex.** Start with a single owner. Split coordination, implementation and review when the work warrants it. For Codex inside T3, choose [Work Charter for T3 Code](../work-charter-t3/README.md).

## Try it

```text
$work-charter
This feature will take several conversations across backend, UI, and docs.
Inspect the repository first, recommend Direct or Team, and lay out the user outcome,
real acceptance path, review plan, recovery checkpoint, and write boundaries before we begin.
```

## When a settings page needs two workstreams

A single agent can investigate an incorrect validation message, fix it and run the relevant test. That is **Direct**. A small task needs no extra agreement.

A preferences change that spans inheritance, form submission and already scheduled jobs may warrant **Team**. The orchestrator (O) defines which layer a reset should clear. Delivery owners change the backend and form. O verifies an actual save and reopen, then checks that existing jobs retain their original settings.

- Assign one writer to each overlapping surface. Independent candidates can proceed in isolation.
- Authors self-check ordinary reversible changes. Security, permissions, data protection, production effects, core behavior or an existing review requirement call for an independent reviewer (R). R inspects a stable revision and its consumers read-only. Authors make the repairs.
- Keep user decisions and approved boundaries. Pause dependent steps when a choice would change acceptance, external effects or uncovered costs.

## When local tests pass and the result is still wrong

Suppose the save and read tests both pass but reopening the page restores the old preference. Two fixes may share the same false premise, such as assuming that both endpoints use the same configuration layer.

```text
Two fixes have already failed to produce a valid output for the downstream consumer.
Pause before trying a third patch, test the shared premise both fixes relied on,
and run a read-only independent option comparison if the route is still unclear before reporting options.
```

Follow a reproducible record through the full path. Restore missing observations. After three consecutive failures at one acceptance condition, pause that work and present evidence and options. Tighter limits take precedence. When a consequential choice calls for independent proposals, seek them within authority and keep their authors out of the final independent review.

## Resume in another session

Reuse the agreement. Preserve user decisions, actual delivery state, incomplete checks and pending actions. Stop conditions also apply to Persistent sessions. Use the [agreement template](../../../skills/work-charter/assets/work-charter.md) if a durable record is useful. Read [role configuration](../../../skills/work-charter/references/role-model-configuration.md) only if the project selected it.

[Coordination and recovery](../../../skills/work-charter/references/coordination-and-recovery.md) · [Design](DESIGN.md) · [Verification](VERIFICATION.md)

## Install and check

Look for `work-charter-v` on the [releases page](https://github.com/eddiez529/multi-harness/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/work-charter/`](../../../skills/work-charter/). Keep the whole folder together and confirm that a new session can discover and read `work-charter`.

Historical reference · [v0.13.1](https://github.com/eddiez529/multi-harness/releases/tag/work-charter-v0.13.1) is an earlier version. The current source includes later changes.
