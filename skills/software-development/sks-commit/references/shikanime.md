# Shikanime Org Conventions

Shikanime-org specifics for `sks-commit`:

- Remote split: the local clone path may read `shikanime-labs` while the gh
  remote is `shikanime-studio` for nix-containers — trust the gh remote; push to
  `origin` only.
- Protected `main` repos reject a direct push; land via PR:
  `shikanime-labs/actions`.
- DCO `Signed-off-by` only where a hook/ruleset requires it.
  The `manifests` repo enforces gitlint CC1 plus a required body;
full URLs go in `Related:`.
- Gitlint-strict repo example: `manifests` enforces a required **body** under
  B6, "body message is missing", and a `Signed-off-by` under CC1; a commit
  with both and a full-URL `Related:` passes.
- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.

## Commit envelope

Every commit pushed to a shikanime-labs org repo (machines, manifests,
tailnet, ...) carries:

- author `Shikanime Deva <22115108+shikanime@users.noreply.github.com>`
- `Signed-off-by` trailer

The Automata co-author trailer rides every commit by default; it is the
agent's cross-org identity, owned by SKILL.md, not an org convention.

## Squash-merge identity hazard under the org-repo default

With the repo default `squash_merge_commit_message=COMMIT_MESSAGES`, the
generated squash body keeps the branch commit's prose and `Signed-off-by`
but regenerates the `Co-authored-by` block from commit authorship — the
hand-written `Co-authored-by: Automata` line is a coin flip, not a given
either way: across 11 single-commit manifests landings that carried both
trailers on the head, 6 kept it and 5 dropped it, on the queue and on bare
landings alike, and one queued landing gained a spurious self
`Co-authored-by` for the merging identity, which puts the approver inside
the author set of a protected `main` with `non_fast_forward` and
`required_linear_history`; that is unrepairable. The PR body does not
rescue it because the setting reads commit messages, not the body — only
an explicit `-t`/`--body-file` on a non-queue merge passes the trailers
clean, and a merge-queue landing takes no such message, so audit the
landed trailers by name and disclose any drop.
