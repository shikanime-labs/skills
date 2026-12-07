# Contract Drift

`scripts/sweep-scrape-contract.py` implements the surface. It joins each
VMServiceScrape to the Services its selector picks and to the routes
fronting them, then checks every contract param the scrape passes (today:
`model`, via `params.model` or a `model=` path query) against the values
those routes declare. Scrapes with no contract param are enumerated,
never flagged.

## When to Use

- Metrics for a serving stack went silent with no `TargetDown` — the
  endpoint answers 200 on `/metrics` regardless of the queried contract.
- Verifying scrape `params` against serving routes after a model or
  backend change (`#3543` precedent).

## Procedure

1. **Dump the five inputs from the CP-admin vantage** (`ssh root@ashira`,
   `KUBECONFIG=/etc/rancher/rke2/rke2.yaml`,
   `/var/lib/rancher/rke2/bin/kubectl` — it is not on the SSH PATH):

   ```bash
   kubectl get vmservicescrape -A -o json
   kubectl get aigatewayroute -A -o json
   kubectl get aiservicebackend -A -o json
   kubectl get backend.gateway.envoyproxy.io -A -o json
   kubectl get svc -A -o json
   ```

   Completion check: all five dumps non-empty.

2. **Run the sweep** with the five `--*-json` flags. Exit 0 clean, 1 on
   findings; `--dry-run` always exits 0 and writes no state. Completion
   check: the `completion check: enumerated N of N vmservicescrapes` line
   prints — every scrape in the cluster was counted, not just flagged
   ones.

3. **Route `contract-mismatch` findings** to a tracking issue in
   `shikanime-labs/manifests` referencing `#3686`, decided per
   the deep-dive section below.

## Pitfalls

- **Forbidden is not absence.** The automata identity cannot LIST
  `vmservicescrapes`/`aigatewayroutes` cluster-scoped on nishir; dump
  from the CP-admin vantage (step 1).
- **Never patch a live CR to make the sweep pass.** The sweep is
  read-only and files nothing; the fix lands in the owning manifest.

## Verification

```bash
python3 scripts/sweep-scrape-contract.py \
  --scrapes-json scrapes.json --routes-json routes.json \
  --aiservices-json aiservices.json --backends-json backends.json \
  --services-json services.json
# expect: completion check line, exit 0 clean / 1 findings
# fixture eval per `sks-review` `references/toolchain.md` (offline fixtures)
```

## See also

- `SKILL.md` — the umbrella surface family this plugs into.
- `references/cronjob-health.md` — sibling scripted surface.

## Scrape Serving Contracts

- Precedent manifests#3543: a llama-cpp `VMServiceScrape` passed
  `params.model=qwen3-embedding-8b` while the `AIGatewayRoute`
  `modelNameOverride` declared the 4b model. The scrape kept querying a
  dead model for 7+ days with no `TargetDown` — the endpoint answered
  200 on `/metrics` regardless, so the failure is invisible to liveness
  checks and only the model contract betrays it.
- Fleet tracking issue: shikanime-labs/manifests#3686 (the surface request).
  Findings route to a new manifests issue referencing #3686; the sweep
  itself files nothing and never patches a live CR.
- The join, three hops: scrape → Service → route.
  1. `VMServiceScrape.spec.selector` (matchLabels/matchExpressions) is
     matched against `Service.spec.selector` in the SAME namespace —
     vmagent scrapes Services the selector selects, so this is the same
     resolution vmagent performs.
  2. A route fronts a Service when one of its `rules[].backendRefs[]`
     resolves to it. `backendRefs` carry no `kind` on this fleet: the name
     is the `AIServiceBackend` (named after the provider), whose
     `spec.backendRef` names an Envoy Gateway `Backend`, whose
     `spec.endpoints[].fqdn.hostname` is either an external host (no
     in-cluster Service — skip) or `<svc>.<ns>.svc.cluster.local`. A
     direct `kind: Service` ref is also honoured.
  3. The declared model set for a scrape is the union of
     `modelNameOverride` (leading `~` stripped — `~` marks the
     passthrough-original-model convention) over the backendRefs of the
     rules fronting its Services.
- Headless normalization: the Backend for llama-cpp points at
  `llama-cpp-headless.shikanime.svc.cluster.local` while the scrape
  selector selects both `llama-cpp` and `llama-cpp-headless`; strip the
  `-headless` suffix on both sides before comparing, or every in-cluster
  llama-cpp-style join misses.
- Model param extraction: `spec.endpoints[].params` values are lists of
  strings (e.g. `{"model": ["qwen/qwen3-embedding-4b"]}`), and a model can
  also hide in a `path` query string (`/metrics?model=x`) — parse both.
  Param keys are matched case-insensitively on the substring `model`.
- A scrape with no model param is out of scope: enumerated in the
  completion count, never flagged. On nishir 1 of 34 scrapes carries one.
- `contract-param-no-route` vs `contract-mismatch`: the first means the model
  param cannot be checked at all (no route fronts any Service the scrape
  selects — the scrape may be dead or the route was deleted); the second
  is the #3543 class (route exists, declares a different model). Both
  exit 1.
- RBAC: the automata read+debug identity is Forbidden cluster-scoped LIST
  on `vmservicescrapes.operator.victoriametrics.com` and
  `aigatewayroutes.aigateway.envoyproxy.io` — never read the Forbidden as
  absence. Dump all five inputs from the CP-admin vantage:
  `ssh -o BatchMode=yes root@ashira 'bash -s' < dump.sh` with
  `KUBECONFIG=/etc/rancher/rke2/rke2.yaml` and
  `/var/lib/rancher/rke2/bin/kubectl` (`kubectl` is not on the SSH PATH),
  then run the sweep with `--scrapes-json`, `--routes-json`,
  `--aiservices-json`, `--backends-json`, `--services-json`.
- Fleet baseline (2026-12-06): 34 VMServiceScrapes, 7 AIGatewayRoutes, 11
  AIServiceBackends, 15 Backends; exactly one scrape carries a model param
  (`shikanime/llama-cpp`, `params.model=qwen/qwen3-embedding-4b`) and it
  matches the `shikanime/qwen` route override — clean sweep, exit 0.
- Triage recipe for a `contract-mismatch` finding: (1) read the scrape's
  selector and the route's `matches[].headers` `x-ai-eg-model` values to
  confirm which rule fronts the service; (2) decide which side drifted —
  git (manifests repo `aigatewayroute.yaml` / the scrape manifest) vs
  live (Flux `Applied revision` proves git is live); (3) the fix is the
  manifest whose model id no longer matches the serving model, filed as a
  manifests issue referencing #3686, never a live patch.
- Eval: the staged fixture procedure in `sks-review`
  `references/toolchain.md` builds offline fixtures (clean,
  mismatch, unrouted) in a temp dir, runs the sweep against
  each, and asserts exit
  codes, reason lines, and that the completion check enumerates every
  fixture scrape — no cluster mutation needed.
