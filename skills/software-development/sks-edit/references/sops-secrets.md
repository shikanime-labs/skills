# sops Secret Editing

Edit sops-encrypted files (`*.enc.*`) without losing encryption coverage,
printing a secret, or breaking the format that sops-nix or Flux consumes. The
Nix module or kustomization that references a secret path is ordinary Nix or
YAML (`references/nix.md`, `references/kubernetes-manifests.md`). The PR and
landing around it belong to `sks-commit`, `sks-pr` and `sks-dev`.

## Contents

- Rules
- Which file, which key, which format
- Workflow
- Changing ONE key: `sops set`, never decrypt-reencrypt
- A changed Secret does not reach a boot-time reader by itself
- INI files corrupt `;`
- When decrypt is blocked: override on the consumer
- Recipient coverage of a shared file
- Envelope health audit
- Authelia OIDC gate for a tailnet service
- Plaintext-exposure audit
- Rebuilding sops envelopes from upstream sources
- Pitfalls
- Verification

## Rules

- **Never print a decrypted value.** Not to a terminal, a log, a diff or an
  agent transcript, all of which are stored. Send a decrypt check to
  `/dev/null`; compare with `cmp -s` or by key name and value length. A value
  that was printed is exposed: say which one, and that it needs rotation.
- **Never leave plaintext on disk, and never commit it.** The encrypted file is
  the artifact to keep. When a tool needs a file, use a 0600 temp file and purge
  it in its own command.
- **Least privilege.** Each host or role decrypts only what it needs, so split
  files by host or role instead of adding recipients to a shared one. An
  operator's key lives in the file of its own host.
- **Encrypt what is sensitive, and only that.** Email addresses count as
  sensitive. A setting that is not secret belongs in a plain file.
- **Take recipients from the repo's creation rules**, never from memory, a
  document or an old file.

## Which file, which key, which format

| Repo class | Files | Consumer | Creation rules |
| --- | --- | --- | --- |
| fleet-config (`shikanime-labs/machines`) | `secrets/<host>.enc.yaml`, per role under `secrets/<cluster>/` | sops-nix on that host | `modules/flake/devenv.nix` |
| render (`shikanime-labs/manifests`) | `*.enc.env`, `*.enc.yaml`, `<name>.<ext>.enc.json` | Flux, at reconcile time | `flake.nix` |

There is no committed `.sops.yaml`: the dev shell supplies the rules from those
files. A file's own metadata governs a later edit, so a changed rule does
nothing until the file is encrypted again.

- **A type sops does not know** (TOML, XML, PEM, `.conf`) is encrypted whole
  and named `<name>.<ext>.enc.json`. Pass `--input-type binary --output-type
  binary` by hand: sops guesses JSON from the name and prints a
  `{"data": …}` wrapper otherwise.
- **Flux picks the output format from the Secret's data key**, not from the file
  name. Map the file to its original name in `secretGenerator`
  (`himalaya.toml=…/himalaya.toml.enc.json`). A file kept in the INI store
  needs a key that ends in `.ini`; under another key, Flux fails with `error
  emitting binary store: no binary data found in tree`.
- **An `encrypted_regex` leaves every name it does not match in plaintext.**
  Read it before you add a key.
- **`.enc.env` and `.enc.ini` are not YAML.** They are flat lines, their
  metadata keys start with `sops_`, and the YAML form carries a `sops:` block.
  Parse each with its own shape. For INI pass `--input-type ini --output-type
  ini` on encrypt AND decrypt; one-sided flags go through the JSON store.

## Workflow

1. **Inspect without decrypting to the screen.**

   ```bash
   sops --decrypt <file> > /dev/null && echo decrypts || echo BLOCKED
   grep -oE 'age1[0-9a-z]{58}' <file> | sort -u     # recipients
   grep -E 'encrypted_regex' <file>
   ```

   No key decrypts it: report `BLOCKED: sops cannot decrypt <path>` and stop,
   except for the consumer override below.

