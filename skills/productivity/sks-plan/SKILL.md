---
name: sks-plan
description: >-
  Use when planning a milestone from a goal or a single unit: converge
  direction, decompose into dependency-ordered units, fill the milestone with
  triaged, boarded issues ready for sks-iterate.
version: 0.6.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-bulk
      - sks-discussion
      - sks-hypothesis
      - sks-issue
      - sks-milestone
      - sks-project
      - sks-task
      - sks-tldr
      - sks-triage
  hermes:
    tags:
      - workflow
      - planning
      - milestone
    related_skills:
      - sks-discussion
      - sks-hypothesis
      - sks-issue
      - sks-triage
      - sks-milestone
      - sks-project
      - sks-iterate
      - sks-dev
      - sks-tldr
      - sks-harness
      - sks-bulk
      - sks-task
platforms:
  - linux
  - macos
  - windows
---

# Milestone Planning

Strategy plane above the execution loop: turn a goal into a milestone ready
to iterate — a filled milestone plus a dependency-ordered set of triaged,
boarded issues whose acceptance ledgers seed the work. The plane stack:
this skill (strategy) > `sks-iterate` (execution loop) > `sks-milestone`
(release readiness) > `sks-issue` (problem statement) > `sks-pr` (the how,
what, why of the solution) > `sks-dev` (local mechanics) > `sks-commit`
(atomic change); `sks-project` is the board where the works of teams are
organized. Every artifact this plan emits is written by the skill that
owns its plane; the loop that consumes the result is `sks-iterate`. The
work board is the plan's live execution state — the dispatcher claims
`ready` cards and spawns the assigned profile in an isolated worktree —
so the plan document stays the contract and the board is the state the
dispatcher drives.

## When to Use

- "Plan the <goal> milestone" / a goal too large for one unit — decompose
  and fill the milestone.
- An RFC just converged (`sks-discussion`) and its direction needs units.
- A single unit that wants a plan — same plane, no decomposition or new
  milestone; converge → issue → board → `sks-dev`.
- Not for minting the nixpkgs-release milestone plane across repos — that
  is `sks-milestone`; this skill fills a milestone with units, that one
  owns the release calendar.

## Procedure

For a single unit, steps 3–4 collapse to the one unit and step 5 creates no
new milestone; triage → converge → issue → board still apply.

1. Triage the target first if not done. Before cutting units, run
   `sks-triage` on the target repo or org unless its scan already reports
   zero gaps. Planning on an untriaged backlog re-cuts units around stale
   metadata. Field rules stay in `sks-triage`; never restate them here.

2. Converge the goal. Unconverged direction goes to `sks-discussion`
   first; units cut before the direction settles are rework. Converged
   means the RFC closed or the user stated the goal as fact. A goal that
   rests on a belief about the outcome — that a change will pay off, that
   users want it, that an approach is faster — is not converged until its
   hypothesis is confirmed: route it to `sks-hypothesis` and decompose
   only the confirmed verdict. A defect fix, a compliance demand or a
   stated decision needs no hypothesis.
   Convergence is a research step, not just an RFC check. For an
   "add support for X" goal on a deployed component, run these probes
   before cutting units — they often converge the goal on the spot and
   collapse the plan:
   - **Upstream may already ship it.** Search the upstream repo's issues
     (the query lives in `references/github.md`) — a feature issue
     closed as completed means the work is config, not code.
   - **The deployment may already hold the artifact.** Read the live state
     (sts env dump, files on the model/data volume via `kubectl exec ...
     ls`) — a feature present but unflagged reduces the plan to one
     env-var unit, and the discovered facts (flag name, file already on
     disk, gateway route already preferring the backend) seed the
     acceptance ledgers directly.
   - **Every consumer may already carry it.** When the goal is "make N
     repos conform", do not read one repo and generalise: write one
     scripted probe (a loop over the repo list, one API read each, a
     table out) BEFORE cutting units and run it over the whole population.
     A goal premised on a gap that the table shows already closed shrinks
     to its real remainder. A probe that returns an empty body is a failed
     probe, not a measurement of absence — re-point it at a path you have
     confirmed exists before reading it as "not there".
   - **A skill may already be present and never load.** For "the agent
     does X badly" goals, read enabled state with the harness skills CLI
     (the harness in use: `sks-harness`) — never a
     directory listing of
     the skills tree, where catalog skills sit one category deeper than a
     scan expects — and count the sessions that did the work without a
     `skill_view` of that skill. A doctrine on disk and never loaded
     makes the unit routing or measurement; distributing it again is a
     unit cut on a false premise.
   - **The milestone convention is visible in the live milestone list**
     (the query lives in `references/github.md`) — a repo already
     carrying goal-titled milestones alongside the release train
     accepts a goal-titled milestone; confirm before minting.
   One search pass over goal-adjacent issues and board cards in the target
   repo (the issue query lives in `references/github.md`) makes the unit
   cut extend the existing set instead of duplicating it. A goal
   continuing an already-shipped project usually already has a
   goal-titled milestone holding the original (closed) unit issues —
   extend that milestone and continue its U-numbering rather than
   minting a new one or restarting the numbering.
   When the goal arrives as product intent — a PRD, a roadmap ask, a
   feature crossing services — converge it into a capability contract
   before any unit is cut: one-paragraph restatement, the constraints
   and invariants that must hold, the interfaces the work touches, and
   the unresolved decisions that block implementation. Never invent
   product truth: an open question stays open and marked, fixed policy
   is named as policy, and a decision only the owner can make routes to
   the owner, not to a guess in the plan prose.

