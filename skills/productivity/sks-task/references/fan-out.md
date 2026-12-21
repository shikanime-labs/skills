# Fan-Out Execution

Execution details for tracked work fanned out to isolated children: the
workspace mechanics, the leaf contract, the board mirror, and the
per-harness dispatch mapping.

## Harness Delegation Mapping

The fan-out contract is harness-neutral: one child per leaf, the goal carries
the contract, the parent re-verifies every gate. Skill bodies never name the
dispatch primitive; resolve it here. The mechanics below now live with
the fan-out carrier in `sks-task`.

### Rules that hold everywhere

- One child per leaf; never bundle two leaves (defeats isolation).
- The child receives the contract (workspace path, unit gates, commit shape),
  not the parent's session context.
- The parent re-verifies every gate against real output — child self-reports
  are claims, not evidence.

### Measurement-only sweeps

When the leaves are measurements rather than code changes, the child's
output is a file, not a commit, and the contract changes shape:

- The child writes ONE out file and nothing else: no GitHub writes, no
  cluster writes, no git push. Name the allowed writes in the goal itself,
  since a child that is told only what to read will decide what to write.
- Require the out file to exist with an empty list before the first read and
  be rewritten after every item. A child that dies mid-leaf then leaves a
  partial file instead of nothing, and a batch that hits its call cap still
  returns what it measured.
- Give each item one of a fixed verdict vocabulary and require non-empty
  evidence per verdict. An unconstrained child invents verdict words the
  parent then has to reconcile by hand.
- Put VERIFIED environment facts in the contract, not assumptions: which
  hosts accept ssh from the dispatch host, which kubectl context is
  namespace-scoped, which hosts are known unreachable. A child that cannot
  reach a host reports a refusal as environment fact unless the contract
  tells it the truth and demands literal error text.
- State the budget (calls, items) in the contract so the child paces itself.
- Parent: validate every out file against the leaf's membership and the
  vocabulary before counting it. A validator bug here reads as failed
  children — self-test the validator on a known-good and known-bad file
  first.

### Fan-Out Mechanics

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

#### Procedure

Track the tree in the execution ledger: one entry per child unit in the fan-out,
marked complete only when the leaf's gate has re-run in the parent and the
stream is retired, and marked skipped when a unit does not apply — the ledger is
the execution record; status prose only reports outcomes. Read `sks-task` for
the ledger toolset of the harness in use.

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

#### Fan-out via delegation

Fan-out via delegation

Each child: workspace path, unit gates, commit shape (plain English + the org
co-author trailer). Parent re-verifies every gate via `terminal` in each
workspace before reporting done. Dispatch the harness delegation primitive
(mapping: `references/harness-delegation.md`): **one task per leaf**, the
goal carries the contract; never bundle two leaves (defeats isolation).
Course-correct a RUNNING child with the delegation steer (the text lands
on its next tool result) — use it for contract-bound corrections such as
an upstream defect found mid-pass; never re-dispatch a finished leaf to
add scope. With a board, each child works its claimed card (the worker
receives the harness task pointer) and the parent completes the card only
after re-running the leaf gate — card primitives in `sks-task`, whose
`references/hermes.md` carries them. Dispatch skeleton: see
`references/harness-delegation.md`.

**Size each leaf by the work a child can finish inside its call budget.**
A child caps at roughly 50 tool calls and a measured box costs at least
two (the read, then the second read), so cap a leaf by the measurable
units — open boxes, files, tests — and by item count, whichever binds
first: fifteen issues holding forty boxes each ran three children to the
cap and not one wrote a file. Pre-fetched inputs (issue bodies on disk)
save calls; tell the child where they are. Make each child create its
output file empty before its first read and rewrite it after every item,
so a capped child leaves a valid partial file instead of a summary in
its final message — for measurement leaves the output file is the
deliverable and a child's final message never is; a code-change leaf's
result is its workspace commit, verified by the parent's own gate run. A guard
written against an invented shape (a path pattern, a
date format, a key casing) rejects every good file and reads as failed
children when the children succeeded — run its self-test on one
known-good and several known-bad inputs before trusting a red result.

#### Read-only measurement sweeps

Read-only measurement fan-out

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

#### Board state

Board state*.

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

Each child: workspace path, unit gates, commit shape (plain English + the org
co-author trailer). Parent re-verifies every gate via `terminal` in each
workspace before reporting done. Dispatch the harness delegation primitive
(mapping: `references/harness-delegation.md`): **one task per leaf**, the
goal carries the contract; never bundle two leaves (defeats isolation).
Course-correct a RUNNING child with the delegation steer (the text lands
on its next tool result) — use it for contract-bound corrections such as
an upstream defect found mid-pass; never re-dispatch a finished leaf to
add scope. With a board, each child works its claimed card (the worker
receives the harness task pointer) and the parent completes the card only
after re-running the leaf gate — card primitives in `sks-task`, whose
`references/hermes.md` carries them. Dispatch skeleton: see
`references/harness-delegation.md`.

**Size each leaf by the work a child can finish inside its call budget.**
A child caps at roughly 50 tool calls and a measured box costs at least
two (the read, then the second read), so cap a leaf by the measurable
units — open boxes, files, tests — and by item count, whichever binds
first: fifteen issues holding forty boxes each ran three children to the
cap and not one wrote a file. Pre-fetched inputs (issue bodies on disk)
save calls; tell the child where they are. Make each child create its
output file empty before its first read and rewrite it after every item,
so a capped child leaves a valid partial file instead of a summary in
its final message — for measurement leaves the output file is the
deliverable and a child's final message never is; a code-change leaf's
result is its workspace commit, verified by the parent's own gate run. A guard
written against an invented shape (a path pattern, a
date format, a key casing) rejects every good file and reads as failed
children when the children succeeded — run its self-test on one
known-good and several known-bad inputs before trusting a red result.

### Read-only measurement fan-out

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

### Board state

Mirror the fan-out tree onto the harness work board — the durable live
state — with one card per leaf and parent/child edges reproducing the tree
exactly — depth (B needs A) and joins (C needs A AND B). The board is
durable across restarts; delegation fan-out is process-local, so the tree
survives a crash only if it lives on the board. Under the Hermes harness, read
`sks-task` `references/hermes.md` for the card create/link, heartbeat, comment,
complete/block, schedule, and list/show primitives.

- Board auto-promotion and dispatcher mechanics: see `sks-task`
  `references/hermes.md`.
- The parent re-verifies each leaf gate before closing its card; a child
  self-report is not proof.
- Note retired workspaces in the card metadata when retiring streams.
- No board in the harness: keep the issue/execution ledger as the tree
  record.

#### Cleanup

Cleanup

Resources one fan-out creates, and their removal. Run per
stream when its unit lands or is abandoned, and once more when
the whole wave closes.

##### Stream workspaces

Each stream gets `jj workspace add ../<repo>.<unit>`.
`jj workspace forget <name>` removes the registration only —
the directory stays. Remove both:

```bash
jj workspace forget <repo>.<unit>
rm -rf ../<repo>.<unit>
```

Verify with `jj workspace list` before reporting the wave done; on a board,
record the retirement in the unit card's metadata.

##### Stream bookmarks and sessions

Delete each unit bookmark (`jj bookmark delete <unit>`) once
its commit merged or was abandoned, per the landing rules.
Ended child sessions hold no on-disk state beyond the
workspace; a session still running is stopped, not deleted.
