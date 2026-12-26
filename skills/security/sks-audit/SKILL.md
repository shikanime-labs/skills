---
name: sks-audit
description: >-
  Use when auditing fleet or org health: security alerts, redteam, CI failures,
  alerting, Flux readiness, k8s events, SDLC efficiency, source-code audits —
  dedup, file findings, fastlane fixes.
version: 1.16.3
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: direct
    depends_on:
      - sks-adversarial
      - sks-edit
      - sks-fastlane
      - sks-issue
      - sks-sweep
      - sks-task
      - sks-triage
  hermes:
    tags:
      - audit
      - triage
      - security
      - github
      - kubernetes
      - flux
      - monitoring
    related_skills:
      - sks-adversarial
      - sks-edit
      - sks-fastlane
      - sks-harness
      - sks-issue
      - sks-maintenance
      - sks-schedule
      - sks-sweep
      - sks-task
      - sks-triage
platforms:
  - linux
  - macos
  - windows
---

# Audit

Read a fleet or org surface, dedup against the filing repo, file uncovered
findings as issues, and fastlane small fixes. Read-only posture: an audit
never closes, dismisses, silences, acks, resolves, or re-triggers anything
— resolution is an operator decision.

Org targets (orgs in scope, filing repos, cluster context, endpoints) live
in `references/shikanime.md`; read it before the first sweep and when a
target moved. The fleet ledger — known flappers and standing gap
candidates — lives in `references/findings-ledger.md`; read it before
dedup. Live per-sweep findings and resolutions go to the operational
state dir, never into the catalogued ledger.

## When to Use

- "Is the fleet healthy?" / "audit the org": sweep one surface or all.
- A scheduled audit run names a surface from the table below.
- An advisory, an alert, or a red CI run needs dedup and a filed issue.

Don't use for: fixing the finding beyond the fastlane scope (`sks-dev`),
root-causing one defect (`sks-investigate`), or the recipe of the sweep
itself (`sks-sweep`).

## Procedure

1. **Read the surface section**, including its pitfalls and fastlane
   scope. Deepen a read you cannot trust, or a path the feeds do not
   model, in a disposable sandbox per `sks-adversarial`, fanning out
   independent trials with `sks-task`: promote findings, never the
   sandbox.

2. **Enumerate** with the surface's command and record its listed fields.
   Every section names its completion check, and a quiet read is not a
   clean surface. A vantage that answers Forbidden or BadRequest on this
   fleet is read from another vantage or declared unreadable — probe once,
   never retry-loop; a `BadRequest` names a suspect expression until one
   known-good expression (`up`) has answered on the same route and
   identity. `references/monitoring-reads.md` lists which proxies are
   dead and what works instead.

3. **Noise-filter conservatively.** Drop a class only when its section
   says so, and record the drop with its reason; an unexplained drop is a
   finding. Crashloops, probe failures, evicted pods, secret-scanning
   alerts, and cluster-level failures keep their item no matter how
   routine they look.

4. **Dedup** against the filing repo and the fleet ledger:
   list the filing repo's open issues (the read:
   `references/github.md`), matching on object identity (repo+alert,
   object+reason, namespace/name), never on message text — flapping
   sources re-file every sweep otherwise. Tracked findings are listed in
   the report, never re-filed; known flappers in
   `references/findings-ledger.md` are dropped on sight, not re-verified.

5. **File each new finding** via `sks-issue`, then `sks-triage` for
   labels and assignment. One issue per stable object, updated by later
   runs — never one issue per occurrence. Filing is capped per sweep;
   findings past the cap go on the ledger's carry-over list and are
   re-checked and filed on a later run if still live.

6. **Fastlane small fixes** in the surface's eligible scope through the
   `sks-fastlane` gate, which applies in full. Ineligible or checks
   pending leaves the PR open, never waits.

7. **Note resolutions.** Findings resolved since the last sweep are
   listed and marked resolved in the ledger; the audit closes nothing
   automatically.

8. **Memory loop.** Before reporting: honcho_search this surface's audit
   and honcho_context for recurring context (findings that recur,
   remediations in flight, known flappers), re-verifying the top open
   items instead of rediscovering them. After reporting: honcho_conclude
   one line per durable lesson.

## Surfaces

Each surface has its own topic file under `references/` — load it for
the enumerate command, completion check, pitfalls, fastlane scope, and
deep-dive references:

