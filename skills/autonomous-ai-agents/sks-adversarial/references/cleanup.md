# Cleanup

Resources one probe creates, and their removal. Probes run in
disposable workspaces on purpose; the workspace is garbage the
moment the verdict is recorded.

## Probe workspace

Units run via `sks-delegate` pattern (`jj workspace add -r
main@origin`). `jj workspace forget <name>` removes the
registration only — the directory stays. Remove both:

```bash
jj workspace forget <name>
rm -rf <probe-dir>
```

## Seeded artifacts

A probe that seeds files, pods, or other objects enumerates
them in its ledger before running. Delete exactly those after
the verdict, and verify each is gone. Anything the probe did
not seed is not the probe's to remove.
