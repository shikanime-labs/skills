# Flake-Input Pin Bump in a Consumer Repo

Deploy path for a merged fix that lives in a repo `machines` pins as a flake
input (identities, skills catalog, ...). The deploy is a lock-bump PR in
the consumer.

## Bump procedure

1. Branch off `origin/main`, then `nix flake lock --update-input <input>` —
   the diff must be lock-only (3 lines: rev, narHash, owner/repo
   untouched); anything wider means the wrong input moved.
2. Prove the pin took effect by evaluating the consumer, not by reading the
   lock: `nix eval --impure --raw --expr '(builtins.getFlake
   "git+file://<consumer>").nixosConfigurations.<host>.config...'<target
   value>` and confirm it renders the fixed output. The lock can be correct
   while the running system still renders the old value — the live render
   is the acceptance evidence, the lock is only the intent.
3. Match the repo's bump-commit convention from `git log --grep=Bump` on
   main (machines: subject `Bump <input> for the <fix>`, trailer
   `Co-authored-by: YoRHa Operator <...>`, no Signed-off-by gate, bump
   commits historically unsigned — sign anyway when the standing ask is
   cryptographic signing).
4. The consumer's rebuild (comin on hosts, image rebuild for VMs) is the
   actual deploy; report the pin bump as merged-but-pending-rebuild until
   the running system renders the fix.
5. The automata VM chain is two hops deeper than a host rebuild: machines
   `main` push triggers the Release workflow, which builds and publishes
   `ghcr.io/shikanime-labs/machines/automata`; the running VM pulls the
   tag pinned in manifests `apps/automata/base/kustomization.yaml`
   (`newTag: <git-describe>@sha256:...`). Full chain: lock bump → Release
   run green on the merge SHA → image-tag bump PR in manifests → Flux
   reconcile → VM pool roll. Report progress at the current hop; the fix
   is live only after the VM reboots on the new tag.

## `nix eval` traps on a dirty tree

- `builtins.getFlake "git+file://..."` warns "Git tree is dirty"
  (harmless).
- `--raw` fails on list attrs (wrap in `concatStringsSep`).
- `builtins.splitString` does not exist — use `builtins.filter` over
  `attrNames` or pipe the raw string through grep.
