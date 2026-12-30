# Sops integrity

Read-only surface for manifests#3450: plaintext secret-shaped values at
rest inside Sops-managed files. Detection only. Remediation, regex
widening and re-encryption are `sks-land` `references/fastlane.md` territory and
never happen on this surface.

## Enumerate

Depth-1 clone each fleet manifest repo and walk every file whose name
carries `.enc.` (yaml, env, xml, leading-dot variants). A file is
Sops-managed when it carries an `sops:` metadata block or at least one
`ENC[` payload. The key, value and allowlist rules are those of the
push-time scanner `scripts/check-enc-plaintext.sh` in
`shikanime-labs/manifests`, so a finding here and a CI failure there
agree on the same line.

```sh
git grep -l 'ENC\[' -- '*.enc*'
git grep -inE '(password|secret|token|api[_-]?key|encryption_key|
  BEGIN (RSA )?PRIVATE KEY)' -- '*.enc*'
```

A matched line is a finding when its value is not `ENC[`-wrapped, is
not a Nix `${...}` indirection and is not a known digest form
(`$pbkdf2`, `$argon2`, `$2a`, `$2b`, `$2y`). Three value shapes are
not findings and must be skipped, or the dedup ledger fills with
phantom fields: empty (`""`) and `null` values, short values under
eight characters, and non-secret keys ending in `_path`, `_file`,
`_id`, `_dir`, `_url`, `_name`, `_rotation`, plus the exact key
`claims_policy`, an Authelia policy reference by name. A `-----BEGIN ... PRIVATE
KEY-----` marker is a finding on sight.

Per finding record repo, file, line and field name, with two extra
columns: whether the file declares an `encrypted_regex` and whether
that regex matches the field. A field that is plaintext while a regex
is declared and does not match it is the widened-regex gap class, the
synapse `client_secret` leak. Read the regex per file, strip the
quotes, keep the rest verbatim and let a full match decide. Never
record the value.

Completion check: the number of Sops-managed files enumerated equals
the number found by the enumeration command over the whole repo, not
only the flagged ones. A clone that failed is recorded `error`, never
clean, because an uncloned repo is an unreadable surface.

## Filing

Dedup on `repo+file+field`, so later runs update the same finding.
File in the affected repo and assign `yorha-operator` where eligible.
The issue carries the field path, never the value. Findings the CI
scanner already failed on are cross-referenced to that run, not
re-filed.

## Pitfalls

- The value is never printed, pasted or stored. An evidence comment
  names repo, file, line and field only; the first eight characters of
  a flagged value do not belong in a comment either.
- PCRE inline flags do not work in `git grep -E`: `(?i)` matches zero
  lines and reads as a clean surface. Use `-i` and `-E` as separate
  flags.
- A repo can be clean on `main` and carry plaintext on a branch. The
  surface reads the default branch; a branch read is a separate run.
- Parity with the CI scanner is the contract. When the scanner's
  regexes change, this file changes in the same PR or says why not.

## See also

- `sks-schedule` `references/sops-integrity.md` owns the sweep run shape:
  the clone unit, the verdict line and the cron delivery.
- `sks-land` `references/fastlane.md` owns the fix once a finding is filed.
