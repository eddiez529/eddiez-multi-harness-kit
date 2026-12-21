# Eddiez Multi-Harness Kit

**English** · [简体中文](README.zh-CN.md)　｜　[Selective adoption](docs/architecture/single-vs-suite.en.md) · [Setup and rollback](docs/getting-started/README.md) · [Nine Skills](#nine-skills) · [Roles and models](references/shared/task-routing.md) · [Versions and downloads](release/README.md)

**Eddiez Multi-Harness Kit** brings together the practices and tools I use and refine across several long-running software projects. The working agreements cover how coding agents divide work, hand it off, and review it independently. A routing policy selects models by task and available quota. Deployment scripts distribute, verify, and roll back configuration across harnesses.

I use T3 Code to coordinate Codex, Antigravity, Claude Code, OpenCode, and DeepSeek Harness (DSH). I also maintain standalone installations of Codex and Antigravity.

I built the kit for my own development work. This repository shows the conventions, model preferences, and tools I actually use, along with the reasoning behind some of those choices.

If your team already has a model gateway, you can keep your scheduler and borrow the conventions for dividing and reviewing work. If you use several coding tools, you might only need the configuration and rollback scripts. The [adoption guide](docs/architecture/single-vs-suite.en.md) explains what you can use separately and where to adapt it.

A team may keep the same delivery and review agreement for months while changing the models, reasoning levels, and usage budgets available to each role several times. Embedding those choices in each project's instructions makes every update a multi-project edit. Long-running sessions can easily end up working from different versions.

## Architecture

I maintain the working agreements, model selection policy, and host configuration separately.

**Work Charter** assigns responsibility for delivery and acceptance. **Routing policy** selects a combination of harness, model, and reasoning level for the task, subject to instance capabilities and resource limits. **Distribution tools** assemble each installation's instructions and Skills from shared sources. T3 Code manages projects, worktrees, threads, and dispatch across harnesses.

```mermaid
flowchart TD
    A["Project goals and working agreement"] --> B["Work Charter · responsibilities, authority, acceptance"]
    B --> D["T3 Code · launch, delegate, resume"]
    C["Role policy · eligibility · quota"] --> D
    D --> E["Harnesses · implementation and independent review"]
    E --> F["Verify the actual user workflow"]
    F -->|As needed| G["Reassessment and retrospective"]
    G -->|Project decisions| A
    G -->|After review and approval| H["Shared instructions and Skills"]
    H -->|Generate and verify| I["Per-instance deployment and rollback"]
    I --> E
```

Projects that use the shared resolver pick up a change in candidate order on their next dispatch query. A change to a common review rule has a different verification path. It needs checks against generated standalone packages, host entry points, and actual session behavior. Reordering candidates locally requires no new kit release.

## Capabilities and design decisions

### 1. Dividing work and retaining delivery ownership

**Direct** works well when one person or agent can own the full outcome. They can delegate a focused investigation or test and still take responsibility for delivery.

**Team** suits projects with several parallel workstreams that need to come together. The coordinator (O) defines scope, interfaces, and acceptance criteria. Delivery owners (D) implement, test, and fix their parts. Only one party writes to the same code, configuration, or shared data at a time.

If a plan says “the comparison view depends on the finance module,” I want to know exactly what the front end needs to plot cumulative cash flow. When does each period start and end? Which sign denotes an outflow? In which period do we record the initial investment? Once those conventions are stable, the front end can use sample data. If the back end changes the reporting periods later, the coordinator needs to tell the developer working on the chart and check what needs rework.

For acceptance, compare the curve with the same project’s cash flow statement, period by period. In my energy modeling software, we independently verified the net present value for a single project, yet the comparison chart showed cumulative cash flow turning positive too early. The chart had left out the construction costs.

You can divide the work by module. Test the result along the path a user actually takes.

[Work Charter T3](docs/skills/work-charter-t3/README.md) · [Standalone Work Charter](docs/skills/work-charter/README.md) · [Development workflow](docs/workflows/README.en.md)

### 2. Comparing proposals and reviewing work independently

These activities require different forms of independence.

**When comparing designs**, I give models from different families the same goals, evidence, constraints, and acceptance criteria. Each develops its own view. I separate decisions the user has confirmed from assumptions we still need to test and suggestions of my own. That gives each model room to challenge the current design.

If the first round reveals a material disagreement, we can bring in more evidence or ask each author to revise their proposal in light of user feedback. If both agree, check whether they share an untested assumption. The owner can run a small experiment first or set both proposals aside.

**When reviewing a deliverable**, an independent reviewer (R) examines a stable version and the callers it affects. The sender and reviewer separately check who contributed. A thread that drafted, combined, or implemented a design cannot formally review its own work. Ordinary reviews can use an independent thread from the same model family. At equal quota pressure I prioritize finding defects in code reviews and a different perspective on design and user experience.

An independent review of my energy modeling software found that changing a policy document left its previous applicability check intact. That check also depended on the project. **Replacing one document invalidates only that assessment. Changing the project's region or market participant requires reassessing every document.** A test limited to file replacement would miss the second case.

[Design rationale](docs/decisions/t3-coordination-and-routing.en.md) · [Independent comparison](skills/project-reassessment/references/independent-comparison.md)

### 3. Choosing models, reasoning levels, and subscriptions by role

Routing tracks the role, harness instance, model, reasoning level, and quota pool separately.

For example, when OpenCode, Claude Code, and DSH use the same OpenCode Go subscription, they draw on a shared quota. We verify each instance separately for the tasks it can handle. Even with the same model, switching harnesses can change which project instructions it receives, which Skills it discovers, and which tools it can call.

| Change | Where to manage it | Effect on active work |
|---|---|---|
| Public role definitions and defaults | [Public policy](routing/policy.toml) | Ships with the kit. Projects can refer to it without copying a model table. |
| Persistent changes to local priorities | [Versioned local policy](references/shared/routing-operations.md) | Preview, apply, and roll back. Participating projects query the active version before dispatch. |
| Temporary pressure, exhaustion, or reserved capacity | [Resource limits and preferences](references/shared/resource-routing.md) | Ordinary preferences reorder interchangeable candidates for new tasks. Global and project limits apply together. |
| Repairs by the original author or follow-up by the assigned R | [Continuation checks](references/shared/routing-operations.md) | Check the actual assignment and current eligibility. Resuming work preserves the assigned identity. |

The coordinator's model does not determine the entire team's selection. Query the actual project before a new assignment, launch, or continuation. Preferences cannot relax data permissions, spending limits, or review independence.

### 4. Continuity and team replacement

In T3, a user can initiate a [full team handoff](skills/work-charter-t3/references/team-handoff.md) with one request. A new O starts in a separate thread and checks the worktree, runtime, outstanding requests, and attempts already spent, read-only. The outgoing O defines the scope of transfer and stops writing within it. The incoming O acknowledges the transfer before organizing further work. Each outstanding subtask, review, and external request retains a named owner.

**Check the authority behind project rules before choosing a successor.** A template that preselects a harness can make every routing query succeed without ever considering other eligible candidates. Even if the project guide, task template, and handoff notes all agree, trace the constraint back to a user decision, a data restriction, or a historical default.

Keep the project plan current, too. When the approach changes, revise the affected sections in place and check the dependencies and interfaces between work packages. Keep the reasons for dropping a design in the decision history. Someone taking over should be able to tell from the current plan what the project aims to deliver, how far it has come, and what can start next.

[Handoff request](docs/skills/work-charter-t3/README.md#requesting-a-handoff) · [Project Knowledge & Docs](docs/skills/manage-project-docs/README.md)

### 5. Reassessment, bounded retries, and retrospectives

Decide separately whether the technical approach remains sound and whether another attempt is justified. Even a series of valid fixes can leave the actual deliverable out of reach. Recheck the assumptions and priorities behind the work. A full reassessment normally compares independent proposals from flagship models in two families, subject to permission and resources.

After two consecutive failed attempts against one acceptance condition, test the common assumptions. After the third, pause related repairs, retries, and dispatches. Review the failure and bring evidence and options to the user. Stop earlier if the critical failure is opaque, the cost is high, or opportunities are scarce.

If the user approves one more attempt, resuming the work allows exactly one.

If that request times out, the next person checks the original request first. The server may have finished the work even though the response never arrived. A submission path that uses the [attempt ledger](references/shared/routing-operations.md) keeps that attempt reserved. Changing owners or threads gives you no extra attempts. If a script retries internally, the code that issues those calls must enforce the limit, too.

Review major milestones briefly. Unexpected consumption, user intervention to correct course, or drift from the goal calls for a formal retrospective covering both engineering causes and the decisions made at the time. Fix preventable errors in code first. Keep project-specific decisions with their design and verification records. Changes worth sharing go through the applicable review and user approval before entering common rules.

[Project Reassessment](docs/skills/project-reassessment/README.md) · [Retrospective and Rules](docs/skills/retrospective-and-rules/README.md) · [Attempt ledger](routing/attempts.py)

### 6. Deployment, verification, and rollback across seven profiles

The [assembler](skill_sources.py) uses [host profiles](profiles/hosts.toml) to select shared instructions, host adaptations, the applicable Charter, and complete Skill directories. First-party packages, optional private material outside the repository, and [third-party dependencies](external/README.md) have separate owners. Each host keeps its native configuration entry point.

The [publisher](publish_skills.py) previews the differences, recomputes the plan under a write lock, and stops if the target has changed. It tracks ownership, digests, disabled status, and per-instance recovery records. During the Feishu Skill rename, checking only the new inventory would have left the old directory behind and could have re-enabled a disabled package. The [migration map](profiles/common.toml) and [regression tests](test_distribution.py) cover this case.

During one cold start of Antigravity under T3, the instructions on disk were 29,566 bytes long. The model received only the first 23,959 bytes. The requirement to check routing before assigning work was in the missing section.

The kit now marks the beginning and end of each managed instruction block with the instance name. If an agent sees the opening marker without the matching closing marker, or the host reports truncation, its first step is to read the instructions from that instance’s configuration directory.

When verifying a deployment, distinguish what the session received at startup from what the agent read later. Check separately whether it can recover the instructions after context compaction and whether it actually queries the router before assigning work.

[Architecture](docs/architecture/README.en.md) · [Harness Ops](docs/skills/harness-ops/README.md) · [Windows workbench](workbench/README.md)

## Inspect a project's routing decision

Run these commands from the repository root with Python 3.12. The first lists public defaults. The second queries candidates for cross-module delivery of an agreed design from T3 Codex. Replace `PROJECT` with the actual project ID and keep `--cross` only if cross-harness dispatch is authorized.

```sh
python -B -X utf8 routing/resolve.py matrix
python -B -X utf8 routing/resolve.py delivery --current codex --cross --project-id PROJECT --details
```

Both commands are read-only. Neither launches a thread or calls a model. Inspect `query_constraints` for the supplied limits and `baseline_diff` for changes in the first choice and alternatives within the same permission scope. The resolver cannot authenticate the original authorization or intercept dispatches that bypass it. The [attempt ledger](references/shared/routing-operations.md) protects only submission points that use it.

## Nine Skills

[GitHub Releases](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) provides the complete kit and seven standalone packages. Each package has its own release cycle and version.

| Guide | Purpose | Availability |
|---|---|---|
| [Work Charter T3](docs/skills/work-charter-t3/README.md) | Cross-harness coordination, independent review, and team handoffs in T3 | Standalone and suite |
| [Work Charter](docs/skills/work-charter/README.md) | Delivery, authorization, and acceptance in standalone Codex | Standalone and suite |
| [Project Knowledge & Docs](docs/skills/manage-project-docs/README.md) | Keep plans current, trace dependency changes, and preserve decisions, verification evidence, and handoff notes | Standalone and suite |
| [Project Reassessment](docs/skills/project-reassessment/README.md) | Architecture assumptions, alternatives, and further investment | Standalone and suite |
| [Retrospective and Rules](docs/skills/retrospective-and-rules/README.md) | Engineering failures, decisions, and standing rules | Standalone and suite |
| [Feishu Bot Messaging](docs/skills/feishu-bot-messaging/README.md) | Messages, attachments, callbacks, and delivery verification | Standalone and suite |
| [Use PowerShell Safely](docs/skills/use-powershell-safely/README.md) | Quoting, encodings, process behavior, and WSL | Standalone and suite |
| [Harness Ops](docs/skills/harness-ops/README.md) | Loading, recovery, migration, and rollback across instances | Suite |
| [GPT-6.2 Sol Guidance](docs/skills/gpt-6-2-sol-guidance/README.md) | Execution guidance for that specific model | Suite |

To adapt parts of the kit to your project, start with the [selective adoption guide](docs/architecture/single-vs-suite.en.md). For a single Skill, use its release archive or take the complete `skills/<name>/` directory from a verified commit and retain the license. For the full suite, follow the [setup and rollback guide](docs/getting-started/README.md).

[Version history](release/README.md) · [Case studies](docs/case-studies/README.md) · [Evaluation](docs/evaluations/README.md) · [Acknowledgements](ACKNOWLEDGEMENTS.md) · [Provenance](PROVENANCE.md) · [MIT license](LICENSE)
