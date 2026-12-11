---
name: sks-bulk
description:
  "Use when applying one instruction to many targets — repos, issues, PRs,
  orgs, or any enumerable agentic batch: enumerate targets, drive the batch
  from a plan file, and verify every result."
version: 0.2.1
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - bulk-ops
      - fan-out
      - audit
      - github
    related_skills:
      - sks-commit
      - sks-delegate
      - sks-dev
      - sks-issue
      - sks-pr
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Bulk Ops

Apply one instruction to N targets. A target is whatever the instruction
names: every repo in an org, every open issue matching a filter, every PR
touching a path, or any other enumerable agentic target. This is the
N-target shape: one target is `sks-dev`, and one unit that must not
fold in foreign WIP is `sks-delegate`.

For org specifics — target orgs, canonical checkout paths, branch and PR
policy, commit envelope, and the ruleset-approval resolution — read
`references/shikanime.md` when operating in a shikanime org.

## When to Use

- "Which targets miss X?" — an audit across the set.
- "Add X to every target" / "backport Y across the org" — a batch mutation.
- "This same fix has to land in N repos."
- "Label / close / reassign every issue matching Q."
- One PR per repo derived from a single census.
- Any other single instruction with an enumerable target set.

Not for: a single target (`sks-dev`), or parallel units inside one
repo (`sks-async`).

## Procedure

Track the batch in the execution ledger: one entry per target (mirroring its
plan-file row), marked complete only when the target's live state is verified
after the batch, and marked skipped when a target drops out of the set — the
ledger is the execution record; status prose only reports outcomes. When running
under the Hermes harness, read `sks-context` for the ledger toolset.

1. Enumerate and filter targets in the query, not afterwards. Empty
   repos carry no default branch, so every later branch or commit step fails
   on them:

   ```bash
   # repos in an org
   gh repo list <org> --limit 200 --json name,isArchived,defaultBranchRef
   # issues matching a filter
   gh issue list -R <org>/<repo> --search "<query>" --json number,title
   # PRs matching a filter
   gh pr list -R <org>/<repo> --json number,headRefName
   # any other target kind: emit one row per target into the plan file
   ```

   Done when the target list drops archived and empty repos; record its size
   as N.

2. Detect gaps from ground truth per target, never from a cached summary
   endpoint — the community-profile endpoint serves a stale cache, reporting
   files that exist as missing and health percentages that contradict the
   tree:

   ```bash
   gh api repos/<org>/<repo>/contents --jq '.[].name'
   ```

   Done when the probe agrees with one real clone.

3. Source canonical content from a target that already has it rather
   than inventing boilerplate per target:

   ```bash
   gh api repos/<org>/<repo>/contents/<file> --jq .content | base64 -d
   ```

4. Drive the loop from a tab-separated plan file, one row per target,
   read with `while IFS=$'\t' read` — `xargs` splits on whitespace, so a
   multiword argument list (file names per target) flattens into garbage
   invocations that no-op silently. Keep the script re-entrant —
   `[ -d "$d/.git" ] || git clone …` with fresh unique clone dirs, never an
   `rm -rf` preamble, which trips an approval prompt and stalls an
   unattended batch on a non-essential step.

   Full-command plan lines beat argument-list columns. `$args` word-splitting
   shatters quoted multiword values (`--add-label "technical debt"` arrives as
   two garbage args). `gh issue/pr edit --milestone` takes the milestone
   TITLE, not its number — a numeric column fails "'37' not found" minutes
   into a batch.

   On a harness with board primitives, the board is the resumability layer
   for big batches: one card per target (or per target batch), so an
   interrupted sweep resumes from the board instead of re-driving the whole
   plan file — when running under the Hermes harness, read
   `sks-context` for the board primitives. The plan file stays
   the enumeration contract — the card references its plan row, never
   restates it. A child self-report is never proof — verify the target's
   live state before completing its card. No board in the harness: the plan
   file alone carries resumability, as before.

5. Mutate per target kind; never push to the default branch. Repo
   targets mutate in a throwaway clone:

   ```bash
   git init "$d" && cd "$d"
   git fetch origin "$branch"
   git checkout -B "$branch" "$head_sha"
   # add files, commit per sks-commit, then push the branch:
   git push origin "HEAD:refs/heads/$branch"
   ```

   Issue and PR targets bypass the clone: apply the mutation via `gh api`
   inside the same plan-file loop, then read each one back to confirm the
   write. Branches await user review; open a PR per repo
   (`sks-pr`) only on explicit go-ahead, from
   `--head <org>:<branch>`. Done when the plan file records the applied
   state per row.

6. Verify after the batch: re-query every target for the expected state
   and report N/M success plus the named failures — an empty target, a
   denied push, and a bad default branch name have different remediations,
   so track the reason per row. A push command's own success line proves
   nothing.

7. Landing is a separate consent from opening. Report the opened batch
   and stop; on the landing word, re-read every PR from GitHub before any
   write — a sibling session on the shared login may have merged most of
   the batch in the meantime, and a carried register is a claim the next
   read can falsify. Land the remainder per `sks-land` (approval pinned to
   the head, squash, verify from `main`), then prove the batch from
   `main`: the artifact changed on every target (`contents?ref=main`),
   every merge commit is contained in `main` (the
   `compare/<merge>...main` call reports `identical` or `ahead`), required
   trailers present by NAME, and the
   constant branch name deleted on every target.