3. Decompose into units. One unit is one issue's worth of work,
   complete in a single `sks-dev` pass. Identify first the minimal path
   that reaches the goal — manual if it suffices. Distinguish
   indispensable units from optional improvements; the latter may stay
   visible in the epic but out of the default delivery lot; never make
   them blockers of the manual path. For each unit, pose a dependency
   only when, without it, that unit's result cannot be delivered — an
   integration ticket may depend on the tooling it uses without the manual
   delivery depending on it. Mark the independent ones — they form the
   fan-out groups the loop will route together.
   Run the incoherence gate on every unit: one that re-models what an
   existing skill already owns is reshaped to extend that owner or
   dropped; siblings must stay file-disjoint, or they become a second
   dialect of one model and the catalog pays for both.
   Three measurable rules bind the gate: (a) translation-matrix cap —
   a plan adding a unit that two or more existing units must translate
   to is re-cut; (b) transition discipline — a plan may carry at most
   ONE unfinished paradigm transition, and opening a second before the
   first lands is refused; (c) doom-cycle guard — before planning
   cleanup work, read the milestone and board for a prior cleanup of
   the same area: if one exists unfinished, the plan FINISHES it
   (front-loaded scope) instead of starting a parallel pass.
   For every unit that writes custom code, search before cutting: does
   a package, tool or skill already cover it? The unit then adopts it
   as-is, extends it with a thin wrapper, composes small pieces, or
   builds — and names which. A search channel that was unavailable is
   reported as skipped, never as "nothing found": an unrun search is
   not a verdict. Classify each unit by kind — defect, net-new
   capability, refactor, review-only, research — and let the kind pick
   the owning plane: defects route through `sks-investigate`, the rest
   ride `sks-dev`. A unit whose work no surface in the loop can carry
   is reported as a manual remainder, never forced onto a card that
   cannot run it.

4. Cut the set. Drop every unit not required to reach the goal;
   speculative units are re-planned when they become real. Accept into the
   plan only work whose justification is clear: each unit names the
   evidence that warrants it (the confirmed verdict, the defect's root
   cause, the decision). A unit whose justification cannot be stated is
   not planned work; it is a hypothesis — open it with `sks-hypothesis`
   or drop it. Run the table past an adversarial reviewer first: a
   fresh session that did not write the plan, holding the goal and the
   unit table and nothing of the conversation behind it, checks
   completeness, dependency correctness, and whether every unit is
   executable cold. Fix the critical findings before the table goes
   out; the review and its fixes ride as a plan comment on the issue,
   not in the message. Present the
   table — unit, depends on, fan-out group — and wait for approval before
   writing anything: opening issues is a gated batch (`sks-bulk` shape).
   The director reads plans as a decision menu, not an analysis essay.
   Emit, in this order and nothing before it: one line naming what the work
   is after; if the direction is not yet converged, a two-option fork with
   the recommendation and the single axis the choice trades on; the unit
   table; then one go/no-go question. Analysis prose (audit evidence,
   tradeoff discussion) belongs in the issue bodies the plan opens, not in
   the plan message — leading with it gets "what are you after" back.

