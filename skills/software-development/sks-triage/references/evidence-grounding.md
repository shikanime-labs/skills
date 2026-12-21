# Evidence Grounding for Verdicts

Probes that settle what a body, comment, or linked object claims. Read
before issuing a ready / completed / duplicate / blocked verdict or a
field derivation that leans on cited artifacts.

## Cited artifacts

- **A body citing a repo path is not proof the path exists.** When the
  derivation leans on a referenced file (SEP draft, config, doc), verify
  it: `gh api "repos/$R/git/trees/<default-branch>?recursive=1" --jq
  '[.tree[].path]'` (default branch from `gh repo view --json
  defaultBranchRef`). A cited-but-absent path means the artifact is
  unmerged — note it in the report, don't re-derive from it.
- **Definition-of-done criteria citing an artifact are probed the same
  way — absence is the evidence the work has not landed.** `gh api
  "repos/$R/contents/<path>"` 404 = the file is absent on the default
  branch, which on a requalify no-op is what proves the derivation is
  unchanged. A GitHub wiki is a separate git remote, not repo content —
  `git ls-remote https://github.com/<O>/<R>.wiki.git HEAD` reads the
  live wiki head unauthenticated; compare it against the head the body
  cites to prove whether wiki-side work shipped. **REST reads of wiki
  page CONTENT are impossible**: every path on `<O>/<R>.wiki`
  (`/contents/<Page>.md`, `/git/trees?recursive=1`, `/git/refs`) 404s —
  do not burn calls trying variants. To grep page bodies, `git clone
  https://github.com/<O>/<R>.wiki.git <fresh-scratch-dir>` (the DoD
  check is then a local `grep` across the pages plus `git log --oneline
  -3` to name the syncing commit); the proxy env applies to git too —
  export the lowercase `https_proxy` form for git calls.
- **A body citing a sibling deliverable by name is not proof it's
  merged** — same rule one level up. When an issue defers to a
  deliverable in another repo ("the tag source", "lands once X merges")
  without naming its number, resolve it live rather than assuming:
  `gh search issues "<artifact keyword>" --repo <org>/<sibling> --state
  open --json number,title,state`. `--state` accepts only `open` or
  `closed` — there is no `all`, and passing one aborts the call with a
  flag error. Enumerate both states in two calls when the deliverable
  may already be merged. A sibling still **open** means the artifact it
  produces (release tag, image, config file) does not exist yet: that is
  a hard reason to leave Start/Target dates empty and to report the
  dependency as gating context — never backfill a date against an
  unmerged prerequisite. Create a formal blocked-by link only when the
  body states that relationship; otherwise report the resolved number as
  context.
- **A disposition comment claiming ref deletions is verifiable per-ref**
  — `gh api repos/<R>/branches/<ref>`: a 404 proves the delete landed, a
  200 proves the ref survived. Spot-check a sample spanning both claimed
  outcomes (a few deleted, a few kept) instead of trusting the comment's
  totals; the same probe grounds Effort when the body enumerates
  branches or tags.
- **Measure Effort with ONE tree call, not the body's prose.** When the
  derivation needs scope (files touched, bytes to restructure), project
  `git/trees/<default-branch>?recursive=1` filtering on a bare keyword
  for the named artifacts and carrying `.size` — one call yields the
  exact file inventory and byte counts to calibrate Effort against
  siblings, instead of per-file contents-API fetches or trusting the
  body's own counts. A 0-hit path-prefix grep means the prefix guess was
  wrong, never that the files are absent: an anchored pattern like
  `test("^skills/<name>/")` returns 0 when the layout nests differently
  (e.g. under a category dir) — re-grep by bare keyword before concluding
  the scope is empty or a cited artifact is missing; deriving Effort from
  a 0-hit count rates real multi-file work as trivial.
- **When the moved evidence cites a commit instead of a PR** (a fix
  comment naming a hash), resolve the delivering PR with
  `gh api "repos/$R/commits/<sha>/pulls"` — it returns the PR(s) that
  contain the commit with `merged_at`. Search-by-keyword as a fallback,
  never guess: a hash cited in prose is not a link until resolved.

## Merged is not delivered

