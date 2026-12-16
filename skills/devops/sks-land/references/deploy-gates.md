# Deploy Gates by Landing Type

The post-merge acceptance procedure per landing type for this fleet. Read the
matching section before claiming a landing deployed — merged is a claim, the
gate runs.

## Flux-manifest landings

For manifest repos (declarative cluster state reconciled by Flux), the deploy
step is the Flux reconcile, and "recently synced" is not proof — the owning
Kustomization must report the merge commit itself:

```bash
kubectl get kustomizations.kustomize.toolkit.fluxcd.io -A
```

`Ready=True` with `Applied revision: refs/heads/main@sha1:<merge-sha>` — the
exact squash SHA from `mergeCommit.oid`. An older revision means the sync
interval hasn't fired: wait and re-check, never claim deployed.

A freshly added Kustomization (new in this landing) can read Ready=False for
many minutes even on a healthy cluster: it cannot start until every
`dependsOn` upstream re-syncs to the new main revision, and each hop burns
its own interval — the gate message names a dependency three levels up
(`dependency <ks> is not ready` → that one names another → ...) while every
dependency in the chain is healthy and merely lagging. Probe the whole
`dependsOn` chain (each upstream's Ready status + lastAppliedRevision)
before diagnosing: the wave completes on its own and needs no intervention.
Only a chain stuck well past its intervals with an upstream actually
erroring is a merged-but-not-deployed defect.

A `dependency ... is not ready` message can be **stale by seconds**: compare
the blocked Kustomization's Ready `lastTransitionTime` against the blocker's
own Ready transition:

```bash
kubectl -n flux-system get kustomization <k> -o json \
  | jq -r '.status.conditions[]
      | "\(.type)=\(.status) t=\(.lastTransitionTime)"'
```

If the blocker flipped Ready AFTER the blocked message was written, the block
already cleared — wait one sync interval, do not diagnose or force.

A Kustomization parked at `Reconciliation in progress` for minutes is its
health check waiting on a rollout: list the app's pods for a SECOND
hash-suffixed ReplicaSet and read the new pod's logs. A crash-looping new pod
while the old RS still serves is a merged-but-undeployable DEFECT, not
awaiting-deploy — the old pods serving traffic masks it, and the acceptance
gate fails there. Redact secret-shaped strings from any log you paste
(`sed -E 's/[A-Za-z0-9+/=]{32,}/<REDACTED>/g'`).

Under a read+debug-only cluster identity, the force-reconcile annotate kick is
a write and will not work — verify through pod logs, `kubectl rollout status`,
ReplicaSet names, and events; app-namespace `pods/exec` and secret reads are
also denied, so prove config delivery from the workload's own behavior, not
its mounted files.

**Secret-rotation landings have a second deploy dimension.** A rotated secret
that encrypts data at rest (e.g. authelia `storage.encryption_key`) cannot be
rotated by config alone — the app's CLI re-encryption flow must run against
the database first, or new pods fatal at startup checks while old pods keep
serving. And rotating one half of a shared credential pair (an OIDC
client_secret vs the IdP-side registration digest) breaks the dependent auth
flow for the whole window where only one side has rolled. Probe BOTH sides'
live state before reporting a rotation deployed.

Then prove the change live, not just applied: for deletions, the pruned
objects must read NotFound at their scopes (`kubectl -n <ns> get
<kind>,...` plus cluster-scope kinds); for a field/spec change, read the
live object back and grep the changed field's values
(`kubectl get <kind> <name> -n <ns> -o json | grep -o '"<field>":
*"[^"]*"' | sort -u`) — `Applied revision` proves Flux applied the
manifest, only the spec read-back proves the change is effective; for the
render itself, clone `main` fresh and `kubectl kustomize <overlay-path>`
to confirm the expected object set (count kinds, grep for deleted resource
names → 0 hits). A cheap cluster-wide sync confirmation before drilling
into per-Kustomization status: `kubectl get
gitrepositories.source.toolkit.fluxcd.io -A`
shows the stored artifact revision — if it already names the merge SHA,
every Kustomization is at or behind that same sync. The PR body's own
Post-merge section usually states the exact expected observations —
run those commands verbatim as the acceptance evidence, and tick the issue
ledger from them.

## OCI-image landings

Where the repo's deliverable is a container image (machine-config repos
building `*-oci-image` packages), the deploy step is the repo's Release
workflow on `main`, not a rebuild. After the merge, resolve the Release run
whose head is the merge commit
(`gh run list -R "$R" --workflow Release --branch main --limit 1 --json
databaseId,status,conclusion`) — a run still `in_progress` on the merge SHA
means merged-but-not-shipped: report the landing as awaiting deploy, never
complete. Confirm the push actually landed by listing the image tags with an
anonymous pull token:

