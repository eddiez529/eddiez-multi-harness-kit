# Work Charter

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/work-charter/SKILL.md) · [Versions](../../../release/README.md)

A settings page has a “Restore defaults” button. The form clears and the server returns success. Refresh the page and the old value is back.

Before assigning another agent to patch the UI, settle a question. Does reset mean writing today's default to the database, or removing the user's override so the setting follows future changes?

**Work Charter** defines who decides, who implements and who verifies the result in standalone Codex. For Codex inside T3, use [Work Charter for T3 Code](../work-charter-t3/README.md).

## Try it

```text
$work-charter
Resetting preferences affects the backend, the form and existing scheduled jobs.
Check how inheritance works today. Would you keep this with one owner or split it up?
Who edits which files, who reviews the change and how will we check that existing jobs stay intact?
```

## When a settings page needs two workstreams

A single agent can investigate an incorrect validation message, fix it and run the relevant test. That is **Direct**. A small task needs no extra agreement.

A preferences change that spans inheritance, form submission and already scheduled jobs may warrant **Team**. The orchestrator (O) defines which layer a reset should clear. Delivery owners change the backend and form. O verifies an actual save and reopen, then checks that existing jobs retain their original settings.

- Assign one writer to each overlapping surface. Independent candidates can proceed in isolation.
- Authors self-check ordinary reversible changes. Security, permissions, data protection, production effects, core behavior or an existing review requirement call for an independent reviewer (R). R inspects a stable revision and its consumers read-only. Authors make the repairs.
- Keep user decisions and approved boundaries. Pause dependent steps when a choice would change acceptance, external effects or uncovered costs.

## One test that distinguishes the implementations

Set the global default to A and the user override to B. Reset the preference, reopen the page and check that it shows A. Both implementations can pass. **Now change the global default to C.** Does the user inherit it?

```text
$work-charter
Reset showed A, but the user still sees A after the administrator changed the default to C.
Trace the request, stored record and final lookup. Where did inheritance become a fixed value?
Leave existing scheduled jobs intact and check what a new job receives.
```

After two fixes fail, check their shared premise. Recover missing evidence before retrying. Three consecutive failures at one acceptance condition require a pause and a user decision. Tighter resource limits take precedence. Seek independent proposals for consequential disagreements within authority. Proposal authors cannot independently review their own result.

## Resume in another session

Reuse the agreement. Preserve user decisions, actual delivery state, incomplete checks and pending actions. Stop conditions also apply to Persistent sessions. Use the [agreement template](../../../skills/work-charter/assets/work-charter.md) if a durable record is useful. Read [role configuration](../../../skills/work-charter/references/role-model-configuration.md) only if the project selected it.

[Coordination and recovery](../../../skills/work-charter/references/coordination-and-recovery.md) · [Design](DESIGN.md) · [Verification](VERIFICATION.md)

## Install and check

Look for `work-charter-v` on the [releases page](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) or select a reviewed commit if the version you want is not available. Source lives in [`skills/work-charter/`](../../../skills/work-charter/). Keep the whole folder together and confirm that a new session can discover and read `work-charter`.

Historical reference · [v0.13.1](https://github.com/eddiez529/eddiez-multi-harness-kit/releases/tag/work-charter-v0.13.1) is an earlier version. The current source includes later changes.
