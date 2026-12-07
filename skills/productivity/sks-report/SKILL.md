---
name: sks-report
description:
  "Use when a body of work needs a durable analytical report — migration,
  incident, comparison, or architecture decision — measured from real
  snapshots and closed with gains, costs, and a verdict."
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - reporting
      - analysis
      - evidence
      - artifact
      - migration
    related_skills:
      - sks-tldr
      - sks-investigate
      - sks-doc
      - sks-adversarial
      - sks-design
      - sks-humanize
platforms:
  - linux
  - macos
  - windows
---

# Report Artifact

A status block closes a loop for the operator who was there. A report explains
a body of work to a reader who was not — and it has to survive that reader
checking the numbers. The difference is measurement: every figure is
re-derived from a snapshot, and every claim names the file or command behind
it.

This skill owns the durable analytical document: migration assessments,
incident post-mortems that compare states, architecture decisions,
before/after evaluations. It does not own the end-of-loop block
(`sks-tldr`), project knowledge that lives in the repo (`sks-doc`), or a
reusable snippet (`sks-gist`).

## When to Use

- "Write a report on what we gained from X", "assess this migration",
  "compare the old and new system", "post-mortem on the incident".
- A decision is already made and now needs a defensible document — one that
  a reviewer, an operator, or a future maintainer will read without you in
  the room.
- The claim is quantitative. If nobody will check the numbers, a status
  block suffices; if they will, this skill applies.
- A post-mortem, once the root cause is already known: the report binds an
  established finding to evidence and costs. While the cause is still
  unknown, the loop is `sks-investigate` — a report written over a guess
  documents the guess.
- Not for closing a work loop — that is `sks-tldr`. Not for docs that
  describe current behaviour — that is `sks-doc`. Not for UI or deck design
  critique — `sks-design` owns the visual pass.

## Procedure

1. **Materialize both states before writing a word.** Never describe a change
   from changelogs, release notes, or memory: they record intent, not what
   shipped. Clone the target at the two revs and read the trees. Cheap and
   sufficient for a big history:

   ```bash
   gh repo clone <org>/<repo> now -- --depth=1
   git clone --depth=1 --branch <baseline-tag> <url> before
   ```

   For a file that no longer exists at head, read it from the baseline
   without checking out: `git show <tag>:<path>`.

2. **Pick the baseline that makes the comparison fair, and say why.** The
   honest baseline for a replacement is the *last* tag carrying the old
   shape, not the first tag carrying the new one — comparing a mature system
   against a young one attributes gains to age instead of to the change under
   review. State the choice in one sentence in the scope section; a reader
   who disagrees can move the baseline and rerun.

3. **Measure inside a stated scope.** Declare what is counted and what is
   excluded, then keep both states inside it. The exclusions belong in the
   command, not only in the prose — a prune that lives in your head is a
   number nobody can reproduce:

   ```bash
   find <scope> \
     \( -name node_modules -o -name dist -o -name .git \) -prune -o \
     -type f \( -name '*.ts' ! -name '*.d.ts' ! -name '*.spec.ts' \) \
     -print0 | xargs -0 cat | wc -l
   ```

   Prune `node_modules`, `dist`, and `.git`; drop `*.d.ts` alongside the
   spec files. Generated clients are pruned by path, not by pattern — name
   the directory in the prune list. Exclude the frontend and shared
   libraries when the subject is the server, or the comparison silently
   becomes a repo-size report. A metric that only looks good because of an
   unrelated addition is a fabricated metric — drop it or label it out of
   scope.

4. **Build a ledger, then argue from it.** One table: dimension | before |
   after | reading. The reading column is where judgement goes, and it must
   be a claim the two number columns support. Prefer a ratio or a
   distribution over a raw total — "test lines per production line: 0.34 →
   1.00" carries an argument that "7 552 → 24 328 test lines" does not.

5. **Frame each gain as a mechanism, not an adjective.** "Better
   architecture" is not a gain; "configuration is parsed once at boot by a
   schema, so a malformed variable blocks startup instead of surfacing as
   `undefined` in one code path" is. Each gain gets a file, a symbol, or a
   command as evidence on the spot, not in an appendix the reader never
   reaches.

