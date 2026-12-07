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
