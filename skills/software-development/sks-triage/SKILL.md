---
name: sks-triage
description:
  "Use when triaging org issues, PRs, discussions, or notification queues: sweep a repo or org, assign empty context-derivable fields, close unworkable items, requalify when evidence moved."
version: 0.13.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - github
      - triage
      - issues
      - pull-requests
      - metadata
    related_skills:
      - sks-issue
      - sks-pr
      - sks-plan
      - sks-milestone
      - sks-bulk
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Triage

Scope-level entry point for triage: given an **org**, **repo**, **issue**,
**PR**, or **discussion**, find what lacks metadata and assign every empty,
context-derivable field — never inventing a value the repo does not offer.
Per-surface deep flows live in the references: `references/issue-scope.md`,
`references/pr-scope.md`, `references/discussion-scope.md`, and the
notification queue in `references/notification-sweep.md`; this skill owns
the repo and org sweeps over all surfaces, the org issue fields, and the
project card fields. Issue sweeps are an org-scope pass, step 2b.

Org specifics — target orgs, default assignee, default reviewer, org
conventions and per-repo calibration — live in `references/shikanime.md`;
the issue-field mechanics in `references/issue.md` (write rules in
`references/triage-field-rules.md`). Load `references/issue-scope.md` when
the dispatch names one issue, `references/pr-scope.md` when it names one
PR, `references/discussion-scope.md` when it names a discussion, and
`references/notification-sweep.md` for the notification queue. Load
`references/cloud-pi-native.md` when triaging a cloud-pi-native repo,
`references/write-permissions.md` before the first write of a sweep,
`references/graphql-mechanics.md` and `references/issue.md`
when GraphQL reads or link writes are involved,
`references/gh-cli-mechanics.md` when `gh` misbehaves or the scripts won't
run, and `references/evidence-grounding.md` when a verdict leans on cited
artifacts, linked PRs, or moved evidence.

## Available scripts

Run them as `python <skill-dir>/scripts/...` — paths resolve against the
skill directory, not the target repo. The scripts are Python: **never
`bash <script>.py`** (its failure signature, and the interpreter-PATH
fallback, are in `references/gh-cli-mechanics.md`).

- `scripts/discover-metadata.py REPO` — every triage-relevant value the
  repo or its org offers: labels, projects, assignees, enabled issue
  types, org issue fields. The source of truth for step 3; never set a
  value it does not list. The script swallows failed `gh` calls into
  empty/default sections — during a transport flake, re-probe each empty
  section with a direct `gh api` call before treating the class as
  absent (`references/gh-cli-mechanics.md`).
- `scripts/scan-untriaged.py REPO` — open issues and PRs whose metadata
  is incomplete, including `body` (empty or missing body). Columns:
  number, kind, missing classes. Milestones are not a triage gap: a
  missing milestone is `sks-plan`'s signal, never reported here. Never
  trust the scan as the full gap list — its blind spots (header-only
  output = clean repo, `fields` fires only when entirely empty,
  open-items-only, useless on a single-item dispatch) are catalogued in
  `references/gh-cli-mechanics.md`.
- `scripts/ghretry.py OUTFILE gh-args...` — retry a `gh` call up to 6
  times with incremental sleeps; stdout lands in OUTFILE, the last error
  prints on exhaustion. Invoke via `bash`; gh-args start at gh's
  SUBCOMMAND (`api graphql ...` — bare `graphql` dies with
  `unknown command`). Use it for every read and write during a
  transport-flake burst.

When the scripts won't run at all, discover with plain `gh` — the
verified-equivalent per-class probes and the issue-types 404 trap are in
`references/gh-cli-mechanics.md`.

A 404 from `orgs/<org>/issue-fields` or an empty `projects` listing is a
visibility/scope artifact, never proof of absence: the endpoint answers
404 to identities without org field visibility even where fields exist,
and a scoped token may see no projects even when boards exist. Re-run
that discovery under the identity with org visibility; when none is
available, report the class as blocked, never absent. Known org
reference ids are not live values, and a reference-required board
(cpn → `Socle`) stays a required output — as a blocked/delegated entry —
while the listing reads empty. Mechanics and per-org field sets live in
`references/issue-fields.md`; write rules live in
`references/triage-field-rules.md`.

