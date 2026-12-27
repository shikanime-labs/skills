# Dependency & Lockfile Bump Review

Load alongside `references/pr.md` for PRs whose diff is dominated by a lockfile,
`pnpm-lock.yaml`, `package-lock.json`, `Cargo.lock`, `uv.lock`, `flake.lock`,
`.terraform.lock.hcl`, a vendored dependency tree, Go `vendor/`, or a GitHub
Actions pin, `uses: owner/repo@<sha> # tag`: the lock is evidence to verify
against, not prose to read line-by-line.

## Procedure

**0 — Staleness check before touching anything.** The already-merged gate and
the same-head gate are owned by `references/re-review-head-movement.md` — run
them before any review work. Bump-specific deltas on top:

- A DISMISSED review does NOT count as coverage — pushes auto-dismiss prior
  reviews, so a dismissed review on a stale head neither blocks nor replaces a
  fresh full pass at the current head.
- On a genuine re-review at a moved head, re-verify every prior finding before
  restating it — a follow-up commit on the branch, e.g. a hand-written
  `chore(vendor): sync` landing on top of renovate's commit, may already have
  fixed the blocking finding. Write the body as re-verified / fixed / still
  standing / new, never restating the earlier pass's findings.
- On a report-only pass for an OPEN PR whose head has not moved, re-verify each
  prior finding against live state instead of restating it: the red-on-PR vs
  green-on-main comparison must use main's CURRENT head sha, `gh api
  repos/<org>/<repo>/commits/main --jq .sha` then `commits/<sha>/check-runs` —
  the sha quoted in the stale review may be several merges behind; a config-
  level finding, e.g. missing `allowedCommands`, must be re-read from main at
  head, not trusted from the prior review; and re-run the byte-for-byte lock
  compare from 2c, since main may have absorbed the bump set in the meantime.
  Report which findings still hold, which main already fixed, and how far behind
  main the head is, `compare/main...<head>`.

**1 — Split the diff.** Scope = manifest changes, reviewable, vs lockfile blob,
evidence only:

```bash
gh pr diff "<N>" -R "<org>/<repo>" > full.diff
# swap the regex for the repo's blob: pnpm-lock\.yaml, Cargo\.lock, vendor\/, ...
awk '/^diff --git/{keep = ($0 !~ /pnpm-lock\.yaml/)}
     {if (keep) print}' full.diff > manifests.diff
```

**2 — Verify the body's claims against the merged lock.** Never trust "this
fixes CVE X" — check what the lock actually resolves:

```bash
SHA=$(gh api repos/<org>/<repo>/pulls/<N> --jq .head.sha)
curl -sL raw.githubusercontent.com/<org>/<repo>/$SHA/pnpm-lock.yaml -o lock-new.yaml
curl -sL raw.githubusercontent.com/<org>/<repo>/main/pnpm-lock.yaml -o lock-old.yaml
grep -oE "^  <pkg>@[^:]*:" lock-new.yaml | sort -u   # every resolved copy
```

A bump only fixes an alert if EVERY resolved copy of the package in the new lock
clears the advisory's `first_patched_version` — including copies the PR never
mentions, optional deps, transitive pins. Grep the whole tree for the package,
not just the touched lines.

Check the reverse direction too: every package the body *names* as pinned must
actually appear in the overrides/catalog diff — a body listing an override key
that isn't in the block is a body bug to flag, not a missing pin. When an
advisory's `first_patched_version` is empty, no bump can close the alert, npm
latest still equals the vulnerable version, — flag the body claim, don't ask for
a pin. Copies still resolving vulnerable may be dev-tree-only, dev-server /
wrangler-style tooling pulls them; confirm with `pnpm audit --prod` before
flagging, or state the prod/dev uncertainty in the finding instead of asserting.

Advisory ground truth:

```bash
# open alerts + vulnerable ranges (severity strings are LOWERCASE here)
# the endpoint rejects ?page= — always use --paginate for >100 alerts
gh api "repos/<org>/<repo>/dependabot/alerts?state=open&per_page=100" \
  --paginate --jq '