2. **Edit through sops, not a plain editor.** One or a few keys: `sops set`
   (next section). Structure: `sops <file>` in an editor. A new file: write it
   at its final path in the dev shell, so that the matching rule applies, and
   encrypt it in place (`sops -e -i <file>`) before anything is staged.
   For a machine-made merge, go through JSON in a 0600 temp file and pass every
   `--input-type` and `--output-type` explicitly.

3. **Change recipients with care.** Adding one is the safe direction. Removing
   one from a file still in use by another host is an availability bug, not
   cleanup, so the new set must be a superset for every live consumer. A new
   reader of a shared file is first a question of splitting that file.

4. **Move the plumbing in the same commit.** In the fleet-config repo that is
   `sops.defaultSopsFile` or `sopsFile`, and `sops.templates.*`; read a
   template's values through `config.sops.placeholder`. A secret with no
   consumer is dead storage, and a template with no secret fails at deploy.
   Deleting a key means updating every unit that reads it, since a missing
   variable reads as empty.

5. **Format, then verify.** sops writes an indentation that the format check
   rejects, so run `nix fmt` on the file after the edit. It touches only the
   metadata around the `ENC[]` payloads, and no exclude is needed for `.enc.*`
   files. Decrypt-check after it, and re-read the recipients.

6. **Check the consumer**, not just the local decrypt: `kustomize build` renders
   the Secret under the name the workload uses, and after landing Flux reads
   Ready at the new revision, or the host activates.
   Rendered values are base64: decode one and look for `ENC[AES256_GCM`. A clean
   exit proves no wiring, because kustomize does not check references.

## Changing ONE key: `sops set`, never decrypt-reencrypt

`sops set` edits the ciphertext in place and leaves every other value and the
recipient list untouched:

```bash
sops set <file>.enc.yaml '["oauth"]["tokenEndpointAuthMethod"]' '"client_secret_basic"'
sops -d <file>.enc.yaml > /dev/null; echo "decrypt+MAC rc=$?"
```

Never put a secret on the command line, where the process list and the
transcript keep it: use `--value-stdin` or `--value-file`.

The new value travels inside a JSON document, so quote a scalar as a JSON
string (`'"value"'`). Prove the edit stayed scoped instead of trusting it:
decrypt both copies and diff the plaintext in memory, printing only the names
of the keys that differ, and confirm every other `ENC[...]` value plus the age
recipient list are byte-identical between the two files. A diff of the raw
ciphertext proves nothing — the `lastmodified` stamp and the file-level MAC
always change.

Prove the decrypt check is real before relying on it: copy the file, swap
one character inside a `MAC` value, and confirm the copy fails to decrypt.
A decrypt that succeeds on a corrupted MAC shows the check is inert.

Read the exact enum string the consumer expects from that consumer's own
source at the deployed version before writing it — defaults and accepted
values drift between releases.

## A changed Secret does not reach a boot-time reader by itself

Editing a Secret changes what the next pod reads, not what the running
process uses. Before calling a config change a fix, establish how the
consumer picks it up:

- A Deployment or StatefulSet whose pod template references the Secret by
  a content-hashed name rolls on every data change — kustomize rewrites the
  reference when the hash changes.
- `disableNameSuffixHash: true` on the generator pins the name, so nothing
  in the pod template changes and no roll happens. Dropping that option is
  the durable trigger (custom resources follow the hash through a
  `nameReference` entry): later edits roll without a manual restart. A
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

## INI files corrupt `;`

