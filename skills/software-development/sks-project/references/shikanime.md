# Shikanime Org Conventions

## Boards

Two owner planes; resolve the owner before any `--owner` flag:

- Per-team boards, org-owned — one per org team, the default landing for a
  unit whose family has no user-level board:
  - `shikanime-labs` team `Core`: owner `shikanime-labs`
  - `shikanime-studio` team `Core`: owner `shikanime-studio`
  Both provision on first use (no org-owned board exists yet;
  `shikanime-studio` already owns Reiya/Darkroom/Roadmap for other scopes —
  never reuse those for team `Core`).
- User-level family boards, owner `shikanime` — a family match wins over the
  team default: this catalog → Skills (9); `sks-*` ops (machines,
  manifests) → Shikanime Studio (6); `cpn-*` / cloud-pi-native console →
  Cloud Pi Native (7); upstream OSS (nixpkgs PRs and allies) → Open Source
  Contributions (3).

cloud-pi-native console work always resolves to the org-owned "Socle" board
(project 2, owner `cloud-pi-native`) — that org owns its own boards.

## Admission limit

The admission gate counts a board's cards in the active columns, `In
progress` plus `In review`, against the limit; on the kanban board the count
is per agent profile. The limit is three cards. A board that needs another
value is listed here with it.

The count is board-wide: the default assignee is a participation role, so
the assignee does not say who holds a card. Raise a limit only when a board
sits at it and its active cards still land on time.

The limit is a derived value, not a fixed fact: re-derive it from
stage-pressure profiling on a monthly cadence and after any org-structure
change (a new per-team board, a family-board re-scoping). A profiling run
cites the measured active-column and kanban `running` + `review` counts per
board and compares them with the limit: a board persistently above it with
active cards still landing on time raises the limit; a limit that never
binds — no refusal observed while pulls continue — lowers it. Adjustments
land as one small PR to this file citing the measurement; the 15-minute
GitHub notifications sweep (`hermes cron list`, `15m-github-notification-sweep`)
is the recurring owner of the profiling and reports drift on its org.
Ephemeral spikes mid-cycle are not re-derivations; the admission gate
already holds the line until the next scheduled run.

## Provisioning

New boards are created on the GitHub default Kanban template
(`references/provisioning-audit.md`); no template board is cloned.

- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.
