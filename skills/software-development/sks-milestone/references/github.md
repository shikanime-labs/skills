# GitHub Milestone Commands

The GitHub mechanics behind the procedure in `SKILL.md`: read this when a
step routes you here — the body's load condition names
`references/github.md`; the `gh` commands, REST paths and field names live
only in this file.

## Address a milestone by title

`gh issue edit --milestone` and `gh pr edit --milestone` take the title
verbatim. Assignment (step 3) assigns via `gh pr edit --milestone` with the
TITLE (`26.11`), never the number — a warning: the number form
(`--milestone 12`) fails with "'12' not found"; the number is not an
identifier. On a PR the flag can report success and leave the field unset:
read it back, and if it is empty write the number with `gh api -X PATCH
repos/<org>/<repo>/issues/<N> -F milestone=<number>`. A bare date in
`due_on` 422s — send a full ISO timestamp with timezone.

## Discover the roster (step 1)

Discovers the roster live — never acting on the org reference's snapshot
alone. `gh repo list` filtered to non-archived repos, each probed for a
root `flake.nix` via `repos/<org>/<repo>/contents/flake.nix`. The roster
test (which repos a plane covers) is an org fact; `references/shikanime.md`
ships the nixpkgs plane's probe and its target orgs.

```bash
# ORGS — the target orgs (org fact)
for org in $ORGS; do
  gh repo list "$org" --limit 200 --json name,isArchived \
    --jq '.[] | select(.isArch | not) | .name' \
    | while read -r r; do
        gh api "repos/$org/$r/contents/flake.nix" --jq .name >/dev/null 2>&1 \
          && echo "$org/$r"
      done
done
```

## Provision the milestone (step 2)

Idempotent per repo — create only when the title is absent.

```bash
gh api repos/<org>/<repo>/milestones --input payload.json
# payload.json: {"title": "<title>", "state": "open",
#                "description": "<release> (<code name>)",
#                "due_on": "<ISO UTC ship date>"}   # midday UTC — midnight
#                anchors a day early in western timezones (date-only storage)
gh api repos/<org>/<repo>/milestones --jq '.[].title'   # read back
```

## Audit (step 4)

```bash
gh api repos/<org>/<repo>/milestones \
  --jq '.[] | "\(.title) open=\(.open_issues) closed=\(.closed_issues)"'
```

## Rename a milestone (Backfill rename)

A PATCH, never delete-and-recreate — the number is stable, items and audit
history follow the title.

```bash
gh api repos/<org>/<repo>/milestones/<number> -X PATCH \
  -F title="<conforming title>"        # -F: no expansion; the title is literal
gh api repos/<org>/<repo>/milestones  --jq '.[].title'   # read back
```

## Read-back and conformance audit (Verification)

```bash
gh api repos/<org>/<repo>/milestones --jq '.[].title'   # plane present
gh api repos/<org>/<repo>/issues/<N> --jq .milestone.title   # assignment landed
```

Conformance audit — every title across the target orgs against the Title
convention table (`$ORGS` from the org reference):

```bash
for org in $ORGS; do
  for r in $(gh repo list "$org" --limit 300 --json name,isArchived \
      --jq '.[] | select(.isArch | not) | .name'); do
    gh api "repos/$org/$r/milestones?state=all" \
      --jq '.[] | .title
      | select(test("^[a-z]|^Release") and (test("^v[0-9]") | not))' \
      | sed "s|^|$org/$r: |"
  done
done
```

An empty audit output means every title conforms.
