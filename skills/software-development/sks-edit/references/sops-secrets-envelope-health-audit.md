# Envelope Health Audit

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