## When to Use

- "Triage this repo" / "triage the org backlog" — sweep every open item
  missing metadata, then assign what each one is missing.
- "Sweep issues across the org" / "what's piling up" — org-scope
  enumeration plus staleness detection; file systemic findings as summary
  issues (step 2b).
- One item (`Triage #N`, `Assign metadata to #N`, `Requalify #N`) loads the
  matching scope reference — `references/issue-scope.md`,
  `references/pr-scope.md`, `references/discussion-scope.md` — and applies
  its per-item flow; this skill owns the sweep over a repo, an org, or the
  notification queue, and closures stay `references/issue-scope.md` +
  `issue-close.md`.
- Zero untriaged items found → report that and change nothing.

Not for: assigning a milestone (`sks-plan` / `sks-milestone`), diagnosing a
defect (`sks-investigate`).

## Prerequisites

- `gh` authenticated against the target repo; target it directly.
- Probe the account's role per repo before the first write — role is
  per-repo and never inferable from the org
  (`references/write-permissions.md`).
- Outside the org's own repos, confirm the target with the user first
  (`references/shikanime.md` names them).

## Inputs

- Target: `ORG`, `OWNER/REPO`, or `N` (within `R`; `R` defaults to the cwd
  `origin`, else ask).
- `CAP` — max items to touch in one sweep (default 10); the remainder is
  reported, not processed.

## Procedure

### 1. Classify the scope

Done when scope ∈ {org, repo, issue, pr}.

- `ORG` alone → **org**.
- `OWNER/REPO` → **repo**.
- `N` → **item**; classify with one call:

```bash
kind=$(gh api "repos/$R/issues/$N" \
  --jq 'if has("pull_request") then "pr" else "issue" end')
```

A 404 means the number is not an issue or PR; if the user said discussion,
it is one — load `references/discussion-scope.md`. On an item-level
 dispatch, collapse this
probe and the step-3 item read into ONE envelope call —
`gh api "repos/$R/issues/$N"` returns kind, `state`, and every current
metadata class (type, labels, assignees, `issue_field_values`) in one jq.

**Read state before anything else on a single-item dispatch, and re-check
immediately before applying** — an item can close between enumeration and
write. A closed item is not a skip — split by closure reason: `completed`
closures still take fill-empty writes from the closure evidence;
`not_planned` is the true zero-write case (report the derived values as a
no-op citing the closure comment); an item closed mid-sweep is a reported
no-op. Closure-state probes live in `references/evidence-grounding.md`.

### 2. Enumerate the scope

- **item** → skip to step 3.
- **repo** → one paginated call, keeping only rows with gaps:

```bash
python <skill-dir>/scripts/scan-untriaged.py "$R"
```

- **org** → enumerate repos (drop archived and empty), then scan each:

```bash
gh repo list "$ORG" --limit 200 \
  --json name,isArchived,defaultBranchRef \
  --jq '.[] | select(.isArchived | not)
       | select(.defaultBranchRef != null) | .name'
```

Done when the work list exists (number, kind, missing classes per item) and
its size is recorded; anything above CAP stays reported as untouched.

**The scan's labels class only checks label PRESENCE**, so a repo can
scan 0-untriaged while every open item lacks its `risk:*` tier — the
dominant real gap on this fleet. Run a risk audit as a mandatory second
pass after the scan on every repo that offers risk labels: bulk
`/issues?state=open`, filter `labels[] | startswith("risk:")`, flag
items without exactly one tier.

### 2b. Issue sweep: staleness and silence detection

Run on an org-scope pass, or on request. Read the open issues (PRs are a
different surface — this step reads issues only) and record per item: repo,
number, class, age. Classes: unlabeled or unassigned older than 48h (triage
assigns every unassigned item the default participant); awaiting a first
reply for 7+ days; duplicate clusters on the same root cause or object
reference — never on title similarity alone, spot-check each cluster. Age
gates apply to the LAST activity (`updatedAt`), never to `createdAt` alone.

