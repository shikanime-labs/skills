# Cloud-pi-native Conventions

cloud-pi-native repos do NOT track the nixpkgs release calendar, even where
a repo roots a `flake.nix`:

- Work tracks the org-owned "Socle" project (project 2, owner
  `cloud-pi-native`) — card mechanics belong to `sks-project`.
- Milestones are semver per repo: bug → highest open patch on the current
  minor (max `Z`); enhancement → next minor/major. The patch milestone is
  the release-patch procedure documented in the cloud-pi-native release notes process.
- Release alignment is a shikanime-org concern only; a request to
  release-align a cloud-pi-native repo is redirected here, not executed.
- Milestone creation (and any milestone edit) on a cpn repo requires the
  triage/push rights `yorha-operator` lacks: it runs under the
  `shikanime` identity. Under the blocked identity the milestone stays a
  derived value in the report, never an attempted write.
