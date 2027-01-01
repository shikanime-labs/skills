---
name: sks-maintenance
description: >-
  Use when updating dependencies or runtimes, or maintaining the org's repos
  and fleet: Renovate and language bumps, nixpkgs upgrades, and the issue → PR
  → land → post-merge validation loop.
version: 0.4.0
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on:
      - sks-commit
      - sks-doc
      - sks-edit
      - sks-issue
      - sks-land
      - sks-plan
      - sks-pr
      - sks-project
      - sks-review
      - sks-triage
  hermes:
    tags:
      - maintenance
      - renovate
      - upgrade
      - nix
      - validation
    related_skills:
      - sks-plan
      - sks-iterate
      - sks-issue
      - sks-pr
      - sks-land
      - sks-project
      - sks-audit
      - sks-harness
      - sks-commit
      - sks-edit
      - sks-review
      - sks-triage
      - sks-doc
platforms:
  - linux
  - macos
  - windows
---

# Maintenance

Keeping what already exists current: dependency updates, runtime and pin
upgrades, and the drift they leave behind. This is not feature work
per `sks-dev` — a maintenance change ships no new behavior, and its merge is a
claim until the running system is re-read.

References load on demand: `references/shikanime.md` before the first pass
(repo paths, runtime roster, boards, landing mechanics, validation
commands, deeper-diagnosis routing), and `references/renovate.md` when
landing dependency PRs — the renovate pass, ecosystem by ecosystem, plus
this fleet's landing mechanics, known red classes, and gh CLI quirks.
`references/flake-input-bump.md` covers deploying a merged fix that lives
in a repo pinned as a flake input.
`references/brownfield-retro.md` carries the retrospective register and
its resumption rules.

## Plan lookup

Before working an item, read the `sks-plan` that produced it and use its
unit table and dates. The plan owns Start date and Target date; never
replace them with a guess. If no plan exists, say so and route the item
back to `sks-plan` before proceeding. The dependency sweep over
already-open renovate PRs is the one exception: it runs on a schedule
without a plan and reports per PR. It opens no new units and merges only on
the operator's go-ahead.

## When to Use

- Renovate or Dependabot PRs to land, per language ecosystem — the
  recurring pass across the org's repos; which orgs live in
  `references/shikanime.md`.
- Judging green/red on renovate PRs from their checks (the read and its
  quirks: `references/renovate.md`).
- A runtime, pin, or digest to bump: a flake input or nixpkgs pin, a
  cluster runtime such as RKE2, kernel, or containerd, an OCI image,
  a vendored source.
- A pinned dependency misbehaving — read its released changelog before
  touching the repo.
- A merge refused with "All comments must be resolved" or "Required status
  check X is expected" despite an admin bypass.
- After any maintenance merge: validate the running state, then close
  tracking.

## Two lanes

| Lane            | Change                                  | Proof                               |
| --------------- | --------------------------------------- | ----------------------------------- |
| A — dependency  | manifest + lockfile bump inside a repo  | the repo's CI on the exact head     |
| B — runtime     | a version a running system consumes     | post-merge validation of the system |

A one-line diff is lane B whenever a host, node, workload, or agent consumes
the version: no CI run can prove that.

## First checks

The symptom says which layer is lying; read it before editing anything:

| Symptom                                | Check                                            |
| -------------------------------------- | ------------------------------------------------ |
| Host missed a merged `machines` commit | `comin status` on the host; its Deployer sha vs the remote tip of `main` (the tip read: `references/shikanime.md`) |
| Node NotReady or offline               | `kubectl get nodes -o wide`; `kubectl describe node <n>` |
| Flux Kustomization not Ready           | `kubectl get kustomizations -A -o json` → the Ready condition message |
| Rendered manifest ≠ live cluster       | diff the overlay against `kubectl get <kind> <name> -o yaml` |
| Deployed component lags a values key   | `helm get values <rel> -n <ns>` vs the manifest  |
| Vendored source hash breaks            | rebuild the fixed-output derivation, compare the hash |
| PVC full, storage must grow            | `kubectl get pvc -A`; `df -h` inside the pod     |
| NixOS config before a switch           | `nix flake check --accept-flake-config --no-pure-eval` |
| Trivial fix, no runtime impact         | land it; no post-merge validation loop needed    |

