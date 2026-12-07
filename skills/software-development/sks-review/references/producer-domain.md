# Producer Domain

Cross-subsystem id matching for step 5 in `SKILL.md`. Load when a
diff matches an id from one subsystem against a collection from
another.

When new code matches an id from one subsystem against a collection from
another, verify the id's declared domain at its SOURCE (proto field comment,
event variant's type, defining const block) before trusting the match:
`winner`-style fields are often a faction/class id and the searched collection
is often filtered (alive-only, cached subset), so the lookup succeeds only by
numeric coincidence. Grep the producer for how the value is set, not just the
consumer that reads it, and prefer the producer's canonical predicate (e.g. an
`is_player_*` helper) over a hand-rolled lookup.
