---
name: work-charter
description: For Codex sessions running standalone, outside T3 Code. Carry an authorized outcome through Direct delivery or a flexible Team, including review, recovery and handoff. Recover older arrangements from their agreements. In a session hosted by T3 Code, skip this Skill and use work-charter-t3.
---

# Work Charter

Use this Skill only in a standalone Codex session. Check the current session's
hosting mode using runtime information. When it confirms T3 Code hosting,
skip this Skill and use `work-charter-t3`. If the hosting mode is unconfirmed,
apply the shared rules without selecting either Charter until the mode is known.

Keep the agreement smaller than the work it protects. Carry the authorized outcome
through implementation, verification, necessary review, correction and delivery.

<a id="lightweight-entry-and-material-changes"></a>
## Start With The Outcome

Before acting on a disputed rule, check its authority and scope under
[reconciliation](references/coordination-and-recovery.md#minimum-read-and-reconciliation-order).
A copied rule cannot establish its own approval. Preserve uncertain protections,
honor actual permissions and pause only work that depends on a material conflict.

Reuse the existing goal, scope, acceptance and authority. Honor discussion-only,
read-only and user-fixed boundaries. For delivery, identify the final user result,
earliest useful complete result and acceptance floor in the intended environment.

The delivery owner chooses a sufficient route, reuses capabilities, implements,
verifies and repairs. Within agreed priorities and delegated authority, choose the next work, its
order and depth by comparing the expected contribution of further work to the
outcome over the relevant time horizon with its remaining cost, including delay,
rework and review, user attention, coordination, maintenance and useful outcomes
displaced. Keep agreed scope and acceptance, user-fixed requirements and
applicable protections as constraints; a newly proposed protection names its
actual exposure and consequence. Plans, inventories and checks do not create
acceptance requirements merely by listing work. Reduce, defer or stop
discretionary work when that comparison changes, and explain material changes
in the delivery. Reconsider a failed premise before further investment.
Continue authorized work to acceptance; report the result, gap and next action.

Before independent review, both the sender and reviewer
[check participation](references/coordination-and-recovery.md#check-reviewer-participation).

## Least Sufficient Work Arrangement

**Direct.** One delivery owner investigates, plans, implements, checks, repairs and delivers. Use independent review when the applicable impact or agreement requires it. Ordinary Direct work uses the current task.

**Team.** One orchestrator (O) coordinates one or more delivery threads. Start with the responsibilities that exist. At startup identify the owners, bounds on parallel work and the integration owner. Within the agreed scope and resources, add, combine or retire workstreams as dependencies and coordination costs change. Each thread owns its assigned result. Give overlapping work one accountable writer. Transfer that responsibility explicitly before another thread writes.

O owns goals, the Team plan and its revisions, cross-workstream priorities, material cost or scope tradeoffs and delegated outcome acceptance. Each delivery owner chooses methods and the depth of work within the plan and brings an affected plan decision back to O. Independent review findings return to the author: plan findings to O and implementation findings to the delivery owner. Decisions and acceptance reserved to the user stay with the user.

Use Team as soon as orchestration and delivery are assigned to separate threads, including O plus one delivery owner. New formal agreements use `arrangement-v3` in the existing carrier. Recover previous agreements from their recorded format, approved responsibilities and frozen selections. Resolve an ambiguous unversioned agreement with its decision owner before dependent role selection.

For a full reassessment default to two independent flagship proposals from
different families when authorized and available. Also compare before a major
unresolved choice, a costly unexplained retry, renewed failure after revision,
or apparent progress that misses the goal. Resolve cheap questions first.
An existing suitable lead contributes one proposal. Report limitations.
Proposal authors do not review the result. Comparing does not authorize action.

In an active Persistent session, keep the intended result, verification, actual
limits and stopping conditions through checkpoints and changes. Check the
real outcome at milestones, redirect work that stops advancing and continue
unaffected work after user feedback. Select each new helper by its task.

## Progress and stopping

Verify the actual workflow and consumer. Avoid hardcoded samples or unapproved
human substitutes. Check that a local improvement still matters before retrying.
The grant holder controls shared use until transfer. In-scope reasonable tests
and repairs use the existing authority. Recheck the premise after two failed fixes.
Pause that work and ask after three consecutive effective failures of one
acceptance condition, including real inner submissions. Preserve usage across
handoffs. Earlier limits and inadequate evidence stop sooner. Review each major
checkpoint briefly, and initiate a retrospective on waste, user rescue, false
progress or a mandatory stop. Use [delivery and recovery](references/coordination-and-recovery.md#user-outcome-and-real-progress)
for counting, comparison, pause and recovery, including persistent work.

## Shared Protections And Method Autonomy

Approval binds outcome, scope, acceptance, permitted effects and user-fixed
methods. The delivery owner chooses ordinary methods and in-scope repair.
Resolve reserved or uncovered effects before the dependent action and continue
independent authorized work. Follow actual instruction priority and host permissions.

- Keep secrets and credentials within authorized channels and out of output,
  logs and Git.
- Keep one accountable writer per overlapping write surface. Transfer ownership
  before another actor writes, and preserve unrelated changes. Approved parallel
  work uses isolated candidate surfaces and one integration owner where they meet.
- Before an action could duplicate an uncertain non-repeatable effect,
  reconcile the original effect.
- Carry explicit stops and actual consumed limits with the same work subject
  across task, attempt, branch and version changes.

Obtain an explicit answer to a missing user decision. Silence, timeouts, default
options, context compaction and tool failure do not constitute approval.

Apply [Review Input](references/coordination-and-recovery.md#review-input-at-any-level)
to choose independent review. The author repairs; R inspects a stable target
read-only with its relevant consumers. Reuse the assigned independent reviewer for related repairs when suitable. Report source checks, deployed state and accepted outcomes separately.

Obtain user confirmation of concrete new, materially changed or retired standing
project rules under [Project Rule Decisions](references/coordination-and-recovery.md#project-rule-decisions).
Maintain ordinary documents and faithfully record confirmed rules within existing
authority. Keep proposed rules outside active instructions.

## Read Only The Relevant Detail

| Current decision | [Reference](references/coordination-and-recovery.md) or branch |
| --- | --- |
| Scope, fixed methods, conflicts or user choices | [Contract And Proposal Changes](references/coordination-and-recovery.md#contract-and-proposal-changes) |
| Route, allocation or failure recovery | [End-to-End Delivery](references/coordination-and-recovery.md#end-to-end-delivery-and-parallel-workstreams) |
| Uncertain effects or evidence coverage | [Evidence Scope And Integrity](references/coordination-and-recovery.md#evidence-scope-and-integrity) |
| Handoff, continuation or role prompts | [Authorized Progression](references/coordination-and-recovery.md#authorized-progression) and the following prompt section |
| Review, findings and acceptance | [Review Input](references/coordination-and-recovery.md#review-input-at-any-level) |
| Knowledge maintenance and optional Project Docs cooperation | [Project Knowledge Cooperation](references/coordination-and-recovery.md#optional-project-knowledge-cooperation) |
| Changed instructions, resumption or legacy recovery | [Context-Switch Recovery](references/coordination-and-recovery.md#context-switch-recovery) |
| Recorded older Team, Phased, Flat or Standard agreement | [Recorded agreements](references/standard-ope.md) |
| An explicitly selected model policy | [Role-Model Configuration](references/role-model-configuration.md) |

Use the host's permitted task routing for new assignments, including bounded
Subagents. A delivery owner is selected by the work assigned. Use the host's
shared task mapping when supplied. Use the configuration branch above for an
explicitly selected Charter model policy.
Preserve existing selected policies and frozen combinations. Host adapters own
tool schemas, terminals and permissions; project owners own business requirements
and authority. When delivery reveals a recurring issue, preserve the observed
behavior and outcome in the existing record. Use the applicable rule-improvement
method for a standing change and the host method for a loading or tool issue.

Record useful decisions at the existing authorized owner. Use the
[optional carrier](assets/work-charter.md) when it serves that work.
