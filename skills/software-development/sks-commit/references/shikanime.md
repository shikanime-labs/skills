# Shikanime Org Conventions

Shikanime-org specifics for `sks-commit`:

- Remote split: the local clone path may read `shikanime-labs` while the gh
  remote is `shikanime-studio` for nix-containers — trust the gh remote; push to
  `origin` only.
- Protected `main` repos reject a direct push; land via PR:
  `shikanime-studio/actions`.
- Commit co-author trailer: owned by SKILL.md
  (`Co-authored-by: Automata <automata@shikanime.studio>`, unconditional
  default); DCO `Signed-off-by` only where a hook/ruleset requires it.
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
- `Co-authored-by: Automata <automata@shikanime.studio>` trailer
- `Signed-off-by` trailer

## Squash-merge identity hazard under the org-repo default

With the repo default `squash_merge_commit_message=COMMIT_MESSAGES`, GitHub
rebuilds the trailer block from the MERGING identity: the branch commit's
`Co-authored-by: Automata` line is dropped and the approver is stamped as
BOTH `Signed-off-by` and `Co-authored-by` on the landed commit — the
approver ends up inside the author set of a protected `main`
with `non_fast_forward` and `required_linear_history`; it is
unrepairable. The PR body does not rescue it because the setting reads
commit messages, not the body — only an explicit `-t`/`--body-file`
passes the trailers clean.
