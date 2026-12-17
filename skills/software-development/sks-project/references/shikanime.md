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

- User-level family boards, owner `shikanime` — a family match wins over
  the team default:

  | Family | Board |
  | --- | --- |
  | this catalog | Skills (9) |
  | `sks-*` ops (machines, manifests) | Shikanime Studio (6) |
  | `cpn-*` / cloud-pi-native console | Cloud Pi Native (7) |
  | upstream OSS (nixpkgs PRs and allies) | Open Source Contributions (3) |

Read a user-level board with the bare login (`--owner shikanime`), or with
`@me` only when the signed-in account is that user — `@me` resolves to the
authenticated account, so another account reads its own boards.
`user:<login>` fails client-side with `unknown owner type` on gh 2.103 and
2.106, and a bare login resolves to `user.projectV2`, never to an
organization. `Could not resolve to a ProjectV2 with the number N.
(user.projectV2)` under the bare login is a token that cannot see the
user's board — switch to the owner account, never to another owner
spelling. `admission.py` is the exception: it parses the owner itself and
takes `user:<login>` to force the user side.

`gh project item-list --limit N` is one page of at most N items (default
30) against a board's full count: it has returned a two-card page for a
board holding dozens of cards. Read `totalCount` and raise the limit
until `items` equals it before calling anything missing.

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

A closed issue or a merged PR still sitting in an active column counts
against the limit: clear the stale cards first (a bulk mutation — propose
the table, never fire it) before reading a refusal as real. When genuinely
open cards still exceed the limit, which of them are truly in flight is the
owner's call — propose moving the rest out of the active columns or raising
the limit, and never pull past the gate unless the user gives the
documented override.

## Provisioning

New boards are created on the GitHub default Kanban template
(`references/provisioning-audit.md`); no template board is cloned.

- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.
