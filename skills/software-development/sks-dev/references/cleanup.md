# Cleanup

Resources the dev loop creates, and their removal. Run when a
unit lands or is abandoned.

## Isolation workspace

Implementation units run in a fresh workspace
(`../<repo>.fix`, or per-unit dirs via `sks-delegate`).
`jj workspace forget <name>` removes the registration only —
the directory stays. Remove both:

```bash
jj workspace forget <name>
rm -rf ../<repo>.fix
```

Verify with `jj workspace list`.

## Scratch copies

Manual `/tmp/wip*` copies exist outside jj tracking. They are
removed by hand only when they are yours: list first, confirm
ownership from content, then delete. Never sweep another
session's scratch by glob.
