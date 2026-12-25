# Shikanime Org Conventions

- Scope: `shikanime-labs/*` / `shikanime-studio/*`.
- Mandatory approver `$APPROVER` of Gate 3:
  `yorha-operator`. Locally it is
  a second `gh` account — post as `yorha-operator` without touching the
  keyring default by running under that account's token in a subshell:
  `( export GH_TOKEN=$(gh auth token --user yorha-operator); [ "$(gh api
  user --jq .login | tr -d '\n')" = yorha-operator ] && gh api -X POST
  repos/<R>/pulls/<M>/reviews -f event=APPROVE -f commit_id=<head> )`,
  then confirm `gh auth status --hostname github.com` still reads
  `shikanime` active. `gh auth switch -h github.com -u yorha-operator`
  works too; switch back to `shikanime` immediately after. Request the
  review with
  `gh pr edit <M> -R "$R" --add-reviewer yorha-operator`. The
  switch-verify-restore sequence follows `sks-sudo`.
- Self-approval is blocked by branch protection on e.g.
  `shikanime-labs/skills` and `nix-containers`; there, a verbal `lgtm` from
  the operator, the user who owns the approver account, AUTHORIZES the
  approval but does not substitute for it — post an APPROVED review from
  the account that is NOT the PR author, read back
  `reviewDecision == APPROVED`, then merge pinned with
  `scripts/land.py land --head <signed head>`, run as `shikanime`. When
  `yorha-operator` authored the PR the approval comes from `shikanime`;
  `--admin` is not needed and never satisfies a code-owner review.
  `require_last_push_approval` reads the
  BRANCH PUSH-ACTOR SET: once `shikanime` has pushed to the PR branch — even
  one sideways force-push under its token — every later approval from it is
  discounted and the merge refuses with `require approval from someone
  other than shikanime because they were the last pusher`, whatever the
  head's attribution. Read the set before the first approval attempt
  (`gh api "repos/<R>/actions/runs?branch=<head.ref>&per_page=30"
  --jq '[.workflow_runs[].actor.login] | unique'`): approver present →
  the branch is dead, open a fresh PR from the same commit. So NEVER push
  an agent-authored PR branch with the approver's token — every push, force
  or fast-forward, rides the agent identity via `sks-sudo`. Approver absent
  and still refused → read the committer next.
- Committer identity for agent-authored PRs: `git commit -S` stamps the
  committer with the signing key's owner. The workstation default key is
  registered on `shikanime`; an agent PR authored as `yorha-operator` must be
  committed with a key registered on `yorha-operator` so the committer reads
  `yorha-operator`. GitHub refuses one key on two accounts (`key is
  already in use`) — generate a dedicated one:
  `ssh-keygen -t ed25519 -N '' -f ~/.ssh/yorha_signing_ed25519`, register
  with `POST user/ssh_signing_keys -f key="$(cat …pub)"` under the agent
  token (needs `admin:ssh_signing_key`; `-F key=@file` is not accepted,
  pass the body), then sign with `git -c gpg.format=ssh
  -c user.signingkey=~/.ssh/yorha_signing_ed25519.pub commit -S`.
  Verify on GitHub before pushing anything else:
  `commits/<sha> --jq '.committer.login, .commit.verification'` must read
  `yorha-operator` + `verified=true`; a `valid` signature under the wrong
  committer is the trap, not a pass. When that key is absent from the
  machine (the registered `yorha-operator` signing key is Nix-managed in
  the identities repo, not the workstation), a batch authored as
  `yorha-operator` reads `unknown_key` on every pre-merge head: that is
  the expected state, not a landing gate — `required_signatures` is
  evaluated on the landed squash, which GitHub re-signs server-side
  showing `committer=GitHub` and `reason=valid`, so landing proceeds
  and the gap is reported as a setup finding, never fixed by re-signing
  under a key the
  author does not own. The reverse envelope — a `shikanime`-authored PR —
  signs with the workstation default key (`git commit -S` against a config
  file carrying the `shikanime` `[user]` plus `gpg.format="ssh"` and
  `user.signingkey=~/.ssh/id_ed25519.pub`),
  pushes over HTTPS as `shikanime`, and takes the approval from
  `yorha-operator`; the push-actor set then excludes the approver by
  construction.
- Required merge trailer: `Co-authored-by: Automata
  <automata@shikanime.studio>` alongside `Signed-off-by`; Gate 5's trailer
  check matches it.
