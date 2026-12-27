# Example Commit (Repo: shikanime-labs/skills)

```text
Document the PR seed mapping in sks-pr

Encode what the PR copies from the commit into its title/body
so the sks-pr body rule stays in parity.

Design: skills/software-development/sks-pr/SKILL.md
Related: https://github.com/shikanime-labs/skills/issues/123
Signed-off-by: Shikanime Deva <22115108+shikanime@users.noreply.github.com>
Change-Id: I8d3af00example000000000000000000000000example
```

`Signed-off-by` and `Change-Id` are appended by `git commit -s` and the
repo's commit-msg hook — do NOT add them by hand (duplicate trailers).
80-col wrap; `nix fmt` before shipping.
