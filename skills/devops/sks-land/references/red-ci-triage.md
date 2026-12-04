# Red CI triage at merge time

Decision ladder for "CI is red at merge time — did the PR cause it?".

## Casing traps

**`statusCheckRollup` conclusions are lowercase** (`"success"`/`"failure"`, or
`null` while pending) — a jq red-filter comparing against `"SUCCESS"` matches
every passing check and reports a green run as red. Never believe a red list
built that way: cross-check the run itself (`gh run view <run-id> --json jobs`,
same lowercase casing) before reporting failures or holding a landing.

## Discriminator ladder

1. **Log-vs-diff path cross-reference** (cheap first pass): `gh run view <run>
   --log-failed | grep -f <(gh pr view <M> -R <org>/<repo> --json files -q
   '.files[].path')`. Zero overlap between failing paths and changed paths means
   repo-level lint/tooling debt the PR cannot have caused: report it as a
   separate cleanup item, don't block the landing or chase it inside the PR.
   Overlap (or a non-path-based failure) escalates to step 2.
2. **Reproduce on `main`** (`gh run list --branch main` + the same job log). If
   main fails identically, the red is repo-level breakage the PR does not
   introduce: say so in the merge body, cite the tracking issue, and let the
   operator authorize the landing — never self-authorize a merge on red. A PR
   that is itself the fix for the red still needs that explicit call.
3. **Determinism check**: red that reproduces identically across several runs on
   the same head is deterministic — no retry clears it, so don't burn a re-watch
   cycle on it. Pull the failing job's actual error (`gh run view <run> --log`,
   filter to `error:`-style lines) and check whether the PR body or a linked
   tracking issue already acknowledges it; a tracking issue whose acceptance
   boxes are still unchecked is evidence the red survives the merge. Present the
   operator the binary — hold until green vs explicitly waive with `--admin` —
   with the failure evidence, and report the gate-by-gate status of everything
   that did pass so the call is cheap to make.
4. **Failing job with no logs** (`gh run view --log-failed` → "log not found")
   never got a runner: read `gh api repos/<org>/<repo>/actions/jobs/<job-id>`
   and look for `runner_name: null`, empty `steps`, and a sub-10s runtime — that
   signature is workflow-level breakage (bad job definition or reusable-workflow
   resolution), not code the PR touched. Establish pre-existence from history:
   `gh run list -R <org>/<repo> --workflow <name> --branch main --limit 5` —
   identical failures on pushes predating the merge are repo-level breakage to
   file as its own defect, never a landing blocker and never a
   merged-but-not-shipped claim against this PR. Resolve the run on the merge
   commit with `gh run list -R <org>/<repo> --commit <merge-sha>`.

## Known recurring classes

- **nixpkgs-age calendar red** (nix repos): a flake-lock age checker inside
  `checks.<arch>.pre-commit` fails with "The nixpkgs input is N days old" once
  the lock crosses its max age — every open PR and main go red at once with zero
  overlap with any PR's diff. That is calendar drift, not a defect: nobody can
  make the PR green, so do not hold the landing for it. An operator land
  instruction citing the human's approval is the waiver; state the drift in the
  report and flag a nixpkgs bump PR as the follow-up that restores green.
