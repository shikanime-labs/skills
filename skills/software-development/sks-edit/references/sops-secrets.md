# sops Secret Editing

Edit sops-encrypted files (`*.enc.yaml`, `*.enc.env`, `*.enc.conf`) in the
org repo without losing encryption coverage or corrupting the wire format
so `sops-nix` / Flux can still consume it on the target.

For org-specific conventions (repo names, recipient keys, commit trailers),
read `references/sops-secrets.md` when operating in a shikanime org.

## When to Use

- A task reaches for a `secrets/*.enc.*` or any `.enc.*` file in the org
  repo — most often the fleet-config repo (per-host
  `secrets/<host>.enc.yaml`) or the render repo (fleet `*.enc.env` /
  `*.enc.conf`). Concrete repos: `references/sops-secrets.md`.
- The diff is a secret-value change, a key add/remove, or a structural edit to
  an encrypted file.
- You must verify the file still decrypts and still carries the right recipient
  set after the edit.
- You are adding or editing encrypted values (a new `.enc.env` file, an OIDC
  client registration) and a fleet-held key decrypts the target.
- You are gating a service behind the house authelia OIDC — full recipe in
  `references/sops-secrets.md`.
- You are auditing `.enc.*` files for plaintext leakage (public-repo exposure
  triage): `references/sops-secrets.md`.
- `sops` cannot decrypt the target and the desired change is a NON-secret
  value consumed by a k8s container — see "When decrypt is blocked" below.

Don't use for: editing the Nix module or kustomization that *references* a
secret path (`sopsFile = ...`, `secretGenerator` key) — that is ordinary Nix /
YAML, no sops toolchain involved. Use `sks-dev` for the surrounding PR/landing
lifecycle.

## What changes between repos

The sops toolchain is the same; the recipient set, file shape, and consuming
side differ. Concrete org repos and recipient key names live in
`references/sops-secrets.md`.

- **fleet-config** — `secrets/<host>.enc.yaml`, per-host age key,
  consumed by `sops-nix` on that host.
- **render** — `*.enc.env` / `*.enc.conf`, multiple fleet age
  recipients, consumed by Flux `sops` decrypt at reconcile time.

Neither repo carries a `.sops.yaml`; recipients live only in each file's
own metadata.

The generic edit flow below covers both. The fleet render layer — exact
recipient keys, the devenv `sops` wrapper trap, INI store rules, the
`formatForPath` binary-store trap, and the `;` corruption — lives in
`references/sops-secrets.md`; read it when the target is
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
  `references/sops-secrets.md`) and the unwrapped
  `/nix/store/*-sops-*/bin/sops` binary — the devenv `sops` alias is
  wrapped and forces a single recipient, breaking Flux. Full recipe in
  `references/sops-secrets.md`.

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
`references/sops-secrets.md` — the devenv wrapper and the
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
  `references/sops-secrets.md`.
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
   works too). Recipe: `references/sops-secrets.md`.

3. Commit per `sks-commit` with the Automata co-author trailer (value in
   `references/sops-secrets.md`). A secret edit
   often pairs with a module edit (`sopsFile` path, template, systemd unit that
   reads the decrypted path) — keep them in the same commit when they are one
   logical change, not a secret commit followed by a plumbing commit that lands
   later and leaves the host between states.

4. treefmt processing `.enc.*` envelopes is intended: do not widen the
   global excludes to `*.enc.*`, and decrypt-verify after any fmt run.
   Never run a formatter across a checkout that has a dirty secret file.
   The full rule and its evidence are in the treefmt pitfall below.

## When decrypt is blocked: override on the consumer

The validated consumer-override alternative when no local key
is a recipient: `references/sops-secrets.md` —
load when decrypt is blocked and the goal is a non-secret
value change.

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
  client anatomy in `references/sops-secrets.md`.

## Envelope health audit

Wire-shape classification, the per-repo key topology, and the
subprocess quoting trap: `references/sops-secrets.md`
— load when a fleet key fails (rc=128) or metadata looks off.

## Plaintext-exposure audits

When verifying a report that plaintext secrets sit inside `.enc.*` files (sops
leaves regex-unmatched keys in cleartext by design, so ENC siblings coexist with
plaintext siblings), use `references/sops-secrets.md`:
classify ENC-vs-plaintext BEFORE masking values, diff the file's footer
`sops.encrypted_regex` against the current creation rule (widening a rule does
nothing retroactively — a mismatch means the file needs re-encryption, not a
rule fix), and hand off remediation rotate-first: git history keeps plaintext
forever, so rotation is mandatory even after the file is properly encrypted.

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
`references/sops-secrets.md`.

