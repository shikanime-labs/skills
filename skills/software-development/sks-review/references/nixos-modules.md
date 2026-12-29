# NixOS Module Review

The NixOS-module slice of the `sks-review` family: the generic
pass misses these repos, so their path literals, stub-module eval
claims, and sops recipients get their own checks. The detail is the deep
dive below this intro; the load-bearing rules stay inline.

## When to Use

- PRs in NixOS-module repos (knix, machines, manifests class)
- A diff adds `sopsFile`, `secretGenerator`, or other path
  literals inside a Nix module

Don't use for upstream NixOS/nixpkgs PRs — `references/nixpkgs.md`
owns those.

## Procedure

1. Run every section of the deep dive below.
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

A flake that exposes `nixosConfigurations` is different: `nix flake check`
evaluates every host's `config.system.build.toplevel`, so failed assertions
and a missing `sopsFile` do surface there. Without `nix` in the review
sandbox, cite the head's green check as "evaluated by CI at <sha>", never as
your own eval, and name what it cannot see: decryption and activation.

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

A green `kustomize build`, skaffold render, or `nix flake check` never
decrypts: Flux does that at reconcile. "Decrypts with a valid checksum" is
verified only by `sops -d` on a key holder or by the reconciled Secret.
Otherwise mark it unverified and name the Secret to watch.

## `hashedPasswordFile` for a new account

With `users.mutableUsers = true` (the default), activation applies the hash
only while the account has no `/etc/shadow` entry, and a missing file is a
warning. When the secret fails to decrypt on the first switch, the account is
created locked and no later switch repairs it: key login works, `sudo` never
does. Ask for a check per host after rollout: the shadow hash starts with `$`
and `sudo -v` succeeds. The remedy is a manual `passwd`.

## A formatter failure on the `sops:` block

sops rewrites its metadata block on every save, and the YAML formatter may
want another key order, so a file saved after the last `nix fmt` fails the
treefmt check. A diff that only reorders the `sops:` keys is harmless: the MAC
covers the encrypted values, not the metadata order.

## Config moved from consumers into a shared module

Grep the consumer repo checkout for the old local wiring. The consumer
bump must delete it in the same change or the duplicate option definitions
collide at eval; state this as a landing-order note in the review body.
