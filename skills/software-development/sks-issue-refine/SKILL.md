---
name: sks-issue-refine
description: >-
  Use when iterating a problem to convergence inside its GitHub issue via
  research and comments before deriving the PR.
version: 0.2.2
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-task
  hermes:
    tags:
      - github
      - issues
      - research
      - problem-framing
      - workflow
    related_skills:
      - sks-issue
      - sks-triage
      - sks-investigate
      - sks-harness
      - sks-task
platforms:
  - linux
  - macos
  - windows
---

# Issue Refinement

The issue IS the problem statement. `sks-issue` opens it (body = problem
statement + `- [ ]` gate ledger + References); conclusions are posted as issue
comments. This skill is the **iteration loop**: resolve an existing issue's open
questions via research + candidate solutions until the problem statement and
acceptance criteria converge (wayfinder's fog cycle on the thread).

## When to Use

- Issue exists (`sks-issue`) but the problem is still foggy.
- NOT for opening/RFC/edge — `sks-issue`/`sks-discussion`; open once it
  converges into a statable problem.
- NOT for implementation (`sks-pr`/branch phase). Refine writes comments, never
  product code.
- Issue premise cites node resolver state, node_exporter textfile metrics,
  kubelet-log alerting, or a wiki runbook — probe the premise first
  (`references/premise-probes.md`).
- Issue cites a named skill/doc/script that may not exist (phantom forward
  references, stale See-also entries, citation-count claims).
- Running ssh node censuses from automata.

## Model: the issue comment thread is the iteration space

- Destination — the converged problem statement the body should hold.

- Fog of war — questions you can state but not answer; research until
  precise, then resolve.

- Frontier — open resolvable questions; clear one at a time.

- **Four question kinds** (only `research` fans out; `grilling` is strictly
  serial with the human):

  | Kind        | Mode   | Use when                                                      | Resolved by                                                    |
  | ----------- | ------ | ------------------------------------------------------------- | -------------------------------------------------------------- |
  | `research`  | AFK    | A fact outside the working dir blocks a decision.             | A delegated research agent; findings posted as a comment.      |
  | `prototype` | HITL   | "How should this look/behave" — talk can't settle it.         | A cheap artifact (linked); **selection stays with the human**. |
  | `grilling`  | HITL   | The default — settleable by talking it through.               | Precise one-at-a-time questions, _why_ attached.               |
  | `task`      | Either | No decision, but manual work (access, data shape) blocks one. | A precise checklist — never product code.                      |

## Procedure

1. Load — read the issue's body + comments (the read lives in
   `references/github.md`). If the problem can't yet be stated, route to
   `sks-discussion`.
2. Enumerate the fog — one line per open question in your in-agent
   scratchpad (never post raw).
3. Classify each question into one of the four kinds.
4. Resolve AFK in parallel — `research` fans out via delegation (one
   child per independent fact; isolate on `research/<name>` per `sks-task` if
   it touches the repo; read-only, never edits product code — see
   `references/delegate-research.md`). `grilling`/`prototype` engage the human
   serially — one question, wait, next.
5. Post only the conclusion as a comment — each resolution is a single
   issue comment stating the decision reached, nothing more. No finding
   dumps, candidate lists, or reference trails; body stays the stable problem
   statement. Durable References move into the body by editing it (both
   commands: `references/github.md`). Keep any reply to the human short and
   on-point. Comment shape: decision first, evidence second (diff lines or
   command output), nothing else — one resolution per comment, no nested
   parentheticals, asides become sentences.
6. Convergence test — stop when: no item reads "build the X"; fog clears;
   body is a clean problem statement + decidable `- [ ]` ledger.
7. Hand off — route to `sks-pr`/branch phase (`sks-dev` phase 3+).
   Never carry implementation into this loop.

## Pitfalls

- Writing product code — `task` only unblocks a decision, never delivers a slice
  of the destination.
- Fog as a ticket — "investigate X" with no precise question isn't a question;
  research it, then phrase the real one.
- Parallel grilling — serial only; two threads ask the same thing in different
  words. Only `research` fans out.
- Prototype self-selection — agent builds variants and picks one → broken
  ticket; the human chooses, the agent links artifacts.
- Editing the body with findings — findings stay in comments; only durable
  References may move into the body.
- Leaking the thinking — fog drafts, classification, status chatter stay
  in-agent; the thread gets only the resolved comment. Interim comments
  deletable once converged.
- Stale premise — the body's claims are hypotheses to verify, not facts to
  inherit; probe the live state each premise cites before accepting its
  criterion (recipes in `references/premise-probes.md`).
- Vehicle exists ≠ vehicle works — "the config artifact exists" is never the
  evidence; prove the signal arrives at the scrape/query before accepting the
  body's metric vehicle (`references/premise-probes.md`).
- Phantom citation — census a cited artifact token before framing fog around
  it; the body's carrier list and citation count are usually incomplete
  (`references/premise-probes.md`).
- Breadth claim — verify "N citations"/"only X carries Y" by per-file raw
  fetch + `grep -n`, never by trusting the body's enumeration.
- Wiki surface split — a PR cannot edit a wiki: state the forced PR/wiki
  split in the decision comment and prove write capability before declaring
  wiki criteria executable.
- Ordered fix — check the body's step order against the fix's mechanism; a
  re-provision step ordered before the source edit replays the stale source.
- ssh census — use hostnames, not node IPs (fleet keys are `root@<hostname>`);
  clean probe files with `mv <file> /tmp/<name>.removed` — unattended guards
  block `rm -f`.
- When operating in an org repo, read `sks-harness` `references/shikanime.md` for
  the language and template rules; follow them.

## Verification

Read the thread back — the query lives in `references/github.md`.

Every open question has a resolution comment; body holds a problem statement +
References only; convergence passes before `sks-pr` handoff.

## References

- `references/wayfinder-distillation.md` — wayfinder distillation (four kinds,
  plan-don't-build, failure modes).
- `references/delegate-research.md` — delegation fan-out snippet +
  read-only/report contract.
- `references/premise-probes.md` — premise-verification probes: metric
  vehicles, resolver, log alerting, wiki/docs census, ssh census, port
  holders, phantom citations, tailscale tags, fix order, auth proxy, audit
  log.
- `references/github.md` — the issue read, resolution comment, body edit,
  and read-back commands.

## Repo-specific notes

Read `references/cloud-pi-native.md` when refining an issue in a
cloud-pi-native repo (French refinement comments, ledger wording).

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-issue` — opens the iterated issue.
- `sks-discussion` — RFC/edge; use before problem is statable.
- `sks-pr` — solver; links back via Development metadata.
- `sks-task` — isolation for parallel `research` fan-out.
- `sks-triage` — assign metadata once converged.
- `sks-investigate` — defect root-cause research; use it when the issue is a
  diagnosed bug needing its cause, not a foggy problem needing framing.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
