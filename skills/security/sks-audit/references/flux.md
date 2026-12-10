# Flux readiness

`kubectl get kustomizations.kustomize.toolkit.fluxcd.io -A -o json` and
`kubectl get helmreleases.helm.toolkit.fluxcd.io -A -o json`; list every
object whose Ready condition is False with message and source revision.
Deliberately suspended objects are reported separately, never counted as
failures, never touched, resumed or annotated. Fastlane scope: image pin,
timeout, single-overlay manifest patch.

Completion check: every Ready=False object has a recorded line. Pitfalls: a
Ready=True object with stale `lastAttemptedRevision` is not healthy, so read
conditions rather than the summary column; a bare `kubectl get flux` noun
errors, so use the CRD plural or the flux CLI's server-side print; fastlane
patches target the source overlay, never rendered output.

Deep-dive commands: the deep-dive section below covers auditing Flux
Kustomization readiness.

## Flux Readiness (deep dive)

- Orgs: `shikanime-labs` and `shikanime-studio`.
- Filing repo for fleet GitOps failures: `shikanime-labs/manifests`.
- Fleet cluster: nishir. Kubectl context `automata` on the VM host, credentials
  from the projected service-account volume at
  `/var/run/secrets/kubernetes.io/serviceaccount`.
- Each app overlay has its own Flux kustomization; rendered manifests exclude
  certs — fastlane patches target the source overlay, never rendered output.
- Assignee for filed issues: `yorha-operator` where eligible — always
  (participation role).
- Fastlane merge mechanics and receipt comment are `sks-fastlane`'s; the
  manifests repo adds a `Signed-off-by: <committer-name>
  <committer-email>` trailer to commit envelopes.
- No `gotk_*` metrics series exist in this fleet: readiness comes from the
  Kubernetes API, not metrics.