8. Self-check before the live push. Run the mutation script with
   `DRY=1` against one target per SHAPE the census found (the shapes are
   the thing a uniform transform gets wrong — a compact one-line form, an
   expanded form, a single-line block each need their own locate branch),
   assert the dry run's exit and its `pushed=0`, and only then `DRY=0`. A
   dry run that reports `locate_failed` on every row is the guard working,
   not a bug to patch around: the locate is too weak, fix it before any
   push.

## Pitfalls

- **A batch script's cwd is a trap after cleanup.** A scratch clone deleted
  in a prior step leaves the terminal's persisted cwd pointing at a missing
  directory, and the next call dies with `exit 126` before running a line.
  Always pass `workdir=<live absolute path>` to the terminal call (or
  `cd` to one on the first line) for every batch invocation — the exit code
  reads like a permission error and is easy to misdiagnose.
- **A `grep -c` over a contents-API read needs a retry loop.** A single TLS
  handshake timeout yields an empty string, and `[ "$C" = "0" ]` passes an
  unreadable repo as converged — sweep with `for try in 1 2 3` and report
  `UNREADABLE` as its own failure class, never as a zero.
- **The probe's output format must match the query.** Emit plain paths
  (`--jq '.tree[].path'`), never the JSON-array form (`'[.tree[].path]'`):
  grepping quoted names against plain patterns (or the reverse) yields
  silently inverted yes/no columns. Verify the probe against one real clone
  before driving any mutation off it.
- **Check per-target applicability inside the batch loop**, not only in the
  probe: grep the target file for the topic first (skip already-converged
  targets) and confirm the feature the change describes actually exists (no
  `.envrc` means no direnv section). A uniform census column is not proof —
  one false-positive cell ships a false PR to every target that shares it.
- **`gh pr merge` reports failures that look like successes** (near-empty
  output). Verify every merge by re-querying `gh pr view <n> --json
  state,mergedAt`, and treat a ruleset rejection as a gate doing its job:
  read the ruleset JSON to a file and check for `require_last_push_approval`
  before guessing. Unasked-for bypass attempts stay forbidden — surface the
  gate, execute only on explicit go-ahead. Resolution recipe:
  `references/shikanime.md`.
- **Run bulk mutation scripts through `terminal`**, not a code-kernel loop
  over `gh api` — per-target subprocess batches blow the kernel timeout and
  lose all progress state, while a shell script resumable from the plan file
  survives.
- **The Contents API serves a stale cached blob for minutes after a merge.**
  Diff the clone against the fetched blob before pushing, and treat "no-op
  after transform" as a staleness signal rather than a success.
- **Re-running a partially completed bulk push:** fetch the existing branch,
  not the default branch, or the push rejects non-fast-forward ("fetch
  first") even though the first run's work is already fine on the remote.
- **`gh api --jq .name` on a missing path prints the 404 error JSON to
  stdout**, not stderr: a `[ -z "$low" ]` emptiness check inverts and reports
  every row as failed. Capture the expected exact name and compare
  (`[ "$low" = "expected" ]`), or pipe through `grep -qx <name>`.
- **Backporting a workflow-parse fix revives dead workflows.** CI then runs
  for the first time in weeks and fails on pre-existing drift. Classify
  branch-run reds against the default branch's run history before landing —
  recipe: `references/ruleset-bypass.md`.
- **Dependabot warnings on push** (vulnerability alerts) are noted in the
  report, not treated as push failures and not auto-fixed.
- **Operator-authorized ruleset bypass:** `bypass_mode_actors` PUTs are
  silently dropped on repo rulesets — snapshot, open the gates, merge
  `--squash --admin`, restore, re-read. Full recipe:
  `references/ruleset-bypass.md`.
- **`gh api --input -` is mandatory for stdin bodies.** Newer `gh api` ignores
  a piped body without it: every POST in a delete+recreate loop lands as
  `422 data cannot be null` while every DELETE succeeds — half the mutation
  applied, silently. Test the body path on one target before the batch runs.
- **`RepositoryRole` `actor_id` values are undocumented and non-sequential:**
  maintain=2, write=4, admin=5 (github/rest-api-description#4406, #7111).
  A ruleset granting `RepositoryRole:2` bypasses for maintainers, not admins —
  read the numeric id, never assume ordering.

## Verification

```bash
# census agrees with a real clone
gh api "repos/$org/$repo/git/trees/$ref" --jq '.tree[].path'

# N/M success per row of the batch plan
while IFS=$'\t' read -r org repo branch; do
  printf '%s/%s %s\n' "$org" "$repo" \
    "$(gh api "repos/$org/$repo/branches/$branch" --jq .name 2>/dev/null)"
done < plan.tsv

# every merge, from GitHub — never from the merge command's output
gh pr view <n> -R <org>/<repo> --json state,mergedAt --jq '.state, .mergedAt'
```

Done when every plan row reports its expected state and each failure is
named with its reason.

## See also

- `sks-context` — environment and harness facts, tool choice; read it
  first. When running under the Hermes harness, read `sks-context`
  `references/hermes.md` for the harness primitives (execution ledger,
  board/kanban, delegation, CLI).
- `sks-dev` — the one-repo loop this scales out.
- `sks-delegate` — isolation workspace for the change itself.
- `sks-commit` — commit envelope the batch commits must carry.
- `sks-pr`, `sks-issue` — per-repo PR and issue sides.
- `sks-gist` — host a shared helper script at a stable URL when the batch
  spans repos or sessions.
- `sks-tldr` — the N/M batch report block that closes the run.
- Org specifics (orgs, checkout paths, commit envelope, ruleset gate):
  `references/shikanime.md`.