- The org repos manage `.pre-commit-config.yaml` as a nix-store symlink;
  once the store path is garbage-collected the hook config is missing and
  `git commit` in a worktree dies with `error: config file not found`.
  Commit with `PREK_ALLOW_NO_CONFIG=1` and let repo CI be the lint gate —
  never hand-write a replacement config into the repo.
- Branch protection requires linear history + signed commits; squash-merge
  only.
- Infra deploy step: machine-config repos roll via **comin** (pull-based, no
  manual `nixos-rebuild switch` — each host fetches `main`, builds, and
  switches on its own timer); manifest repos via Flux reconcile. Acceptance
  is read from the hosts, not from `main`: `comin status` prints TWO
  `Commit ID` lines per host: **Builder** is building now and **Deployer**
  is deployed. Parse the token BEFORE `from`, field `$3` and never `$4`,
  and read the
  running generation via `readlink /run/current-system` alongside, since a
  Deployer on the target sha with an old running generation means a reboot
  is pending when it reads `Need to reboot: yes`, not a deploy. Fleet detail in
  `shikanime-fleet-landing`.
- `services.knix.manifests`, rke2 HelmChartConfig and friends, apply ONLY on
  nodes running `rke2 server` (`mkManifests` gates on `knix.role ==
  "server"` in knix `rke2.nix`); agent nodes carry no manifests by design,
  so their building the commit is NOT rollout progress. Read the role from
  the running process via `ps` for `rke2 server` vs `rke2 agent`, never from
  the `control-plane` node label — the label is applied uniformly and does
  not indicate the rke2 role. Acceptance for a manifest change = every
  `rke2 server` host has built the sha AND the live object changed
  via `kubectl get helmchartconfig -n kube-system <name> -o yaml`.
- Skill-repo deploy step: the consumer catalog `~/.hermes/skills` is a
  detached git checkout, often carrying unlanded WIP from a sibling session
  — read `git status --porcelain | wc -l` and the WIP's `version:` lines
  BEFORE touching it. Never fetch over it blind — `git stash push`, `git
  checkout --detach origin/main`, `git stash pop`. A pop conflict means a
  WIP hunk overlaps the landed change; classify it before resolving — the
  two sides may want the SAME line for different reasons. When the draft
  is a strict superset of `main` (it repointed the same reference, more
  precisely), take the draft side. The mirror is a live surface and the
  reverse case is the common one for a consolidation PR: the draft IS the
  content the PR copied and then amended, so `main` is the superset and
  takes the resolving side — but never ASSUME it. Diff each resolved file
  against `stash@{0}` and grep every stash-only phrase in the landed tree:
  a stale doctrine the review round corrected is expected to be gone, but
  a phrase that simply never reached the PR is a learning added to the
  mirror after the copy point, and it goes into a follow-up single-purpose
  PR — never into the dropped stash. When BOTH sides grew the same line or
  paragraph from one base — `main` landed routing the draft never saw, the
  draft added a feature `main` never saw — keep BOTH: merge the text with
  an asserted three-way script (assert each side startswith the base line
  so a wrong assumption fails before writing), and set `version:` above
  BOTH sides — draft 0.2.4 over main 0.3.0 becomes 0.3.1 — never the draft's
  number. Resolve by script, not by hand-editing markers; then
  `git diff stash@{0}` — the only delta must be `main`'s additions
  landing UNDER the draft, and no draft line removed. `git add` the two
  files afterwards to clear the `UU` index state, and leave the draft's
  own rumdl hits alone — they are the sibling's, not the landing's. A
  sibling draft at a higher `version:` than
  `main` usually already contains the landed lines (it was drafted on the
  same content, extended); it then sits on the new `main` as a true
  fast-forward. The reverse shape is the one that bites on a policy PR
  you just landed: the mirror WIP is the SAME change's superseded first
  draft, and the reviewed text on `main` is its strict superset. The pop
  conflicts on exactly that file, and the draft side would silently
  revert the review corrections — take `main` wholesale and prove the
  file byte-identical to `origin/main`. Resolve by script, never by
  hand-editing markers: a pop conflict writes a diff3 region with a
  `|||||||` base section, and a resolver regex built for the two-way
  markers misses the base, so the script refuses to write — widen the
  regex, do not drop the assertion. While the file sits `UU` never
  `git add` it: a stray add stages the still-conflicted file and masks
  the state, so the next read reports clean while markers are on disk —
  undo with `git reset`. Verify the deployed skill's `version:` line AND
  that the merged doctrine is present by grepping its distinctive phrase
  — a draft shadowing a lower-versioned `main` makes the SHA alone
  meaningless. Drop the stash only after the tree matches the draft.
