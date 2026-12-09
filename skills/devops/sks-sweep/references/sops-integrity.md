# Sops Integrity

`scripts/sweep-sops-integrity.py` implements the surface; run it with
`gh auth` working (clones use `gh auth git-credential`). It is the
at-rest half of the sops-integrity class from manifests#3450: the
push-time half is the `Check enc plaintext` CI job
(`scripts/check-enc-plaintext.sh` in manifests, ported to machines#1877
and skills#726) — between CI runs nothing re-checked the class, and
this sweep closes that window.

Enumerate: depth-1 clone each repo, walk every file whose name carries
`.enc.` (yaml, env, xml, leading-dot variants), and scan line by line.
Flag a secret-shaped key (`secret|password|token|api_key|key|passphrase`)
carrying a credential-charset value (8+ chars) that is neither
sops-encrypted (`ENC[...]`), a Nix `${...}` indirection, nor a known
digest form (`$pbkdf2`, `$argon2`, `$2a/b/y`), and is not a non-secret
key (`_path`, `_file`, `_id`, `_dir`, `_url`, `_name`, `_rotation`).
Flag `-----BEGIN ... PRIVATE KEY-----` blocks on sight. Per hit record
repo, file, line, field name, and the `encrypted_regex` verdict —
never the value. The self-test (`--self-test`) asserts a known fixture
value never appears in any output. The key/value/allowlist regexes are
ported byte-identical from the CI scanner so a sweep hit and a CI
failure agree.

`encrypted_regex` is read per file; a flagged field matching the
declared regex prints `match=true` or `match=false` (the
widened-regex gap class — the synapse `client_secret` leak), `absent`
when the file declares no regex, or `regex-error` when the declared
pattern does not compile. Every repo prints one verdict line —
`status=clean` or `status=finding` — and clean requires the clone and
enumeration actually happened, so a quiet read is never a clean
surface.

Dedup on `repo+file+field`; a manual run files one comment per new
identity on shikanime-labs/manifests#3450 while it stays open (a closed
issue routes new identities to a fresh issue referencing it); cron runs
deliver stdout. Read-only posture: the sweep files findings, it
re-encrypts nothing — remediation is `sks-fastlane` territory
(`encrypted_regex` widening, single-field re-encryption commit).

Completion check: every sops-managed file in each repo enumerated —
`sweep: N sops-managed files enumerated across R repos (E errors); F
plaintext findings` where N covers the whole `.enc.*` set, not just
flagged files.

Baseline (first live run, 2026-12-08): manifests 94 enc files, machines
16, skills 0 — 110 enumerated, 0 plaintext findings (the 2026-11-20
authelia/synapse leak stays remediated). Clones land in a fresh temp
dir and are deleted after the run.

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
