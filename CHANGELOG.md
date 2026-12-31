# Changelog

## Multi-Harness · suite 0.13.0

[套件描述](release/series/suite-v0.13.0.toml) · [工作章程](docs/skills/work-charter-t3/README.zh-CN.md) · [口令速查](docs/commands.md) · [PowerShell 指南](docs/skills/use-powershell-safely/README.zh-CN.md)

- **分工与项目文档。** 新增架构师、统筹者、交付负责人和独立审查者四张角色指南。跨模块分期交付或预计多轮复审时优先组队。在 Team+A 中，架构师主笔总体方案，统筹者在交付期间写入定稿并登记版本。架构师还要核对项目入口是否混入了只适用于统筹者的做法。
- **跨模块验收与审查。** 第九项工程检查用同一份输入核对写入、转换、读回和实际使用的结果。审查者按同一套标准判断哪些问题必须拦住、哪些需要补证、哪些改进可以后置。用户明确要求支持的输入，即使被安全拒绝，也仍然没有达到验收要求。
- **交接与体检。** 新增专项口令“采纳新版并体检”。先落实未决责任，再独立核查方向、承诺保留的能力、各环节的一致性、文档分工及权限。用户确认并完成文档整理后，恢复获准且未暂停的工作。普通交接不触发这套流程。速查共 40 项，其中常用入口仍为 23 项。
- **规则维护。** 项目重评、项目复盘、规则审议和文档审计补上起始方法链接。同类问题反复出现时，检查规则放在哪里、何时执行，并分别记录交付情况和实际效果。工作台按团队分工和审查场景跟踪相关方法页的变化。
- **PowerShell。** 补充外部参数、空数组和有序字典、进程结果的排查方法。磁盘空间采样沿用原有示例。新增按需查阅的 Windows 自动化指南，涵盖 Office、快捷方式、计划任务、云同步文件和跨版本调用。

