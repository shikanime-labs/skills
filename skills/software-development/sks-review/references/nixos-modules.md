# NixOS Module Review

The NixOS-module slice of the `sks-review` family: the generic
pass misses these repos, so their path literals, stub-module eval
claims, and sops recipients get their own checks. The detail
lives in `references/nixos-modules.md`; this skill routes to it
and holds the load-bearing rules inline.

## When to Use

- PRs in NixOS-module repos (knix, machines, manifests class)
- A diff adds `sopsFile`, `secretGenerator`, or other path
  literals inside a Nix module

Don't use for upstream NixOS/nixpkgs PRs — `references/nixpkgs.md`
owns those.

## Procedure

1. Load `references/nixos-modules.md` and run every section.
   Done when each section records a pass or a posted finding.
2. Path literals resolve relative to the file's own directory.
   Prove each by realizing with `builtins.path`, never by eyeballing.
   Done when every touched literal realizes cleanly.
3. `nix flake check` never instantiates `nixosModule` and
   proves nothing about the module; a stub-module eval claim
   does not cover path literals. Done when realization, not
   eval, is the cited proof.
4. Audit sops recipients host by host against the machines
   checkout. Done when every new recipient is accounted for per
   host, or the claim is posted as unverified.

## Pitfalls

- A stubbed `sops.secrets` option passes `sopsFile` through as a
  plain value and never realizes it, so a broken path evaluates
  cleanly and breaks only at `nixos-rebuild` time.

## Verification

Done when every touched path literal is realized, every sops
recipient is checked host by host, and each failure is posted as
a finding under the `sks-review` flag test.

## See also

- `sks-review` — the core PR pass this slice supplements.
- `sks-edit` — the authoring conventions for the same repos.

## NixOS Module Review (deep dive)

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
