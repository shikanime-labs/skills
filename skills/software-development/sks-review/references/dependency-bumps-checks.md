# Check Signals on a Bump PR

Read from `references/dependency-bumps.md` at step 4. Step numbers are the ones
of that file.

**4 — Cheap correctness signals.** `gh pr checks <N>` green proves the lock
resolves/builds. Lock security scan: added lines must carry integrity hashes;
grep added lines for unexpected registries, `git+`, `file:` URLs.

A red check only blocks if it gates: before flagging, check whether the same
check also failed on a recently merged PR of the same kind, `gh pr checks
<merged-pr>` on the previous lock-maintenance PR, — a status that stays red
across merged PRs is a non-required legacy status, e.g. `renovate/artifacts`,
environmental noise, not a gate.

The same comparison settles a SKIPPED build matrix: if the build checks skip on
every PR including merged ones, the matrix generator finds no flake checks to
build, no CI job validates the lock at all — the greens prove nothing. Say so in
the review body as `learning` so skipped checks are not read as endorsement, and
the local re-resolve (2b, `references/dependency-bumps-nix.md`) becomes the only
real validation.

A failing `renovate/artifacts` whose detail reads "Post-upgrade command 'X' has
not been added to the allowed list in allowedCommands" is a renovate-config bug,
not a broken lock: fetch the config at head and decode from a file, see the
contents-API pitfall in `references/dependency-bumps.md`:

```bash
gh api "repos/<org>/<repo>/contents/.github/renovate.json?ref=<head-sha>" \
  --jq .content > cfg.b64
tr -d '\n\r ' < cfg.b64 | base64 -d
```

