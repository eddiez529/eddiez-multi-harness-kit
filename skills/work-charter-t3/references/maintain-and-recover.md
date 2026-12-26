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

Maintain concrete start/recovery/method routes, decided items, open dependencies,
authoritative sources and genuine local exceptions in the project's existing
entry. Leave why superseded architectures were rejected and what evidence would
reopen them in decision records. Refresh broken links to the same owner directly;
a different ownership or authority choice follows its decision.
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

Use only the assigned materials for bounded investigations and independent
reviews. The list grants no extra access. A writer needs the applicable original
terms before acting. Help, examples and general discussion require no project
survey. Continue unrelated work when only one action lacks evidence.

Read long sources in contiguous parts. If context is lost again, restore the
missing originals. If the set repeatedly cannot fit, report the gap and have its
owner identify a complete current section or move history out. Never silently
shorten the required scope.

Check that the entry, reading list and current sources still describe one
consistent state. When text is missing, changed or conflicting, recheck the
affected set before acting, even without a compaction signal. Narrow a reread
only when the change is demonstrably local. Check the actual working files,
including uncommitted changes. A commit or a line count alone cannot identify
them. For limited access, use an authorized excerpt or confirmed bounds for
that version. Never scan other sections to locate or fingerprint it.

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
