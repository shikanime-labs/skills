---
name: sks-audit-cronjob-health
description:
  "Use when auditing CronJob health: stale lastScheduleTime, wedged active
jobs, exhausted backoffLimit, and TooManyMissedTimes warnings."
version: 0.1.0
author: Shikanime Deva, Hermes Agent
license: Apache-2.0
metadata:
  hermes:
    tags:
      - audit
    related_skills:
      - sks-audit
      - sks-audit-kubernetes-events
      - sks-issue
      - sks-fastlane
platforms:
  - linux
  - macos
  - windows
---

# CronJob Health

`scripts/sweep-cronjob-health.py` implements the surface; run it with the
fleet kubeconfig and `GH_TOKEN` set. Read: `kubectl get cronjobs -A -o
json` plus `kubectl get jobs -A -o json`, and one event read filtered to
`reason=TooManyMissedTimes`. For every CronJob, compute the period from
`spec.schedule` with a conservative 5-field cron parser (`*/N`, fixed
lists and ranges; `0 4 */7 * *` is a 7-day step, not daily) and flag:

- `stale-schedule` — `status.lastScheduleTime` missed a slot that came
  due after it (`now - due > period`)
- `wedged-active-job` — a `status.active` Job carries `SuccessCriteriaMet`
  or `Complete`, or is older than 2x the period
- `backoff-limit-exhausted` — a CronJob-owned Job created inside 24h has
  `Failed`/`BackoffLimitExceeded`
- `too-many-missed-times` — a `TooManyMissedTimes` Warning event inside
  24h

`suspend=true` is observation, not finding: a deliberately parked CronJob
prints `observation: parked suspension …` and never files. A schedule the
parser cannot read prints `observation: unparseable schedule …` and skips
only that CronJob's time checks. Dedup on namespace/name; findings print
to stdout (cron delivers) and a manual run files one comment per new
identity on shikanime-labs/manifests#3410. State snapshot at
`/var/lib/hermes/.hermes/triage-state/cronjob-sweep-state.json` carries
the `lastScheduleTime` map for cross-run stale detection and the filed
identity list. Record per finding the ownerReference — longhorn
`RecurringJob` owns 7 of 9 fleet CronJobs, and the fix lands in the
RecurringJob spec, not the rendered CronJob.

Completion check: every CronJob in the cluster enumerated, every flagged
one carries reasons — `sweep: N of N cronjobs enumerated` where N covers
the whole cluster, not just the flagged subset.

The sweep holds read-only posture: the fleet credential is forbidden
CronJob mutations, so the synthetic eval objects are created through the
CP-admin vantage (`ssh root@ashira`,
`KUBECONFIG=/etc/rancher/rke2/rke2.yaml`) and deleted after.

Deep-dive commands: read `references/cronjob-health.md` when
investigating a finding, filing, or running the synthetic-reproduction
eval.
