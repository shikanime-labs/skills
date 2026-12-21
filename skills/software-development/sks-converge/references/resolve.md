# PR Resolution Commands (Deep Detail, Lazy-Loaded)

Reference commands for this reference. Not needed at default skill load; read
when actually reconciling review threads.

## Read a PR's state, head and files

The read a `restack on <PR N>` instruction needs before any rebase.

```bash
gh pr view <N> --repo <org>/<repo> --json state,headRefOid,files
```

## Check approval on current head

```bash
gh pr view <M> --repo <org>/<repo> --json reviews,headRefOid \
  --jq '{head: .headRefOid,
         reviews: [.reviews[] | {state: .state, submittedAt}]}' \
  --jq '.reviews | map(select(.state == "APPROVED")) | length > 0'
```

## Enumerate review threads

```bash
gh api graphql -f query='
  query($owner:String!,$repo:String!,$num:Int!) {
    repository(owner:$owner,name:$repo){
      pullRequest(number:$num){
        reviewThreads(first:100){
          nodes{
            id
            isResolved
            isOutdated
            comments(first:1){
              nodes{ body author{login} path line diffHunk }
            }
          }
        }
      }
    }
  }' -f owner=<org> -f repo=<repo> -F num=<M>
```

## Reply to a thread

The evidence comment Gate 4 demands. Pass the body as a variable from a
file: inline double quotes break the GraphQL string literal, and `-f
body=...` with a backtick or quote inside is eaten by the shell.

```bash
gh api graphql \
  -f query='mutation($t:ID!,$b:String!){
    addPullRequestReviewThreadReply(
      input:{pullRequestReviewThreadId:$t, body:$b}){ comment{ url body } }
  }' \
  -f t=<threadId> -F b=@/abs/path/reply.md
```

Variable names must match the query's declarations (`-f t=` for `$t`, not
`-f threadId=`); `-F` reads `@file` as the raw string and needs an
absolute path. Under `yorha-operator` reply only — the human resolves.

## Resolve a reconciled thread

```bash
gh api graphql -f query='
  mutation($id:ID!){
    resolveReviewThread(input:{threadId:$id}){ thread{isResolved} }
  }' -f id=<threadId>
```