A pattern spanning issues or repos becomes ONE summary issue in the repo
where it belongs, linking its members — body shape per `sks-issue`. Field
assignment is step 3, not a summary issue. The sweep closes nothing;
answerable question comments route to `references/notification-sweep.md` rules.

A verdict of "definition met" is still a report line awaiting the user's
explicit close; state it as `close <N>` so the decision is one word. When
the go-ahead comes, close with the evidence that decided it:

- **Measure the claim live before closing.** A criterion that names CI
  (`a green run after <date>`, `no longer failing continuously`) is
  settled by reading the workflow's runs
  (`repos/<R>/actions/workflows/<id>/runs`, filtered on the triggering
  event), not by the ticket's narrative. Print the full window sorted
  chronologically — a headline ratio (22 green / 14 red) reads as failure
  while the ordered view shows every red was a per-item retry gone green
  within the hour, and the current streak is what the criterion asks for.
- **Close with a criteria table**: one row per criterion, met / not met,
  and the measurement; the residual the ticket does *not* cover is a
  separate line, never read as delivered. Then move the card — closing
  an issue does not, per `references/project-v2-cards.md`.

When asked what structure is still missing, answer with a measurement:
count open issues citing another member by number and the milestone-less
share. One or no citation among the residue is a set of independent
units — say so and stop; never manufacture a grouping to give the report
a finding. What stays actionable is a re-parenting onto an existing epic
or a dependency edge the prose already states, both gated writes, never
a new epic. Name each unwritten gap with the decision it needs (which
milestone, which option) so the next message can be the answer — a gap
called "actionable" without the write is an open promise read as done.

Completion check: every non-archived repo scanned — `--limit 100` silently
truncates bigger orgs, page with `--paginate` — and every actionable class
recorded with its age.

### 3. Per item: decide, apply, verify

**Discover first** — `<skill-dir>/scripts/discover-metadata.py "$R"` is the
source of truth. A missing section means that class stays empty; never invent
a value.

**Study in depth before any verdict** — read the live body with its `- [ ]`
ledger, comments since the last triage, linked issues and PRs with their
state, the PR diff and required checks when a fix exists, and the board
card's Status. For a PR the ledger lives on its linked issue. For an issue,
read the comments on every item dispatch even when every select field is
already set — a dated verification comment is often the only signal filling
an invisible date gap and doubles as the moved-evidence probe. A label, a
stale memory, or an old comment cannot mark a criterion met or declare an
item ready, completed, duplicate, blocked, or out of scope; a ledger tick
needs verified diff/check evidence (Gate 2 in
`sks-converge/references/pr-resolve.md`). A missing or
placeholder `body` is a completeness gap, not a stop signal — the fill
rules for it are in `references/triage.md`.

**Decide** — every field **empty on the item** and **derivable from
its context**; nothing else. Discover first via
`<skill-dir>/scripts/discover-metadata.py` — a missing section means
the class stays empty, never invent a value. The per-field rules
(type, labels + `risk:*`, assignee, milestone never here, project,
relationships, issue fields, card fields, pinned, reviewers) live in
`references/triage.md`; card-gap mechanics (detection,
onboarding, GraphQL shapes) load from `references/project-v2-cards.md`
when the gap lives on a board card. Derive the `risk:*` tier from blast
radius BEFORE the first label write and write it exactly once. When the
body cites already-triaged siblings (or a meaning-match label family),
read their field values in the same pass and calibrate against them —
the calibration mechanics are in `references/issue.md`.

**Apply** (additive only). Probe the account's repo role once per repo
before any write — a read-only repo gets a blocked-sweep report, never
one failed write per field (`references/write-permissions.md`). Run
metadata writes and trail-comment posts as separate calls, each verified
by its own read-back, never one `&&` pipeline:

```bash
# $ASSIGNEE / $REVIEWER from the Decide step (org defaults live in references/)
gh issue edit "$N" --repo "$R" --type Bug --add-label bug \
  --add-assignee "$ASSIGNEE"
gh pr edit "$N" --repo "$R" --add-label bug --add-assignee "$ASSIGNEE" \
  --add-reviewer "$REVIEWER"
# issue fields: merge then write — see references/issue.md
```