```bash
TOK=$(curl -s \
  "https://ghcr.io/token?scope=repository:<org>/<repo>/<image>:pull" \
  | sed -n 's/.*"token":"\([^"]*\)".*/\1/p')
curl -s -H "Authorization: Bearer $TOK" \
  "https://ghcr.io/v2/<org>/<repo>/<image>/tags/list"
```

The new tag carries the merge SHA's `git describe` form; a tag list whose
newest entries predate the merge SHA proves the release hasn't shipped yet.
Watch the Release run in a background terminal with notify — a long
`gh run watch` foreground eats the terminal timeout cap and returns nothing.
The tip run's headSha may already be a LATER commit if another landing
followed yours — a run green or in progress on a descendant of the merge
SHA still ships the landing; only a red run, or one stuck in progress on
the merge SHA itself, means merged-but-not-shipped.

The ghcr repository name is NOT the nix package name — `automata-oci-image`
publishes as `ghcr.io/<org>/<repo>/automata`, and a pull token scoped to the
package name answers `DENIED: invalid token`, which reads like an auth
problem but is a wrong-name problem. Resolve the real image name from the
consumer manifest before probing tags: the kustomization `images:` block's
`newName:` in the consuming app's `base/kustomization.yaml` (the pin itself
lives there as `newTag: <describe>@sha256:<digest>`).

**A published image is still not live when a VM consumes it via a pinned
containerDisk.** The deploy chain continues past the Release: manifests
pin-bump PR → merge → VM restart. Probe whether the bump exists before
reporting acceptance (`gh pr list -R <org>/<manifests> --state open --json
number,title` grepped for the image name; for merged history use
`gh search prs --merged` — `--state` only accepts `open|closed`). No bump PR
means the landing is merged-and-published-but-not-live: name the bump as the
outstanding deploy step, never claim acceptance. Prove what the running
guest actually serves from inside it: `systemctl show <unit> -p
ExecMainStartTimestamp` older than `mergedAt` means the pre-merge image
still runs, and the rendered feature dirs (the plugin/config paths the
change was supposed to populate) are the ground truth of which revision is
live.

**When the consuming VM goes ssh-dark and its route answers 503 right after
the bump lands, read the swap from a rke2 server node before classifying a
fault** — the guest is rebooting into the new disk and its tailscale has not
re-handshook yet: `KUBECONFIG=/etc/rancher/rke2/rke2.yaml
/var/lib/rancher/rke2/bin/kubectl get vmi,vm -A` shows the NEW VMI (age in
minutes, `virt-launcher` pod Running) beside the long-lived VM object, and
the owning flux Kustomization reads `ReconciliationSucceeded` on the bump
revision. ssh-dark plus 503 in that window is boot-in-progress, not a deploy
defect — keep the watcher polling and run the acceptance battery only once
ssh answers. The published tag may also carry a `-dirty` describe suffix
when the Release workspace held local state: harmless, since the digest pin
is what consumes.

**Prove which image the VM booted from the VMI spec's digest, never from
inside the guest.** The guest's `readlink /run/current-system` version string
embeds the *nixpkgs* rev, not the machines sha, so it cannot identify the
landed build; a VMI recreate also proves nothing on its own — a KubeVirt
operator upgrade recreates VMIs too, so only the digest distinguishes your
roll from someone else's restart. Read the booted disk directly:

