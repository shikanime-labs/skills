# Port/rewrite PRs: audit the old path's side-effects

When a PR replaces one implementation with another (framework port, view
rewrite, channel re-routing), the line-by-line diff misses what silently
disappeared. Before the verdict:

- **Enumerate the deleted code's side-effects per path and prove each
  survives in the new path.** Read the removed implementation and list
  every effect beyond rendering — persist to store/keyring, cache resets,
  counters, notifications — then locate the call in the new code. A
  forwarding layer that destructures the payload
  (`res.map(|s| s.display_name)`) drops every field the old consumer used,
  so a persist call the old handler made simply vanishes. Grep the head
  tree for the old side-effect's function name: zero call sites outside
  its definition and tests = blocking regression.
- **Every state field the new view renders must be assigned somewhere.**
  For each field read in `render`, grep the whole head tree for
  assignments to it (`field = Some`, `field =`); a field only ever
  initialized to `None` is dead render logic — the view's error/success
  state is a lie and the real state lives in another component rendering
  different text. Also check that status/label text set before async work
  resets on the failure path, not only on success.
- **One channel, two sources = ambiguous errors.** When a rewrite merges
  two flows onto one channel (manual user action + background restore
  alike), a single error field with one hardcoded prefix mislabels one of
  them; flag as `important` and suggest tagging the payload with its
  source or using a neutral prefix.
