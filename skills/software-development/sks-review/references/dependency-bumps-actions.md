# GitHub Actions Pin Bumps

Read from `references/dependency-bumps.md` when the diff moves a `uses:` pin.
Step numbers are the ones of that file.

**2f — GitHub Actions pin bumps, `uses: owner/repo@<sha> # vX`.** The lock is
the pin line itself; the trailing comment names the tag the sha is supposed to
be. Verify the new digest against that tag instead of trusting the comment:

```bash
# "identical" = digest is exactly the tag head
gh api "repos/<owner>/<repo>/compare/<tag>...<newsha>" --jq .status
gh api "repos/<owner>/<repo>/compare/<oldsha>...<newsha>" \
  --jq '.commits[] | .sha[0:8] + " " + (.commit.message | split("\n")[0])'
```

`identical` means a pure digest catch-up with no version jump; `behind` or
`diverged` means the pin moved off the tag line — name which release the digest
actually resolves to. Judge the intermediate commits against what the consuming
workflows actually use from the action, same rule as 2b
(`references/dependency-bumps-nix.md`): a fix on a code path the invocation
drives, e.g. an input the workflow passes via `with:`, is `learning` with the
passing job named as compatibility evidence, not blocking.

On a MAJOR jump, several tags crossed, the release notes' breaking surface is
the checklist — verify each breaking item against the actual invocation, not the
changelog prose: which `with:` inputs the workflow passes, the runner labels, a
node-runtime floor bump only bites self-hosted runners below it; hosted
`-latest` runners clear it, and whether any other workflow consumes the
artifact, grep the tree at head for `download-artifact` or the artifact name.
The major is safe to land when the invocation touches none of the breaking
surface — name the checked items in the verdict body so the verdict reads as
verified, not assumed. When the bump converts a floating tag ref, `@v4`, into a
full SHA pin, call that out as `praise` — supply-chain hardening beyond the
version jump. Cheaper equality check for "is the pin exactly the tag head": `gh
api "repos/<owner>/<repo>/git/ref/tags/<tag>" --jq .object.sha` — equal to the
pin proves it, a pin matching both the major tag and the patch tag resolves to
both. Caveat: for an ANNOTATED tag `.object.sha` is the tag object's sha, not
the commit's — the comparison reads as a mismatch even when the pin is
correct. Deref through the commits endpoint instead: `gh api
"repos/<owner>/<repo>/commits/<tag>" --jq .sha` follows lightweight AND
annotated tags to the commit sha — that is the value to compare against the
pin.

A pin bump that moves the ref to an OLDER sha than the base branch currently
carries — a backward move — bundled into an unrelated PR with no mention in
the body or commit subjects is a disclosure finding (`important`): nothing in
the change requires the older ref, auth and action refs most of all. Revert
the pin hunks or state in the body why the older pin is deliberate.

Sweep the repo for sibling pins of the same action at head before verdicting — a
partial bump silently leaves other workflows on the old rev:

```bash
gh api "repos/<org>/<repo>/git/trees/<head-sha>?recursive=1" \
  --jq '.tree | map(select(.path | endswith(".yaml") or endswith(".yml"))) | .[].path'
# then grep each candidate file at the head sha:
gh api "repos/<org>/<repo>/contents/<path>?ref=<head-sha>" \
  --jq .content | base64 -d | grep -n "<owner>/<action>" 
```

The trees+contents sweep is the remote pin audit when `git clone` fails on DNS
but `gh api` still routes. In the verdict body, name which green check actually
executes the changed action, the job that runs it, so a mostly-skipped check
matrix is not read as blanket endorsement.
