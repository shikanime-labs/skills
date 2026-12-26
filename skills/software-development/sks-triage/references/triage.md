# Triage Field Rules

The per-field decisions and the pitfalls for `sks-triage`'s step 3.
Read when triaging; the body carries the loop (discover, apply,
verify) and the report shape.

## Decide rules

**Decide** — every field **empty on the item** and **derivable from its
context**; nothing else:

- **type** — defect/regression→`Bug`, new capability→`Feature`,
  chore/tracking→`Task`. Issues only: the API exposes no type on PRs. Skip
  when the repo has no enabled types.
- **labels** — meaning match: defect→`bug`, capability→`enhancement`,
  doc→`documentation`; area label from touched paths only when it exists.
  When the item is an issue (no diff to read paths from), derive the area
  label from the subject matter the body describes, then sanity-check the
  pick against sibling issues that already carry area labels
  (`gh search issues --repo <R> "<topic>" --state open
  --json number,title,labels`) — siblings in the same subject cluster that
  agree on an area label are the repo's own precedent; follow it. When
  siblings disagree or none carries an area label, report the skip rather
  than guessing. Add
  with `--add-label`, never `--label`. Every triaged item also carries exactly
  one `risk:*` label, derived from blast radius: trust boundary, auth,
  secrets, a migration, or a public API/schema change→`risk:high`; behavior
  change in shipped surface→`risk:medium`; docs, comments, typos,
  internal-only→`risk:low`. Only set a risk label when the repo offers it
  (discover step above) — never invent one. Derive the tier from blast
  radius BEFORE the first write and write it exactly once per run — a
  revert-and-re-add wastes a call per flip and leaves a noisy timeline;
  the read-back confirms, it never arbitrates. When re-deriving the tier
  from a closing PR, read its actual patch, not its title
  (`references/evidence-grounding.md`). `sks-fastlane` consumes the label
  as an eligibility input; its gate is its own.
  The sweep's mandatory second pass is the **risk audit**: the scan only
  checks label presence, so bulk-read `/issues?state=open`, filter
  `labels[] | startswith("risk:")`, and flag items without exactly one
  tier.
- **assignee** — if none: the org default assignee
  (`sks-harness` `references/shikanime.md`) when present in the eligible list; else
  `$(gh api user --jq .login)`. Always assign — the role is
  participation, not machine-routability.
- **milestone** — never set here; milestone assignment is planning's
  decision and belongs to `sks-plan` (or the org release plane,
  `sks-milestone`). Leave it empty even when open milestones exist.
- **project** — skip when ambiguous, or when the token lacks project scope.
- **relationships** — parent, sub-issues, blockers: only when the body or
  links state them, never inferred.
- **issue fields (issues only)** — the org-defined set, listed per org in
  `shikanime.md`. Derive levels from the context
  (blocking severity→Priority, scope/risk→Effort); add dates only when the
  context signals them. Mechanics in `references/issue.md` — the
  write **replaces** all values, so read, merge, write.
- **project card fields** — only on the orgs whose reference enables them
  (the org set and owner facts live in `shikanime.md`): when the
  item already sits on a
  Projects V2 board and a card field is empty, mirror the same
  Priority/Effort derivation onto the card via `sks-project` mechanics —
  onboarding a card is `sks-project`'s job, never here. Resolve the board,
  field, and option ids per board at runtime; ids are never portable.
- **pinned (issues only, explicit instruction only)** — a pin is a
  repo-level front-page decision; during a sweep, never pin or unpin.
  On a named issue, per instruction: GraphQL `pinIssue` / `unpinIssue`
  (REST has no endpoint) — mechanics and read-back in
  `issue-scope.md`.
- **reviewers (PR only)** — none requested → the org default reviewer
  (`shikanime.md`) unless they authored the PR (GitHub
  422); then another collaborator; skip if none works.

## Apply and verify recipes

The step-3 write and read-back commands. `$ASSIGNEE` / `$REVIEWER` come
from the Decide step; org defaults live in `shikanime.md`; issue fields
are `issue.md`'s read, merge, write — never a bare `gh issue edit` there.

```bash
gh issue edit "$N" --repo "$R" --type Bug --add-label bug \
  --add-assignee "$ASSIGNEE"
gh pr edit "$N" --repo "$R" --add-label bug --add-assignee "$ASSIGNEE" \
  --add-reviewer "$REVIEWER"
```

