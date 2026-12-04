---
name: sks-edit-sops-secrets
description:
  "Use when editing sops-encrypted files: decrypt-and-edit workflow,
  re-encryption guards, sops-nix secret plumbing, decrypt-blocked
  consumer-side fallbacks, plaintext-exposure audits, and fleet key
  topology."
version: 0.4.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - sops
      - sops-nix
      - secrets
      - encrypted-yaml
    related_skills:
      - sks-commit
      - sks-dev
      - sks-pr
      - sks-review
      - sks-delegate
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# sops Secret Editing

Edit sops-encrypted files (`*.enc.yaml`, `*.enc.env`, `*.enc.conf`) in the
org repo without losing encryption coverage or corrupting the wire format
so `sops-nix` / Flux can still consume it on the target.

For org-specific conventions (repo names, recipient keys, commit trailers),
read `references/shikanime.md` when operating in a shikanime org.

## When to Use

- A task reaches for a `secrets/*.enc.*` or any `.enc.*` file in the org
  repo — most often the fleet-config repo (per-host
  `secrets/<host>.enc.yaml`) or the render repo (fleet `*.enc.env` /
  `*.enc.conf`). Concrete repos: `references/shikanime.md`.
- The diff is a secret-value change, a key add/remove, or a structural edit to
  an encrypted file.
- You must verify the file still decrypts and still carries the right recipient
  set after the edit.
- You are adding or editing encrypted values (a new `.enc.env` file, an OIDC
  client registration) and a fleet-held key decrypts the target.
- You are gating a service behind the house authelia OIDC — full recipe in
  `references/authelia-oidc-gate.md`.
- You are auditing `.enc.*` files for plaintext leakage (public-repo exposure
  triage): `references/plaintext-exposure-audit.md`.
- `sops` cannot decrypt the target and the desired change is a NON-secret
  value consumed by a k8s container — see "When decrypt is blocked" below.

Don't use for: editing the Nix module or kustomization that *references* a
secret path (`sopsFile = ...`, `secretGenerator` key) — that is ordinary Nix /
YAML, no sops toolchain involved. Use `sks-dev` for the surrounding PR/landing
lifecycle.

## What changes between repos

The sops toolchain is the same; the recipient set, file shape, and consuming
side differ. Concrete org repos and recipient key names live in
`references/shikanime.md`.

- **fleet-config** — `secrets/<host>.enc.yaml`, per-host age key,
  consumed by `sops-nix` on that host.
- **render** — `*.enc.env` / `*.enc.conf`, multiple fleet age
  recipients, consumed by Flux `sops` decrypt at reconcile time.

Neither repo carries a `.sops.yaml`; recipients live only in each file's
own metadata.

The generic edit flow below covers both. The fleet render layer — exact
recipient keys, the devenv `sops` wrapper trap, INI store rules, the
`formatForPath` binary-store trap, and the `;` corruption — lives in
`references/sops-manifests.md`; read it when the target is
the render repo or the file is `*.enc.env` / `*.enc.conf`.

## Prerequisites

- `sops` on `$PATH`. In the fleet-config repo `nix develop` already carries
  it; on Darwin `brew install sops` is the standalone path.
- An age (or PGP/KMS) key that is a recipient of the file you are editing. If
  `sops` cannot decrypt the file, stop and report
  `BLOCKED: sops cannot decrypt <path>` with the error — not a guessed key.
  The one exception: a NON-secret value change consumed by a k8s container
  can skip decryption — see "When decrypt is blocked" below.
- For fleet render files: the fleet age recipients (exact keys in
  `references/shikanime.md`) and the unwrapped
  `/nix/store/*-sops-*/bin/sops` binary — the devenv `sops` alias is
  wrapped and forces a single recipient, breaking Flux. Full recipe in
  `references/sops-manifests.md`.

## The object

A sops-encrypted file is **not a plain YAML/env file that happens to look
garbled**. The encrypted bytes are wrapped inside the file, and two classes of
edits exist:

- **Structure-visible edits** — adding/removing a top-level key, changing a
  non-secret value, reordering — where you read cleartext and the ciphertext
  parts stay intact.
