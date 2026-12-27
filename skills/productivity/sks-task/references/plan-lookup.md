# Plan Lookup

Shared entry rule for every skill that works a planned item. Read it before
starting the item.

A plan is a record, not a skill to run: the plan comment and unit table on the
item's issue or its parent epic, plus the dates on its board card. Read those.

- Use the record's unit table: scope, dependencies, fan-out group.
- The plan owns Start date and Target date. Never replace them with a guess.
- No plan: say so and route the item back to `sks-plan` before proceeding. The
  skill that called may name an exception, such as a standalone version bump.
