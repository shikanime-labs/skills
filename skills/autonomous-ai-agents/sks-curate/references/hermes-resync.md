# Hermes Resync (Whole-Catalog Pass Companion)

Harness-specific resync paths for Hermes agents. The neutral flow lives in
`whole-catalog.md` step 5; read this when the target agents run Hermes.

## Tap (default)

```bash
hermes skills tap add <org>/<repo> 2>/dev/null || true
hermes skills update            # every outdated skill
hermes skills update <skill>    # one skill by name
```

`hermes skills update` takes an installed skill name — all outdated skills
when omitted — never the tap name; `--force` overwrites local edits.
Re-adding the tap (it may already exist) points it at the current repo.

## Manual copy (fallback)

```bash
cp -r skills/<category>/<skill> ~/.hermes/skills/   # edit/ or workflow/
```

Repeat per updated skill. Hermes's security scan blocks some catalog skills
from the tap; `sks-review` and `sks-harness` stay blocked with `--force`.
Copy those. Resolve the real home from `$HERMES_HOME` when a profile is
active (`~/.hermes/profiles/<name>/skills/...`), never hardcode `~/.hermes`.

Neither route removes a skill the catalog dropped or merged into another, so the
old copy keeps competing for the same requests. List the installed `sks-*`
directories that `skills.json` no longer names, and delete those.

## Profiles

The resync dispatches across every installed profile, not just the default
agent. Refresh the distribution checkout first — fast-forward it to
`origin/main` — then enumerate the profiles and update each one in place;
do not reinstall an existing profile. The forced update replaces each
installed `~/.hermes/profiles/<name>/config.yaml`, so first copy it to
`config.yaml.bak` beside it, diff it against the catalog's
`profiles/<name>/config.yaml` and report any key only the installed copy has:

```bash
git -C <checkout> fetch origin main && git -C <checkout> merge --ff-only origin/main
hermes profile list
hermes profile update <name> --yes --force-config   # once per profile
```

`hermes profile update <name>` re-fetches the distribution from its
recorded source (the local checkout), so a stale checkout replays stale
content. The fast-forward is what makes the dispatch current.
It overwrites the distribution-owned files (`SOUL.md`, `mcp.json`) and the
skills and cron jobs the distribution ships. A skills directory the
distribution ships is replaced as one unit on update: a skill you added in
its own directory stays, a file added inside a shipped skill's directory
does not survive — keep hand-added skills in their own directories. User
data (memories, sessions, auth, `.env`) is never touched.

The distribution owns a profile's `config.yaml` too; Nix writes no profile
files. A plain update keeps the installed copy, so pass `--force-config`,
which replaces it with the one from the catalog. Settings that must last go
through a reviewed change to `profiles/<name>/config.yaml`, never into the
installed copy. The main agent's `config.yaml` stays with the host or the pod.

When `--ff-only` refuses, read the checkout before touching a ref. A
profile-distribution checkout can sit on a feature branch whose tip is
content-identical to a landed commit (`git diff --stat <local> <landed>`
is empty) while its local `main` is a stale pre-squash mirror. A reset is
not the resync's call. Repair with `git checkout --detach origin/main`:
the working tree moves to the landed tip and every branch stays.

Install profile distributions from the durable clone at `~/skills`, never a
scratch or `/tmp` dir a sweeper can remove. The profiles also read the
catalog from it, so clone it there first when it is missing. A dead source
path leaves every profile installed from it unrefreshable.

`skills.external_dirs` lists the clone twice. In a container, commands run
with `~` at `$HERMES_HOME/home`, while Hermes itself reads its settings with
`~` at `$HERMES_HOME`, so it finds the clone at `~/home/skills`. Hermes skips
the path that doesn't exist.

When the recorded source is dead — `hermes profile update` fails with
`Cannot resolve distribution source` — repair by re-pointing the
profile's `distribution.yaml` `source:` to the durable clone, then
re-running `hermes profile update <name>`. Re-pointing preserves user
data; a `--force` re-install is a fallback only, because it drops keys that
exist only in the installed `config.yaml`. A source that is alive but stale
(an old per-PR worktree checkout) replays that era's SOUL/config/cron without
any error — `hermes profile show <name>` names it; re-point it the same way
to the checkout that tracks `main`, then update.

A profile that exists in the catalog (`profiles/<name>/`) but is installed
nowhere is a gap, not a skip. Install it, then confirm with
`hermes profile info <name>`:

```bash
hermes profile install --yes --name <name> --force ~/skills/profiles/<name>
```

In a container, the commands of a profile run with `~` at the profile's own
`home`, which has no `gh` login and no clone. Link it to the main one after
an install, once it is empty; `$HERMES_HOME` is the main home here:

```bash
rmdir "$HERMES_HOME/profiles/<name>/home"
ln -s ../../home "$HERMES_HOME/profiles/<name>/home"
```

Verify per profile: `hermes profile show <name>` is the source-health
check — it prints the recorded `Installed from:` path, so a dead source
shows there first; `hermes profile info <name>` prints the refreshed
manifest and version after a successful resync. The profile's skill
bodies under `$HERMES_HOME/profiles/<name>/skills/` carry the new
content.

### NixOS-declared hosts

- **Run every write as the service user.** The NixOS module runs Hermes
  under its configured user (default `hermes:hermes`) with the state dir
  as home (default `/var/lib/hermes`): commands write as `runuser -u
  <user> -- env HOME=<stateDir> ...`, and profiles live at
  `<stateDir>/.hermes/profiles/<name>`. Read the host's module values
  before writing — the defaults are overridable per host.
- **root's PATH carries no `git` or `python3`.** Resolve git at its nix
  store path: `ls -d /nix/store/*-git-2.*/bin/git`.

## Verify

