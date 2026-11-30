---
name: sks-audit-sdlc-efficiency
description:
  "Use when measuring SDLC efficiency: PR cycle time, review latency, and CI queue across the org."
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - audit
    related_skills:
      - sks-audit
      - sks-issue
      - sks-fastlane
platforms:
  - linux
  - macos
  - windows
---

# SDLC efficiency

Process metrics over the orgs' issues and PRs. Census: `gh api
"search/issues?q=org:<org>+is:open+type:issue" --jq .total_count` and the
same with `type:pr`; intersect both counts with the non-archived repo
list, since the search API has no archived filter. Untriaged: open items
missing derivable metadata, computed against what each repo supports.
Latency: over merged PRs in the window, time to first review and time to
merge, with bot-authored PRs in a separate row. Residue: issues still open
whose linked PR already merged, read per PR from Development links.
Stalls: open PRs with `reviewDecision` CHANGES_REQUESTED or
REVIEW_REQUIRED, or `mergeStateStatus` BLOCKED or BEHIND, older than 7 days.
Stale branches: heads merged or behind the default branch older than 7
days. Record every number before drawing any conclusion, and re-measure
in-session — a previous run's numbers are the baseline, never the current
value. Completion check: census, untriaged,
latency, residue, stalls, and stale branches each carry a recorded value
per org, with the median reported beside any p90. Cross-check the residue
count per PR, never by repo-wide text search. Findings from this surface
are proposals: file issues only, no fastlane PR.

Deep-dive commands: read `references/sdlc-efficiency.md` when measuring PR
and dependency cycle-time signals.
