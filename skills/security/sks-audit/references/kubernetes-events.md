# Kubernetes warning events

`kubectl get events -A --field-selector type=Warning -o json`, parsed with
python3; group by involvedObject kind, namespace, name and reason, recording
count, lastTimestamp and a one-line message per group. Filter client-side
because a second server-side selector silently drops events on some API
servers. Fastlane scope: probe timing, resource requests.

Completion check: every warning group has a line. Pitfalls: events expire
(~1h), so a quiet read is not a healthy cluster — cross-check CrashLoopBackOff
pods and restart counts before reporting clean; aggregated counts reset when
the event object rotates, so `count` is current pressure rather than lifetime
totals; cluster-level failures (node down, storage recovery, volume trouble)
are issue-only, never a PR from an audit run.

Deep-dive commands: read `references/kubernetes-events.md`
when harvesting warning events fleet-wide.

## Kubernetes Warning Events (deep dive)

- Orgs: `shikanime-labs` and `shikanime-studio`.
- Filing repo for fleet findings: `shikanime-labs/manifests`.
- Fleet cluster: nishir. Kubectl context `automata` on the VM host, credentials
  from the projected service-account volume at
  `/var/run/secrets/kubernetes.io/serviceaccount`.
- Assignee for filed issues: `yorha-operator` where eligible — always
  (participation role).
- Fastlane merge mechanics and receipt comment are `sks-fastlane`'s; the
  manifests repo adds a `Signed-off-by: <committer-name>
  <committer-email>` trailer to commit envelopes.
- Longhorn volume pressure is a known recurring class: volume-level trouble is
  issue-only, never a fastlane patch.
