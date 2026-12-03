---
name: sks-tldr
description:
  "Use when ending any agent work loop — investigation, dev unit, batch, or
  delegation fan-out: emit the fixed report block so status, evidence, and
  handoff stay uniform across parallel tasks."
version: 0.5.1
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - reporting
      - verification
      - delegation
      - status
    related_skills:
      - sks-async
      - sks-investigate
      - sks-bulk
      - sks-issue
      - sks-dev
      - sks-context
      - sks-humanize
platforms:
  - linux
  - macos
  - windows
---

# End-of-Loop Report

One small report block closes every work loop. Parallel loops means the
operator reads N reports in one sitting; the block keeps that scan cheap.

Prose style inside the sections is owned by
`sks-edit-github-text` SKILL.md. This skill owns the sections
and the destination.

## When to Use

- An investigation, dev unit, batch, or delegated unit reaches its end.
- A parent collects results from parallel children — one block per unit.
- Not for mid-loop progress notes: one report per loop, at the end.

## The block

One title with the summary under it, then the sections — a fixed format of
this skill; a repo/org template never changes this chat-side block. The
destination decides the form.

A session reply renders three sections; the clarify prompt carries the
Next Steps:

Before delivery, the prose sections run the voice pass: `sks-humanize`
strips the AI tells from title, objective, and prose; ledger lines,
evidence, command output, and references stay literal.

```markdown
# <Title>

<Objective — what this loop set out to do. Status: DONE.>

## Result

- [x] <DoD item — met>
- [ ] <DoD item — not met, reason>

## Evidence

- `<command>` → <output or URL>

## References

- <issue, PR, or artifact URL>
```

A written destination — issue comment, PR body tail, delegated child
summary — appends the fourth section:

```markdown
## Next Steps

<item to do>
```

- The summary under the title states the loop's objective and ends with the
  status word. `Status` is one of four words. `DONE` means the evidence
  below proves it. `PARTIAL` means some acceptance items landed and the
  unmet ones are named, none a blocker. Stopped work is `BLOCKED` and its
  recovery path is the first Next Step — on a session reply, the
  recommended clarify choice; the loop itself failing is `FAILED`.
- `Result` is a checkpoint of the definition of done, one checkbox per item.
  Unchecked items carry the reason. Never report "8/10 done" without naming
  the two. A landing loop's Result checkpoints the landing gates: CI green,
  head pinned to the approved sha, merge state read back on `main`.
- `Evidence` is pasted command output or a URL. "Verified" without output is
  not evidence.
- `Next Steps` exists on written destinations and names every acceptance
  item that did not land; when none, keep the header and write `None.` —
  the header-count check is mechanical; an omitted section fails it. A
  session reply has no such section: the clarify choices carry the steps,
  and a loop with nothing left ends without a prompt.
- `References` links the issues and PRs the loop touched, one bullet each,
  same convention as the templates. Read every link back before the block
  ships — a 404 or a wrong-org slug renders as a link all the same and is
  not evidence. When none, keep the header and write `None.` — the
  header-count check is mechanical.
- A loop that refused or reshaped work on coherence grounds names it in
  the block — refusals are signal, not failure.

## Procedure

1. Run the loop's gates, then write the report from their outputs — never
   before.
2. **Assemble from re-queried figures, with a guard per figure.** A small
   unit — figures from two sources or fewer, no fan-out — re-queries each
   figure in one script and asserts it before printing. The full on-disk
   register is required when the report cites figures from three or more
   sources or from parallel children: write one read-only script that
   re-queries every source the report
   cites (the merged state, the artifact on `main`, the ledger boxes, the
   card status) into a register file, then assemble the block from that
   file in a second script that `assert`s each figure before printing — a
   wrong count aborts the assembly instead of shipping. Never write the
   block from carried state: registers and memories describe the last
   read, and a sibling session on the shared login may have landed,
   closed, or reopened things since. A figure the register contradicts is
   corrected in the register and in the ledger comment it came from, in
   place, before the block leaves scratch. Anchor each guard to the
   register's SUMMARY line — a bare `re.search` over the whole file matches
   a per-row cell (`x=0`) before the aggregate (`x=17`) and fails a correct
   figure. Write the derived SUMMARY line into the register file
   (`>> "$OUT"`), not to stdout — the assembler reads only the file. And
   walk the DoD list before assembly: every checkbox's figure must be a
   register line (review state, landed file versions via
   `git show HEAD:<path> | grep -m1 '^version:'`, card values) — a guard can
   only assert what the register re-queried, and a DoD item with no register
   line is an unverified claim. For any landing, the register sweep walks
   each landed commit's message: exactly one `Signed-off-by` line (a
   sibling's squash can drop it, and with no review gate on the repo nothing
   catches it) and no duplicated trailer lines — both found on landing
   sweeps, both invisible to merge-state reads. Collect register figures
   with `--json` plus a JSON parser in code, not hand-nested `--jq` string
   builders — triple-nested quoting silently emits empty register lines
   that read as missing data at assembly.