.[].security_vulnerability
| [.package.name, .vulnerable_version_range,
   (.first_patched_version // "none"), .severity] | join(" | ")'
# range + first patched
gh api repos/advisories/GHSA-xxxx-xxxx-xxxx --jq '.vulnerabilities[]'
```

**2b, 2d-2g — Verify the lock per ecosystem.** Read the file that matches the
lock in the diff, and run its checks before going on:

| Lock in the diff | File |
| --- | --- |
| `flake.lock`, Nix pins (2b) | `references/dependency-bumps-nix.md` |
| `go.mod`, `go.sum`, `vendor/` (2d, 2e) | `references/dependency-bumps-go.md` |
| Actions pin, `uses: owner/repo@<sha>` (2f) | `references/dependency-bumps-actions.md` |
| `.terraform.lock.hcl` (2g) | `references/dependency-bumps-terraform.md` |

**2c — Already-applied no-op check.** A lockFileMaintenance PR is recreated on a
schedule and can go stale: its visible diff is against a stale merge-base, so a
previously merged maintenance PR may have already applied the entire bump set.
Before reviewing bump content, compare the head lock against main's lock byte-
for-byte:

```bash
SHA=$(gh pr view <N> -R <org>/<repo> --json headRefOid --jq .headRefOid)
curl -sL raw.githubusercontent.com/<org>/<repo>/$SHA/<lock> -o head.lock
curl -sL raw.githubusercontent.com/<org>/<repo>/main/<lock> -o main.lock
cmp head.lock main.lock && echo "content no-op"
gh api repos/<org>/<repo>/compare/main...$SHA --jq '{status, behind_by}'
```

Before trusting `cmp`, verify BOTH fetched locks are non-empty, `[ -s head.lock
] && [ -s main.lock ]`: two failed fetches are both 0 bytes and `cmp` reports
them byte-identical — a false no-op. A flaky `gh api ... --jq .content > file`
that writes an empty file while the retry loop keeps going is exactly this
shape; gate every fetch on file size, and cite the compared byte count in the
no-op verdict.

Byte-identical, with compare showing diverged/behind, means the PR is a content
no-op: find which merged commit already applied it, `gh api
"repos/<org>/<repo>/commits?path=<lock>&per_page=5"`, report `important`, and
recommend closing as already-applied instead of reviewing the stale diff as if
it were fresh. A faster proof of the same fact: a head sha equal to a merged
PR's `headRefOid`, `gh pr list --state merged --search "<title>" --json
number,headRefOid`, is the very commit that already landed — the cmp is then
redundant confirmation. When the PR body declares itself immortal, "recreated if
closed unmerged", do NOT recommend a plain close — it will be recreated on the
next schedule; recommend ticking the rebase/retry checkbox so Renovate rebases
onto main, finds an empty diff, and closes the PR itself. Do NOT treat a failing
`renovate/artifacts` "Artifact file update failure" status or a BLOCKED merge
state as evidence of no-op: artifacts can fail as a standing per-repo state on
every maintenance PR, including merged ones — see step 4 for the
`allowedCommands` root cause, and BLOCKED usually just means branch protection
is waiting on a review approval. Only the byte-for-byte lock comparison decides.
Do NOT wait for a red or BLOCKED state to suspect a no-op: a content no-op can
stay MERGEABLE with an all-green check matrix, because the head lock is main's
lock, so green checks there validate main's existing lock, not any bump — say so
in the review body so the greens are not read as endorsement of the stale diff.

**3 — Hunt silent regressions in the lock config sections.** Diff the lock's
`overrides:`/catalog blocks old vs new — a rewrite can drop entries:

- pnpm: `pnpm.overrides` in `package.json` SHADOWS the `overrides:` block in
  `pnpm-workspace.yaml` — adding the former silently drops the latter and
  unrelated packages fall back into vulnerable ranges. The lock's `overrides:`
  section proves which source won. One override source of truth.
- Governance loss: apps hard-pinning a version instead of `catalog:` defeats
  central pinning; if the catalog's caret range already floats to the patched
  version, bumping the catalog is the whole fix.
- Override ranges stopping below the patched floor, e.g. `pkg@<0.35` when the
  fix is 0.35.5, leave in-range copies unpatched — widen the range.
- Cross-major overrides, forcing a dependency two majors past what its parent
  declares, are legitimate CVE closes when the parent only touches a narrow API
  surface — verify the parent's declared range at `curl -s
  https://registry.npmjs.org/<pkg>` and report as `learning`, with a suggestion
  to comment the CVE name beside the override so future readers see why the skew
  exists.

**4 — Check signals.** Read `references/dependency-bumps-checks.md` to weigh the
checks: whether a red one gates, whether it already fails on main, and what a
skipped matrix or a red `renovate/artifacts` means.

**5 — Post** per `references/posting.md` doctrine. Prefer one JSON payload via
`gh api --input`, handles quoted/multi-paragraph bodies and pins `commit_id` to
the head sha:

```bash
gh api -X POST "repos/<org>/<repo>/pulls/$PR/reviews" --input review.json \
  --jq '{id, state, user: .user.login}'
```

Re-check `gh pr view <N> --json headRefOid` immediately before posting: a
synchronize event mid-review moves files, e.g. overrides migrating between
manifests, and every anchor from the old head fails with 422 "Path could not be
resolved" — re-fetch the diff and re-anchor, don't just retry. Before anchoring
an inline comment on an added line, derive the new-side line number from the
hunk header and confirm it by fetching the file at the head sha and `grep
-n`-ing the exact added text — hunk arithmetic miscounts context lines and
silently lands the comment on the wrong line. After posting, confirm every
comment landed via `gh api pulls/<N>/comments?per_page=100` filtered by
`pull_request_review_id`, default page size hides some. A review with NO inline
comments, body-only, e.g. a no-op verdict, appears nowhere in that endpoint —
verify it via `gh api pulls/<N>/reviews?per_page=100` filtered by the review id
the POST returned, checking `state` and `submitted_at`. A POST whose response
dies in a connection-flake window proves nothing either way — read back and
retry on evidence only, per the never-blind-retry rule in `references/posting.md`.

## Pitfalls

- Not every nixpkgs package lives under `pkgs/by-name` — older packages sit at
  legacy layout paths, e.g. `pkgs/development/tools/misc/<pkg>/default.nix`; a
  404 on the by-name path is absence-of-path, not absence-of-package. Try by-
  name first, then the legacy layout. Never enumerate nixpkgs paths from a
  recursive `git/trees/<rev>?recursive=1` fetch to prove a path absent — the
  response is truncated on nixpkgs and silently omits paths, it also matches
  same-prefix packages like auto-patchelf; read the full path, not the first
  hit.
- Unattended webhook sessions block `python3 -c`/`-e` and heredoc `python3 -
  <<EOF` as script execution, and can reject large for-loop one-liners as
  unparseable payloads; parse JSON with `gh api --jq`, standalone `jq` may be
  absent, and for anything needing a loop, write a scratch `.sh` or `.py` with
  write_file and run it via `bash <path>` / `python3 <path>`. The block rejects
  the WHOLE compound command, so `curl`s chained before the blocked script never
  ran — re-fetch their outputs before re-running the script.
- Never interpolate shell variables into a `gh api --jq` expression, e.g. `--jq
  "'$var' + ..."` inside a shell for-loop, — the expansion can yield an
  unparseable jq expression and every iteration dies with `failed to parse jq
  expression`; keep `--jq` static and label output post-hoc (`| sed "s|^|tag:
  |"`),
  or move the whole loop into a scratch `.sh`.
- Formatting churn, reordered catalog blocks, alphabetized entries, inside a
  security PR is diff noise — `nit` it into a separate commit, don't let it bury
  the security diff.
- An out-of-scope major-version CVE, needs a migration, not a bump, is
  legitimately excludable when the body declares it with a follow-up — praise
  the honest scoping, don't force the bump.
- Unattended webhook sessions block recursive delete, `rm -rf`, outright, and
  the block kills the whole compound command — so `rm -rf <dir> && git clone`
  never clones. Clone into a fresh unique directory name instead of cleaning up
  a stale one.
- In `--jq` over `pulls/<N>/reviews`, `.id` is an INTEGER — string-concatenating
  it, `.id + " | "`, fails with "cannot add"; use `[.id, ...] | @tsv` for read-
  backs.
- `gh pr diff --name-only` 406s, `too_large`, on vendored repos — the PR files
  API, `pulls/<N>/files?per_page=100`, still lists names fine; grep it for
  `^vendor/` to test whether a Go bump carried its vendor sync.
- `gh pr checks` green on main + red on PR head for `nix / Checks` with `go:
  inconsistent vendoring` in the `--log-failed` dump = the bump dropped the
  vendor tree; the fix is `go mod vendor` in the PR, and the root cause is
  usually `postUpgradeTasks` lacking `allowedCommands` in renovate.json, the
  artifacts status then fails on EVERY gomod PR — flag it once as important.
- `gh pr checks` rejects `--jq` without `--json` — pipe its plain table through
  the terminal as-is, or switch to `gh run list --json` for programmatic
  filtering.
- In `gh --jq`, `+` is arithmetic, not string interpolation: concatenating a
  numeric field, `databaseId`, `number`, with a string dies with `cannot add:
  number and string`. Emit rows as `[.databaseId, (.headSha[0:8]),
  .workflowName]
  | @tsv` or cast with `tostring`.
- Never judge a build/test by `$?` after piping its output through `tail`/
  `head`/`grep` — `$?` is the pager's exit code, not the compiler's, so a
  failing build prints `EXIT=0`. Redirect to a file and check the exit there,
  `go test ./... > out.log 2>&1; echo $?`, then grep the file for the log. When
  tailing several log files use `tail -n 5` — the bare `-5` shorthand dies with
  `option used in invalid context` on busybox tail given more than one file,
  silently discarding the build output you were reading.
- `gh` can exit 0 with EMPTY stdout during connection-flake windows, observed
  with `gh pr diff` printing nothing while the API was flaking, — a retry loop
  gated on exit code silently accepts the empty result as success. Gate every
  retry on non-empty output AND on the absence of the flake signature,
  `out=$(cmd 2>&1) && [ -n "$out" ] && ! echo "$out" | grep -q "error
  connecting"`, — `gh pr view`/`gh api` intermittently print `error connecting
  to api.github.com` while the very next call succeeds, and treat empty as a
  failed attempt. When the retried value feeds an EXACT equality check, a sha
  compared against the expected head, capture with `2>/dev/null` and validate
  the value's SHAPE, `[ ${#sha} -eq 40 ]`, instead of grepping for the flake
  text: with `2>&1` the error message stays in the variable after the loop
  exhausts its retries, and the equality check then misreads the flake text as
  "the head moved" and aborts a post that was perfectly valid. When
  `raw.githubusercontent.com` fails DNS but `api.github.com` still routes, read
  file contents via the contents API instead: `gh api
  "repos/<org>/<repo>/contents/<path>?ref=<sha>" --jq .content > file.b64` then
  `tr -d '\n\r ' < file.b64 | base64 -d` — the base64 carries embedded newlines,
  and carriage returns on some shells, and bare `base64 -d` dies with `invalid
  input`; strip ALL whitespace, and decode from a FILE, never through a shell
  variable or a helper that re-echoes the payload, command substitution mangles
  the control characters and the decode fails even after `tr`. In Python the
  same shape: `b64decode(''.join(out.split()))`, and gate the decode on gh's
  stderr being empty — a 404 error body base64-decodes to garbage that reads
  like file content.
- Renovate silently re-pushes its own PRs: the digest in the PR title may no
  longer match what the head pins. Before closing a digest PR citing a broken
  rev, re-read the rev the PR actually pins NOW, `pulls/<N>/files` patches, grep
  for the 40-char rev, and re-run the broken-marker check on it — a rev the bot
  swapped in after your review needs its own `ignoreVersions` entry or the bot
  re-proposes it the next day.
- A merge or close call that dies with a gateway error, 502/504 from the front
  proxy, proves nothing — the mutation usually landed anyway. Read back
  `pulls/<N> --json state,mergeCommit` before any retry; same read-before-retry
  rule as review POSTs.
