# Command Cheat-Sheet

## Scope and read the diff

```bash
git diff --stat                                   # scope + size
git diff --name-only                              # which files
git diff                                          # full working-copy diff
git diff origin/main..HEAD                        # vs trunk
git log --oneline origin/main..HEAD               # commits in range
```

Security scan (added lines): see `security-scan.md`.

## Empty-change gate

Runs before anything else. A PR whose counts are all zero, or a local
diff whose stat is empty, is refused: warn, post no review, give no
verdict.

```bash
gh api repos/<org>/<repo>/pulls/<N> --jq '{changed_files, additions, deletions}'
```

An empty commit inside a non-empty PR is a warning finding, not a
refusal:

```bash
gh api graphql --paginate -f query='query($endCursor: String){
  repository(owner:"<org>",name:"<repo>"){ pullRequest(number:<N>){
  commits(first:100, after:$endCursor){ pageInfo{ endCursor hasNextPage }
  nodes{ commit{ additions deletions messageHeadline } } } } } }' \
  --jq '.data.repository.pullRequest.commits.nodes[].commit
    | select(.additions == 0 and .deletions == 0) | .messageHeadline'
```

## Tests and lint

Skip silently if absent; only NEW failures block:

```bash
python -m pytest --tb=no -q 2>&1 | tail -5         # Python
npm test -- --passWithNoTests 2>&1 | tail -5       # Node
cargo test 2>&1 | tail -5                          # Rust
go test ./... 2>&1 | tail -5                       # Go
which ruff && ruff check . 2>&1 | tail -10         # Python lint
which npx && npx eslint . 2>&1 | tail -10          # Node lint
cargo clippy -- -D warnings 2>&1 | tail -10        # Rust lint
which go && go vet ./... 2>&1 | tail -10            # Go vet
```

## Post the review

Independent reviewer dispatch: see `review.md`.
The comment payload shape: see `inline-comments.md`.

```bash
gh pr view <N> && gh pr diff <N> --name-only       # PR context
gh pr checkout <N>                                  # local PR copy
gh pr review <N> --request-changes --body "..."     # post verdict
```
