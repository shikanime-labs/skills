# GitHub Discussion Surface and Read-Back Commands

Read when a repo's discussion surface is in doubt, when preparing the
ids the create mutation needs, or when reading a discussion back after
posting; the procedure and gates stay in `references/discussion.md`.

## Probe the surface

Which repos have Discussions enabled is an org fact — the org references
(`sks-harness` `references/shikanime.md`, this skill's
`references/cloud-pi-native.md`) carry the known surfaces. This
skill probes `has_discussions` before creating on any other repo:

```bash
gh api repos/<org>/<repo> --jq .has_discussions
```

A repo-specific RFC on a repo without Discussions: ask the user, or if
administering, verify admin rights first, then enable Discussions:

```bash
gh api repos/<org>/<repo> --jq .viewerCanAdminister
gh api -X PATCH repos/<org>/<repo> -f has_discussions=true
```

## Get the ids for the create mutation

```bash
gh api graphql -f query='
query {
  repository(owner:"<org>", name:"<repo>") {
    id
    discussionCategories(first:10){ nodes { id name slug } }
  }
}'
```

## Read the discussion back

```bash
gh api graphql -f query='query {
  repository(owner: "<org>", name: "<repo>") {
    discussion(number: N) {
      title body labels(first:10){ nodes { name } } category { name }
    }
  }
}'
```

Confirm title, body, and category; the read-back includes the GraphQL
verification query above. The create envelope, the mutation, and the
edit path are in `github-discussion-create.md`.
