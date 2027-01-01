# GitHub Release Commands

Read when gating on the green remote tip, reading a release back, fixing its
notes, or checking a backport; the body carries the order and the gates. Which
repositories have versions: `references/shikanime.md`.

## Gate: green main at the remote tip

```bash
gh pr list -R <org>/<repo> --state open        # none that belongs in the cut
gh api 'repos/<org>/<repo>/commits/main/check-runs?per_page=100' \
  --jq '.check_runs[] | "\(.name) \(.conclusion)"'   # success or skipped
```

Red or pending checks stop the cut — a gate doing its job, never `--admin`
past it.

## Read the release back

```bash
gh run list -R <org>/<repo> --workflow release.yaml --branch vX.Y.Z
gh release view vX.Y.Z -R <org>/<repo> --json isDraft,body \
  --jq '"\(.isDraft) \(.body | length)"'        # false, and more than 0
gh api repos/<org>/<repo>/releases/latest --jq .tag_name
```

A release that stays a draft means that its run failed: read the log of the run.

## Write the notes

Generate the list again, put your own text above it, and publish both:

```bash
gh api -X POST repos/<org>/<repo>/releases/generate-notes \
  -f tag_name=vX.Y.Z --jq .body > /tmp/generated.md
cat /tmp/intro.md /tmp/generated.md > /tmp/notes.md
gh release edit vX.Y.Z -R <org>/<repo> --notes-file /tmp/notes.md
```

GitHub finds the previous tag by itself, also for a patch of an older version.
Read its "Full Changelog" line: when it starts at the wrong tag, add
`-f previous_tag_name=<tag>`.

## Check and finish a backport

Start the checks on the branch of the pull request:

```bash
gh workflow run integration.yaml -R <org>/<repo> --ref fix/<name>-X.Y
gh run list -R <org>/<repo> --workflow integration.yaml \
  --branch fix/<name>-X.Y
```

After its release, mark the newest version as Latest again:

```bash
gh release edit v<newest> -R <org>/<repo> --latest
```
