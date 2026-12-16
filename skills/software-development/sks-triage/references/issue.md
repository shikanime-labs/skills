# Issue Fields

Org-level structured metadata on issues: **Priority**, **Effort**,
**Reproduce** (single-select) plus **Start date** and **Target date** (dates)
in every shikanime org. Blast radius is a `risk:*` label family, not a field.
Load when the target org defines issue fields and an
item has empty or incomplete values.

Treat any reference list of org fields as a floor, never a ceiling: the
discover step's `org issue fields` section is the only exhaustive source —
org field sets drift (a fifth field has appeared live), and a skip justified
as "not in the reference list" is invalid; the only honest skip is an
evidence-silent body, and the report must say so.

Every applicable field is filled when an issue is created or triaged. An empty
applicable field is drift, not a placeholder for later. Fields outside the
item's issue type stay unset by decision.

Scope: issues only. The write endpoint technically accepts a PR's issue
object, but org PRs stay empty — never set field values on a PR.

## Contents

- [Discover](#discover)
- [Applicability](#applicability)
- [Derive](#derive)
- [Read, merge, write](#read-merge-write)
- [Worked example](#worked-example)
- [Runtime id resolution](#runtime-id-resolution)
- [Calibrating levels against siblings](#calibrating-levels-against-siblings)
- [Issue Relationships: Parent, Sub-Issue, Blocker, Close-Links](#issue-relationships-parent-sub-issue-blocker-close-links)

## Discover

```bash
gh api orgs/<org>/issue-fields --jq \
'.[] | "\(.id)\t\(.name)\t\(.data_type)\t\([.options[]?.name]|join(","))"'
```

Never hardcode field ids — they differ per org. Single-select values are set
by exact option name. **Fetch field ids live at runtime**: the write payload
keys are `field_id` + `value`, resolved from this listing — never from memory
or stale examples, ids are org-scoped numerals.

## Applicability

Field visibility is pinned per issue type in org Settings → Planning →
Issue fields → Field visibility: choose which issue types show the field
when viewing and creating issues. Current pins are `Reproduce` → `Bug`,
`Start date` and `Target date` → `Feature`, and `Priority` and `Effort` →
all three types. This layout is consistent across every shikanime org.
Read the live configuration with GraphQL `IssueType.pinnedFields`; GitHub
exposes no public REST or GraphQL mutation for changing it.

A field not pinned to the item's type stays unset — but resolve the pin
table LIVE (`IssueType.pinnedFields`, projection in
`graphql-mechanics.md`), never from memory: the pin set drifts, and fields
have been observed live on types the reference does not pin them to.
Corroborate the pin against the same-type sibling corpus (bulk `/issues`
read, count which types carry the field) before skipping; a non-pinned
field a few siblings carry anyway is still judged on the item's own
evidence. **Partial sibling usage does not block the fill**: when only
some same-kind open items carry a field, decide from the item's own
evidence, not the majority — when the item's evidence states the value,
fill it regardless of how few siblings carry it; when the item's evidence
is silent AND most siblings leave the field empty, report the skip.

## Derive

- **Reproduce** — `Bug` only: `Always`, `Often`, `Rare`, or `None` when
reproduction fails. Default for a bug with no evidence: `None`. Derive the
rate from the frequency the body measures (sustained/continuous churn →
`Always`; intermittent → `Often`/`Rare`; not reproducible → `None`). A
deterministic reproduction recipe that fails on every attempt — explicit
steps, or a stated "fails on every PR/build of this class" — also earns
`Always`. A live production signal measured in the body — an active alert
with a sustained drop/error rate over a stated window — is itself a
frequency signal (sustained → `Always`); it does not need a user-style
reproduction recipe to rate. A baseline or verification run recorded in
the COMMENTS is a frequency signal too — read comments before skipping the
field as evidence-silent. When the body states no frequency signal, leave
it empty and report the skip — never invent a rate.
- **Reproduce on a Feature proposal** — a feature-request issue that cites
a motivating defect incident does NOT inherit the incident's derivation:
the proposal stays `Feature` with `Reproduce=None` even when the cited
incident is `Bug`/`Reproduce=Always` — defect fields belong on the
incident, capability fields on the proposal. Read the cited incident's
values in the same pass anyway: they calibrate Priority/Effort for the
family while the type/Reproduce split stays per-item. A `Reproduce=None`
write survives the pin gate even when the live pin table excludes
`Reproduce` from `Feature`, as long as same-type siblings carry it — only
a field the corpus never uses for that type is a true pin-gate skip.
- **Priority** — blocking severity: blocks other work or red on trunk → `High`;
drop-everything → `Urgent`; routine queue → `Medium`; cosmetically deferred →
`Low`. Default when evidence is silent: `Medium`. "Red on trunk" earns
`High` only when something downstream consumes the failing signal — a
daily-red job whose output nothing depends on is noise, keep `Medium`.
- **Effort** — scope and risk: multi-file or risky → `High`; moderate →
`Medium`; bounded and cosmetic → `Low`. Default: `Medium`. When the
derivation needs scope (files touched, bytes to restructure), measure with
ONE tree call — `git/trees/<default-branch>?recursive=1` filtered on a
bare keyword for the named artifacts, carrying `.size` — instead of
per-file fetches or the body's own counts. A 0-hit anchored path-prefix
grep means the prefix guess was wrong, never that the files are absent —
re-grep by bare keyword before concluding the scope is empty.
- **Start date** — when work begins: today when picked up. Default for a new
issue with no schedule: today.
- **Target date** — stated deadline or commitment when one exists. Default when
none is stated: seven days after Start date, a planning horizon to revise when a
real commitment appears.

## Read, merge, write

The `PUT` write replaces **all** field values, so never send only the new
one — verified live: a PUT adding one field wiped the existing values and
the timeline recorded `issue_field_removed` events. Always PUT the
COMPLETE intended field set in one payload (merge the fresh pre-write
read into the payload yourself). The endpoint demands a literal field-id
numeral in `field_id` and the option
**name** as a string in `value` — an id in `value` or an option id in a
`single_select_option_id` key is a 422. A top-level `field_<id>` key map
(with or without `assignee_type`) is also a 422 whose error names those
keys "not permitted" and reports `"issue_field_values"` wasn't supplied:

```bash
# 0. resolve field ids by name (single source of truth)
FIELDS=$(gh api "orgs/$ORG/issue-fields" \
  --jq '[.[] | {id, name}] | from_entries? // {}')  # jq map name→id

# 1. read current values as {field_id, value} pairs
gh api "repos/$R/issues/$N" \
  --jq '.issue_field_values[] | {field_id: .issue_field_id,
    value: (.single_select_option.name // .value)}'

# 2. write the merged payload from a file (current values + new ones)
gh api -X PUT "repos/$R/issues/$N/issue-field-values" --input payload.json
# payload.json: {"issue_field_values": [
#   {"field_id": <id from step 0>, "value": "High"}]}

# adding without replacing: POST to the same path, with the new values only
# (same payload shape — a bare array or {"values": ...} is also a 422)
```

Dates take ISO `YYYY-MM-DD`; single-select takes the option name.

## Worked example

Issue shikanime-labs/skills#292 — a requested catalog addition typed `Feature`,
no blocker, work picked up the same day: Priority `Medium`, Effort `Medium`,
Reproduce unset because the type is not `Bug`, Start date `2026-09-29`, Target
date `2026-10-06`. The `PUT` echoed all four set values back with their
`single_select_option` names.

## Runtime id resolution

Org field ids and option ids are opaque org-scoped numerals — never paste one
read earlier into a payload or a doc. Resolve at runtime, by name:

```bash
# field id by name
gh api orgs/$ORG/issue-fields --jq '.[] | select(.name=="Priority") | .id'
# option validity check (names, not ids, go in the payload)
gh api orgs/$ORG/issue-fields \
  --jq '.[] | select(.name=="Priority") | [.options[].name]'
```

The read-back (`issue-field-values`) does NOT reliably name the field via
the nested path: the PUT echo and the `/issue-field-values` GET can both
render `.issue_field.name` as null (`null=High` after a successful write
is a rendering quirk, not a failed write). The reliable name key is the
FLAT `.issue_field_name`, present on the PUT echo and on the issue-envelope
GET (`repos/<R>/issues/<N>` → `.issue_field_values[].issue_field_name`),
so one jq
`[.[] | "\(.issue_field_name)=\(.single_select_option.name//.date//.value)"]`
on the PUT response doubles as the write confirmation — the `.date` branch
is required or date fields render null. Verify the option **values**
against the field ids resolved at discovery; a null name beside the correct
value is a success, not a failed write.

**Both the GET and the `PUT` on `repos/<R>/issues/<N>/issue-field-values`
return a bare array at the root** — `.issue_field_values[]` fails with
"expected an object but got: array" on either verb; jq `.[]` on that path.
The enveloped form exists only on the issue object itself
(`repos/<R>/issues/<N>` → `.issue_field_values`).

**Re-read the field values immediately before the `PUT` and merge from THAT
read, never from the discovery read** — a concurrent pass can fill fields
between discovery and write; values that appeared since the first read are
no longer empty. If the pre-write read shows every field filled, the item
is already triaged: report it as such and write nothing. The race after the
write and its timeline proof are in `references/evidence-grounding.md`.

## Calibrating levels against siblings

When the issue body references a family of already-triaged siblings (same
failure family, same subsystem — cited as References or tracked-as-related),
read their field values in the same pass —
`gh api repos/$R/issues/<sibling> --jq '[.issue_field_values[]? |
"\(.issue_field_name)=\(.single_select_option.name // .value)"]'`
— and calibrate the derivation against them: a new item in a family already
rated High/Medium gets the same levels unless its own evidence genuinely
differs (new outage severity, wider blast radius). A queue whose levels
drift per-item within one family is noise; the siblings are the repo's own
precedent for what that severity band means. The anchor set is not
open-only: a **closed-completed predecessor of a recurring tracker** (the
prior period's audit issue the body cites as superseded) is a valid anchor
— the successor inherits its type and levels, and its Start-date pattern
(the run/audit date the body cites, not the issue creation date) unless
its own evidence differs. Deviating upward or downward is allowed only with
a stated evidence reason, noted in the report.

**When the body cites no siblings, derive the family from the meaning-match
label in one bulk call** — enumerate the repo's open items carrying that
label with their field values in a single request
(`gh api "repos/$R/issues?state=open&labels=<label>&per_page=100" --jq
'[.[] | select(has("pull_request")|not) | {n: .number, f:
[.issue_field_values[]? | "\(.issue_field_name)=\(.single_select_option.name
// .value)"]}]'`) and calibrate against the same-subsystem cluster that
emerges. A bulk label query is cheaper than one call per sibling and reveals
the family the reporter never cited.

**When the family is a milestone, the issues-list `milestone` filter takes
the milestone NUMBER** — `?milestone=<title>` is a 422 "Validation Failed /
milestone invalid" even with the exact title; resolve `.number` from
`gh api repos/$R/milestones --jq '.[] | select(.title=="<title>") | .number'`
first, then filter on it.

## Issue Relationships: Parent, Sub-Issue, Blocker, Close-Links

GraphQL-only mutations and their read-backs. Call syntax and generic
schema traps live in `graphql-mechanics.md`; this file owns the
relationship semantics.

### Parent / sub-issue

**Parent/sub-issue links are GraphQL-only — REST `POST
repos/<R>/issues/<N>/parent` 404s** even with full write rights; do not
burn a write probing it, go straight to the mutation.

When the body states a parent/consumer relationship, wire it with
`addSubIssue` — but the mutation takes the GraphQL **`node_id`**
(`--jq .node_id`); the REST numeric `.id` is the DB id and the mutation
404s as a bare "Not Found". `AddSubIssueInput` accepts no `type`
argument (no "related" sub-kind exists) — a stated blocker is
`addBlockedBy`'s relation, never a typed sub-issue. Direction is
parent→sub: `addSubIssue(issueId: parent, subIssueId: child)`. Reversed
it fails with a misleading "circular dependency" error — that error
usually means the direction is backwards, not that a real cycle exists;
fix it with `removeSubIssue` on the wrong pair then re-add the right way
(`RemoveSubIssueInput` accepts no `removeSourceBranch` key). Verify by
reading `parent` back on the child via GraphQL
(`issue{parent{... on Issue{repository{name} number}}}`).

**`addSubIssue` "duplicate sub-issues / Sub issue may only have one
parent" is ambiguous** — same trap as `addBlockedBy`'s "already been
taken": the link usually already landed (or landed despite the error).
Never report it as a failure from the error text alone; re-read via REST
`GET repos/<R>/issues/<N>/sub_issues` on the parent (see grounding rule
below — the GraphQL connection is not a safe re-read) and report what the
read-back shows.

**Both the child's REST `.parent` field and the parent's GraphQL
`subIssues` connection can read back empty while the link is live** —
neither proves link state. The authoritative read-back is REST `GET
repos/<R>/issues/<N>/sub_issues` on the parent: it lists live children
even when GraphQL `subIssues(first:N)` returns `[]`. Never conclude a
link is missing, or re-attempt the write, from GraphQL alone — a
`duplicate … one parent` 422 after a GraphQL-empty read means the link
existed all along and the write was a no-op, not a failure.

### Blocker (blockedBy)

**blockedBy is a different mutation: `addBlockedBy(input: {issueId,
blockingIssueId})`** — neither `addBlockedByIssueReferences` (422) nor
`addBlockedByRelationship` (undefinedField) exists; go straight to
`addBlockedBy`, and note the input takes `issueId`/`blockingIssueId`,
not `subjectId`/`blockerIds`. Both ids are GraphQL node_ids (resolve
each via `repository(owner,name){ issue(number){ id } }`); `issueId` is
the blocked item, `blockingIssueId` the prerequisite.

**Before writing a stated blocker, read both sides first**: the bare
REST path `repos/<R>/issues/<N>/blocked_by` (without `dependencies/`)
404s even when the link is live — that 404 proves nothing; read via
GraphQL `blockedBy(first:N)` on the blocked item and `blocking(first:N)`
on the blocker. A link already recorded on the peer (the blocker's
`blocking` lists your item) means the relationship is complete — report
it as already-recorded, never re-write it.

**`AddBlockedByPayload` exposes `issue`, not `subject` or
`blockingIssues`** — selecting either of those aborts the mutation with
`undefinedField`. The payload's `issue` selection doubles as the verify
read-back in one call: `addBlockedBy(input:{issueId:$i,
blockingIssueId:$b}){ issue{ id blockedBy(first:10){ nodes{ number } }
} }` — the returned `blockedBy` nodes are the post-write link state;
`clientMutationId` is the fallback selection when you want the write and
the verify as separate calls. The read-side connection on `Issue` is
`blockedBy` — `blockingIssues` is not a field (GraphQL `undefinedField`).

**A REST path for blocked_by also works and takes numeric ids** —
`POST repos/<R>/issues/<N>/dependencies/blocked_by` (via `--input` file,
or plainly `-F issue_id=<numeric>` — no file needed for the headerless
form). A GraphQL `node_id` in `issue_id` is a 422 `Invalid property
/issue_id ... is not of type integer` — resolve the blocker's numeric
`.id` via `gh api repos/<O>/<R>/issues/<n> --jq .id` first. Two body
shapes have been observed: headerless `{"issue_id": <blocker's numeric
id>}` (verified: the read-back then lists the blocker on the blocked
item), and — with header `X-GitHub-Api-Version: 2026-03-10` —
`{"issue_id": <dependent issue>, "blocked_by_issue_number": <blocker>}`.
Key semantics differ per form, so no error text proves direction: a
wrong key is a 422 "missing required key: issue_id", and a swapped
direction can land silently. **The read-back is the only direction
proof** — `GET .../dependencies/blocked_by --jq '[.[].number]'` on the
blocked item must list the blocker; when it lists the wrong side, remove
and re-add with the other key form. The old
`catalyst-preview-2025-04-30` version string is dead: a 400 lists the
supported versions.

**`addBlockedBy` "Target issue has already been taken" is ambiguous** —
the link either already existed or landed despite the error. Never
report it as a failure from the error text alone; re-read `blockedBy` on
the item and report what the read-back actually shows (a confirmed link
is a success, not a failure with a warning).

**The blocked_by read-back can render `.repository` as null** —
`.repository.name_with_owner` prints `null#<n>` even for a live
cross-repo link; verify by `number` + `state` (and resolve the repo
separately from the body's citation), never conclude the link is broken
from a null repository.

**A stated blocker that reads back `closed` means the dependency is
already satisfied** — the prerequisite now exists, so the blocked item is
likely ready to work. Report it as a requalification signal (and a
possible Priority lift if the block was the only severity floor); never
leave a satisfied blocker silently.

**A blocker a comment states for a DIFFERENT item is not a relationship
on the item under triage.** When moved evidence says "PR X lands after
issue Y" or dispositions a gate on some other repo's PR, that gate
belongs to that PR's metadata, not this issue's — no `addBlockedBy`
here; report it as context. Link a blocker only when it gates the
triaged item's own acceptance criteria.

### Pagination bounds on every connection

**All issue relationship connections need explicit pagination bounds** —
`blocking`/`blockedBy`/`subIssues`/`closingIssuesReferences` queries
without `first:`/`last:` fail with `MISSING_PAGINATION_BOUNDARIES` and a
null payload; always write `blockedBy(first:10)` etc. even when few
links are expected. `closingIssuesReferences` additionally **accepts no
`nodes` argument** — `closingIssuesReferences(nodes:10)` is an
`argumentNotAccepted` error; the bound goes on the connection
(`first:10`). An empty `nodes` there means no Development closing link
exists even when the PR body cites the issue in prose — a "Related:"
line is a mention, not a close-link. The connections' `nodes` are Issue
objects directly — `subIssues{nodes{issue{...}}}` fails
`undefinedField` ("Field 'issue' doesn't exist on type 'Issue'"); select
`nodes{number title state}` (or `nodes{... on Issue{...}}`).

### Development (close) links

`closingIssuesReferences`, `linkedItems`, and `linkedPullRequests` exist
only on `PullRequest` (or not at all). Querying any of them on an `Issue`
node fails with GraphQL `undefinedField` — `Issue` has no `development`
field and no `linkedPullRequests` field either. The one valid issue-side
exception is `Issue.closedByPullRequestsReferences(first:N)`: it lists
the PR(s) that closed the issue with `state` and `mergeCommit{oid}` — on
a CLOSED issue one call proves the close-link and its merge at once. On
an open issue it is empty, so for arbitrary Development-link state the
PR-side read remains the proof:

```text
repository{pullRequest(number:){
  closingIssuesReferences(first:10){nodes{number}}}}
```

When the PR number is unknown (issue-side dispatch), discover candidates
from the issue's REST timeline:
`gh api repos/<R>/issues/<N>/timeline --paginate --jq '[.[] |
select(.event=="cross-referenced") | .source.issue | {number,
isPr: has("pull_request"), state}]'` — then confirm each PR candidate
with the PR-side read above. Timeline cross-references are mentions, not
Development links; only the PR-side read proves link state. Parent and
blocker state are separate reads on the Issue node (`parent`,
`subIssues`, `blockedBy`, `blocking` — each with `first:` bounds).

**Fill-mode link from a cited solution PR.** On an issue-side fill
dispatch, an issue body that explicitly cites a solution PR ("Solution
PR: <url>") while the PR's `closingIssuesReferences` is empty is a **fill
gap, not a requalification** — add the link with
`addCloseIssueReferences` (no trail comment; fill only adds) and verify
with the PR-side read-back. The issue node exposes no Development
connection at all, so the check is: resolve the cited PR number from the
body, then read the PR side — empty means the link is missing even
though the prose cites it. Add only when the PR plausibly delivers the
whole issue; a "Related" mention or a partial-scope PR stays unlinked (a
close-link on a partial fix misstates reality).

**A close-link is a close action, not a metadata fill** — the linked PR
closes the issue when it merges into the default branch; a PR already
merged at link time closes nothing, and the issue then closes only when
its status is set to `Done`. When any criterion stays open (an unticked
or pending-decision box), skip the link and report the deliberate skip
with its reason.

**The timeline `connected` event IS the Development link** — unlike
`cross-referenced` (a mention), a `connected` event carries the linked
PR's full object under `.subject` (`state`, `merged_at`, `title`), so one
call — `gh api repos/<R>/issues/<N>/timeline --jq '[.[] |
select(.event=="connected") | .subject | {number, state, merged_at}]'` —
proves both the link's existence and whether the PR merged: the cheapest
closure-evidence probe on an issue-side dispatch. **An empty `connected`
list proves nothing** — a close-link created by a `Closes #N` keyword in
the PR body never emits a `connected` event, so the link can be fully
live while the probe returns `[]`; the PR-side
`closingIssuesReferences` read remains the only membership proof and
must settle any negative from the timeline. Likewise
**`blocking_added` carries the blocker's full issue object under
`.blocking`** (number, title, state, repository) — one timeline pass
enumerates stated blockers without a separate `dependencies/` read;
`blocking_removed` marks a since-dropped link, so count adds vs removes
before reporting a blocker as live. GraphQL
`issueDependencies`/`blockedByDependencies` do not exist on `Issue`
(`undefinedField`, and one bad field aborts the whole query); blocker
reads go through REST `repos/<R>/issues/<N>/dependencies/blocked_by` and
`/blocking`.
