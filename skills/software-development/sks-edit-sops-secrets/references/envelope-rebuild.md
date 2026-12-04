# Rebuilding sops Envelopes from Upstream Sources

Use when an envelope is cryptographically dead (ENC values with no sops
metadata — no key anywhere decrypts it, repair is impossible) or when a
revived branch needs its secret bundles regenerated from scratch. Never
rebuild from a dead or undecryptable envelope file — always from the
upstream source.

## Procedure

1. Decrypt the upstream source bundles with the key that legitimately
   opens them (per-repo key topology: see SKILL.md, "Envelope health
   audit").
2. Compose each target envelope in memory from the decrypted material.
3. Blanket-encrypt every leaf to the house recipient trio; omit
   `--encrypted-regex` for all-secret files.
4. Assert `ENC` count == leaf count + 1 per file (the +1 is sops' own
   `mac:` footer, always ENC-wrapped).
5. Roundtrip-compare the decrypt against the composed plaintext before
   touching the working tree.
6. Purge the staging temp in its own standalone command.

## Upstream sources for a HOST's bundle

The upstream source is the machines repo
(`secrets/<host>.enc.yaml`, `secrets/machine.enc.yaml`), which the host's
own mounted key
(`SOPS_AGE_KEY_FILE=/var/lib/sops-nix/key.txt`) decrypts.

The env composition literals (ports, hosts, peer rosters) live in the
machines nix profiles (`modules/nixos/profiles/*.nix` template blocks),
not in any prior render draft.
