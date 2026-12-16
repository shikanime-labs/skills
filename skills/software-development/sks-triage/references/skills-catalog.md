# shikanime-labs/skills Triage Calibration

Sibling calibration set for skill-doc issues (re-verified live 2026-12-16):
Task + Priority=Medium + Effort=Low + risk:low is the repo norm for skill
work generally — single-file prose fixes AND skill-behavior/process asks
(a new audit-surface cross-check rates the same as a prose fix: internal
tooling surface, no shipped-product blast radius). The open corpus
carrying any risk label is tiny, so one bulk `/issues?state=open` pass
filtered on `risk:*` is the cheapest family harvest.

## Field notes

- pinnedFields on this org: Task→Priority+Effort only; Bug adds
  Reproduce; Feature adds Start/Target dates. Task-typed issues must leave
  dates and Reproduce unset — even when a CLOSED Task sibling carries a
  stale Target date (pre-pin or pre-type artifact); the live pin table
  outranks sibling residue, do not treat the stale date as precedent to
  fill dates on a Task.

## Evidence and board

- Issues here commonly carry a connected fix PR at triage time — read
  `pulls/<N>` + `/files` diff stats as the Effort evidence and check
  `closingIssuesReferences` before claiming a link gap.
- Body-vs-diff mismatch check: the issue's References section may name a
  second file the fix PR never touches (e.g. #692 cited cpn.md, PR #693
  changed only SKILL.md). Report it as a PR-triage note; never edit the
  issue body during a sweep.
- skills issues do carry board cards (live 2026-12-16: #915 and #210 on
  Automata, #903 on Nishir, `projectItems.totalCount = 1` each). Read the
  card's Priority and Size and mirror the org fields where they are empty
  (Medium/Low → P2, Effort Low → S); `projectItems=0` is the reported
  pipeline blocker, not a skip.
