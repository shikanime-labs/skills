# Image Bump Review

Image-pin bump PRs have trivial diffs, one or two lines, and all the real risk
in external claims: the digest, the arch coverage, the release run, the cited
fix. Review the claims, not the YAML. Load alongside `references/pr.md`; its
flag test, severity labels, and posting rules govern — this topic adds the
verification procedure. Renovate PRs carry their own claim in the body, old-
digest → new-digest table, — the tag→digest header check in step 1 is what
validates it.

## Procedure

**1 — Digest exists and matches the tag.** Query the registry anonymously:

```bash
# ghcr pull token: the service=ghcr.io param is REQUIRED (omitting it
# returns an empty token), awk field-split, and assert non-empty — grep|cut
# chains silently yield an empty token when quoting drifts, and the failure
# surfaces only as a bare 403 downstream.
URL="https://ghcr.io/token?service=ghcr.io"
URL="${URL}&scope=repository:<org>/<repo>:pull"
TOK=$(curl -s "$URL" | awk -F'"' '{print $4}')
test -n "$TOK" || { echo "empty ghcr token"; exit 1; }

ACC1=application/vnd.oci.image.index.v1+json
ACC2=application/vnd.docker.distribution.manifest.list.v2+json

# tag -> digest: header must equal the pinned digest
curl -sI -H "Authorization: Bearer $TOK" \
  -H "Accept: $ACC1,$ACC2" \
  "https://ghcr.io/v2/<org>/<repo>/manifests/<tag>" | grep -i docker-content-digest

# digest -> arch list: every arch the fleet schedules must be present
curl -s -H "Authorization: Bearer $TOK" \
  -H "Accept: $ACC1,$ACC2" \
  "https://ghcr.io/v2/<org>/<repo>/manifests/sha256:<digest>" \
  | grep -oE '"architecture"[[:space:]]*:[[:space:]]*"[a-z0-9]+"'
```

GHCR returns pretty-printed JSON, space after each colon, — a regex written
without whitespace tolerance matches nothing and the arch check silently passes
empty, which reads as "arches missing" or worse as a false pass.

Mirror/alias registries: an image pinned to an alias host, e.g. `lscr.io` for
linuxserver, is usually a front for a real registry — read the `www-
authenticate` realm from `curl -sI https://<mirror>/v2/`; it names the upstream
host and token endpoint, lscr.io → ghcr.io, and the repository path carries over
unchanged.

When anonymous GET on the manifest comes back DENIED/403 even with a valid
token, HEAD tag→digest succeeds but GET is refused, fall back to `docker
manifest inspect <image>:<tag>` — it resolves the multi-arch index and `grep -oE
'"architecture"[[:space:]]*:[[:space:]]*"[a-z0-9]+"'` yields the arch list.

Docker Hub images use the same flow with a different token endpoint. The
repository path is exactly the image path from the manifest — namespaced images
like `vaultwarden/server` live under `vaultwarden/`, NOT `library/`; only bare
single-name images get the `library/` prefix. Token from
`https://auth.docker.io/token?service=registry.docker.io&scope=repository:<img-
path>:pull`, the `repository:` prefix in the scope is mandatory or every call
401s, then HEAD `https://registry-1.docker.io/v2/<img-path>/manifests/<tag>` and
compare `docker-content-digest` to the pinned digest. Save the token response to
a scratch file with `-o tok.json` and `cut -d'"' -f4 tok.json` — piped `curl |
grep | cut` chains have silently produced an empty token whose failure surfaces
only as bare 401s that look like a registry problem.

Also HEAD the OLD digest: HTTP 200 means the previous pin is still pullable,
i.e. a clean rollback path — worth one call and one line in the verdict body.

**2 — Release claim.** The body cites a release/commit/run — verify each: `gh
api repos/<org>/<repo>/releases/tags/<tag> --jq
'[.published_at,.draft,.prerelease]'` for tagged releases, also spot-check the
cited upstream issues are closed, `gh api repos/<org>/<repo>/commits/<sha>`, `gh
run view <run-id> -R <org>/<repo> --json conclusion,headSha`, and the cited
upstream issue is merged with the claimed fix. Commit-sha "releases" often have
no git tag — check the commit before declaring the tag missing. Release tags may
or may not carry the `v` prefix — a 404 on `releases/tags/v<x>` means retry bare
`<x>`, or vice versa, before declaring the release missing.

