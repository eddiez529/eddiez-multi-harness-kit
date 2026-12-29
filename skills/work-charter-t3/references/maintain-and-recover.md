# Maintain And Recover

Use this branch for current-entry maintenance, lifecycle and recovery.

## Current Entry

An active status/recovery document opens with the user's outcome reached, the
current blocker and the next action. The summary is at most 300 Unicode code points
including spaces and line breaks, and at most 6 non-empty logical lines.

Keep current constraints, unresolved effects, writer and next action in a coherent
snapshot. Move completed attempts and superseded narrative to the existing linked
history/evidence owner, grouped by event or phase. Preserve frozen records intact
and link them from the current entry. Use short identifiers in narrative and full
hashes in linked receipts. Update the snapshot when the outcome, blocker or next
action changes.

## Separate Rules, Implementation, And User Guidance

For the same subject, separately identify the contract that defines expected
behavior, the code or configuration that implements actual behavior, and the
explanation that tells users or maintainers its purpose, limits and override
conditions. Assign one canonical maintenance source to each mutable fact. Split
files only when scope, audience or update mode requires it; small projects may
use sections on one page rather than separate files.

Prefer generating content derivable from code or configuration; link or quote
only the needed summary elsewhere. When any layer changes, inspect affected
execution entries, tests, examples and user guides. When layers disagree,
separate what is approved, implemented, deployed and verified before fixing the
responsible owner. Retain constraints that a standalone package needs to operate
independently, and verify that repeated clauses stay semantically consistent.

Example: when a policy updates how tasks select targets or modes, the policy
source owns the parameters, the resolver and regression tests enforce behavior
and invariants, user guides explain rationale and derive tables from the policy
source, and live verification records actual request, acceptance and runtime
evidence. Editing a summary table or passing a manual override does not prove
that the default policy changed in production.

## Maintain Existing Owners

