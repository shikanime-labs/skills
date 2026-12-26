---
name: sks-selfupdate
description: >-
  Use when the whole skills catalog needs the curate, land, and resync pass:
  audit every skill, curate the defects, ship one PR, resync local Hermes
  agents.
version: 0.7.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: both
    depends_on:
      - sks-curate
      - sks-delegate
      - sks-dev
      - sks-land
      - sks-project
      - sks-review
  hermes:
    tags:
      - skill-update
      - curation
      - resync
      - workflow
    related_skills:
      - sks-curate
      - sks-dev
      - sks-delegate
      - sks-commit
      - sks-pr
      - sks-land
      - sks-harness
      - sks-project
      - sks-review
platforms:
  - linux
  - macos
  - windows
---

# Skill Update

End-to-end update of the catalog: curate each skill and profile
(`sks-curate`), ship the improvements through the dev loop, and resync the
landed skills to local agents. This is the orchestration shell —
curation and shipping delegate to their owning skills.

Read `references/shikanime.md` when operating in a shikanime org
(the org's skills catalog repo); family list, commit trailer, and resync
tap live there.

**Default scope: every skill and profile in the catalog.** Only narrow
when the user explicitly lists skills ("update sks-commit only"). "Update the
catalog / all skills / sync everything" all mean the full pass. Never silently
curate one skill when the user asked for all, and never silently expand to all
when the user named one.

## When to Use

- "Update / improve / resync the catalog" or "all skills" — the full pass.
- A named single skill or small subset routes to `sks-curate`, not this
  skill.
- "Ship skill improvements and pull them into my local agents."
- "Run the skill maintenance loop after a batch of corrections."
- A fresh host or pod whose agent has no profiles or plugins yet: run step 5
  alone, against the landed `main`.

## Procedure

Track the pass in the execution ledger: one entry per in-scope skill or profile,
marked complete only when its delta is reported and the acceptance gate has
passed, and marked skipped with a reason when a skill is out of scope — the
ledger is the execution record; status prose only reports outcomes. Read
`sks-task` for the ledger toolset of the harness in use.

1. Scope. Decide the target set:
   - Full pass (default): enumerate the catalog from `README.md` (or the
     `skills/` tree) — every catalog `SKILL.md` and `profiles/<name>/`
     distribution (families per `references/shikanime.md`).
   - Explicit subset: only when the user named several — a single skill is
     `sks-curate`.
   Record the set. Do not skip skills silently; a skipped one is a reported
   reason, not an omission.

2. Audit every skill in scope. Run `sks-curate`'s audit per skill and
   record the defects it reports; curation acts on that evidence.

3. Curate per skill. Load `sks-curate`; apply improvement/compression/
   update to each audited defect, and refresh its `evals/evals.json`. Record
   the baseline and before/after delta for each. Do not ship un-curated edits;
   the curation pass is what keeps the catalog lean.

4. Ship through the dev workflow — Follow `sks-dev` for the
   branch/commit/PR/land path:
   - Isolate in a fresh worktree at `origin/main` (`sks-delegate`) so foreign
     WIP is never folded in.
   - Ship the pass through `sks-dev`. A full pass is one atomic PR
     carrying the whole curated set (one objective, reviewed in one sitting);
     split into stacked PRs only when the change set grows past a comfortable
     review size.
   - Run `sks-review` before requesting merge, then land per `sks-land`
     (or `sks-dev` landing rules). Verify the merge: read the PR's state
     back (the read lives in `references/github.md`).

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

   - Sync the plugins of the main agent and of every profile. Read
     `references/hermes-plugins.md` when the agent runs Hermes: it lists
     what each home needs and how to install it.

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
per skill), merged to `main` (the PR state reads `MERGED` — the read lives
in `references/github.md`), local agents
load the new bodies (installed-skill list + content check), **and the user has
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

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-curate` — the per-skill curation pass (step 3).
- `sks-dev` — the shipping loop (step 4).
- `sks-delegate`, `sks-commit`, `sks-pr`, `sks-land` — the pieces of
  step 4.
- `hermes-agent` — local agent configuration and skills management.