**A merged PR has not *delivered* the issue until its acceptance
criteria hold in the live system.** On declarative or ephemeral runtimes
(image rebuilds, controller reconciles, Flux syncs) the fix sits in git
long before it reaches the host — the provisioned artifact can predate
the merge entirely. Before treating a merged PR as closure evidence,
probe the issue's own stated acceptance condition live (run the failing
command again); while it still fails, the item stays open with the merge
noted and the pending rollout named as what closes it. **When the
acceptance condition is not directly probeable from the operator** (e.g.
the target guest is not an evaluable `nixosConfigurations` key), the
release pipeline is the substitute probe: `gh api
"repos/<R>/actions/runs?branch=main&event=push&per_page=3" --jq
'[.workflow_runs[] | {name, status, conclusion, head_sha:
.head_sha[0:8]}]'` — a Release run still `queued`/`in_progress` on the
merge head is pending-rollout evidence: keep the item open and report
the rollout as the closure condition, never tick from the merge alone.
The same evidence gates the close-link: add one only when the PR
satisfies the *whole* issue — a PR whose body says "Related" and covers
only some acceptance checkboxes must not get
`addCloseIssueReferences`, it would misstate reality.

**A prerequisite PR closed unmerged breaks the issue's premise.** When
the issue's body or acceptance ledger is gated on a named PR merging
("after PR #N merges", a ledger line requiring `MERGED`), check
`gh pr view N -R <R> --json state,mergedAt`: `CLOSED` with
`mergedAt: null` means closed-unmerged — the gate can never pass, so the
item is a closure candidate (`not_planned`), reported during a sweep and
never auto-closed. Read the parent's `state`/`stateReason` in the same
pass — a parent closed `not_planned` corroborates the premise break.

**A closure comment that redirects work to a successor issue is not
proof the work lives.** When the close says "moved to #M" / "tracked in

## M", resolve #M's state in the same pass — the successor may itself be

closed `not_planned` (the whole planning plane dropped). Report both
states; only a successor verifiably open counts as the work continuing.
A struck ledger criterion whose closure note says "tracked separately"
without naming a number is a successor that may never have been filed:
search for it in the same pass (`gh search issues "<guard keyword>"
--repo <R> --json number,title,state`, both states) — when nothing
surfaces, report the follow-up as **unfiled** (the strike's premise is
unmet) rather than letting the struck criterion silently orphan the
work; filing it is `sks-issue`'s job, never invented as a link here.

### Date signals

- **A linked PR's clock is a date signal.** When the issue timeline
  cross-references a PR, `gh api repos/$R/pulls/<PR>` gives `created_at`
  and `merged`: the creation date is a legitimate Start-date signal
  (work was actively picked up that day — still not invented), and a
  merged linked PR is closure-candidate evidence to report, not silently
  backfill over. **When work has already landed, the Start date is the
  earliest merged citing PR's date, not today** — the field records when
  work actually began; `today` is only correct when work starts now.
  Enumerate citing PRs via the issue timeline's `cross-referenced`
  events (`.source.issue` carrying `pull_request`), then read each PR's
  `merged_at`.