If the release notes announce stricter config validation, invalid env values now
stop startup, grep the workload manifest's env sources — `env` list and any
`envFrom` secretRef — for the affected keys. Env behind sops encryption can't be
inspected; surface it as a post-merge rollout-watch note in the review body, not
a finding.

**3 — All references bumped.** `gh search code "<image path>" -R <org>/<repo>` —
every deploy-path reference must move to the same pin together. Prose mentions,
README `:latest`, are not deploy paths; do not block on them. Search the bare
image keyword — qualified strings like `newName: postgres` often return nothing.
In kustomized repos, several apps can share the kustomization image `name:`
while pinning different upstreams, so read each candidate `kustomization.yaml`,
`gh api repos/<org>/<repo>/contents/<path> --jq .content | base64 -d`, and only
count refs whose `newName:` matches the bumped upstream.

**4 — Stateful data compatibility.** If the image is a database engine,
postgres, mysql, etc., a MAJOR tag bump against existing data crashloops the
workload: engines refuse a data directory initialized by a foreign major by
design. Fetch the workload manifest, `gh api
"repos/<org>/<repo>/contents/<sts>.yaml?ref=<head-sha>"`, and check
`persistentVolumeClaimRetentionPolicy` — `Retain` means the old-major data
survives the bump and the new binary dies at boot, `FATAL: database files are
incompatible with server`. A major is only mergeable alongside a dump/restore
migration plan named in the review; otherwise the right fix is a renovate major-
pin `packageRules` entry. Flag `blocking` and cite the workload's own issue
history — the same engine usually has crashlooped this exact class elsewhere in
the fleet. Before claiming no renovate guard exists, probe EVERY config
location, `renovate.json`/`renovate.json5` at root AND
`.github/renovate.json`/`.github/renovate.json5`, — config location varies per
repo and a 404 on one path proves nothing; also check whether a prior guard-
adding PR was closed unmerged, `gh pr list --state all --search <image>`, —
closed-without-merge means no guard shipped.

**5 — Convention continuity.** Fetch the previous merged bump's diff, `curl -sL
https://github.com/<org>/<repo>/pull/<prev>.diff`, — the new bump should match
its shape, same files, same pin format. A failing status check on the new PR is
pre-existing noise, not blocking, if the same check failed on the previous
merged bump — confirm with `gh pr checks <prev-merged-bump>`, e.g.
`renovate/artifacts` "Artifact file update failure" on repos with no lockfile
artifacts to update, and note it in the review body rather than flagging it.
Renovate posts `renovate/artifacts` as a commit *status*, not a check run — the
check-runs API silently omits it; read `gh api
repos/<org>/<repo>/commits/<sha>/status` or `gh pr checks`.

**6 — Verdict.** All claims verified → APPROVE with the verification list in the
body; any claim unverifiable → COMMENT naming what failed. Nothing to flag
inline → say `No findings.` — never invent one.

## Pitfalls

- When fetching a file at the PR head sha via the contents API, put `?ref=<sha>`
  in the URL path — passing it as `-f ref=<sha>` form data 404s on the same
  path, which reads as "file missing at head" when it exists.
- In unattended webhook sessions `python3 -c` inline scripts are blocked by the
  approval filter — parse JSON with `awk -F'"' '{print $N}'` field splits; after
  any shell extraction echo `${#VAR}` and fail loudly on zero length rather than
  feeding an empty string into the next call.
- `gh auth status` says "not logged in" but a token exists in
  `${HERMES_HOME:-$HOME/.hermes}/.env` — source it and `export
  GH_TOKEN=$GITHUB_TOKEN`; confirm identity with `gh api user --jq .login`
  before assuming auth is missing.
- `gh search code --json` has no `code` field — valid fields include `path`,
  `textMatches`, `url`; one unknown field errors the whole query.
- `gh search code` rate-limits, 403, fast when several queries fire in one
  session — when a clone exists under `~/Source/Repos/<domain>/<org>/<repo>`,
  `git fetch` and grep there instead of retrying the search API.
- A tag-prefix that differs from the release name is normal for settled `latest`
  indexes — verify tag→digest equality via the registry header, don't flag the
  mismatch.
