# CronJob Health

- Fleet cluster: nishir, kubeconfig at
  `/var/lib/hermes/.hermes/kubeconfig-nishir` (RBAC read-mostly: cronjob,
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
- State snapshot:
  `/var/lib/hermes/.hermes/triage-state/cronjob-sweep-state.json`
  holds `last_schedule` (namespace/name map), `filed_identities`, and
  `last_run`; a missing or empty file means first run.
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
- Synthetic-reproduction eval (vehicle A): run `evals/run-eval.py`; it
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