```bash
gh api "repos/$R/issues/$N" --jq '{type: (.type.name // "-"),
  labels: [.labels[].name], assignees: [.assignees[].login],
  fields: [.issue_field_values[] |
    "\(.issue_field_name)=\(.single_select_option.name // .value)"]}'
<skill-dir>/scripts/scan-untriaged.py "$R"  # untriaged set shrank
```

## Completeness gaps and placeholder bodies

A `body` class from the scan — or a section missing against the repo's
template — is a completeness gap: audit it per `issue-scope.md`,
comment asking the author to fill it, and derive no field from the absence
itself. Report the gap; never rewrite the body during a sweep.

When the body is empty or a bare placeholder (`-`, whitespace, template
stub) while other classes are set or derivable, the item is still a fill
target: post one completeness-gap comment naming the missing sections
(problem statement, scope, acceptance criteria), and fill the classes
derivable WITHOUT the body — type/labels from the title's meaning,
Priority/Effort from title + sibling calibration. "Never derive a field
from a section that is missing" forbids deriving from the absence itself,
not from the evidence that does exist (title, siblings, labels). State in
the gap comment and the report that the field derivations are provisional
and will be re-derived when the author fills the body — that pre-declares
the requalification path. Dates stay empty: a placeholder body signals no
schedule.

## Pitfalls

- **`repos/<R>/fields` is the retired path (404).** Org issue fields live at
  `orgs/<org>/issue-fields`; per-issue values at
  `repos/<R>/issues/<N>/issue-field-values`. Discover both.
- **The field write replaces everything.** A payload carrying only the new
  value silently drops existing ones; read current values, merge, write.
  (`POST` to the same path adds without replacing.)
- **Single-select takes the option name** (exact string); dates take ISO
  `YYYY-MM-DD`. Fetch names live — ids and options differ per org.
- **Never `--label`** — it replaces the whole label set; `--add-label` only.
- **On PRs, skip type and fields.** Type writes fail on a PR node
  (`updateIssueIssueType` cannot resolve it). Field values are issue-scoped:
  the endpoint technically accepts a PR's issue object, but org PRs stay
  empty — never set fields on a PR.
- **Enumeration needs `--paginate`** — without it, items above 100 vanish.
- **Empty TSV columns collapse under `read -r`** — trailing/adjacent empty
  fields shift columns left, so an item with all-empty fields can parse as
  complete and be silently skipped. Emit a literal `none` sentinel from jq for
  any column the gap-check treats as emptiness.
- **Sweeps are bounded.** More than CAP items → touch CAP, report the rest;
  never let an unattended run scale with the backlog.
- **Requalification without a trail comment is the defect this mode exists
  to prevent** — a changed field with no old → new comment is a silent
  metadata edit.
- **Do not diagnose, close, or reword here.** Those are `sks-investigate` /
  `issue-scope.md` / `pr-scope.md` jobs.
- Payloads and bodies go through files (`--body-file`, `--input`), never
  inline shell arguments.
- **`gh project item-list` truncates around 1000 rows** on large boards —
  absence in its output proves nothing. Cross-check `gh project view N --owner
  ORG --format json | .items.totalCount` and enumerate via GraphQL paging
  (`organization.projectV2.items(first:100, after:$cursor)`, Int vars with `-F`,
  cursor with `-f`).
- **The issue-field `PUT` read-back is a bare array** — the write endpoint
  returns `issue_field_values` itself, so `--jq '.issue_field_values[] | ...'`
  fails with "expected an object but got: array" and any `&&` chain after it
  silently dies. jq the array root, or read the envelope off the issue
  object (`repos/<R>/issues/<N>`); the same bare-array rule applies to the
  GET on the field-values path — details in `references/issue.md`.
- **Skill scripts are Python** — invoke as
  `python <skill-dir>/scripts/foo.py`; `bash foo.py` parses the docstring
  as shell and dies with misleading errors (see SKILL.md script rules).
- **Archived repos can report `triage: true` while rejecting every
  write** — read `archived` in the same probe call as the role
  (`references/write-permissions.md`).
- **`repos/<R>/releases` and `/tags` can 404 on private org repos** even with
  repo scope — derive the current minor from `git ls-remote --tags
  --sort=-v:refname` instead.
