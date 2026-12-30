---
name: sks-issue
description: >-
  Use when opening an RFC discussion or an issue in an org repo, or refining an
  issue to convergence: problem statement, command-decidable acceptance
  tasklist, create then triage.
user-invocable: false
version: 0.8.2
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-comment
      - sks-edit
      - sks-task
      - sks-triage
  hermes:
    tags:
      - github
      - issues
    related_skills:
      - sks-pr
      - sks-harness
      - sks-comment
      - sks-edit
      - sks-triage
      - sks-task
platforms:
  - linux
  - macos
  - windows
---

# Issue Creation

Open issues in the org repos; language and repo scoping rules live in
`sks-harness` `references/shikanime.md` (load it when working in an org repo).
Open the issue before the PR, link it via `sks-pr`. This skill owns the issue
order — create (procedure below) → triage (step 3). Refinement to convergence is
a separate loop, `references/refine.md`, run on demand; it is not part of this
procedure.

Prereqs: authenticated to the forge for the target repo; target it directly
on every command — the status read is in `references/github.md`.

## When to Use

- "RFC for <design>", or the problem cannot be stated yet: read
  `references/discussion.md`. An org discussion settles it before any issue.
- "Create a new org issue."
- "Track and manage a GitHub issue."
- "Verify issue exists before opening a PR (issue-first policy)."
- "Open and set up an issue" / "take this problem through to a triaged
  issue" — create → triage, this skill.
- "Refine the issue to convergence": read `references/refine.md`, a separate
  loop outside this procedure.

## Procedure

### 0. Check for existing issues

Search before creating to avoid duplicates — open and recently closed issues
by keywords (the search lives in `references/github.md`).

If an open (or recently closed) issue matches, surface the `#N` and confirm with
the user whether to reuse it instead of opening a new one. Only create when no
matching issue exists (or the user explicitly wants a fresh ticket).

### 1. Repo + type

Create the issue in the target repo with a summary title and the type label
(the create command lives in `references/github.md`).

- Bug takes the `bug` label; feature takes the `enhancement` label.
- Verify the repo carries the label first (the label list is in
  `references/github.md`).

### 2. Body = problem statement only

Prose rules (free text, no wrapping, no formatter runs, `@` escaping, evidence
style, comment etiquette) come from `sks-edit` `references/github-text.md`;
load it for any body or comment writing — they are not restated here.

- A bare `@name` in prose pings that user/team — wrap any literal `@` in a
  code span (rule owned by `sks-edit` `references/github-text.md`).

Body = clean problem statement (Description, reproduction steps, affected
version, impact). Post root-cause / investigation findings as a **comment**
(from a file — the comment command is in `references/github.md`), never in
the body — it must stay stable for triage. Comment mechanics — the
directed-value bar, look-back loop, and update/rectification — are owned by
`sks-comment`. The issue is a clean conversation, not a
notebook: concluded findings + open questions only, never raw reasoning/status
chatter; interim comments deletable after convergence.

Encourage a Mermaid diagram (e.g. `flowchart TD`) in the body when a visual
aids the reader — rendered inline by GitHub (rule owned by `sks-edit`
`references/github-text.md`); the diagram is optional reinforcement, never a
substitute for the prose.

Acceptance criteria: a `- [ ]` tasklist, each item phrased so a command can
decide it. An item is done only once its check ran, never from memory; an
impossible criterion is struck with a comment, never dropped, and one a
discovered constraint forces is marked revised with the constraint stated —
never quietly worked around. Candidate solutions belong in comments, not
tasklist/body.

Scale the depth to the risk. A clear low-risk change ships with the tasklist
alone; a high-impact change — security, persistent data, migration, external
API, compliance, meaningful cost — first surfaces its blocking decisions:
unresolved choices that could create material security exposure, data loss,
or an irreversible change get explicit confirmation before implementation;
everything else does not block.

Each criterion names its trigger, the expected observable outcome, any
prohibited side effect, and how it is verified; "correctly", "securely",
"fast", "robust" without observable evidence are not criteria. Separate
discovered facts (technical, read from the repo) from product or business
constraints: the latter come from the user or a product artifact, never
inferred from code, and ride as assumptions to confirm.

Comments follow the prose rules in `sks-edit` `references/github-text.md` and
the comment policy in `sks-comment`: lead with the conclusion, cite evidence,
stop. One subject per comment — split unrelated findings into separate
comments.