**Verify** each item by re-reading it; every assigned value must appear in
the read-back. A rejected write is a reported failure, never a silent skip.
Values in the read-back you never wrote (repo automation, a parallel
dispatch) are reported as automation-applied, never claimed or removed;
a concurrent pass can overwrite a value between write and verify — the
fresh GET is the truth, and a still-valid foreign derivation is left
standing with the discrepancy reported (`references/evidence-grounding.md`).

On an item-level dispatch the Discover reads (envelope,
`discover-metadata.py`, `orgs/$ORG/issue-fields`) are independent — issue
them as one parallel batch; the study reads (permission probe, sibling
calibration, `projectItems` card probe, timeline) form a second batch. A
clean fill-empty run closes in four rounds: discover, study, writes,
verify. Report already-set classes as explicit "kept" rows with their
existing values — the reader must see every class was considered.

### 4. Requalify a previously triaged item

Per-item procedure lives in the per-kind skill; the invariants below bind
requalification on every kind and are not restated there.

Fill-empty and requalify are the two modes of steps 2–3. An item already
carrying metadata re-enters triage when its **evidence moved**: the body
edited after triage, comments stating facts the metadata predates, a linked
PR's diff outgrowing its labels, or — discussions — replies changing the
lifecycle state. Per-kind evidence classes live in the child skills.

Requalification runs the same discover-first guard and meaning-match rules,
over the current evidence, changing only fields whose derivation changed.
Two rules distinguish it from fill:

- **Never silent.** Every changed field posts a trail comment on the item —
  field, old → new, and the evidence that forced it. Fill only adds;
  requalification mutates metadata a reader may have relied on. The trail
  comment also lists the fields deliberately kept unchanged with the
  reason — a reader cannot distinguish "re-derived and kept" from "missed".

- **State is a field too.** Study first; the verdict drives the acceptance
  ledger before any close. Ticks come only from verified evidence
  (Gate 2 in `sks-converge/references/pr-resolve.md`); impossible criteria
  are struck with a comment,
  never dropped (`sks-issue`). During a sweep report the verdict and close
  nothing — deliberate closure is `issue-scope.md` + `issue-close.md`
  territory.

  - **ready** — metadata set, card Status `Ready`; ledger stays open.
  - **completed** / **duplicate** / **not planned** / **blocked by another
    issue** — report the verdict only. Verdict mechanics, criterion strikes,
    close reasons, blocked-by links and card moves belong to
    `issue-scope.md`.

- **Links move too.** The issue↔PR Development link is metadata like the
  rest: requalification re-derives it from the current evidence — stale
  link removed (`removeCloseIssueReferences`), missing link added
  (`addCloseIssueReferences`), trail comment old → new. Mechanics in
  `pr-scope.md` (Development link) and `references/issue.md`.

- **Report old → new.** Step 5 lists each requalified field with both
  values and the evidence; items whose evidence did not move are reported
  as untouched no-ops.

**Prove the ordering before re-deriving**: metadata-set events
timestamped before the newest comment or body edit are the moved-evidence
signal; when nothing postdates the last metadata event, the item is an
untouched no-op. The cheapest probe is the envelope itself (`updated_at`
vs `created_at` vs the newest comment). Three rules from the grounding
playbook in `references/evidence-grounding.md` bind every requalification:

- **A no-op still cites the evidence** — report the check WITH the moved
  evidence cited; a silent skip reads as "evidence not looked at". A
  verification comment that corrects the body's measurements supersedes
  the body.
- **A human-decision gate outranks execution** — when the moved evidence
  defers disposition to a human, the closure is a REPORTED candidate even
  on an explicit requalify dispatch.
- **A closure note is not proof the successor lives** — "moved to #M" /
  "tracked in #M": resolve #M's state in the same pass; only a successor
  verifiably open counts as the work continuing.

### 5. Report

