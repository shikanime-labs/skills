---
name: sks-doc
description: >-
  Use when documenting a project in docs/ or its wiki, recalling or recording
  long-term knowledge, distilling memory, or publishing a verified command as a
  gist.
user-invocable: false
version: 0.10.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on: []
  hermes:
    tags:
      - github
      - documentation
      - wiki
    related_skills:
      - sks-pr
      - sks-land
      - sks-repo
      - sks-task
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# Project Documentation

Maintain a project's technical documentation in two coupled surfaces. In-repo
`docs/` is canonical and PR-reviewed; it holds the detail agents and
maintainers read. The GitHub wiki is a rendered human index that links to it.
Two zones:

- **Technical documentation** (always) — architecture, delegation and
  fan-out mechanics, runbooks, procedure detail too heavy for a skill body.
- **User-facing pages** (when the repo has no dedicated docs site) — user
  guide, FAQ, reference. If a docs site already owns them, link from
  `Home` instead of duplicating.

## When to Use

- A verified command, script, config or output would be retyped or re-derived
  later: read `references/gist.md`, publish it as a gist and link it.
- A work loop closes a unit: read `references/record.md`, update the docs the
  change made wrong, and record the lesson where the next person or agent will
  find it.
- A task starts, or someone asks what is already known about a subject: read
  `references/knowledge.md`, Recall.
- "Distill the memory", "clean up what you remember", "save this to my notes":
  the same file, Distill memory or Add a note.
- "Write or update the canonical `docs/` page for <repo>."
- "Set up / enable the wiki for <repo>."
- "Add a page to <repo>'s wiki."
- "Backfill <repo>'s technical documentation into its wiki."
- "Document how to use / run / develop <repo> in the wiki."
- "Record an architecture decision (ADR) in `docs/adr/`."
- "Write an onboarding guide or a persona-targeted code walkthrough."
- "Audit the docs for rot: roles, links, and ADR index integrity."

Don't use for: user-facing documentation when the repo already has a docs
site or `docs/` pipeline that is the canonical source — link to it instead
of duplicating.

## Doctrine

1. In-repo `docs/` is canonical. Agent-facing and technical detail lives
   in the target repo's `docs/`, versioned and PR-reviewed. The wiki is a
   rendered human index that links outward — link, never fork. Scope is
   strictly SELF: pages document THIS repo's own internals, never another
   repo's automation. Cross-repo topics belong to their own repo's docs; at
   most link them.
2. One UI-only gate. The wiki flag is API-settable (the command lives
   in `references/github.md`), but the FIRST page can only be created in the
   web UI — no API endpoint covers page creation, and the `.wiki.git` remote
   does not exist until a page exists. Do it once by hand, record it as a
   manual step (same pattern as `sks-repo`'s auto-close toggle; CDP recipe:
   `references/wiki-home-cdp.md`), then every later change is a plain push.
3. No PR review on wiki content. Wiki pushes bypass branch protection
   entirely — that is the accepted trade-off for rendered, searchable,
   per-repo pages. Org-sensitive content follows the repo's visibility; when
   in doubt keep it in-repo under `docs/`.
4. `Home` is the index. Update it on every page add, move, or rename —
   an unlisted page is unreachable.
5. One owner per page. Head each page with the owner comment; unowned
   pages rot.

## Procedure

### 1. Enable the wiki (API)

Repo scoping rule: read `sks-harness` `references/shikanime.md` when scoping the
target repo — it names the orgs and the validation rule. Validate repo `R`
(`OWNER/REPO`) there, then probe the wiki flag, flip it when false and
verify it reads true — the commands live in `references/github.md`.

### 2. Create the first page (UI-only, once)

Create `Home` with a one-line index in the wiki's web UI — the page URL
is in `references/github.md`; a browser-automation recipe for the same
step is `references/wiki-home-cdp.md`. This is the only manual step;
record it as such ("manual: Home created in UI"). Skip if the wiki
already renders.

### 3. Write the canonical `docs/` page first

Author the detail in the target repo's `docs/` under a normal PR, reviewed and
versioned with the code. Keep each wiki page to a summary that links to it.
When technical detail already lives in the wiki from the earlier wiki-first
doctrine, move that body into `docs/` in the same PR, leave a linking stub on
the wiki, and delete the duplicate — never keep two copies.

### 4. Seed or sync index pages (normal git from here)

Clone the wiki remote, edit the index and the pages at its root, and
push — the commands live in `references/github.md`.

Seeding a full docset (backfill): write every index page locally first, then
land them in ONE commit — `Home.md` index plus one page per concern. Each page
links to the canonical `docs/` detail rather than repeating it. Link pages with
relative Markdown links. Head each page:

```markdown
<!-- owner: <team-or-person> | zone: technical|user | purpose: <one line> -->
```

### 5. Verify

The push landed on the wiki remote and `Home` renders in the UI listing
every page — the read-back commands live in `references/github.md`.

## Decision records (ADRs)

Capture architecture decisions as they happen, not in chat threads or
memory. Each decision is a numbered `docs/adr/NNNN-title.md` file with
context, the decision, the alternatives considered (each with why it was
rejected), and the consequences (positive, negative, risks). Status
lifecycle: `proposed → accepted → deprecated | superseded by ADR-NNNN`;
an index README lists them all. Capture on explicit signals ("record this
decision") and on implicit ones (a framework, database, or pattern choice
with stated rationale) — but never auto-create: confirm with the user
first, and present the draft before writing. Read `references/adr.md` for
the template, the index format, the capture workflow, and the do/don't
list.

