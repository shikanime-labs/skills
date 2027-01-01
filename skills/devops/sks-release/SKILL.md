---
name: sks-release
description: >-
  Use when cutting a release or backporting a fix to an older version, in any
  repository with version tags: green main, signed tag, published notes, support
  branch made only when needed.
version: 0.3.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on:
      - sks-commit
      - sks-edit
      - sks-land
      - sks-milestone
  hermes:
    tags:
      - github
      - release
      - tags
    related_skills:
      - sks-dev
      - sks-commit
      - sks-land
      - sks-milestone
      - sks-harness
      - sks-edit
platforms:
  - linux
  - macos
  - windows
---

# Release Cut

Cut a release of a repository that has version tags, or bring a fix to an older
version. A tag starts the release workflow, which builds what the merge queue
did not build, and publishes a GitHub release with its notes. Those releases are
the changelog: do not add a `CHANGELOG.md`.

Org facts — which repositories have versions, who takes them, what differs per
repository — live in `references/shikanime.md`; read it when operating in the
shikanime org.

## When to Use

- "Cut a release" / "ship v2.1.0" — main is ahead of the last tag and green.
- "Backport this fix to v10" — someone cannot move to the newest version.
- A milestone just shipped (`sks-milestone`) and the release plane follows it.
- Not for a repository without version tags: there, `main` is the release. Do
  not give it a first version without an explicit user call.
- Not for milestone provisioning or item assignment — that is `sks-milestone`.

## Procedure

Track the cut in the execution ledger: one entry per procedure step, marked
complete only when the step's verification has run and read back (the green
gate, the tag signature, the notes readback), and marked skipped with a
reason when a step does not apply (`sks-task`).

### 1. Gate: green main at the remote tip

```bash
git fetch origin --tags
```

Then read the remote tip: every check on `main` concluded success, and no open
PR that the user wants in this release — the two reads live in
`references/github.md`. Red or pending checks stop the cut — a gate doing
its job, never an admin bypass past it.

### 2. Pick the version from the tag range

```bash
git tag -l 'v*' | sort -V | tail -1                  # previous cut
git log --oneline <prev>..refs/remotes/origin/main   # what goes out
```

- **Patch** (`v2.0.1`): only fixes.
- **Minor** (`v2.1.0`): something new, and nobody has to change anything.
- **Major** (`v3.0.0`): someone who takes it must change something, such as a
  removed or renamed input. Never without an explicit user call.

Name the version and the range to the user, and wait for a yes: a pushed tag
cannot be taken back once its release is published.

### 3. Bump the version files, when the repository has them

Most repositories carry the version in the tag alone: skip this step. Where
files carry it (`references/shikanime.md`), bump them all to the new version and
land that via the normal loop (`sks-commit` → PR → `sks-land`). The tag must
point at a main whose files already read the new version.

### 4. Tag signed, push via git from the main checkout

```bash
cd <main checkout> && git switch main && git pull --ff-only
git tag -s vX.Y.Z -m "Release vX.Y.Z"
git push origin vX.Y.Z
```

The tag rule accepts `vX.Y.Z` only, so there are no `-rc.N` tags. To try a change
before its release, point the one who uses it at the commit.

### 5. Read the release back

The release workflow publishes it, with the titles of the merged pull requests
since the previous tag as notes. Wait for the run, then read the length of the
notes (`references/github.md`): greater than 0 is the gate.

- **Empty notes:** the repository still pins a release action that writes none.
  Generate them with the command in `references/github.md`.
- **A minor or major version:** put a short text above the generated list. It
  says what is new, and for a major version what the reader must change. Notes
  can still be edited after the release is published; its tag and files cannot.

Write that text to a file, never as free inline text, and never wrap it: prose
rules in `sks-edit` `references/github-text.md`. Keep the generated list:

```markdown
<one paragraph: what this release is about>

### What you must change

- <old> is now <new> (#PR)

<the generated list>
```

Drop the section when nothing has to change.

### 6. Raise it where it is used

A release reaches nobody until the repositories that use it raise their version.
Renovate does that where it runs. Elsewhere open the pull request, or tell the
user which ones are left.

### 7. Milestone close-off

When the release closes a milestone, sweep and close it via `sks-milestone` —
this skill never restates its provisioning plane.

## Backport a fix

A support branch `release-X.Y` exists only once a fix needs it. Do not make one
in advance: the tag keeps the old code, so nothing is lost by waiting.

1. Ask first whether the one who needs the fix can move to the newest version.
   Backport only when not, and say who needs it.

2. Land the fix on `main` before anything else, or the next version loses it.

3. Make the branch from the newest tag of that minor version, unless it exists:

   ```bash
   git fetch origin --tags
   git push origin 'vX.Y.Z^{commit}:refs/heads/release-X.Y'
   ```

4. Cherry-pick onto a branch of its own:

   ```bash
   git fetch origin release-X.Y
   git switch -c fix/<name>-X.Y origin/release-X.Y
   git cherry-pick -x <commit on main>
   ```

5. Open a pull request into `release-X.Y`, start its checks by hand
   (`references/github.md`), and land it once they are green and the user says
   yes. Take fixes only, never a feature.

6. Tag the next patch version on `release-X.Y` with step 4 of the procedure, run
   from that branch instead of `main`, then do step 5.

7. Give "Latest" back to the newest version: `references/github.md`.

8. Delete the branch, with the user's yes, once nobody uses that version. Its
   tags stay.

## Pitfalls

- **Empty notes look like success.** The workflow is green either way. The
  readback in step 5 is the gate.
- **Tag before the version bump lands.** The release then advertises the
  previous version in its own files. Order is bump → land → tag.
- **A backport becomes "Latest".** GitHub gives that mark to the release that is
  published last, not to the highest version.
- **Nothing checks a backport by itself.** Pull request checks start for `main`
  only, and no rule protects `release-*`. Green means that you started them.
- **The name has a dot:** `release-1.2`. With a dash, the release workflow does
  not run.
- **Never move a pushed tag.** Cut the next patch version instead.
- **Notes from a stale fetch** miss the last landed commits — the
  `git fetch origin` in step 1 is what makes the range honest.

## Verification

```bash
git tag -v vX.Y.Z                          # signature verifies
```

Read the release back with the command in `references/github.md`.

Done when: the tag verifies signed, the release is published with notes, the
newest version is Latest, and any version file reads the released version.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first.
- `sks-milestone` — the release plane this cut closes out.
- `sks-land` — landing the version-bump commit.
- `sks-edit` `references/github-text.md` — notes prose and tooling discipline.
- `sks-commit` — the bump commit's envelope.
