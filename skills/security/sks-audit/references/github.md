# GitHub Dedup and Read-Back Commands

Read when deduplicating a sweep against the filing repo and when reading
filed findings back; org targets and filing repos live in
`references/shikanime.md`.

## List the filing repo's open issues for dedup

```bash
gh issue list -R <repo> --state open
```

Match on object identity (repo+alert, object+reason, namespace/name),
never on message text — flapping sources re-file every sweep otherwise.
Tracked findings are listed in the report, never re-filed.

## Read a filed finding back by object identity

```bash
gh issue list -R <repo> --state open --search "<object identity>"
```

## GitHub security alerts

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

### GitHub Security Alerts (deep dive)

- Orgs in scope: `shikanime-labs` and `shikanime-studio`.
- Alerts file in the affected repo; assignee `yorha-operator` where
  eligible — always (participation role).
- Secret-scanning alerts are always urgent; the issue carries the alert link
  and location, never the secret value.
- Probe fallback: a secret-scanning 404 from an identity without organization
  administrator or security-manager access means unreadable. Report it per
  org as unreadable, never as zero alerts.
- Dependabot fallback: when `/orgs/<org>/dependabot/alerts` 404s (needs
  organization owner or security-manager role), read
  `/repos/<org>/<repo>/dependabot/alerts?state=open` per repo. The legacy
  hyphenated `/dependabot-alerts` route is removed and 404s everywhere;
  use the slash path.
- Dependabot alerts pause on repos inactive for a year, which turns the
  per-repo endpoint 404: record the repo as paused, never as zero alerts.
- Fastlane merge mechanics and receipt comment live in
  `sks-land` `references/fastlane.md`.
- Findings already proven or tracked by the perimeter redteam surface of
  `sks-audit` are cross-referenced, not re-filed.
