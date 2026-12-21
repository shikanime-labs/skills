# GitHub Release Commands

Read when gating on the green remote tip, publishing the release or the
RC, and reading the release back; the body carries the order and the
gates. Release repo and previous cuts: `references/shikanime.md`.

## Gate: green main at the remote tip

```bash
gh pr list -R <org>/skills --state open --json number -q 'length' \
  # 0 or accounted for
gh api repos/<org>/skills/commits/main/check-runs \
  --jq '.check_runs[] | "\(.name) \(.conclusion)"' # all success
```

Red or pending checks stop the cut — a gate doing its job, never `--admin`
past it.

## Publish the release with notes from the range

Notes are mandatory — the body publishes the notes via `--notes-file`
with a mandatory body-length readback gate:

```bash
gh release create vX.Y.Z -R <org>/skills \
  --target main --verify-tag \
  --title "vX.Y.Z" --notes-file /tmp/notes.md
gh release view vX.Y.Z -R <org>/skills --json body -q '.body | length'   # > 0
```

## Publish an RC pre-release

Main ahead of the last tag but validation unproven — the RC uses the tag
shape `vX.Y.Z-rc.N`:

```bash
git tag -s vX.Y.Z-rc.N -m "Release vX.Y.Z-rc.N"
git push origin vX.Y.Z-rc.N
gh release create vX.Y.Z-rc.N -R <org>/skills \
  --target main --verify-tag --prerelease \
  --title "vX.Y.Z-rc.N" --notes-file /tmp/notes.md
```

`--prerelease` is not optional: without it the RC hijacks Latest — the
body warns that an RC without `--prerelease` becomes Latest and every
`skills.sh`/installer consumer pins it.

## Read the release back

```bash
gh release view vX.Y.Z -R <org>/skills \
  --json isLatest,body -q '"\(.isLatest) \(.body | length)"'
```
