# Ledger and Board Mechanics

Gate 2 scoping, ledger ticking rules, corpus verification, and the board
card hold rule.

## Gate 2 scoped ledger — read the issue's decision thread before BLOCKED

"Unchecked box blocks merge" is right for dischargeable
criteria, but an issue spanning multiple landings carries boxes that are
structurally post-merge — deploy-window load/swap probes, "next run fails no
more" checks — that cannot be ticked until THIS PR lands and deploys. Before
declaring Gate 2 blocked, read the issue's comment thread
(`gh issue view <N> --json comments`): a decision comment that scopes the PR
(e.g. "boxes 2–5 are post-merge measurements and cannot be ticked from this
PR") passes the gate in-scope — land, leave the issue OPEN, route the boxes
to the post-merge acceptance gate, and keep the card held (see the held-card
rule). When no scoping comment exists, judge structurally instead of
defaulting to BLOCKED: a box decidable only from the changed system's live
behavior (resource age after the new cleanup cycle, a binding only the new
manifest creates) is post-merge by construction — the impossibility IS the
scoping, and routing back for a discharge nobody can perform just stalls a
reviewed, green PR. Land with the boxes unchecked, name them in the landing
report as routed to the acceptance gate, and WRITE THE SCOPING DOWN: post a
comment on the issue naming which boxes are routed post-merge and what blocks
each (deploy window, an upstream allowlist decision) — the next sweep inherits
the scoping from the thread instead of re-litigating Gate 2 from scratch, and
boxes the PR itself discharged get ticked with evidence in the same body
edit. Escalate as a defect only when
a box IS dischargeable now and stays unticked. A box explicitly annotated
"(pending decision)" is an owner call, not a measurement: never tick or drop
it unilaterally — surface it as the open question in the acceptance report
and keep the issue open until the owner rules on it.

## Tick ledger boxes by anchored text, then count

When advancing `- [ ]` items in an issue body, anchor each replacement on
the criterion's opening text — a keyword substring over-matches a sibling
criterion that merely mentions the same keyword. After the edit, dump every
box's final state and count it against intent before reporting — from a
FRESH read-back, never from the edit call's own output. Count with plain
grep on the read-back (`grep -c '^- \[x\]'` / `'^- \[ \]'`); a jq `scan` over
the checkbox pattern silently returns empty when its escaping breaks, and
"0 checked, 0 unchecked" then reads as a clean ledger when the boxes are
simply invisible to the broken filter. Likewise `gh issue comment` accepts no
`--json`/`--jq` — it prints the URL on success and dies on the flag otherwise
(the body may still have posted from the same chained call); settle a posted
comment with a read-back of the comments-list tail. `gh issue edit` accepts
no `--json` either — it prints help and edits NOTHING while a chained
`gh issue close` still fires, closing the issue on the stale unchecked
ledger; run the edit bare, then prove the boxes flipped (`grep -c '\[x\]'` on
a fresh `issue view --json body` read) before closing. A `--jq` parse
error on a write call is an unknown outcome, not failure evidence: `gh api`
can complete the mutation and only die compiling the output expression (a
`-F body=@file` PATCH behind a broken `--jq` has landed while still
printing `failed to parse jq expression`) — recount from the read-back
before re-firing, and re-fire only when the count proves the edit absent.

## Ledger claims over a corpus are verified programmatically

When a ledger item asserts a property over a whole corpus ("every `line <N>`
citation matches", "all callers updated"), the evidence is a programmatic
cross-check of EVERY instance against the landed tree — the PR's own checked
box and the issue's spot-check list are not evidence. Extract the cited
anchors from the landed file with a scratch script and verify each against
the referenced file on `main` (for line citations: pull both files via
`gh api contents?ref=main`, regex every `line[s]? N(-M)?`, print the anchor
lines, judge each). A failed check is a reported defect, not a close:
leave the box unchecked with the defect and the fix-PR link recorded in the
issue body, open ONE fix PR carrying the correction (close any overlapping
or superseded PRs with a comment naming the successor — never land two
overlapping fixes), keep the board card at `In review`, and close the issue
only when the fix lands and the corpus check passes N/N.

## Board card may not exist — and may need to be HELD

The "flip the card to Done" checklist item presupposes a card exists. Cheapest
membership probe first: `gh pr view <M> -R <org>/<repo> --json projectItems`
(and the same field on `gh issue view`) returns the array directly — empty
means no card and the flip is a no-op, not a gap to chase. Reach for the
GraphQL connection
(`repository{issue(number:){projectItems{nodes{project{id title}}}}}`; swap
`issue` for `pullRequest` when the card may sit on the PR itself — see
`sks-project`) only when card Status/fieldValues are needed, not for
bare membership. Never probe `projectCards` — it is the sunset classic-Projects
API and errors either way (deprecation NOT_FOUND, or "Field 'title' doesn't
exist on type 'Project'"), and `projectV2Items` is not a field on PullRequest
at all — the V2 field is `projectItems` everywhere. Never mine the REST issue
timeline for card identity either: `added_to_project_v2` /
`project_v2_item_status_changed` events carry null project/item ids. Only if
the probe errors, enumerate boards — and include
closed boards (`gh project list --owner <org> --closed`; without the flag
closed boards are invisible and an item can sit on one). `gh project`
subcommands take `--owner <org>` and `--format json`, not the repo-scoped
`-R` or the global `--json` flag.

**A card whose linked issue stays open is HELD, not flipped.** Flipping the
card to `Done` once `mergedAt` is confirmed live is wrong for
partial-discharge landings: when the issue ledger will not reach N/N (remaining
boxes need a future event — next bot run, next release), the issue stays open
and its card stays `In Progress` — flipping it to Done while the issue is open
is a false report on the board. Flip Done only when the issue is closed with
its ledger fully discharged; record the held card and its pending boxes in the
landing report so the next sweep can finish them.

The hold rule keys on the ISSUE ledger: a card sitting on the PR itself with
no linked issue (`closingIssuesReferences` empty) has no ledger to hold — a
merged PR flips it Done. When the membership probe already returned the
`PVT_`/`PVTI_` ids, do the whole flip in GraphQL (`node(id:<project>)` for
the Status option ids + `updateProjectV2ItemFieldValue`, then a
`fieldValueByName` read-back), skipping the flaky `gh project` CLI entirely —
ids and query shapes live in `sks-project`.

## Gate 2's ledger is the ISSUE body, not the PR body

An unchecked `- [ ]` checklist in the PR body is a verification plan, not a
Gate 2 ledger — Gate 2 reads only the linked issue's body (resolved via
`closingIssuesReferences`). The reverse trap also fires: a bare `#NNNN` in
the PR body may name a *PR*, not an issue — `gh issue view` on a PR number
answers with state MERGED/OPEN and reads like a closed issue, so never
chase a body reference as a ledger; only `closingIssuesReferences` links.
When no issue is linked, PR-body boxes never block the merge: they are
routinely discharged BY the merge, and the subsequent deploy can only be
checked after the Release workflow ships it (e.g. "image built from this
branch boots on a probe VM"). Tick them in
the landing report from deploy evidence, never treat them as a pre-merge
blocker and never edit the PR body to force them green.

## Ticking a ledger by script

Tick boxes by script, not by hand-editing a fetched body: assert every
premise live first (the PR is merged, the artifact on `main` actually
changed, the counterfactual status is absent on the new head), match each
box by a UNIQUE prefix — two boxes that share a leading backticked token
make a `find()` on the wrong one land silently on its sibling — rewrite
only the `[ ]`→`[x]` token plus the evidence suffix, assert the untouched
lines are byte-identical, PATCH, then read the boxes back from GitHub and
compare. Idempotent: a second run must print `already_ticked` and write
nothing. A box whose premise the live run falsified is reopened in place
with a comment naming why — never left ticked because an earlier read said
so.

## Post-merge ledger close and the sibling-automation close

Re-read the live ledger — the Gate 2 read went stale the moment it ran
(`gh issue view <N> --repo <org>/<repo> --json body --jq .body`) — then
advance met items from verified evidence only (`gh issue edit <N>
--body-file <updated body>`), and close only when zero unchecked
`- [ ]` items remain (impossible items struck with a comment per
`sks-issue`, never dropped):

```bash
gh issue close <N> --repo <org>/<repo> -c "Discharged by <PR URL>"
```

Before editing, read `state`, `closed_by` and `closed_at` on the issue
(REST `repos/<R>/issues/<N>`): a sibling automation on the shared login
may already have closed it on the merge notification with boxes
unticked. That close is not a discharge — Reopen bare
(`gh issue reopen <N> --repo <R>`) and post the rationale as a separate
comment naming the undischarged boxes: an inline rationale mangles the
backticked commands the discharge conditions cite.

## Status option ids and the board write

Re-read the Status option ids from the live board before every write
(`node(id:<projectId>){ ... on ProjectV2{ field(name:"Status"){ ...
on ProjectV2SingleSelectField{ options{ id name } } } } }`) and bind the
id to the NAME — an id carried from an earlier read or a handoff is
positionless memory and lands the card in the wrong column (`In review`
and `In progress` are adjacent ids). Read back the name after the write,
never the exit code.
