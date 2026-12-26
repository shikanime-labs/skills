---
name: sks-hypothesis
description: >-
  Use when a goal rests on an unproven belief before any planning: state the
  hypothesis, run the experiment, record the verdict, and hand only confirmed
  outcomes to sks-plan.
version: 0.2.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-adversarial
      - sks-comment
      - sks-issue
      - sks-triage
  hermes:
    tags:
      - workflow
      - hypotheses
      - planning
    related_skills:
      - sks-issue
      - sks-issue-refine
      - sks-discussion
      - sks-plan
      - sks-iterate
      - sks-investigate
      - sks-adversarial
      - sks-tldr
      - sks-comment
      - sks-triage
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# Hypothesis Loop

The entrypoint of plan iteration: every goal that rests on an unproven
belief enters here, not at `sks-plan`. State the belief as a falsifiable
hypothesis, run the cheapest experiment that can fail it, record the
verdict with evidence. Only a confirmed verdict unlocks planning; an
invalidated one closes `not planned` and saved the build. Build is
`sks-dev`, measure is the protocol's checks, learn is the verdict comment.
The plane stack runs hypothesis → plan → iterate: `sks-plan` decomposes
confirmed verdicts into units, `sks-iterate` pulls only cards whose ledger
carries that justification. This skill sits beside `sks-investigate` (which
finds defect root causes) and `sks-adversarial` (which probes in a sandbox):
a hypothesis decides a belief, not a bug.

## When to Use

- "Plan <idea>" / "we should build <X>" — before any unit is cut, when the
  payoff, the need or the approach is a belief rather than a fact.
- A converged RFC, audit finding, incident review or user goal states a
  claim a cheap test can confirm or refute before build-out.
- "Access the hypotheses to develop later with sks-plan" — the standing
  register of hypothesis issues is the backlog; confirmed entries seed
  `sks-plan` milestones.
- A card or unit whose ledger cannot show why the work was accepted
  (`sks-iterate` and `sks-plan` route it here).
- Not for root-causing a known defect — that is `sks-investigate`. Not for
  disposable probing with no recorded claim — that is `sks-adversarial`.
  Not for a stated decision, a defect fix or a compliance demand — those
  are justified by the decision itself and go straight to `sks-plan`.

## Procedure

1. Extract the hypothesis. Phrase the belief falsifiably in one
   sentence: "We believe that <change> will <measurable outcome>." An
   unfalsifiable sentence is a preference, not a hypothesis — route it to
   `sks-discussion` for convergence first. Name or link the parent context
   the claim spun off from; hypotheses never open parentless.
2. Open the hypothesis issue (`sks-issue` create step, org EXPERIMENT
   form): Hypothesis carries the claim plus the parent link; Demands lists
   what must hold regardless of the outcome, as a command-decidable
   tasklist; Protocol states the measurement, candidate set, and duration.
   Keep the form's `question` label; triage still runs
   (`sks-triage`). Check the repo's issue types before creation and never
   open with a null type — the query and the fallback rule live in
   `references/github.md`.
3. Run the protocol exactly as recorded — in the `sks-adversarial`
   sandbox when the checks are destructive. Deviating from the protocol
   invalidates the verdict: amend the issue first, then run. Every demand
   check runs once with its output captured as evidence.
4. Record the verdict as an issue comment (`sks-comment` shape):
   confirmed or invalidated, the evidence lines that decide it, and the
   next move — build-out via `sks-plan`, a re-test with an amended claim,
   or drop. The issue body stays stable; findings live in comments.
5. Close the loop. Confirmed outcomes hand off to `sks-plan`: the
   verdict comment names the goal and the demands become seeded ledgers.
   Invalidated outcomes close as `not planned` with the verdict comment as
   rationale; a re-test opens a fresh hypothesis issue linked to the same
   parent.

## Pitfalls

- **A claim that cannot fail.** "It would be nice if" tests nothing;
  rewrite it as a measurable belief or send it to `sks-discussion`.
- **Planning before the verdict.** Units cut on an unconfirmed hypothesis
  are a build on a belief; `sks-plan` routes such goals here, and a plan
  that skipped this gate is re-planned once the verdict lands.
- **Missing demands.** Without outcome-independent requirements, an
  experiment that confirms by breaking something proves nothing.
- **Prototype on a live profile.** An experiment that installs a hook or a
  config change belongs in a disposable profile; name the live profiles the
  card must not touch, and end the card's scope at the verdict — shipping is
  a separate unit.
- **Protocol drift.** Changing the measurement after seeing partial
  results invalidates the verdict; amend the issue and rerun from zero.
- **Verdict in the body or the PR.** The body must stay stable for
  triage; evidence posts as comments (`sks-issue`).
- **Orphan confirmed outcomes.** A confirmed hypothesis without a
  `sks-plan` hand-off is an open loop — record the hand-off, even when the
  plan is "later".

## Verification

Read the issue and its comments back (the queries live in
`references/github.md`): body carries Hypothesis, Demands, Protocol
sections; parent linked; verdict comment present — confirmed or
invalidated, evidence cited.

Done when the hypothesis issue is triaged and boarded, the protocol ran as
recorded, and the verdict comment states the outcome with cited evidence
plus the next move.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-plan` — the plane a confirmed verdict unlocks; routes unproven goals
  here.
- `sks-iterate` — pulls only cards whose ledger carries a justification.
- `sks-issue` — creation conventions this skill conforms to.
- `sks-adversarial` — the sandbox protocols run in when destructive.
- `sks-investigate` — the root-cause sibling for defects.
- `sks-discussion` — convergence loop for an unfalsifiable claim.
- `sks-issue-refine` — convergence loop for a claim still settling.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