## Upgrade procedure

Ordered; each phase's gate holds before the next. One component per train,
applied in its own worktree (`sks-harness` `references/worktree.md`).

Track the train in the execution ledger: one entry per upgrade-train phase and
per host/service validated, marked complete only when the phase's gate has
passed and the live state has been read back, and marked skipped with a reason
when a phase does not apply (e.g. lane A's running-state validation on a trivial
fix) (`sks-task`).

1. Classify the lane and pick exactly one component. Two versions in one
   PR make a failed validation unattributable.

2. Fix the target. Resolve the exact version, tag, or digest — never a
   moving ref, a branch URL. Read the released changelog and list the
   breaking changes that touch this fleet's consumers. A moving ref pins to
   its tag dereference, with the rev ≡ tag equivalence recorded.

3. Open the tracking issue per `sks-issue`: title `<component> <from> →
   <to>`; body is the problem statement; the `- [ ]` ledger is the
   command-decidable acceptance list and includes the post-merge
   running-state checks, not only build/eval ones. Triage it
   per `sks-triage`, then board it with Status ready per `sks-project`.

4. Record the rollback target before applying anything: the previous
   version/digest/commit/pin and the command that returns to it. An upgrade
   with no named rollback is not ready. Post it as an issue comment
   per `sks-issue` `references/refine.md`, never in the body.

5. Apply in isolation. A new worktree off `origin/main`, the
   bump, then the repo's own gate: `nix fmt` plus the eval/build of the
   affected outputs on NixOS, tests and lint on code, a render diff on
   manifests. Commit per `sks-commit`.

6. Open the PR per `sks-pr`: body shape from the queried repo/org
   template (fallback: `sks-edit` `references/github-text.md`, Fallback
   Body Shapes), where a section the
   selected shape offers names the post-merge checks step 8 will run.
   Add no heading the shape lacks. Link the issue as Development
   metadata; review it per `sks-review` before requesting the human gate.

7. Land per `sks-land`: squash pinned to the verified head, then confirm
   `main` advanced. Merge is a claim — nothing downstream follows from it
   yet.

8. Validate the running state. Deploy or converge first, then read the
   system, never the manifest:
   - NixOS fleet: the host's own comin poll delivers it, so `comin status`
     must show the merged sha and every touched unit must carry an
     `ExecMainStartTimestamp` after the merge — a switch restarts only units
     whose definition changed.
   - Cluster: node kubelet version, `kubectl rollout status` on the affected
     workloads, every replica on the new version, Flux Kustomizations Ready.
   - Service: the version the runtime reports (endpoint, CLI, the digest on
     the live object), never the declared value.
   - Agent and skill repos: the local mirror resync is the deploy — a merged
     skill or profile is not loaded until the checkout is rebased onto the
     new `main`.
   - Fix lives in a repo pinned as a flake input (identities, skills
     catalog): the deploy is a lock-bump PR in the consumer —
     `references/flake-input-bump.md`.
   - Soak one full reconcile or poll cycle before declaring it done.

9. Track and close. Board card: ready, then in progress once the
   worktree exists, in review once the PR is open, and done only after step
   8 passed per `sks-project`. The issue closes N of N with the validation
   evidence quoted; merge alone closes nothing per `sks-land` post-merge.

10. Record the outcome on the issue: from and to, the evidence lines, and
    the rollback target that is now the previous good state. A failed
    validation reopens the card, leaves its ledger item unchecked, and lands
    the evidence as a comment.

11. Follow `sks-doc` `references/record.md`: correct the runbook or page the
    upgrade made wrong, and record a new trap in the skill that owns the
    component. A routine bump records nothing, and says so.

## Format drift

- Run the repo's `nix fmt` BEFORE drafting a content change; if it
  reformats files outside the change, land that drift as a standalone PR —
  never mixed into a content PR (mixed diffs make review and revert
  impossible).
