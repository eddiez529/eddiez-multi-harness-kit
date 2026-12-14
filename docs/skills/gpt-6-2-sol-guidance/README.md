# GPT-6.2 Sol Guidance

**English** · [简体中文](README.zh-CN.md)　｜　[Skill](../../../skills/gpt-6-2-sol-guidance/SKILL.md) · [Versions](../../../release/README.md)

Runtime execution calibration for **GPT-6.2 Sol**, loaded only when a session actually runs that model. Its core purpose is helping the model distinguish user-fixed acceptance and path constraints from implementation details that merely happened to work last time.

Suppose the runbook says to get the installer from `dist/`, but the build now writes to `out/`. The right response depends on the question.

- To verify the current artifact, inspect the build and its log, locate the file and check it.
- To test whether a legacy deployment script can still read from `dist/`, the directory is part of the test. Finding the file in `out/` doesn't make that check pass.

The Skill lets the agent adapt methods within authority, investigate related issues and continue independent work during a block. The user's outcome, acceptance criteria and stop conditions still apply.

## Usage

The suite selects this guidance by the actual running model. You can also ask explicitly.

```text
Apply $gpt-6-2-sol-guidance only if this session is actually running GPT-6.2 Sol, calibrating method and scope to the user's real outcome. Skip this Skill on any other model.
```

## Install and check

This Skill ships with the [suite](../../../release/README.md). You can also take its full directory from a reviewed commit. Source lives in [`skills/gpt-6-2-sol-guidance/`](../../../skills/gpt-6-2-sol-guidance/). Keep the whole folder together and confirm that a new session can discover and read `gpt-6-2-sol-guidance`.