- The `gh stack` extension is removed in the org; plain `gh pr` for stacking
  and landing alike.
- API-heavy sessions burn the REST rate limit on whichever token ran the
  queries — one full board pull is enough. Before an identity-scoped write,
  `gh api user` under that token, and on a 403 rate-limit fall through to
  the other account's token (`gh auth token --user <other>`, export as
  `GH_TOKEN` per shell) instead of waiting out the window. Keep writes
  identity-correct: if the intended writer is still rate-limited, disclose
  the substitute in the report, approver==merger, rather than silently
  merging under the wrong hat. Restore the keyring default
  with `gh auth switch -u shikanime` at turn end.
- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.

## Merge-queue landing

`main` requires a merge queue on `shikanime-labs/skills`, `machines` and
`manifests`: squash method, `ALLGREEN` grouping, `Integration` among the
required checks. Confirm the lane per repo before choosing a merge command:

```bash
gh api repos/<o>/<r>/rules/branches/main \
  --jq '[.[] | select(.type=="merge_queue")] | length'
```

A non-zero count means the queue is the only lane: `scripts/land.py land`,
`gh pr merge --admin` and the sha-guarded PUT are refused, and no bypass
actor exists. The landing is asynchronous, so gates come first and the
merge step becomes arm, wait, read:

1. Gates 1–5 as usual. Approval still comes first and binds to the head
   — post it head-pinned over REST so no push can outdate it:
   `gh api -X POST repos/<R>/pulls/<M>/reviews -f event=APPROVE -f
   commit_id=<head>`. Read the approval back off `reviews[].state` plus
   `reviews[].commit.oid`: right after arming, `reviewDecision` can read
   `null` while the queue has already accepted the approval — arbitrate
   on the reviews list, never the decision field. Image-repin PRs
   authored by `renovate[bot]` follow fleet precedent: `yorha-operator`
   posts the head-pinned approval and arms the merge (same
   switch-verify-restore sequence). Every required context must also be
   green on the PR head, where
   `Integration` reports `skipped`, which counts. Green is a rollup over
   every check-run on the head, never a name-filtered subset — the per-arch
   jobs are `nix / Checks (<arch>)`, and a filter built from job words can
   match only the wrapper while those are red. `--paginate` reads every
   page of a long list — each page must satisfy the rule — and an empty
   list is not green: right after a push no check-run is registered yet,
   both commands print `0` and `[]`, and the read proves nothing ran.
   Require a registered count above zero first:

   ```bash
   # registered — must print above 0
   gh api --paginate "repos/<R>/commits/<head>/check-runs?per_page=100" \
     --jq '.total_count' | head -1
   # queued or running — every page must print 0
   gh api --paginate "repos/<R>/commits/<head>/check-runs?per_page=100" \
     --jq '[.check_runs[] | select(.status != "completed")] | length'
   # completed and not green — every page must print []
   gh api --paginate "repos/<R>/commits/<head>/check-runs?per_page=100" \
     --jq '[.check_runs[] | select(.status == "completed"
       and (.conclusion | IN("success", "skipped", "neutral") | not)) | .name]'
   ```

   The trailers
   (`Signed-off-by`, `Co-authored-by`) must sit on the branch commits: the
   queue builds the squash message from the repo's `COMMIT_OR_PR_TITLE` and
   `COMMIT_MESSAGES` settings, so no merge-time `-t` or `-b` reaches it.
   That generation keeps the commit's prose and `Signed-off-by` but
   rebuilds the `Co-authored-by` block from commit authorship, so a
   hand-written co-author trailer is a coin flip, not a queue quirk: of 11
   single-commit manifests landings that carried both trailers on the
   head, 6 kept `Co-authored-by: Automata` and 5 dropped it, with both
   outcomes on either side of the merge queue's introduction, and one
   queued landing gained a spurious self `Co-authored-by` for the merging
   identity. Trailer presence on the branch is necessary, not sufficient;
   only a non-queue merge that passes an explicit `-b` body lands the
   block deterministically. After a queue landing, read the trailers back
   by name from the landed `mergeCommit.oid` and disclose any dropped one
   as a PR comment (the correction of record); never rewrite `main`.
   Prove a drop from materialized data before posting the claim: fetch
   the full message to a file and grep-count it — `gh api
   repos/<R>/commits/<oid> --jq .commit.message > f; grep -c '<trailer>'
   f` — an `in`-test on a variable from a compound multi-field jq fetch once
   asserted a drop on a message that carried the trailer seven times and
   cost a public retraction. Under `COMMIT_MESSAGES` folding the count
   equals the number of branch commits that carried it, so repetition is
   normal and only zero is a drop. The same discipline applies to every
   equality guard over `gh` output: `--jq <scalar>` prints a trailing
   newline, so strip before comparing or a guard false-FAILs on correct
   state.

