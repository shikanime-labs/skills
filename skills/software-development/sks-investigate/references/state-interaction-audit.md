# State-Interaction Audit

Trace every user-facing touchpoint through its full state-change sequence to
find bugs where each function works individually but the calls cancel out,
produce the wrong final state, or leave the UI inconsistent. Load when
systematic checks find no bug but users report a broken control, or after a
refactor touching shared state.

## Why per-function checks miss it

Ordinary debugging checks: does the handler exist, does it crash, does it
return the right type. It does not check: does the final state match what
the control promises; does a later call silently undo an earlier one; does a
shared-state action reset fields it does not own. A button that calls
`setCompose(true)` then `selectThread(null)` — where `selectThread` also
resets `compose` — does nothing visible while every function passes its own
check.

## Procedure

1. Map the side effects. For each shared-state store in scope, list every
   action: the fields it sets and the fields it resets as a side effect.
   Flag resets of fields the action does not own — cancellations hide
   there.
2. Audit each touchpoint. For every button, toggle, or submit in the target
   area, trace the handler's calls in order: what state each call reads and
   writes, whether a later call undoes an earlier one, and whether the final
   state matches what the control's label promises.
3. Check races. Async calls that resolve in unpredictable order make the
   final state depend on timing, not intent.
4. Report per bug: the touchpoint, the pattern, the call trace with the
   conflicting step marked, expected vs actual, and the fix.

## Bug patterns

- **Sequential undo** — call 1 sets a field; call 2's side effect resets it.
- **Async race** — two in-flight calls settle in either order; the final
  state depends on which resolves first.
- **Stale closure** — a handler captures an old value and computes from it.
- **Missing transition** — the control promises an action the handler never
  performs: validates but never saves, sets a flag without the call.
- **Conditional dead path** — a guard that is always false at that point
  hides the real work.
- **Effect interference** — a watcher resets the state a handler just set.

## Scope

The audit is expensive. Full-app only at launch or after a major
shared-state refactor — one agent per page, with the side-effect map built
first, since it is input for all of them. One page after a user reports a
broken control. Store-focused after changing a store action: audit all its
consumers.

## When not to use

API-level bugs (wrong response shape, missing endpoint), styling and
layout, performance — those want their own tools.
