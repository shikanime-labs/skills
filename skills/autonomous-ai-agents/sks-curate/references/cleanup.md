# Cleanup

Resources a curation pass creates, and their removal.

## Workspaces

Curation checks out revisions in fresh workspaces
(`jj workspace add ../<name> -r <rev>`). `jj workspace forget
<name>` removes the registration only — the directory stays.
Remove both when the pass closes:

```bash
jj workspace forget <name>
rm -rf ../<name>
```

## Probe scratch

Contrastive runs import `probe.py`, which writes `__pycache__`
beside it in the catalog tree, and comparing old/new bodies
usually means two scratch files. Remove the scratch bodies and
any `__pycache__` the import created (`find <dir> -name
__pycache__`); the catalog `.gitignore` keeps new ones out of
status but not off disk.