- The first `nix fmt` on a repo builds the formatter closure cold and can
  outlive a foreground window — background it; killing it mid-build leaves
  the formatter missing and any "tree already clean" verdict premature. A
  backgrounded fmt job can complete AFTER its session's checks: when the
  completion notification arrives, re-run `git status` instead of trusting
  an earlier clean-tree read.
- `nix fmt` also covers encrypted files. A current devlib only changes their
  layout, and they still open. An older one can reorder their keys, and then
  nobody can open them. After a reformat, check that one changed file of each
  kind still decrypts to `/dev/null`; when one does not, restore the encrypted
  files and raise devlib first.
- A `git checkout -B <branch> origin/main` with fmt modifications in the
  worktree carries them onto the new base unchanged — after such a checkout
  the drift is already in place for a commit; do not re-apply a saved
  patch of it, which no longer applies.

## Rollback

- Rollback is a change, not a rescue: revert the commit or pin back to the
  recorded target through this same loop. Never edit a running host by hand
  and never leave the fleet half-applied — finish the rollout or return to
  the previous version, never both.
- Record the rejected version on the issue so the next pass does not retry it
  blind; re-target only once the blocker is fixed.

## Agent-fleet ops controls

Runtimes that run continuously — agent workers, schedulers, gateways
— carry controls a single CLI session does not:

- Runtime lifecycle: start, pause, stop, and restart are controlled
  operations with recorded state, never ad-hoc kills.
- Observability: logs, metrics, and traces per runtime; track success
  rate, mean retries per task, time to recovery, cost per successful
  task, and failure-class distribution.
- Safety: least-privilege credentials and scopes, kill switches,
  hard timeout and retry budgets, and an audit log for high-risk
  actions.
- Change management: rollout and rollback move through this same
  loop, and a failure spike freezes new rollouts.

Incident pattern when failures spike: freeze new rollout → capture
representative traces → isolate the failing route → patch with the
smallest safe change → run regression and security checks → resume
gradually.

Incident timing uses one contract: every metric carries start/end ISO
timestamps, window, denominator, source, and median beside p90. Label MTTR as
restore or resolve. MTTR restore is the chosen failure or detection timestamp
to verified service restoration; MTTR resolve is restoration to postmortem
completion. MTTD is failure start to detection; MTTA is alert to
acknowledgment; MTTI is detection to root cause; MTTC is detection to
containment; MTTv is fix to steady-state health. MTBF is mean time between
repairable failures; MTTF is expected life of non-repairable components;
MTBSI is mean time between system incidents.
Time-to-prod is verified production deployment time minus the chosen
change-start timestamp. DORA change failure rate is failed production changes
divided by all production changes. Derive SLI, SLO, SLA, error budget, and burn
rate only from service-specific sources. Do not invent targets or values for a
service that lacks them. Track false-positive, duplicate, and recurrence rates
when alert or triage data exists.

## Inherited-codebase retrospective

Taking over a repo, module, or service that predates this process — or
being asked "what was missed, and what would we build differently?" —
is a retrospective, run retroactively and slice-first:

- Pick one slice the operator cares about today (a named path,
  feature, incident, or dependency — or the hottest churn paths);
  budget it at ~15 files / 2,000 lines and cut bigger picks into
  sub-slices. A slice too big to audit in one session never finishes.
- Audit the present state with evidence — every finding carries a
  file:line pointer — and fix nothing mid-audit: edits corrupt the
  baseline.
- Reconstruct how it got there (history archaeology, decision
  inventory); every decision with no written record is itself a gap.
- Convert to a four-axis gap register — thinking, coding practice,
  missing features, technology selection — one row per gap with an
  evidence pointer, severity, effort, and status. Triage each row
  fix-forward, rewrite, or leave-documented; a wont-fix without a
  recorded reason reopens the gap.
- Execute forward through the standard loop, one row per session; the
  register is the durable state, not the conversation.
- Close by re-auditing the same perimeter and diffing against the
  baseline — gaps claimed closed must stay closed; anything
  resurfaced becomes a new row.

Register shape, artifact layout, and mid-stream resumption:
`references/brownfield-retro.md` — read it when a retrospective is
picked up.

## Cadence

