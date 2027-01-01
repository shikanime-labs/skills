# CronJob Health

`scripts/sweep-cronjob-health.py` implements the
surface; run it with the fleet kubeconfig and `GH_TOKEN` set. Read: `kubectl get
cronjobs -A -o json` plus `kubectl get jobs -A -o json`, and one event read
filtered to `reason=TooManyMissedTimes`. For every CronJob, compute the period
from `spec.schedule` with a conservative 5-field cron parser (`*/N`, fixed lists
and ranges; `0 4 */7 * *` is a 7-day step, not daily) and flag:

- `stale-schedule` — `status.lastScheduleTime` missed a slot that came
  due after it (`now - due > period`)
- `wedged-active-job` — a `status.active` Job carries `SuccessCriteriaMet`
  or `Complete`, or is older than 2x the period
- `backoff-limit-exhausted` — a CronJob-owned Job created inside 24h has
  `Failed`/`BackoffLimitExceeded`
- `too-many-missed-times` — a `TooManyMissedTimes` Warning event inside
  24h

`suspend=true` is observation, not finding: a deliberately parked CronJob prints
`observation: parked suspension …` and never files. A schedule the parser cannot
read prints `observation: unparseable schedule …` and skips only that CronJob's
time checks. Dedup on namespace/name; findings print to stdout (cron delivers)
and a manual run files one comment per new identity on shikanime-
labs/manifests#3410. The state snapshot (default path in
`scripts/sweep-cronjob-health.py`) carries the `lastScheduleTime` map for
cross-run stale detection and the filed identity list. Record per finding the
ownerReference — longhorn `RecurringJob` owns 7 of 9 fleet CronJobs, and the fix
lands in the RecurringJob spec, not the rendered CronJob.

Completion check: every CronJob in the cluster enumerated, every flagged
one carries reasons — `sweep: N of N cronjobs enumerated` where N covers
the whole cluster, not just the flagged subset.

The sweep holds read-only posture: the fleet credential is forbidden
CronJob mutations, so the synthetic eval objects are created through the
CP-admin vantage (`ssh root@ashira`,
`KUBECONFIG=/etc/rancher/rke2/rke2.yaml`) and deleted after.

## CronJob Health (deep dive)

- Fleet cluster: nishir, kubeconfig under the agent home
  (`kubeconfig-nishir`; RBAC read-mostly: cronjob,
  job, event, pod reads yes cluster-wide; cronjob/job create+delete
  Forbidden — the synthetic eval goes through the CP-admin vantage).
- CP-admin vantage: `ssh root@ashira` with
  `KUBECONFIG=/etc/rancher/rke2/rke2.yaml` and
  `/var/lib/rancher/rke2/bin/kubectl`; read-mostly RBAC checks
  (`kubectl auth can-i`) confirmed create+delete on `cronjobs.batch` and
  `jobs.batch` in `kube-system` there.
- Filing target: shikanime-labs/manifests#3410 while it stays open; a
  closed issue routes each new identity to a fresh issue referencing it.
  The manifests issue tracks the surface's own closure; the sweep files
  findings there, it never closes anything.
- State snapshot (default path in
  `scripts/sweep-cronjob-health.py`) holds `last_schedule`
  (namespace/name map), `filed_identities`, and `last_run`; a
  missing or empty file means first run.
- Cron period, computed not assumed: the parser expands each 5-field
  schedule over a 62-day back window plus 2 days forward and takes the
  minimum gap. Known shapes on this fleet: `*/2 * * * *` = 2m,
  `0 */6 * * *` = 6h, `0 3 * * 0` = 7d, `0 4 */7 * *` = 7d step on
  dom 1/8/15/22/29 — the daily-interval approximation misflagged that
  last one MISSED at refine time (manifests#3410 refine comment); a real
  expansion is mandatory.
- Staleness is due-relative: compare against the first computed slot
  after `lastScheduleTime`, never against "period since last run" —
  hourly/weekly schedules drift against wall-clock subtraction.
- Flags are CronJob-condition only. `TooManyMissedTimes` fires on
  `StartingDeadlineSeconds`-missed slots; a wedged `concurrencyPolicy:
  Forbid` CronJob can be stale with no such event (both shapes seen on
  qbittorrent-cleanup, manifests#3409/#3410), so neither read substitutes
  for the other.
- Wedge signature (the motivating incident): `status.active` pins a Job
  carrying `SuccessCriteriaMet=True reason=CompletionsReached` while
  `concurrencyPolicy: Forbid` blocks every later slot; the controller
  never clears it, no new Job is created, `KubeJobFailed` and
  `KubeJobNotCompleted` stay silent. A wedge older than 2x period is
  undetectable by the events and alertmanager surfaces by construction.
- Fleet baseline (2026-12-05): 9 CronJobs, none suspended; 7 owned by
  longhorn `RecurringJob` CRs — file with the ownerReference so the fix
  lands in the RecurringJob spec. `status.active` is cleared within
  minutes on this fleet (job objects outlive the ref), so read wedges
  from the Job's conditions, not from the ref's presence.
- `jobs -A` can return duplicate names across page boundaries on large
  clusters; the sweep dedups on namespace/name before grouping.
- Synthetic-reproduction eval (vehicle A): follow the staged
  fixture procedure in `sks-edit` `references/toolchain.md`; it
  creates a failing CronJob (every minute, `backoffLimit: 0`) and a
  suspended one in `kube-system` via the CP-admin vantage, waits for
  real backoff exhaustion, runs the sweep twice, asserts the failing
  CronJob is flagged on staleness and backoff while the suspended one
  only observes, and deletes both afterwards.
- Suspended CronJobs keep `spec.schedule`; a parked job has no
  `lastScheduleTime` and no jobs, which is indistinguishable from a
  broken one on shape alone — `suspend` is the only tell, and it is an
  operator decision, hence observation-only.
- backoffLimit exhaustion is confirmed `Failed` state on the Job
  (`Failed`/`BackoffLimitExceeded`), not a `failed` counter — the
  counter accumulates pod retries inside the limit and is nonzero long
  before the limit trips. The 24h recency window keeps `helm-install-*`
  history jobs from filing forever; longhorn cleanup jobs' retried
  `FailureTarget` pods still exhaust their limit and file.

## Longhorn backups and trims

A finished CronJob says only that the job ran, not that each volume was
backed up. Once the CronJobs are read, check the result too, read-only:

- `kubectl get recurringjobs.longhorn.io -n longhorn-system` names each job's
  task, schedule and volume groups.
- `kubectl get volumes.longhorn.io -n longhorn-system -o json`: for each
  volume in a group with a backup job, `status.lastBackupAt` is younger than
  two periods of that job. A volume only in groups without one has no backup
  on purpose, so it is no finding.
- A volume whose `status.robustness` is `degraded` or `faulted` is a finding.
  A detached volume is skipped by every job: observe it, don't file.

Dedup on volume name plus drift kind.

## State directory

The filing sweeps keep dedup state under one state dir:
`HERMES_TRIAGE_STATE_DIR` overrides; else `$HERMES_HOME/triage-state`.
Files: `cronjob-sweep-state.json`, `tls-expiry-sweep-state.json`,
`remote-write-attribution-sweep-state.json`, and the advisory
cross-check state file.
