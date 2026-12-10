# Known Noise and Systemic Failure Signatures

Dated catalog of notification-sweep noise classes and known-red CI
signatures for the shikanime orgs. A new thread matching a signature here
gets marked read with no report bullet; report a known systemic failure at
most once per NEW failing commit/head, never per PR or re-run. Re-measure
before trusting a stale entry — signatures here carry their verification
date.

## Systemic CI failures (report once per new failing commit, never per PR)

- **renovate/artifacts "Artifact file update failure"** (manifests, machines,
  enhancements — org-wide pattern): root cause is
  `.github/renovate.json` `postUpgradeTasks` (`nix fmt`,
  `installTools: {nix: {}}`, no `allowedCommands`) so the task cannot run.
  Since the `Landing protections` phantom `required_status_checks` fix
  (shikanime-labs/.github#26, 2026-11-07) a red `renovate/artifacts` alone
  is NOT merge-blocking — do not report it as a blocker. Check
  `.github/renovate.json` per repo before treating a new repo's artifact
  failure as novel.
- **tailscale-gateway allowedCommands variants:** post-upgrade command
  refused → stale go.sum → `missing go.sum entry` on nix Checks while main
  is green (#110); or treefmt failure `formatted N files (M changed)` +
  `failed to finalise formatting` on the bump (#106). Same one-time
  `postUpgradeTasks.allowedCommands` fix; cascading nix-check red is
  downstream noise.
- **tailscale-gateway Go-toolchain chain:** sandboxed treefmt tries
  `go: download go1.27.3` → proxy DNS refused under `GOTOOLCHAIN: local`;
  a renovate merge bumped go.mod past the go the flake/devlib devShell
  ships, so every nix+skaffold job dies in `devlib:go:vendor`. Human-gated
  (devlib/flake go bump or GOTOOLCHAIN policy). The ko-builder
  `go: invalid package ""` signature was FIXED by #111 (merged
  2026-11-25, run 71 green); treat future main ci_activity failures as NEW
  unless they match a catalogued signature.
- **nixpkgs-age pre-commit gate (max 30d):** `checks.x86_64-linux.pre-commit`
  fails "the nixpkgs input is N days old (max recommended 30)" on main AND
  branches identically once flake.lock passes 30d (confirmed manifests and
  dashboards). Compute age = now − flake.lock nixpkgs lastModified before
  calling it novel; one human-gated bullet per repo (needs a deliberate
  `nix flake update` landing), never per PR.
- **machines toplevel CI-cache builds:** `Integration` fails newly-exposed
  `<host>-toplevel` jobs with "no substituter that can build it"
  (hermes-agent/obstore/steam closures the fleet cachix does not hold) —
  human-gated (push paths to cachix or `--fallback` policy).
- **machines lock-maintenance patch-hunk rejection:** `nix / Packages`
  fails ~19 toplevel jobs with `Cannot build patchelf-0.15.2` +
  `Hunk #N FAILED ... .rej` — the lock bump moves nixpkgs under a source
  patch; report once per NEW lock-maintenance head.
- **machines main Release llama-cpp aarch64 timeout:** checkPhase ctest
  dies at `test-recurrent-state-rollback` / `test-save-load-state` (1500s
  cap, QEMU runner too slow); sibling signature: cachix nar download flake
  → "no substituter ... try '--fallback'" (network flake class, a re-run
  may clear it). Report once per NEW failing main commit.
- **shikanime-x/enhancements Triage workflow missing OPERATOR_APP_ID:**
  `client-id input must be set` then anonymous checkout of a private repo
  fails every PR identically; human-gated (provision the var + secret).
  Same repo carries the broken renovate `postUpgradeTasks` shape too, and
  its renovate `review_requested` can name yorha-operator directly — still
  human-only, the sweep never approves.
- **websites Workers Builds branch-vs-main divergence:** links/fade/reiya/
  www/accounts fail on PR heads while green on main — systemic branch-build
  misconfig; do not hold or report a websites PR on these.

## Noise classes (mark read, no reply, no bullet)

- **assign on already-closed issues:** batch-closes fire `assign` echoes on
  stale assignments; check `state` on the thread detail first. VARIANT: if
  the LAST comment's created_at postdates `closed_at` it is not an echo —
  a closed-as-completed issue reporting the problem recurring is a
  state-mismatch worth one bullet (never reopen during a sweep).
- **assign echo from own triage on open renovate PRs:** prior sks-triage
  set `dependencies` + assignee; with green checks and only Team `core`
  requested, nothing is blocked on the agent.
- **renovate review_requested (any bump type):** GraphQL `reviewRequests`
  shows the request is on Team `core`, never the agent — human-only; mark
  read silently, do not fetch diffs. A red `renovate/artifacts` on them is
  the known non-blocker; a nix-Checks failure is usually flaky — check
  once, report only if it persists across runs.
- **CodeRabbit echoes on own PRs:** draft "Draft PR not reviewed" and
  skip-review summaries re-fire `reason: author` on the author — do not
  fetch the diff, do not reply. `state_change` on an already-MERGED own PR
  is bookkeeping.
- **own fastlane report self-echo:** newest comment is yorha-operator's OWN
  fastlane/triage report; GitHub auto-marks such threads read once acted
  on — no PATCH, no reply, no bullet.
- **own merged/assign echoes during dev bursts:** read
  `state`/`merged` on the PR detail first — merged own-PR echoes are noise.
  A `review_requested` on an ALREADY MERGED PR (request fired seconds after
  merge) is a bookkeeping echo.
- **re-requested review on already-verified head:** compare the
  notification's head sha against the sha cited in yorha-operator's newest
  review — same sha + no newer comments = duplicate request, mark read, no
  re-verification comment. The blocking gate on cloud-pi-native/console
  PRs is the human maintainer's CHANGES_REQUESTED — human-only, one
  bullet at most.
- **cloud-pi-native console release-management bookkeeping:** "Milestone
  corrigé" notes and requalification echoes on cloud-pi-native ledgers are
  outside the reply identity — mark read.
- **sibling PRs closed-unmerged within seconds = deliberate abandonment:**
  cluster-closes of same-topic PRs by the operator are a decision, not an
  accident — report once as human-gated (work now unlanded), never re-file
  or reopen during a sweep.
- **mention where the operator already answered the pending decision**
  ("ok sure, then C") is not reply-worthy but IS report-worthy — surface it
  as the run's headline item for the dev loop.

## Sweep-run transients

- The sweep cron itself can die with provider errors (`HTTP 422 unknown
  variant 'thinking'`, `HTTP 402 Insufficient Balance`) — not a queue/API
  problem; the next run re-sweeps cleanly because unread threads persist
  until marked read. Just re-walk the queue.
- api.github.com DNS on automata blinks intermittently (NXDOMAIN ~2 min,
  several blinks per run possible). Wrap every gh call in a retry loop
  (`for i in $(seq 1 6); do ... && break; sleep 30; done`); on "Could not
  resolve host" never conclude the queue is empty.
