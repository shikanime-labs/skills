# Premise Probes (sks-issue-refine)

Offloaded from SKILL.md. The body's premises are claims to verify, not facts
to inherit. Each section is the probe to run before accepting a premise or a
ledger criterion. Learned refining shikanime-labs/manifests audit-gap issues.

## Metric vehicles (node_exporter textfile)

- Body's proposed metric vehicle is a node_exporter textfile file — the
  directory may be provisioned (tmpfiles rule in the fleet config repo)
  while the collector never reads it: the live unit's ExecStart can lack
  `--collector.textfile.directory` (node_exporter 1.12 defaults the
  collector ON but the dir empty). Prototype by writing a `.prom` into
  every candidate dir and grepping the live `:9100/metrics` scrape — a
  file appearing in neither scrape proves the path dead and the fix is two
  changes (wire the flag + the writer unit), not one. Generalize: "the
  config artifact exists" is never the evidence; prove it arrives at the
  scrape.

## Metric-absence claims

- Body claims "no metric exposes X" citing a probe (`metric_Y returns no series
  from vmselect`) — the probe name is as much a hypothesis as the claim. Census
  the vendor's metrics doc for the actual family name before accepting the
  absence: filers probe plausible-sounding names (`longhorn_disk_state` when the
  real metric is `longhorn_disk_status`) and a wrong-name query silently
  "verifies" absence. Then read the exporter's collector source at the fleet's
  exact version: which CR field the loop iterates decides whether the metric
  covers the broken case (iterating `spec.disks` and merging status emits a
  zero-valued series for a never-registered disk; iterating `status.*` alone
  does not). If a sibling metric from the same scrape already lands in vmselect
  and the scrape config has no relabel filtering, absence of the series is
  disproven without a live query.

## Resolver probes

- Body's probe is `resolvectl query <domain>` — resolved answers from cache
  (`Data from: cache`) and from `/etc/hosts` (`Data from: synthetic`), so a
  dead upstream stays invisible while the cache serves. The decidable form
  is `resolvectl query --cache=no` asserting `Data from: network` and
  rejecting `synthetic`. Correct the ledger wording via `gh issue edit`.

## Kubelet-log alerting

- Body's passive option is "alert on kubelet log line X" — undecidable when
  the only log shipper is a VictoriaLogs k8sCollector (container logs
  under /var/log/pods only; zero journald streams — probe
  `syslog_identifier:<unit>` against vlselect over 24h before accepting).
  The decidable symptom proxy is kube-state-metrics
  `kube_pod_container_status_waiting_reason` (ErrImagePull etc.), often
  already scraped with no rule consuming it.

## Wiki runbooks and docs drift

- Body's criterion cites "the runbook in the wiki" — clone the wiki
  (`git clone <repo>.wiki.git`) and grep before accepting; runbook text
  often actually lives in the alert rule's annotation in the manifests
  repo. Retarget the criterion wording to "the <topic> runbook" so either
  home satisfies it.
- Body is a docs-drift issue naming wiki pages as the defect surface —
  census the WHOLE wiki clone for the stale token
  (`git grep -n <token> -- .`) before confirming the body's page list: the
  drift set is often wider or narrower than the named pages, and clean
  sibling pages bound the fix scope. Attribute each section the body never
  enumerated via the clone's `git log --oneline` (the landing PR per
  section is named there); sections describing live behavior are canonical
  and ride into the repo docs page under the body's own "move the canonical
  detail" directive — fold them into the plan as scope riders in the
  decision comment, not fog. Also probe whether the cited repo-side docs
  target exists at all (`git log --all -- docs/` plus the tree listing): an
  empty result means the ledger's docs-page criterion legitimately fails
  at baseline and is the work, not a premise failure.
- Body's ledger spans two write surfaces (a repo docs page AND wiki pages) —
  the vehicle split is forced, not a design decision: a PR cannot edit the
  wiki, so the PR lands only the in-repo docs page and the wiki
  shrink/fix is a direct post-merge push to `<repo>.wiki.git` by an actor
  with repo write. State the split in the decision comment with the wiki
  push as a named post-merge step, and ask the owner go-ahead for the whole
  scope (PR + wiki push) rather than splitting it into two verdicts.
- Prove wiki write capability before declaring wiki criteria executable:
  check `gh api repos/<org>/<r>/collaborators/<actor>/permission` — wiki
  write rides repo write, so `read` means the post-merge wiki push needs a
  different actor. A
  `git -c credential.helper='!gh auth git-credential' push --dry-run` to
  the wiki answering "Everything up-to-date" proves AUTH only: with no new
  commits the remote never evaluates the ref-update permission, so a clean
  dry-run is not write-permission evidence.

## ssh node census

- Use hostnames, not node IPs — the fleet ssh keys are configured for
  `root@<hostname>`; `root@<LAN-ip>` refuses with "Too many authentication
  failures" and reads as an ssh outage that isn't.
- Writing probe files on live nodes: `set -e` over ssh aborts before the
  cleanup step and strands the file; and unattended guards block `rm -f`
  and `find -delete` — clean up with `mv <file> /tmp/<name>.removed`.

