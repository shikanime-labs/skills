# Inline Comments (Single Review, Anchored at Line)

Post ONE PR review, not a block comment. Each finding is a separate inline
comment at its `path`/`line`, severity-prefixed. `gh api` gives precise line
anchoring that `gh pr comment` lacks.

## Severity labels

| Label        | Action                           |
| ------------ | -------------------------------- |
| `blocking`   | Must fix before merge            |
| `important`  | Should fix; may block on context |
| `nit`        | Style/preference                 |
| `suggestion` | Optional improvement             |
| `learning`   | Educational note                 |
| `praise`     | Highlight good work              |

## Post a single review with inline threads

The full payload (`event`, `body`, `comments[]`) must go through
`--input` on a file written with the file-write tool. `-f`/`-F`
stringify the array and the API 422s `"..." is not an array` — the
API never sees JSON types. Write `review.json`:

```json
{
  "commit_id": "<head sha from gh api .../pulls/<N> --jq .head.sha>",
  "event": "REQUEST_CHANGES",
  "body": "<2-3 sentence verdict + one specific praise>",
  "comments": [
    {
      "path": "skills/software-development/sks-review/SKILL.md",
      "line": 60,
      "side": "RIGHT",
      "body": "Add root-cause check here — callers route through this."
    },
    {
      "path": "scripts/foo.py",
      "line": 12,
      "side": "RIGHT",
      "body": "Prefer subprocess.run(..., shell=False) over os.system."
    }
  ]
}
```

```bash
gh api -X POST repos/<org>/<repo>/pulls/<N>/reviews --input review.json
```

Run it exactly so, from the directory that holds `review.json`, as one
plain command with the values written in: same file name, no other option,
no quotes, variables, pipes, redirections or `&&`. Unattended Hermes runs
allow this form only (`references/posting.md`).

Include `commit_id` from
`gh api repos/<org>/<repo>/pulls/<N> --jq .head.sha` and
`path`/`line`/`side` per comment when pinning to a specific commit.

Swap `event=REQUEST_CHANGES` for `APPROVE` when no `blocking`/`important`
findings remain. Use `COMMENT` (event=COMMENT) on drafts where you only
want to advise.

## Verify each anchor before posting

For files ADDED by the PR (absent from the base, so `gh api contents`
404s), replay the diff and count added lines to confirm the cited line
holds the cited code:

```bash
gh pr diff <N> -R <org>/<repo> | awk \
  '/^\+\+\+ b\/<path>/{f=1;n=0;next} /^\+\+\+ /{f=0} \
   f&&/^\+/{n++;sub(/^\+/,"");if(n==<line>)print n": "$0}'
```

## Verify by read-back

After posting, read back the review's `state`/`user.login` and
`pulls/<N>/comments?per_page=100` filtered on the returned review id
(default page order hides recent comments on long threads).

## Verdict body

```markdown
**Verdict:** Request changes | Approved | Comment

<2-3 sentences: what the change does, its effect on code health, one concrete
praise (why it's good).>
```

If commits violate conventions, suggest a corrected plain-English message in the
body. The author amends (`git commit --amend`/rebase); the reviewer never pushes.

## Pitfalls

- A comment on a line outside every diff hunk, a context line of a
  partially modified file, fails the whole POST with 422 `Line could not be
  resolved`; `subject_type: file` is rejected on the reviews endpoint. Anchor
  at the nearest added line of that file's hunk and cite the real line in
  the body.
- `REQUEST_CHANGES` on a PR the posting account authored fails with 422
  `Can not request changes on your own pull request`; post the same
  findings as `COMMENT` and name the author collision in the verdict line.