The parser of the sops INI store treats a `;` as a line continuation: any
plaintext value containing one gets split at the `;` and the store rejoins the
halves with a NEWLINE (verified empirically: `"a;b"` stores as `"a\nb"`; Qt
quotes and backslash-escapes do NOT survive; re-verified on sops 3.13.3,
PR #2155).

If a live config key carries `;` (qBittorrent `WebUI\ServerDomains`), TWO
lossless forms exist:

1. Ciphertext: add the key to `encrypted_regex` (base64 has no `;`).
2. BACKTICK-quote the value in the plaintext (`key = \`"a; b"\``):
   go-ini treats backtick-quoted values as RAW — the `;` survives encrypt
   AND decrypt intact, store stays INI. Double quotes and `\;` split;
   backticks are the only inline quoting that holds.

Keys with a literal backslash need `\\` in `encrypted_regex`, four in a Nix
double-quoted string. New files avoid both traps by using the binary form.

### When decrypt is blocked: override on the consumer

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

### Recipient coverage of a shared file

Derive each consumer host's age recipient from its declared ssh host key and
diff against the ciphertext's own recipient list. Never take the key from
`ssh-keyscan`: nothing proves who answered, and a wrong key becomes a reader of
the secret.

```bash
for h in <hosts>; do
  ssh-keygen -F "$h" -f /etc/ssh/ssh_known_hosts | grep -v '^#' \
    | ssh-to-age
done | sort -u > /tmp/want
grep -o 'recipient: age1[0-9a-z]*' secrets/<shared>.enc.yaml \
  | awk '{print $2}' | sort -u > /tmp/got
diff /tmp/want /tmp/got   # empty = every consumer can decrypt
```

This works for offline hosts too. A host with no output has no key in the
machines repo's `modules/lib/fleet.nix`: add it there first. A non-empty diff
names the host whose recipient is missing.

### Envelope health audit

- Classify an envelope from its wire shape before touching it: ENC values WITH
  a sops footer (mac/recipients/regex) are healthy; ENC values with NO sops
  metadata are cryptographically dead — no key anywhere decrypts them, repair
  is impossible, rebuild from the upstream source ("Rebuilding sops envelopes
  from upstream sources"). Metadata present but a valid fleet key still
  failing (rc=128) means that key is not a recipient — try the other fleet key
  sources before declaring the file blocked. Report the audit as "<N> of <N>
  secrets decrypted".
- Key-source mapping: automata's mounted `/var/lib/sops-nix/key.txt` opens
  MACHINES envelopes only; MANIFESTS envelopes decrypt with the flux key from
  ashira (`ssh root@ashira` → `kubectl -n flux-system get secret sops-age`). A
  rc=128 against a same-recipient envelope with the wrong key is operator
  error, not drift — derive which key fits before diagnosing.
- Retrieving the flux key from a python subprocess: the jsonpath MUST be
  single-quoted (`-o jsonpath='{.data.age\.agekey}'`). Subprocess argv passes
  the bare `\.` through, remote bash collapses it to `.`, jsonpath splits
  `age.agekey` at the dot and kubectl silently returns EMPTY stdout (rc=0) — a
  0-length key means quoting, not RBAC.
- Key topology is per-repo, not global: a host's mounted key file
  (`SOPS_AGE_KEY_FILE`) opens that host's machines-repo bundle; the render
  repo opens with the flux key fetched from a control-plane node. A key that
  decrypts one repo proves nothing about another.
- A raw `ENC[` count equals one per encrypted leaf PLUS 1 for the `mac:` footer.
- Encrypting identical values again keeps the Secret's data byte-identical, so
  pods do not restart.

### Authelia OIDC gate for a tailnet service

Recipe for gating a `*.i.shikanime.studio` service behind the house authelia
SSO. Ship ALL FOUR pieces in one PR — every missing piece renders clean and
only fails at runtime.

#### Pieces (one PR)

1. `securitypolicy.yaml` in the service's tailnet overlay.
2. The overlay `kustomization.yaml`: a `resources` entry for the new file AND
   a `secretGenerator` whose `name` equals the SecurityPolicy's
   `clientSecret.name` (house pattern: `<app>-oidc-client`, envs pointing at
   `<app>-oidc-client/.enc.env`).
3. `<app>-oidc-client/.enc.env` — key `client-secret`, encrypted with the
   repo's rule for its path.
4. The authelia `configuration.enc.yaml`: append the client to
   `identity_providers.oidc.clients` (reject a duplicate `client_id` first).

#### SecurityPolicy shape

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

#### Authelia client entry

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

Register the client in the authelia envelope with `sops set`, and recover the
client secret for hashing by decrypting your own `.enc.env` in memory.

#### Render verification (decoded, not literal)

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

#### Notes

- If the generated Secret name collides with another resource in the overlay,
  the house pattern is a `namereference.yaml` kustomize configuration.
- An HTTPRoute-targeted SecurityPolicy gates the HTTPS GUI path only —
  TCPRoute/UDPRoute listeners stay outside the OIDC gate.

### Plaintext-exposure audit

Use when an issue or report claims plaintext secrets inside `.enc.*` files —
especially in a public repo. Goal: verify live, root-cause the encryption gap,
and hand off remediation in the correct order, without ever printing a secret
value.

1. **Confirm exposure surface.** `gh repo view <o>/<r> --json visibility` —
   PUBLIC means world-readable; PRIVATE still means every repo member saw it.

2. **Enumerate targets.** `git ls-tree -r --name-only origin/main |
   grep -E '\.enc\.(yaml|yml|conf|env)$'` (or the paths the report names).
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
      taken from the file's own footer.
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

- A file that is sops-wrapped is NOT proof it is encrypted: sops leaves
  regex-unmatched keys in cleartext by design, so `ENC[...]` siblings can sit
  beside plaintext siblings in the same file.
- Do not trust the creation rule as evidence of coverage — always diff
  against the file's own footer regex; the footer is what actually ran.
- Do not open a public PR that quotes even a prefix of an exposed value;
  lengths and line numbers are enough for the operator to locate and rotate.

### Rebuilding sops envelopes from upstream sources

Use when an envelope is cryptographically dead (ENC values with no sops
metadata — no key anywhere decrypts it, repair is impossible) or when a
revived branch needs its secret bundles regenerated from scratch. Never
rebuild from a dead or undecryptable envelope file — always from the
upstream source.

1. Decrypt the upstream source bundles with the key that legitimately
   opens them (key topology: "Envelope
   health audit").
2. Compose each target envelope in memory from the decrypted material.
3. Blanket-encrypt every leaf to the recipients of the repo's rule; omit
   `--encrypted-regex` for all-secret files.
4. Assert `ENC` count == leaf count + 1 per file (the +1 is sops' own
   `mac:` footer, always ENC-wrapped).
5. Roundtrip-compare the decrypt against the composed plaintext before
   touching the working tree.
6. Purge the staging temp in its own standalone command.

#### Upstream sources for a HOST's bundle

The upstream source is the machines repo
(`secrets/<host>.enc.yaml`, `secrets/machine.enc.yaml`), which the host's
own mounted key
(`SOPS_AGE_KEY_FILE=/var/lib/sops-nix/key.txt`) decrypts.

The env composition literals (ports, hosts, peer rosters) live in the
machines nix profiles (`modules/nixos/profiles/*.nix` template blocks),
not in any prior render draft.

When the source is a config file inside a running pod, seed from the live file
once. After that the repo is the source, and a rotation lands through it, never
through the app's own settings page.

### Pitfalls

- **A file that decrypts locally can still fail on the target**, which holds
  another key. Check the recipient set, not just the local decrypt.
- **A renamed file defeats format sniffing.** Decrypting `file.enc.yaml.new`
  without format flags yields EMPTY output with exit 0. Pass
  `--input-type`/`--output-type`, keep stderr, and remember that a pipe's exit
  code comes from its LAST command.
- **Encrypting from stdin is refused** (`Error: no file specified`), and rules
  match the INPUT path: encrypt at the final path.
- **Keep the plaintext purge a standalone command.** Batched with the copy and
  the check, one denied approval blocks all three and strands the plaintext. On
  a denial, stop and list what is left.
- **`--age` repeated keeps only the last value.** Prefer the rule; by hand, pass
  one comma-joined list and read the recipients back.

### Verification

```bash
sops --decrypt <file> > /dev/null && echo ok
git status --porcelain secrets/ | grep -v '\.enc\.'    # no plaintext file
git diff --cached --name-only                          # secret plus its plumbing
```