Done when every processed item has a read-back and every skipped item a
reason. Report a table — item, kind, assigned (or requalified, old → new)
fields, read-back evidence —
plus before/after untriaged counts, the untouched remainder when over CAP,
and each failure with its reason. Never close anything during a sweep —
closure is deliberate (`issue-scope.md` + `issue-close.md`).

## Pitfalls

Replace-all writes (`--label`, field PUT), retired field endpoints,
PR-scoped skips, silent reviewer/assignee no-ops, token-scope
under-reporting, and board-item truncation are catalogued in
`references/triage.md` - read before a sweep, not after
the first silent no-op.

- **Checked task-list items are measured, not read.** Where an issue
  or PR body carries a task list and a ticked item names CI, a
  deployment, or a count, read that system live before issuing a
  verdict — the ticket body is the claim, the workflow run list is the
  evidence. Over a wide window a raw success ratio
  understates a recovered queue; sort chronologically and name the last
  failure and the streak since it.
- **Transport flakes are not failed writes.** When every `gh` call dies
  with `error connecting to api.github.com`, unset a stale `HTTPS_PROXY`
  first; a flake burst can hit only GraphQL while REST works. Retry with
  `scripts/ghretry.py`; a write that printed the connect error may have
  landed — the read-back decides. Recovery playbook in
  `references/gh-cli-mechanics.md`.
- **An empty `--jq` output is ambiguous** — a wrong field path and a true
  absence print the same nothing. Never let a bare empty result or a
  `grep -c` 0 prove absence; prove negatives with the authoritative
  endpoint. Mechanics in `references/gh-cli-mechanics.md`.
- **A negative board-membership claim is unproven until GraphQL
  `projectItems.totalCount` on the issue node confirms it** —
  `gh project item-list` truncates and its envelope shape varies. Lookup
  mechanics in `references/project-v2-cards.md`.
- **GraphQL call traps** (`-f` vs `-F`, `@file` expansion, the
  `{"data":...}` jq envelope, pagination bounds, node-type matching) are
  catalogued in `references/graphql-mechanics.md` — one bad selection
  aborts the whole query.
- **A check-runs 404 can be a wrong path, not an absent run.** The
  endpoint path must carry the repo segment —
  `repos/ORG/REPO/commits/<full-sha>/check-runs`; `repos/ORG/commits/…`
  404s identically, and a shortened sha behaves the same. Read
  `pulls/N` for the full head sha first, then probe.

## Verification

```bash
gh api "repos/$R/issues/$N" --jq '{type: (.type.name // "-"),
  labels: [.labels[].name], assignees: [.assignees[].login],
  fields: [.issue_field_values[] |
    "\(.issue_field_name)=\(.single_select_option.name // .value)"]}'
<skill-dir>/scripts/scan-untriaged.py "$R"  # untriaged set shrank
```

## Memory loop

In memory-equipped environments, close the loop around the report:
`honcho_search "GitHub triage"` and `honcho_context` before reporting reuse
recurring context (systemic findings already filed, items a previous run
left pending on purpose); `honcho_conclude` after it records one line per
durable lesson. Where the honcho tools are not loaded (automata), use the
bridge script per the `honcho-memory-bridge` skill — `conclude` takes the
text inline, never a file path. Memory-less environments skip this section.

## See also

- `references/issue-scope.md` — deep single-issue flow, closure, transfer.
- `references/pr-scope.md` — deep single-PR flow, body↔diff reconciliation.
- `references/discussion-scope.md` — discussions.
- `sks-plan` / `sks-milestone` — milestone assignment and planning; triage
  never sets a milestone.
- `sks-issue` / `sks-pr` — run triage right after creating.
- `references/notification-sweep.md` — the notification-queue sweep, same rules.
- `sks-bulk` — N-repo mutations beyond triage.

## Execution ledger

Track the work in the harness todo toolset (`todo_list`): one entry per
work item (gate, review round, investigation phase, issue, or hypothesis
check; one plain entry for a single short action), marked complete only
when the item's gate has passed and the read-back confirms it, and marked
skipped with a reason when the item does not apply — the todo list is the
execution record; status prose only reports outcomes.
