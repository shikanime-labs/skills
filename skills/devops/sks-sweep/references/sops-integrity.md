# Sops Integrity Sweep

The at-rest half of the sops-integrity class (manifests#3450): depth-1
clone each fleet manifest repo and scan every `*.enc.*` file for
plaintext secret-shaped values. Read-only: file findings, never
re-encrypt — remediation is `sks-fastlane` territory (regex widening,
single-field re-encryption commit). Regex parity is owned by the
push-time half, the `Check enc plaintext` CI job
(`scripts/check-enc-plaintext.sh` in manifests, ported to
machines#1877 and skills#726) — between CI runs nothing re-checked the
class, and this sweep closes that window. Run it as a manual or cron
procedure over depth-1 clones; `gh auth` supplies the clone
credentials (`gh auth git-credential`).

## Units

Enumerate per hit; the unit identity is `repo+file+field` plus the
drift kind:

- **Plaintext key** — a secret-shaped key
  (`secret|password|token|api_key|key|passphrase`) carrying a
  credential-charset value (8+ chars) that is neither sops-encrypted
  (`ENC[...]`), a Nix `${...}` indirection, nor a known digest form
  (`$pbkdf2`, `$argon2`, `$2a/b/y`); non-secret keys (`_path`,
  `_file`, `_id`, `_dir`, `_url`, `_name`, `_rotation`) don't count.
- **Private-key block** — a `-----BEGIN ... PRIVATE KEY-----` marker,
  flagged on sight.
- **Regex gap** — a flagged field whose file declares an
  `encrypted_regex` that fails to match it (`match=false`; the
  widened-regex gap class — the synapse `client_secret` leak). A file
  declaring no regex prints `absent`, an uncompilable one
  `regex-error`.

Per hit record repo, file, line, field name, and the verdict — never
the value.

## Run shape

Depth-1 clone each repo, walk every file whose name carries `.enc.`
(yaml, env, xml, leading-dot variants), scan line by line. The
key/value/allowlist rules are ported byte-identical from the CI
scanner so a sweep hit and a CI failure agree. `encrypted_regex` is
read per file: strip quotes, keep the rest verbatim, let `fullmatch`
decide. Every repo prints one verdict line — `status=clean` or
`status=finding` — and clean requires the clone and enumeration to
have actually happened, so a quiet read is never a clean surface.
Completion line: `sweep: N sops-managed files enumerated across R
repos (E errors); F plaintext findings`, where N covers the whole
`.enc.*` set, not just flagged files. Clones land in a fresh temp dir
and are deleted after the run; rehearse the scan on a fixture file
before the first live run so no secret-shaped value ever reaches the
output.

## Filing

Dedup on `repo+file+field`; a manual run files one comment per new
identity on shikanime-labs/manifests#3450 while it stays open (a
closed issue routes new identities to a fresh issue referencing it);
cron runs deliver stdout.

## Pitfalls

- Parity with the CI scanner is the contract: if the sweep's regexes
  drift from `check-enc-plaintext.sh`, one of the two halves goes
  blind — port changes to both or say so in the PR.
- A clone failure records `status=error`, never clean — an
  uncloned repo is an unreadable surface, not a clean one.
- `encrypted_regex` values in the fleet carry anchors and inline
  comments; strip quotes, keep the rest verbatim, and let
  `fullmatch` decide — a partial `search` match would hide the
  widened-regex gap.
