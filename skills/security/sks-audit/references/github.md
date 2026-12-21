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