```bash
KUBECONFIG=/etc/rancher/rke2/rke2.yaml /var/lib/rancher/rke2/bin/kubectl \
  get vmi <name> -n <ns> -o jsonpath='{range .spec.volumes[*]}{.name}={.containerDisk.image}{end}'
```

The digest must equal the one the pin bump carries. When the new image moves
the backend listener port, grep the OLD port across the app tree and move
every exposure surface in one change — Service port, VMI named-port table,
HTTPRoute backendRef, overlay JSON patches, README — while netpol entries
referencing the port by NAME need nothing; a route left on the old port
answers 503 with the backend perfectly healthy, which reads like a deploy
defect when it is a route defect. Close the chain with the public probe
(`curl -sIL`, following redirects — the app's own auth redirect under its
real server header is acceptance evidence), then re-read the tracked
route-move issue's live state before claiming it discharged: a `Closes #N`
keyword does not always fire on a queue squash, so close deliberately with
the verification comment instead of assuming the merge closed it.

**A re-imaged VM re-registers on tailscale as a NEW node.** The fresh image
joins the tailnet under a suffixed name (`<host>-1`) while the MagicDNS
record for the old name still resolves to the dead pre-swap identity — ssh to
the hostname times out forever after the guest is fully up. Read
`tailscale status` for the suffixed sibling and probe the new node's
tailscale IP directly; record the new identity in the acceptance evidence.
And never read a hostname hit in `tailscale status` as "online" — offline
records list there too, so gate on the `last seen` marker, not on line
presence.

## Tag-pinned dashboard landings

Where the repo's deliverable is raw dashboard JSON consumed via a release
tag pinned in a consumer CR `spec.url` (Grafana `GrafanaDashboard`), the
deploy step is a tag on the squash sha plus the pin bump:

```bash
gh api -X POST repos/<org>/<repo>/git/refs \
  -f ref="refs/tags/vX.Y.Z" -f sha="<merge-sha>"
curl -s "https://raw.githubusercontent.com/<org>/<repo>/vX.Y.Z/<path>.json" \
  | grep -c "<sentinel panel title>"
```