- **`gh project item-add` takes `--url`, not `--content`** (v2.102) — an
  unknown flag is a per-item fail, easy to miss in a loop; the GraphQL
  `addProjectV2ItemById(contentId:)` mutation is the node-id path.
- **`gh project field-list --format json` can emit raw hex database ids for
  single-select options** (e.g. `39d98c76`, not a node ID). Passing one as an
  `-F` GraphQL variable into `singleSelectOptionId` fails with "Type mismatch
  (ID! / String)" — inline the option id into the query string instead, or
  fetch option ids via GraphQL `projectV2.field(...)` first.
- **`updateProjectV2ItemFieldValue` input fields are `projectId`, `itemId`,
  `fieldId`** (lower d) — the CLI-era `projectV2Id`/`itemID`/`fieldID` casing
  is rejected; introspect `__type(name:"UpdateProjectV2ItemFieldValueInput")`
  when in doubt.
- **`gh` mutations can exit 0 and change nothing** — `--add-reviewer` /
  `--add-assignee` for a login that is not a collaborator is a silent no-op
  (no error, no effect); the read-back is the only truth.
- **List endpoints reflect token visibility** — `type` and
  `issue_field_values` vanish from the issues LIST and
  `orgs/<org>/issue-fields` can 404, so the scan prints `fields=0` and
  under-reports gaps. That 404 is not always a missing `admin:org`:
  `yorha-operator` carries `admin:org` and `project` and still gets 404 on
  cloud-pi-native. Treat a missing discover section as unprobed —
  report the class blocked (delegated), never silently absent
  (`references/issue-fields.md`) — and never swap tokens to chase
  it: automata runs one gh account (`yorha-operator`) with no `shikanime`
  login, so `gh auth token --user shikanime` fails with "no oauth token
  found"; discovery under the rights-holding identity goes through the
  delegation path, not a local token.
- **Write permission splits per token, per repo** — the repo role probe
  (`references/write-permissions.md`) is the one check before a loop; do
  not burn a mutation to learn it. On upstream cloud-pi-native repos
  `yorha-operator` probes `triage: false`: `gh issue edit` is refused
  outright (GraphQL `ReplaceActorsForAssignable` on `--add-assignee`) and
  lands nothing.
  Probe once, read back, report the derived values as a blocked sweep, and
  never retry.
- **Check the repo's `/labels` before every `--add-label`** — label sets
  differ per repo; a name that exists in one repo may not exist in a
  sibling.

## Shikanime Triage Conventions

Org conventions shared by the triage surfaces. Scope, artifact
language, and working doctrine live in `sks-harness`
`references/shikanime.md`; this file adds the triage-specific rules
the triage skills route to.

### Defaults

- Default assignee on every new issue and PR: `yorha-operator` (the
  Automata bot account) — always, unconditionally. The assignee role
  is participation: take part in the discussion and co-work with the
  author; never take the work over unless explicitly asked. Assign when
  the account appears in the repo's eligible assignee list; when it
  does not, fall back to the current user (`gh api user --jq .login`).
  Triage also assigns: unassigned incoming issues and PRs get the
  default assignee with the same participation role.
- Assignment is a role, not a claim of machine-routability: a
  discussion-participant assignee is correct even when the fix needs
  human credentials, hardware, or spending.

### Reviewer and fields

- Reviewer (PRs): fill-empty only — CODEOWNERS auto-assigns at
  opening; when a PR carries no request, `yorha-operator` unless they
  authored it, then another collaborator; skip if none works.
- Issue fields on all three orgs: Priority, Effort, Reproduce, Start
  date, Target date — fetch ids and option names live
  (`references/issue.md`); never hardcode. Treat the live discover
  output as the exhaustive list — org field sets drift.
- Project card fields — shikanime orgs only — never on any other org:
  when an item already sits on a Projects V2 board, mirror the same
  Priority/Effort derivation onto the card. Resolve the board, field,
  and option ids per board via `sks-project` (`gh project
  field-list`); ids are never portable across boards.
- Milestone convention: Nix repos (root a `flake.nix`) follow
  `sks-milestone` — assign the current nixpkgs release milestone when
  the issue moves the nixpkgs baseline; unrelated work stays
  milestone-less. Repos with open semver milestones but no release
  plane: bug→highest open patch on current minor (max `Z`);
  enhancement→next minor/major.
