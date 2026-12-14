# GPT-6.2 Sol Guidance

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/gpt-6-2-sol-guidance/SKILL.md) · [Versions](../../../release/README.md)

A short execution guide for **GPT-6.2 Sol**. Use it only when that exact model is running. A related name, another GPT model or a previous Sol session is insufficient.

Suppose an old runbook points to a directory that has moved. If the goal is to check today's report, locate the current entry point while preserving the user's explicit audit scope and access limits.

When the active session is confirmed to run GPT-6.2 Sol, the Skill applies four concise rules.

- Interpret the task from the real outcome the user wants, separating fixed requirements, recommended methods, and examples.
- Adapt methods within your authority when older steps, checklists, or templates conflict with live facts instead of following stale procedures mechanically.
- Re-check premises and alternative routes when blocked while continuing authorized work that does not depend on the blocker.
- Complete the related work required to reach the goal within existing authorization, judging completion by the user's real outcome rather than proxy steps.

## Usage

The suite selects this guidance by the actual running model. You can also ask explicitly.

```text
Apply $gpt-6-2-sol-guidance only if this session is actually running GPT-6.2 Sol, calibrating method and scope to the user's real outcome. Skip this Skill on any other model.
```

## Install and check

This Skill ships with the [suite](../../../release/README.md). You can also take its full directory from a reviewed commit. Source lives in [`skills/gpt-6-2-sol-guidance/`](../../../skills/gpt-6-2-sol-guidance/). Keep the whole folder together and confirm that a new session can discover and read `gpt-6-2-sol-guidance`.
