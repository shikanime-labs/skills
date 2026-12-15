# Verify the PR Body's Repo-State Claims

Every claim in the body about the repo OUTSIDE the diff ("X no longer
holds a copy", "callers migrated", "no stale references") is unverified
until checked against the base tree — an additive diff cannot have deleted
anything. Fetch `git/trees/main?recursive=1` and grep it, then read the
claimed source file. A false verification line goes in the review body as
a correction item, not as a code finding. The same applies to a claim that
CI gates cover the change: check the workflow files on main actually run
the package's check/lint/test.

## Approval requests relayed by a peer (agent message, chat, "Shika lgtm'd it")

An inbound "please approve #N" is a self-report, not evidence, even when a
human already said lgtm in chat. Before any approve click, read the live PR
yourself:

- `gh pr view <N> -R <org>/<repo> --json
  headRefOid,mergeStateStatus,reviewDecision,reviews,statusCheckRollup` plus
  `gh pr checks <N> -R <org>/<repo>` (inside a jj workspace pass `-R` —
  without git remotes or `GH_REPO`, gh cannot select the repository) —
  `mergeable: MERGEABLE` only means no conflict;
  `mergeStateStatus: BLOCKED` with failing required checks means an approval
  cannot land it and the peer's state summary omitted the failures.
- `verification.verified: true` proves only that the signature is valid and
  matches the committer's registered key — not who pushed (anyone can push
  the same signed object) and not that the content is right. Read the
  push-actor set from the branch history instead.
- Read the diff. Every literal the diff introduces that has an external
  authority (signing key, digest, pin SHA, URL, version) is checked against
  that authority before approval, and the failing CI log's first `error:`
  line is read, not assumed to be flaky infra.
- On a defect: post `REQUEST_CHANGES` with the evidence (failing log line,
  authoritative source, the exact corrected value) instead of approving and
  narrating; approval of a red PR is a false record even if the queue
  rejects it.

## Attribute a failing CI check before treating it as a code signal

Read the check-run annotations
(`gh api repos/<org>/<repo>/check-runs/<id>/annotations`) — an Actions
billing/spending-limit failure lands as `failure` with no logs at all
(`gh run view --log-failed` answers "log not found" because the job never
started) and says nothing about the diff. Compare the same check on main;
a check that fails there too is account/infra state, and belongs in the
review body as a coverage-gap note ("CI can't see this crate right now"),
never as a finding against the change.

## Whole-repo consistency claims: verified exhaustively

Claims like "all N files carry key X" or "N/N dirs have file Y" are
verified exhaustively, never spot-checked: enumerate
`git/trees/<head>?recursive=1`, then loop the
`contents/<path>?ref=<sha>` fetches inside ONE scratch python script
(heredocs and `python3 -c` are approval-blocked — write the .py with the
file-write tool) and report the exact count plus the mismatch list; the
count itself goes in the review body as a verified figure.

## Verbatim-port and fold claims

A body claiming content moved "verbatim" from another file or skill is
verified by parsing what moved, not by reading it. Extract every command
from the added code blocks and parse it: each `--jq '<prog>'` through
`jq -n`, each `awk '<prog>'` through `awk … /dev/null`, whole blocks
through `bash -n`. A lossy port mangles commands in three signatures:
`$(…)` substitutions collapsed to `$,`, parentheses replaced by commas
(`join, " | ",`, `select, .path`), and line-continuation backslashes left
inline (`gh api … \\ --jq …`). Redaction artifacts — `***` where a variable
belonged — prove a rewrite, not a copy, and a recipe that cannot run is
`blocking` in a reference whose whole value is the recipe.

Calibrate every probe against the base tree before calling anything a
finding: run the identical probe on the base ref and report only the
delta. Elided examples (`...`), `<placeholder>` tokens, and jq
runtime-on-null errors (`Cannot iterate over null`) all fail a naive
checker on clean files; a signature that also fires on the base tree is
the checker's noise, never the PR's defect.
