# Block Assembly

Read when a block cites figures from three or more sources, or from parallel
children. A small unit does not need this file — one script, one assert per
figure, done.

## The register

Write one read-only script that re-queries every source the block cites into
a register file: the merged state, the artifact on `main`, the ledger boxes,
the card status. Then assemble the block from that file in a second script
that asserts each figure before printing — a wrong count aborts the assembly
instead of shipping.

```bash
OUT=.scratch/register.txt
: > "$OUT"
# one line per figure, each re-queried at write time
gh pr view "$PR" --json mergedAt,mergeCommit \
  --jq '"merged=\(.mergedAt // "null")"' >> "$OUT"
git show "HEAD:$FILE_PATH" | grep -m1 '^version:' \
  | sed 's/^/version=/' >> "$OUT"
gh api "repos/$ORG/$REPO/milestones/$N" \
  --jq '"milestone_state=\(.state)"' >> "$OUT"
# derived summary last, into the file — not to stdout
printf 'SUMMARY rows=%s\n' "$(wc -l < "$OUT")" >> "$OUT"
```

The assembler reads only the file. A `printf` to stdout is a line the
assembler never sees.

## Re-issuing a block for the same loop

A second or third block for the same loop extends the existing register
script with the new rows and re-runs it in one pass. A second register
file forks the evidence: the new block then cites figures the assembler
never asserted, and the two files disagree by construction. Every figure
in the re-issued block — including anything read after the register ran
(a repo setting, a scheduler entry, a live process list) — gets a row
added and re-queried, or it is not cited.

## Guards

Anchor each guard to the register's `SUMMARY` line. A bare
`re.search` over the whole file matches a per-row cell (`x=0`) before the
aggregate (`x=17`) and fails a correct figure:

```python
rows = re.search(r'(?m)^SUMMARY rows=(\d+)$', register).group(1)
assert int(rows) == expected_rows, f'register rows {rows} != {expected_rows}'
```

Walk the DoD list before assembly: every checkbox's figure must be a register
line — review state, landed file versions via
`git show HEAD:<path> | grep -m1 '^version:'`, card values. A guard can only
assert what the register re-queried, and a DoD item with no register line is
an unverified claim.

Collect figures with `--json` plus a JSON parser in code. Hand-nested `--jq`
string builders triple-quote silently, emit empty register lines, and read as
missing data at assembly.

Kanban card status is not a row in the profile's session store. Take it
from `hermes kanban --board <slug> list --tenant <tenant> --json`
(`--board` precedes the subcommand) and exit the register on a nonzero
return before parsing — on a bad flag the CLI prints usage to stderr and
nothing to stdout, and `json.loads` on that dies mid-register.

A pass that checks only the OK rows lies by omission: a register with one
FAIL line still assembles green if nothing reads the fail flag. Terminate
the register script with its fail flag (`exit $fail` after the guards) and
have the assembler abort unless the exit code is 0 AND the expected
SUMMARY line is present — a script that died mid-run exits nonzero or
prints no summary, and both are partial passes, not passes.

## Landed-commit sweep

For any landing, walk each landed commit's message for two defects that
merge-state reads cannot see:

- exactly one `Signed-off-by` line — a sibling's squash can drop it, and with
  no review gate on the repo nothing catches it;
- no duplicated trailer lines.

Both are unchecked Result items naming the commit, not footnotes.

## Failure modes

A register script that dies mid-run — an unquoted heredoc delimiter, a failing
command under `set -e` — leaves a partial file on disk. The next run must
start from `: > "$OUT"` so every line is from the same pass, and the assembler
must treat a file whose line count is short of the DoD walk as a failed run,
not a source of partially-cited figures.

Tail-only debugging (`| tail -8`) hides where it died. Run it bare, or with
`bash -x` when silent, and read the full file after.

A failed guard is a re-run signal, not a patch signal. If a line records
pre-correction state — an identity restored mid-loop, a file edited since the
read — restore first and re-run the whole register. Splicing one fresh line
into a stale snapshot gives the Evidence section two snapshots of the same
fact.
