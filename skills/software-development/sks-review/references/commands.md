# Command Cheat-Sheet

## Scope and read the diff

```bash
jj diff --stat                                   # scope + size
jj diff --name-only                              # which files
jj diff                                          # full working-copy diff
jj diff --from main --to @                        # vs trunk
jj log -r '::@' -T 'commit_id ++ " " ++ description'   # commits in range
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

## Mark reviewed files as viewed

Runs after the review is accepted, under the identity that posted it.
`read-paths.txt` lists the paths the pass actually opened, one per line:
marking a file the pass never opened hides it from the read-back.

```bash
gh api graphql -f query='{ repository(owner:"<org>",name:"<repo>"){
  pullRequest(number:<N>){ id } } }' --jq .data.repository.pullRequest.id
```

```bash
while read -r p; do gh api graphql \
    -f query='mutation($id:ID!,$p:String!){ markFileAsViewed(
      input:{pullRequestId:$id,path:$p}){ clientMutationId } }' \
    -f id="<id>" -f p="$p" --jq '.errors[0].message // empty'; \
  done < read-paths.txt
```

Read back over every file in the PR; it must print nothing.

```bash
gh api graphql --paginate -f query='query($endCursor: String){
  repository(owner:"<org>",name:"<repo>"){ pullRequest(number:<N>){
  files(first:100, after:$endCursor){ pageInfo{ endCursor hasNextPage }
  nodes{ path viewerViewedState } } } } }' \
  --jq '.data.repository.pullRequest.files.nodes[]
    | select(.viewerViewedState != "VIEWED") | .path'
```
