# Terraform Provider Lock Bumps

Read from `references/dependency-bumps.md` when the diff moves
`.terraform.lock.hcl`. Step numbers are the ones of that file.

**2g — Terraform/OpenTofu provider lock bumps, `.terraform.lock.hcl`.** The
provider block carries two hash kinds: `zh:` entries are the plain sha256 of
each platform zip in the provider's official release — those are the verifiable
set; `h1:` entries are dirhash-of-extracted-tree and cannot be checked without
unpacking the zips. Prove the lock pins genuine upstream artifacts by fetching
the official SHA256SUMS flat file,
`https://releases.hashicorp.com/<provider>/<ver>/<provider>_<ver>_SHA256SUMS`,
one `sha256 filename` per line, and comparing the zh set against the `.zip`
lines' shasums — full match is the terraform analogue of the sum.golang.org
check. The releases *API* JSON, `api.releases.hashicorp.com/v1/releases/...`,
lists build URLs but NO shasums — fetch the flat SUMS file, not the API. A lock
naming `registry.opentofu.org` is still verified this way: the OpenTofu registry
mirrors the same zips. Scope the zh extraction to the bumped provider's block
only — a lock holds several provider blocks and a whole-file regex pulls in the
others' hashes and reports every foreign one as MISSING.

The release notes' breaking changes are the checklist, same rule as 2f's
(`references/dependency-bumps-actions.md`) major jump: grep the repo's `.tf`
files at head for the resource types each breaking item touches, cockpit tokens,
k8s pool upgrade policies, etc.. A provider declared in `required_providers` but
with zero resources of the affected kinds anywhere in the tree cannot be bitten
— name the grepped resource types and the zero-hit result in the verdict body so
the approve reads as verified, not assumed. Confirm the new version satisfies
the manifest's `~>` constraint too, cheap, and it catches a misfiled lock.
