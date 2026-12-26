---
name: sks-discussion
description: >-
  Use when opening an RFC Discussion in the target org as the pre-issue stage:
  converge on the problem, then derive the issue.
version: 0.3.2
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-comment
      - sks-edit
      - sks-triage
  hermes:
    tags:
      - github
      - discussions
      - rfc
    related_skills:
      - sks-triage
      - sks-issue
      - sks-plan
      - sks-harness
      - sks-comment
      - sks-edit
platforms:
  - linux
  - macos
  - windows
---

# Discussion

Pre-issue RFC (lifecycle **discussion → issue → issue comments → PR**, see
`sks-dev`): converge on the problem, then derive the issue (`sks-issue`) and
link back — do NOT keep solving here. Prose rules (English only, `@` escaping,
no-wrap) are owned by `sks-edit` `references/github-text.md`.

For shikanime-org specifics (discussion surfaces), read
`sks-harness` `references/shikanime.md` when operating in a shikanime org. For
cloud-pi-native specifics (console repo: Issues disabled/Discussions active,
French house structure, General/Ideas categories), read
`references/cloud-pi-native.md` when working in the cloud-pi-native/console
repository.

Body = short context + the open question(s) + affected repos. No acceptance
criteria, no `- [ ]` tasklist (that is issue scaffolding — belongs in the
derived issue). No solution written here; the discussion converges on the
problem, the issue carries the gate. See `references/example-discussion.md` for
a filled example.

## When to Use

"RFC for <design>" / "discuss X before an issue" — problem unsettled; no issue
can be stated yet.

## Validate the why

Before converging a feature or product-direction question, run the
diagnostics — an RFC that skips them converges on the wrong problem:

1. Who is this for? A specific person, not "developers".
2. What is the pain? Quantify: how often, how bad, what do they do today?
3. Why now? What changed that makes this possible or necessary?
4. What is the 10-star version? If money and time were unlimited.
5. What is the MVP? The smallest thing that proves the thesis.
6. What is the anti-goal? What is explicitly NOT built.
7. How do you know it works? A metric, not vibes.

Record the answers as the discussion's context, with a go/no-go
recommendation — that is the product brief. A no-go is a valid convergence:
record it and do NOT derive an issue from it. When choosing between
candidates, score each on impact (1-5) × confidence (1-5) ÷ effort (1-5),
then apply the runway, team-size, and dependency constraints. Before a
launch or first-use claim, audit time-to-value: walk the product as a new
user, time each step to the first win, and name the top three friction
fixes. Every recommendation carries a specific next step — the output is an
actionable brief, not an essay.

## Surface state

Which repos have Discussions enabled is an org fact (for the shikanime
surface, read `sks-harness` `references/shikanime.md` when operating in a shikanime
org). Probe before assuming — read `references/github.md` when a repo's
discussion surface is in doubt; it carries the probe and the enable
command.

- Cross-repo / org-level RFC → the org-level `.github` repo (the only
  enabled surface in the shikanime org — per `sks-harness` `references/shikanime.md`).
- Repo-specific RFC → ask user, or if administering: verify admin rights
  on the repo first, then enable Discussions there (both commands in
  `references/github.md`).
- NEVER fake a discussion as an issue; if no surface is available, say so and
  stop.

## How to Run (GraphQL — no REST)

English. Get the repository and category ids with the query in
`references/github.md`, then create or update per `references/create.md` —
read it before the first write: the request envelope rule, the mutation,
the body shape, and the edit path live there. Replies on the discussion
(reading all comments, replying, updating or moderating old ones) are
comment mechanics — owned by `sks-comment`; the body above is this
skill's only surface.

## Pitfalls

- **Creating before probing.** Creation on a repo with Discussions disabled
  answers 404; probe the surface first.
- **Passing variables with `-F variables=@file`.** It fails with
  `invalid value`; send the whole request through the `--input` envelope.
- **Solving in the thread.** A solution written here is lost to the ledger;
  it belongs in the issue's comments once the issue exists.
- **Looking for an edit subcommand.** The CLI has none for discussions; body
  edits go through the update mutation in `references/create.md`.

## Verification

Read the discussion back — the query lives in `references/github.md`.

Confirm title/body/category + body stays context + open questions. Label
coverage mirrors `sks-triage`; a discussion has no assignee,
milestone, or project surface — labels + category are the whole metadata set.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-edit` `references/github-text.md` — prose rules this skill delegates.
- `sks-issue` — derive the issue once converged.
- `sks-triage` — triage, lifecycle routing, closure.
- `sks-plan` — decomposes the converged direction into a milestone.
- `sks-gist` — host RFC evidence artifacts too long for the discussion body
  at a stable URL.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
