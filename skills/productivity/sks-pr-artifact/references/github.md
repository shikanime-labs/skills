# PR Artifact Commands

Command surface for `gh pr-artifact` v0.5.1. Read this file before running a
command. Pull request artifacts are Markdown and embedded HTML documents in
public preview, with access granted per user. They are not Actions artifacts,
conversation comments or the pull request description.

Sources: [README][readme] and [agent reference][agent-reference].
The pinned source revision is `623c37e4d4a92a4e2bd37e3d10e8a5eb5d53bbfc`.

## Contents

- [Targets and setup](#targets-and-setup)
- [Publish](#publish)
- [Edit and restore](#edit-and-restore)
- [List](#list)
- [View](#view)
- [Delete](#delete)
- [JSON fields](#json-fields)
- [Write results and exit codes](#write-results-and-exit-codes)
- [Attachments](#attachments)
- [Verification](#verification)
- [Sources](#sources)

## Targets and setup

```sh
gh extension list
gh pr-artifact --help
gh auth status --hostname github.com
gh extension install github/gh-pr-artifact
gh extension upgrade github/gh-pr-artifact
```

The first two commands are the extension-presence gate. Authentication must
match the target host. Install or upgrade only with authorization. On an
image-managed host, a read-only store makes installation a provisioning task
instead.

A target is a positive PR number or a PR URL. With a number, pass
`-R OWNER/REPO` or `--repo OWNER/REPO`, including an optional host as
`--repo HOST/OWNER/REPO`. Without a checkout, use the explicit repository or a
URL. `GH_REPO` and the current checkout are fallbacks. A PR URL selects its own
host and repository and overrides the repository flag. An artifact URL has this
form:

```text
https://github.com/OWNER/REPO/pull/123/artifacts/7
```

Artifact URLs must name one PR, and repeated artifacts are refused. A number
selects any artifact on that PR. `edit` and `delete` also accept the name of the
authenticated user's own artifact; an ASCII-digit-only value is always a
number. `view` accepts artifact numbers only.

If `list` or `publish` returns an access or preview error, stop and report:

```text
BLOCKED: PR-artifact preview access for <login> — <exact error> —
<who must enable it>
```

Do not self-enroll, request another grant, or work around the error.

## Publish

```sh
gh pr-artifact publish 123 -R OWNER/REPO report.md
gh pr-artifact publish 123 -R OWNER/REPO 'plan.md#Implementation plan'
gh pr-artifact publish 123 -R OWNER/REPO coverage.html
gh pr-artifact publish 123 -R OWNER/REPO \
  --name test-results --body 'All tests passed.'
cat report.md | gh pr-artifact publish 123 -R OWNER/REPO \
  --name test-results --body-file -
```

`publish` creates one artifact per source, or saves a new version of the
authenticated user's artifact with the same name. Other users' same-name
artifacts are untouched. Each artifact is saved in one atomic request.
Installation tokens such as `GITHUB_TOKEN` are supported.

Flags:

- `--body`, `-b`: complete content for one document. It cannot be blank or
  invalid UTF-8 text.
- `--body-file`, `-F`: read complete content from a path, or from standard
  input when the path is `-`. It cannot be combined with `--body` or positional
  files.
- `--name`: override the name for one artifact. It requires one source and
  cannot be combined with `#<name>` on that source.
- `--type generic`, `--type embedded_html`: set every document's type.
  Otherwise `.html` and `.htm` files select `embedded_html`, and other files
  select `generic`.
- `--commit OID`: associate every new version with a full 40- or 64-character
  lowercase hexadecimal commit. The default is the PR head. An explicitly empty
  value publishes an unassociated version.
- `--attach FILE[#ALT]`: repeat for image or video files. The delimiter is
  optional and quoting is needed when alt text contains spaces. An existing
  path wins over the delimiter because `#` can be part of a filename.

Positional files can be repeated. Do not combine them with `--body` or
`--body-file`. Standard input is read only by `--body-file -`. Inline bodies and
standard input require `--name`. A source named `-` is refused as a positional
file.

Names must start and end with a letter or number. They may contain Unicode
letters and numbers, combining marks, spaces, periods, hyphens and underscores.
The API removes unsupported characters from names derived from filenames. Avoid
ASCII-digit-only names because `edit` and `delete` interpret them as numbers.
Content must be nonblank UTF-8 text. Binary content is refused. An artifact
keeps its type, so publishing a different type under an existing name fails.
There is no rename operation and no dry-run mode.

## Edit and restore

```sh
gh pr-artifact edit 123 7 -R OWNER/REPO --body-file report.md
gh pr-artifact edit 123 report.md -R OWNER/REPO --body-file report.md
gh pr-artifact edit 123 7 -R OWNER/REPO --attach screenshot.png
gh pr-artifact edit 123 7 -R OWNER/REPO \
  --commit 6dcb09b5b57875f334f61aebed695e2e4193db5e
gh pr-artifact edit https://github.com/OWNER/REPO/pull/123/artifacts/7 \
  --restore-version 2
```

Flags:

- `--body`, `-b`, and `--body-file`, `-F`: replace the complete body. The two
  flags are mutually exclusive. An empty `--body` is refused.
- `--attach FILE[#ALT]`: append attachments to the current Markdown body, or to
  a replacement body when one is supplied. With only `--attach`, the current
  body is retained and the files are appended.
- `--commit OID`: associate the new version with another full commit. The
  current association is kept otherwise. An empty value is refused because the
  API cannot remove an association.
- `--restore-version N`: save an earlier version's body and commit association
  as a new version. It cannot be combined with `--body`, `--body-file`,
  `--attach` or `--commit`, and `N` must be at least 1.

At least one edit flag is required. The name and type never change, and there
is no `--name` flag. By number, any artifact on the PR can be edited. By name,
only the authenticated user's artifact can be edited, and an ambiguous name is
refused. `--attach` and `--restore-version` need a number lookup and credentials
that support `GET /user`. Installation tokens work for direct body or commit
edits without that lookup.

Restoring a version that already matches saves nothing and reports `skipped`.
A restored version normally reports `restored`. To undo an unintended update,
choose the earlier version after inspecting `view` history.

## List

```sh
gh pr-artifact list 123 -R OWNER/REPO
gh pr-artifact list 123 -R OWNER/REPO --commit all --limit 10
gh pr-artifact list 123 -R OWNER/REPO --type embedded_html
gh pr-artifact list 123 -R OWNER/REPO --json number,name --jq '.[].name'
```

`list`, with alias `ls`, follows pagination automatically. Flags:

- `--commit current`: select versions for the current PR head and unassociated
  fallbacks. This is the default.
- `--commit all`: select each artifact's newest retained version regardless of
  commit.
- `--commit OID`: select versions for a full commit and its fallbacks.
- `--type generic`, `--type embedded_html`: filter client-side by type. The API
  does not filter by type.
- `--limit N`, `-L N`: cap the number returned. `N` must be at least 1; zero is
  refused when the flag is present.
- `--json fields`, `--jq expression`, `--template template`: export or format
  the result.

Terminal output has a count and target summary, then `NUMBER`, `NAME`, `TYPE`,
`COMMIT` and `UPDATED` columns. Commits are abbreviated and times are relative.
Piped output is headerless tab-separated rows with number, name, type, full
commit OID and RFC 3339 update timestamp. Missing values leave empty fields and
bodies are not printed. An empty list exits zero. Piped output has no rows, and
a terminal reports `no artifacts found on OWNER/REPO#123` or a type-filtered
message on stderr. A failed request is an error, not an empty list.

## View

```sh
gh pr-artifact view 123 7 -R OWNER/REPO
gh pr-artifact view 123 7 -R OWNER/REPO --version 2
gh pr-artifact view https://github.com/OWNER/REPO/pull/123/artifacts/7 --web
gh pr-artifact view 123 7 -R OWNER/REPO --json body --jq .body
gh pr-artifact view 123 7 -R OWNER/REPO \
  --json versions --jq '.versions | map(.version)'
```

Flags:

- `--version N`, with no short alias: show an earlier version. `N` must be at
  least 1.
- `--web`, `-w`: open the artifact page in a browser. Do not use it in a
  non-interactive session.
- `--json fields`, `--jq expression`, `--template template`: export or format
  one artifact object.

`--version`, `--json` and `--web` are mutually exclusive. The last command's
`--jq` example prints `[2,1]` after one republish, because history is newest
first. Raw `--json versions` output is an object whose `versions` field is an
array of version objects, not a bare number array.

Terminal output renders Markdown and shows embedded HTML as source, followed
by edit history and the artifact URL. Piped output prints fixed `name`,
`number`, `version`, `type`, `commit`, `creator`, `created`, `updated-by`,
`updated` and `url` lines, then `--` and the raw body. Null values print as
empty fields. A requested earlier version replaces the displayed content and
metadata for that version.

## Delete

```sh
gh pr-artifact delete 123 7 8 -R OWNER/REPO --yes
gh pr-artifact delete 123 test-results -R OWNER/REPO --yes
gh pr-artifact delete https://github.com/OWNER/REPO/pull/123/artifacts/7 --yes
```

`delete` accepts one or more numbers, own-artifact names or artifact URLs. A
number can select anyone's artifact, so confirm the number first. Names select
only the authenticated user's artifact and ambiguous names are refused.
Deletion is permanent and cannot be restored.

The only command-specific flag is `--yes`, which skips confirmation. Interactive
use requires confirmation. Noninteractive use, including disabled prompting,
requires `--yes`; without it the command exits 1 and writes:

```text
--yes required when not running interactively
```

Declining an interactive prompt exits 2. Successful piped deletion is silent.
Terminal confirmations and failures go to stderr. Piped failures use
`<number-or-name>: <reason>`. After a successful deletion, `list --json` returns
`[]` with exit zero.

## JSON fields

`list` emits an array. `view` emits one object. Both support `--json`, `--jq`
and `--template`. Available fields are:

- `body`: complete artifact body.
- `commitOid`: associated commit, or null when unassociated.
- `createdAt`: artifact creation timestamp, or null.
- `creator`: creator object with `id` and `login`, or null.
- `id`: global API artifact ID.
- `name`: artifact name.
- `number`: PR-scoped artifact number.
- `type`: `generic` or `embedded_html`.
- `updatedAt`: last update timestamp, or null.
- `updatedByActor`: latest editor object with `id` and `login`, or null.
- `url`: constructed artifact page URL.

`view` adds `versions`, newest first, including the current version. Each
version object has `version`, `name`, `body`, `commitOid`, `actor` and
`createdAt`. The actor has `id` and `login`, or is null. Select an earlier
version's body from this history rather than combining `--version` with
`--json`.

## Write results and exit codes

When piped, `publish` and `edit` emit five tab-separated fields on stdout:

```text
status  artifact-number  name  source  reason
```

The actual separator is a tab. `source` is the file path as typed without
`#<name>`, `-` for standard input, or empty for `--body`. Every field is
present, including empty ones. Terminal output instead uses icon and message
lines on stdout or stderr.

Statuses and exits:

- `created`, `updated` and `restored`: saved successfully, exit zero when no
  other result failed.
- `skipped`: nothing was saved, exit zero. A terminal restore may explain the
  skip on stderr.
- `failed`: the save or delete failed, exit 1. Piped publish and edit failures
  use stdout; delete failures use stderr.
- A saved artifact with an attachment failure keeps `created`, `updated` or
  `restored`, has a nonempty `reason`, and exits 1. This is partial success.

Usage and validation errors go to stderr, with usage after flag errors, and
exit 1. API and authentication failures also exit 1. No-results list exits 0,
user cancellation exits 2, and a closed pager pipe exits 0. The global exit
codes are therefore 0 for success and no results, 1 for errors, and 2 for
cancellation.

## Attachments

Attachments support only `generic` Markdown. Reference local files from the
body and pass each referenced file with `--attach`. Relative destinations are
resolved against the `--body-file` directory first, then the current directory.
The extension rewrites matching destinations to uploaded GitHub attachment
URLs. An unreferenced attached file is appended. With multiple documents, each
attachment must be referenced by at least one document, and shared files upload
only once.

Repeat `--attach` for at most 50 files. Files must be nonempty, unique regular
files. Images may be PNG, JPG, JPEG, GIF, WebP or SVG and may be at most 10 MiB.
Videos may be MP4, MOV or WebM and may be at most 100 MiB, with a possible lower
plan limit. Videos are appended as player URLs and cannot have alt text.
Uploads require write access to the target repository. On github.com Actions,
the extension uses the PR-artifact grant flow automatically; the token needs
`contents: write` and `pull-requests: write`, plus the upload feature flag.
GitHub Enterprise Server uploads are unsupported.

Uploads cannot be undone. If some files fail, a document can still be saved with
the remaining files and a nonzero partial-success result. If none uploaded, the
document is not saved. Uploaded files can be orphaned after a failed save.
Inspect `list` and `view`, and never blind-retry an upload.

## Verification

After every write, inspect the result record and read back with `list` and
`view`. For version checks, use `--json versions` and select version numbers
with `--jq`. For cleanup, delete the approved throwaway artifact with `--yes`
and verify that `list --json` returns `[]`. Never treat a failed listing as an
empty list or a failed save as a successful publication.

## Sources

- [Upstream README at v0.5.1][readme]
- [Upstream agent reference at v0.5.1][agent-reference]
- Upstream source revision `623c37e4d4a92a4e2bd37e3d10e8a5eb5d53bbfc`.

[readme]: https://raw.githubusercontent.com/github/gh-pr-artifact/v0.5.1/README.md
[agent-reference]: https://raw.githubusercontent.com/github/gh-pr-artifact/v0.5.1/skills/gh-pr-artifact/SKILL.md