| Surface | Topic file |
| --- | --- |
| GitHub security alerts | `references/github.md` |
| Advisory cross-check (403 fallback) | `references/advisory-crosscheck.md` |
| Perimeter redteam | `references/redteam.md` |
| Web perimeter edge audit | `references/perimeter.md` |
| CI failures | `references/ci-failures.md` |
| Alertmanager alerts | `references/alertmanager.md` |
| Flux readiness | `references/flux.md` |
| Kubernetes warning events | `references/kubernetes-events.md` |
| Fleet host health | `references/host-health.md` |
| SDLC efficiency | `references/sdlc-efficiency.md` |
| Source-code security audit | `references/code-security.md` (routes to one `code-security-<domain>.md` guide per boundary) |
| Agent runtime and harness | `references/agent-runtime.md` |
| Resource efficiency | `references/resource-efficiency.md` |
| CronJob health | `references/cronjob-health.md` |
| Workload authentication failures | `references/workload-auth.md` |
| Reachability | `references/reachability.md` |
| TLS certificate expiry | `references/tls-expiry.md` |
| Scrape contract drift | `references/scrape-contract.md` |
| Remote-write attribution | `references/remote-write-attribution.md` |
| Inference model drift | `references/inference-models.md` |
| Sops integrity (`.enc.*` plaintext secrets) | `references/sops-integrity.md` |
| Node liveness and restart pressure | `references/node-liveness.md` |
| Stuck Terminating pods | `references/stuck-terminating.md` |

## Fleet runtime

- Proxy pins: never pin a proxy into a script or cron without a
  liveness check; strip `:8899` pins on sight and run bare.
  Detail: `references/fleet-runtime.md`.
- Dead vantages (svc-proxy Forbidden/BadRequest, org endpoints
  404): sweep per repo; a `BadRequest` is a suspect expression until
  `up` answers on that route, working vantages and fallbacks in
  `references/fleet-runtime.md` and
  `references/monitoring-reads.md`.
- Sweep-script and `gh` CLI traps (silent zero-sweeps, JSON shapes, cron
  approval blocks, secret scrubbing) and stale-branch remediation
  mechanics: `sks-sweep` `references/sweep-scripting.md`.
- KubeVirt/CDI virtualization surface (VMI Ready, virt-handler
  desired vs ready, CDI conditions, stuck DataVolumes; node-caused
  pod wedges cross-referenced, never filed): `references/kubevirt-cdi.md`.

## Pitfalls

- **A quiet read taken for a clean surface.** Forbidden, BadRequest, and 404
  come back empty through a filter. Meet the section's completion check
  before reporting a surface as clean.
- **Deduping on message text.** Flapping sources reword the same finding;
  match on object identity.
- **Resolving what you found.** Closing, silencing, or re-triggering is an
  operator decision, however obvious the fix looks.
- **Copying a secret into the finding.** Record repo, file, and field, never
  the value.

## Verification

Read each filed finding back by its object identity against the filing
repo's open issues (the search command: `references/github.md`).

Report states: surface(s) read, findings found, drops with reasons,
issues filed (links), PRs left open, resolutions since last sweep, top
open items re-verified. The ledger is updated in the same run: new tracked
findings, confirmed resolutions, and carry-over.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-issue` — issue body shape for filed findings.
- `sks-edit` `references/toolchain.md` — the staged fixture procedure the topic
  files' evals follow.
- `sks-fastlane` — the full eligibility gate referenced by step 6.
- `sks-adversarial` — disposable sandbox for uncertain reads (step 1).
- `sks-maintenance` (`references/renovate.md`) — owns renovate PR checks;
  the CI surface drops them.

## Cleanup

Resources an audit run or fixture eval leaves behind, and their
removal. Findings filed on
shikanime-labs/manifests#3329 and #3678 are records, never
cleanup targets.

### State snapshots

Each filing sweep keeps dedup state under the audit state dir —
the concrete location per harness is `references/cronjob-health.md`:
`cronjob-sweep-state.json`, `tls-expiry-sweep-state.json`,
`remote-write-attribution-sweep-state.json`, and the advisory
state file. Removing one resets dedup identity: the next run
re-files every finding as new. Delete only when the surface
itself retires.

### Sweep workdirs and clones

The advisory cross-check clones repos under its `--workdir`.
Remove the clones dir after the run (`rm -rf <workdir>`);
throwaway clones carry no state worth keeping.

### Seeded cluster objects

Fixture evals seed objects through the CP-admin vantage and
delete them in-run. An interrupted run leaves them behind —
delete by name and verify `not found`:

- TLS expiry: Certificate `pz-probe-tls-<epoch>` and its secret
  in `kube-system`.
- Remote-write attribution: probe pod `pz-probe-attr-<epoch>`
  in `kube-system`.
- CronJob health and workload auth: the test CronJobs and
  marker/crash pods the fixture procedure names, in
  `kube-system`.

### Scratch dumps

JSON dumps fetched for offline runs (scrapes, routes,
certificates, series) live in the scratch or work dir. Remove
them with the dir; they are point-in-time reads, never state.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-task` for the ledger toolset of the harness in use.
