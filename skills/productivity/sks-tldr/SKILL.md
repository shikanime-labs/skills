---
name: sks-tldr
description: >-
  Use when closing a work loop with a status block, or when a body of work needs
  a durable analytical report — migration, incident, comparison, architecture
  decision — measured from real snapshots.
version: 0.3.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-humanize
  hermes:
    tags:
      - reporting
      - verification
      - delegation
      - status
      - analysis
      - evidence
      - artifact
      - migration
    related_skills:
      - sks-task
      - sks-investigate
      - sks-bulk
      - sks-issue
      - sks-dev
      - sks-harness
      - sks-humanize
      - sks-doc
      - sks-adversarial
      - sks-design
platforms:
  - linux
  - macos
  - windows
---

# Reporting

Reporting has two scales, and they answer different questions. A **block**
closes a loop for the operator who was there: what landed, what did not, what
is next. An **artifact** explains a body of work to a reader who was not —
and it has to survive that reader checking the numbers.

Both are owned here. The block is the common case and the format below is
complete for it; the artifact is rarer and its procedure lives in a
reference. Sharing one owner keeps the figure discipline — re-query, then
print — in one place instead of two that drift.

## When to Use

- A loop reaches its end: an investigation, dev unit, batch, or delegated
  unit. Emit one block per unit; a parent collecting children emits one block
  each.
- "Write a report on what we gained from X", "assess this migration",
  "compare the old and new system", "post-mortem on the incident" — the
  artifact scale.
- A post-mortem, once the root cause is already known: the artifact binds an
  established finding to evidence and costs. While the cause is unknown, the
  loop is `sks-investigate` — a report written over a guess documents the
  guess.

Not for mid-loop progress notes: one report per loop, at the end. Not for
docs that describe current behaviour — that is `sks-doc`. Not for UI or deck
design critique — `sks-design` owns the visual pass.

## Which scale

| Signal | Scale |
| --- | --- |
| A loop ended; the reader already knows the work | Block |
| 3+ sources, or parallel children | Block + `references/block.md` |
| A decision needs a defensible document a newcomer reads alone | Artifact |
| The claim is quantitative and a reviewer will check it | Artifact |

When in doubt the block wins: it is cheap, and a reader who wants more will
ask. An artifact nobody asked to check is a status block with padding.

## The block

One title with the summary under it, then the sections — a fixed format of
this skill; a repo/org template never changes this chat-side block. The
destination decides the form.

A session reply renders three sections; the clarify prompt carries the Next
Steps. A written destination — issue comment, PR body tail, delegated child
summary — appends the fourth.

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

```markdown
## Next Steps

<item to do>
```

- The summary under the title states the loop's objective and ends with the
  status word. `Status` is one of four words. `DONE` means the evidence
  below proves it. `PARTIAL` means some acceptance items landed and the
  unmet ones are named, none a blocker. Stopped work is `BLOCKED` and its
  recovery path is the first Next Step — on a session reply, the recommended
  clarify choice; the loop itself failing is `FAILED`. A refused pull is
  `BLOCKED` naming the gate, the count and the active unit that must land
  first; the refused card is untouched.
- `Result` is a checkpoint of the definition of done, one checkbox per item.
  Unchecked items carry the reason. Never report "8/10 done" without naming
  the two. A landing loop's Result checkpoints the landing gates: CI green,
  head pinned to the approved sha, merge state read back on `main`.
- `Evidence` is pasted command output or a URL. "Verified" without output is
  not evidence.
- `Next Steps` exists on written destinations and names every acceptance
  item that did not land; when none, keep the header and write `None.` — the
  header-count check is mechanical; an omitted section fails it. A session
  reply has no such section: the clarify choices carry the steps, and a loop
  with nothing left ends without a prompt.
- `References` links the issues and PRs the loop touched, one bullet each,
  same convention as the templates. Read every link back before the block
  ships — a 404 or a wrong-org slug renders as a link all the same and is
  not evidence. When none, keep the header and write `None.` — the
  header-count check is mechanical.
- A loop that refused or reshaped work on coherence grounds names it in the
  block — refusals are signal, not failure.
- A claim about the session's own conduct is a claim like any other: audit
  the session store's tool calls before writing "wrote nothing" or
  "read-only". A write that was refused still happened as an attempt, and
  an attempt belongs in the block.

Before delivery, the prose sections run the voice pass: `sks-humanize`
strips the AI tells from title, objective, and prose; ledger lines,
evidence, command output, and references stay literal.

## Procedure

1. Run the loop's gates, then write the block from their outputs — never
   before.
2. Re-query every figure the block cites; never write it from carried state.
   Registers and memories describe the last read, and a sibling session on
   the shared login may have landed, closed, or reopened things since. A
   small unit — two sources or fewer, no fan-out — re-queries each figure in
   one script and asserts it. For three or more sources, or parallel
   children, read `references/block.md` first: it carries the register file,
   the per-figure guards, and the failure modes that cost real loops.
3. Destination: issue → comment; PR → body tail; delegated child → task
   summary; nothing landed → session reply.
4. Fan-out: a child block is a claim, not proof. Re-run the gates yourself,
   then emit one block per unit.
5. Run the verification suite before the block leaves scratch: one
   `Status:` line, the header count its destination requires — three on a
   session reply, four on a written destination — every `- [ ]` carrying a
   reason, zero credential-shaped strings.
   A `DONE` with an unchecked Result item is `PARTIAL` — the status word
   follows the checkbox column, not the headline.
6. Finish on the `clarify` tool. On a session reply the prompt is the
   Next Steps section, not a second copy of it: one question, one choice per
   step, each phrased as the action with its pinned identifiers
   (`merge #708 squash pinned to <sha>`), the recommended step first. The
   tool caps choices at four — longer lists keep the overflow in prose; the
   free-text row lets the operator steer anywhere else. Nothing left ends the
   loop without a prompt.

