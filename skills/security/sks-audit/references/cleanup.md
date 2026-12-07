# Cleanup

Resources an audit run or fixture eval leaves behind, and their
removal. Findings filed on
shikanime-labs/manifests#3329 and #3678 are records, never
cleanup targets.

## State snapshots

Each filing sweep keeps dedup state under the state dir
(`HERMES_TRIAGE_STATE_DIR`, else `~/.hermes/triage-state`):
`cronjob-sweep-state.json`, `tls-expiry-sweep-state.json`,
`remote-write-attribution-sweep-state.json`, and the advisory
state file. Removing one resets dedup identity: the next run
re-files every finding as new. Delete only when the surface
itself retires.

## Sweep workdirs and clones

The advisory cross-check clones repos under its `--workdir`.
Remove the clones dir after the run (`rm -rf <workdir>`);
throwaway clones carry no state worth keeping.

## Seeded cluster objects

Fixture evals seed objects through the CP-admin vantage and
delete them in-run. An interrupted run leaves them behind —
delete by name and verify `not found`:

- TLS expiry: Certificate `pz-probe-tls-<epoch>` and its secret
  in `kube-system`.
- Remote-write attribution: probe pod `pz-probe-attr-<epoch>`
  in `kube-system`.
- CronJob health and workload auth: the test CronJobs and
  marker/crash pods the fixture procedure names, in
  `kube-system`.

## Scratch dumps

JSON dumps fetched for offline runs (scrapes, routes,
certificates, series) live in the scratch or work dir. Remove
them with the dir; they are point-in-time reads, never state.
