# Shikanime Continuity

Where the parts of the plan live for the shikanime orgs. Common org rules are in
`sks-harness` `references/shikanime.md`.

| Part | Place |
| --- | --- |
| Strategy, targets, scenarios, order | `shikanime-studio/websites`, `apps/docs/docs/infrastructure/continuity.md` |
| What to do on the day, how to test | the guides `recover-from-an-outage.md` and `test-a-recovery.md` beside it |
| Cluster, volumes, databases | `manifests`, skills `disaster-recovery`, `longhorn-recovery`, `database-recovery` |
| Machines and control plane | `machines`, skill `node-recovery` |
| Gaps, keys, untested restores | a private document of the maintainer, never a repository |

- All these repositories and the site are public.
- The maintainer is the only owner of targets and the only one who approves a
  restore, a failover or an outage test.
- Films, series and music are found again and have no backup, by decision. Do
  not list that as a gap.
- A change of a storage class, a backup job or a retention changes a target:
  correct `continuity.md` and `storage.md` in the docs with it.