The usual shape: `postUpgradeTasks.commands` is set without a matching
`allowedCommands`, so Renovate refuses to run the tasks and artifacts will fail
on EVERY future maintenance PR. Which fix applies depends on which Renovate runs
the repo: a SELF-HOSTED Renovate honors a per-repo `allowedCommands` — extend it
with the refused commands. The HOSTED (Mend) app treats `allowedCommands` as a
global-only option — a per-repo allowlist is ignored, the task is blocked no
matter what the repo config says, and the only fix is to REMOVE the whole
`postUpgradeTasks` block (formatting stays gated by the repo's CI checks);
extending the allowlist changes nothing. The non-schema `postUpgradeTasks` form
(bare `commands`, no `allowedCommands`) is equally inert on the hosted app.
Confirm which app runs before recommending the fix. When the PR body's rationale
quotes a config shape the repo never had, correct the rationale in the review
body even while approving — the verdict stands on the proof, not the body's
history claims. Before calling the ⚠️ banner "expected noise", check WHAT was
refused: if the refused commands are the dependency-sync commands themselves,
`go mod tidy && go mod vendor` in a vendored repo, the banner is the proof the
sync never ran and the committed lock is BROKEN, see 2d's inconsistent-vendoring
shape (`references/dependency-bumps-go.md`), — the verdict is REQUEST_CHANGES
with the sync fix, not an approve that waves the banner off. Only when the lock
is independently proven in sync is the banner harmless config noise until the
config is fixed. `renovate/artifacts` is a commit STATUS, not a check-run:
`commits/<sha>/check-runs` will not list it, and `gh pr checks` on an already-
MERGED PR may not list it either — when comparing the status across merged PRs,
the pre-existence test, read it per head sha via `commits/<sha>/status`, not
`gh pr checks`. Identify which checks are actually required before judging
green:

```bash
gh api repos/<org>/<repo>/branches/<base>/protection/required_status_checks
```

A 404 means the branch carries no protection at all — nothing gates the merge
and every red check is advisory.

The strongest proof a red check is pre-existing: reproduce it on main. `gh run
list -R <org>/<repo> --branch main --limit 5 --json
databaseId,conclusion,headSha` to find a failed run on main's current sha, then
`gh run view <run-id> -R <org>/<repo> --log-failed | grep '<exact error line
from the PR run>'` — the identical line on main proves the PR did not cause it;
report `learning`, name the follow-up, do not block. When main's failing run
exposes NO jobs, `actions/runs/<id>/jobs` returns empty, `gh run view` says
"workflow file issue", main is broken at workflow-parse level — that still
settles pre-existence, but say so precisely instead of claiming an identical
step failure. Also locate WHERE the red job dies relative to the changed step:
if the job fails at an earlier step, grep `--log-failed` for the failing step's
`##[error]` and its `end-action` id, the changed action never executed, so CI
neither validates nor is broken by the bump — record that as `learning`, "the
red check is not this PR; the new pin is also unverified by CI", rather than
leaving the reader to guess which way the red cuts. `--log-failed` dumps huge
logs where every line is `job<TAB>UNKNOWN STEP<TAB>timestamp …` — grep for the
exact error substring, never tail, and never `grep -v 'UNKNOWN STEP'` to cut the
noise: the literal column is on EVERY line, so the filter drops the whole log to
empty. Strip the prefix instead, `sed 's/^.*UNKNOWN STEP\t//'`, or grep the
error substring directly. When a toolchain gap makes CI red on every PR, nothing
can validate any bump, the verdict is COMMENT, not APPROVE — unless you ran the
local build/vet/test/ vendor-sync proof from 2d on the head yourself: that local
proof IS the validation, and then a red that reproduces on main is pre-existing
noise and APPROVE is correct, with the local proof, sum.golang.org match,
build/vet/test pass, `go mod vendor` byte-identical, named in the body so the
approve does not read as ignoring CI. The strongest signal is main itself:
`gh run list --repo <org>/<repo> --branch main --limit 5` plus
`gh run view <main-run> --log-failed` — if the identical failure line, same
task, same exit,
reproduces on main, the red is pre-existing breakage, not this bump; say so
explicitly in the review body so an approve doesn't read as ignoring CI. The
same comparison verdicts the flip direction: the identical check green on main's
current head and red on the PR head proves the PR caused the break — `blocking`,
do not merge until green. Before ruling the flip direction blocking, first
exclude a stale head: if `compare/main...<head>` shows the head behind/diverged
AND the red log's error is in infrastructure the diff never touches, e.g. `go:
download go1.27.3 ... proxy.golang.org ... connection refused` — a nix sandboxed
check cannot network-download a toolchain newer than the head's pinned nixpkgs
ships, and main's own history shows the same red before a recent infra fix
landed there, the red is a stale-base artifact, not the bump — recommend ticking
rebase/retry in the verdict body instead of blocking. The event is still
COMMENT, not APPROVE, while the gate matrix is red: name the local build/sum
verification as the reason the bump itself is clean, so the approve can follow
the rebase instead of the review. When `gh pr checks` flakes, read the matrix
from the API instead: `gh api repos/<org>/<repo>/commits/<head-sha>/check-runs?per_page=100
--jq '.check_runs[] | "\(.name): \(.status) \(.conclusion //
"pending")"'` — run it on main's head sha too for the comparison.

When the red workflow never runs on main, pull_request-only trigger: `gh run
list --branch main` returns only other workflows, main-reproduction is
impossible — cross-PR compare instead: read the same check on the head shas of
sibling open PRs and a recently merged PR, `gh api
"repos/<org>/<repo>/commits/<other-pr-head-sha>/check-runs?per_page=100"`
`--jq '.check_runs[] | select(.name == "<red check>")
| .conclusion'`. A red that also
fails on merged PRs is pre-existing environmental noise — name the emitter's
error and its tracked follow-up in the verdict body. A red that fails on your
branch and current open siblings but passed on a recently merged PR means the
branch predates a merged fix — recommend rebase/retry, do not block. To read one
failing job's log instead of the whole-run dump, use `gh run view --job <job-id>
--log-failed`, job ids come from the check URL or `actions/runs/<id>/jobs`.
