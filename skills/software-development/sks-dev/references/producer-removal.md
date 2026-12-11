# Removing a producer: enumerate its consumers first

A deletion that is correct at the source (a seed, an upsert, a hook, a
column) is not correct until every consumer of the removed data is checked.
Test the "now-empty" case explicitly: when the removed producer was the
**only** source, its consumer renders nothing, and a green unit suite will
not say so — the suites assert the source, not the view.

1. Before deleting, grep the repo for every read of the data (`<field>`,
   `<table>`, `<event>`), including the client and any reconciler loop.
2. Classify each consumer: still fed by another source — leave it;
   now starved — it needs its own change in the same unit.
3. When a UI element loses its data source, do **not** delete the element to
   make the symptom disappear — check what it displayed before the
   producer existed (`jj file show -r '<introducing-commit>-' <file>`,
   `git log -S'<expression>'`). The historical implementation is the
   precedent: restoring it beats inventing a new model, and it already
   handles the look the user expects.
4. Re-add the one guard history did not need: rows written by the old
   producer persist in existing records, so the consumer must still filter
   them or it will render the entity twice.

The tell that this step was skipped is a user report of an empty or
missing element after a "clean" removal — treat it as a consumer you did
not enumerate, not as a UI bug to patch over.
