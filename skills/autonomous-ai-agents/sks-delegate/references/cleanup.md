# Cleanup

Resources one delegated unit creates, and their removal. Run
after the unit lands or is abandoned.

## Workspace directory

`jj workspace add ../<repo>.<unit>` creates the directory and
registers the workspace. `jj workspace forget <name>` removes
the registration only — the directory stays. Remove both:

```bash
jj workspace forget <repo>.<unit>
rm -rf ../<repo>.<unit>
```

Verify with `jj workspace list`: the unit name must be gone.

## Bookmark

The unit bookmark is a local pointer until pushed. Delete it
with `jj bookmark delete <unit>` once its commit is merged or
abandoned. A pushed branch is deleted only per the landing
rules in `SKILL.md` — never on cleanup instinct.
