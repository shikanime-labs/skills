# GitHub Issue and Pull Mechanics

The `gh` reads and writes the loop names outside the board API (that
plane lives in `references/toolchain-pitfalls.md`): resolving a bare
number, reading a card's linked PR and issue, ticking ledger boxes
byte-exactly, and the per-iteration read-back. Not needed at default
skill load; read the section a step points at when it runs.

## Resolve a bare number

"continue N" / "land N" / "what about N" names a number, not a repo or a
type. Resolve it across the whole candidate space before reporting
anything:

```bash
gh api repos/<o>/<r>/issues/<N> --jq '{title,state,pull_request}'
gh pr list --repo <o>/<r> --state all --search '<N> in:title,body'
git ls-remote --heads https://github.com/<o>/<r>.git | grep <N>   # branch names
```

The loop resolves it with the unified issues endpoint `issues/<N>`:
`gh pr view <N>` 404s on an issue, and `gh issue view <N>` on a PR — the
per-type commands hide half the space. The unified endpoint returns both
(`pull_request` is non-null for a PR).

## Read a card's linked PR and issue

Stale-board verification reads: resolve each card's linked PRs
(`pulls/<n>` state + merged) and its issue state. A linked PR closed
unmerged is not proof the unit never landed — its last comment usually
names the replacement PR, and that PR's merge is the landed artifact to
verify.

## Tick ledger boxes with a byte-exact body edit

Tick boxes with a byte-exact body edit: fetch the body with
`sys.stdout.write(json.load(sys.stdin)["body"])`, because `--jq .body`
adds a trailing newline and silently changes the body. Count the open
boxes first (a blanket `[ ]`→`[x]` flip is safe only when exactly the
verified ones remain open), flip only the target markers, PATCH a JSON
payload built in Python, and read back the same length and the new
unticked count before closing.

## Per-iteration read-back

```bash
# per iteration: the card moved and the evidence exists
gh issue view <N> -R <org>/<repo> --json state,comments -q '.state'
gh pr view <PR> -R <org>/<repo> --json state,url -q '"\(.state) \(.url)"'
```
