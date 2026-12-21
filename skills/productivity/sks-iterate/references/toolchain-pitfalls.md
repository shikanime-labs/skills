# Toolchain pitfalls

jj, `gh` and shell rules that bite mid-unit. `SKILL.md` keeps only the
loop; read this file when a jj/gh command misbehaves mid-loop, and before
the first branch or push of a unit.

- [jj](#jj)
- [gh](#gh)
- [gh: project board API](#gh-project-board-api)
- [Shell](#shell)

## jj

- **A jj workspace that reports `The working copy is stale` after a
  sibling's rebase bumped the operation log is not yours to refresh.**
  `jj workspace update-stale` there rewrites a checkout another session
  may be mid-push on.

  - Create the unit's workspace from a checkout that reads fresh instead.
  - Prove parentage from the revset: `jj log -r @-` prints the main tip;
    compare on a fixed prefix, the same width both sides.
  - Leave the stale one for its owner.

- **`jj new --no-edit` leaves `@` on the parent.** After any `--no-edit`,
  read `@` before reading a file, and `jj edit <child>` before patching.
  Never wrap jj in `cmd || true`: it hides the exit code and turns a
  refused push into a silent one.

- **After `jj commit` + a trailing `jj new`, the landed change is `@-`,
  not `@`.** A bookmark set to `@` pins the empty child, so `jj git push
  -b <name>` ships the main tip and `gh pr create` refuses with "No
  commits between main and <branch>". Set the bookmark to the change's
  commit id (or `-r @-` when a fresh empty `@` follows it) and re-read
  `jj log -r <bookmark>` before pushing.

- **A new branch off main needs three proofs before the first edit.**

  - `git fetch` updates git refs, not jj's view: run `jj git fetch
    --remote origin --branch main` and use `main`.
  - `jj new <rev>` creates a CHILD of `<rev>`.
  - `jj log -r '@-'` must print the main tip (compare on one fixed
    prefix width).
  - `@ & ::<other-open-branch-tip>` must be empty.
  - Create the bookmark only after the last two pass.

- **A `BEHIND` PR whose CI fails only on the merge takes a merge commit,
  not a rebase.** Reproduce locally with `jj new <branch-tip> <main-tip>`
  (both parents positional) and run the suite on that tree; then fix as a
  child of the branch tip and push fast-forward.

- **A branch head that moved with no local `jj op log` entry has another
  writer; find it before touching the branch.** Enumerate the candidates:
  cron jobs (`~/.hermes/cron/jobs.json`, plus the `mtime` of each
  `~/.hermes/cron/output/<job_id>/`), running cards on every kanban
  board, and pushes under the other `gh` identity on the shared login.
  Pause the writer (`cronjob_manage pause`) rather than racing it, and
  prefer keeping the extra commit over a force-push while the operator is
  reviewing that head.

## gh

- **`gh pr list --json body` hangs on a large repo.** Body text in a
  list query is the slow path and took a tool call past its ceiling. List
  with `number,headRefName,isDraft,updatedAt` and read the one body you
  need by `gh api repos/<o>/<r>/pulls/<N>`.

- **`gh view --json` field names are not the REST names.** `gh pr view` has
  no `merged` (it is `mergedAt`; REST `pulls/<N>` has `merged`), and
  `gh issue view` has no `type` (it is `issueType`, an object with `name`).
  The available-field list is printed in the error, read it once.

- **A job-log fetch that exits non-zero produces an EMPTY file, and a
  grep over it counts zero — an absent-evidence verdict, not a finding.**
  `gh api repos/<o>/<r>/actions/jobs/<id>/logs` refuses on terminal
  escape sequences unless you pass `--allow-escape-sequences`, and exits 1
  writing nothing. Check the exit code and `wc -c` of every log BEFORE
  trusting a count derived from it; re-fetch with the flag when a log
  reads empty for a job that ran.

- **A CI wait loop's own regex is not a verdict — the state string is.**
  Counting `pass` lines as "pending" prints `PENDING=9` beside a green
  run; read `mergeStateStatus` and the per-check states, and treat a loop
  counter as a hint only.

- **A "non-SUCCESS check" count is not a failure count.** Path-filtered
  workflows register as `SKIPPED`/`COMPLETED` on every PR they do not
  apply to, so "bad = conclusion != SUCCESS" prints 2 beside a green
  run and turns a merge verdict into an investigation. Count failures as
  `conclusion != "SUCCESS" and conclusion != "SKIPPED"`, and name the
  non-success conclusions (`SKIPPED`/`NEUTRAL`) when reporting a rollup
  as green.

- **`gh`'s JSON booleans lowercase to `true`/`false` in `--jq .field`
  output.** An expected value of `True` (Python casing) fails a correct
  check on every run; assert the lowercase form, or parse with `--json`
  plus a real JSON parser instead of string-matching jq output.

## gh: project board API

Traps in hand-written `gh api graphql` board reads and writes. Prefer
`scripts/board-pull.py`; these apply when a query is written by hand.

- **An `options` field directly on `projectV2` does not exist.** Read the
  option list fresh when writing a column move, through the Status field:
  `projectV2(number:N){ field(name:"Status"){ ... on
  ProjectV2SingleSelectField { options{ id name } } } }`.
- **A single `items(first: 100)` read on a larger board drops the NEWEST
  cards**, the steered and in-flight ones. It prints a board that ends in
  `Todo` while `In Progress` is populated, so page through every cursor.
  Pass the cursor only from the second page on: `-f end=` with an empty
  string fails validation.
- **Read Status/Queue through aliased `fieldValueByName`, and write
  through
  `updateProjectV2ItemFieldValue(input:{... value:{singleSelectOptionId:}})`,
  never a flat `singleSelectOptionId:` argument.**
- **After a column move, read the item back before naming the next
  card.** Write through `updateProjectV2ItemFieldValue`, then read the
  item's Status through `fieldValueByName(name:"Status")`. The item id
  comes from the board pull, matched by repo and issue number — never
  from memory or the previous unit's write: a guessed `PVTI_…` is
  rejected `NOT_FOUND` (harmless, a wasted call), and a remembered one
  for a different card moves the wrong card.
- **Single-select options are mutable state, not constants.** A sibling
  session can rebuild a field's options (new ids, renamed or added values)
  between two writes: option ids cached earlier in the same session are
  then rejected ("single select option Id does not belong to the field").
  Resolve the option id live immediately before EVERY column write,
  never from an earlier call. And when a write reports success but the
  item's Status reads back `null`, that can be a stale read rather than
  a lost write — re-read through the issue-side `projectItems` path (or
  a fresh query) before re-writing; blind re-writes with stale ids then
  fail on the option-id check and mask the real state.

## Shell

- **Write every non-trivial shell command as a script file before
  running it.** Inline one-liners break on the tool's own quoting three
  ways that each cost a round trip:

  - double quotes inside `python3 -c` f-strings;
  - a `$(…)` whose inner command carries a quoted revset;
  - a jj template with an unquoted `()` (a real bash syntax error, not
    a wrapper quirk).

  A `.py` or `.sh` in scratch runs first time; `read_file`-verify the
  template strings are single-quoted.

- **A verification script under `set -euo pipefail` must not assert
  expected-zero with `grep -c`.** `grep -c` exits 1 when the count is 0,
  the exact outcome a "want 0" check hopes for. Pipefail turns that into
  a script death between the check and the next step, so the run aborts
  on success. Count with `awk '/pattern/{n++} END{print n+0}'`, or append
  `|| true` to the count line only: a count is a read, never a write, so
  masking it breaks nothing.

- **Never `|| true` a write command.** A masked `gh pr comment` that was
  meant as a probe posted a real comment; the exit it hid was the one
  that would have stopped it. Mask only reads; a write runs bare and its
  output is read.

- **Run long remote operations detached on the remote host, not as a
  foreground ssh command.** Use `nohup <cmd> >/tmp/<log> 2>&1 & echo
  pid=$!`, then poll the pid and log from a later call. The local
  terminal tool kills a foreground command at its timeout cap, and the
  ssh session teardown takes the remote child down with it: a store GC
  or rebuild restarted from zero on every retry.