## Self-scorecard

Before closing a non-trivial loop, rate the delivered output on five
axes, each 1–5, and cite concrete evidence for every score below 5 —
show the gap, don't just name it:

| Axis | Catches |
| --- | --- |
| Accuracy | wrong facts, invented APIs, false claims |
| Completeness | missed requirements, skipped subtasks, unhandled paths the request named |
| Clarity | jargon without definition, rambling, missing context |
| Actionability | vague next steps, no verification path, work left for the reader |
| Conciseness | redundancy, filler, restating the request |

Score each axis fresh — never average first and work backwards. Grade
the delivered output, not the process, and only against what was asked,
not what could have been built. A gap fixable in seconds is fixed now;
one that needs rework is named in Next Steps with its fix. An all-5
scorecard with no evidence is self-congratulation, not evaluation.

## The artifact

Read `references/artifact.md` when the scale table routes there; it carries
the ledger shape, the exclusions, the render check, and the failure modes.
Five rules govern any artifact, and they hold before the reference does:

1. Materialize both states. Never describe a change from changelogs,
   release notes, or memory — they record intent, not what shipped. Clone or
   `git show` the two revs and read the trees.
2. Baseline on the last tag carrying the old shape, not the first tag
   carrying the new one, and say why in the scope section. Comparing a mature
   system against a young one credits age, not the change.
3. Declare the counting scope before measuring, exclusions included, and
   put the exclusions in the command rather than the prose.
4. Every gain is a mechanism with evidence, never an adjective, and the
   **costs section is written before the verdict**. A gains-only report is
   incomplete, not clean.
5. Recount a suspicious figure in the caption's unit before correcting
   it. A true number "fixed" by mistake is invisible afterwards.

The rule under both scales is one: every figure is re-derived from a source,
and every claim names the file or command behind it.

## Pitfalls

- "Complete." followed by a tool warning that an edit failed: evidence wins;
  downgrade the status.
- An unnamed failure inside "8/10 done" — the two names are the report.
- `BLOCKED` silently filed as `PARTIAL`.
- "Pushed" is not "landed" until the pushed TREE was read back through the
  API — a push whose client output says rejected can have landed anyway, and
  a branch that moved under you can hold a stale or conflict-marked file.
  Verify the final tree state per file, not just the ref sha.
- A plain-text "what next?" instead of a `clarify` prompt drops the pickable
  suggestions — the handoff is the tool call, not prose.
- A Reference link that was never fetched — a wrong-org slug renders as a
  link all the same. Read every URL back before the block ships.
- A re-query script that FAILs on correct state is a probe bug, not a
  verdict — fix the probe and re-run before the status word moves. But
  first ask which side moved: an assert on `main == <landed sha>` can fail
  because `main` genuinely advanced (a sibling landed since), and that is
  a finding for the block — name the newer commit and whether the loop's
  output is superseded — never a state to assert away silently. Separate
  the two by reading the compare before editing the probe. The API
  surfaces disagree on shape — a merged pull's state, an existence check
  judged by a JSON body, and the CLI's JSON field names each read wrong
  in a predictable way; the shapes live in `references/block.md`. A
  hand-typed sha is a typo waiting to be a claim: resolve every sha from
  the API response and print the first 12, never from memory of an
  earlier read.
- A defect a SIBLING's landing left (a squash without the DCO line, a
  duplicated trailer) found during the register sweep is an unchecked Result
  item with its name — not a footnote, and not repaired by rewriting `main`.
  Disclose it; the operator decides.
- A rollup reported as one number (`ok=7`) hides the shape underneath: four
  of seven checks can be skipped, which means no review ran at all.
  Decompose a count whenever a category is not a pass.
- A block already delivered whose grading you now know was too lenient:
  re-grade it in the next block's objective instead of letting the earlier
  verdict stand uncorrected.
- A status block padded into an artifact. Length is not rigor; the block is
  the honest answer until someone needs the ledger.

## Verification

```bash
grep -nE 'Status: (DONE|PARTIAL|BLOCKED|FAILED)' <report.md>
```

One match per block. Three `##` headers on a session reply, four on a written
destination. An artifact additionally proves its own self-containment — see
`references/artifact.md`.

Then read the block back from where it will be READ. A scratch file that
passes every check proves nothing about the text that reaches the operator:
hand-retyping a verified file into the chat answer re-introduces every
defect the suite just excluded — garbled and duplicated bullets, truncated
shas, invented URLs — and the typed copy diverges most in exactly the long
sections (Result, References) where the eye skims. Deliver the block as the
verified file (`MEDIA:` its path) or paste its bytes through, never from
recall; when the chat answer must carry the block inline, re-run the
header/status/credential greps over the ANSWER text after composing it.
A re-issued block with mangled lines is a worse outcome than a late one:
retract it in one line and re-deliver from the file.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it
  first. The mapping table in its `references/harness.md` names, per surface,
  the skill that carries the harness primitives (execution ledger, board/kanban,
  delegation, scheduler, CLI); its environment facts are what a block's
  figures are re-queried against.
- `sks-task` — fan-out; the child contract returns this block.
- `sks-bulk` — N/M batch reporting; the aggregation rule.
- `sks-investigate` — the finding plus proposal fills the block; its root
  cause is what an artifact then binds to evidence.
- `sks-humanize` — the voice pass over the prose sections.
- `sks-doc` — repo-resident documentation and wiki sync.
- `sks-design` — the visual pass an artifact borrows from.
- `sks-adversarial` — sandbox the comparison in when the measurement is
  destructive.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
