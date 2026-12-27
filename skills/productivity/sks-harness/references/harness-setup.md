# Harness catalog install and repair

Read this file when installing, repairing, or reconfiguring a harness
catalog — before any mutating install command. The concrete routes and
drift rules live in the mapping file of the harness in use
(`references/harness.md` routes it); this file carries the discipline
every route follows.

## The discipline

1. Inventory before mutating. Read the harness's current state — what
   is installed, at which scope, enabled or not — and summarize it.
   Never guess which state to delete; with more than one install
   scope or a legacy/manual install, stop and report the ambiguity
   instead of picking one.
2. Route by the detected harness. State the detected evidence and ask
   which harness to configure before running a mutating command when
   detection is uncertain. Never map one harness's configuration
   vocabulary onto another.
3. Preview before apply. Run the install or repair in dry-run form
   and show one confirmation summary: the planned action, the
   destination, and any source-to-destination move.
4. Confirm once, apply explicitly. Rerun the identical route without
   the dry-run flag; keep every choice explicit. Never hand-copy
   plugin components or clone into a temporary directory.
5. Verify independently after apply. Require the success signal, then
   read the state back through the harness's own surface — the
   installed entry exists, at the selected scope, and resolves.
   Render success only after verification; on any mismatch or
   unverifiable state, report the error and the recovery instead.

## Loader and composition traps

A config composition exit status does not prove entries loaded:
loaders can drop malformed or mis-shaped entries silently, reporting
only on stderr. After any config write, verify through the harness's
own config-inspection surface — dump or introspection — that the
entry appears in the composed result, and that stderr is empty. Never
trust exit status alone.
