# Issue Clustering (Epic Grouping)

How to inventory epics, attach issues to them, and judge "done" from linked
PR evidence. Verified live against `cloud-pi-native` on 2026-12-17 (org sweep:
384 open issues, 22 epics, 135 sub-issue links).

## 1. Epic inventory

An epic is an open issue that either carries the `epic` label or has
`subIssues.totalCount > 0` (a parent-only pseudo-epic). Enumerate org-wide
with one GraphQL pass per repo (paginate `issues(first:100, after:$cursor)`
selecting `number title labels subIssues(first:1){totalCount} parent{number}`);
REST list endpoints hide `parent`, so GraphQL is the only reliable read.

## 2. Attaching a child to an epic

GraphQL-only; REST `POST .../parent` 404s.

```bash
P=$(gh api repos/<R>/issues/<epic> --jq .node_id)
C=$(gh api repos/<R>/issues/<child> --jq .node_id)
gh api graphql \
  -f query='mutation($p:ID!,$c:ID!){
    addSubIssue(input:{issueId:$p, subIssueId:$c}){ issue{ number } }
  }' \
  -F p="$P" -F c="$C"
```

Rules:

- Direction is parent → child: `issueId` is the epic, `subIssueId` the child.
  Reversed, the error reads as a misleading "circular dependency".
- **Trail comment on the child before the mutation** (field, old → new,
  evidence). A relationship write with no comment is a silent metadata edit.
- **Authoritative read-back is REST** `GET repos/<R>/issues/<parent>/sub_issues`
  — both the child's `parent` and the parent's GraphQL `subIssues` connection
  can read back empty while the link is live.
- The errors "Sub issue may only have one parent" / "duplicate" are ambiguous:
  the link either already exists or landed despite the error. Re-read via
  REST before concluding anything; if the child already has a parent, the
  mutation is a no-op — report it, never force a re-parent, and never remove
  an external actor's attachment without instruction.
- Respect the operator's touch filter (e.g. only issues assigned to the
  operator's identities); report the rest, don't touch them.
- **Stale parent links**: the inventory pass reads every child's
  `parent { state stateReason }` in the same sweep. A child whose parent is
  **closed** — typically a parent closed as `duplicate` of a canonical epic —
  carries a stale link. Resolve the canonical successor in the same pass (a
  close comment naming #M is not proof: only an #M verifiably open counts),
  then repair: trail comment on the child first, `removeSubIssue` on the
  stale parent, `addSubIssue` on the successor, authoritative REST
  `sub_issues` read-back on the new parent. When no open successor can be
  established, report the stale link — never force a re-parent onto an
  unverified target.

## 3. Done-evidence tiers (never trust a mention)

- **Delivered**: a merged PR whose PR-side `closingIssuesReferences` includes
  the issue (GraphQL `pullRequest(number:){ merged closingIssuesReferences }`).
  Timeline `cross-referenced`/`connected` events are mentions, not close-links.
- **Mentioned only**: timeline cross-reference to a merged PR without a
  close-link — not proof of delivery. Prior requalification comments
  ("réouverture — critères non cochés") override any merged-PR mention.
- **Acceptance ledger**: a `- [x]` tick needs verified diff/check evidence,
  not a comment or a label. Unticked criteria mean not done, even with a
  merged PR attached.
- Consequence: a done issue in a future milestone moves to the current
  shipping milestone (milestone = what ships); close as `completed` only with
  the trail comment and the evidence.

## 4. Thematic grouping of parentless issues

Score each parentless issue against same-repo epics (title-token overlap +
label overlap) and against cross-repo theme keywords. Tiers:

- **strong** — score >= 2 or same theme as the epic: attach.
- **weak** — score 1 only: human judgment; never auto-attach.
- **none** — no epic in the repo: mint a thematic epic only where a
  repo+theme cluster holds >= 3 candidates, following the org `EPIC.yml`
  template (title prefix `🌈 [EPIC] - `, label `epic`, sections Contexte /
  Besoin et périmètre / Définition du fini / Références). Do not
  manufacture groupings for one or two stragglers.

## 5. Measured outcome (2026-12-17 sweep)

Org-wide epic coverage went from 34.1% to 46.5% attached after one strong +
thematic pass (37 verified `addSubIssue` links, 3 new thematic epics, 3 no-ops
reported where the child already had a parent).