Tags are lightweight, one per merge — read the repo's tag history to confirm
the next version. Before opening a pin-bump PR in the consumer yourself, grep
the consumer's renovate config for a regex manager covering the pin file
(`matchStrings` on the CR yaml's `url:` line) — when Renovate owns the pin,
the tag cut IS the deploy step and the bump PR arrives automatically; opening
your own competes with it. Offer the operator the choice (manual bump now vs
Renovate's next run). Acceptance is bump merge + Flux reconcile + Grafana
operator resync, never the tag: the live CR still pins the old tag until the
bump lands, so leave the issue open and report awaiting-deploy.

## Comin-managed fleet hosts

For machine-config repos, EVERY comin-managed fleet host — sd-card ARM boards
and x86 cluster nodes alike — deploys by pulling `main` itself; there is
no rebuild to run.
The deploy gate is a read of each host's comin state:

```bash
ssh root@<host> '/run/current-system/sw/bin/comin status'
```

Never probe for a unit with `systemctl is-active` when the claim is absence —
modern comin is a single `comin.service` (so `is-active comin-deployer` /
`comin-builder` probes nothing real), and `is-active` prints a misleading
`inactive` for a unit that does not exist, making a healthy host look stopped
AND making a removed unit look merely stopped. An acceptance box demanding a
unit "not found" is provable only with `systemctl status` (which prints
`Unit X could not be found.`); `is-active` cannot distinguish the two. If
systemctl must be used at all, list first:
`systemctl list-units --all | grep comin`.

Deployed means the Builder's generation Commit ID is the merge SHA (or a
newer `github/main` commit) AND the Deployer shows a recent `Deployment
succeeded` — a Fetcher that fetched minutes ago proves only network, and
`Evaluation succeeded` with `Build failed` means the change is not live.
**The Deployer's Commit ID is the only repo-rev evidence**: the generation
name in `readlink /run/current-system` embeds the *nixpkgs* rev and does not
change across config-only landings, and `comin status` prints `Commit ID`
lines under Fetcher, Builder AND Deployer — isolate the Deployer's with
`sed -n '/Deployer/,$p' | grep -m1 'Commit ID'`; a bare `grep -m1` reads the
Fetcher's and reports a fetched-but-undeployed host as deployed. Anchor the
sed range to the section headers as your comin build prints them — header
indentation has been observed both ways (two spaces on this fleet's build,
one leading space upstream), so match the LIVE output, never a canonical
form:

```text
sed -n '/^  Builder/,/^  Deployer/p' | grep -m1 'Commit ID'
sed -n '/^ Builder/,/^ Deployer/p'  | grep -m1 'Commit ID'
```

The second isolates the Builder's sha on an upstream build. A
header-tracking filter keyed on the wrong indentation never starts and
collapses every section into one — silently swapping the two shas.
For a multi-node roll, launch ONE bounded background watcher (per-node ssh
poll of the Deployer Commit ID, notify on all-deployed/timeout) and do the
independent post-merge steps (wiki sync, ledger reads) while it runs —
sequential per-node foreground polling just burns the terminal window.
**A no-op switch leaves the Deployer Commit ID behind while the host IS
updated**: when the new commit renders a byte-identical system config (e.g. a
pin bump of an input that doesn't affect that host's config), comin builds the
generation, the switch is a no-op, and the Deployer section keeps printing the
PREVIOUS Commit ID — the watcher reads it as undeployed forever. The proof of
deploy is outpath identity: compare the Builder's built `Outpath` against
`readlink /run/current-system` — equal means the live system IS the generation
built from the merge sha, deployed in substance. Classify per host:
Deployer sha == merge sha (real switch), or built Outpath == live Outpath
(no-op, deployed), or `Build failed`/stale eval (real gap).

**A newer Deployer Commit ID satisfies the gate when it SUPERSEDES the
merge sha** — comin keeps building every landing that follows, so the gate
rarely observes the exact merge sha. Settle it clone-free with the compare
API (`gh api repos/<org>/<repo>/compare/<merge-sha>...<observed-sha>`):
`behind_by: 0` means the observed commit contains the merge (deployed in
substance); `behind_by >= 1` means the host still builds pre-merge config.
Never wait on literal sha equality.

**comin never retries a failed generation and a wedged builder ignores newer
fetched commits**, so `Build failed` on an old commit means the host is stuck
and will NOT self-heal when main moves: merged-but-not-deployed, report as a
defect with the stuck commit, never a completed acceptance. Cross-check the
stuck state against the host's disk pressure (`df -h /nix`) — full nix stores
are a common builder-failure cause worth citing in the defect.

**Builder holding the target commit while the Deployer lags behind is a
deploy window, not a wedge, when the pipeline is live.** Read
`journalctl -u comin --since '1 hour ago' --no-pager` (filter out the
`ignoring substitute` noise) for `generation is evaluating` / `build of
generation … is starting` / `deployment` lines before classifying the
divergence: under `deploy_confirmer: mode: without` comin switches
automatically once the build lands, so there is no manual step to take —
hand the operator a manual `nixos-rebuild switch` only when the journal
shows NO active build or deploy lines and the builder has been idle past
its retry timer. A manual switch while comin's own deploy confirmer runs
craces two writers on the system profile.

**Substituter-distrust warnings in the journal are the OLD generation
still running, not a failed trust fix.** After a landing that fixes nix
trust config (`trusted-public-keys`), the comin journal fills with
`ignoring substitute … not signed by any of the keys in
'trusted-public-keys'` until the fixed generation itself switches — the
builder subprocess inherits the RUNNING generation's nix.conf. Read the
warnings as deploy-pending evidence, never as proof the fix failed or
that builds are still wedged. The journal also RETAINS these lines after
the fixed generation has switched (or its build has failed): they are
history, not current state — judge the deploy from the current build and
deployment lines, not from a warning's presence alone.

**The PR body's deploy instructions are a pre-merge claim, not current
state.** Before executing any manual step a merged PR prescribes (manual
build+switch, per-host restart), re-read the hosts' live comin state —
the blocking fault the body cites may already be fixed by a sibling
landing that merged meanwhile, making the manual step obsolete.

When the target host is itself unreachable (e.g. tailnet-offline and LAN
ssh refused), the deploy gate becomes an external watcher: a bounded
background loop polling the host's reappearance signal (`tailscale status`
flipping away from `offline`) with notify-on-exit, and the wedged-comin
recovery is an operator host-side step — hand over the exact commands
(`journalctl -u comin`, manual `nixos-rebuild switch` from main, restart of
the sops-gated unit) and log them on the owning issue; a merge with no
watcher-confirmed reappear is merged-but-not-deployed, never acceptance.

