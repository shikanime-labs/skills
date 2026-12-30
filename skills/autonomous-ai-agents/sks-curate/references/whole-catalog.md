# Whole-Catalog Pass

End-to-end update of the catalog: curate each skill and profile (the
curation procedure in `SKILL.md`), ship the improvements through the dev
loop, and resync the landed skills to the local agents and to every A2A peer
of the cluster. This is the orchestration shell — shipping delegates to its
owning skills.

In a shikanime org the catalog repo and the default resync tap are
`shikanime-labs/skills`.

**Default scope: every skill and profile in the catalog.** Only narrow
when the user explicitly lists skills ("update sks-commit only"). "Update the
catalog / all skills / sync everything" all mean the full pass. Never silently
curate one skill when the user asked for all, and never silently expand to all
when the user named one.

## When to Use

- "Update / improve / resync the catalog" or "all skills" — the full pass.
- A named single skill or small subset runs the curation procedure in
  `SKILL.md` alone, not this pass.
- "Ship skill improvements and pull them into my local agents."
- "Run the skill maintenance loop after a batch of corrections."
- A fresh host or pod whose agent has no profiles or plugins yet: run step 5
  alone, against the landed `main`.

## Procedure

Track the pass in the execution ledger: one entry per in-scope skill or profile,
marked complete only when its delta is reported and the acceptance gate has
passed, and marked skipped with a reason when a skill is out of scope
(`sks-task`).

1. Scope. Decide the target set:
   - Full pass (default): enumerate the catalog from `README.md` (or the
     `skills/` tree) — every catalog `SKILL.md` and `profiles/<name>/`
     distribution, in every family.
   - Explicit subset: only when the user named several — a single skill is
     the curation procedure alone.
   Record the set. Do not skip skills silently; a skipped one is a reported
   reason, not an omission.

2. Audit every skill in scope. Run `scripts/catalog-audit.py` and
   record the defects it reports per skill; curation acts on that evidence.
   Check each defect against the open PRs before curating a fix
   (`gh pr list -R <org>/<repo> --state open`): when one already delivers it,
   credit that PR instead of opening a duplicate.

3. Curate per skill. Follow the curation procedure; apply improvement/compression/
   update to each audited defect, and refresh its `evals/evals.json`. Record
   the baseline and before/after delta for each. Do not ship un-curated edits;
   the curation pass is what keeps the catalog lean.

4. Ship through the dev workflow — Follow `sks-dev` for the
   branch/commit/PR/land path:
   - Isolate in a fresh worktree at `origin/main` (`sks-harness`
     `references/worktree.md`) so foreign WIP is never folded in.
   - Ship the pass through `sks-dev`. A full pass is one atomic PR
     carrying the whole curated set (one objective, reviewed in one sitting);
     split into stacked PRs only when the change set grows past a comfortable
     review size.
   - Run `sks-review` before requesting merge, then land per `sks-land`
     (or `sks-dev` landing rules). Verify the merge: read the PR's state
     back (`gh pr view <N> --json state,url` reads `MERGED`).

5. Resync to local agents — After the change lands on `main`, pull
   every updated skill into local agents so future sessions load the new body:

   - Use your harness's skill-manager update. Standard registry path:
     `npx skills@<version> add <org>/<skills-repo> -g` — pin the version
     (`npm view skills version`), never resolve an unpinned package.
     Harness-specific tap, manual copy, and profile installs (Hermes):
     `references/hermes-resync.md`.

   - Dispatch across profiles: enumerate the installed profiles
     (`hermes profile list`) and resync each one — `hermes profile update
     <name>` per profile, install-if-missing for catalog profiles not yet
     installed anywhere. A catalog profile nobody installed is a gap,
     never a silent skip. Mechanics: `references/hermes-resync.md`
     (Profiles).

   - Clear what the catalog dropped: an update never removes a skill, so a
     merged or renamed one stays installed and still triggers. Archive the
     installed skills that came from the catalog and are gone from `main`,
     leave hand-added ones, and replace the old name in cron jobs' skill
     lists.

   - Sync the plugins of the main agent and of every profile. Read
     `references/hermes-plugins.md` when the agent runs Hermes: it lists
     what each home needs and how to install it.

   - Update every other instance: when the agent has A2A peers and the user
     asked for this pass, dispatch the resync to each peer with `sks-swarm`.
     Read `references/hermes-cluster.md` for the task to send and how to check
     the replies. An agent that got the resync from a peer never dispatches it
     further.

   - Verify the resync per surface: list the installed skills and diff one
     against the repo (or read the stored file) to confirm the new body
     landed, and read back every profile's manifest
     (`hermes profile info <name>`) to confirm it refreshed. List the
     plugins of each home and confirm every enabled one is installed.

6. Manual user acceptance (deployment gate). A green merge plus a
   successful resync is a claim, not a verified outcome. After the resync
   lands in local agents, surface the deployed change for inspection — the
   stored body of each updated skill (a diff or file read) — and ask the user
   to validate it behaves as asked. Do NOT report the update complete on
   merge/resync alone; only the user can confirm the deployed behavior. If
   the user rejects, treat it as a reported defect and loop back to step 3
   (curate) or step 4 (re-ship), then re-deploy and re-request acceptance.
   Acceptance closes the pass. The consumer catalog keeps receiving new
   learning while the pass runs; WIP present at this gate rides a
   follow-up PR before the close, and WIP that appears after it is named
   in the report with an offer to ship it as a follow-up cycle — the user
   decides; never reopen a closed cycle on your own.

## Pitfalls

- **Harness-specific traps** (bundled vs hub-installed skills, profile-aware
  paths): `references/hermes-resync.md`.
- **Resync is only meaningful after landing.** Installing a branch's skill
  into local agents before the PR merges loads un-reviewed content. Land
  first, resync second.
- **Audit drives the pass, not taste.** Curate what the audit flags; leave
  healthy skills untouched so the full pass stays a small, reviewable diff
  rather than a rewrite of everything.

## Verification

Complete when every in-scope skill or profile is curated (delta reported
per skill), merged to `main` (the PR state reads `MERGED`), local agents
load the new bodies (installed-skill list + content check), every A2A peer has
a row in the cluster report, **and the user has
explicitly accepted the deployed change** (manual acceptance, step 6). Any
unmet step is a blocker — say `BLOCKED:` with evidence and recovery, never
silently skip. After a curation wave lands, run the board audit once
(`sks-project`): every merged card reads `Done`, stragglers get corrected.

`scripts/verify-revision.py` is the gate to run from the repository root
before the push. With no arguments it takes the paths that
`git diff --name-only` lists. It compiles the Python files, checks them
with ruff, checks the Markdown files with rumdl, parses the JSON files,
and compares `skills.json`, `package.json` and the directory tree. The
exit code is 1 when one gate fails.

Run `nix fmt` first, every cycle: the script only parses the evals JSON,
while CI's `treefmt` check enforces the formatter's shape — it escapes
`<` and `>` as `\u003c` and `\u003e` and re-indents arrays, so a raw
assertion insert passes the script and lands the PR red.
