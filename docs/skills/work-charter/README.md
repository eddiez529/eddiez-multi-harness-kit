# Work Charter

**English** | [简体中文](README.zh-CN.md)

**Latest release:** [v0.13.1](https://github.com/eddiez529/multi-harness/releases/tag/work-charter-v0.13.1) · [Design](DESIGN.md) · [State](STATE.md) · [Verification](VERIFICATION.md)

Long-running coding projects rarely stall on the first prompt—they stall three sessions later, when context drifts, parallel branches collide, or nobody is sure who owns the review.

**Work Charter** is a standalone collaboration Skill (distributed in Codex Skill format, with no private global rules or host-specific task API required). It gives a project a lightweight working agreement so work keeps moving across handoffs and through to delivery. Ordinary small tasks do not need a Charter at all.

## Two ways to work

Start with the lightest setup that fits the task—extra roles and handoffs have real cost.

| Mode | How it works | When to use it |
|---|---|---|
| **Direct** | One delivery owner (`D`) handles investigation, implementation, checks, and fixes end to end. Add a recovery checkpoint or independent review only when the task calls for it. | Most single-thread work, including sustained tasks that only need a focused second pair of eyes. |
| **Team** | An orchestrator (`O`) sets direction, coordinates dependencies, and owns integration; one or more delivery owners (`D`) build and repair their own workstreams; an independent reviewer (`R`) checks plans and implementations where needed. | Multi-workstream projects where steering priorities and implementing code belong in separate threads. |

Team agreements spell out planning and review ownership explicitly: `O` owns cross-workstream plans and integration, each `D` owns and fixes its assigned workstream, and one continuing `R` reviews related plans and code without authoring the fixes itself.

## What one agreement settles

Instead of running a fixed questionnaire, Work Charter reuses facts already in the repo and asks only what changes the arrangement:

- **Continuity:** Whether the work stays in the current thread or needs a durable checkpoint to resume cleanly later.
- **Review:** Which plan, direction, or implementation change needs independent review before moving on.
- **Autonomy:** How far already-approved work can keep going before pausing for your decision.
- **Real boundaries:** Permissions, writable surfaces (one writer per overlapping file or shared resource), data, cost, and external effects.

## A quick example

Suppose you are adding a new module across backend logic, UI, and documentation over several days.

You start in **Team**: `O` locks down the interface contract and integration order, two delivery threads each own their piece without editing the same files, and one independent `R` checks the plan up front and reviews each branch before integration. When a small standalone bugfix comes up the next week, you stay in **Direct** inside a single thread.

## Get started

Starting a multi-session project:

```text
$work-charter
This project will take several conversations to finish.
Recommend Direct or Team for the work ahead, and outline the deliverables,
review plan, recovery checkpoint, and real boundaries before we start.
```

Picking up where a previous session left off:

```text
Continue under our approved Work Charter.
Check the current state first, then proceed with the next authorized step.
```

If you also want structured handoff notes and living runbooks inside the repo, Work Charter pairs naturally with [Project Docs](../manage-project-docs/README.md)—though either Skill works completely on its own.

## Install and optional model presets

The installable Skill package lives in [`skills/work-charter/`](../../../skills/work-charter).

For managed install, update, or rollback, check out a published Release tag (such as [`work-charter-v0.13.1`](https://github.com/eddiez529/multi-harness/releases/tag/work-charter-v0.13.1)) and run [`scripts/manage_install.py`](../../../scripts/manage_install.py). All mutating commands run as a dry-run by default; pass `--destination`, `--expected-version`, and the package tree hash verified independently from the GitHub Release (`--trusted-target-package-tree`), then add `--apply` once the plan looks right.

Role-model configuration is optional—by default, Work Charter uses whatever model selection your host permits. If you want per-role defaults, see [`role-models.default.yaml`](../../../skills/work-charter/assets/role-models.default.yaml); you can override them in `~/.config/work-charter/role-models.yaml`.

## More details

Older agreements (`L0`–`L4` and earlier schemas) continue to work unchanged unless you decide to migrate them. Full technical rules, compatibility notes, repository verification scripts, and historical release records live in the repository docs:

- [Design & architecture](DESIGN.md)
- [Current state & migration notes](STATE.md)
- [Verification & evidence](VERIFICATION.md)
- [Evaluation scenarios](../../../evals/README.md) · [Changelog](../../../CHANGELOG.md) · [Provenance](../../../PROVENANCE.md)