## Pitfalls

- **`nix fmt` / treefmt processing `.enc.*` envelopes is INTENDED (operator
  decision, manifests#3644 declined).** Do not widen the global excludes to
  `*.enc.*` and do not re-propose it: reformatting touches only envelope
  metadata outside the `ENC[]` payloads (proven — the fmt saga's two touched
  envelopes decrypt-verified fine), and decrypt verification after fmt is the
  guard. Only `*.enc.xml` is excluded today. A processed-envelope count drop
  after an excludes edit is evidence of over-exclusion, not of a fix. - **Don't
  decrypt to a plaintext file and edit that.** The plaintext either gets
  committed by accident or left on disk. Always `sops -e -i` or edit through
  `sops` so the only on-disk artifact is the encrypted file. - **Adding a
  recipient is safe; removing one is not, unless you verified no live consumer
  needs it.** A host whose key you removed from a shared secret can no longer
  decrypt it after the next rollout — and that host may be the one you are on,
  with no backup key. - **A file that decrypts locally can still fail on the
  target.** Local `sops -d` can succeed with a key you hold while the target
  host, which holds a different key, fails — because the `sops` metadata block
  doesn't list the target's recipient. Check the recipient set, not just local
  decrypt. - **`.enc.env` deletion is a consumer-side change, not just a file
  edit.** The secret file dropping a key does not remove the key from the units
  that reference it; those units must be updated in the same unit of work. -
  **sops cannot always decrypt from stdin in every configuration.** When a
  consumer expects a path and you hand it a stream, the plumbing breaks. Prefer
  path-based edits and let `sops-nix` materialize the decrypted path; don't
  refactor a `sopsFile` consumer to read from stdin without testing the target.
  - **Direnv flakes and sops creation rules don't mix trivially.** If the repo's
  `.envrc` or a flake-driven dev shell tries to set up sops creation rules, the
  encrypted file's own metadata governs re-encryption — not the dev-shell
  wiring. Don't assume a dev-shell setup step re-encrypts correctly; verify with
  `sops -d` after. - **fleet render: the devenv `sops` wrapper forces a single
  recipient.** Always locate and use the unwrapped
  `/nix/store/*-sops-*/bin/sops` binary and pass the fleet age recipients
  exactly once. See `references/sops-secrets.md`. -
  **Renamed/extension-less files defeat sops format sniffing.** Decrypting
  `file.enc.yaml.new` (any non-canonical extension) with format flags omitted
  yields EMPTY output with exit 0 — a validation that silently "passes" on
  garbage. Pass `--input-type`/`--output-type` explicitly on every
  decrypt/encrypt of a renamed intermediate, and never suppress stderr on a
  validation decrypt: a pipe's rc comes from its LAST command, so `sops -d f |
  jq` reports success even when sops emitted nothing. - **Keep the plaintext
  purge a standalone command.** Batching copy+verify+`rm` of plaintext
  intermediates into one shell line gets approval-blocked as one unit — a denial
  then strands every artifact AND blocks the harmless copy. Copy and verify in
  their own call; issue the `rm` of the named /tmp files alone; on denial, halt
  and enumerate the stranded artifacts for the user instead of retrying.

## Verification

```bash
# checks: decrypts cleanly
sops --decrypt secrets/<host>.enc.yaml >/dev/null && echo ok

# no plaintext secret file accidentally on disk
git status --porcelain secrets/ | grep -v '\.enc\.'

# staged diff is only the encrypted file(s) + their plumbing
jj diff --git | grep -E '^diff --git a/.*\.enc'
```

## See also

- `sks-commit` — commit style with the Automata co-author trailer (value in
  `references/sops-secrets.md`). - `sks-dev` — branch / push / landing
  discipline. - `references/sops-secrets.md` — the fleet render
  layer: recipient keys, devenv wrapper trap, INI store rules, the
  `formatForPath` binary-store trap, and the `;` corruption.
- `references/sops-secrets.md` — verify
  plaintext-leak reports and hand off remediation in the correct order.
- `references/sops-secrets.md` — gate a tailnet
  service behind the house authelia SSO. -
  `references/sops-secrets.md` — rebuild dead or revived
  envelopes from their upstream sources. - `sks-pr` — open the PR from the
  pushed bookmark. - `sks-review` — review a secret-swap PR before approving. -
  `sks-delegate` — isolate this unit in a fresh jj workspace before editing.

## Shikanime Org Conventions

Load when operating in a shikanime org (shikanime-labs / shikanime-studio):
concrete repos, paths, and recipient specifics.

## sops repos and recipients

- Fleet-config repo: `shikanime-labs/machines` — per-host
  `secrets/<host>.enc.yaml`, per-host age key, consumed by `sops-nix`;
  no repo `.sops.yaml`. Per-host files carry `sops_age__*-*` entries for
  that host's key; `nix develop` carries `sops`.
- Render repo: `shikanime-labs/manifests` — fleet `*.enc.env` /
  `*.enc.conf`, THREE fleet age recipients (telsha / nixtar / nishir),
  consumed by Flux `sops` decrypt at reconcile time; no repo
  `.sops.yaml`.

## Commit trailers

Org co-author trailer on commits (see `sks-commit`):
`Co-authored-by: Automata <automata@shikanime.studio>`.

## Authelia OIDC Gate for a Tailnet Service

Recipe for gating a `*.i.shikanime.studio` service behind the house authelia
SSO. Ship ALL FOUR pieces in one PR — every missing piece renders clean and
only fails at runtime.

## Pieces (one PR)

1. `securitypolicy.yaml` in the service's tailnet overlay.
2. The overlay `kustomization.yaml`: a `resources` entry for the new file AND
   a `secretGenerator` whose `name` equals the SecurityPolicy's
   `clientSecret.name` (house pattern: `<app>-oidc-client`, envs pointing at
   `<app>-oidc-client/.enc.env`).
3. `<app>-oidc-client/.enc.env` — key `client-secret`, encrypted with rule
   `^(client-secret)$` and the three fleet recipients (telsha / nixtar /
   nishir; nishir is the Flux key that decrypts at deploy).
4. The authelia `configuration.enc.yaml`: append the client to
   `identity_providers.oidc.clients` (reject a duplicate `client_id` first).

## SecurityPolicy shape

```yaml
apiVersion: gateway.envoyproxy.io/v1alpha1
kind: SecurityPolicy
metadata:
  name: <app>-oidc-client
  namespace: shikanime
spec:
  targetRefs:
    - name: <app>            # the app's HTTPRoute
      kind: HTTPRoute
      group: gateway.networking.k8s.io
  oidc:
    provider:
      issuer: https://accounts.i.shikanime.studio
    clientID: <app>
    clientSecret:
      name: <app>-oidc-client
    redirectURL: https://<app>.i.shikanime.studio/oauth2/callback
    logoutPath: /oauth2/logout
    scopes: [openid, profile]
    cookieDomain: i.shikanime.studio
    jwt:
      extractFrom:
        headers: [X-Id-Token]
      remoteJWKS:
        uri: https://accounts.i.shikanime.studio/jwks.json
      audiences: [<app>]
      claimToHeaders:
        - claim: preferred_username
          header: X-WEBAUTH-USER
```

In-repo references: the copyparty overlay's `securitypolicy.yaml` is the
full-featured template (cookie + jwt blocks); the qbittorrent one is the
minimal form. Copy the closest and edit.

Why the extra blocks are not optional decoration:

- `cookieDomain` scoped to the PARENT domain — host-scoped cookies do not
  survive the authelia redirect round-trip and the user lands in an
  `oauth.missing_credentials` loop.
- `jwt.extractFrom.headers [X-Id-Token]` — the default Bearer-in-Authorization
  extraction reads empty on browser requests and every call rejects with
  "Jwt is missing".

## Authelia client entry

```yaml
- authorization_policy: one_factor
  client_id: <app>
  client_name: <App>
  client_secret: $pbkdf2-sha512$310000$<salt>$<digest>
  consent_mode: implicit
  redirect_uris: [https://<app>.i.shikanime.studio/oauth2/callback]
  scopes: [openid, profile]
```

The hash format is exact: `$pbkdf2-sha512$310000$<UNPADDED b64 of a 16-byte
salt>$<UNPADDED b64 of the 64-byte digest>` — parts are 22 and 86 chars.
Every sibling client uses these parameters; match byte-for-byte instead of
trusting a lenient decoder:

```python
salt = secrets.token_bytes(16)
digest = hashlib.pbkdf2_hmac("sha512", pw.encode(), salt, 310000, dklen=64)
b64 = lambda b: base64.b64encode(b).decode().rstrip("=")
hashed = "$pbkdf2-sha512$310000$" + b64(salt) + "$" + b64(digest)
```

Register the client by decrypt-edit-reencrypt of the authelia envelope:
re-encrypt with the rule and recipients parsed from THAT file's own footer
(`encrypted_regex:` / `recipient:` under the YAML `sops:` block — env-style
footer keys match nothing there), JSON intermediate with
`--input-type json --output-type yaml`, roundtrip-compare against the
intended plaintext, purge plaintext temps in their own command. Recover the
client secret for hashing by decrypting your own `.enc.env` in memory.

## Render verification (decoded, not literal)

`kubectl kustomize <overlay>`, then assert — rc=0 alone proves nothing,
kustomize does not validate cross-object references:

- SecurityPolicy doc present and targeting the app's HTTPRoute.
- The `<app>-oidc-client` Secret doc PRESENT (a forgotten `secretGenerator`
  stanza still renders clean).
- Secret `data` values are base64-encoded at render, so `ENC[` never appears
  literally — decode the value and assert the `ENC[AES256_GCM` prefix (or
  audit the source `.enc.env` directly).
- Every pre-existing doc still renders (compare doc count/kinds before vs
  after).

## Notes

- If the generated Secret name collides with another resource in the overlay,
  the house pattern is a `namereference.yaml` kustomize configuration (see the
  qbittorrent overlay).
- An HTTPRoute-targeted SecurityPolicy gates the HTTPS GUI path only —
  TCPRoute/UDPRoute listeners stay outside the OIDC gate.

## Plaintext-Exposure Audit in sops-Wrapped Files

Use when an issue or report claims plaintext secrets inside `.enc.*` files —
especially in a public repo. Goal: verify live, root-cause the encryption gap,
and hand off remediation in the correct order, without ever printing a secret
value.

## Procedure

1. **Confirm exposure surface.** `gh repo view <o>/<r> --json visibility` —
   PUBLIC means world-readable; PRIVATE still means every repo member saw it.

2. **Enumerate targets.** `git ls-tree -r --name-only origin/main |
   grep -E '\.enc\.(yaml|yml|env|conf)$'` (or the paths the report names).
   Read content with `git show origin/main:<path>` — audit what is on the
   default branch, not a stale worktree.

3. **Classify each secret-looking key line BEFORE masking.** Parse
   `key: value`; value starting with `ENC[` = encrypted (safe), otherwise
   plaintext — record line number, key, and value LENGTH only. Also scan for
   `BEGIN PRIVATE KEY` PEM markers. Masking/redacting values before this
   classification destroys the ENC-vs-plaintext signal (the mask regex eats
   the `ENC[` prefix too). Never print values anywhere, including in the
   report comment.

4. **Root-cause the gap — two distinct bugs, check both:**
   - *Stale encryption:* the file's footer `sops.encrypted_regex` differs
     from the current creation rule (flake devenv `sops.settings` rules /
     `.sops.yaml`). The file was committed under the old rule and never
     re-encrypted; the current rule already covers the field. Fix =
     re-encrypt the file (rule change alone does nothing retroactively).
   - *Rule gap:* the current creation rule itself omits the key (compare
     regex alternatives against the leaking key name). Fix = widen the rule —
     that config is plaintext and safe to PR without touching secrets.

5. **Exposure window.** `git log --diff-filter=A --format='%ai %h' -- <path>`
   gives the first commit that landed the file (a squashed-import repo shows
   the import date — treat the whole history as exposed from that date).
   History retains the plaintext even after the fix, so rotation is mandatory,
   not optional.

6. **Remediation order (state it in this order):**
   1. Rotate every exposed secret, including cross-service pairs (OIDC
      client_secret rotated on BOTH provider and client) and anything derived
      (tokens signed by an exposed JWKS are forgeable until rolled over with
      overlap).
   2. Widen the creation rule if it has the gap.
   3. Re-encrypt the file with the corrected rule and the FULL recipient set
      taken from the file's own footer (the recipient rules in SKILL.md).
   4. Verify: `sops -d` roundtrip, then the consuming side (Flux decrypt /
      sops-nix activation) rolls healthy.

   Rotation needs the live values and a recipient age key. If the agent is not
   a recipient, stop there and hand the operator the ordered list — never
   guess keys.

7. **Escalation bookkeeping** (public-repo plaintext = P0): label `risk:high`
   via REST (`gh api -X POST repos/<o>/<r>/issues/<N>/labels
   -f "labels[]=<name>"` — `gh issue edit --add-label` can silently no-op),
   board card Priority→P0 + Status→In progress, and one evidence comment with
   file paths, line numbers, value lengths, the root cause, and the
   remediation order — zero secret values.

### Pitfalls

- A file that is sops-wrapped is NOT proof it is encrypted: sops leaves
  regex-unmatched keys in cleartext by design, so `ENC[...]` siblings can sit
  beside plaintext siblings in the same file.
- Do not trust the creation rule as evidence of coverage — always diff
  against the file's own footer regex; the footer is what actually ran.
- Do not open a public PR that quotes even a prefix of an exposed value;
  lengths and line numbers are enough for the operator to locate and rotate.

## sops on the Manifests Repo: Recipients, INI Store, Flux Traps

Scoped to `shikanime-labs/manifests` secrets (`*.enc.env`, `*.enc.yaml`,
`*.enc.conf`). The generic sops edit recipe lives in the
`sops-encrypted-yaml-edit` skill; this file is the manifests-fleet layer.

## Recipient discipline

Secrets are encrypted to the THREE fleet age recipients (telsha / nixtar /
nishir). Flux decrypts fine with this set. The devenv `sops` wrapper /
`devlib:sops:updatekeys` re-encrypt to the WRONG recipients and BREAK Flux —
use the unwrapped binary and the exact list below.

```bash
SOPS_AGE_KEY="$HOME/.config/sops/age/keys.txt" sops decrypt <file> > /tmp/plain.env
unset SOPS_AGE_KEY SOPS_AGE_KEY_FILE          # wrapper must not re-add wrong recipients
# three fleet age recipients, comma-joined; pass EXACTLY ONCE
R1='age17q5ljstyzkvqtejwfnyf5jvqduars2yauw7vtgu5fcf54tm2jf0sspvt3c'
R2='age1x9v4ps90txy9mk4392uya93tyzx40te4dvns4chg5s6q8mfy03ns74jpay'
R3='age1f4yuh4j3gqafjduusfpxz3na9xtwth9s6gznq043mfex0zglp5jqkkdm64'
/nix/store/*-sops-*/bin/sops encrypt --age "$R1,$R2,$R3" \
  /tmp/plain.env > /tmp/plain.env.new
# roundtrip-validate BEFORE replacing; live ciphertext survives any failure
SOPS_AGE_KEY="$HOME/.config/sops/age/keys.txt" sops decrypt /tmp/plain.env.new \
  | cmp -s - /tmp/plain.env && mv /tmp/plain.env.new <file>
rm -f /tmp/plain.env
```

- Locate the unwrapped binary via `/nix/store/*-sops-*/bin/sops` — the
  devenv `sops` alias is wrapped and forces a single recipient, ignoring
  `--age`.
- `--age` repeated collapses to the LAST value in this sops build — pass
  EXACTLY ONE `--age` (the comma-joined three).
- No repo `.sops.yaml` (user directive) — recipients live only in ciphertext
  metadata. sops auto-grows the file: an all-plaintext `--age` encrypt
  without a matching creation rule encrypts EVERY key and adds its own mac.
  To apply repo rules without devenv, copy the exact rule from `flake.nix`
  into a scratch `.sops.yaml` and encrypt in place at a matching path.
- Rules match the INPUT path — encrypt in-repo, never copy plaintext from
  /tmp to a non-matching path (skill: `sops-encrypted-yaml-edit`).
- Validate before pushing: local `sops decrypt` succeeds AND
  `kustomize build <overlay>` exits 0 (rendered Secret name matches the
  HelmRelease / BSP `valuesFrom.name` via the overlay `namereference`
  rewrite).

## Changing ONE key: `sops set`, never decrypt-reencrypt

For a change to one or a few existing keys, do not round-trip through
plaintext and a hand-typed recipient list — the recipe above is for files
that must be re-encrypted wholesale. `sops set` edits the ciphertext in
place and leaves every other value and the recipient list untouched:

```bash
cp <file>.enc.yaml /tmp/before.enc.yaml
sops set <file>.enc.yaml '["oauth"]["tokenEndpointAuthMethod"]' '"client_secret_basic"'
sops -d <file>.enc.yaml >/dev/null; echo "decrypt+MAC rc=$?"
```

The new value travels inside a JSON document, so quote a scalar as a JSON
string (`'"value"'`). Prove the edit stayed scoped instead of trusting it:
decrypt both copies and diff the plaintext (exactly the intended lines),
and confirm every other `ENC[...]` value plus the age recipient list are
byte-identical between the two files. A diff of the raw ciphertext proves
nothing — the `lastmodified` stamp and the file-level MAC always change.

Prove the decrypt check is real before relying on it: copy the file, swap
one character inside a `MAC` value, and confirm the copy fails to decrypt.
A decrypt that succeeds on a corrupted MAC shows the check is inert.

Read the exact enum string the consumer expects from that consumer's own
source at the deployed version before writing it — defaults and accepted
values drift between releases.

### A changed Secret does not reach a boot-time reader by itself

Editing a Secret changes what the next pod reads, not what the running
process uses. Before calling a config change a fix, establish how the
consumer picks it up:

- A Deployment or StatefulSet whose pod template references the Secret by
  a content-hashed name rolls on every data change — kustomize rewrites the
  reference when the hash changes.
- `disableNameSuffixHash: true` on the generator pins the name, so nothing
  in the pod template changes and no roll happens. Dropping that option is
  the durable trigger: later edits roll without a manual restart. A
  `restartedAt` or checksum annotation is the weaker alternative — it needs
  a bump on every edit and silently stops firing.
- Before dropping the option, read every reference to the Secret name:
  kustomize rewrites references it can see, but prose in a README and any
  name written outside the render keep the fixed name.
- A consumer that reads its config file only at boot cannot be updated by
  editing the mounted file; the pod must be replaced.

Check the roll is safe before merging: a StatefulSet with
`podManagementPolicy: OrderedReady` and one replica removes the old pod
before the replacement exists, so Flux pruning the old Secret in the same
reconcile cannot hit a live pod. With several replicas or `Parallel`, verify
the replacement is fully ready before the old name disappears.

## Flux emit-format trap (extension-driven, verified PR #2157)

Flux decrypts a Secret field when the data contains a format marker
(`[sops]` for INI), but picks the OUTPUT format from the SECRET DATA KEY
EXTENSION via `formatForPath` (kustomize-controller internal/decryptor):
`.ini` → ini; unrecognized extensions (`.conf`, `.txt`, bare names) →
BINARY store → decrypt fails with `error emitting binary store: no binary
data found in tree` REGARDLESS of file content.

Fix: rename the kustomization `secretGenerator` key to a `.ini` suffix
(`qBittorrent.ini=qbittorrent/qBittorrent.enc.conf`) and project the runtime
filename back via Secret volume `items:` (`key: qBittorrent.ini`, `path:
qBittorrent.conf`) — the app keeps its real config filename.

Diagnose live:
`kubectl get kustomization <k> -o jsonpath='{.status.conditions}'` —
decryption failures show Ready=False + `BuildFailed` events, and
`lastAppliedRevision` lagging `lastAttemptedRevision` means the app has NOT
reconciled since the breakage (stale live config).

## INI store rules (symmetric, extension-driven)

- INI files (qBittorrent `config.enc.conf`, PR 2133): pass
  `--input-type ini --output-type ini` on encrypt AND on decrypt — the
  flags are SYMMETRIC. One-sided flags silently round-trip through the JSON
  store and emit `"DEFAULT": {}` JSON a QSettings app cannot parse.
- Decrypt ini OUTPUT still needs `--output-type ini`; the JSON default
  errors "error emitting binary store".
- Verify round-trips with `decrypt --output-type json` (true store view),
  never by eyeballing ini output.
- Keys containing a literal backslash (qBittorrent `WebUI\Password_PBKDF2`)
  need the regex `\\` in `encrypted_regex` — FOUR backslashes in a Nix
  double-quoted string. Compute escape counts, never eyeball.

## PARMENIDES RULE — the sops INI store corrupts `;`

Its parser treats a `;` as a line continuation: any plaintext value
containing one gets split at the `;` and the store rejoins the halves with a
NEWLINE (verified empirically: `"a;b"` stores as `"a\nb"`; Qt quotes and
backslash-escapes do NOT survive; re-verified on sops 3.13.3, PR #2155).
If a live config key carries `;` (qBittorrent `WebUI\ServerDomains`), TWO
lossless forms exist:

1. Ciphertext: add the key to `encrypted_regex` (base64 has no `;`).
2. BACKTICK-quote the value in the plaintext (`key = \`"a; b"\``):
   go-ini treats backtick-quoted values as RAW — the `;` survives encrypt
   AND decrypt intact, store stays INI. Double quotes and `\;` split;
   backticks are the only inline quoting that holds.

## Pull-the-live-config pattern (user directive)

Seed from the live pod and keep live values in the seed — the seed IS the
GitOps source; restart converges the PVC to Git, so rotations land via the
repo, never via the WebUI. Verify the pull byte-for-byte after Qt-quote
normalization (strip surrounding `"`): a diff of quoted vs unquoted strings
is normal; a length mismatch minus the quotes is real drift.

## Recipient Coverage Audit for a Shared Secret File

Loaded by `sks-edit` when verifying a SHARED `.enc.*`
file lists every consumer host's recipient. The per-file checks (decrypts,
recipient set present) live in the main flow.

## Diff procedure

Derive each consumer host's age recipient from its ssh host key and diff
against the ciphertext's own recipient list:

```bash
for h in <hosts>; do
  ssh-keyscan -t ed25519 "$h" 2>/dev/null | grep -v '^#' \
    | ssh-to-age
done | sort -u > /tmp/want
grep -o 'recipient: age1[0-9a-z]*' secrets/<shared>.enc.yaml \
  | awk '{print $2}' | sort -u > /tmp/got
diff /tmp/want /tmp/got   # empty = every consumer can decrypt
```

### Notes

An offline host's known_hosts entry works as the ssh host key source too.
A non-empty diff names the host whose recipient is missing from the file.

## Decrypt-Blocked Override

Consumer override for when no local key decrypts a render-repo
secret. Load when the BLOCKED-on-decrypt stop fires and the goal
is a non-secret value change.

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

## Envelope Health Audit

Wire-shape classification and key-topology checks. Load when a
fleet key fails (rc=128), metadata looks off, or an envelope must
be classified before any edit.

- Classify an envelope from its wire shape before touching it: ENC values WITH a
  sops footer (mac/recipients/regex) are healthy; ENC values with NO sops
  metadata are cryptographically dead — no key anywhere decrypts them, repair is
  impossible, rebuild from the upstream source (`references/sops-
  secrets/envelope-rebuild.md`). Metadata present but a valid fleet key still
  failing (rc=128) means that key is not a recipient — try the other fleet key
  sources before declaring the file blocked. Report the audit as "<N> of <N>
  secrets decrypted". - Key-source mapping: automata's mounted `/var/lib/sops-
  nix/key.txt` opens MACHINES envelopes only; MANIFESTS envelopes decrypt with
  the flux key from ashira (`ssh root@ashira` → `kubectl -n flux-system get
  secret sops-age`). A rc=128 against a same-recipient envelope with the wrong
  key is operator error, not drift — derive which key fits before diagnosing. -
  Retrieving the flux key from a python subprocess: the jsonpath MUST be single-
  quoted (`-o jsonpath='{.data.age\.agekey}'`). Subprocess argv passes the bare
  `\.` through, remote bash collapses it to `.`, jsonpath splits `age.agekey` at
  the dot and kubectl silently returns EMPTY stdout (rc=0) — a 0-length key
  means quoting, not RBAC. - Key topology is per-repo, not global: a host's
  mounted key file (`SOPS_AGE_KEY_FILE`) opens that host's machines-repo bundle;
  the render repo opens with the flux key fetched from a control-plane node. A
  key that decrypts one repo proves nothing about another. - sops env-format
  metadata keys all start `sops_`; filter them from plaintext views with `grep
  -v '^sops'` and strip the same prefix before any consumer that must not see
  metadata.

## Rebuilding sops Envelopes from Upstream Sources

Use when an envelope is cryptographically dead (ENC values with no sops
metadata — no key anywhere decrypts it, repair is impossible) or when a
revived branch needs its secret bundles regenerated from scratch. Never
rebuild from a dead or undecryptable envelope file — always from the
upstream source.

### Procedure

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