`hermes skills list` shows each updated skill. `hermes skills diff` only
compares a local copy against the bundled stock copy, so for tap-installed
skills verify by reading the installed body under `$HERMES_HOME/skills/`
and confirming the new content landed.

## Pitfalls

- **Bundled vs hub-installed skills.** If a skill is bundled with Hermes, a
  manual `cp` marks it `user-modified`, which blocks future `hermes update`
  refreshes; `hermes skills reset` clears that and lets updates flow again.
  Prefer the tap/update path for bundled skills.
- **Profile-aware paths.** Local agents may run under a profile; resolve
  `$HERMES_HOME` instead of assuming `~/.hermes`.
- **`hermes skills update` is a no-op for local-copy skills.** The tap updater
  only refreshes hub/tap-installed skills; a skill copied manually into
  `$HERMES_HOME/skills/` loads as source `local` when its name is not
  bundled; a copy over a bundled name still shows `builtin`. Either way
  the updater reports "No updates available" after a fresh copy. Confirm
  each changed file is live via `hermes skills list` plus a read of
  `SKILL.md` and every changed `references/` file — `hermes skills diff`
  cannot see it.
- **Diff before every manual copy.** Run `diff -rq <src> <dst>` (or a
  directory hash) before each `cp -r`; copying unconditionally on a
  no-change run manufactures a false-positive deliverable — the resync
  report then cites a sync that changed nothing.
- **Catalog-skill distribution profiles ship no skills.** A distribution
  installed from `profiles/<name>/` refreshes only SOUL/config/cron on
  update; catalog skills reach profile homes as flat manual copies under
  `skills/<name>/` (or `skills/<category>/<name>/`), which
  `hermes profile update` never touches — diff-first rsync them from the
  repo checkout when the catalog moves.
  Match each profile's existing layout when copying: flat `skills/<name>/` or
  nested `skills/<category>/<name>/`, whichever the profile already uses.
  Count presence against both layouts as well — a check that looks only at
  the flat path reads a profile that keeps one skill nested as a skill short.
- **Install-if-missing scopes profiles, never skills.** A profile whose
  `skills/` holds only bundled category dirs ships no catalog copies by
  design (the reviewer profile); a sync loop that copies every unshipped
  skill flat into every profile installs the whole catalog where none was
  meant to live. Target only skill dirs already present, and install a
  missing catalog skill only where that profile already carries catalog
  copies. Profiles are mostly store-served (`skills.external_dirs`):
  those copies follow the store path, never an rsync.
  Expect whole-tree drift, not just the landed PR's files (untouched
  skills lag too), so diff the whole catalog per profile and verify with
  `diff -rq <repo skill> <copy>` empty for every shipped skill.
- **A failed `--force` install leaves a half-provisioned profile shell**
  (empty `home/`, `memories/`, `cron/` next to distribution files) that
  blocks re-install and `update` alike with contradictory errors. Remove
  the shell dir, `hermes profile create <name>`, then `install --force`
  to record the source.
- **Consumer-catalog WIP vs the resync.** If `~/.hermes/skills` (or any
  git-based checkout) carries uncommitted work, `git stash push` before
  detaching to `origin/main`, `git stash pop` after, then classify per
  file: take `main`'s side when the stash side is exactly the mirror
  content a just-landed PR consolidated (main is then a superset), keep
  the stash side for unrelated sibling WIP that applied cleanly. Verify
  the superset claim instead of trusting it — grep the stash-only lines
  against the landed tree; a phrase that exists in neither is a sibling
  learning added after the consolidation copy and must be recovered in a
  follow-up PR. Classification detail:
  `sks-land` `references/shikanime.md` (skill-repo deploy step). Classify
  BEFORE landing, not after: once hand-resolved conflicts are in the
  candidate tree, diff the stash's added lines against it — a resolution
  that kept main's compressed sentence can drop a clause the draft
  carried, and a clause found after the merge costs a second PR.
  Read the WIP from a patch saved at first sight, never from the live
  tree after the wait: a sibling session may have overwritten it, and a
  classification that finds nothing then proves only that the text left
  the tree, not that it landed.
  The diff is wrap-sensitive: a miss whose 8-word windows all appear in
  the landed text is a rewrap, not a loss.
- **Profiles do not follow another session's landing.** A merged PR
  updates nothing under `~/.hermes/profiles/`: after one landing the
  mirror sat at the merge commit while `coder` and `designer` read 0 of
  15 skills identical. After every landing, diff the whole catalog per
  profile and resync from a pristine export.
- **Drive parity from a pristine export.** Export with
  `git archive <sha> skills profiles` into a scratch dir. Store-served
  profiles (`skills.external_dirs`) are outside the loop: their copies
  follow the store path, never an rsync. For the remaining profiles loop
  `diff -rq` over `skills/*/*` but only for skill dirs already present —
  a missing destination is not drift, and syncing it would install the
  catalog into a profile that ships no copies (reviewer). Apply each
  drifted dir with `rsync -a --delete`, then re-run the `diff -rq` loop.
  An empty re-check is the parity proof.
- **A profile-parity check aborts unless the exported file count equals
  the expected count.** `git archive` matched none of a script's glob
  pathspecs, the export held zero files, and every comparison read
  identical against an empty tree. Print `exported SKILL.md: N (want M)`
  and stop on any mismatch before comparing; `M` is the registry count
  (the non-empty `skills.json` entries — an entry can be an empty object;
  `verify-revision.py` counts the same way), never a number carried from
  an earlier pass.
- **`hermes skills update` over a git-mirror skills home** dies with
  `PermissionError` on a read-only bundled stock copy (`dr-xr-xr-x`,
  `software-development/python-debugpy`): the stock skill stays intact
  and the catalog is untouched. Verify catalog bodies by content and
  report the crash; never chmod the store copy.
