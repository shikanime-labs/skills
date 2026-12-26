# Board pull

Detail behind step 1 of the loop. Load it when parsing the pull's output,
writing a column move, discharging a stale card, or descending past a column
another session owns.

## Contents

- [Run the pull](#run-the-pull)
- [Parse the dump](#parse-the-dump)
- [Read and write columns](#read-and-write-columns)
- [Discharge a stale card](#discharge-a-stale-card)
- [Descend a column](#descend-a-column)
- [Discharge a decided or elapsed card](#discharge-a-decided-or-elapsed-card)

## Run the pull

- `scripts/board-pull.py <org> <project#> <out.json>` reads every page and
  prints `cards: N / total M` to stdout, not to the file. It exits 0 only
  when N equals M and 3 on a partial read.
- Running it before every pull and before closing an iteration binds the
  status block to the board as it is now, not as it was at entry.
- `LEDGER=1 scripts/board-pull.py …` adds, for every non-Done card, its last
  comment, `blockedBy` and ticked/open body boxes. Take that ledger text as
  authoritative.

## Parse the dump

- The JSON output is page-level JSONL: one full GraphQL document per line,
  not one card per line. Parse line by line and merge every page's `nodes`.
- The dump can also arrive as a single line holding a JSON array of page
  documents: check the top-level shape before indexing.
- Print one record's keys and each field's type before writing a parser for
  a field this file does not name. `assignees` arrives as login strings on
  one dump and as `{nodes: […]}` on another, `items` as a list or as
  `{nodes}`. A parser written from the guessed shape crashes or returns a
  void read, never a smaller board.
- The per-card record carries `status` as a direct `{name}` dict (read
  `status.name`, the column) and `queue.name` (the queue, e.g. `Blocked` or
  `In review`). Read those keys, not `last` or `boxes`. A `None` from the
  wrong key is a void read, never "no ledger".

## Read and write columns

- **Never hardcode a column name in a reader.** Print the Status
  distribution first and filter on the exact string it prints. A sibling can
  rename or restructure columns between pulls: `Todo` becomes `Backlog`, a
  `Ready` column is added, `In progress` turns lowercase. A filter on
  yesterday's spelling prints zero in every column, which reads as an empty
  board until the distribution shows every card present.
- Read the option list fresh when writing a column move. A hand-written
  board query has recorded traps in `references/toolchain-pitfalls.md`.
- Write the move, then read the item's Status back before naming the next
  card (the write and the read-back are in
  `references/toolchain-pitfalls.md`, project board API).
- The item id comes from the board pull, matched by repo and issue number,
  never from memory or the previous unit's write. A guessed id is rejected,
  a wasted call; a remembered id for a different card moves the wrong card.

## Discharge a stale card

A merged PR or a closed issue under an active card means the unit landed and
nobody flipped the card.

1. Resolve each card's linked PRs (state and merged flag) and its issue
   state (the reads live in `references/github.md`).
   A linked PR closed unmerged is not proof the unit never landed: its last
   comment usually names the replacement PR, and that PR's merge is the
   landed artifact to verify.
2. Verify the landed artifacts against the issue's remaining ledger boxes
   with live probes, never the PR body's own claims.
   - A box whose proof needs a client credential stays unticked
     and becomes an owner ask. A credential is never read out of a production
     pod to discharge a ledger.
   - An owner's close instruction does not discharge a box the literal check
     fails. Run every box's own command first; if one fails, report that
     against the instruction and leave the issue open rather than closing
     over its ledger.
3. Post the discharge evidence and tick the boxes with a byte-exact body
   edit; the body fetch, the marker flip and the write-back live in
   `references/github.md`. Count the open boxes first: a blanket
   `[ ]` to `[x]` flip is safe only when exactly the verified ones remain
   open. Flip only the target markers, and read back the same length and the
   new unticked count before closing.
4. Flip the card to Done, and only then take a real pull. Never re-derive,
   re-implement, or re-open a landed unit.

## Descend a column

When every card in the rightmost column is owned by another session, that
column is not the pull. The ownership signature is a PR or a ledger comment
landed under the shared login in the last minutes.

- Descend to the next column and ledger-read its candidates in one batch.
- Deselect out loud:
  - a card with a sibling's open PR is mid-flight, and a pull there
    collides;
  - a card whose boxes are all ticked is a closure gate nobody chose;
  - a card the operator parked ("not now") stays parked.
- The pull is the first candidate in that column whose ledger holds no gate
  and whose mechanism the live cluster still shows.
- Check it for a sibling fix first: `git log -S` on the exact rule or object
  name against `origin/main`. Then read the live object: a half-landed card,
  where an earlier PR already fixed one of two named objects, is a smaller
  unit than the body implies.

## Discharge a decided or elapsed card

A card whose ledger holds a decided branch but no unit is a ledger-discharge
candidate. So is a card whose clock (soak, backup window, 24h restart-free)
has since elapsed.

- Read the live object BEFORE routing to investigate. The fix often lands
  through another vehicle (a node generation, a sibling PR, the operator),
  and nobody ticks the boxes.
- The iteration is then one `kubectl` read, boxes ticked from it, issue
  closed, zero repo changes. Reasoning from the ledger alone routes a fixed
  defect back through a root-cause investigation that was already done.