- **A dated evidence comment is a Start-date signal too.** When the body
  or comments cite measurement or investigation already performed ("live
  measurement (<date>, see comments)"), that date is a legitimate Start
  date — work demonstrably began then. Likewise, for an incident still
  ongoing at triage time, the onset date the body states ("active since
  <date>", "firing since <date>") is a legitimate Start date — do not
  default to the issue's creation date when the body names an earlier
  onset. A Target date still needs a stated deadline: a soak or gate
  anchored to *another open issue's* cutover has no date until that
  issue carries one — leave Target empty and report why.
- **A timeline `cross-referenced` source may live in a sibling repo** —
  issue numbers collide across repos, so resolving a bare
  cross-referenced number by REST against the target repo silently hits
  an unrelated issue whose state and title corrupt the derivation. Read
  `.source.issue.repository.nameWithOwner` from the timeline event
  itself (it is already in the response) and resolve the number in the
  source's own repo; a cross-repo mention is context, never an automatic
  relationship.

### Reordering probe for requalification

The cheapest moved-evidence probe is the issue envelope itself: compare
`updated_at` against `created_at` and the newest comment's
`created_at` (one `gh api repos/$R/issues/$N` call already returns the
first two; the comments list gives the third). When nothing postdates
the item's last-known triage, it is an untouched no-op without a second
call. To prove the ordering before re-deriving:

```bash
gh api "repos/$R/issues/$N/timeline" --paginate \
  --jq '.[]
  | select(.event | IN("labeled","assigned",
      "issue_field_added","issue_type_added","commented"))
  | "\(.created_at) \(.event)"'
```

Metadata-set events timestamped **before** the newest `commented` event
or body edit are the moved-evidence signal; when every evidence event
predates the last metadata event, the item is an untouched no-op. A
same-shape precedent issue cited in the body is corroborating context
for the held derivation: read its type/labels/fields in the same pass
and report agreement.

### Deriving from patches, not summaries

**Read the closing PR's actual patch before re-deriving `risk:*` from
it** — `gh api repos/$R/pulls/<N>/files --jq '.[] | select(.filename |
endswith("<target>")) | .patch'` (plus `{changed_files, additions,
deletions}` off `/pulls/<N>`) is the blast-radius evidence. The PR title
and the close comment summarize intent, not content: a title as narrow
as "point the scrape at the served model" can hide a scrape-interval
override removal that changes live-server load by orders of magnitude —
the tier derives from the patch, never from the summary prose.

- **A criterion claiming encrypted content is byte-identical is verified
  by token multiset, not by reading the diff** — a formatter pass
  rewrites every line of a sops file (metadata re-indent + key reorder)
  while the `ENC[...]` values stay untouched, so line-level diffing
  proves nothing; extract the `ENC[...]` tokens from the patch's removed
  and added lines and compare multisets (scratch `.py` shelling out to
  `gh api pulls/<N>/files`, since inline `python3 -c` is blocked on
  webhook routes). Equal multisets are the tick evidence; a token
  present on only one side is a real change.
- **A ledger criterion citing CI checks green at the merge commit is
  probed with `gh api repos/<R>/commits/<merge-sha>/check-runs --jq
  '[.check_runs[] | {name, status, conclusion}]'`** — the exact check
  the criterion names must show `conclusion: "success"`;
  `queued`/`in_progress` means the run is still in flight, not failed,
  and the recorded verification stands until it completes.
- **A CI criterion over a window (`a green run after <date>`, `no longer
  failing continuously`) is settled by reading the workflow's runs**
  (`repos/<R>/actions/workflows/<id>/runs`, filtered on the triggering
  event), not by the ticket's narrative. Print the full window sorted
  chronologically: over a wide window a raw success ratio (22 green / 14
  red) reads as failure while the ordered view shows every red was a
  per-item retry gone green within the hour, and the current streak is
  what the criterion asks for — name the last failure and the streak
  since it.

### Requalification evidence discipline

- **A no-op still cites the evidence.** Moved evidence that lands every
  derivation on the same values is still a no-op — report the check WITH
  the evidence cited ("re-scope comment inverted the premise;
  type/Priority/Effort derivation unchanged"). A silent skip reads as
  "evidence not looked at"; the reader cannot distinguish
  considered-and-unchanged from missed. Only a field whose derivation
  actually changed needs the trail comment; unchanged fields need only
  this reported check.
- **A verification comment that corrects the body's measurements
  supersedes the body** — re-derive every level from the corrected numbers
  (true population, true ages, true mechanism), not the body's originals,
  then report which corrections landed and that the levels held against
  them. A no-op justified against the stale body numbers is not a
  requalification; it re-derives against evidence the comments already
  disproved.
- **A human-decision gate in the moved evidence outranks the auto-close
  rule.** When the moved evidence itself defers disposition to a human (a
  comment stating the decision needs the org owner, an open A/B/C
  disposition question, or author and assignee both being automation
  identities with no independent vote), the closure is a REPORTED
  candidate, never executed, even on an explicit requalify dispatch. Fill
  the derivable fields, post the trail comment, and report the pending
  disposition with the recommendation the evidence comment made —
  mutating state across an explicit human gate invents a decision the
  thread reserved.
- **A title contradicted by the moved evidence is not a triage field** —
  leave it alone and flag the mismatch in the trail comment; title/body
  rewording is `issue-scope.md` / `pr-scope.md` territory.
- **When moved evidence widens the fix surface, re-derive Effort from the
  widened scope.** A swap that turns out to span a generator, its rendered
  artifact, and the IaC managing both is `Medium`/`High`, not the original
  `Low` — the old rating derived from the narrower premise the evidence
  broke. The narrowing direction is equally a requalification: when
  corrected measurements show nothing blocks and the residual impact is
  trivial (or self-heals once a named prerequisite lands), Priority drops
  out of `High` and Effort collapses to `Low` — verification-only or moot
  work is `Low`, not the rating the original alarming premise earned.
  Trail-comment each downgrade with the specific measurement that removed
  the severity floor.
- **A same-shape precedent issue cited in the body is corroborating
  context** for the held derivation: read its type/labels/fields in the
  same pass and report agreement.
- **An operator root-cause re-classification is itself moved evidence.**
  When the operator names a different cause than the body's analysis —
  hardware or media failure where the issue investigates a reproducible
  code gap, or the reverse — the issue stops tracking live work and
  requalifies to closed `not_planned` on that dispatch even though every
  metadata derivation (type, labels, assignee, Development link) still
  holds: trail comment first (old → new state, the verdict's evidence,
  each kept field with its value), then close. The closure is about the
  tracking, not the truth of the analysis — the underlying finding stays
  real, and the linked PR's disposition stays a separate dispatch.

### Concurrent writers and read-back races

**The `PUT` echo is not the final state.** A concurrent triage dispatch
(the webhook route re-dispatches the same issue) can overwrite a value
between the write and the verify — the echo confirms what was sent, not
what survived. **The same race fires BEFORE the write: re-read the field
values immediately before the `PUT` and merge from THAT read, never
from the discovery read.** Values that appeared since the first read are
no longer empty — leave them standing; a concurrent pass's values may be
the better derivation. If the pre-write read shows every field filled,
the item is already triaged: report it as such and write nothing — zero
writes is the correct outcome. The fresh `GET` read-back is the truth:
when it differs from the echo, re-check the read-back value against the
derivation rules — if it is still a valid derivation, leave it and
report the discrepancy as a concurrent write; do not blindly re-write,
because two writers ping-ponging one field is worse than one settled
valid value. To prove the concurrent writer rather than just suspect it,
check the timeline for `issue_field_added` / `issue_field_changed`
events attributed to another actor around your write time:
`gh api repos/$R/issues/$N/timeline --jq '[.[] | select(.event |
startswith("issue_field")) | {actor: .actor.login, created_at}]'`.

**A concurrent pass that fills type/fields does not claim the classes it
never touched.** When the fresh pre-write read shows a parallel pass
landed type and field writes mid-run, zero field/type writes is the
correct outcome — but still run the requalification check on every class
that pass left alone: a stale `risk:*` tier standing beside fresh fills
is still a mis-derivation this pass fixes (add the new tier, remove the
old, trail comment). In the trail comment, split attribution explicitly —
which values the parallel pass wrote and were kept standing, which this
pass changed — and flag any calibration divergence as a report note,
never as an edit-war over its values.

**A concurrent dispatch can add a second `risk:*` tier seconds after
your write** — the read-back then carries two risk tiers, breaking the
exactly-one invariant. Prove the collision with the timeline's `labeled`
events (`gh api repos/<R>/issues/<N>/timeline --jq '[.[] |
select(.event=="labeled") | {label: .label.name, actor: .actor.login,
created_at}]'` — the concurrent actor may carry YOUR login, a parallel
dispatch of the same bot, so timestamp decides, never actor identity).
Resolve by **removing your own tier and leaving theirs standing**, even
when your derivation reads more defensible — the exactly-one invariant
outranks the argument, and two writers each keeping their label leaves
the item double-tiered forever. Report the collision with both tiers and
the timeline evidence.

**Renovate force-push clears review requests after a successful write.**
`gh pr edit --add-reviewer` on a Renovate PR can land, verify green on
the immediate read-back, and STILL be gone minutes later: Renovate's
rebase (force-push) wipes pending review requests, GitHub's documented
behavior. When a sweep re-scans reviewer state after the writes, an
emptied request on a renovate[bot] PR is a re-add, not a failed write —
re-add once and report the reset; do not loop (every rebase re-clears
it, so the final state is inherently racy on rebasing bots). Non-bot PRs
keep the request; only force-pushers like Renovate reset it.

**The verify read-back can carry labels or assignees you never wrote.**
Repo automation (stage:* tags on SEP-linked issues, auto-added
co-assignees such as the repo owner) can land between the write and the
read-back. Report them as automation-applied with their trigger, never
claim them as triage assignments and never remove them — they are
evidence, not noise.
