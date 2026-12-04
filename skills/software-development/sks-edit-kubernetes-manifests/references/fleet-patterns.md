# Fleet Manifest Patterns

Proven mechanics for fleet manifests-class repos: schema validation, Flux
GC behavior, admin-auth gates, and reviving orphaned PR branches.

## kubeconform over CRD-heavy renders

Default schemas alone fail with "could not find schema" on CRDs. Validate
with the datree catalog:

```bash
kubeconform -strict -ignore-missing-schemas \
  -schema-location default \
  -schema-location 'https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json'
```

Cataloged kinds validate strictly; org-internal CRDs pass through.
Negative-control accordingly: an unknown `apiVersion` falls into
ignore-missing and stays green; mutate a FIELD (`replicas` → `replicasX`)
to prove the check can actually fail. Smoke-set renders (app base, app
overlay, infra base, cluster entrypoint) complete in seconds locally —
run them before any CI wiring.

## Flux GC and generator mechanics (proven on fleet manifests)

- **A configMapGenerator hash covers DATA only.** `options.annotations`
  and `options.labels` leave the suffix unchanged — to flip the hash for
  a prune/live-proof, add a `literals:` entry (an inert key nothing reads
  is fine). Verify by rendering: same suffix = the change did nothing.
- **Flux GC prunes only objects listed in the Kustomization's
  inventory.** A kubectl-created object carrying the flux labels is not
  in inventory and is never garbage-collected — that is the whole
  orphan-generation class. Before writing a "prune step" for recurring
  stale generations, verify the mechanism already exists: `spec.prune:
  true` on the KS plus `grep <name>` over the KS object. If the live
  generation is inventory-listed, a source change alone produces
  new-hash → GC drops the old one on the same reconcile; no new plumbing
  and no PR for it.
- **One secretGenerator per sops envelope.** Several `.enc.env` files in
  a single generator collide on the `sops_*` metadata keys and the render
  fails — split them per envelope and assemble at runtime (projected
  volume, entrypoint concatenation).

## Envoy SecurityPolicy gates (fleet pattern)

Gate every admin-state `*.i.shikanime.studio` HTTPRoute with an Envoy
`SecurityPolicy` (OIDC, issuer `https://accounts.i.shikanime.studio`):
`targetRefs` on the app's HTTPRoute, `clientID` = app name,
`clientSecret.name` = `<app>-oidc-client`, `redirectURL`
`https://<host>/oauth2/callback`, scopes `openid`+`profile`, and
`cookieDomain: i.shikanime.studio` — host-scoped cookies break the
redirect round-trip. Copy the qbittorrent policy unless the backend needs
forwarded identity claims; copyparty's `forwardIDToken` + `jwt` block is
the extension template for those.

A gate is three moving parts and all land in ONE PR: the SecurityPolicy,
the `<app>-oidc-client` `secretGenerator` (`envs: <dir>/.enc.env`) in the
overlay kustomization, and the authelia client registration inside the
authelia configuration envelope. Forgetting the generator still renders
cleanly but deploys a SecurityPolicy whose Secret never exists.

Render-verify with `kubectl kustomize <overlay>` before committing:
assert the SecurityPolicy binds the right HTTPRoute AND the generated
Secret carries the `client-secret` key. Secret `data:` values are base64
of the plaintext — assert on the base64 (or decode it first); the literal
`ENC[` prefix only exists pre-encoding.

## Reviving an orphaned PR branch

Probe `git merge-base origin/main <pr-head>` BEFORE attempting a rebase.
An empty result means the branch shares no history with main: rebase is
structurally impossible and will replay unrelated history from the repo's
first commit. Rebuild instead — fresh branch off `origin/main`,
`git checkout <pr-ref> -- <paths>` per file tree, re-apply the PR's
deletions explicitly, reconcile overlap files, then force-push the SAME
branch name so the PR updates in place.

A rebuilt branch carries none of the original commit's guarantees:
re-audit embedded secrets, config freshness, RBAC wiring and image
references from the live system before pushing.