When the merged change surfaces as cluster workload state (CNI/controller
resources, HelmChartConfig-driven specs), the acceptance readback is the live
object, not comin status: `kubectl -n <ns> get ds <x> -o jsonpath` over the
containers' `resources` (plus the owning `helmchartconfig -A` listing). An
empty/missing field minutes after the merge means comin has not rolled the new
generation yet — report awaiting-deploy with the probe timestamp and offer a
re-probe, never a completed acceptance and never a defect (it becomes one only
if it stays unrolled past a plausible roll window).

## Machine-config DNS changes — probe the cluster resolver

For machine-config changes to cluster DNS (CoreDNS zones, rewrites), probe
the cluster resolver DIRECTLY: `host <name> <clusterIP>` — `dig` is often
absent on fleet images, and `host` takes the server as its second
argument. The unit's own resolver path is MagicDNS (`100.100.100.100`), so
an unqualified lookup answers tailnet-wide and proves nothing about whether
the cluster CoreDNS change propagated. RKE2 CoreDNS is
`service/rke2-coredns-rke2-coredns` in `kube-system`, not `coredns` — a
naive `kubectl get svc coredns` 404 is a wrong name, not missing DNS.

For egress fixes, add a TLS probe as the acceptance evidence:
`curl -sk --resolve <name>:443:<vip> -o /dev/null -w '%{http_code}'` — any
HTTP status (even 404) proves 443 answers; connection-refused proves the
fix did not land. A TLS `alert 80` after successful resolution is neither:
it is SNI dispatch rejecting the name — egress proxies accept only their
own ts.net names (see `tailscale-k8s-egress`) — report the SNI gap, not a
dead fix. Compare answered VIPs against the PR body's dry-run
values but tolerate drift: a different ClusterIP than predicted is expected
when the egress StatefulSet recreated (VIPs follow it); a pod IP
(`10.244.x`) answered by the cluster resolver means the poisoned record
survived — that is a failed acceptance, not a stale probe.

## Darwin fleet hosts

When the change's target host is a macOS fleet node, automata cannot verify
the deploy: tailscale SSH refuses its key for both root and the primary user
("Too many authentication failures" is an auth rejection, not downtime — the
host is alive if its metrics flow). Do not loop on ssh variants. Record the
host-side verification as the outstanding operator step in the landing
report, naming the exact observable to check on the host — merged-but-unverified
from this vantage, never claimed deployed.

## Skill-catalog landings

The wiki-surface call on a catalog landing: the skills wiki documents the
catalog's ARCHITECTURE (families, loading model, profiles), so a PR that
only edits content inside existing reference files has no wiki surface —
SKIP with that reason recorded; only structural changes (new family, new
skill, changed loading model) touch those pages.

