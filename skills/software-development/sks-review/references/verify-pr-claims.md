# Verify the PR Body's Repo-State Claims

Every claim in the body about the repo OUTSIDE the diff ("X no longer
holds a copy", "callers migrated", "no stale references") is unverified
until checked against the base tree — an additive diff cannot have deleted
anything. Fetch `git/trees/main?recursive=1` and grep it, then read the
claimed source file. A false verification line goes in the review body as
a correction item, not as a code finding. The same applies to a claim that
CI gates cover the change: check the workflow files on main actually run
the package's check/lint/test.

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