3. Destination: issue → comment; PR → body tail; delegated child → task
   summary; nothing landed → session reply.
   A register script that dies MID-RUN (an unquoted heredoc delimiter, a
   failing command under `set -e`) leaves a partial file on disk — the
   next run must start from `: > "$OUT"` so every line is from the same
   pass, and the assembler must treat a file whose line count is short of
   the DoD walk as a failed run, not a source of partially-cited figures.
   Tail-only debugging (`| tail -8`) hides WHERE it died — run it bare, or
   with `bash -x` when silent, and read the full file after.
4. Fan-out: a child block is a claim, not proof. Re-run the gates yourself,
   then emit one block per unit.
5. **Run the verification suite before the block leaves scratch**: one
   `Status:` line, the header count its destination requires — three on a
   session reply, four on a written destination — every `- [ ]` carrying a
   reason, no
   line beginning lowercase after an unpunctuated line (a mid-word
   continuation from a bad wrap), zero credential-shaped strings.
   A `DONE` with an unchecked Result item is `PARTIAL` — the status word
   follows the checkbox column, not the headline.
6. **Finish on the `clarify` tool.** On a session reply the prompt is the
   Next Steps section, not a second copy of it: one question, one choice
   per step, each phrased as the action with its pinned identifiers
   (`merge #708 squash pinned to <sha>`), the recommended step first. The
   tool caps choices at four — longer lists keep the overflow in prose;
   the free-text row lets the operator steer anywhere else. Nothing left
   ends the loop without a prompt.

## Pitfalls

- "Complete." followed by a tool warning that an edit failed: evidence wins;
  downgrade the status.
- An unnamed failure inside "8/10 done" — the two names are the report.
- `BLOCKED` silently filed as `PARTIAL`.
- A failed register guard is a re-run signal, not a patch signal: if a line
  records pre-correction state (an identity restored mid-loop, a file edited
  since the read), restore first and re-run the whole register — splicing one
  fresh line into a stale snapshot gives the Evidence section two snapshots
  of the same fact.
- A defect a SIBLING's landing left (a squash without the DCO line, a
  duplicated trailer) found during the register sweep is an unchecked Result
  item with its name — not a footnote, and not repaired by rewriting
  `main`. Disclose it; the operator decides.
- "Pushed" is not "landed" until the pushed TREE was read back through the
  API — a push whose client output says rejected can have landed anyway, and
  a branch that moved under you can hold a stale or conflict-marked file.
  Before the block, verify the final tree state per file (content markers
  absent, expected anchors present, sizes sane), not just the ref sha.
- A plain-text "what next?" instead of a `clarify` prompt drops the pickable
  suggestions — the handoff is the tool call, not prose.
- A Reference link that was never fetched — a wrong-org slug renders as a
  link all the same. Read every URL back before the block ships.

## Verification

```bash
grep -nE 'Status: (DONE|PARTIAL|BLOCKED|FAILED)' <report.md>
```

One match per block. Three `##` headers on a session reply, four on a
written destination.

## See also

- `sks-async` — fan-out; the child contract returns this block.
- `sks-investigate` — the finding plus proposal fills the block.
- `sks-bulk` — N/M batch reporting; the aggregation rule.
- `sks-edit-github-text` SKILL.md — prose rules inside the sections.