**升级提醒**　四个核心 Skill 仍随套件发布。请一起更新使用中的指令、章程和方法页。已选装 [mh-help](docs/getting-started/README.md#选装输入框速查) 的用户需单独核对并更新速查，目录版本为 `2026-12-31.1`。

[Release inputs](release/series/suite-v0.13.0.toml) · [Work Charter](docs/skills/work-charter-t3/README.md) · [Command guide](docs/commands.md) · [PowerShell guide](docs/skills/use-powershell-safely/README.md)

- **Roles and documentation.** Four guides cover the architect, coordinator, delivery owner, and independent reviewer. Prefer a team for staged delivery across modules or repeated reviews. In Team+A, the architect writes the overall plan. During delivery, the coordinator records the final text and its revision. The architect also checks that the project’s entry instructions exclude practices specific to the coordinator.
- **Acceptance and review across modules.** The ninth engineering check follows the same input through writing, conversion, reading, and actual use. Reviewers apply common criteria to distinguish blockers, evidence gaps, and improvements that can wait. Safely rejecting input that the user explicitly required the project to support still fails acceptance.
- **Handoffs and assessment.** The new “采纳新版并体检” request assigns responsibility for outstanding work before an independent check of project direction, promised capabilities, consistency across stages, documentation roles, and permissions. After the user confirms the decisions and the team updates the documentation, authorized work can resume unless another hold applies. Ordinary handoffs skip this assessment. The guide now lists 40 commands, including the same 23 common ones.
- **Rule maintenance.** Project reassessment, retrospectives, rule review, and documentation audits now link to their starting procedures. When a problem recurs, check where the rule appears and when it applies. Track delivery and effectiveness separately. The workbench tracks changes to the methods used in team assignments and reviews.
- **PowerShell.** The guide expands troubleshooting for external arguments, empty arrays, ordered dictionaries, and process results. It retains the existing example of how to measure free disk space. A new Windows automation reference covers Office, shortcuts, scheduled tasks, cloud-synced files, and calls across PowerShell editions.

**Upgrading**　The suite still ships four core Skills. Update the instructions, charter, and methods you use together. If you installed [mh-help](docs/getting-started/README.md#optional-composer-guide), check and update it separately. The catalog revision is `2026-12-31.1`.

## Multi-Harness · suite 0.12.0

[套件描述](release/series/suite-v0.12.0.toml) · [工作章程](docs/skills/work-charter-t3/README.zh-CN.md) · [日常工作流](docs/workflows/README.md) · [设施交接](workbench/facility.md#请求需要什么结果)

- **协作与交接。** 增加 Team+A。可以只形成交接点，稍后在原机或另一台机器接续。刷新规则保留当前分工，正式换模式才重新组队。口令速查增至 39 项，新增阶段回看与分时接续评估场景。
- **交付与审查。** 对照上游承诺和指定复用对象，核实默认开关、主来源和回退路径。新增八项工程检查。先说明结论、影响和取舍，技术依据留在交接和记录中。项目体检能按标题或锚点给出准确的行号与字节范围。
- **失败与恢复。** 不同承诺分别计次。多个承诺连续两轮以上在同一前提上失守，先重评路线。同一承诺连续三次失败后，即使获准恢复且还有次数，再次失败也会暂停。
- **模型选择。** 点名查询与自动筛选分开。主力订阅偏好保留符合条件且额度正常的首位 Go 取证和研究候选。三旗舰比较明确区分现稿评议和独立构思。
- **多端安装与设施交接。** 按清单选择共享指引、私人包和第三方来源，核对安装归属后再撤回。工具设置变化要在实际加载的进程和会话中核实。设施交接可以区分送达、实质答复与发起方验证，保留后续补证和未决事项。

**升级提醒**　已接入尝试账本的用户，请一起更新负责读写和派发的入口。旧程序能读取同一份账本，却可能在恢复后再次失败时继续放行。新版设施回执按需启用，启用前先备份并核对手动及定时入口。回退时保留新增记录。

[Release inputs](release/series/suite-v0.12.0.toml) · [Work Charter T3](docs/skills/work-charter-t3/README.md) · [Daily workflows](docs/workflows/README.en.md) · [Shared infrastructure](workbench/facility.en.md#what-counts-as-a-result)

- **Collaboration and handoffs.** Team+A adds an architect to the team. You can create a checkpoint now and resume later on the same or another machine. Refreshing the rules keeps assignments in place. A formal change of mode starts a new team. The quick reference now covers 39 commands. A new evaluation scenario covers stage reviews and resuming work later.
- **Delivery and review.** Check earlier commitments and requirements to reuse existing work. Verify the defaults, primary sources, and fallback paths. Eight engineering checks guide this work. Lead with the conclusion, impact, and tradeoffs. Keep technical evidence in handoffs and project records. The project health check reports exact line and byte ranges for a heading or anchor.
- **Failures and recovery.** Count failures separately for each commitment. If the same assumption fails across multiple commitments for two or more consecutive rounds, reassess the approach first. After three consecutive failures on one commitment, pause again on each further failure, even with permission to resume and attempts left.
- **Model selection.** Explicit requests now have a separate lookup. For evidence gathering and research, an eligible Go candidate that ranks first keeps its place while its quota is healthy, even if you prefer a primary subscription. Three-way comparisons distinguish reviewing a draft from developing proposals independently.
- **Installation and infrastructure handoffs.** Select shared instructions, private packages, and third-party sources from a manifest. Verify ownership before removing installed copies. Check tool settings in the process and session that loaded them. Infrastructure handoffs distinguish delivery, a substantive reply, and verification by the requester. They retain follow-up evidence and open items.

**Upgrade note.** If you use the attempt ledger, update all readers, writers, and dispatchers together. Older programs can read the same ledger but may let work continue if a resumed attempt fails. The new infrastructure receipts are optional. Before enabling them, back up your records and check both manual and scheduled entry points. Keep new records if you roll back.

## Multi-Harness · suite 0.11.0

[Release inputs](release/series/suite-v0.11.0.toml) · [Work Charter T3](docs/skills/work-charter-t3/README.md) · [Daily workflows](docs/workflows/README.en.md)

- **Stage planning.** The user and coordinator agree on direction and architecture. The delivery owner proposes the stage plan, resolves tradeoffs with the coordinator and normally implements it. Routine work within the agreed plan proceeds directly.
- **Review and recovery.** Trace the first mismatch to the assignment, stage plan or implementation. Count failures by acceptance condition across entry points and reviewers. Recheck shared assumptions after two consecutive failures and pause affected work after three.
- **Evaluation.** Scenarios 09 and 10 cover stage planning and the evidence needed to accept a delivery.

## Multi-Harness · suite 0.10.0

[Release inputs](release/series/suite-v0.10.0.toml) · [Shared infrastructure checks](workbench/facility.en.md) · [Command guide](docs/commands.md)

- **Shared infrastructure.** Work Charter T3 connects service changes to project handoffs. Track acknowledgements and consumer verification separately, including infrequent backup and recovery jobs.
- **Local checks.** Use `设施交接检查` or `scripts/facility_check.py` to compare approved evidence with handoff records. A read-only check reports missing sources and gaps in coverage. Daily collection is optional. The command guide and `mh-help` include the new entry.
- **T3 routing.** An explicit model, instance or effort applies to the current assignment. Automatic routing adds Neon High alternatives for cross-module delivery, backend and stateful work, and Neon XHigh for complex summaries. Existing bindings, hard limits and independent review still apply.

## Multi-Harness · suite 0.9.0

[Release inputs](release/series/suite-v0.9.0.toml) · [Setup and rollback](docs/getting-started/README.md) · [Command guide](docs/commands.md)

- **One suite, four core Skills.** Work Charter T3 now includes project documentation, design reassessment and retrospectives. Harness Ops, PowerShell and Feishu keep their own entry points. Older standalone packages and tags remain available.
- **Project continuity.** After handoff, context compaction or a checkout change, read the applicable project requirements before acting. The project health check can verify named sections and report their line ranges.
- **Offline help.** Browse the public catalog in Markdown or the terminal. The optional [`mh-help` folder](optional/skills/mh-help/SKILL.md) adds a Chinese quick reference to the T3 composer. Copy it separately to the selected instance. Default distribution leaves it untouched.
- **Upgrading.** Check the [migration notes](skills/work-charter-t3/references/migration.md) and keep original instructions and copies available for frozen hosts.

## Multi-Harness · suite 0.8.0

[Release inputs](release/series/suite-v0.8.0.toml) · [Inventory CLI](workbench/inventory.en.md)

- Compare local declarations with observed directories, trace references and possible rollback dependencies, and preserve the last complete observation when a check is incomplete. Skill rehearsals and snapshot exports now record their writes.
- Work Charter 0.15.2 and Work Charter for T3 Code 0.6.2 separate trial access from future requirements, check shared resources before parallel work, and track which choices a user actually approved.
- Project Knowledge & Docs 0.9.4 checks whether a fresh session received the project rules that affect the next action. The suite checks project and global instructions separately.
- Updated the bilingual homepages and guides, including examples of parallel evidence gathering, installation scope, and rollback across multiple deployments.

## Multi-Harness · suite 0.7.1

[Release inputs](release/series/suite-v0.7.1.toml) · [T3 assignments and follow-ups](docs/skills/work-charter-t3/README.md)

- Work Charter for T3 Code 0.6.1 explains how to finish a rule refresh interrupted by context compaction. Delegated follow-up reviews start fresh by default. Users can request the original reviewer when the host supports it and the thread and reviewer remain eligible. The original review allowance still applies.
- Project Reassessment 0.2.4 distinguishes asking the same reviewers what changed their minds from seeking a new independent assessment of a revised proposal.
- T3 coordinators responsible for ongoing complex decisions can use Astra Max on explicit request. Astra still defaults to XHigh for that role. The resolver checks the original role and active quota limits on follow-up assignments.
- Updated the English and Chinese homepages, T3 and reassessment guides, and daily workflow examples.

## Multi-Harness · suite 0.7.0

[Release inputs](release/series/suite-v0.7.0.toml) · [Routing and migration](references/shared/routing-operations.md#settings)

- Consider parallel evidence collection before reading large sets of documents, code, or project history. Verify access and the sources behind key decisions.
- Select an eligible model by name or alias, instance, or reasoning level. `resolve.py status` shows choices for 13 ordinary roles from a single project snapshot. Review routing distinguishes code, design, and user experience.
- Work Charter for T3 Code 0.6.0 covers refreshing rules, handing off a team, and transferring repairs with delivery ownership. Project Reassessment 0.2.3 distinguishes fresh proposals from critiques of an existing draft. The comparison route supports two proposals, a panel around a draft, or fresh independent assessments.
- **Routing database upgrade.** Use the new routing tools for all callers before migrating or writing preferences or pool rules. The first such write upgrades both tables. Older tools cannot read the new layout. Temporary preferences retain the base value, active restrictions intersect, and batch changes are rejected if the configuration or eligibility changes after preview. The `restore-layout` preview refuses to discard overlapping layers.
- Revised the bilingual homepage, T3 and reassessment guides, workflow, and routing design notes.

## Multi-Harness · suite 0.6.3

This batch covers the changes since suite 0.5.2. The 0.6.0, 0.6.1, and 0.6.2 plans remain development records. [Release inputs](release/series/suite-v0.6.3.toml)

- Added a public-only DeepSeek Harness profile under T3. DSH can share the Go quota pool with OpenCode and Claude Code. Task eligibility is verified per instance. The public policy now selects Astra Max for Codex proposals.
- Added instruction markers and checks for truncated startup instructions across seven profiles. The [adoption guide](docs/architecture/single-vs-suite.en.md) describes which components to reuse, adapt, replace, or skip.
- The [attempt ledger](references/shared/routing-operations.md) keeps pending requests, consecutive failures, and remaining attempts distinct. It supports a limited resumption and read-only diagnosis while work is paused.
- Work Charter 0.15.1 and Work Charter for T3 Code 0.5.3 clarify when dependent work can start and how to handle changes after dispatch. The T3 guide also distinguishes follow-ups with an author from independent assessments.
- Project Knowledge & Docs 0.9.3 covers living plans, dependencies, and decision history. Project Reassessment 0.2.2 distinguishes independent proposals, assessments of an existing design, and later revisions.
- [Release planning](release/README.md#maintainers) compares each package with its last verified release and supports reconciliation after an interruption. Repository checks batch Git reads, check the staged snapshot alongside the working tree, and avoid rewriting unchanged manifests.

## Multi-Harness · suite 0.5.2

- Preserved twelve historical documents and nine release records from Project Docs and Use PowerShell Safely in the [standalone archive](archive/standalone/README.md). Updated the English and Chinese guides to use local references.
- Documentation only. The nine Skill packages, runtime defaults, and historical installer identities are unchanged. [Release inputs](release/series/suite-v0.5.2.toml).

## Multi-Harness · suite 0.5.1

- Revised the English and Simplified Chinese homepages and six Skill guides. Added English editions of the [architecture](docs/architecture/README.en.md), [workflow](docs/workflows/README.en.md), and [design notes](docs/decisions/README.en.md).
- Documented how project constraints affect model choice, how an incoming coordinator checks and accepts a handoff, and which retry limits require integration with the submission path.
- Documentation only. All nine Skill packages and runtime defaults are unchanged. [Release inputs](release/series/suite-v0.5.1.toml).

## Multi-Harness · suite 0.5.0

- Check rule authority before delegation and recovery. Retain genuine restrictions and distinguish shared defaults from local exceptions.
- Show [selection constraints](references/shared/routing-operations.md#selection-evidence), the scope of participant checks and project-level attempt history. Added a [handoff evaluation](evals/multi-harness/scenarios/08-rule-authority.md). [Release inputs](release/series/suite-v0.5.0.toml).

## Multi-Harness · suite 0.4.0 (candidate)

- [Work Charter T3](skills/work-charter-t3/references/team-handoff.md) now covers a fresh coordinator's read-only check, explicit transfer of responsibility and a project rule audit alongside ongoing work. [Release inputs](release/series/suite-v0.4.0.toml).

## Multi-Harness · suite 0.3.0 (candidate)

- Add versioned local routing and binding checks, six-profile scans, a guarded attempt log and shared Charter templates. [Release inputs](release/series/suite-v0.3.0.toml) · [Maintenance](docs/architecture/layers.md).

## Multi-Harness · suite 0.2.1 (candidate)

- Use Claude Code for new DeepSeek assignments. Preserve existing OpenCode bindings and explicit selection under the same Go quota. [Release inputs](release/series/suite-v0.2.1.toml).

## Multi-Harness · suite 0.2.0 (candidate)

- Add a public-only T3 OpenCode profile, scoped quota rules and explicit access routes. Require project identity for T3 dispatch. Preserve original standalone profiles.
- [Work Charter T3](skills/work-charter-t3/SKILL.md) keeps reviewer independence and separates quota, family preference and explicit review agreements. [Release inputs](release/series/suite-v0.2.0.toml).

## Multi-Harness · suite 0.1.1

- Release `suite-v0.1.1` and `work-charter-t3-v0.1.1` (other Skills unchanged). [Version guide](release/README.md) · [Release inputs](release/series/suite-v0.1.1.toml).
- Retire CRG, unify single-writer CodeGraph maintenance across Codex and Antigravity (`ensure --foreground` under `IsDaemon=true`), and harden the read-only CodeGraph MCP adapter.
- Decouple new workflow and phase redesign from an existing O's current harness, model, or effort; require explicit leader effort checks in `routing/resolve.py proposals`; and default T3 Codex routine reviews to `high` effort (`--complex` uses `xhigh`).
- Synchronize authorized `origin/main` pushes with GitHub Releases and verify the latest release series descriptor in `scripts/test_release_set.py`.

## Multi-Harness · suite 0.1.0 release line

- Introduce a suite and seven independently versioned Skills. [Version guide](release/README.md) · [Release inputs](release/series/suite-v0.1.0.toml).
- Coordinate T3 and standalone delivery, preserve resource limits on handoff and check the actual workflow before claiming success.
- Add reassessment, incident reviews and Feishu delivery checks alongside the existing Skills. Document all nine packages in English and Chinese.
- Keep personal configuration and third-party content outside the distribution. Preview, verify and reverse individual installations.

## Earlier standalone releases

- [Work Charter v0.13.1](release/work-charter/v0.13.1-candidate.json) clarified Team planning, review handoffs and downstream impact.
- [Project Docs v0.7.0](release/manage-project-docs/v0.7.0-candidate.json) and [Use PowerShell Safely v0.3.7](release/use-powershell-safely/v0.3.7-candidate.json) retain their historical release descriptors.

The older unprefixed entries below refer to Work Charter.

## v0.13.0

- Use Direct or a flexible Team for new tasks. Preserve prior agreements and existing model configuration keys.
- Record what a manual recovery restored and how a later run reaches a workflow repair.
## v0.12.0

- Keep current guidance compact and load legacy agreements and model configuration as needed.
- Use impact-based review and source-bound scenarios for the core safeguards.
- Keep current entries concise. Review unnecessary gates, disclaimers and duplicated protections.

## v0.11.1 project knowledge cooperation

- Add an optional role mapping for reusable project knowledge while preserving standalone use.
- Preserve user confirmation of new, materially changed or retired project rules; ordinary documentation maintenance remains within existing task authority.


## v0.11.0 portable workflow ownership

The approved reorganization makes the installable Skill the complete owner of
portable progression, handoff, correction and acceptance. Host consumers retain
their own tool/permission mechanics and an ordinary-task minimum when the Skill
is absent. Outcome approval does not freeze incidental methods or erase genuine
limits. New and legacy paths, human/internal views and rule migration are explicit.

The reason is recurring conflict between broad method autonomy and narrower
re-entry/progression clauses. The change consolidates those clauses rather than
adding another approval layer. Alternatives rejected: merely append a slogan,
remove real protections, or copy private host operations into the public package.
Role-model policy becomes optional unless already selected; complete-object
compatibility and existing personal/frozen choices remain intact. No model values,
installer production mechanism, business authority or public release are changed.

## v0.10.4 outcome-led recovery

- Consolidate outcome, risk, constraint applicability and method autonomy.
- Keep normal recovery with the product where warranted and avoid role relays.
- Review stable outcomes with reusable evidence and affected-consumer coverage.
- Distinguish source/install updates from actual behavior; preserve user and
  environment boundaries without new approval or document suites.

## v0.10.3 — 2026-10-31 (local revision, unpublished)

- Compare existing transfer, deployment and recovery capabilities before
  investing in material routes; reassess disproportionate total delivery cost.
- Move important O tradeoffs before affected implementation while keeping
  ordinary choices with their technical owner and final acceptance outcome-based.
- Clarify continued work after factual notices and compact current recovery
  snapshots, without new roles, step approvals, document suites or polling.
- Preserve actual permission, review, legacy contracts and consumed evidence;
  package shape, models and installer behavior remain unchanged.

## v0.10.2 — 2026-10-21

- Assign proactive solution research to O in Phased, standalone D without O,
  and P only within its actual exploration assignment. Preserve ordinary
  technical queries and explicitly different existing contracts.
- Compare directly reusable solutions and analogous mechanisms when a
  consequential route depends on a concrete unverified premise.
- Integrate material feedback against the original goal, evidence and cost;
  preserve existing repair authority and required independent review.
- Distinguish finding evidence, delivery necessity and severity without
  relaxing protected risks, required coverage or acceptance.
- Keep the public package self-contained. Host routing, models, configuration
  schemas and installer production behavior retain their separate contracts.

## v0.10.1 — 2026-10-13 (source candidate)

- Name the end-to-end delivery role Deliverer (D), retaining the `primary`
  configuration identifier and existing responsibilities.
- Align role prompts, templates and bilingual navigation without changing
  arrangement-v2, model defaults, authority, review or acceptance.

## v0.10.0 — 2026-10-13

- Make end-to-end Direct delivery the default, including within Phased.
- Add O for goal coordination; split P/E only for concrete coordination or independent acceptance needs.
- Define explicitly authorized parallel workstreams, shared write surfaces and integration ownership without per-branch role duplication.
- Introduce arrangement-v2 while preserving arrangement-v1/L0-L4 contracts, schema v2 model defaults and source-priority/ambiguity rules.
- Reuse outcome-first delivery, independent review and bounded progression; installation and project migration remain separate.

## v0.9.6 — 2026-10-09

- Preserve the user's goal, constraint sources, existing evidence and downstream
  method-adjustment authority across planning, execution and review handoffs.
- Prioritize real prototype outcomes; explain necessary checks without per-test
  approvals, invented quotas or non-blocking uncertainty gates.
- Choose optional collaboration by independent completion and handoff cost;
  keep tightly coupled execution together and reconcile in-flight work on exit.
- Keep the public package independent of personal defaults and named services.
  Model defaults, schemas and installer production behavior are unchanged.

## v0.9.5

- Prioritize a usable main workflow and deliver once the agreed outcome and
  applicable requirements are met; improve through actual use.
- Let implementers choose test timing and group related edits. Broad checks
  follow change impact or explicit requirements, not every small edit.
- Keep speculative edge cases, extra tests and review suggestions non-blocking
  unless they affect the outcome or applicable protections. Recording, severity,
  handoff and recovery do not promote suggestions into delivery requirements.
- Keep the full guidance inside the installable package. No new tracking system,
  review form, role, model setting or installer behavior is introduced.

## v0.9.4

- Make user decisions understandable through outcomes, material tradeoffs and
  relevant evidence; keep technical verification with the responsible Agent.
- Preserve acceptance, trust and material-risk boundaries while routing decisions
  to the lowest authorized owner; routine repair adds no user approval gate.
- Clarify conditional approval, user cooperation and direct operation permission
  without fixed forms or another approval ledger.
- Keep the six-file package independent of private host rules. Host changes are
  separate authorized consumers; models, schema, frozen contracts and installer
  production behavior remain unchanged. No efficacy study or public effect follows.

## v0.9.3 (local delivery; not published)

- Replace the package's `gpt-6-sol/xhigh` Planner and Executor objects with
  `gpt-6.1-sol/xhigh`. Keep whole-object precedence, schema and other roles.
- User-file changes are separate from installation and affect only newly
  resolved deliveries; existing tasks and frozen combinations retain their contracts.
- This model-only revision includes static identity/compatibility checks,
  without a performance evaluation or automatic project migration.

## v0.9.2

- Choose formal asynchronous role carriers by actual next-turn capability;
  normally use independently addressable tasks while preserving bounded subagents.
- Keep the mixed design with explicit restoration conditions; host-specific
  suspension does not remove it or disable every host's subagents.
- Separate result arrival, recipient activation, completion and acceptance.
  Preserve direct authorized repair loops and recover only missing handoffs.
- Use short recognizable task labels, with exact limits in host policy.
- Keep arrangement-v1, model schema/defaults, old contracts and installer logic;
  no automatic migration, efficacy study or public effect follows.

## v0.9.1

Includes the locally delivered v0.9.0 changes below; v0.9.0 was not separately published.

- Use one conditional selection path for adoption, reassessment and migration;
  reuse applicable answers and expose remaining material decisions before closure.
- Separate review products, Reviewer continuity and carriers. Prefer one reliable
  R across related O/P/E products where actual request/result routes support it.
- Preserve authorship independence, cumulative findings and acceptance owners;
  clarify O's own planning review without bypassing P's implementation route.
- Align the host's first-review wording with explicitly preauthorized E-to-R
  delivery. Keep existing contracts, model schema/defaults and installer logic.
- No automatic project migration, model change, efficacy evaluation or cache
  guarantee follows from this revision.

## v0.9.0 (local delivery; not published)

- Use arrangement-v1 contracts for new Direct/Team/Phased agreements, with
  conditional continuity, review, progression and real execution boundaries.
- Keep legacy L0-L4 contracts intact and offer bounded migration at a stable
  work node, preserving open findings, authority, budgets and frozen models.
- Add model schema v2 with responsibility/arrangement objects and a legacy
  compatibility namespace. Keep v1 interpretation and whole-object user
  priority; require a decision for ambiguous new Direct values.
- Cover execution through acceptance and the next approved item, including
  preauthorized first review and same-scope repair loops. Bounded cross-phase
  progress requires explicit advance approval; old gates do not disappear.
- Preserve current model pairs, the six-file package and installer mechanism.
  This revision has correctness/compatibility checks, not efficacy evaluations.

## v0.8.0

- Present Direct, Team, and Phased as the three user-facing work arrangements;
  preserve the existing L0/L1/L2 contract and recovery distinctions inside
  Direct and do not migrate old approved contracts.
- Choose conditionally from known goals, real constraints and authorized bounded
  discovery, user autonomy and intervention, then review product, role carrier
  and recovery need. Ordinary small work needs no extra questionnaire or role.
- Scope independent review to the actual O/P/E/Direct product, applicable
  instructions and evidence. The author repairs; the same valid Reviewer
  rechecks. Keep P acceptance and O's route through P.
- Permit continuing subagents, separate role tasks or a mix when the actual
  delivery route supports permission, continuity, intervention and results;
  retain existing host and project rules.
- Set the package schema-v1 defaults to Direct primary and Team P and Phased O
  `gpt-6-astra/high`, Phased P and E `gpt-6-sol/xhigh`, and every enabled
  independent R `gpt-6-astra/medium`. Preserve complete-object user
  overrides, frozen combinations and historical candidates. This is a
  recommended configuration, not a model-performance or runtime proof.
- Correct the previously deferred Standard section-link fragment from
  V071-PUB-R1-01 without changing the published v0.7.1 package.

## v0.7.1

This release source includes the accepted, previously unpublished v0.6.6–v0.7.1
increments. The intermediate candidates remain historical snapshots, not
separate public releases.

- Scope authorization by outcome, domain, environment, effects and real cost;
  keep ordinary files, tools, check order and same-scope repairs replaceable.
- Retain explicit sensitive, production, managed, compatibility, evidence,
  independent-review and acceptance boundaries, including old hard stops.
- Consolidate duplicate correction routing in its existing owner and extend
  representative positive and protected-boundary scenarios. Model defaults,
  schema and production installer behavior are unchanged.

## 0.7.0 - Unreleased

- Make in-phase delegation, reserved decisions and escalation explicit.
- Allow explicitly authorized P finalization/dispatch and direct same-scope
  E/R correction, preserving planning-only contracts and P acceptance.
- Keep recovery proportional to real effects, aggregate cost and valid stops;
  preserve unfinished delegated work and frozen evidence through recovery.
- Set L0-L2 primary/R and L3-L4 E to Sol/xhigh; L3 P and L4 O/P to Astra/high;
  L3-L4 R to Astra/medium. Model changes do not change authority or old tasks.
- Retain schema-v1 complete-object precedence, installer behavior and historical
  candidates. No new empirical model-performance claim is made.

## v0.6.8 — Sol compatibility default (unreleased)

- Changes only the general Executor model from `gpt-5.6-sol` to `gpt-6-sol`, retaining `high`.
- Keeps all 13 Astra level-role objects, schema and selection precedence unchanged.
- Synchronizes current configuration examples, README tables and static checks.
- Preserves prior candidate identities and historical model evidence; local installation is separately tracked in State.

## Work Charter v0.6.7 (unreleased)

User-confirmed source candidate: [v0.6.7](release/v0.6.7-candidate.json); see
[State](docs/skills/work-charter/STATE.md#unreleased-evidence-scope-revision).

- Distinguishes acquired evidence, actual inspection and supported conclusions
  against the agreed scope, retaining sampling limits and material gaps.
- Carries collection, retention and disclosure boundaries through evidence
  delegation without transferring implementation or acceptance authority.
- Preserves inspection progress, source identity and consumed attempts across
  recovery, using existing carriers without a reading ledger or full-log rule.
- Keeps the six-file package, model data, metadata, schema, role/level boundaries
  and v0.6.6 delivery semantics. Only the existing installer self-test version
  binding follows this candidate; production installation behavior is unchanged.
- Source qualification and independent review do not establish installation,
  natural adherence or broader effectiveness.

## Work Charter v0.6.6 (unreleased)

User-confirmed source candidate: [v0.6.6](release/v0.6.6-candidate.json); see
[State](docs/skills/work-charter/STATE.md#unreleased-handoff-revision).

- Closes substantive decisions without requiring acceptance replies for every
  factual, review-evidence or mechanical-recording notice.
- Keeps execution continuous through the authorized package and independent
  review, with P deciding for E and R idle unless substantive follow-up is needed.
- Separates formed verdicts from authorized durable recording and defines a
  finite closeout; preserves real gates and single-writer boundaries.
- Recovers current rules before affected work without broadcast wakeups;
  keeps Harness loading proof and frozen fresh-run requirements separate.

## Work Charter v0.6.5

Local candidate: [release/v0.6.5-candidate.json](release/v0.6.5-candidate.json).
Current qualification and configuration status are recorded in
[State](docs/skills/work-charter/STATE.md#current-v065-local-candidate).

- Uses Astra xhigh for L4 Orchestrator and Astra high for L3/L4 Planner.
- Adds explicit Astra medium for a separately triggered L0 Reviewer; other
  level-role values and all general compatibility fallbacks are unchanged.
- Synchronizes configuration guidance, bilingual model tables and case data.
- Retains schema 1, the six-file package, selection behavior and production
  installation logic. User configuration remains separately owned and is never
  created or changed by the installer. No new performance evaluation is claimed.

## Work Charter v0.6.4

Local candidate: [release/v0.6.4-candidate.json](release/v0.6.4-candidate.json).
Current qualification and installation are recorded in
[State](docs/skills/work-charter/STATE.md#current-v064-local-candidate).

- Shortens the description and shared entry; loads detailed procedures only
  for the current responsibility, level and action.
- Keeps routine L0 entry checks free of governance reads, carriers and roles.
- Proactively reassesses material scope, permission, acceptance and recovery
  changes while preserving user-owned level adoption and existing authority.
- Reuses question/answer authority with its exact scope, keeping action-local
  permission and execution evidence distinct.
- Replaces fixed repository pre-read and repeated-check rituals with relevant
  owner reads and checks proportionate to the changed mechanism.
- Preserves six-file shape, model data, metadata, Charter asset and production
  installer behavior; the self-test version follows the new package.


## Work Charter v0.6.3

Local candidate: [release/v0.6.3-candidate.json](release/v0.6.3-candidate.json)

Source review, Planner acceptance and the managed local update are complete;
see [State](docs/skills/work-charter/STATE.md#current-v063-local-candidate).
The candidate retains its immutable pre-review snapshot. Global use,
publication and model behavior remain outside that acceptance.

- Reuses an applicable approved Charter and level across small tasks and new
  Threads without another activation or level-selection question.
- Distinguishes first L0-L4 assessment, user-owned adoption, and manual
  reassessment against the existing contract. Reuses authorized bounded reads;
  missing authority, explicit no-read limits and material changes retain gates.
- Requires the full Skill in every applying fresh role, then shared boundaries
  and only the reference sections needed by its responsibility and next action.
  Loading remains distinct from active/adopted state and action authority.
- Updates existing cases, startup metadata and static SOURCE assertions.
  Six-file shape, default-model values, schema, Charter asset and production
  installer behavior are unchanged; only its self-test version follows v0.6.3.

## Work Charter v0.6.2

Local candidate: [release/v0.6.2-candidate.json](release/v0.6.2-candidate.json)

Independent source review and Planner acceptance: verified at the
[v0.6.2 source checkpoint](docs/skills/work-charter/STATE.md#accepted-v062-source-checkpoint).
The candidate retains its pre-review snapshot; human release-note review is `PENDING`.

- Requires Agent-derived guardrails to explain the concrete failure and
  consequence, required protection strength, and why simpler existing methods
  are insufficient. Explicit user/project requirements need no new justification.
- As auxiliary work grows, the primary owner or Planner reassesses the minimum
  sufficient user-visible result and compares remaining coordination,
  implementation, verification, and maintenance cost with simpler routes to
  the same protected outcome. Tool promises do not create new user goals.
- Reuses the four contract layers and existing template. Defaults, schema,
  production installer logic, and historical candidates remain unchanged;
  self-test and current candidate qualification bind v0.6.2. This candidate
  claims no actual installation, publication, or behavioral efficacy.

## Work Charter v0.6.1

Local candidate: [release/v0.6.1-candidate.json](release/v0.6.1-candidate.json)

Independent source review and Planner acceptance: verified at the
[installer checkpoint](docs/skills/work-charter/STATE.md#accepted-installer-source-checkpoint).
The candidate retains its pre-review snapshot; human release-note review is `PENDING`.

- Reuses scoped authorization in the default startup prompt, asking only for
  missing project-read or adoption decisions.
- Keeps prompts and handoffs proportionate and complete for the receiver's
  next decision/action, removing repeated background before material content.
- Routes entrypoint and Standard configuration lookups to one required
  coordination reference. Priority, whole-object replacement, validation,
  native mapping, approved defaults, and authority boundaries are unchanged.
- Binds fresh package qualification to v0.6.1 and preserves the frozen v0.6.0
  descriptor and prior evidence. Installation and publication require their
  own completed gates; neither is claimed by this candidate.
- Corrects repository-side Windows installer preflight for fully inherited
  targets using an empty model with the original parent's inheritance context.
  Real transaction material is individually private; old objects become private
  before moving, with verified restoration after partial ACL failures. Uninstall
  recovery unpacks privately before promotion. The package, version, candidate
  and receipt schema are unchanged. Corrected source is accepted; actual retry
  and installation acceptance remain subsequent gates.

## Work Charter v0.6.0

Local candidate: [`release/v0.6.0-candidate.json`](release/v0.6.0-candidate.json)

Descriptor snapshot: `PENDING_INDEPENDENT_REVIEW`

Human release-note review: `PENDING`

R12 completed with no new findings; Planner source verdict:
`ACCEPTED_FROZEN_SOURCE_CHECKPOINT` for the uncommitted input recorded in
[State](docs/skills/work-charter/STATE.md#accepted-v060-source-checkpoint). The
pre-review descriptor is unchanged. Later acceptance-record edits are checked
separately; no commit, local release readiness, installation, or global adoption
follows from this verdict.

- Adds optional general `primary` and `level_overrides` to schema version 1,
  preserving legacy four-role YAML and exact general compatibility defaults.
  Adds 12 approved Astra level objects; canonical YAML owns their values.
- Resolves a frozen delivery, a task-explicit confirmed combination, user
  level, user general, package level, then package general objects.
  Every selected object is complete; omitted parameters never carry over.
- Represents L0/L1/L2 primary owners without borrowing Planner or Executor
  metadata. Only a primary absent from both sources preserves host selection. Entries do not
  create roles, L0 does not activate Charter, and active tasks do not change.
- Builds prompts from contract, actual responsibility, current task, and
  supported model delta. Reuses valid authority, keeps real gates, and avoids
  redundant microsteps/checks. Effort stays native runtime metadata.
- Requires the current package tree and digest to match the v0.6.0 descriptor
  and directs lifecycle qualification to that source version. Historical
  candidates, receipts, failures, and acceptance remain attached to their bytes.
- Defines a task-start and dispatch interface; host/global consumers are not
  integrated. Deterministic checks do not prove model efficacy or runtime
  adoption. Installation, real user configuration, global rules, model runs,
  commit, and publication remain separate authorization boundaries.

## Work Charter v0.5.0

Descriptor snapshot: `PENDING_INDEPENDENT_REVIEW`

Local source readiness: `VERIFIED`

Acceptance receipt:
[`release/v0.5.0-local-release-receipt.json`](release/v0.5.0-local-release-receipt.json)

Accepted source commit: `8bf9f130598fbf1b9170dd0c082e3e8fb78d6c0d`

Human release-note review: `PENDING`

### Highlights

- Adds the package-owned `assets/role-models.default.yaml` with approved initial
  defaults: Orchestrator and Planner use `gpt-6-astra/xhigh`, Executor uses
  `gpt-5.6-sol/high`, and Reviewer uses `gpt-6-astra/high`.
- Resolves role metadata at the authorized delivery boundary: a frozen delivery
  wins, otherwise an explicit contract path, the default user path, or the
  package default is selected in that order. The resolved role/provider/model/
  parameters and source are shown before native creation.
- Makes partial user files replace complete named role objects. Provider and
  model are required; omitted parameters mean none, so values never leak from
  a prior model or provider. Unknown, duplicate, ambiguous, executable,
  secret-bearing, or unsupported data fails closed.
- Keeps configuration outside authority: it cannot create roles or widen
  permissions, does not alter existing/frozen deliveries, adds no watcher,
  service, parser dependency, or generic provider gateway, and is never mutated
  by install/update/rollback/uninstall.
- Extends the lifecycle controller from one fixed package set to exact
  allow-listed historical five-file and current six-file identities. Windows
  path-set changes are projected on a private replica; common DACL descriptors
  remain exact, new paths must inherit, and both target and recovery snapshots
  retain exact readback guarantees.
- Preserves the real historical five-file candidate format, whose trusted tree
  can stand without a redundant package digest. The current six-file format
  still requires its digest, and any explicitly supplied invalid or mismatched
  digest fails closed.
- Carries forward independently accepted v0.4.1 C4 source. The separately
  accepted ACL-only repair made the exact managed v0.4.0 installed copy
  default-readable without installing v0.4.1.

### Evidence boundaries

- The immutable descriptor retains its pending pre-review snapshot. The
  separate receipt binds ten completed review rounds, final R10 no-new-finding
  result, Planner acceptance, the accepted commit, and exact deterministic
  qualification without rewriting the candidate.
- Static checks and the role-configuration evaluation case do not prove Agent
  adherence, role creation, runtime identity, cross-provider execution, or a
  live user configuration.
- The six-file source, independent review, Planner acceptance, and local commit
  are complete and receipt-bound. Installation and runtime evidence remain
  distinct gates.
- v0.5.0 grants no persistent installation, user-config write, global-rule
  migration, provider/account/credential/network change, push, tag, release,
  or publication authority.

## Work Charter v0.4.1

Descriptor snapshot: `PENDING_INDEPENDENT_REVIEW`

Local release state: `PENDING_REVIEW_AND_PLANNER_ACCEPTANCE`

Human release-note review: `PENDING`

### Highlights

- Replaces the v0.4.0 whole-tree `icacls /restore` path after an authorized
  actual-policy preflight proved that it added AI while preserving paths and
  ACE text. The preflight stopped before target mutation, so the installed
  v0.4.0 access finding remains open.
- Restores saved Windows DACLs path by path. Records already carrying AI use a
  single-record `/restore`; records without AI use `SetFileSecurityW`, whose
  directory setter does not propagate policy to children. Every path is still
  read back through `/save` and must exactly retain P, AI, AR, ACE type, flags,
  SID, rights, and order. Unsupported states fail before a target move.
- Adds focused Windows proof for both AI-bearing and deliberately no-AI DACL
  round trips, path escape refusal, control-flag drift, missing paths, ACE
  ordering, promotion recovery, and protected snapshot retention.
- Reuses valid authorization across carrier tasks while requiring an action or
  permission-gate task to ask and receive any environment-mandated direct
  operation permission itself. Upstream relay does not replace that gate;
  higher-level contract ownership remains unchanged, and read-only reviewers
  do not solicit write authority.
- Introduces a new five-file candidate derived from committed v0.4.0 source
  `df674c773de6f915627af541f0eb37221da9adef`. It creates no v0.4.1 receipt,
  installation, publication, or acceptance claim.

### Evidence boundaries

- The v0.4.0 R6 no-finding result and Planner source acceptance remain
  historical facts. The later actual-policy preflight is new counterevidence
  that requires this v0.4.1 source checkpoint and fresh review.
- At this descriptor snapshot, `WC-INSTALL-POSTFLIGHT-F01` remained open and
  the actual installed copy, its parent ACL, and all retained v0.4.0 repair
  snapshots were unchanged. A later separately accepted ACL-only repair closed
  that finding for the exact managed v0.4.0 copy without installing v0.4.1.
- v0.4.1 deterministic checks and disposable Windows proof are source
  qualification only. They do not authorize a new actual repair, commit,
  installation, release, or cleanup.

## Work Charter v0.4.0

Descriptor snapshot: `PENDING_INDEPENDENT_REVIEW` (retained without rewriting)

Source-candidate acceptance: `VERIFIED`

Local release state: `BLOCKED_BY_INSTALLED_COPY_ACCESS_REGRESSION`

Human release-note review: `PENDING`

### Highlights

- Adds portable independent Reviewer semantics without forcing Work Charter at
  `L0` or Planner/Executor separation at `L1` and `L2`.
- Separates Executor verification, Reviewer technical findings, Planner target
  acceptance, and Orchestrator project direction/phase acceptance across
  Standard O/P/E/R.
- Routes stable Executor checkpoints through Planner scope freeze to a read-only
  Reviewer, then back through Planner correction and acceptance; repair reuses
  the same reliable Reviewer and preserves cumulative findings.
- Treats `UNKNOWN` as an evidence question first, limits graph results to
  attributable coverage guidance, and never treats hashes, tests, status, or
  graphs as semantic review or acceptance.
- Distinguishes compaction, deliberate context rotation, and successor Sessions
  while preserving contract, authority, role/writer, finding, stop, and
  evidence history.
- Enforces one current Result Notice per route and checkpoint, with no mirrored
  verdicts, polling, or acknowledgement loop.

### Evidence boundaries

- The immutable local descriptor binds the accepted five-file SOURCE candidate;
  a separate non-circular receipt binds the later review and acceptance facts.
- The immutable receipt binds five independent technical-review rounds and
  Planner source/tool acceptance for its exact recorded identities. R6 later
  returned `NO_FINDINGS`, and Planner accepted the source correction.
- One explicit-root v0.3.0-to-v0.4.0 attempt wrote exact bytes and passed
  elevated receipt/five-file postflight, but the promoted directory retained
  the private transaction ACL and failed default-reader access. Managed
  installation and `LOCAL_RELEASE_READY` are not accepted.
- R4 returned `NO_FINDINGS`, but Planner acceptance found open P2
  `WC-INSTALL-ACCESS-P01`: unconditional parent reset did not preserve a managed
  target's explicit or protected DACL policy.
- R5 opened P2 `WC-INSTALL-ACCESS-R5-F01`: `/restore` process success alone did
  not prove the target DACL was restored. The readback correction later passed
  R6 and Planner acceptance and was committed as
  `df674c773de6f915627af541f0eb37221da9adef`.
- The revised bounded Windows correction protects each random transaction and
  its recovery material, snapshots the complete existing DACL tree and proves
  it can be restored and semantically read back before update/rollback/uninstall
  mutation, preserves and rechecks that policy on the new or recovered target,
  and uses parent inheritance only for a genuinely new install. Record order
  and newline form are non-semantic; path membership and exact DACL SDDL,
  including flags and ACE order/content, must match. A later actual-policy
  preflight exposed the AI transition recorded under v0.4.1 and made no target
  mutation; at that checkpoint the actual installed copy remained unrepaired.
  A later separately accepted ACL-only repair restored default-reader access
  without accepting the v0.3.0-to-v0.4.0 installation transition.
- Stable loaded-copy behavior, natural adherence, other cross-version
  lifecycle effects, cross-Harness behavior, public source, tag, Release, and
  broad efficacy remain failed, `UNKNOWN`, or separately authorized as
  recorded for v0.4.0.
- Historical v0.3.0 receipts and public evidence remain unchanged and apply
  only to that version.

## Work Charter v0.3.0

Human release-note review: `PENDING`

First independent release of Work Charter, a Codex Skill for bounding
consequential work by outcome, authority, evidence, recovery, and proportional
coordination.

### Highlights

- Publishes the independently versioned `eddiez529/work-charter` repository.
- Preserves the installable 5-file Work Charter package byte for byte from the
  recorded migration source.
- Includes deterministic SOURCE qualification for selection and activation,
  authority non-expansion, coordination and recovery, and Standard O/P/E.
- Includes an explicit-destination lifecycle tool with dry-run defaults and
  disposable install, update, rollback, uninstall, and recovery checks.

### Evidence boundaries

- Local release readiness is verified for the accepted immutable candidate.
- The release does not by itself prove stable installed-copy behavior,
  cross-Harness behavior, untested selection or loading contexts, persistent
  lifecycle effects, or broad product efficacy.
- Lifecycle receipts provide integrity and routing evidence, not cryptographic
  ownership against a same-privilege local actor able to forge a complete
  receipt.
