# Issue Scope

The single-issue triage flow. Load when the dispatch names one issue
(quotes around "triage #N", "assign metadata to #N", "requalify #N",
"audit whether #N is complete"); repo and org sweeps follow the
umbrella's own steps 2–3 with this reference as the per-item rules.

Core model: fill every field **empty on the issue** and **derivable from
its content**; never invent a repo-lacking value; discover the repo's
supported values first with `scripts/discover-metadata.py` (source of
truth — set only values it lists; milestones are not a triage class).

- Single-issue flow: the procedure below (fetch → discover → decide →
  apply → verify → close/requalify).
- Closures: `issue-close.md` — per-reason close commands, planning
  statuses, duplicate pointers.
- Org facts: `issue-scope-shikanime.md` (shikanime orgs),
  `issue-scope-cloud-pi-native.md` (cloud-pi-native repos).
- Requalification invariants (never silent, state is a field, links move
  too) are owned by the umbrella's step 4 and bind this flow.

## Procedure

### 1. Fetch

```bash
gh issue view "$N" --repo "$R" --json number,title,body,labels,assignees,milestone,projectCards,blockedBy,blocking
gh api repos/"$R"/issues/"$N" \
  --jq '{type: (.type.name // ""), parent: (.parent_issue.number // null)}' \
  # type/parent (not exposed by `gh issue view`); `.type` is an OBJECT —
  # `.type // ""` returns the raw object and breaks @tsv formatting
```

### 2. Discover available metadata

Run from the skill directory — `scripts/` resolves against the skill dir,
not the target repo:

```bash
python3 <skill-dir>/scripts/discover-metadata.py "$R"
```

Read the full output before deciding anything: labels, milestones, projects,
assignees, issue types, fields. Missing sections (no milestones, no projects)
mean those fields stay empty.

### 3. Decide each field (apply only if empty + value exists in repo)

**Audit body completeness first.** Before deriving any field from the content,
compare the body with the template the repo actually ships: the query order and
fallback shape live in `sks-edit` `references/github-text.md` ("Templates:
query, then conform"), never hardcoded here. A required section that is absent,
empty, or still placeholder text is a completeness gap: post one comment naming
the exact sections (`gh issue comment --body-file`, one subject per comment per
`sks-comment`) and ask the author to fill them. Never rewrite the body during
triage — authoring is `sks-issue`'s job — and never derive a field from a
section that is missing; fields come from the content that is actually present
plus other evidence. Report the gap in the triage result. In requalification
(step 7), a body edited to close a completeness gap is moved evidence:
re-derive only fields whose derivation changed.

- **type** — if empty and the repo has issue types: map by meaning
  (defect/regression→`Bug`, new capability→`Feature`,
  task/tracking→`Task`). Set only a name from the step-2 issue-types list —
  never invent. Apply with `gh issue edit "$N" --repo "$R" --type <name>`.

- **labels** — best match by meaning (defect→`bug`, new
  capability→`enhancement`, doc→`documentation`); add an area label only if
  it exists. Drop any not in the step-2 list — never invent.

- **assignee** — if none: the org's default assignee (rule in
  `issue-scope-shikanime.md`) when it appears in the step-2 assignee
  list; else `ASSIGNEE=$(gh api user --jq .login)`. Always assign —
  the role is participation, not machine-routability.

- **milestone** — if none and milestones exist: which convention applies is an
  org fact (`issue-scope-shikanime.md`); apply it, never a hardcoded scheme.

- **project** — if a Projects V2 board exists and this is unboarded:
  `--add-project "<title>"` (title, not number). Skip if ambiguous.
  After onboarding set Status `Ready` on the card (ids in `sks-project`)
  when triage is complete; leave it in `Backlog` only with a parked
  rationale.

- **relationships** — set only when derivable from content/links, never
  invent:
  - parent: `--parent <number>` if the issue is clearly a child of `#M`.
  - sub-issues: `--add-sub-issue <n>,<n>` for explicitly listed children.
  - blockers: `--add-blocked-by <n>` / `--add-blocking <n>` only when the body
    or a linked issue states the dependency. Empty + no textual signal → skip.

- **fields** — custom fields live on the _project item_, not the issue; the
  step-2 repo probe cannot see them. After adding to a project, take the
  inventory from the board itself — `gh project field-list <number>
  --owner <board-owner>` — and decide EVERY field: fill when derivable from
  content, skip with a named reason when human-owned (Size, Estimate, Target
  date). Decided is the bar, not filled — a silent skip is the defect. Set
  via `gh project item-edit` / GraphQL (`updateProjectV2ItemFieldValue`);
  org-level issue fields follow `issue.md`.

- **pinned** — the repo's pin list is not a metadata field `gh` reads;
  pin only on explicit instruction (the operator names the issue), never
  as a sweep side effect. GraphQL only — REST has no pin endpoint:

  ```bash
  # read: which issues are pinned
  gh api graphql -f query='{ repository(owner:"<org>", name:"<repo>")
    { pinnedIssues(last:20) { nodes { issue { number } } } } }'
  # both mutations take the ISSUE's node id (issues/<N> .node_id);
  # pinIssue on a PR node fails NOT_FOUND — issues only
  NODE=$(gh api repos/"$R"/issues/"$N" --jq .node_id)
  gh api graphql -f query='mutation($i:ID!){ pinIssue(input:{issueId:$i})
    { issue { number } } }' -f i="$NODE"
  gh api graphql -f query='mutation($i:ID!){ unpinIssue(input:{issueId:$i})
    { issue { number } } }' -f i="$NODE"
  # the payload return field is `issue` — `pinnedIssue` /
  # `pinnedIssues` error with undefinedField (observed live)
  ```

