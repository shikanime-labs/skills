# Node liveness and restart pressure

Read-only surface for manifests#3453. A down node and a flapping container are
each a first-class finding, read before any downstream symptom is interpreted.
Cluster-level failures stay issue-only; nothing on this surface is fastlane.

## Enumerate

Dump both objects once and read the files, so every line below is dated to the
same minute:

```sh
kubectl --context <ctx> get nodes -o json > nodes.json
kubectl --context <ctx> get pods -A -o json > pods.json
```

Node liveness, from `nodes.json`: a node is a finding when its `Ready`
condition is not `True`, or its `lastHeartbeatTime` is older than 10 minutes.
Record node, `conditions[Ready].reason` and seconds since the last heartbeat.
A single node read directly:

```sh
kubectl get node <name> -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}'
```

Stuck pods, from `pods.json`: a pod with `metadata.deletionTimestamp` set and
`status.phase` neither `Succeeded` nor `Failed` for over an hour. Record
namespace/name, `spec.nodeName`, deletion age and `metadata.finalizers`. A pod
minutes into a rollout matches the same selector and is not stuck; the hour is
what separates the two.

Restart pressure is a rate, and the API cannot measure it. A container's
`containerStatuses[].restartCount` is lifetime, and
`lastState.terminated.finishedAt` dates only the most recent restart, so the
API cannot tell a container restarting hourly from one that restarted ten
times weeks ago and once today. Read the rate from the counter
`kube_pod_container_status_restarts_total` (here `R`), per container:

```text
max by (namespace,pod,container) (increase(R[24h])) >= 10
```

Three choices in that expression are load-bearing:

- `max`, not `sum`. Inside a 24h range the same selector resolves to
  several series where the instant read has one; `sum` adds their increases
  and reported 20 for a container whose true count was 10. Which label
  separates the series was not established.
- `>=`, not `>`. A container sitting exactly on the threshold is a flapper;
  the strict comparison dropped the only true flapper on the fleet.
- The counter is not enough on its own. A range window keeps counting a series
  after its pod is gone, so drop every row whose namespace/name is not in
  `pods.json` before reporting it. Four of ten rows were dead pods at the
  first read of this surface.

Group the rows by `spec.nodeName` before reporting. Every DaemonSet pod on a
node that went away restarts with it and shows as pressure for the next 24h:
eight containers on one node, spread over twenty minutes, is one node finding.
A row is pressure on its own only when its node is `Ready` and its restarts
are spread across the window.

Completion check: the node count read equals `kubectl get nodes --no-headers
| wc -l`, and the restart read is taken only from a route where the same
expression with `>= 0` returns rows. A quiet restart read from a route where
that returns nothing is unreadable, not clean: probe once with `up` on the
same route per `references/monitoring-reads.md`.

## Filing

Dedup on node name for node liveness and on namespace/name for the others. A
node that has been not `Ready` for over an hour with no open tracking issue is
a finding on its own, whatever the downstream surfaces say. Known flappers on
the ledger are dropped on sight.

## Pitfalls

- The kubectl-only path can report node liveness and stuck pods, and must say
  restart pressure is unmeasured. Printing an empty list there reads as a
  clean fleet.
- `kubectl get --raw <url>?query=<expr>` takes the expression percent-encoded
  once. Encoding an already-encoded string turns `%2F` into `%252F` and the
  API server answers `BadRequest` for every expression, `up` included.
- `kubectl ... -o json | python3 - <script>` sends the script on stdin and the
  pipe never reaches it. Write the dump to a file and pass its path.

## See also

- `references/kubernetes-events.md`: events expire within the hour, which is
  the blind spot this surface closes.
- `references/stuck-terminating.md`: the stuck-pod read above, with its
  completion check and filing rule.
- `references/fleet-runtime.md` for the context and vantage to read from.