- Maintenance units enter through the standard workflow
  (`docs/agent-workflow.md`): `sks-plan` cuts the unit, the board card is
  picked up by `sks-iterate`, and this skill runs it. Dependency sweeps over
  already-open renovate PRs need no plan, and land on the operator's go-ahead
  (green on the exact head, `references/renovate.md`); runtime upgrades are
  deliberate, sequential, and one component per train, issue, and ledger.
- Priority by blast radius: control plane > data > workloads > tooling.
- Before escalating a chronic red as a new summary issue, check the
  chronic-red trackers in `references/renovate.md`.

## Pitfalls

- "Merged" is not "upgraded": hosts and workloads still run the old closure.
  Compare full store paths and live digests, not version tails.
- A config-only deploy keeps the same nixpkgs version tail while the store
  hash changes, so a watcher comparing tails never observes the deploy.
- Upgrading a moving ref breaks the hash on the next fetch; pin the tag
  dereference instead.
- Closing the issue on merge leaves its running-state items unproven.
- A fleet-wide pin bump puts every host on the same closure at once: a slow
  host is contention, not a broken config.
- A persistence bind activated over a live node shadows the state it mounts
  over: on a Longhorn host the switch journal prints `Directory
  /etc/iscsi/nodes to mount over is not empty, mounting anyway`, `iscsiadm`
  then reads the persisted subtree instead of the live records, and a
  session mid-detach keeps reconnecting to the dead portal (machines
  #2018). Drain the node before a switch that touches the persistence set,
  or clean the shadowed records by hand afterwards.
- An admin bypass covers approvals and rulesets that name bypass actors,
  never a missing required status check: a required check no workflow
  emits on PRs makes the PR unmergeable — escalate as an issue, do not
  retry.
- "All comments must be resolved" can be your OWN `learning:` inline notes
  from a prior approval — resolve self-authored threads (the mutation:
  `references/renovate.md`), never a foreign reviewer's.
- Renovate re-creates a PR on the same branch within minutes of a merge:
  check for an open PR on the branch before any branch teardown.
- A stateful-DB major renders green, automerges, then crashloops the live
  pod: the PVC holds the old-major data dir (manifests #3528, postgres
  17→19). After merging any stateful-DB major, read the pod; recovery is a
  revert-pin PR of the previous digest, and close the renovate major
  pointing at the migration issue so it cannot automerge again.
- A crashlooping pod stalls the statefulset RollingUpdate: the STS spec
  shows the reverted image but the pod keeps the bad one — `kubectl delete
  pod` to force the recreated spec, then Flux goes Ready on its own.

## Verification

```bash
comin status && readlink /run/current-system      # on the host, after merge
kubectl get nodes -o wide && kubectl rollout status deploy/<name> -n <ns>
```

The PR's checks read green on the exact head (the read and its quirks:
`references/renovate.md`).

Report states: component, lane, issue and PR links, the validated
running-state evidence, rollback target, board card state.

## Memory loop

In memory-equipped environments, close the loop around the report:
`honcho_search "renovate sweep"` and `honcho_context` before reporting
reuse recurring context (PRs reported in previous runs and why they are
stuck, repos with known renovate CI quirks); `honcho_conclude` after it
records one line per durable lesson. Memory-less environments skip this
section.

## See also

- `sks-converge` `references/watch.md` — bounded watch for landing waits; the
  script polls, the runner discharges.
- `sks-harness` — environment and harness facts, tool choice; read it first.
- `docs/agent-workflow.md` — the standard workflow map this skill plugs
  into.
- `sks-plan` / `sks-iterate` — the plan plane and the loop that picks
  maintenance units off the board.
- `references/renovate.md` — the dependency pass, fleet landing
  mechanics, gh CLI quirks, known red classes, chronic-red trackers.
- `references/flake-input-bump.md` — deploy a merged fix through a
  consumer's flake-input pin.
- `sks-issue`, `sks-pr`, `sks-land` — the train each phase delegates to.
- `sks-doc` — docs and lessons, recorded when the train closes.
- `sks-project` — the tracking surface the phases mirror.
- `sks-audit` — the surface that finds maintenance work.
- `sks-land` `references/fastlane.md` — trivial fixes that skip the train.
- `sks-gc` — retire the worktree and branch after landing.
