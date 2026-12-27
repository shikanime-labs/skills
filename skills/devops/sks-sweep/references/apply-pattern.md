# Apply Pattern

How a destructive sweep applies its findings: in two passes, with a
state ledger, never trusting yesterday's roster.

## Two passes

- **Run N — classify.** Full discovery pass; write every candidate
  action to a state file (`subject<TAB>action<TAB>reason`), report the
  batch as a dry-run, apply nothing.
- **Run N+1 — re-validate, then apply.** Each pending line must
  re-qualify against live state (still merged? still past its age
  floor? not protected?) before acting. The world moved between runs;
  the dry-run is evidence, not authorization.
- **Put the guard in the APPLY script, not the dry-run pass.** The
  apply script re-verifies every DELETE row at apply time regardless of
  the dry-run verdict: fresh `git status`, a fresh survival check
  (`git log <trunk>..<branch>` must read empty, so no unique commits
  strand), skip-and-report anything that fails. When the survival check
  finds stranded unique commits after a delete, recreate the branch at
  the stranded sha immediately — a guard that lives only in the classify
  pass protects nothing, because the verdict can go stale before the
  apply runs.

## Subtract your own deletions

When classify and apply run in the same pass, the fresh classify
output re-includes what apply just removed. Subtract every applied
line from the new classify output before merging it into the pending
file, or the next run wastes its pass on already-gone subjects.

## The ledger

- Write the apply log BEFORE the verify loop — a crash during
  verification must not lose the run's record.
- Record every applied action's identifying sha or id in the ledger
  and in the closing comment; recovery via the events API is
  time-boxed (~90d).
- Result rows have a fixed arity; don't unpack them blind.
- Read state files as binary-decoded lines and assert a non-zero line
  count before classifying — a silent empty read makes the run report
  "nothing to clean".

## Pacing

Bulk API applies share the token's hourly budget with every other cron
job: check `/rate_limit` first, pace per call, and treat secondary
403s as deferred work — schedule a one-shot follow-up instead of
retrying into the limit.