5. Fill the milestone. Org-wide planning skips archived and empty repos
   per `sks-harness`. Attach the milestone the user names when one
   exists; otherwise create one titled after the goal — in every repo
   holding units when the set spans repos — but only where the repo
   tracks no release milestones: a repo on semver release trains takes
   the next minor/major for capacity (the highest open patch of the
   current minor for defects), and a goal-titled milestone minted there
   splits the train. Which convention applies is an org fact (the owning
   skill's `references/<org>.md`).

   Create or attach the milestone per `sks-milestone`, which owns the
   creation command, payload shape and due-date discipline.

   No due date unless a real deadline exists: a due date is a commitment,
   never invented to fill the field (rule owned by `sks-milestone`).

6. Open and triage every issue (`sks-issue` then `sks-triage`):
   body is the problem statement, the acceptance ledger already seeded
   command-decidable; dependencies recorded as issue relationships at
   triage, never only in the plan prose. Every body executes cold: a
   fresh agent reads the issue alone and can run the unit — context,
   constraints and verification included, nothing that lives only in
   the plan prose or an earlier unit. This step owns the milestone
   assignment: triage never sets one, so every unit lands on the
   milestone here (or in step 5 when the issue already exists). The
   assignment survives the lifecycle: a unit's PR triages onto its
   issue's milestone (`sks-triage` owns the mechanics) — a milestone
   dropped at PR open is the plan's decision lost.

   Units that already exist as open issues are attached, not re-opened:
   reuse the issue and complete its triage instead. Link it to the parent
   epic as a sub-issue (the mutation lives in `references/github.md`)
   and read the parent back per unit before reporting the tree.

   Read the repo's type set before choosing one (the query lives in
   `references/github.md`): it is per-repo, and a repo without an
   Experiment type takes a hypothesis as `Feature`, which carries the
   dates this step pins.

   Set `Start date` and `Target date` on every unit here. The plan owns
   those fields because it owns the sequence: Start date is the planned
   begin, Target date the planned finish. Read both from the unit table
   or the milestone window. Never leave either empty and never inherit a
   triage default when a plan exists. Use
   `sks-triage/references/issue.md` for the write mechanics.

   Firing the approved batch: issue creation differs from issue edit in
   ways that abort the whole batch call — read `references/github.md`
   before composing it. Dependencies ride creation itself, so open the
   chain in dependency order in one pass instead of a second edit round.

7. Board the set (`sks-project`): every card Status `Ready` on the
   family board — the board is what `sks-iterate` reads; no board, no
   loop. Probe the board owner live before filing — file infra units
   on the org-owned domain board (the owner probe and the org board map
   live in `references/github.md`). Their Status vocabulary is
   per-board live state and drifts — boards rebuild options and rename
   columns between sessions (the family board's Status has carried
   both `Todo` / `In Progress` / `Done` and `Backlog` / `Ready` /
   `In progress` / `In review` / `Done` spellings). Resolve column
   names and option ids at runtime (the probes live in
   `references/github.md`); never reuse ids or
   names read in an earlier session. The field SET drifts the same
   way — date, effort and custom fields vanish and priority
   vocabularies change between sessions — so read every field you
   intend to write at write time; when a date field is absent,
   carry Start/Target dates in the unit's plan comment on the issue
   instead of leaving them unset. Adding and editing items works on
   these boards even when a metadata probe reports "no accessible
   projects (needs project scope)" — that probe uses a different auth
   path and its empty result is not a gate (the commands live in
   `references/github.md`). An infra board may also carry a `Queue`
   single-select (Ready to land / In review / Blocked / Draft) beside
   Status: a freshly triaged card is Status `Todo` with Queue UNSET —
   do not park new units in `Draft`. The item edit can set a Queue
   value but never clear one; clearing needs the GraphQL mutation in
   `references/github.md`; swapping its project and item ids fails.
   Take the item id for the edit from the item list filtered on the
   issue number, never from the add command's printed node id — a
   truncated id fails while the item sits in the default column (the
   command and its error text live in `references/github.md`).

