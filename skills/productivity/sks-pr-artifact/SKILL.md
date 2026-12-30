---
name: sks-pr-artifact
description: >-
  Use when a Markdown or HTML report, plan, test result or visual comparison
  should be attached to a pull request as a PR artifact: publish, edit, view,
  list or delete it through `gh pr-artifact`.
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on: []
  hermes:
    tags:
      - pr-artifact
      - github
      - reports
      - attachments
    related_skills:
      - sks-pr
      - sks-review
      - sks-comment
      - sks-doc
      - sks-tldr
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# PR Artifacts

Publish, edit, inspect and remove documents attached to a pull request. A PR
artifact is shared work evidence, not a workflow output, a conversation comment
or an edit to the pull request description.

## When to Use

- A Markdown or HTML report, plan, test result, visual comparison or recording
  should be attached to a pull request and kept under a stable name.
- An existing PR artifact needs a new version, an earlier version restored, a
  commit association changed, or a listing inspected.
- A throwaway verification artifact must be published, read back and removed.

Not for: a short note belongs in `sks-comment`, a reusable snippet belongs in
`sks-doc`, and an Actions workflow artifact belongs in `gh run download`.

## Procedure

1. Route the request. Read `references/github.md` before running any
   `gh pr-artifact` command. Keep the command surface and output contracts in
   that reference rather than improvising flags.

2. Pass the extension and authentication gates. The extension must appear in
   `gh extension list`, and `gh pr-artifact --help` must answer. Authentication
   must cover the target host. A missing extension is a provisioning blocker,
   not permission to install into a read-only image.

3. Resolve the target explicitly. With a PR number, pass `-R OWNER/REPO` or use
   a PR URL so a missing checkout cannot select the wrong repository. List
   existing artifacts before writing to learn names, types, numbers and
   creators.

4. Check preview access. PR artifacts are a public preview granted per user. If
   `list` or `publish` reports an access or preview error, stop with the
   `BLOCKED` template in `references/github.md`. Never self-enroll or work
   around the grant.

5. Prepare and approve every write. Inspect the exact body and all attachments
   for secrets and unintended content. Show the target PR, artifact name, exact
   body and attachment list, and obtain approval for that target before
   `publish`, `edit` or `delete`. There is no dry-run mode.

6. Publish or edit through the reference. List first because `publish`
   replaces your own same-name artifact. Confirm an artifact number before
   editing or deleting by number, because that can affect anyone's artifact.
   Preserve the artifact type and use the PR head commit association unless a
   different tested commit or an unassociated version is explicitly required.

7. Check both the exit status and the non-TTY record. `created`, `updated` and
   `restored` are success; `skipped` means nothing was saved. A nonzero status
   with a nonempty reason after a saved artifact is partial success. Inspect
   `list` and `view` after every write, and never blind-retry a failed upload.

8. Clean up throwaway artifacts. After read-back, delete only the approved
   artifact with `--yes`, then verify the deletion with `list`. Report the
   artifact URL and any remaining access or upload failure.

## Exit conditions

- Success requires an approved write, a zero exit status, a successful result
  record, and a read-back matching the requested body, name, type and versions.
- An access or preview denial is a blocker with the exact login and error.
- A failed or partial write remains visible in the report; do not claim success
  or retry it without inspecting the saved artifact and obtaining approval for
  a corrected write.

## Pitfalls

- A PR number without an explicit repository can select the wrong checkout.
- Names are API-validated, all-digit names are read as artifact numbers, and
  binary content is refused. An artifact's type cannot change after creation.
- `publish` replaces only your own same-name artifact. Editing or deleting by
  number can affect another user's artifact.
- Attachments are limited to generic Markdown. The reference carries file
  limits, path rewriting and the orphaned-upload failure mode.
- `--yes` is required for deletion when prompting is unavailable. Deleted
  artifacts cannot be restored.
- A failed listing is not an empty listing. A failed upload can leave files
  orphaned; inspect the result before any corrected publication.

## Verification

Read back with `list --json` and `view --json versions`. An empty JSON list is
`[]` with exit status zero, while piped non-JSON output prints nothing. Confirm
the artifact number, name, type, body, commit and versions match the approved
write. After cleanup, confirm the artifact is absent. The exact JSON fields and
output contracts live in `references/github.md`.

## See also

- `references/github.md` — the v0.5.1 command surface, JSON fields, output
  contracts and exit codes; load it before every command.
- `sks-harness` — environment and harness facts, including extension
  provisioning; read it first when the extension is missing.
- `sks-pr` — opening the pull request that owns the artifact.
- `sks-review` and `sks-tldr` — routes for a review or durable report to attach.
- `sks-comment` — the owner of short conversation notes.
- `sks-doc` — the owner of reusable snippets rather than PR artifacts.

## Execution ledger

Track one entry per work item in the execution ledger (`sks-task`).
