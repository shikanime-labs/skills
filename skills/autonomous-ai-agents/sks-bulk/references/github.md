# GitHub Batch Commands

Read when a batch step names a GitHub read or write — target enumeration,
per-target probes, canonical-content reads, issue and PR mutations, merge
proofs and the verification reads live here; not needed at default skill
load. The body references each one by step.

- [Enumerate targets in the query](#enumerate-targets-in-the-query-step-1)
- [Probe each target from ground truth](#probe-each-target-from-ground-truth-step-2)
- [Source canonical content](#source-canonical-content-step-3)
- [Plan lines for mutations](#plan-lines-for-mutations-step-4)
- [Mutate issues and PRs, open the PRs](#mutate-issues-and-prs-open-the-prs-step-6)
- [Prove the landed batch from main](#prove-the-landed-batch-from-main-step-8)
- [Verify merges](#verify-merges)
- [Probe output format](#probe-output-format)
- [Read errors, stale blobs, bot noise](#read-errors-stale-blobs-bot-noise)
- [Verification](#verification)

## Enumerate targets in the query (step 1)

Filter in the query itself, never afterwards. Includes, among the target
examples, issue enumeration via `gh issue list`; any other target kind
emits one row per target into the plan file.

```bash
# repos in an org
gh repo list <org> --limit 200 --json name,isArchived,defaultBranchRef
# issues matching a filter
gh issue list -R <org>/<repo> --search "<query>" --json number,title
# PRs matching a filter
gh pr list -R <org>/<repo> --json number,headRefName
# any other target kind: emit one row per target into the plan file
```

## Probe each target from ground truth (step 2)

The community-profile endpoint serves a stale cache, reporting files that
exist as missing and health percentages that contradict the tree. Probe the
contents listing instead; done when the probe agrees with one real clone.

```bash
gh api repos/<org>/<repo>/contents --jq '.[].name'
```

## Source canonical content (step 3)

```bash
gh api repos/<org>/<repo>/contents/<file> --jq .content | base64 -d
```

## Plan lines for mutations (step 4)

`gh issue/pr edit --milestone` takes the milestone TITLE, not its number — a
numeric column fails "'37' not found" minutes into a batch. Full-command
plan lines beat argument-list columns: `$args` word-splitting shatters
`--add-label "technical debt"` into two garbage args.

## Mutate issues and PRs, open the PRs (step 6)

Issue and PR targets bypass the clone: they are applied via `gh api` inside
the same plan-file loop, then each is read back to confirm the write. One
PR per repo (`sks-pr`) opens from `--head <org>:<branch>` only on explicit
go-ahead.

## Prove the landed batch from main (step 8)

The artifact changed on every target (`contents?ref=main`); every merge
commit is contained in `main` (the `compare/<merge>...main` call reports
`identical` or `ahead`); required trailers present by NAME; the constant
branch name deleted on every target.

## Verify merges

Verifying merges with `gh pr view` rather than the merge command output —
`gh pr merge` reports failures that look like successes (near-empty
output). A ruleset rejection is the gate doing its job: read it per
`references/ruleset-bypass.md` before guessing.

```bash
gh pr view <n> --json state,mergedAt
```

## Probe output format

The probe's output format must match the query. Emit plain paths
(`--jq '.tree[].path'`), never the JSON-array form (`'[.tree[].path]'`):
grepping quoted names against plain patterns (or the reverse) yields
silently inverted yes/no columns. Verify the probe against one real clone
before driving any mutation off it.

## Read errors, stale blobs, bot noise

- `gh api --jq .name` on a missing path prints the 404 error JSON to
  stdout, not stderr, so a `[ -z "$low" ]` emptiness check inverts and
  reports every row as failed. Capture the expected exact name and compare
  (`[ "$low" = "expected" ]`), or pipe through `grep -qx <name>`.
- `gh api --input -` is mandatory for stdin bodies. Newer `gh api` ignores
  a piped body without it: every POST in a delete+recreate loop lands as
  `422 data cannot be null` while every DELETE succeeds — half the
  mutation applied, silently. Test the body path on one target before the
  batch runs.
- The Contents API serves a stale cached blob for minutes after a merge.
  Diff the clone against the fetched blob before pushing, and treat "no-op
  after transform" as a staleness signal rather than a success.
- A `grep -c` over a contents-API read needs a retry loop: a single TLS
  handshake timeout yields an empty string.
- Dependabot warnings on push (vulnerability alerts) are noted in the
  report, not treated as push failures and not auto-fixed.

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