## Walkthroughs and onboarding guides

Two reader-targeted artifacts, both built from real reconnaissance:

- **Code walkthrough** — a step-by-step path for one named reader (new
  joiner, architecture reviewer, PR reviewer, RCA investigator). Every
  step anchors to a real file and line, verified before writing; the
  narrative arc is orientation → module map → core execution path → one
  gotcha → what the reader can now do. Read
  `references/codebase-guides.md` for the persona table, the description
  rule, and the anchor-verification gate.
- **Onboarding guide** — a page scannable in two minutes: overview, tech
  stack, architecture, key entry points, directory map, one traced request
  lifecycle, conventions, common tasks, and a "where to look" table. Build
  it from reconnaissance (manifests, configs, entry points, test layout) —
  read selectively, verify against code, flag what could not be detected.

## Keep the docs from rotting

Long-lived projects rot at the documentation layer first. Assign every
existing doc surface one of four roles — roles matter, filenames do not:

- **Constitution** — the rules agents and contributors must obey, plus
  links to canonical detail. Must not become live status or duplicated
  policy.
- **Map** — what exists, where it lives, ownership, and where to look
  next. Must not become a health dashboard or event ledger.
- **Status** — current health, blockers, thresholds, and the
  intentional-removal delete-zone. Must not become structural reference
  or history.
- **History** — durable decisions, removals, replacements, and material
  incidents. Must not become a duplicate of every commit.

Leave out what goes stale. Do not write counts ("eight plugins"), version
numbers, or other values that change without anyone editing the page. Say
"the plugins", or link to the file that holds the value. Keep an exact value
only when the reader needs it to act. Read "Values that go stale" in
`references/governance.md` for what to keep and how to reword.

One canonical owner per fact — the same discipline as the per-page owner
comment, one level up: other files link to the owner, never copy it.
Inventory the existing sources before creating anything; reuse in place,
add a section only when a role is genuinely missing, ask before a new
top-level file. Wire the harness honestly: keep the agent-instruction file
short, signpost to the canonical map, status, and history instead of
copying them, and never claim a doc is read automatically unless real
wiring loads it. Docs are evidence, not executable truth: verify
operational claims against code, tests, and config before acting, and
record discrepancies instead of silently picking a source. Update only the
role a change affects. Read `references/governance.md` for the role
contract, the adoption template, and the integrity audit.

## Pitfalls

- **Page-creation API does not exist.** No API covers wiki page creation
  (the probed endpoints are in `references/github.md`). The `.wiki.git`
  remote 404s until the first UI page exists — do not retry the clone before
  then.
- **Wiki pushes bypass review.** No ruleset, no branch protection, no PR.
  Deliberate trade-off — do not use the wiki for content that needs review.
- **Duplicating in-repo `docs/`** — `docs/` is canonical once it exists.
  Link it from wiki pages; never fork the same fact into both surfaces.
- **Counts and versions in prose** go wrong at the next change, and nobody
  notices. Search the edited pages for them before the pull request opens.
- **Stale `Home` index** — a page added but missing from `Home.md` is
  unreachable. Update the index on every add/move.
- **Unowned pages** — add the owner/zone/purpose comment or the page rots.
- **Fresh clone before first page** — the remote only materializes after
  step 2; script around it, do not hand-wave the 404.
- **Backfilled ADRs without a date.** A past decision recorded later must
  note the original date, or the history lies.
- **Recreated deletions.** An intentional removal that is not recorded in
  the status delete-zone gets rebuilt; record the reason and the
  replacement when removing.

## Verification

The wiki flag reads true, the wiki remote has a HEAD, and `Home` renders
in the UI listing every page — the read-back commands live in
`references/github.md`. A written ADR or guide links from its index — the
ADR README or `Home`; an unlisted page is unreachable.

## Memory loop

Before reporting, recall per `references/knowledge.md`: wikis that keep
lagging, pages that keep drifting, the source that settled it last time. After
it, record one line per durable lesson.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first.
- `references/github.md` — the GitHub mechanics this body defers: the wiki
  flag flip, the first-page web UI step, the page-creation API gap and the
  wiki git remote; load it when enabling, creating, syncing or verifying
  a wiki.
- `references/record.md` — the closing step of every work loop: docs first,
  then the lesson and its home.
- `references/knowledge.md` — the layers of long-term knowledge: recall at the
  start of a task, notes in the knowledge base, and distilling memory.
- `references/adr.md`, `references/codebase-guides.md`,
  `references/governance.md` — the ADR template and workflow, the
  walkthrough and onboarding mechanics, and the role contract and integrity
  audit; the sections above name when each loads.
- `docs/agent-workflow.md` — load when the documentation task needs the
  family map or the coordination ladder.
- `sks-repo` — new-repo bootstrap; flips the wiki flag and records the
  Home-in-UI step.
- `sks-issue` / `sks-pr` — code changes still go through issue → PR; the
  wiki documents the result.
- `sks-task` — fan-out mechanics; its per-repo technical detail belongs in
  each repo's `docs/` under this skill, with the wiki as an index.

## Execution ledger

Track one entry per work item in the execution ledger (`sks-task`).