6. **Write the costs section before the verdict, and mean it.** A report with
   only gains is a sales document. The costs rows are the ones you would
   rather not write: the maintenance bill the new tests create, the
   strictness that moved backwards, the security header that lost its
   middleware, the environment variable still documented but no longer read.
   Then read the project's own docs back — a maintained architecture map with
   explicit `à porter` / `à arbitrer` labels is the best source of open
   deltas, and quoting it proves the gaps are known rather than hidden. Check
   the cheap claims yourself (`gh api` on the npm registry, a `curl` probe);
   anything with a shelf life gets a date stamp.

7. **Close with a verdict per audience, and one headline number.** Operators,
   maintainers, and the product owner care about different rows of the same
   ledger; say what each one gets. End on the single number you want the
   reader to keep, and make sure it is a ratio you can defend.

8. **Ship the artifact, then verify it by reading it.** A deliverable that
   leaves the repo is a single self-contained file — inline CSS and SVG, no
   external asset, no CDN font, opens offline by double-click. Then render
   it and read the render as an image, at more than one scroll offset:
   tables that look correct in source collapse into unreadable columns, and
   a chart label overlaps its neighbour at exactly one width. Fix the render,
   recapture, and say which screenshots you read. Repo-resident
   documentation is `sks-doc`'s job, not this artifact.

## Shape

```
Kicker + title        what this report is
Lede                  the finding in two sentences, not the agenda
Scope & method        the two snapshots, the counting rule, the exclusions
Timeline              how the change actually landed, with dates
Ledger                dimension | before | after | reading
Gains                 mechanism + evidence, numbered
Costs & open deltas   what got worse, what the project itself says is unfinished
Verdict               per audience, then one headline number
Evidence base         every artifact the figures came from
```

The last section is what separates a report from an argument. It lists the
revs, the pull requests, and the grep families — enough that a reader
reproduces a row without asking.

## Pitfalls

- **A suspicious number that you "fix" before re-deriving.** A chart figure
  that looks inflated may be correct: recount it from the source in the unit
  the caption names before touching it. Correcting a true number corrupts the
  report and is invisible afterwards.
- **The wrong counting unit.** `proxy_pass` lines and `location` blocks give
  different totals for the same file, as do "files touched" and "modules".
  Name the unit in the caption; a reader who recounts in another unit must be
  able to reconcile, not conclude you erred.
- **Changelog archaeology instead of a diff.** Release notes describe what
  the team intended; the tree describes what a user got. The two disagree
  exactly where it matters — a revert, a hotfix, a feature pulled back.
- **Raw totals where a ratio belongs.** Bigger code can be the honest
  outcome of a rewrite. Without a denominator the reader cannot tell growth
  from bloat.
- **An evidence line that says "verified".** Not evidence. Paste the command
  and its output, or link the file at a pinned rev.
- **A gains-only report.** If the costs table is empty, the analysis is
  incomplete, not clean.
- **Auto table layout with code in cells.** Long paths force one column wide
  and squeeze the rest; set `table-layout: fixed` with an explicit colgroup,
  then look at the render.
- **The artifact that needs the network.** A linked stylesheet, a hero image,
  or a web font turns a document into a page that breaks in a year. A
  citation hyperlink is not a dependency — the distinction is load-versus-
  click, and only load matters.

## Verification

```bash
# every figure re-derivable from the two snapshots
git show <baseline-tag>:<path> | ...        # before
git show HEAD:<path> | ...                  # after

# the artifact loads nothing: no remote stylesheet, script, image, or import
grep -nE '<(link|script|img)[^>]+(src|href)="https?://|@import' report.html
# no output = self-contained; a citation <a href="https://…"> is fine
```

Done when every ledger row traces to a command, the costs section has real
rows, the render was read at two offsets, and the evidence base names each
source. Prose voice inside the sections runs `sks-humanize`; the ledger
cells, commands, and quotations stay literal.

## See also

- `sks-tldr` — the end-of-loop status block this report is not.
- `sks-investigate` — root cause that a post-mortem report then binds to
  evidence.
- `sks-doc` — repo-resident documentation and wiki sync.
- `sks-design` — the visual pass a report artifact borrows from.
- `sks-adversarial` — sandbox the comparison in when the measurement is
  destructive.
- `sks-humanize` — the voice pass over the prose sections.