For an affected fact, locate the rule/method/state/evidence owner and its actual
consumers, including necessary unchanged ones. Use task authority for ordinary
updates and [rule confirmation](project-docs.md#project-rule-confirmation) for standing
rules. Reuse valid checks, update owner and links together, and verify changed
meaning, applicability and the next reader's route.

For recurring deliverables, keep a real-entry verification guide recording
representative inputs, expected changes versus invariants, verifiable results,
cleanup and proof that the check catches the prior defect. When a verification
case fails, distinguish stale documentation, test-tool gap and product defect;
maintaining a verification guide does not authorize changing the tested product.

## Learning And Reuse Events

Use [Learn And Reuse](learn-and-reuse.md) for retention and placement judgments.
Catch material omissions at useful checkpoints; verify relevant conditions when
reusing a method. The assigned writer maintains shared facts.

## Choose Update Modes By Content

| Content | Update |
|---|---|
| Current state or checkpoint | Replace the snapshot as a whole when the result, blocker or next action changes |
| Current plan, design or roadmap | Revise affected sections in place and preserve still-valid commitments |
| Working draft or discussion proposal | Prefer one evolving draft per topic. Integrate accepted parts into their owners and keep the draft for reference |
| Accepted rule or contract | Revise within the confirmed change and retain rationale |
| Frozen evidence or decision history | Preserve independent submissions, reviews, receipts and dated decisions. Link corrections or successors |
| Generated view | Update its true source and regenerate |

State which scope is superseded, invalidated or still applicable. Current approval,
implementation and verification remain distinct facts.

## Update A Living Plan

Use the existing plan and its linked sources. Limit the following checks to the
work affected by the decision, including work carried over from another version
or project.

1. **Goals.** Compare the revised work with the original goals, constraints and
   acceptance criteria. If a commitment was replaced, point to the decision and
   its rationale. During a merge, split or reassessment, trace the original
   decision or a representative use through the new plan and its acceptance
   criteria. Check the trigger, purpose and result even when the name is unchanged.
   A merge or rename alone leaves the commitment in force.
2. **Plan.** Trace the change through summaries, milestones and related sections.
   Replace conflicting directions where readers encounter them. Leave frozen
   accounts of earlier choices intact.
3. **Dependencies.** Walk the sequence from each prerequisite to its consumers.
   Check that the required output will be available when each consumer needs it.
4. **Contracts.** Compare the affected interfaces and expectations with the
   implementation, tests and guides. Flag gaps between planned and delivered
   behavior and identify which steps they affect.

Suppose A splits into A1 (interface), A2 (extensions) and A3 (administration).
B needs only the A1 interface, and A3 uses B's output. Leaving B dependent on
all of A creates a cycle even though every link resolves. Let B start after A1.
A consumer that needs the administration features still waits for A3.

## Mixed Document Examples

README can contain usage, current rules and historical notes with different update
modes. STATE holds the current snapshot; evidence and decisions retain dated
records. HANDOFF links current recovery and historical proof. Runbooks and
handoffs cite script paths and parameters instead of embedding large executable
code copies. Published release records stay frozen while current provenance is
updated for a new candidate.

## Keep Recovery State Coherent

Make goal, current result, writer, blocker and next action describe one checkpoint.
Resolve material contradictions at their existing owners before the dependent
action. Report the precise continuity gap if authority or evidence is missing.

## Maintain The Continuity Anchor

Put reading limits and safeguards for irreversible actions first. Then state
the project's purpose across stages, boundaries of use and threats, minimum
acceptance criteria and standing non-blocking scope concisely. That scope
does not cancel independent review triggers or excuse reachable risks that
violate established protections. List required reading and routes to on-demand sources,
including startup, recovery, methods, decisions, dependencies and local exceptions.
Keep one authoritative source for each baseline rule.

With separate files, keep changing versions, progress, role and thread bindings,
long command lists, current deferrals and history out of the entry. On a single
page, separate the stable baseline from current state. Coordination, design
(including A in Team+A) and delivery owners read the applicable terms in full.
Cover the current goal, acceptance criteria, decisions, responsibilities,
write access, limits, pending effects, attempts used, pauses and next step.
Keep only active terms and short pointers in the agreement or state page: replace the opening summary and current snapshot in place rather than appending logs, keep role bindings to active assignments and short pointers, and move completed work logs, round-by-round accounts and old receipts to linked history while retaining active pending effects, pauses and consumed attempt counts intact. Record confirmed decisions that alter later action and cannot be reconstructed from final code—as well as approved deferred documentation items (one line each with owner, agreed trigger and canonical pointer, plus a short cue at the trigger item)—before the next dependent step or task switch; reconcile and clear deferred items when their trigger arrives or is renamed/merged. The [summary limits](#current-entry) apply only to the opening summary.

Never bury standing rules in logs or at the end of a state page to evade a
fingerprint or inspection. Check what the fingerprint protects. If a runtime
code fingerprint inadvertently includes governance documents unused at runtime,
propose decoupling them first and obtain authority before making that change.
During transition or while a controlled entry cannot be edited, you may record
user-confirmed standing rules faithfully in an explicitly anchored section
immediately after the agreement's opening summary. Flag the unsynced entry
there and in assignments and review requests, including the gap for cold starts
without an assignment. You may use a stable pointer when the entry can be edited or
already has one. Recheck affected proposals in progress. If the user declines
decoupling or confirms a long-term control, the stable pointer and anchored
section become permanent. Flag a gap only if the entry is stale or conflicts
with that section.

Keep reasons for rejecting superseded designs and evidence for reconsideration
in decision records. Refresh broken links to the same owner directly. A change
of ownership or authority follows its decision.
Report continuity as strong only when the entry, evidence and required owners
support the actual next step; otherwise identify the weak link.

## Pause And Handoff

At the authorized current owner preserve the original goal, latest decisions,
verified and remaining work, workspace/writer state, in-flight effects, evidence,
blocker and next action. Keep the acceptance goal, consumed limits and unresolved effects tied to the
same work across renames. Reference current shared policies instead of copying
live selections. Distinguish binding exceptions from historical defaults.
Keep the full history at its original location and link
it from the short entry. For a [formal transfer](team-handoff.md), identify
the mode, released scope, responsible owners, matching work and record versions
and where to check for later changes. On recovery check for a successor before
reusing a snapshot. A progress note alone never transfers ownership.

## Recover

At startup, after compaction, on handoff and when changing checkouts, check the
actual project, working directory, effective entries and allowed reading scope.
Before a project decision, delegation, index update, write or external action,
read the applicable required sources. Read a listed file in full or the whole
section when the entry specifies one. A current, complete original already in
context can be reused. Summaries, end markers and another agent's report cannot
restore authority. Ordinary links and history stay on demand.

Use only the assigned materials for bounded investigations, proposal comparisons
and independent reviews. Respect protections and baselines in the entry.
If the host omits the entry or an anchored baseline shares a file with a draft,
restricted state or long logs, the sender supplies an authorized excerpt from
the same revision or verified line or byte ranges covering applicable terms
and exceptions. Preserve draft isolation for blind proposals and keep restricted
readers within scope. Leave missing criteria unresolved.
The list grants no extra access. A writer needs the applicable original
terms before acting. Help, examples and general discussion require no project
survey. Continue unrelated work when only one action lacks evidence.

Read long sources in contiguous parts. If context is lost again, restore the
missing originals. If the required set cannot fit, report the gap and have
its owner identify a complete current section or move history out. At major stage close, lightweight retrospective, a checkpoint or a handoff (Direct, Team and Team+A; ordinary self-checked edits exempt), run a brief owner check of current bounds, canonical placement, due deferred items and recovery reachability without creating an empty report or an extra review gate; if required reading exceeds the host's known single-read capacity, move completed work logs to indexed, on-demand history without waiting for repeated failures. Never silently
shorten the required scope.

Check that the entry, reading list and current sources still describe one consistent state, and verify the last incorporated decision and any later unsynced changes—an internally consistent snapshot can still lag by a round. When text is missing, changed or conflicting, recheck the affected set before acting, even without a compaction signal. Narrow a reread only when the change is demonstrably local. Check the actual working files, including uncommitted changes, and after long work or compaction reconcile documentation deltas from objective artifacts suited to the workspace (baseline-to-candidate diff plus untracked files in clean Git branches; stage work-package scope, receipts and recorded decisions in long-dirty trees; prior snapshots and changed-file lists in non-Git repos; host thread history when spoken decisions are in doubt, never guessing from compaction summaries). A commit or a line count alone cannot identify them. For limited access, use an authorized excerpt or confirmed bounds for that version. Never scan other sections to locate or fingerprint it.

Check write ownership, the checkpoint, pending effects, consumed attempts and
stops against current evidence. Resume only the covered action. A handoff or
refresh alone does not authorize rebinding, reopening or retrying.

## Completion Report

After the update, check actual files and affected consumers, including generated
or untracked artifacts. For a plan change, [check the next reader's route](project-docs.md#verify-and-report-proportionately)
from the current entry without relying on chat or drafts. State which actions
depend on open decisions and continue independent authorized work.
Report observed changes and gaps in the normal delivery. Distinguish source,
installed state, actual loading and reuse.