- **Deep edits** — changing a value under an encrypted subtree — where you must
  re-encrypt that subtree so the consuming side still sees valid encrypted
  material at the expected path.

Treat the file as an opaque encrypted blob you open only through `sops`, never
as a plaintext file you edit in an ordinary editor. The two failure modes that
burn are (1) editing plaintext and committing it, and (2) rewriting the file in
a way that drops or relocates the `sops` metadata block so the decrypt side no
longer knows which key covers which subtree.

## Workflow

### 1. Inspect before you touch

```bash
sops --decrypt secrets/<host>.enc.yaml >/dev/null \
  && echo "decrypts" || echo "BLOCKED"
sops secrets/<host>.enc.yaml | head -40          # metadata + cleartext head
```

- Confirm decrypt works first. A file that decrypts but whose metadata block is
  malformed is a different failure than a file you lack a key for — both are
  blockers, but the recovery differs.
- Read the sops metadata (`sops:` key lists: `sops_age`, `sops_pgp`, `sops_kms`)
  so you know which keys are listed as recipients before you change anything.

### 2. Edit through sops, not a plain editor

```bash
sops secrets/<host>.enc.yaml
```

`sops` opens the decrypted content in `$EDITOR`; on save it re-encrypts using
the file's existing recipient set unless you override it. This is the normal
path for structural or value edits.

For non-interactive edits where an editor is not appropriate:

```bash
sops -d secrets/<host>.enc.yaml | \
  yq e '.some.path = "new value"' - | \
  sops -e -i secrets/<host>.enc.yaml
```

- Decrypt → transform → re-encrypt in one pipeline. Never write the decrypted
  intermediate to disk.
- Machine-driven structural merges (adding a whole resource pulled from
  elsewhere, e.g. a live k8s object) cannot stay in one pipe. The validated
  shape: decrypt to a /tmp intermediate with `--output-type json`, merge with
  `jq`, encrypt with `--input-type json --output-type yaml`, then validate by
  decrypting the NEW file with explicit `--input-type yaml --output-type json`
  and `cmp` against the sorted JSON of the intended plaintext (sorted
  canonical form keeps key order from masking real diffs). Purge the
  intermediates immediately — see the purge pitfall below.
- `-i` writes back in place; omit it to preview encrypted output on stdout.

### 3. Re-encryption recipients

When you add a new secret that a host or operator needs to read, the file's
recipient list must include a key that host/operator holds.

- An `age` recipient is an `AGE-SECRET-KEY-…` public key derived from the
  holder's secret key. Machines per-host files carry `sops_age__*-*` entries for
  that host's key; shared secrets carry every consuming party's recipient.
- Adding a recipient without removing the old one is the safe direction.
  Removing a recipient from a file still in use by another host is an
  availability bug, not cleanup.
- When you rewrite an `.enc.*` from a decrypted stream, explicitly carry the
  recipient set forward. The safe default is *not* to override recipients and
  let `sops` re-encrypt against the file's existing metadata; override only when
  you have verified the new recipient set is a superset of the old one for every
  live consumer.

For fleet render files specifically: use the unwrapped sops binary and the
comma-joined fleet age recipients exactly as in
`references/sops-manifests.md` — the devenv wrapper and the
wrong-recipient path break Flux.

### 4. `.enc.env` and `.enc.conf` are not YAML

These carry flat env-var-style or INI-style secrets, not YAML structure.
Treating them like YAML leads to brittle rewrites.

- Decrypt to verify: `sops -d secrets/<name>.enc.env`.
- Edit with `sops -e -i` only after you have confirmed the cleartext line set
  and the recipient list.
- For INI files (`*.enc.conf`): pass `--input-type ini --output-type ini` on
  encrypt AND decrypt — the flags are symmetric; one-sided flags silently
  round-trip through the JSON store. Full detail in
  `references/sops-manifests.md`.
- Deleting a key from an `.enc.env` is not complete until you have checked every
  consumer that reads that variable — a consumer that still references the
  now-missing variable gets an empty string or a mount error, not a loud
  failure.

### 5. sops-nix plumbing (fleet-config repo)

In the fleet-config repo, hosts consume secrets through `sops-nix`:

- Each host's flake config points `sops.defaultSopsFile` at its own
  `secrets/<host>.enc.yaml`. There is no repo-owned single `.sops.yaml`
  governing all hosts — each host file carries its own sops metadata, and `sops`
  resolves recipients from that metadata at edit/decrypt time.
- Some hosts additionally use `sops.templates.*` to materialize decrypted config
  fragments into the store. When you add a new secret a template wants to
  reference, the template and the secret file must be added in the same unit of
  work — a secret with no template is dead storage, a template with no secret is
  a deploy-time failure.

### 6. Commit and verify

1. Verify the file still decrypts after the edit:

   ```bash
   sops --decrypt secrets/<host>.enc.yaml >/dev/null && echo ok
   ```

2. Confirm the recipient set you expect is present:

   ```bash
   sops secrets/<host>.enc.yaml | grep -A2 '^sops:'
   ```

   For a SHARED file, audit recipient coverage per consumer host — derive
   each host's age recipient from its ssh host key and diff against the
   ciphertext's own recipient list (offline host: its known_hosts entry
   works too). Recipe: `references/recipient-coverage-audit.md`.

3. Commit per `sks-commit` with the org co-author trailer (org value in
   `references/shikanime.md`). A secret edit
   often pairs with a module edit (`sopsFile` path, template, systemd unit that
   reads the decrypted path) — keep them in the same commit when they are one
   logical change, not a secret commit followed by a plumbing commit that lands
   later and leaves the host between states.

4. treefmt processing `.enc.*` envelopes is intended: do not widen the
   global excludes to `*.enc.*`, and decrypt-verify after any fmt run.
   Never run a formatter across a checkout that has a dirty secret file.
   The full rule and its evidence are in the treefmt pitfall below.

## When decrypt is blocked: override on the consumer

When the BLOCKED-on-decrypt stop fires (no local key is a recipient of a
render-repo secret) and the goal is a NON-secret value change, there is a
validated alternative to requesting recipient access:

1. Read the secret's KEYS and its plumbing from plaintext sources only —
   the kustomization `secretGenerator`/`envFrom` wiring and the live pod
   spec. Never read secret values you cannot decrypt.
2. If a container consumes the secret via `envFrom`, add the corrected
   value as an `env[]` entry on THAT container in the overlay: k8s resolves
   `env[]` before `envFrom`, so the override wins without touching the
   ciphertext, the recipient set, or Flux decryption.
3. Guard duplicate names first: if the base declares the same `env` name,
   use an openapi-style patch targeting the variable name; a plain JSON6902
   `add` on `/env/-` is safe only against a base whose `env` list lacks the
   name (check the live object).
4. Render-verify with `kustomize build <overlay>` — new variable present,
   every pre-existing variable still intact — then land through the normal
   PR gates.

Constraints: the new value must genuinely be non-secret config, and the
consumer must be a k8s container (`envFrom`/`env` shape). Key rotation,
re-encryption, and recipient changes are NOT covered — those still require
a recipient key.

## Render-repo invocation rules

- Encrypting from stdin is refused (`Error: no file specified`) even with
  `--input-type` set: stage the plaintext in a 0600 temp file, encrypt
  from that path, verify by decrypting the TARGET and comparing against
  the intended bytes, then purge the temp in its own command.
- The footer's shape follows the file: `*.enc.env` carries flat env keys
  (`sops_encrypted_regex=…`, `sops_age__list_N__map_recipient=…`) while
  `*.enc.yaml` carries the same data as a YAML `sops:` block
  (`encrypted_regex: …`, `recipient: age1…`). Parse with the file's own
  shape — an env-style regex against a YAML footer matches nothing.
- When a fleet key decrypts the file, re-encrypt with the rule and
  recipients parsed from THAT file's own footer — the file's metadata
  governs, not the repo's current creation rules. Pass
  `--input-type json --output-type yaml` explicitly when the intermediate
  is a JSON rewrite of a YAML file, and roundtrip-compare the decrypted
  result to the intended document before touching the working tree.
