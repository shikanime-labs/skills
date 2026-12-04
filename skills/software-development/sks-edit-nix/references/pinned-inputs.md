# Pinned flake inputs: pinning, normalizing, and proving

Deep-dive procedures for flake inputs whose rev is pinned in
`flake.lock`. The short rules live in SKILL.md ("Flake inputs and pins").

## Pinning the lock to a chosen rev

To pin the lock to a chosen (possibly older) rev while keeping the input
floating in `flake.nix`:

1. Temporarily set the input URL to the pinned form:
   `url = "github:owner/repo/<rev>"`.
2. Run `nix flake update <input>`.
3. Revert the URL to the plain `github:owner/repo` form.

The lock keeps `rev`, `narHash`, and `lastModified` while the input floats
again.

After dropping a URL rev pin, normalize that input's `original` field in
`flake.lock` to the floating form — strip `rev` from `original`, keep
`owner`/`repo`/`type` — so the lock matches the plain URL. Verify with
`nix flake lock`: a clean run that leaves the lock byte-identical proves
consistency without re-resolving.

## Prove a new option before its PR merges

When a machines-class consumer needs an option that lives in a pinned flake
input, prove the wiring before the upstream PR merges:

```bash
nix eval --accept-flake-config \
  --override-input <input> /path/to/worktree \
  .#nixosConfigurations.<host>.config.<path>
```

Run it against the consumer repo: it renders the would-be config through
the real host eval — no lock bump needed. Verify BOTH sides (the server
role renders the option, the agent role renders nothing) and record the
override-eval output as interim evidence in the upstream PR body when its
CI is delivery-impaired. The post-merge lock bump then re-proves it
through the real lock with no override.

## Check the pinned input for an existing knob first

Before adding a raw `services.knix.manifests.<name>.content` entry in a
consumer repo, grep the pinned input's module tree for the chart/manifest
name:

```bash
grep -rn '<chart-name>' <input-worktree>/modules/
```

The option may live in a module file whose name does not match the chart.
A module already rendering that manifest collides with a duplicate
attrSet definition at eval, and it usually exposes a freeform
`extraConfig` knob whose `recursiveUpdate` merges your values into the
same manifest. Prefer the typed knob over a hand-rolled manifest, and make
the merged `valuesContent` (not just the unchanged agent toplevel) the
eval evidence in the PR body.

When the grep was skipped, the eval collision is the discovery, not an
error to fight: read the module the merge marker names for its knob and
rewire the consumer block through it
(`services.knix.<addon>.extraConfig.<path> = { ... }` in the consumer's
profile), never a parallel `manifests.<name>.content`.

Confirm the merge by rendering the knob's own output:

```bash
attr=".#nixosConfigurations.<host>.config.services.knix"
nix eval --raw "$attr.manifests.<name>.content.spec.valuesContent"
```

and check that the agent-role toplevel drv is byte-identical pre/post edit
— collateral-free is part of the evidence.
