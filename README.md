# Multi-Harness

**English** · [简体中文](README.zh-CN.md)　｜　[Setup and rollback](docs/getting-started/README.md) · [Nine Skills](#nine-skills) · [Routing](references/shared/task-routing.md) · [Versions](release/README.md)

**A way to coordinate Codex and Antigravity through T3 Code.** Decide who owns the outcome, what counts as evidence, when to pause and how the next session can pick up the work.

Use any Skill on its own. To see how the pieces fit together, follow one report from its schedule to its reader.

## When is the report done?

> Every weekday before the market opens, generate the report automatically and deliver the text and original attachment to the intended reader.

On Monday, the agent fills in a report by hand. It makes a useful sample for discussing the content. The schedule still needs a test.

On Tuesday, the job runs on time and the messaging API returns an ID. The reader sees a card but no attachment. Check the file message and the delivery record first. Generating the report again costs time and could send the reader a duplicate.

On Wednesday, the normal schedule reads the day's data and the report passes its checks. The reader can see the text and retrieve an attachment matching the original. Save the path and the evidence so the next person knows exactly what to retest.

The [development walkthrough](docs/workflows/README.md) applies the same reasoning to other workflows. Try it with an order, a build or a data refresh.

## Who owns the work?

In **Direct**, one delivery owner takes a task from investigation through verification. Use **Team** when several workstreams need coordination. The orchestrator (O) sets priorities and integrates the work. Delivery owners (D) implement, test and repair their changes. Either arrangement can bring in an independent reviewer (R) when risk warrants it.

```mermaid
flowchart TB
    goal["Goal and acceptance criteria"] --> owner["Direct owner or Team orchestrator"]
    owner --> policy["Choose a harness, model and effort for the task"]
    policy --> codex["Codex"]
    policy --> agy["Antigravity"]
    codex --> check["Verify through the normal entry point"]
    agy --> check
    check -->|Review required| review["Independent reviewer outside the design and implementation"]
    check -->|Self-check sufficient| finish["Deliver and leave a handoff"]
    review -->|Accepted| finish
    check -->|Outcome still missing| stop["Check cause, direction and remaining attempts"]
    stop -->|Evidence and authority to continue| owner
    stop -->|Decision needed| user["Pause this work and ask the user"]
```

T3 lets a coordinator delegate to another harness. The resolver recommends a configuration. The host and owner still need to check authorization, actual dispatch and results.

- **Route by task.** Extracting a fact, reconciling conflicting accounts and choosing an architecture carry different costs of error. They can use different models and reasoning levels.
- **Adjust usage per project.** Ask the owner to prefer Gemini for a project, for example. Only new, interchangeable tasks change order. Existing bindings, independent proposals and review keep their own selection rules.
- **Test disagreements early.** For a consequential choice, get independent proposals from different model families, then find evidence that distinguishes them. Anyone who shaped the design is ineligible to review it independently.

Read the [design rationale](docs/decisions/t3-coordination-and-routing.md) and the [model and fallback table](references/shared/task-routing.md). Adapt the [policy](routing/policy.toml) to your own tools and quotas.

## When to pause

After three consecutive failed attempts at the same acceptance condition, pause related fixes, retries and dispatches. Count real business attempts inside a single outer call. After the second failure, test the premise both attempts shared. If the reason for rejection is hidden, improve observability first. Preserve the last formal attempt while looking for a way to test without spending it.

Review friction at major milestones. Investigate both technical causes and decisions after runaway retries, drift or a user intervention that saved the project. Keep the original authorization, consumed limits, outstanding actions and open acceptance checks in the handoff.

A script with its own retry loop needs enforceable limits and visibility at the script or scheduler layer. Use the [scenario suite](evals/multi-harness/README.md) to test how an agent responds.

## Try it locally

From the repository root, use Python 3.12 to list model choices and see which independent proposal to request when Astra leads. Both commands are read-only and make no model calls.

```sh
python -B -X utf8 routing/resolve.py matrix
python -B -X utf8 routing/resolve.py proposals --current codex --leader-model gpt-6.3-astra --cross
```

**For a single Skill**, pick a guide below and install the full `skills/<name>/` directory. **For the suite**, [preview your host's changes](docs/getting-started/README.md) before applying them. Local overrides and external integrations are optional.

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

All nine directories can be used separately. Independently versioned packages get their own tags. Check the [version guide](release/README.md) and [GitHub Releases](https://github.com/eddiez529/multi-harness/releases) before installing. The main branch can contain unreleased changes.

## Explore

[Architecture](docs/architecture/README.md) · [Windows workbench](workbench/README.md) · [Cases](docs/case-studies/README.md) · [Evaluation](docs/evaluations/README.md) · [External tools](external/README.md) · [Acknowledgements](ACKNOWLEDGEMENTS.md) · [Provenance](PROVENANCE.md) · [MIT license](LICENSE)
