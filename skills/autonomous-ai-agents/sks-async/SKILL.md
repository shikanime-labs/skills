---
name: sks-async
description:
  Use when splitting multi-unit work into parallel, isolated jj workspaces
  (depth-tree fan-out) and landing as independent plain `gh pr` merges.
version: 0.1.7
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - jj
      - workspaces
      - parallel
      - stacked-prs
      - gh-stack
      - delegation
      - github
    related_skills:
      - sks-dev
      - sks-pr
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Parallel Streams

Decompose a multi-unit change into parallel, isolated streams; land each as an
independent PR or stacked chain. Distills unlazy depth-tree delegation fan-out
onto jj's commit DAG as plain `gh pr` merges. Core splitting component of
`sks-dev`.

Org specifics live in `references/`: `references/shikanime.md` when operating
in a shikanime org (remote split);
`references/cloud-pi-native.md` when working in the cloud-pi-native/console
repository (French artifacts, co-author trailer, draft PRs with `Refs #N`).

## Plan lookup

Before working an item, read the `sks-plan` that produced it and use its unit
table and dates. The plan owns Start date and Target date; never replace them
with a guess. If no plan exists, say so and route the item back to `sks-plan`
before proceeding.

## When to Use

- Several units, some independent.
- Parallel agents (delegation fan-out) must not share a working copy.
- Shape: B needs A: depth (stack); C needs A AND B: join.

## Model: work is a DAG, jj executes it

- Fan-out — N children of one trunk commit = parallel independent units.
- **Depth** — child of a child = dependent unit; each root-to-leaf chain is a
  DEPENDENT CHAIN, each link its own PR (land the top link; GitHub
  waterfalls every parent in one stack merge).
- **Join** — `jj new <a> <b>` (multiple parents) = depends on several units;
  lands after them.
- **Isolation** — each stream in its OWN jj workspace (separate working copy +
  working-copy commit, same repo/graph). No contention by construction.
- **Independence test**: a unit is independent iff its file set is disjoint
  from its siblings' and it imports none of their NEW code. Otherwise it is a
  dependent unit (depth) or a join (merge).

## Procedure

Track the tree in the execution ledger: one entry per child unit in the fan-out,
marked complete only when the leaf's gate has re-run in the parent and the
stream is retired, and marked skipped when a unit does not apply — the ledger is
the execution record; status prose only reports outcomes. When running under the
Hermes harness, read `sks-context` for the ledger toolset.

1. Tree before work — decompose vs issue ledger; record tree in plan/`todo`
   with leaf gates fixed BEFORE fan-out (contracts before delegation). With a
   harness work board, mirror the tree as cards — see *Board state*.

2. Fan out — ALWAYS a NEW jj workspace; never an existing one (default is
   for trunk observation). One workspace per unit, rooted at trunk; name
   `<repo-name>.<unit>` (repo-global, dot-qualified):

   ```bash
   jj workspace add ../<repo-name>.<unit> --name <repo-name>.<unit>
   ```

   New workspace's working copy is a child of `@`; for depth > 1 root with
   `jj new <parent>`.

3. Work each stream in its dir; commit per `sks-commit` — every commit
   carries the Automata co-author trailer:

   ```bash
   jj describe -m "<subject>" -m "<co-author trailer>"
   ```

4. Land (push to `origin`, PRs with `--head <org>:<branch>`; see
   `sks-dev`):
   - Independent unit: own bookmark + standalone PR (or single-member stack).
   - Dependent chain: one bookmark per link; open each PR per `sks-pr`
     (body via `--body-file`, never inline `--body`), link the base-chained
     PRs into a native stack, then land the TOP link with
     `gh stack merge <top-pr> --yes --squash` — GitHub waterfalls every
     parent below in one action (see `sks-land`). Base chaining alone is
     not a stack.
   - PR↔issue linkage and duplicate/stack checks belong to `sks-pr`;
     Development-link mechanics to `sks-triage/references/pr-scope.md`.