The catalog's own publish step is the first deploy evidence: resolve the
Release run on the merge commit with
`gh run list -R <org>/<repo> --commit <merge-sha> --json name,status,conclusion`
— a green Release there means the published artifact carries the landing; a
red or missing Release run is merged-but-not-shipped, report it as a defect.
What the local fleet sees is a separate question — before claiming a skill-repo
landing is deployed, check where the local
skills actually live: grep the installed body under `$HERMES_HOME/skills/`
and confirm the skill is tap-tracked. Skills served from the nix store
catalog are not tap-installed — `hermes skills update` answers "No updates
available" (even with `--force`) and the resync lands via the next nix
rebuild, not a tap pull. A store-served skill has NO directory under
`$HERMES_HOME/skills/` even though `hermes skills list` still shows it
(source `local`) — the missing directory is the store serving it, not a
resync gap to fill with a manual copy; verify content in the nix store and
report the flake pin bump + rebuild as the deploy path. The store root is the
`skill_dir` path `skill_view` returns for any catalog skill
(`/nix/store/<hash>-skills/`); prove staleness by diff, not guess — fetch the
landed file via the contents API at the merge SHA (`?ref=<merge-sha>`, strip
newlines before `base64 -d`) and `diff -q` it against the store path; a diff
means the store still carries pre-merge content, which IS the pin-bump
evidence for the report. When the PR bumped the skill's `version:` field, the
cheap first probe is the version grep alone — `grep -m1 '^version:'` on the
store SKILL.md vs the landed version read from the contents API at the merge
SHA; a mismatch is complete pin-staleness evidence and the full diff is only
needed when the version did not change. Resolve the landed file's path from the
merge commit's changed-file list (`gh api repos/<org>/<repo>/commits/<merge-sha>
--jq '.files[].filename'`) — the catalog's category dirs do not necessarily
match the skill's family name or the PR body's wording, and a guessed path 404s:
the contents API pipes its error JSON into `base64 -d` which dies with `invalid
input`, reading like an encoding problem when it is a wrong path. On a PR that
DELETES a skill there is no landed file
to diff — the staleness evidence is the deleted skill's directory still
present under the store root (`find /nix/store/<hash>-skills -name <skill>`).
`hermes skills update` takes exactly ONE skill name
per call — passing several dies with "unrecognized arguments"; loop it per
skill. A tap listed in `hermes skills tap list` can still track nothing: "No
updates available" is never proof of freshness — grep the installed body for
a sentinel unique to the landed change before believing it. Verify the store
copy's content as evidence, then
report the rebuild as the deploy path — never loop on the tap command or
claim resync completed. `hermes skills check` answering "No hub-installed
skills to check" is the proof the tap path tracks nothing at all — a silent
no-op, never "already up to date".

When the profile's `$HERMES_HOME/skills/` copy is the live load path and the
tap is a no-op, manual copy from the landed commit is the working resync:
`git -C <catalog-checkout> archive <merge-sha> skills/<s> | tar -x -C
<scratch>` then `cp -r <scratch>/skills/<s> $HERMES_HOME/skills/` — `archive`
pins the exact landed content regardless of how stale the checkout's HEAD
is. Verify by grepping the installed body for a sentinel string unique to the
change and running the installed copy's own `--self-check` script; a bare
`cp -r` of a stale checkout copies the old body and proves nothing.

A tap whose Path points at a LOCAL checkout is only as fresh as that
checkout's HEAD — `hermes skills update` reads the checkout, not GitHub, so a
detached or stale HEAD makes it answer "No updates available" while the merge
sits un-fetched on origin. Before any resync, fast-forward the checkout
(`git fetch origin main` then `git merge --ff-only FETCH_HEAD`; `git reset
--hard` is approval-BLOCKED unattended, and a clean tree makes `--ff-only`
always safe) and prove freshness with `git merge-base --is-ancestor
<merge-sha> HEAD` — a non-zero exit means the landed commit is not in the
resync source yet. A skill whose `hermes skills list` SOURCE column reads
`local` is never refreshed by the update command at all — expect "No updates
available", go straight to the manual copy, and settle success with
`diff -r <repo-copy> $HERMES_HOME/skills/<s>` reading empty plus the installed
`version:` bumped. A post-merge resync to a LOCAL `main` can also lag the
remote by one fetch: the checkout's `main` is a local ref — `git show
main:<file>` serves pre-merge content until `git fetch`/`jj git fetch`
runs, so refresh the ref before any resync or staleness diff built on it.

The fleet's other deploy path is the **flake pin**: consuming repos lock
any pinned repo (skills catalog, identities modules, ...) as a flake
input, so a merged PR there is invisible to the fleet until a pin-bump PR
lands in each consumer and the consumer rebuilds. Prove the gap rather than
assuming it — read the locked rev from the consumer's lockfile
(`git show origin/main:flake.lock | grep -B4 -A6 '"repo": "skills"'`; flake.lock
keeps `owner` and `repo` as separate keys, so grep the repo name, not
`owner/repo`), clone-free when no checkout is at hand
(`gh api repos/<consumer>/contents/flake.lock --jq .content | tr -d '\n' |
base64 -d`
then grep the same way), then compare against the pinned repo's `main`:
`gh api repos/<org>/<repo>/compare/<locked-rev>...main` —
`jq '.status + " " + (.ahead_by|tostring)'`.
`ahead` with a non-zero count is merged-but-not-deployed: report the pin bump
as the outstanding deploy step, never a completed acceptance. Before naming
the bump as outstanding, probe the consumer for an already-open bump PR
(`gh pr list -R <consumer> --state open --json number,title` grepped for the
pinned repo name) — an existing bump means the deploy is already in flight and
the landing is awaiting-merge, not awaiting-action; no bump means offering to
open one is the correct closing question. When
opening the bump yourself: `nix flake lock --update-input <input>` (terminal
tool only on this fleet), pair the lock bump with the consuming change in
ONE commit, and re-run the consumer's eval through the real lock before
pushing — that eval proves the merged option is visible without any
override.

## Bot / tool-config landings

When the merged change is configuration for an external hosted tool
(renovate/Mend config, bot settings, workflow-level knobs the tool reads at
run time), there is no deploy to run — the change goes live on the tool's next
execution. The acceptance evidence is the next tool-produced run, not the
merge: a red tool check still sitting on pre-existing PRs (e.g.
`renovate/artifacts` fail on an open bump PR) is STALE state from before the
merge, not a regression of the landed change — never report it as a failed
acceptance, and never re-run the tool's check to "verify". State the pending
next-run window in the landing report and route the final ledger boxes ("next X
lands green") to a follow-up watch or sweep instead of forcing them at merge
time.

## Docs-only landings

When the merged change is pure documentation (a `docs/` page, README, runbook),
there is no deploy to run — the acceptance surface is the landed doc itself.
Prove it: read the page back from the contents API at the merge SHA and check
every claim it makes against the live source it documents (the config file or
module it describes, read at `main` — grep for the strings the doc says are
absent/present), plus the wiki sync read-back when the wiki mirrors the page.
When the landed doc is an index or map (a root README table linking per-app
paths, a docs sidebar), a content read-back proves only that the page
rendered — extract every relative link target and assert each exists in the
landed tree (`gh api repos/<R>/git/trees/<merge-sha>?recursive=1` and match
the paths); a rendered page silently serves dead links, and "links resolve to
tracked paths" claimed in the PR body is a claim to re-verify, not evidence.
Name that verified surface as the deployed state in the acceptance request;
never leave the deploy gate blank or hand-waved on a docs landing.

When the landed doc is a line-anchored citation map (claims cite `line <N>`
into a source file), sweep **every** citation against the live source at
`main`, not just the issue's spot-check list — the spot-checks can all pass
while citations elsewhere drifted, because an insertion upstream of them
shifts every line below. Extract the citations with a regex over the doc and
print each cited source line beside its citing sentence in one scratch `.py`,
then read every pair for semantic agreement — a line number that merely falls
in range proves nothing. Drift found post-merge is a follow-up PR carrying
only the re-anchor delta; leave the ledger item that demands full citation
agreement unchecked until that PR lands, and record the exact bad citations
in the ledger text so the next sweep inherits the finding instead of
re-deriving it.

## Reconcile scratch cluster objects before flux apply

When a merged PR codifies objects applied by hand during investigation,
delete the scratch versions so the declared ones can claim their identity:
a probe Service holding a static `clusterIP` blocks the declared Service
with a duplicate-allocation rejection, and a same-name object with a
divergent spec fights the reconciler. Nothing reads the probe objects once
the declaration lands.
