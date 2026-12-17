# Stuck Terminating pods

A pod with `metadata.deletionTimestamp` set that is neither `Succeeded` nor
`Failed` is deleting. Past an hour it is stuck. Finalizers, a volume that will
not detach and an absent kubelet all hold a pod there, on a `Ready` node as
readily as a dead one, and no other surface reports the pod itself. Flux
health checks and alertmanager see the knock-on effect only.

Node liveness is `references/node-liveness.md`. Read it first: a node that is
not `Ready` produces this whole class at once, and the finding is then the
node, not its pods.

## Enumerate

The daily audit runs under a cron profile with no `python3`, so kubectl is the
primary path. The standard wide output carries namespace, name, node and
status in one row:

```sh
kubectl --context <ctx> get pods -A --no-headers -o wide | grep Terminating
```

Apply the hour threshold to each hit's deletion age, and read its finalizers:

```sh
kubectl --context <ctx> get pod -n <ns> <name> \
  -o jsonpath='{.metadata.finalizers}'
```

A hit minutes into a rollout is not stuck. Where `python3` exists, the selector
is a `deletionTimestamp` set with `status.phase` neither `Succeeded` nor
`Failed`, read in one pass over a `-o json` dump.

## Completion check

`grep` prints nothing on a quiet fleet, and nothing is also what a dead
context or a reader with no permission prints. Count the selector's own column:

```sh
kubectl --context <ctx> get pods -A --no-headers \
  -o custom-columns=DEL:.metadata.deletionTimestamp | sort | uniq -c
```

The `<none>` count must equal the pod total. A zero there is a dead read, not a
clean one.

## Pitfalls

- The wide `STATUS` column prints `Terminating` for a pod with a
  `deletionTimestamp`, verified on nishir on 2026-12-17 against
  `envoy-shikanime-synapse` on `kushira`: one row matched, 389 did not.
- Zero is not healthy on its own. Cross-check node readiness before reporting
  a clean read, since a dead node moves every pod on it here at once.
- `deletionTimestamp` is the end of the grace period, so it starts in the
  future. Age is now minus `deletionTimestamp` plus the pod's grace period;
  a negative naive age is a deletion minutes old, not a clock fault.
- Deletion age is relative to the read. Record the `deletionTimestamp`, not
  "18d", so the next read can tell a fixed pod from a still-stuck one.
- A pod with a finalizer waits on whatever removes the finalizer. Name it in
  the finding; removing it by hand is an owner decision, never an audit write.
- Dedup by namespace/name against open issues in `shikanime-labs/manifests`.
  When the pod's node is not `Ready` and already has an open tracking issue,
  record one line per node: the node, the pod count, the oldest deletion.
  Otherwise every stuck pod gets its own line.