2. Arm, bound to the frozen head:

   ```bash
   PRID=$(gh api graphql -f query='{ repository(owner:"<o>",name:"<r>){
     pullRequest(number:<M>){ id } } }' \
     --jq .data.repository.pullRequest.id)
   gh api graphql \
     -f query='mutation($id:ID!,$sha:GitObjectID!){
       enablePullRequestAutoMerge(input:{
       pullRequestId:$id,expectedHeadOid:$sha}){ clientMutationId } }' \
     -F id="$PRID" -f sha=<head>
   ```

   `gh pr merge <M> --match-head-commit <head>` makes the same call on a
   queue base; its "will be added to the merge queue for main when ready"
   line means armed, not merged. An `accepts 1 arg(s), received 2` error
   printed beside a successful arm or queue read comes from gh's
   event-preview hint, not the API call — never re-fire the arm on it;
   read the state through `gh pr view <M> --json state,isInMergeQueue`
   or the timeline events. Read the arm back before waiting:

   ```bash
   gh api graphql -f query='{ repository(owner:"<o>",name:"<r>"){
     pullRequest(number:<M>){ state isInMergeQueue mergeCommit{ oid }
       autoMergeRequest{ enabledAt mergeMethod }
       mergeQueueEntry{ state position } } } }'
   ```

3. Wait for the queue group. With every requirement met GitHub enqueues
   the PR itself (skills#897: approved 20:33:55Z, `added_to_merge_queue`
   20:34:00Z, merged 20:37:31Z). The `merge_group` build runs on
   `gh-readonly-queue/main/pr-<M>-<base sha>`; poll the read above until
   `state` is `MERGED`. `autoMergeRequest` reads null once the PR is
   enrolled, which is normal. An armed PR that stays out of the queue has
   an unmet admission gate: re-read step 1, never re-fire the arm. Arming
   is accepted on a head that is still red, so the arm proves no gate:
   enrollment is only the `added_to_merge_queue` event on the timeline,
   because the arm is accepted before the gates turn — read it before
   waiting; a watch keyed on `auto_merge_enabled` alone can wait on a PR
   that never enters. That add must be the newest queue event on the
   timeline and
   newer than the head's push: an ejection leaves the earlier add in
   place, so a re-armed PR reads as enrolled on a stale event. Disarm a
   wrongly armed head with `gh pr merge <M> --disable-auto`
   and read `autoMergeRequest` back to null, then push the fix, re-approve
   on the new head and re-arm. Confirm
   the group run exists through the raw API, not `gh run list --event
   merge_queue`, which can answer `[]` while the run is live: list
   `gh api "repos/<o>/<r>/actions/runs?per_page=10"` and filter on
   `event=="merge_group"`. Filter on the run's BRANCH too — `sort_by
   created_at | last` returns the newest run in the repo, which with two
   entries queued is the FOLLOWER's build, not yours: match
   `head_branch` against `pr-<M>-`. Judge the build from
   `.../runs/<id>/jobs` —
   the run-level status lags the jobs, and a `queued` run row is not a
   stall.
   **A green `merge_group` run whose PR still reads `state=OPEN` with
   `mergeCommit=null` and `mergeQueueEntry=null` is the post-merge read
   lag, not an ejection** — the queue fires `removed_from_merge_queue` in
   the same minute as the merge during teardown, and REST
   `mergeable/mergeStateStatus` read `UNKNOWN` in the same window.
   Arbitrate on the timeline events
   (`gh api repos/<R>/issues/<M>/events?per_page=30`, PAGINATED — read
   every page; a busy repo can push the queue events past page one): a
   `merged` event naming the squash sha is the landing even when every
   GraphQL field reads open/null, and
   `git ls-remote https://github.com/<R>.git refs/heads/main` equal to
   that sha is the tree proof (pass the Git URL — a bare `<R>` slug is a
   local path to git). An ejection prints the same
   `removed_from_merge_queue` WITHOUT a `merged` event while the PR stays
   open — never conclude ejected-vs-merged from `mergeQueueEntry: null`
   alone, and never re-fire the arm while a green run's landing is
   unread.

### Operating a PR already sitting in the queue

