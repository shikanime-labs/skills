# Org Issue Fields

Discovery and value rules for org-level issue fields, read before any
sweep that fills the Fields sidebar.

## Discovery runs under the visible identity

- `gh api orgs/<org>/issue-fields` answers 404 to any identity without
  org field visibility — a scope artifact, never "no fields". Under
  `yorha-operator` every cloud-pi-native call 404s; re-run discovery
  under the `shikanime` identity before recording the class as absent.
- `scripts/discover-metadata.py REPO` swallows the failed call into an
  empty section the same way — an empty `fields` section is unprobed,
  not absent.
- Field ids are per-org; fetch them per org, never copy numerals across
  orgs. Known reference ids are not live values: only discovery under
  the visible identity supplies the options and current values a safe
  write needs; when no such identity is available, report the field
  class as blocked, never absent.

## Known org field sets

- cloud-pi-native: `Effort`, `Priority`, `Start date`, `Target date`
  (current numerals: Priority 25078554, Effort 25078557, Start date
  25078555, Target date 25078556). The Fields sidebar can read empty
  under the blocked identity — that is the identity split, not a sync
  failure.

Value writes are a separate concern: `triage-field-rules.md`.
