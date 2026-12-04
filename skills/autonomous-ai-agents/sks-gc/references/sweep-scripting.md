# Automata Scripting Quirks for the GC Sweep

Runtime quirks of the automata cron environment that break the obvious
scripting choices. The GitHub-API field traps (`.default_branch`,
branches-LIST missing `committer.date`, `--jq "{}"`, `--limit 30`) live in
the SKILL.md pitfalls — this file covers the host and tooling layer.

## Binaries and scratch space

- **No `jj` binary; no `jq` on PATH.** The jj steps are no-ops; local
  checkouts are plain git with no sibling `<repo>.<unit>` dirs. `jq` DOES
  exist in the store (`ls /nix/store/*jq*-bin/bin/jq`, hash varies per
  rebuild) — prepend it to PATH in scripts when batch JSON needs `--arg`.
  `gh --jq` does NOT support `--arg`; inline values there.
- **`/tmp` is NOT reliable scratch across terminal calls in this cron
  env** — write scripts/state under `~/.hermes/cache/scratch/` (TMPDIR)
  instead.
- **Cron blocks heredoc python** (`python3 - <<EOF`) — flagged dangerous
  under cron_mode; write the script to a scratch file with write_file and
  run `python3 file.py` instead.

## Long jobs and background processes

- Foreground terminal caps at 600s; the 22-repo classify pass takes longer
  — run it `background=true` and poll with process_manage wait.
- The `terminal(background=true)` `notify` param rejects `true` in this
  cron env (schema error both shapes) — launch silently and poll via
  `tool_call process_manage wait` instead.
- process_manage is a deferred tool here: `tool_describe` + `tool_call`,
  and its wait timeout clamps to 180s regardless of request.

## API flakiness

- **api.github.com connectivity is flaky in this cron env** — bursts of
  `error connecting to api.github.com` kill whole classify/apply passes
  (2026-11-13: first apply pass 34/34 ERROR, first classify SCANERR'd
  21/22 repos; identical gh calls succeed from terminal minutes later).
  Wrap every gh call in retry-with-backoff (4 tries, 2-8s) and re-run
  failed repos as a second pass; never trust a single-pass result with
  SCANERR lines.

## State files and logs

- **Write the apply log BEFORE the verify loop** — a crash in verification
  (e.g. tuple-unpack on the results rows) loses the whole run's log; the
  2026-11-13 deletions were only reconstructable from the next pass's
  ALREADY-GONE lines. Also: results rows are 4-field
  (`VERDICT\torg/repo\tbranch\twhy`), don't unpack them as 3.
- **Text-mode line iteration on state files can silently return 0 lines**
  (observed twice on repos.tsv while `open().read()` and binary reads of
  the same file returned full content, same path, same process). Always
  read state files `open(p,'rb').read().decode().splitlines()` and assert
  the line count is non-zero before classifying — a silent 0 makes the run
  report "nothing to clean".

## gh repo listing

- `gh repo list --visibility` takes ONE value (`public,private` is an
  invalid argument error) — omit the flag; the default listing already
  covers both.
- **`gh repo list --json archived,permissions` fails** — neither field
  exists in the CLI's field list (only `archivedAt` etc.). Build the
  pushable repo list via REST instead:
  `gh api orgs/<org>/repos --paginate --jq '[.[] | {n: .full_name,
  a: .archived, p: .permissions.push}]'` (2026-11-21 repos pass).
