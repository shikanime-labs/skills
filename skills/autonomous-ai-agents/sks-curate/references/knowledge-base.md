# Knowledge Base Layout

The file layout for a large prose source — a book, a spec, a paper stack,
a documentation corpus — distilled from `virgiliojr94/book-to-skill` at
snapshot `9baabde`, MIT: a small resident index plus one file per chapter
on demand, so query cost tracks the question, not the source.
`references/learn.md` reads this when step 4 selects the knowledge-base shape.
This file owns the file layout only; what goes inside a unit is
`references/distillation.md`. A small source never gets this layout; one tight
`references/learn.md` per `sks-edit` `references/skill.md` is the default.

Upstream writes `chapters/ch<NN>-<slug>.md` plus root-level supporting
files. The catalog keeps references one level deep and topic-named, so the
same files live under `references/` with topic names. That is the one
adaptation; everything below is upstream structure.

- Index body
- Chapter files
- Supporting files
- Depth and budget
- Large-source access
- Inventory and reconciliation
- Fold-in
- Publication gates

## Index body

- `references/learn.md` is the resident core, loaded every session: the catalog
  skeleton per `sks-edit` `references/skill.md`, then four index sections
  after Procedure — Core Frameworks, Chapter Index, Topic Index,
  Supporting Files. Front-load it: context compaction truncates from the
  end, so the frameworks come before the indexes.
- Core Frameworks holds the source's central mental models and decision
  rules, written as "Use X when Y" and "Prefer X over Y because Z" — the
  toolkit a reader applies without opening a chapter.
- Chapter Index is a table — number, title, key frameworks — linking each
  row to its file. Topic Index is alphabetical, term to chapters; it is
  how a question finds the right file, so it is the load-bearing index.
- Tell the reader to load a chapter on demand, never up front: a reference
  file costs nothing until a question needs it.
- Scope & Limits closes the body: what the source does not cover, and any
  source images that were not read.

## Chapter files

- One file per chapter or major topic, named for the topic in kebab-case
  under `references/`, never for the chapter number alone.
- Each file is one distilled unit per `references/distillation.md`.
- Header, section, and table-of-contents rules are the references
  coherence rules in `sks-edit` `references/skill.md`.

## Supporting files

Three cross-cutting files, synthesized across the written chapter files —
never from the raw source — and skipped when the source does not earn
them:

- `glossary.md` — every significant term, alphabetical, each as
  `**Term** — definition (Ch N)`, under about 1,500 tokens.
- `patterns.md` — every technique: When to use, How, Trade-offs, under
  about 2,000 tokens.
- `cheatsheet.md` — the author's judgment, not a keyword list: decision
  rules such as "When X, do Y, because Z", decision trees, trade-off
  matrices, thresholds and defaults, tells and smells. Every line helps
  the reader decide something; under about 1,200 tokens.

## Depth and budget

Depth follows the purpose the request states. Reference only — the reader
looks things up — gets lean chapters with the decision-ready essentials.
Apply or think with the author gets study chapters that earn the extra
tokens with a worked example, explicit how-steps, and a why-it-works note;
never padding. Between two cells, take the lower budget and let depth come
from precision.

| Source | Reference | Study |
| --- | --- | --- |
| Text-heavy | 800–1,200 tokens | 1,000–1,800 tokens |
| Technical | 1,200–1,800 tokens | 2,000–3,000 tokens |

Per-file targets, not caps: files load on demand, so a larger chapter
costs tokens only when it is read.

## Large-source access

Treat the extracted text as a queryable corpus, not a single read. Past
about 50k tokens, pull slices instead of loading the file: count words,
locate chapter offsets with a heading grep, print only the chapter's line
range, and grep that a framework is actually mentioned before claiming it
in the index. A 200-page book is about 75k tokens; re-reading it once per
chapter costs millions of input tokens, while slices keep cost
proportional to the output.

## Inventory and reconciliation

- Inventory the chapters or topics first. Then run the per-unit loop in
  `references/distillation.md` — one unit read, written, and read back
  before the next; never load the whole corpus into conversation context.
- Discard each raw slice once its file is written; raw prose never lands
  on disk beside the skill.
- After the last unit, reconcile the `references/learn.md` index against the
  files on disk: none missing, none stale. A chapter written but not indexed is
  unreachable; an index line for a file never written breaks on the load.
- Never present a partial or truncated unit as complete: warn at the top
  of that file and in Scope & Limits.

## Fold-in

A covering skill already in the catalog is a fold, never a near-duplicate:
read its index and supporting files, merge revisions into the existing
chapter files, add new chapters after the highest existing number, merge
the glossary, patterns, and cheatsheet alphabetically, and regenerate the
index — then re-run the gates in `SKILL.md`.

## Publication gates

- Scan the finished files before reporting: every claim must sit inside
  its chapter's span in the source — `references/distillation.md`, Fidelity
  gate. A finding stops the report for human review; never silently
  rewrite or publish past it.
- Copyright: synthesized notes are not raw text, but a skill derived from
  third-party copyrighted material stays private. Publish only the user's
  own writing, openly licensed content, or material the user explicitly
  holds the rights to redistribute; access to internal material is not
  permission to disclose it.