5. Verify bottom-up — each leaf's checks run IN its workspace; dispatcher
   re-runs them (subagent self-reports aren't evidence). Retire with
   `jj workspace forget <name>`; refresh idle with `jj workspace update-stale`.

## Fan-out via delegation

Each child: workspace path, unit gates, commit shape (plain English + the org
co-author trailer). Parent re-verifies every gate via `terminal` in each
workspace before reporting done. Dispatch the harness delegation primitive
(mapping: `references/harness-delegation.md`): **one task per leaf**, the
goal carries the contract; never bundle two leaves (defeats isolation).
Course-correct a RUNNING child with the delegation steer (the text lands
on its next tool result) — use it for contract-bound corrections such as
an upstream defect found mid-pass; never re-dispatch a finished leaf to
add scope.

**Size leaves by the work a child can finish inside its tool-call cap.**
Leaves cut by item count alone overrun: a leaf holding fifteen issues
with several probes each hit the fifty-call cap in every child and wrote
no output at all. Cap by the measurable units — open boxes, files, tests —
and by item count, whichever binds first, so a leaf fits the budget with
room for the second read the contract requires. Pre-fetched inputs (issue
bodies on disk) save calls; tell the child where they are. With a board,
each child works its claimed card (the worker receives the harness task
pointer) and the parent completes the card only after re-running the
leaf gate — card primitives in `sks-context`
under the Hermes harness. Dispatch skeleton: see
`references/harness-delegation.md`, Hermes row.

**Size each leaf against the child's call budget before fan-out.** A child
caps at roughly 50 tool calls and a measured box costs at least two (the
read, then the second read), so cap a leaf by the number of items it must
measure (about 12), never by a count of issues: fifteen issues holding
forty boxes each ran three children to the cap and not one wrote a file.
Make each child create its output file empty before its first read and
rewrite it after every item, so a capped child leaves a valid partial
file instead of a summary in its final message. The file is the
deliverable; a child's final message never is.

## Read-only measurement fan-out

Not every fan-out lands a PR. Measuring many issues' acceptance ledgers in
parallel is the same tree shape with a different contract: no workspace, no
commit, one output file per leaf. Use it when the loop has more issues than
one pass can read and the owner needs a decision-ready table.

1. Slice the set so leaves are disjoint by construction (one leaf, one
   subset of one rank slice). Prove the slice with a count: rows summed
   across leaves equal distinct (repo, number) pairs.
2. Write ONE contract file every child reads, holding the verdict
   vocabulary, the read rules, the output schema and the access facts.
   Keep it in sync with the file layout: a contract naming a leaf prefix
   the files no longer use sends every child to a missing path.
3. State the parked set in the contract and cross-check it against the
   leaves before dispatch; a parked issue that is not on any leaf is a
   wrong claim in a file every child reads.
4. Class each issue by cost before slicing. An issue whose every box is a
   bot control (a dependency dashboard has no acceptance heading; its
   checkboxes are body writes) is all `needs-write` and is best filtered
   out of a measurement fan-out altogether.
5. Validate each returned file before any verdict in it counts, then
   aggregate with a script, never by reading.

## Board state

Mirror the fan-out tree onto the harness work board — the durable live
state — with one card per leaf and parent/child edges reproducing the tree
exactly — depth (B needs A) and joins (C needs A AND B). The board is
durable across restarts; delegation fan-out is process-local, so the tree
survives a crash only if it lives on the board. When running under the
Hermes harness, read `sks-context` for the card create/link,
heartbeat, comment, complete/block, schedule, and list/show primitives.

- Board auto-promotion and dispatcher mechanics: see `sks-context`
  `references/hermes.md`.
- The parent re-verifies each leaf gate before closing its card; a child
  self-report is not proof.
- Note retired workspaces in the card metadata when retiring streams.
- No board in the harness: keep the issue/execution ledger as the tree
  record.

## Pitfalls

- **Pseudo-independent units** (overlapping file sets) mean merge conflicts at
  join; fix the decomposition, not the conflict.
- **Workspaces share the repo** — bookmarks and the commit graph are GLOBAL:
  one bookmark per unit, never two streams on one bookmark.
- **Fan-out before contracts** — spawning children without fixed gates
  reproduces the prose-enforcement failure the gates exist to prevent.
- Forgetting `jj workspace update-stale` on a workspace left idle while the
  trunk advanced — it does not auto-advance.
- **A child's "committed" status is not evidence.** Read each workspace
  before landing: `git status --porcelain` must be empty and `git log -1`
  must show the intended subject and co-author trailer — a child that dies
  mid-pass (provider error, timeout) leaves its edits uncommitted, and one
  that snapshots mid-flight counts a raw undescribed commit as done.
- **A child's final message is a claim; only its output file is a result.**
  Validate the file against the leaf's contract before any verdict in it
  counts — membership, allowed values, non-empty evidence, a read clock
  not later than `date`. Then validate the validator itself: a guard written
  against an invented shape (a path pattern, a date format, a key casing)
  rejects every good file and reads as three failed children when the
  children succeeded. Run its self-test on one known-good and several
  known-bad inputs before trusting a red result. Where a child's summary
  and its file disagree, the file wins, and a summary's caveat (a count that
  differs from the leaf input, a host it could not reach) is a finding to
  reconcile, not noise.