- A rebase onto current `main` cannot be pushed while the PR is queued:
  the protected branch refuses the update (`GH006 … queued for merging
  cannot be updated`). Usually nothing is lost — the queue test-merges
  onto current `main` by construction. Rebase locally, prove the stack's
  per-file delta is identical pre- and post-rebase — compare PATCH
  content (`git diff <old-base>..<old-head> -- <files>` vs
  `<new-base>..<new-head>`), never `--stat`, which cannot distinguish a
  preserved delta from a changed value at the same location — and let
  the queue land it; dequeue (remove from queue, push, re-arm) only for a
  CONFLICTED stack — dequeuing voids the pinned approval and re-enters at
  the back of the queue.
- An arm/rebase/lgtm instruction may already be actioned by the operator's
  own click or a sibling session: read the timeline events
  (`gh api repos/<R>/issues/<M>/events?per_page=30` —
  `added_to_merge_queue`, `auto_merge_enabled`, `reviewed`) with actor and
  timestamp before re-executing any of it, and read the approving review's
  identity and head binding off `reviews[].commit.oid`. Re-executing a
  done step duplicates writes or resets the queue position.
- Branch writes are frozen once queued, but issue/board/PR-side fixes stay
  open: a missing Development link (`closingIssuesReferences` null — the
  close-on-merge trail) and a board card with no Status can both be
  repaired mid-queue; do it during the wait, not after the merge.
- Never force-push a queued branch to add a missing trailer: in
  `COMMIT_MESSAGES` mode the squash body folds the branch commit messages,
  so a trailer absent on the head commit can still ride in from other
  commits — the landed `mergeCommit.oid` read-back is the verdict, and a
  dequeue to fix one commit costs the queue position and the approval.
- A bump PR can go stale behind its upstream while it waits: read
  `compare/<pinned>...main` on the UPSTREAM repo at status time, not only
  at cut time — a landing there during the queue wait is a finding, never
  an assert to delete. Classify it before the status word: content the
  consumer does not read is a follow-up bump (let the queued one land and
  cut the next from the new tip); a file the consumer still consumes
  (a profile config the host declares elsewhere, a module export) means
  the two repos are out of step and the follow-up is urgent. Dequeue only
  for a conflict — it costs the position and the pinned approval, and the
  follow-up bump is cheaper than a re-arm. Re-cut the follow-up from the
  tip the moment the first lands: `ahead_by` is read again, never carried.
- A second PR queued behind yours is not a stall. The queue test-merges
  each entry on the previous entry's test-merge (`gh-readonly-queue/main/
  pr-<N>-<base>`), so a newer run's base sha is YOUR test-merge sha, and
  the two land as back-to-back squashes, not one group merge. Read the
  entries in order (`mergeQueue(branch:"main") { entries(first: 20) { nodes {
  position pullRequest { number } } } } } }`) before judging pace, and confirm
  the follower
  does not collide with your files — a shared path means its green run
  proves the stack, not yours alone.

4. Read the landed sha from `mergeCommit.oid` only after `state` is
   `MERGED`, then continue post-merge from its proof step. The queue's
   `Integration` verdict lives on that sha in
   `commits/<mergeCommit.oid>/check-runs`, not in `gh pr checks`, which
   reads the PR head.

5. A red `merge_group` run, or a check that outruns the ruleset's
   `check_response_timeout_minutes`, ejects the PR:
   `removed_from_merge_queue` lands on the timeline, the PR stays OPEN and
   nothing merged. That is CI red to triage (`references/red-ci-triage.md`),
   not a merge failure to retry: reproduce on `main`, fix forward on the
   branch, re-approve when the head moved, then re-arm.

## Wiki-sync doctrine

- The repo wiki is the canonical home of technical docs — in-repo `docs/`
  was migrated away from machines, manifests, and tailnet; never recreate it.
- Mandatory when the merged PR changed anything a wiki page documents,
  such as architecture, ops runbooks, process, or reference pages; skip
  only when the change is purely internal to what the wiki does not cover.
- Wiki pushes bypass review — accepted trade-off.
- A wiki page that already names the in-repo doc canonical and its claims
  match the landed content is a VERIFIED skip, not an edit: read the page
  back and check each claim against the landed doc instead of committing a
  no-op change.
- The REST wiki API lies about existence — only a failed
  `git ls-remote <repo>.wiki.git` makes the step a skip. Mechanical steps
  (clone `<repo>.wiki.git`, ONE commit with the Automata co-author trailer,
  HEAD-sha read-back, `</dev/null` guard, `master` default): in
  `references/wiki-sync.md`.
