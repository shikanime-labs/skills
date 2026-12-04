# Plaintext-exposure audit in sops-wrapped files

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

## Pitfalls

- A file that is sops-wrapped is NOT proof it is encrypted: sops leaves
  regex-unmatched keys in cleartext by design, so `ENC[...]` siblings can sit
  beside plaintext siblings in the same file.
- Do not trust the creation rule as evidence of coverage — always diff
  against the file's own footer regex; the footer is what actually ran.
- Do not open a public PR that quotes even a prefix of an exposed value;
  lengths and line numbers are enough for the operator to locate and rotate.
