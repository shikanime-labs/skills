---
name: sks-audit-github-security
description:
  "Use when auditing GitHub security alerts (code-scanning, secret-scanning, dependabot) across orgs: enumerate, dedup, file findings."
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

# GitHub security alerts

`gh api /orgs/<org>/code-scanning/alerts --paginate` — same for
`/secret-scanning/alerts` and `/dependabot/alerts`, per org in scope. Keep
`state=="open"`; record alert type, repo, severity, CVE or rule id, html_url
and created_at, ranking critical and high first, with secret-scanning always
urgent and dependabot by manifest reachability when evidenced. Cross-check
the perimeter surface before filing; already-proven findings are referenced,
not re-filed. Fastlane scope: dependency bump, config hardening flag.

Completion check: every org × alert-type pair enumerated. Pitfalls: org-level
endpoints need ownership scopes, so a 404/403 is permission rather than zero
alerts; dependabot's endpoint is the flakiest of the three, so a truncated
page looks like a clean repo — reconcile repo counts when the run matters.
Secret-scanning 404s from an identity without organization administrator
or security-manager access mean the pair is unreadable for this run.
Repository-admin access alone does not authorize the organization
endpoint. Record the pair as unreadable, never as zero alerts.

Deep-dive commands: read `references/github-security.md` when alert feeds
return 404/403 or org and repo counts disagree.
