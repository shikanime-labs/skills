# NixOS-module repo checks

These checks cover the NixOS-module repos (knix, machines, manifests
class) that dominate the org's review queue; the generic pass misses
them.

## Path literals resolve to the FILE's own directory

A path literal resolves relative to the file's own directory, not the
flake root or the consumer. A `../../secrets/x.enc.yaml` inside
`modules/foo.nix` points one level ABOVE the repo root and fails at
realization on every consumer. Prove it by *realizing*, not eyeballing:

```bash
nix eval --impure --expr 'builtins.path {
  path = ./. + "/modules" + "/../../secrets/x.enc.yaml"; }'
# error: path '<parent-of-repo>/secrets/x.enc.yaml' does not exist
```

An error means `blocking`. `../secrets/...` (one level) is the correct
form from `modules/`. If you probe via a scratch nix file instead,
evaluate with `nix-instantiate --strict --eval` — without `--strict` the
attr prints as a `<CODE>` thunk and proves nothing;
`builtins.pathExists` on the imported literal is the yes/no.

## "Eval-verified with a stub module" claims

A stubbed option (e.g. fake `sops.secrets`) passes `sopsFile` through as
a plain value and never realizes it into the store, so a broken path
evaluates cleanly and only breaks at `nixos-rebuild` time. Any
eval-verification claim must realize the path (`builtins.path` /
`nix-instantiate --eval --strict`), and the reviewer should say so when
the claim can't have caught a real bug.

## `nix flake check` does not instantiate `nixosModule`

Module-eval breakage is invisible to CI on module-only flakes. When a PR
ships module config that CI can't catch, `suggestion`: add a
`flake.checks` (or CI step) that builds a `nixosSystem` importing the
module with the real sops-nix, one eval per role/gate branch.

## sops recipient audit

Cross-check the age recipients of any new `*.enc.yaml` against the fleet's
per-host keys in the machines checkout
(`grep "recipient:" secrets/<host>.enc.yaml`) — the recipient set is the
security boundary and the PR body's claim about it is unverified until
checked host by host. Prove the negative claim ("agents cannot decrypt")
live: a `sops -d` from an agent box must fail with "Failed to get the
data key". When the agent legitimately can't decrypt, it also can't
verify the re-encrypted value matches the old source — flag that as a
manual confirmation item in the review body instead of guessing.

## Config moved from consumers into a shared module

Grep the consumer repo checkout for the old local wiring. The consumer
bump must delete it in the same change or the duplicate option definitions
collide at eval; state this as a landing-order note in the review body.