8. Project onto the work board. One card per unit with the issue link and
   an acceptance-criteria pointer in the body — the card references the
   issue, never restates it — assignee set to the profile that will run
   the unit, priority mirroring the plan ordering. Dependency order rides
   the graph (parents at create or a link after), time-gated and event-gated
   units are parked instead of claimed early, and the worker lifecycle
   (heartbeat, notes, verified handoff, structured stall) runs on the card.
   Read `sks-task` for the board primitives and `sks-harness` for the shell CLI.
   No board in the harness →
   degrade gracefully: the GitHub board and issue ledger stay the state,
   record the no-op.

9. Close the planning loop with the report block (`sks-tldr`) and
   hand execution to `sks-iterate`.

## Pitfalls

- **Do not restate the children.** Issue shape, triage fields, board
  moves, and the loop itself are owned by their skills; a wrapper that
  re-teaches them drifts the day a child changes.
- **Ledger seeded thin.** An issue landing without command-decidable items
  defers its convergence into the loop — the expensive place to settle it.
- **Dependency order lost.** An order stated only in the plan report is
  gone next session; triage writes it onto the issues as relationships.
- **Card restates the issue.** A board card whose body copies the issue
  body drifts the day the issue changes; the card links the issue and
  points at the acceptance ledger, nothing more.
- **Planning an unconverged goal.** The RFC gate is cheaper than re-cutting
  the unit set after direction shifts.
- **Plan filed without the adversarial pass.** The author cannot see the
  plan's gaps with author's eyes; a fresh reviewer against the checklist
  costs one round and catches the missing unit and the un-cold brief.
- **Custom code where a package suffices.** A unit that writes a utility
  without the search pass re-invents what is maintained elsewhere; the
  adopt/extend/build decision is the unit's, and it is made before the
  code, not after.
- **A goal-titled milestone in a release-train repo.** A repo tracking
  semver release milestones takes its next train; a parallel goal-titled
  milestone orphans the units from the train and fragments the release
  audit.
- **Inventing a due date.** The milestone carries a date only when a real
  deadline exists; an empty field is honest.
- **Epic bodies restate the work set.** When units hang off a parent
  epic, its body and Références carry only non-sub-ticket context; the
  sub-issue tree is the work set. A second in-body ticket list drifts the
  day an external actor attaches or detaches a unit.
- **Shared trackers mutate between reads.** Re-read the linkage set
  (parents, sub-issues, board items) immediately before a batch of
  relationship writes and diff live against intended: another session,
  teammate, or bot can attach or detach in between. Never remove an
  external actor's attachment without instruction; report it.

## Verification

Read back from the live milestone, issue list and board before the
report — the read-back queries live in `references/github.md`:

- the milestone exists and carries the goal title;
- every approved unit is an open issue on that milestone;
- every card sits on the board with Status `Ready`.

Done when the triage gate passed and every approved unit is an open,
triaged issue on the milestone,
boarded `Ready`, dependencies sit on the issues, Start date and Target date
carry this plan's values, the board shows one card per approved unit
linked to its issue with the dependency edges in place (or the no-op is
recorded when the harness has no board), and the report block names the
hand-off to `sks-iterate`.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `references/github.md` — the GitHub mechanics this body defers:
  milestone, issue, issue-type and board commands; load it when a step
  names it.
- `docs/agent-workflow.md` — load when the unit depends on other skills or
  when the milestone spans more than one concern.
- `sks-discussion` — convergence gate before decomposition.
- `sks-issue` / `sks-triage` — the artifacts this plan emits.
- `sks-milestone` — release readiness; owns due-date discipline and the
  nixpkgs-release plane.
- `sks-project` — the board the plan loads.
- `sks-iterate` — the loop that consumes the plan.
- `sks-dev` — the unit lifecycle each card runs.
- Harness board primitives — the live execution state this plan projects
  onto.
- `sks-tldr` — the report block that closes the planning loop.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
