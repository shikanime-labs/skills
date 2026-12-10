# Write-Permission Pre-Flight

Probe the account's repo role once per repo before the first write of any
sweep — role is per-repo and never inferable from the org. A repo that
mirrors or vendors an external org's content can be pull-only for the
operator even when the home org's own repos are writable, so the probe is
the *first* call of the Apply phase on every repo, including the home org.
Skipping it and probing only after the first rejection burns one failed
write per metadata class. A single-item triage is not exempt — one item
still burns one failed write per class (type, assignee, and fields each
fail independently). One call also settles the mirror question:

```bash
gh api "repos/$R" --jq '{archived, has_projects,
  triage: .permissions.triage, admin: .permissions.admin,
  parent: (.parent.full_name // "-")}'
```

**Probe `.permissions.triage` / `.permissions.admin` — NOT
`viewer_permission`.** `viewer_permission` reads null on
shikanime-labs/studio repos even where `.permissions.triage: true` and
every write class succeeds (verified 2026-10-30: all 16 gap repos
returned `viewer_permission` null while triage=true and 10/10 writes
landed). Treating a null `viewer_permission` as "no role" wrongly blocks
the entire home-org sweep. Only `.permissions.triage: false` means
read-only.

## When triage is false

*Every* metadata write class is rejected, each with a different
misleading error, so a blind run burns one failed write per field:
`--type` fails with a GraphQL `UpdateIssueIssueType` permission error,
`--add-assignee` with `ReplaceActorsForAssignable`, and the issue-field
`PUT` with a bare `403 Must have admin rights to Repository` even though
the token holds `admin:org`. Do not retry field by field and do not treat
one class's success as proof the others work. On `triage: false`: still
run Discover and Decide in full, then report the derived values as a
blocked sweep with the probe evidence and the exact ready-to-apply write
block (so a human with triage can paste it), and record the access gap
once via the memory loop so later runs don't re-probe blindly.

## Archived repos report triage:true but reject every write

`gh api repos/<R>` can return `permissions.triage: true` on an
**archived** repo while every GraphQL mutation dies with `Repository was
archived so is read-only` (`replaceActorsForAssignable`,
`addLabelsToLabelable`). The triage probe alone is not a write-permission
proof — read `archived` in the SAME probe call and skip archived repos
as blocked without burning per-class writes. Seen 2026-11-29 sweep:
apeiron, niximgs, automata, pr3098-probe-sandbox all archived with stale
untriaged items; tailscale-gateway reads `archived: false` and writes
land.

The `403 "Repository was archived so is read-only"` can also fire on a
repo that reads `archived: false` (seen on issue-dependency writes while
plain issue reads/writes succeed) — it is a per-endpoint permission mask,
not repo state. Check `archived` on the repo object once; when it is
false, report the rejection as an endpoint permission failure with the
read-back evidence and never retry-loop it.

## Issue-field writes are per-repo admin-gated — probe live

The `issue-field-values` endpoint (both `PUT` and `POST`) is admin-gated
per repo on some repos (cloud-pi-native mirrors 403), but a
`triage: true` / `admin: false` role can still land the write — verified
live on shikanime-labs/manifests and shikanime-labs/machines: the `PUT`
succeeded with `admin: false` and the read-back confirmed every value.
Never pre-emptively skip the field write because `.permissions.admin` is
false; attempt it and treat only a live 403 as a block. Field-write
capability is **per-repo and time-variant**: the same account's
`issue-field-values` PUT later landed on `shikanime-labs/manifests`
while it still 403s on cloud-pi-native mirrors. Never carry a blanket
"fields blocked" assumption across runs — probe per repo and attempt the
write.

## cloud-pi-native upstream repos are read-only

The probe (2026-11-01) returned `triage: false` on EVERY cloud-pi-native
repo the sweep touched (socle, console, documentation, helm-charts,
adr-cpin, prototype-cpin, cct-cloud-native, mock-signature-image,
console_create_user, formation-cpin-gestion-secret) — not just the
shikanime-labs mirrors. The whole cloud-pi-native sweep is a blocked
report: enumerate + probe once per repo, do not burn one failed write
per class.
shikanime-labs/studio repos all returned `triage: true, admin: false` in
that round.