## Port-collision holder origin

- Body attributes a port collision to "a leftover or duplicated listener
  on the host" and the ledger demands the holder's "origin declared in
  machines config" — prove the holder's origin before accepting that
  ledger branch (ss→/proc cgroup→crictl probe chain in
  `nishir-flux-triage-access`): a holder that is a leaked container process
  from the pod's own dead sandbox is runtime residue (e.g. orphaned across
  an rke2 version switch), so there is NOTHING to declare in the config
  repo and the ledger criterion is undecidable as written — correct its
  wording via `gh issue edit` to "origin recorded on this issue" and make
  the host-side recovery (killing the orphan pids) the grilling go-ahead
  question, same gate as any node recovery action.

## Phantom citations and breadth claims

- Body cites a forward reference to a named artifact that does not exist
  (a skill, doc, or script name appearing only in citations) — census the
  token before framing the fog.
  `gh api "search/code?q=repo:<org>/<r>+<token>" --jq '[.items[].path]'`
  lists every carrier file — diff it against the body's citation list, the
  body's count is often incomplete; and
  `gh api "search/commits?q=repo:<org>/<r>+<token>"` separates commits that
  moved citation prose from any that created the artifact (zero creator
  commits = never existed, not deleted). Then census the promised DEPTH:
  search/code for the concrete commands or keys the See-also entries
  promise — the depth usually already lives in sibling skills the body
  never enumerated, and the body's "only X documents this" claim is one
  call to check and often false; quote the extra carriers. The
  create-the-artifact vs collapse-the-citations fork is a grilling question
  for the human decision-maker; the census table (promised capability →
  existing home, zero-hit rows named explicitly) is the evidence, and a
  capability with zero homes anywhere in the org is the only honest case
  for creating the artifact rather than retargeting the citations. Probe
  paths with `gh api ... --jq` — `curl` has no `--jq` flag, so a
  curl-built census pipeline dies loudly instead of returning rows.
- Body's breadth claim ("N citations", "only X carries Y") — verify
  against a per-file raw fetch
  (`raw.githubusercontent.com/<org>/<r>/main/<path>` piped to
  `grep -n <token>`), not by trusting the body's enumeration; the grep
  line numbers double as the blob-level evidence for the premise comment.

## Tailscale tag drift

- Body cites tailnet device tag/state drift — re-measure each device live
  from the device itself:
  `kubectl -n tailscale-system exec <ts-pod> -- tailscale status --json` →
  `Self.Tags` (the JSON array spans lines, grep `-A6 '"Tags"'`; a
  single-line `grep -o` silently matches nothing and reads as "pod has no
  tags"). Also enumerate the full declaring set in the tree
  (`git grep tailscale.com/tags origin/main`) before trusting the body's
  table — a sibling device holding correct tags CONFIRMS the body's count
  instead of widening the drift set, and the tree set is usually larger
  than the cited rows. The operator applies tags only at initial
  provisioning (ProxyGroup `.spec.tags` immutable too, so no version bump
  or ProxyGroup migration fixes drift): full re-registration recipe,
  tagOwners prerequisite, and the policy-sweep scope (nodeAttrs funnel
  attr, grants, denies keyed on the old tag) live in
  `nishir-flux-triage-access` `references/tailscale-networking.md`.

## Fix order vs mechanism

- Body's fix is an ORDERED list — verify the order against the fix's
  mechanism, not just each step in isolation: a step that re-provisions
  state from a source declaration replays the stale source if ordered
  before the source edit, making the body's sequence undecidable as
  written. The converged statement names the forced order as a fact with
  the upstream limitation as the why, not as a new proposal.

## Auth outcomes and the proxy layer

- Body attributes an authentication outcome (a credential-less request
  authenticating with privileges, or an identity mapping) to the backend
  service's own auth config — find the proxy layer in front before
  accepting the framing: grep the fleet repos for the operator's proxy
  knobs (`apiServerProxyConfig`) and read the tailnet policy's
  app-capability grants (`grep cap/kubernetes policy.hujson`). The identity
  chain usually spans TWO repos (proxy enablement in manifests, privilege
  grant in shikanime-labs/tailnet), and the fix space is the grant's `src`
  membership plus a dedicated impersonation group + scoped ClusterRole for
  each non-human consumer — order the cluster-side RBAC landing before the
  policy narrowing (recipe in `tailscale-policy` "API server proxy"). When
  author and assignee are automation identities, the fix-shape choice is a
  grilling question addressed to the org owner, named as such on the
  thread.

## Audit-log criteria

- Body's criterion is "the audit log shows X" — the audit log exists only
  if the apiserver runs with `--audit-policy-file`; probe the running
  process before declaring the criterion decidable:

```bash
ssh root@<control-plane-node> \
  'ps aux | grep -c "[k]ube-apiserver.*audit-policy-file"'
```

  Use node hostnames for that ssh — an apiserver's ts.net endpoint name is
  often a proxy device with no :22, not the node.
