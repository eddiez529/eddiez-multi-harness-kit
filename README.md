# Multi-Harness

**English** · [简体中文](README.zh-CN.md)　｜　[Setup and rollback](docs/getting-started/README.md) · [Nine Skills](#nine-skills) · [Routing](references/shared/task-routing.md) · [Versions](release/README.md)

I use T3 Code to coordinate Codex and Antigravity on projects that run for months. This repository holds my workflows, model selection policy and tools for distributing instructions and Skills to each installation.

## Why does the new file still say “verified”?

I was building an energy modelling application. Before running a market simulation, a user can select a policy document, check a clause and confirm that it applies to the project.

An independent review caught a bug. Replace version 1 of the file with version 2 and the UI still said **“verified as applicable.”**

Reproducing it was easy. Deciding how much work to make the user repeat was harder. Clear the whole form on every edit and they'd have to re-enter clauses they hadn't touched. Watch only the file and we'd miss another case. What if the document stayed the same but the project moved to a different region?

We ended up with two rules.

| What changed | What the application does |
|---|---|
| The document, clause or date for a single entry | Clear that confirmation only. Keep the text for comparison. |
| The project region or market participant | Require a fresh check of every entry. Keep the original text. |

A handoff that says “fixed stale state on file replacement” will probably get the next developer to test version 1 against version 2. The part I most want them to remember is the second row. **The file can stay the same and the conclusion can still expire.**

That's why I keep revising how I work with agents. Git records the code. The assumptions behind a decision can easily end up in a session nobody ever opens again.

## How I run a change

For a small fix I usually have one agent investigate, implement and verify it. That's **Direct**. When several workstreams need coordination, I use **Team**. The orchestrator (O) defines acceptance and integrates the work. Delivery owners (D) implement, test and repair their changes. In either arrangement, when independent review is needed, a reviewer (R) who took no part in design or implementation gets a stable revision.

I separate two conversations.

- **Before choosing a design**, I give models from different families the same facts and constraints and ask for independent proposals. If they agree, I look for an assumption neither one tested.
- **Once there's a working version**, I ask a reviewer to find an operation that breaks it. Changing the region while keeping the file is a good regression case.

Retries count too. After the second failure, check the premise the attempts shared. After three consecutive failed attempts at the same acceptance condition, pause and ask the user. A script launched once can make three real submissions. The loop itself needs to count attempts, record the cause and stop.

[Work Charter for T3](docs/skills/work-charter-t3/README.md) · [Daily workflow](docs/workflows/README.md) · [Retrospectives](docs/skills/retrospective-and-rules/README.md)

## Distributing one set of rules to four installations

While migrating this repository I renamed the Feishu Skill from `feishu` to `feishu-bot-messaging`. I simulated an upgrade on a machine that still had the old version. The preview showed an addition and no removal. The publisher only iterated over the new profile. Once I took `feishu` off that list, it never looked in `feishu/` again.

The [publisher](publish_skills.py) now looks up the previous directory in a [rename map](profiles/common.toml) and checks its files against the last installation receipt. It stops if the copy was edited locally or both names exist. Codex needs one more check. If the user disabled the old path, would renaming the folder switch that Skill back on? See the [regression tests](test_distribution.py).

```mermaid
flowchart TB
    S["Shared instructions + host fragment"] --> C["Compose entry"]
    T["T3 Charter core"] -->|T3 only| C
    C --> E["AGENTS.md / GEMINI.md"]
    P["Profile + Skill sources"] --> D["Compare receipts and installed files"]
    D --> V["Shared CLI and workbench preview"]
    V -->|CLI apply| F["Instance skills directory"]
```

- **Instructions.** [`skill_sources.py`](skill_sources.py) takes the core instructions for both T3 entries from one Charter. Standalone Codex uses the original Charter. Standalone Antigravity keeps its own workflow.
- **Packages.** [`profiles/`](profiles) selects what belongs in each installation. First-party Skills, optional local configuration and [external dependencies](external/README.md) have separate sources. Resolve duplicate providers before installing.
- **Apply and restore.** The [workbench](workbench/README.md) shows live differences and lets you rehearse in a separate copy. The CLI recomputes the plan under a write lock and stops if the preview is stale. Keep each receipt to roll back that instance.

## See where a task would go

I change models often enough that I don't want to edit nine Skills every time. The working agreement assigns responsibility. [`routing/policy.toml`](routing/policy.toml) selects a harness, model and reasoning level for each task.

Try these read-only commands from the repository root with Python 3.12. Neither starts a model.

```sh
python -B -X utf8 routing/resolve.py matrix
python -B -X utf8 routing/resolve.py delivery --current codex --cross --details
```

The second command asks where Codex would send a cross-module implementation task. Without a project ID it reads the global preference. Under the default policy, `target` points to Gemini in Antigravity and `alternatives` includes GPT in Codex. For a real dispatch, supply T3's `--project-id` to include the project's usage preference.

The [routing table](references/shared/task-routing.md) reflects my workload and two subscription pools. Try it with [cases from your own projects](docs/evaluations/README.md). Only new, interchangeable tasks change priority. Existing assignments, independent proposals and review follow their own rules.

## Nine Skills

| Guide | What it helps with | Versioning |
|---|---|---|
| [Work Charter for T3 Code](docs/skills/work-charter-t3/README.md) | Coordinate delivery, review and long-running work in T3 | Independent |
| [Work Charter](docs/skills/work-charter/README.md) | Choose Direct or Team in standalone Codex | Independent |
| [Project Knowledge & Docs](docs/skills/manage-project-docs/README.md) | Keep decisions, procedures and outstanding checks discoverable | Independent |
| [Project Reassessment](docs/skills/project-reassessment/README.md) | Decide whether a troubled approach is worth another attempt | Independent |
| [Retrospective and Rules](docs/skills/retrospective-and-rules/README.md) | Trace the failure and the decisions that let it continue | Independent |
| [Feishu Bot Messaging](docs/skills/feishu-bot-messaging/README.md) | Check delivery of messages and attachments, diagnose menus and card callbacks | Independent |
| [Use PowerShell Safely](docs/skills/use-powershell-safely/README.md) | Handle quoting, encoding, process exits and WSL boundaries | Independent |
| [Harness Ops](docs/skills/harness-ops/README.md) | Verify installation, discovery, effective behavior and recovery | Suite |
| [GPT-6.2 Sol Guidance](docs/skills/gpt-6-2-sol-guidance/README.md) | Apply optional guidance only when running GPT-6.2 Sol | Suite |

Each Skill can be installed on its own. For the full suite, [preview changes to each installation](docs/getting-started/README.md) first. Independently versioned packages get their own tags. Check the [version guide](release/README.md) and [GitHub Releases](https://github.com/eddiez529/multi-harness/releases) before installing. The main branch can contain unreleased changes.

## Explore

[Architecture](docs/architecture/README.md) · [Windows workbench](workbench/README.md) · [Cases](docs/case-studies/README.md) · [Evaluation](docs/evaluations/README.md) · [External tools](external/README.md) · [Acknowledgements](ACKNOWLEDGEMENTS.md) · [Provenance](PROVENANCE.md) · [MIT license](LICENSE)
