# Eddiez Multi-Harness Kit

**English** · [简体中文](README.zh-CN.md)　｜　[Selective adoption](docs/architecture/single-vs-suite.en.md) · [Setup and rollback](docs/getting-started/README.md) · [Look up a command](#look-up-a-command) · [Four core Skills](#four-core-skills) · [Roles and models](references/shared/task-routing.md) · [Versions and downloads](release/README.md)

**Eddiez Multi-Harness Kit** is the set of AI development tools I use across several long-running software projects. I use T3 Code to coordinate Codex, Antigravity, Claude Code, OpenCode, and DeepSeek Harness (DSH).

A project can keep the same integration owner and acceptance criteria for months. Which model to use for the next task, and how much reasoning it needs, depend on the work and the quota available that day.

For example, I can give Gemini priority for new work on one project this week. The original developer finishes the module already in progress, and the same reviewer follows up on it. When the preference expires, the previous routing policy takes effect again. I can manage all of this in one place.

## Look up a command

I don't remember every command. When a project reaches a milestone, I sometimes want advice on whether to change leads. Should I ask for a handoff assessment or start a handoff?

In T3 Code, [install the optional `mh-help` folder](docs/getting-started/README.md#optional-composer-guide), type `:mh` and select `mh-help`. The Chinese quick reference opens in your draft. Reading it there sends no message and makes no model request.

| What I want to do | What I can say |
|---|---|
| Ask whether to hand over the work | 接续评估 |
| Keep the team and check which rules apply now | 刷新规则 |
| Compare the three ways to work | 协作模式 |
| Close out the current work and leave the handoff for later | 形成 Checkpoint |
| Have a new owner pick up the work | 从 Checkpoint 接续，以 Direct 继续 |
| Hand over the work and switch modes in one request | 工作转交，改用 Team+A |
| Hand over the work and assess the project under the new rules | 采纳新版并体检 |

Undo the expansion or remove the guide before writing your request. You can also describe the outcome in your own words.

Without installing the optional folder, open the [full command guide](docs/commands.md) or run `python -B scripts/mh_help.py help compare` at the suite root to look up a design comparison. Both work offline.

## Architecture

I built the kit for my own development work. I maintain three parts separately because I use them together but change them at different rates.

- **Work Charter** defines who designs, implements, integrates, and accepts the work, and how responsibilities transfer.
- **Routing policy** selects an eligible harness, model, and reasoning level for a task, given the capabilities of each instance and the available resources.
- **Distribution tools** assemble instructions and Skills from shared sources and keep installation and rollback records for each instance.

T3 Code manages projects, worktrees, threads, and dispatch across harnesses.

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

If your team already has a model gateway, you can keep your scheduler and borrow the conventions for dividing and reviewing work. If you use several coding tools, you might only need the configuration and rollback scripts. The [adoption guide](docs/architecture/single-vs-suite.en.md) explains the dependencies and where to adapt each part.

## Capabilities and design decisions

### 1. Dividing work and retaining delivery ownership

Use **Direct** for a one-off investigation, a single delivery step, a small change exempt from independent review, or a task that explicitly calls for a two-stage model. The delivery owner (D) investigates, implements, verifies, and fixes the result. D can delegate a well-defined part of the investigation. Prefer Team or Team+A when delivery spans several modules and stages or when you expect to bring the same independent reviewer back for multiple rounds.

**Team** suits projects with several modules moving forward in parallel. The user and coordinator (O) agree on the overall plan and major technical decisions. O coordinates work, integrates results and submits them for review.

**Team with Architect (Team+A)** suits long projects where design decisions come up repeatedly. The user works mainly with the architect (A) and can also talk directly to O. After each major stage, O presents the results. A and the user discuss how they worked in practice and whether the next stage should follow the original plan.

In both team modes, D proposes how to implement and verify a stage. O checks the goal, dependencies and risks. Once they agree, D implements, tests and repairs the result. Routine work within the plan proceeds directly. Only one party writes to the same code, configuration or shared data at a time.

The [role guide](skills/work-charter-t3/SKILL.md#role-index) shows where each person starts and which decisions belong to someone else. If the architect infers an additional need, they ask the user about it in plain language. Until the user confirms it, the idea remains a hypothesis.

In my energy modeling software, the net present value for a single project checked out, yet the comparison chart showed cumulative cash flow turning positive too early. Comparing the chart with the cash flow statement period by period revealed that the chart had left out the construction costs.

For this kind of investigation, one agent can trace the net present value calculation, another can check which fields the comparison view reads, and a third can look up the original decisions about the construction period. I usually ask lightweight agents with the right access to make a first pass in parallel. They point to the original records, flag contradictions, and identify gaps. The owner then checks the figures against the source data for the same project and period.

For the comparison view, first agree on period boundaries, the signs of cash flows, and when to record construction costs. If construction takes two years instead of one, the cash flow statement and the chart must apply the [same rules](skills/work-charter-t3/references/architecture-and-chassis.md#spine). Once the interface is stable, the front end can use sample data. If the back end changes the reporting periods, the developer working on the chart needs to know.

For acceptance, check the entire curve against a real project. **You can divide work by module. [Test the result along the path a user actually takes](skills/work-charter-t3/references/engineering-guardrails.md).**

[Work Charter T3](docs/skills/work-charter-t3/README.md) · [Development workflow](docs/workflows/README.en.md)

### 2. Comparing proposals and reviewing work independently

When diagnosing a bug, it makes sense to divide the evidence among several investigators. When deciding whether to redesign the calculation module, I give models from different families **the same facts and constraints** and ask each to judge where the problem lies and how much to change.

With Work Charter T3 installed, you can make three kinds of requests in a project conversation. Available models depend on your permissions and quota.

| Request | Who contributes |
|---|---|
| Compare proposals (方案竞争) | Usually two model families. If the lead qualifies and has independently drafted a solution before seeing other opinions, invite just the other family. Otherwise, invite both. |
| Three-way comparison (三旗舰方案竞争) | Start with an existing draft. Invite two families to assess it, based on which family led the design. Without a draft, the qualified lead must write an independent proposal before seeing the other two. Otherwise, request three independent proposals. |
| Fresh independent comparison (三旗舰独立方案竞争) | The lead organizes and synthesizes the results. By default, three families each start in a fresh session and form their own judgment. |

For a fresh comparison, ask for three original designs or say “Have all three assess the current draft independently.” For a critique, give everyone the same revision. For original designs, share confirmed requirements and hold back earlier drafts and opinions until the first round is complete. Even unanimous recommendations can rest on the same untested assumption.

After a revision, I might ask, “Have the same two reviewers take another look separately. Do their counterexamples still hold?” If I suspect the problem lies outside the calculation module, I start fresh sessions and hold back the proposed redesign. I give each reviewer just the cash flow statement, the comparison chart, and the agreed calculation rules, then ask them to find the first period where the figures disagree.

**Formal review** depends on who actually contributed. Anyone who designed, combined, or implemented the work is ineligible to review it. Among qualified reviewers facing similar quota constraints, I prioritize defect detection for code and a different model family from the author’s for design and user experience.

For example, what happens to an applicability check when a policy document changes? In the energy model, replacing the document invalidates the assessment of the corresponding provisions. Changing the project’s region or the party trading in the market requires reassessing every document. A test limited to file replacement could easily miss the second case.

[Design rationale](docs/decisions/t3-coordination-and-routing.en.md) · [Independent comparison](skills/work-charter-t3/references/independent-comparison.md)

### 3. Choosing models, reasoning levels, and subscriptions by role

Under the [public policy](routing/policy.toml), Astra defaults to Medium for a local change, High for back-end work, and XHigh for complex analysis. When the user names a model, instance or reasoning level, skip automatic ranking and the default candidate list. [Check the registered instance, full model ID and billing pool](references/shared/task-routing.md#明确指定与自动选型). Ask for approval if the combination is unregistered or metered. Fill in missing details from a unique registration and ask if several match. Otherwise, cross-module delivery, back-end and stateful work prefer Astra High and can move to Neon High based on project preferences and quota. Complex summaries use Neon XHigh on the Gemini route.

The harness matters, too. Instances can differ in which instructions they load, which tools they offer, and which tasks they have been verified to handle. When OpenCode, Claude Code, and DSH use one OpenCode Go subscription, **all three draw on the same quota, and each qualifies separately for its roles**.

| What you want to change | Effect on subsequent work |
|---|---|
| [Which model a role normally uses](references/shared/routing-operations.md) | Preview and activate a new priority order locally. Projects using the shared resolver pick it up at the next dispatch without a new kit release. |
| [Which subscription a project should favor this week](references/shared/routing-operations.md#settings) | Only ordinary new assignments with eligible alternatives change order. When the preference expires, the resolver rechecks the project and global settings then in force. |
| [Which tasks can use reserved quota](references/shared/resource-routing.md) | All active limits apply together. If a pool is reserved for review, temporarily marking it as tight still leaves it unavailable for development. |
| [Who finishes a task in progress](skills/work-charter-t3/references/team-handoff.md#额度调整与-d-接管) | By default the original owner finishes it. To switch early, reconcile changes and outstanding requests first. Once responsibility transfers, the successor handles repairs in that scope. |

### 4. Continuity and team replacement

If the rules have changed and the team is still a good fit, ask the current thread to [**refresh the rules**](skills/work-charter-t3/references/team-handoff.md#先确认接续范围) (刷新规则). The owner checks the installed version, reads the changes that affect the next step, and keeps the current assignments and progress.

Start in any of the three modes. A team can stay together across stages. A formal mode change starts with a **checkpoint** that another team can pick up. The new team takes shape according to the chosen mode. Even when you replace only O, the incoming O assigns new delivery agents.

For example, ask the team to prepare a checkpoint (形成 Checkpoint) on your development machine today. Tomorrow, on another machine, ask to resume in Direct (从 Checkpoint 接续，以 Direct 继续). The outgoing team records changes, restrictions and outstanding work. The successor checks the matching materials, later changes and any existing takeover before continuing authorized work. The two machines can be online at different times. File transfers and Git pushes require their own authorization. A work handoff (工作转交) combines both steps.

If you also want the incoming team to assess the whole project under the new rules, explicitly request [采纳新版并体检](skills/work-charter-t3/references/upgrade-and-assess.md#upgrade-assess). The team takes charge of time-sensitive commitments, pauses routine assignments, and checks the results independently before reading the outgoing team’s assessment. Routine assignments resume within the approved scope once you confirm the proposed actions and the team updates the documentation. An ordinary handoff skips this assessment.

**Check the authority behind project rules before choosing a successor.** A template that preselects a harness can make every routing query succeed without ever considering other eligible candidates. Even if the project guide, task template, and handoff notes all agree, trace the constraint back to a user decision, a data restriction, or a historical default.

In Team+A, the architect writes the overall plan. The coordinator maintains progress and handoff records. The plan describes the intended outcome and the shared capabilities the project must retain. The working agreement records current progress and the plan revision in use. Keep the reasons for dropping a design in the [decision history](skills/work-charter-t3/references/plan-and-allocation.md#同一次交付维护文档).

I keep the project entry short and list the files or sections to read in full when resuming work. A long README can hold both the current agreement and years of history. The incoming owner reads the current sections to find out who can write and what remains on hold, then follows the history as needed. For an introduction, see the [portable project guide (Chinese)](docs/MULTI-HARNESS.md).

[Handoff request](docs/skills/work-charter-t3/README.md#switching-computers) · [Project Knowledge & Docs](docs/skills/manage-project-docs/README.md)

### 5. Reassessment, bounded retries, and retrospectives

Decide separately whether the technical approach remains sound and whether another attempt is justified. Even a series of valid fixes can leave the actual deliverable out of reach. Recheck the assumptions and priorities behind the work. A full reassessment normally compares independent proposals from flagship models in two families, subject to permission and resources.

When work first comes back, find where it went off course. O corrects an assignment that went beyond the user's decision. If the stage plan missed a requirement, D revises it and checks the revision with O. D fixes implementation defects.

Count failures against the agreed outcome. Several reviewers reporting the same problem in one attempt count as one failure. Changing the entry point does not clear a streak against the same requirement. After two consecutive failures, check the shared assumption. After the third, pause related repairs, retries, and dispatches. [Review the failure](skills/work-charter-t3/references/retrospect.md#stop-report) and bring evidence and a recommendation to the user. Stop earlier if the cause is unclear, the cost is high, or opportunities are scarce.

If the user approves one more attempt, try only once. **If the user lets you resume after three consecutive failures, pause again after each failure until the same requirement is met, even if you have attempts left.**

If that request times out, the next person checks the original request first. The server may have finished the work even though the response never arrived. A submission path that uses the [attempt ledger](references/shared/routing-operations.md) keeps that attempt reserved. Changing owners or threads gives you no extra attempts. If a script retries internally, the code that issues those calls must enforce the limit, too.

Review major milestones briefly. Unexpected consumption, user intervention to correct course, or drift from the goal calls for a formal retrospective covering both engineering causes and the decisions made at the time. Fix preventable errors in code first. Keep project-specific decisions with their design and verification records. Changes worth sharing go through the applicable review and user approval before entering common rules.

[Project Reassessment](docs/skills/project-reassessment/README.md) · [Retrospective and Rules](docs/skills/retrospective-and-rules/README.md) · [Attempt ledger](routing/attempts.py)

### 6. Deployment, verification, and rollback across five T3 profiles

A shared list lets selected instances use the same local instructions and private Skills. Third-party tools are a separate choice. For example, adding an internal handbook to a new instance leaves cached tools alone.

If a private source goes offline, keep the installed copy and its ownership record. To withdraw the private layer, preview the affected directories and check local edits. The publisher removes only copies it still manages.

The [assembler](skill_sources.py) uses [host profiles](profiles/hosts.toml) to select shared instructions, host adaptations, the applicable Charter, and complete Skill directories. First-party packages, optional private material outside the repository, and [third-party dependencies](external/README.md) have separate owners. Each host keeps its native configuration entry point.

The [publisher](publish_skills.py) previews the differences, recomputes the plan under a write lock, and stops if the target has changed. It tracks ownership, digests, disabled status, and per-instance recovery records. During the Feishu Skill rename, checking only the new inventory would have left the old directory behind and could have re-enabled a disabled package. The [migration map](profiles/common.toml) and [regression tests](test_distribution.py) cover this case.

During one cold start of Antigravity under T3, the instructions on disk were 29,566 bytes long. The model received only the first 23,959 bytes. The requirement to check routing before assigning work was in the missing section.

The kit now marks the beginning and end of each managed instruction block with the instance name. Check global and project instructions separately. If the agent sees the opening marker but the closing marker is missing, it reads the global instructions from that instance’s configuration directory. If the host reports that it cut off the project rules, the agent reads the relevant file in the current checkout.

When verifying a deployment, distinguish what the session received at startup from what the agent read later. Check separately whether it can recover the instructions after context compaction and whether it actually queries the router before assigning work.

[Architecture](docs/architecture/README.en.md) · [Harness Ops](docs/skills/harness-ops/README.md) · [Windows workbench](workbench/README.md)

### 7. Checking workspaces and dependencies

After a tool upgrade, can you delete the old directory? While tidying up a server, I found two services still using binaries from an application that had stopped running. Removing its installation directory could have taken down both DNS and the reverse proxy at the next restart.

With the suite installed, ask the agent to review existing assets (`存量治理`). You can narrow the request to one tool. The agent checks installation paths, launchers, project declarations, and recovery records within the agreed scope. It considers three questions separately. Which files do you still need? Are they worth moving? Where should new files go?

You can also run the [local inventory tool](workbench/inventory.en.md) directly. On its first run, `scan` compares directory contents with your declarations. Save snapshots to compare changes over time. Use `inspect` to check specific sources, such as launch scripts that may still reference an old path. If the search finds no references, check what it covered. Moving files, uninstalling software, and deleting data each require appropriate authorization.

### 8. Coordinating changes to shared infrastructure

A service moves. Three projects confirm the switch. Can you retire the old endpoint? A quarterly recovery job may still rely on it.

Project owners check dependencies with the service owner before a change and report the outcome afterwards. The service owner contacts affected projects. Routine updates can wait until the next relevant task without waking every project.

Use `设施交接检查` to compare handoffs with the configuration, deployment records and consumer checks you have authorized. The report distinguishes whether the change took effect, which consumers verified it and where others may be missing. The [local checker](workbench/facility.en.md) defaults to a read-only inquiry. Unobserved control panels and gaps in history remain unknown. Daily collection requires separate setup.

## Inspect a project's routing decision

Run the following commands from the repository root with Python 3.12. These examples assume T3 Codex is the caller. Replace `PROJECT` with the actual project ID. Keep `--cross` only when cross-harness dispatch is authorized.

```sh
python -B -X utf8 routing/resolve.py matrix
python -B -X utf8 routing/resolve.py status --current codex --project-id PROJECT --cross
python -B -X utf8 routing/resolve.py backend --current codex --project-id PROJECT --cross --model AS --effort xhigh --details
python -B -X utf8 routing/resolve.py named --role backend --current codex --project-id PROJECT --cross --model AS --effort xhigh
```

- `matrix` lists the public defaults.
- `status` uses a single snapshot to show the first choice for each of 13 ordinary roles, the preference and its source, expiry, expected fallback, and restrictions. It tells you who would get a new assignment under those conditions.
- The third command filters the automatic selection to Astra XHigh. Check `query_constraints` for the filters and `baseline_diff` for their effect on the first choice and alternatives.
- Use the fourth command when the user explicitly asks for Astra XHigh. Check `target`, `pool`, `billing`, and `limits` for the registered combination, billing pool, billing method, and restrictions. The lookup does not start a model.

These commands only read local settings. They neither start a model nor request balances from a provider. Check the host’s records for work already in progress. The resolver cannot intercept calls that bypass it, and the [attempt ledger](references/shared/routing-operations.md) covers only submission points that use it.

## Four core Skills

The default installer distributes the four Skills below. The suite also includes `mh-help` for users who want to install the composer guide separately.

| Entry | When to use it |
|---|---|
| [Work Charter T3](docs/skills/work-charter-t3/README.md) | Deliver, review, inspect or hand off work. Update [plans and decisions](docs/skills/manage-project-docs/README.md) during delivery. You can also [reassess a direction](docs/skills/project-reassessment/README.md) or [review an incident or rule](docs/skills/retrospective-and-rules/README.md) independently. |
| [Harness Ops](docs/skills/harness-ops/README.md) | Diagnose discovery, deployment and recovery |
| [PowerShell](docs/skills/use-powershell-safely/README.md) | Troubleshoot command arguments, text encoding, processes, and Windows automation |
| [Feishu](docs/skills/feishu-bot-messaging/README.md) | Handle messages, menus, callbacks and receipts |

New releases ship one suite. Existing standalone releases remain at their original versions. [Adapt selected methods](docs/architecture/single-vs-suite.en.md) to your tools.

[Version history](release/README.md) · [Case studies](docs/case-studies/README.md) · [Evaluation](docs/evaluations/README.md) · [Acknowledgements](ACKNOWLEDGEMENTS.md) · [Provenance](PROVENANCE.md) · [MIT license](LICENSE)
