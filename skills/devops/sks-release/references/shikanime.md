# Shikanime Release Specifics

Common org rules: `sks-harness` → `references/shikanime.md`.

## Who has versions

| Repository | Who takes a version | Before you tag |
| --- | --- | --- |
| `shikanime-labs/actions` | the workflows of every repository, by commit | a removed or renamed action, input or output is a major version |
| `shikanime-labs/dashboards` | `manifests`, which names the tag in each dashboard's address | nothing |
| `shikanime-labs/skills` | the `flake.lock` of `machines`, by commit | bump `version` in `skills.json` and `package.json`, in one commit |
| `shikanime-labs/machines` | its image names count from the last tag | its tag always builds again, to attach the Skaffold file |
| `shikanime-labs/wharf` | the `flake.lock` of `machines`, by commit | nothing |
| `shikanime-x/ghvfs`, `shikanime-x/dsh-plugins` | nobody here pins a tag | nothing |

Every other repository has no versions. `manifests` and the websites run what is
on `main`: do not cut there.

## Rules

- Tags are signed and annotated: `git tag -s`, then `git push origin vX.Y.Z`
  from the main checkout. Cloud sessions are refused, so ask the user, or a
  session on their computer.
- The tag rule refuses any name but `vX.Y.Z`.
- `release-unstable` is not a support branch. It follows `main` by itself
  (`sks-edit` `references/github-workflows.md`).
