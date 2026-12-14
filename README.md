# Eddiez Multi-Harness Kit

**English** · [简体中文](README.zh-CN.md)　｜　[Setup and rollback](docs/getting-started/README.md) · [Nine Skills](#nine-skills) · [Routing](references/shared/task-routing.md) · [Versions](release/README.md)

Not another multi-harness wrapper—an **opinionated workflow, Skill, routing, and deterministic distribution kit** designed to run on top of existing orchestrators and harnesses (currently centered on T3 Code hosting Codex and Antigravity alongside standalone installations).

Once AI-assisted development moves past single-turn generation into multi-month, multi-module repositories across several models, the bottleneck shifts to five system-level failures: **blurred ownership and weak verification, local wins masking main-path drift, recurring failures without learning, unmanaged multi-model/quota dispatch, and configuration drift across harness instances**. Eddiez Multi-Harness Kit turns those failure modes into a reproducible, self-iterating practice layer.

## Architecture and feedback loop

```mermaid
flowchart TB
    CP["Control Plane · T3 Code / Standalone Harnesses"] --> GOV["Orchestration & Review · Direct / Team · Proposals · Cross-Family R"]
    GOV --> COR["Course Correction & Circuit Breakers · Reassessment · 3-Strike Pause"]
    COR --> RET["Tiered Retrospectives & Self-Iteration · Root Cause · Doc/Rule Routing"]
    RET -->|Reviewed rule updates| SRC["Single Source of Truth · Shared / Charter / Profiles / Routing"]
    SRC --> DIST["Deterministic Distribution · Preview/Apply Lock · Renames · Rollback"]
    DIST --> CP
    POL["Policy Routing · routing/policy.toml · Per-Project Quota Preferences"] -.->|Resolves model & effort| CP
```

Rather than a static prompt pack, the stack operates as a closed engineering loop: **scoped execution and independent verification → active course correction or failure pause → root-cause retrospective routed to the right owner → reviewed rule updates back into the source of truth → deterministic rollout to every harness instance**.

## Core capabilities and design trade-offs

### 1. Orchestration, heterogeneous proposals, and cross-family verification

Work runs in two explicit modes: **Direct** for single-owner changes (one agent investigates, implements, verifies, and delivers) and **Team** for parallel workstreams (an orchestrator O owns acceptance and integration; delivery owners D implement, test, and repair). Both modes enforce one writer per overlapping surface, explicit handoffs, and acceptance against real entry points rather than hand-patched outputs or proxy metrics.

Two cross-model patterns that are often conflated stay strictly separated:

- **Heterogeneous proposals before commitment**: For consequential design choices, models from different families receive identical facts and constraints and produce independent proposals. If both converge immediately, inspect the shared untested premise first. Comparison grants no execution authority and either proposal can be rejected.
- **Read-only cross-family review (R) on stable revisions**: Any thread that designed, merged, or implemented a change cannot review it. In an energy modelling application, independent review caught a stale “verified as applicable” state after swapping policy document versions—and surfaced the deeper invariant that **changing the project region or market participant invalidates prior verification even when the document itself is unchanged**. Git preserves the diff; governance and docs exist to preserve the premises behind it.

[Work Charter for T3](docs/skills/work-charter-t3/README.md) · [Daily workflow](docs/workflows/README.md) · [Project Knowledge & Docs](docs/skills/manage-project-docs/README.md)

### 2. Active course correction and failure circuit breakers

The costliest failure mode in agentic development is burning context and quota producing local green tests on a broken trajectory. Two distinct brakes address this:

- **Active course correction (Project Reassessment)**: When local metrics improve while the end-to-end path remains stuck, core premises look dubious, rework repeats, or the next step is scarce or expensive, execution pauses local tuning to challenge the direction and architecture—defaulting to independent dual-flagship proposals before scaling effort further.
- **Hard failure circuit breaker**: After a second valid failure on the same acceptance condition, inspect the premise shared by both attempts. After three consecutive valid failures, pause related fixes, retries, and dispatches and hand evidence and options to the user. Inner retries and parallel dispatches count against the same cap, and missing observability must be fixed before spending another attempt.

[Project Reassessment](docs/skills/project-reassessment/README.md) · [Evaluation scenarios](evals/multi-harness/README.md)

### 3. Tiered retrospectives and self-iteration

Stopping a bad loop prevents immediate damage; feeding verified root causes back into the system prevents repeating it in the next project or session:

- **Signal-proportional depth**: Completed milestones trigger a lightweight check for rework, workarounds, and hidden assumptions (no report if nothing substantive turns up). Runaway consumption, trajectory drift, manual user rescue, or a triple failure automatically triggers a formal retrospective auditing both **engineering causes** and **decision premises**.
- **Owner-aware routing**: Runtime truth stays in code and configuration; design trade-offs, rejected paths, and handoff state go to project docs; reusable cross-project constraints become concrete rule proposals.
- **Controlled evolution**: Material changes to standing rules require independent review and explicit user confirmation before landing in the source of truth and rolling out across harnesses—giving the stack structured self-iteration without silent self-modification.

[Retrospective and Rules](docs/skills/retrospective-and-rules/README.md) · [Project Knowledge & Docs](docs/skills/manage-project-docs/README.md)

### 4. Deterministic multi-instance distribution, runtime diagnostics, and rollback

Running four installations in parallel (standalone Codex, T3 Codex, standalone Antigravity, and T3 Antigravity) makes manual copying of `AGENTS.md` or Skill folders prone to drift and stale leftovers. This kit treats instructions and Skills as deterministic release artifacts:

- **Single-source composition**: [`skill_sources.py`](skill_sources.py) assembles shared guidance, host fragments, and T3 Charter core clauses per host so T3 and standalone instances stay cleanly isolated.
- **Three-tier source separation**: [`profiles/`](profiles) composes first-party public Skills, optional local private layers, and [external dependencies](external/README.md), blocking installs on duplicate-provider conflicts.
- **Safe migration and rollback**: [`publish_skills.py`](publish_skills.py) tracks renames via [`profiles/common.toml`](profiles/common.toml), verifies installed digests against prior receipts, recomputes plans under a write lock (aborting on drift), and stores per-instance rollback receipts—backed by the [Windows workbench](workbench/README.md) and [distribution regression tests](test_distribution.py). When renaming the Feishu Skill from `feishu` to `feishu-bot-messaging` in a simulated upgrade, an earlier publisher only scanned the new manifest and missed cleaning up `feishu/`; rename tracking and Codex disabled-state checks now prevent a previously disabled Skill from silently re-enabling under a new folder name.
- **Five-layer runtime verification**: Separates source integrity, native discovery, actual read path, post-compaction recovery, and behavioral effect so copied files are never mistaken for active behavior.

[Setup and rollback](docs/getting-started/README.md) · [Harness Ops](docs/skills/harness-ops/README.md) · [Architecture](docs/architecture/README.md)

### 5. Policy-driven model routing and quota balancing

Models evolve much faster than engineering governance. This kit keeps role accountability in working agreements and isolates harness, model, and reasoning-effort selection in [`routing/policy.toml`](routing/policy.toml), so switching models does not require rewriting nine Skills.

Real dispatches pass T3's `--project-id` to apply per-project quota preferences. Preferences **only reorder interchangeable new tasks**; existing bindings, heterogeneous proposal comparisons, and cross-family reviews follow their own constraints.

Run these read-only commands from the repository root with Python 3.12 (no model calls, no state changes):

```sh
python -B -X utf8 routing/resolve.py matrix
python -B -X utf8 routing/resolve.py delivery --current codex --cross --details
```

The second command resolves a cross-module delivery task from Codex's perspective. Without `--project-id` it reads the global preference, returning Gemini on Antigravity as `target` with GPT on Codex in `alternatives`. Because the policy reflects one workload and two subscription pools, calibrate it against your own tasks using the [evaluation guide](docs/evaluations/README.md).

[Routing table](references/shared/task-routing.md) · [Routing trade-offs](docs/decisions/t3-coordination-and-routing.md)

## Nine Skills

The capabilities above are packaged as nine modular Skills that can be adopted individually or deployed as a suite:

| Guide | Role in the stack | Versioning |
|---|---|---|
| [Work Charter for T3 Code](docs/skills/work-charter-t3/README.md) | Direct / Team orchestration, independent review, and handoff in T3 | Independent |
| [Work Charter](docs/skills/work-charter/README.md) | Direct / Team delivery protocol for standalone Codex | Independent |
| [Project Knowledge & Docs](docs/skills/manage-project-docs/README.md) | Single source of truth, decision records, and cross-session continuity | Independent |
| [Project Reassessment](docs/skills/project-reassessment/README.md) | Detect local-optimization traps and drift; run premise checks and dual-flagship reassessment | Independent |
| [Retrospective and Rules](docs/skills/retrospective-and-rules/README.md) | Tiered engineering/decision retrospectives routing lessons to docs and standing rules | Independent |
| [Feishu Bot Messaging](docs/skills/feishu-bot-messaging/README.md) | Reconcile message/attachment delivery; diagnose menus, cards, and callbacks | Independent |
| [Use PowerShell Safely](docs/skills/use-powershell-safely/README.md) | Handle Windows PowerShell quoting, encoding, process exit, and WSL boundaries | Independent |
| [Harness Ops](docs/skills/harness-ops/README.md) | Verify multi-instance loading, compaction recovery, renames, and rollback | Suite |
| [GPT-6.2 Sol Guidance](docs/skills/gpt-6-2-sol-guidance/README.md) | Optional runtime execution calibration active only when running GPT-6.2 Sol | Suite |

**Adoption**:
- **Single Skill**: Open its guide and install from the Skill-prefixed tag on [GitHub Releases](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) or take the full `skills/<name>/` directory from a reviewed commit.
- **Full suite**: Follow the [setup and rollback guide](docs/getting-started/README.md) to preview per-instance diffs before applying. Check the [version guide](release/README.md) before installing; `main` may contain unreleased changes.

## Explore

[Architecture](docs/architecture/README.md) · [Windows workbench](workbench/README.md) · [Cases](docs/case-studies/README.md) · [Evaluation](docs/evaluations/README.md) · [External tools](external/README.md) · [Acknowledgements](ACKNOWLEDGEMENTS.md) · [Provenance](PROVENANCE.md) · [MIT license](LICENSE)