- **transfer** — if the issue clearly belongs in another org repo (wrong
  repo, not merely a wrong label), move it rather than triaging in place.
  Transfer preserves comments, labels, and the cross-link:

  ```bash
  gh issue transfer "$N" "$DEST_REPO"        # DEST_REPO = OWNER/REPO
  ```

  Confirm the destination exists and that the transfer is accepted before
  proceeding. Do **not** also edit or close the source issue — transfer
  empties it.

### 4. Apply

```bash
gh issue edit "$N" --repo "$R" --type "Bug"          # only if empty + enabled
gh issue edit "$N" --repo "$R" \
  --add-label "bug" --add-label "area/..."
# --add-label, never --label
gh issue edit "$N" --repo "$R" --add-assignee "$ASSIGNEE"
gh issue edit "$N" --repo "$R" --milestone "<title>"
# milestone by TITLE, not number — '37' fails with "'37' not found"
gh issue edit "$N" --repo "$R" --add-project "Roadmap"        # title, not number
gh issue edit "$N" --repo "$R" --parent <number>             # only if derivable
gh issue edit "$N" --repo "$R" --add-blocked-by <n> --add-sub-issue <n>,<n>
# pin: only on explicit instruction — pinIssue/unpinIssue, step 3
# fields: only after --add-project, via `gh project item-edit` / GraphQL
```

### 5. Verify

```bash
gh issue view "$N" --repo "$R" --json number,title,labels,assignees,milestone,projectCards,blockedBy,blocking
gh api repos/"$R"/issues/"$N" \
  --jq '{type: (.type // ""), parent: (.parent_issue.number // null)}' \
  # confirm type + parent landed
gh api repos/"$R"/issues/"$N" --jq '{type: (.type.name // "-"),
  labels: [.labels[].name], assignees: [.assignees[].login],
  fields: [.issue_field_values[] |
    "\(.issue_field_name)=\(.single_select_option.name // .value)"]}' \
  # sweep read-back: every class written shows in one envelope
gh api graphql -f query='{ repository(owner:"<org>", name:"<repo>")
  { pinnedIssues(last:20) { nodes { issue { number } } } } }' \
  # confirm pin landed (or came off) in the read-back — never the mutation return
```

### 6. Close issues that will not be worked

See `issue-close.md` for the per-reason close commands. Always close with a
rationale; never silently close. Ask the user for free-text `REASON` — never
guess or reuse a generic string. Post a comment first, then close.

## Verification

```bash
gh issue view "$N" --repo "$R" --json number,title,labels,assignees,milestone,projectCards,blockedBy,blocking
gh api repos/"$R"/issues/"$N" \
  --jq '{type: (.type // ""), parent: (.parent_issue.number // null)}'
gh project item-list <number> --owner <board-owner> --limit 200 --format json \
  --jq '.items[] | select(.content.number == <N>)'
# board read-back: every custom field on the card is decided — set, or
# skip recorded with its reason; unset-and-unnamed fails triage
gh issue view "$N" --repo "$R" --json body
# completeness: every required template section is present and filled, or
# one comment names the exact gaps — never a field inference from emptiness
gh api graphql -f query='{ repository(owner:"<org>", name:"<repo>")
  { pinnedIssues(last:20) { nodes { issue { number } } } } }'
# pin read-back: the issue appears in (or is absent from) the pin list
```

### 7. Requalify from moved evidence

A triaged issue re-enters triage when its evidence moved after the fields
were set: the body edited (problem statement or scope changed), a comment
stating a fact the metadata predates, or a linked PR landing a diff that
outgrew the labels. Re-run steps 2–5 over the current evidence, changing
only fields whose derivation changed — same discover-first guard, same
meaning-match, never invented values. Every changed field posts a trail
comment on the issue — field, old → new, and the evidence that forced it
(`gh issue comment --body-file`). A requalification with no trail comment
is a silent metadata edit: the defect this step exists to prevent.

State is one of those fields: when the evidence shows the issue already
landed (linked merged PR), is invalid, or is a duplicate, the outcome is
the state move — trail comment first (old → new state plus evidence),
then close as `completed`, `not planned`, or `duplicate`
(`issue-close.md`); never close silently.

## Pitfalls

- **Statuses are per repository, set over the API** — every issue carries a
  planning status (`Backlog`, `Todo`, `In progress`, `In review`, `Done`,
  `Not planned`, `Duplicate`) beside `state`/`state_reason`. `gh issue
  close` sets only the reason; the status moves via the GraphQL
  `setIssueStatus` mutation or a REST PATCH with `status`, and its ids
  differ per repo — list them with `repository.planningStatuses` first.
  Full recipes: `issue-close.md`.

- **Pin and unpin are GraphQL-only** — REST has no endpoint. `pinIssue`
  and `unpinIssue` both take the issue's node ID and both return
  `issue`; no `unpinPinnedIssue` mutation exists (`undefinedField`,
  observed live). `pinIssue` on a PR node fails `NOT_FOUND` — issues
  only. A pin is a repo-level display decision on the front page —
  explicit instruction only, never a sweep side effect, and a
  requalified pin change gets a trail comment like any other field.

## Execution ledger

Track the work in the harness todo toolset (`todo_list`): one entry per
work item (gate, review round, investigation phase, issue, or hypothesis
check; one plain entry for a single short action), marked complete only
when the item's gate has passed and the read-back confirms it, and marked
skipped with a reason when the item does not apply — the todo list is the
execution record; status prose only reports outcomes.