**Templates: query, then conform.** No body shape lives in this skill — query
the repo before writing the body and use whatever template the repo presents:
a repo-local template directory or file, then the org-level template repo when
the repo ships none (the locations, the typed-form rendering and the form's
config keys are in `references/github.md`; probe and fetch owned by `sks-edit`
`references/github-text.md`). A template found at any location wins: fill its
sections and keep its headings verbatim — a typed form renders each field
label as a heading — with the acceptance-criteria tasklist riding in whichever
section fits. Cross-check the form's labels against the repo's label list
before flagging or passing a label. A repo that disables blank issues: never
bypass a form with a blank body; questions route to Discussions, not issues.
No template at any location: the fallback shape in `sks-edit`
`references/github-text.md` (Fallback Body Shapes).

Keep the body stable; post findings/root-cause as an issue comment and
cite concrete evidence (the exact `- old` → `+ new` diff lines, or command
output), not prose summaries. Interim comments may be deleted after
convergence. The issue shape is issue-only — the PR body must not reuse it
(the PR side queries the same way, `sks-pr`). More references than the
template's section holds may be posted as comments to steer resolution, but
proof of the solution belongs in the PR. Close deliberately — ledger
verified N of N after final merge.

### 3. Triage metadata

Delegate to `sks-triage` before this skill is done: it sets every
empty, determinable field (type, labels, assignee, project);
rules live there. Labels ride step 1's create command — type, assignee,
project, and issue fields exist only after this step. Triage never sets a
milestone: pass one at creation only when `sks-plan` or the user named it. A
labels-only issue is the known miss, not a triaged one; the verification
read-back must cover every class or triage did not happen. NEVER FORGET
to self-triage.
Use `sks-triage/references/issue.md` for defaults and applicability:
`Reproduce` belongs to `Bug` only, the other four fields apply to every
issue type. An empty applicable field is drift.

Clone-free field writes: the create command returns the issue URL, not a
JSON record — parse the number from the URL. The issue type is a separate
GraphQL write whose inputs, the sibling-type caveat and the read-back live
in `references/github.md`. Outside a Git checkout, address the repo
explicitly on every command or it cannot resolve the repository.

### 4. Filed but not planned (optional close)

When the operator wants a forensic record kept but the work is explicitly
rejected ("file an issue but not planned"), create the issue through the
normal procedure above — problem-statement body, command-decidable
acceptance tasklist, evidence comments — then close it in the same sweep
with the not-planned reason and a comment saying why (the close command,
its literal reason value and the read-back state are in
`references/github.md`):

- Do NOT omit the acceptance tasklist because the issue is born closed —
  the ledger stays decidable for whoever revisits the decision, and a
  stripped body loses the forensic value that motivated the filing.
- Do not set triage metadata (assignee, milestone, board card) on a
  close-as-not-planned issue — triage is for work that will happen; only
  labels ride the create command per step 1.

## Pitfalls

- Wrong repo — always use the org repo.
- Rewriting body with findings — findings go in a comment.
- Inventing labels the repo lacks — verify against the repo's label list
  first (`references/github.md`).
- Language and template rules live in `sks-harness` `references/shikanime.md`;
  follow them.

## Verification

Read the issue back — number, title, labels, assignees, milestone, project
items and type (the read is in `references/github.md`). Confirm title +
label set; issue in org repo. Set-up is complete when
the body is a stable problem statement with a converged `- [ ]` ledger
and triage metadata is set: issue type set, labels non-empty (labels
alone are the known miss, not triage), every org-level issue field
applicable to the issue type has a value, the default assignee
(participation role — always set), and a
board card with Status `Ready` (`Backlog` only with a parked rationale)
— the authoritative check is the board's item list filtered to the issue
number (shows Status + custom Fields; fix with the board's item edit — both
in `references/github.md`). A null `milestone` is
normal: triage never sets one.

## Repo-specific notes

Read `references/cloud-pi-native.md` when opening or refining
issues in cloud-pi-native repos (French artifacts, `Refs` linking, per-repo
gates).

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first.
- `references/github.md` — the GitHub issue commands (duplicate search,
  create, labels, comments, template locations, issue-type write,
  not-planned close, verification read-back); the body names the load
  condition at each step.
- `sks-edit` `references/github-text.md` — prose rules. `sks-comment` —
  comment mechanics.
- `references/discussion.md` — the pre-issue stage. `sks-pr` — links back via
  Development metadata.
- `references/refine.md` — refinement to convergence, a separate loop.
  `sks-triage` — run after creation.
- `sks-doc` `references/gist.md` — verified snippets too long for a comment.
  `sks-tldr` — the status word closes the issue's ledger. `sks-doc` — docs sync.

## Execution ledger

Track one entry per work item in the execution ledger (`sks-task`).
