# GitHub Identity Switch Commands

Read when running a switched section — the lock script with its restore
trap, the switch, the proof reads and the token-only read live here; not
needed at default skill load. References from the body: Procedure steps
1–4, Pitfalls and Verification. `gh` has no `GH_USER` selection
(<https://github.com/cli/cli/issues/12145>): `gh auth switch` is the
identity-switch mechanism, it is global, and it runs under the lock.

## Acquire the lock and arm the restore trap (step 1)

A `mkdir` lock with a bounded wait — 60 tries 0.5 s apart, then
`BLOCKED: identity lock held` and exit 1 — whose EXIT trap restores the
default identity and removes the lock. The trap is crash insurance, not the
excuse; `<default identity>` is whatever step 2 showed active.

```bash
L=/tmp/gh-identity.lock
n=0
until mkdir "$L" 2>/dev/null; do
  n=$((n + 1))
  [ "$n" -lt 60 ] || { echo "BLOCKED: identity lock held"; exit 1; }
  sleep 0.5
done
cleanup() {
  gh auth switch --hostname github.com --user <default identity>
  rmdir "$L" 2>/dev/null
}
trap cleanup EXIT
```

## Record the active identity (step 2)

Restoration is checked, not guessed: `gh auth status` lists every logged-in
account, so read it before scripting a flow that needs the target.

```bash
gh auth status --hostname github.com
```

## Switch, prove the flip, operate (step 3)

`gh api user` verifies the flip — run it before any dependent command; the
login must read back as the target. Then the scoped operation, and only
that.

```bash
gh auth switch --hostname github.com --user <target identity>
gh api user --jq .login
# ... the scoped operation, and only that ...
```

## Restore and prove (step 4)

Step 4 restores the default identity immediately after the scoped operation
and `gh auth status` verifies the restore.

```bash
gh auth switch --hostname github.com --user <default identity>
gh auth status --hostname github.com
```

## Verification

The active account reads back as the identity recorded in step 2.

```bash
gh auth status --hostname github.com   # active account is the expected one
```

## Token-only reads

A read that needs only the identity's token switches nothing. Token-only
reads do not change git or jj commit identity either: `gh auth switch`
does not touch `user.email` or signing config.

```bash
gh auth token --hostname github.com --user <identity>
```

## Approve as a non-author

The reviews API rejects APPROVE from the PR author (422 "Can not approve
your own pull request") — prove the active login differs from the PR author
before the approve call, not after the 422.

```bash
gh api user --jq .login
```

## Per-account config dirs

A per-account `GH_CONFIG_DIR` dir needs an interactive `gh auth login` per
account before it works: the shared keyring does not yield tokens to a
copied `hosts.yml`. An exported `GH_TOKEN`/`GITHUB_TOKEN` overrides
`gh auth switch` — unset both before the switched section.