- Render verification is decoded and presence-based, never literal or
  rc-based. `kubectl kustomize` renders secretGenerator Secrets under
  `data:` with base64-encoded values, so a literal `ENC[` grep over the
  render false-negatives — decode the value and assert the
  `ENC[AES256_GCM` prefix. And rc=0 proves nothing about wiring: kustomize
  does not validate cross-object references, so a Policy referencing a
  Secret the overlay never generates renders clean and fails at apply.
  Grep the render for every object a new manifest references.
- Authelia OIDC client secrets are stored hashed as
  `$pbkdf2-sha512$310000$<b64-salt>$<b64-digest>` with UNPADDED base64
  parts (22/86 chars for a 16-byte salt + 64-byte SHA-512 digest).
  `hashlib.pbkdf2_hmac` reproduces it exactly — strip the `=` padding to
  match the house format instead of relying on lenient decoding. Full
  client anatomy in `references/authelia-oidc-gate.md`.

## Envelope health audit

- Classify an envelope from its wire shape before touching it: ENC values
  WITH a sops footer (mac/recipients/regex) are healthy; ENC values with
  NO sops metadata are cryptographically dead — no key anywhere decrypts
  them, repair is impossible, rebuild from the upstream source
  (`references/envelope-rebuild.md`). Metadata present but a valid fleet
  key still failing (rc=128) means that key is not a recipient — try the
  other fleet key sources before declaring the file blocked. Report the
  audit as "<N> of <N> secrets decrypted".
- Key-source mapping: automata's mounted `/var/lib/sops-nix/key.txt`
  opens MACHINES envelopes only; MANIFESTS envelopes decrypt with the flux
  key from ashira (`ssh root@ashira` →
  `kubectl -n flux-system get secret sops-age`). A rc=128 against a
  same-recipient envelope with the wrong key is operator error, not drift
  — derive which key fits before diagnosing.
- Retrieving the flux key from a python subprocess: the jsonpath MUST be
  single-quoted (`-o jsonpath='{.data.age\.agekey}'`). Subprocess argv
  passes the bare `\.` through, remote bash collapses it to `.`, jsonpath
  splits `age.agekey` at the dot and kubectl silently returns EMPTY
  stdout (rc=0) — a 0-length key means quoting, not RBAC.
- Key topology is per-repo, not global: a host's mounted key file
  (`SOPS_AGE_KEY_FILE`) opens that host's machines-repo bundle; the render
  repo opens with the flux key fetched from a control-plane node. A key
  that decrypts one repo proves nothing about another.
- sops env-format metadata keys all start `sops_`; filter them from
  plaintext views with `grep -v '^sops'` and strip the same prefix before
  any consumer that must not see metadata.

## Plaintext-exposure audits

When verifying a report that plaintext secrets sit inside `.enc.*` files
(sops leaves regex-unmatched keys in cleartext by design, so ENC siblings
coexist with plaintext siblings), use
`references/plaintext-exposure-audit.md`: classify ENC-vs-plaintext BEFORE
masking values, diff the file's footer `sops.encrypted_regex` against the
current creation rule (widening a rule does nothing retroactively — a
mismatch means the file needs re-encryption, not a rule fix), and hand off
remediation rotate-first: git history keeps plaintext forever, so rotation
is mandatory even after the file is properly encrypted.

Wire-audit gotchas: a raw `ENC[` count equals one per rule-matched leaf
PLUS 1 for sops' own `mac:` metadata footer (always ENC-wrapped) —
equality asserts without the +1 false-fail every file. After merging a
re-encryption PR, verify flux decrypt health via kustomization
`lastAppliedRevision` == new main sha + Ready=True; identical-value
re-encryption keeps Secret `data` byte-identical, so pods never restart.

## Gating a service behind authelia (OIDC)

The full recipe — SecurityPolicy shape with the cookie/jwt blocks, the
secretGenerator + resources wiring, the authelia client anatomy and its
exact pbkdf2 hash format, decoded render verification — lives in
`references/authelia-oidc-gate.md`.

## Pitfalls

