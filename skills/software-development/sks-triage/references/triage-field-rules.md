# Triage Field Write Rules

Who writes org/repo field values during a sweep, and when.

- Field writes are per-repo gated and identity-dependent: the
  `issue-field-values` PUT needs repo admin on some repos and lands
  with `triage: true, admin: false` on others — probe per repo
  (`write-permissions.md`), never carry a blanket assumption across
  runs.
- When the sweeping identity is read-only (`triage: false` — the
  cloud-pi-native upstream case), every field write is delegated: keep
  the derived values in the blocked-sweep report as a ready-to-apply
  block and let the identity with rights (`shikanime` on cloud-pi-native)
  execute it. Never retry field by field, never treat one class's success
  as proof the others work.
- A field value counts as set only when the read-back under a
  visibility-capable identity shows it (`evidence-grounding.md`).
