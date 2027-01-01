# GitHub Workflows

Read this before you write or change a file in `.github/workflows/`, or add a
required check or a merge queue, in a shikanime repository. What each job does
is described in [Checks](https://docs.shikanime.studio/contributing/ci).

## Shape

Copy `integration.yaml`, `nix.yaml` and `release.yaml` from
`shikanime-labs/devlib`, and change only what the repository needs. Do not add a
job that prints something nobody reads, or that checks what another job checks.

- Use the actions of `shikanime-labs/actions` instead of a local action or a
  copied script: `status`, `promote`, `release`, `nix/setup`, `nix/test` and the
  others in its `docs/composite-actions.md`. A step that two repositories need
  becomes an action there.
- Pin those actions by commit, with the version behind it:
  `shikanime-labs/actions/promote@<sha> # v11.1.1`. Renovate raises both.
- Comments follow the bar in `references/text.md`. The `# v11.1.1` of a pin stays.

## Names that other things rely on

| Name | File | What it does |
| --- | --- | --- |
| `Integration` | `integration.yaml` | last job of a `merge_group` run, green when every job it needs succeeded; the merge rule asks for it |
| `status`, shown as `Status` | `release.yaml` | asks whether `Integration` passed on this commit, so that `main` does not build twice |
| `promote` | `release.yaml` | moves `release-unstable` to the commit of `main` that passed |

`Integration` and `Status` are two different jobs. Before you rename a job,
search the rulesets for its name: a required check that no job reports blocks
every merge.

## Add a merge queue

1. Merge the workflow change first: the `merge_group` trigger and the
   `Integration` job. A queue without them waits for a check that never comes.
2. Then turn on the queue in the ruleset. This needs the operator's word.
3. Give a pull request that last ran before step 1 a new run. Its old run does
   not have the check.

Do not add `merge_group` to a workflow that applies something, such as a network
policy. The queue would apply it before the merge.

## Move release-unstable

- `promote` runs after every other job on `main`, with `!failure()` and
  `!cancelled()` in its `if`, because the jobs before it are skipped when the
  queue already built the commit.
- It never forces the push. GitHub refuses to move the branch to a commit when a
  newer one on `main` changed a workflow file. From v11.1.1 the action passes
  with a notice then, and the run of the newer commit moves the branch.
- Before you make something deploy from this branch, ask the operator.

## Release again

Start `release.yaml` by hand from the tag itself, under "Use workflow from". It
has no input for a name.

## Check

1. Run `nix fmt` in the whole repository after you add or rename a job. It orders
   the jobs by what they need, and CI fails on another order.

2. When only names, order or comments change, load the old and the new file as
   YAML and compare them.

3. Read a run of the change. `status`, `promote` and the queue only run after the
   merge, so say in the pull request that they have not run yet.

4. After the merge, compare the branches. Both commands print the same commit:

   ```sh
   gh api repos/<org>/<repo>/commits/main --jq .sha
   gh api repos/<org>/<repo>/commits/release-unstable --jq .sha
   ```