- **`nix fmt` / treefmt processing `.enc.*` envelopes is INTENDED
  (operator decision, manifests#3644 declined).** Do not widen the global
  excludes to `*.enc.*` and do not re-propose it: reformatting touches
  only envelope metadata outside the `ENC[]` payloads (proven — the fmt
  saga's two touched envelopes decrypt-verified fine), and decrypt
  verification after fmt is the guard. Only `*.enc.xml` is excluded
  today. A processed-envelope count drop after an excludes edit is
  evidence of over-exclusion, not of a fix.
- **Don't decrypt to a plaintext file and edit that.** The plaintext either gets
  committed by accident or left on disk. Always `sops -e -i` or edit through
  `sops` so the only on-disk artifact is the encrypted file.
- **Adding a recipient is safe; removing one is not, unless you verified no live
  consumer needs it.** A host whose key you removed from a shared secret can no
  longer decrypt it after the next rollout — and that host may be the one you
  are on, with no backup key.
- **A file that decrypts locally can still fail on the target.** Local `sops -d`
  can succeed with a key you hold while the target host, which holds a different
  key, fails — because the `sops` metadata block doesn't list the target's
  recipient. Check the recipient set, not just local decrypt.
- **`.enc.env` deletion is a consumer-side change, not just a file edit.** The
  secret file dropping a key does not remove the key from the units that
  reference it; those units must be updated in the same unit of work.
- **sops cannot always decrypt from stdin in every configuration.** When a
  consumer expects a path and you hand it a stream, the plumbing breaks. Prefer
  path-based edits and let `sops-nix` materialize the decrypted path; don't
  refactor a `sopsFile` consumer to read from stdin without testing the target.
- **Direnv flakes and sops creation rules don't mix trivially.** If the repo's
  `.envrc` or a flake-driven dev shell tries to set up sops creation rules, the
  encrypted file's own metadata governs re-encryption — not the dev-shell
  wiring. Don't assume a dev-shell setup step re-encrypts correctly; verify with
  `sops -d` after.
- **fleet render: the devenv `sops` wrapper forces a single recipient.** Always
  locate and use the unwrapped `/nix/store/*-sops-*/bin/sops` binary and pass
  the fleet age recipients exactly once. See `references/sops-manifests.md`.
- **Renamed/extension-less files defeat sops format sniffing.** Decrypting
  `file.enc.yaml.new` (any non-canonical extension) with format flags omitted
  yields EMPTY output with exit 0 — a validation that silently "passes" on
  garbage. Pass `--input-type`/`--output-type` explicitly on every
  decrypt/encrypt of a renamed intermediate, and never suppress stderr on a
  validation decrypt: a pipe's rc comes from its LAST command, so `sops -d f |
  jq` reports success even when sops emitted nothing.
- **Keep the plaintext purge a standalone command.** Batching copy+verify+`rm`
  of plaintext intermediates into one shell line gets approval-blocked as one
  unit — a denial then strands every artifact AND blocks the harmless copy. Copy
  and verify in their own call; issue the `rm` of the named /tmp files alone; on
  denial, halt and enumerate the stranded artifacts for the user instead of
  retrying.

## Verification

```bash
# decrypts cleanly
sops --decrypt secrets/<host>.enc.yaml >/dev/null && echo ok

# no plaintext secret file accidentally on disk
git status --porcelain secrets/ | grep -v '\.enc\.'

# staged diff is only the encrypted file(s) + their plumbing
jj diff --git | grep -E '^diff --git a/.*\.enc'
```

## See also

- `sks-commit` — commit style with the org co-author trailer (org
  value in `references/shikanime.md`).
- `sks-dev` — branch / push / landing discipline.
- `references/sops-manifests.md` — the fleet render layer: recipient
  keys, devenv wrapper trap, INI store rules, the `formatForPath`
  binary-store trap, and the `;` corruption.
- `references/plaintext-exposure-audit.md` — verify plaintext-leak
  reports and hand off remediation in the correct order.
- `references/authelia-oidc-gate.md` — gate a tailnet service behind
  the house authelia SSO.
- `references/envelope-rebuild.md` — rebuild dead or revived envelopes
  from their upstream sources.
- `sks-pr` — open the PR from the pushed bookmark.
- `sks-review` — review a secret-swap PR before approving.
- `sks-delegate` — isolate this unit in a fresh jj workspace before editing.