- **A child reporting an environment refusal is reporting its own failure.**
  "ssh refused by policy" with no error text is a claim, and a child that
  cannot reach a host will invent a reason rather than report the gap. Put
  verified environment facts into the contract (which ssh paths work from
  the dispatch host, which kubectl context is namespace-scoped) and require
  the literal error text for every unreachable target, retried once. Verify
  the first refusal yourself before recording `undecidable` on any box.
- **Dispatch a leaf only once its inputs are past their gates.** A clock box
  whose mark has not passed, or a deploy box before the deploy, is
  undecidable in any child's hands; hold that leaf and dispatch it after the
  mark rather than spending a child on boxes it cannot decide. Then read the
  child's own caveat before its verdict: a summary that flags a mismatch
  with the leaf input — a body the bot regenerated mid-leaf, a count that
  differs from the plan — is the child naming the verdicts to re-read.
- **Run the formatter on the unit's file set, never the tree.** A repo with
  pre-existing format drift reformats unrelated files on a full run and
  committing them ships churn: after any formatter pass, `git checkout --`
  every touched file outside the unit's scope before the commit.
- **A repo hook can refuse a child's commit** (Signed-off-by demands, lint
  hooks): bypass with `git -c core.hooksPath=/dev/null commit` only when
  the gate is enforced elsewhere (signing at push) — never skip the
  substantive gate.
- **An upstream defect found during one stream's pass is steered into that
  stream's edit set** when it lives inside the stream's scope — one PR
  carries the fix; opening a parallel fix PR forks the same hunk into two
  landings.
- **A validator with an unchecked assertion passes bad output.** Write the
  leaf validator before the children return, then self-test it on three
  known-bad inputs (short count, empty evidence, a secret-shaped string)
  and one known-good file — a guard written from the guessed API shape
  rejects correct rows or, worse, accepts anything. Assert against fields
  the source actually returns (`closed`/`open` lowercase, a `merged`
  boolean), never a remembered casing.
- **A validator that fails on every input indicts the validator.** Re-run
  the self-test after ANY edit to it and read the failing line: a path
  built from the leaf name breaks the day the naming scheme changes, and a
  timestamp pattern written from memory rejects the exact format the
  contract told children to paste (`date -u` on macOS prints a 24-hour
  clock followed by a bare `UTC`, no meridiem). When every child's file
  fails the same check, print the real value and match the pattern to it
  before sending a single child back.
- **A child reports its own tool failure as a fact about the world.** One
  child wrote that ssh to the fleet was "refused by policy" and marked
  five boxes undecidable on it; a single manual ssh succeeded to every
  host. Put verified access facts in the contract (which hosts accept
  ssh, which context is namespace-scoped), require the exact error text
  for any failure, and re-run one of a child's "impossible" reads yourself
  before accepting an `undecidable`.

## Verification

```bash
jj workspace list && jj log -r 'all()' --limit 20   # tree shape on screen
gh pr list --repo <org>/<repo> --state open          # PRs exist per leaf
```

DAG matches planned tree; every leaf has a PR linked to its issue; every gate
has in-workspace evidence. With a board, read each leaf card (show primitive
in `sks-context` under the Hermes harness): `done` with evidence
metadata or `blocked` with a kind — the parent card completes only after
every leaf gate re-runs in the parent.

## See also

- `sks-context` — environment and harness facts, tool choice; read it
  first. When running under the Hermes harness, read `sks-context`
  `references/hermes.md` for the harness primitives (execution ledger,
  board/kanban, delegation, CLI).
- `sks-dev` — parent; run its assumption-validation gate BEFORE
  fan-out.
- `sks-commit` / `sks-pr` — commit shape (co-author trailer) and PR linkage.
- `sks-tldr` — the end-of-loop block each child returns and the parent
  re-emits per unit.
- Harness board primitives — the durable board behind *Board state*; fall
  back to the issue/execution ledger when absent.

## Cleanup

Resources one fan-out creates, and their removal. Run per
stream when its unit lands or is abandoned, and once more when
the whole wave closes.

### Stream workspaces

Each stream gets `jj workspace add ../<repo>.<unit>`.
`jj workspace forget <name>` removes the registration only —
the directory stays. Remove both:

```bash
jj workspace forget <repo>.<unit>
rm -rf ../<repo>.<unit>
```

Verify with `jj workspace list` before reporting the wave done; on a board,
record the retirement in the unit card's metadata.

### Stream bookmarks and sessions

Delete each unit bookmark (`jj bookmark delete <unit>`) once
its commit merged or was abandoned, per the landing rules.
Ended child sessions hold no on-disk state beyond the
workspace; a session still running is stopped, not deleted.
