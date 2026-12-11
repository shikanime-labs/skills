# Cloud-pi-native Specifics

Load when triaging a PR, issue, repo, or org item in a cloud-pi-native org
repo — overrides the shikanime defaults while the generic steps in SKILL.md
still apply.

- Default repo: `cloud-pi-native/console`.
- Artifact language: **French** for user-facing text (sweep reports,
  comments); repo values (labels, milestones, field options) stay as stored.
- Reviewer: fill-empty only — request `yorha-operator` when a PR carries
  no review request; skip when it authored the PR (GitHub 422), or when
  it is not a collaborator of the target repo — on `console` it is NOT
  one, so every reviewer request there exits 0 with an empty
  `reviewRequests` read-back. Prove collaborator status with
  `gh api repos/<R>/collaborators/<login>` before requesting; record
  the skip instead of retrying.
- Architecture decisions governing an issue live in the
  `documentation-interne-socle` repo,
  `architectural-decision-record/NNN-slug.md` (Nygard template; status
  `Proposed` still governs). On a realign request, read the latest ADR
  first: its prerequisites become `addBlockedBy` relations with a trail
  comment citing the ADR section, before any new issue is minted.
- Projects: never add draft PRs or PRs closed as "not planned" to any org
  project — abandoned work does not belong on boards.
- In this org the Development link and the Projects section are REQUIRED
  triage outputs, never skips: a PR ships with its `addCloseIssueReferences`
  link to the issue and a card on the `Socle` board (`PVT_kwDOB87hP84ARdN9`,
  project 2); an issue ships with a Socle card. Socle exists but is
  INVISIBLE to `yorha-operator` (identity-scoped board state): card reads
  return NOT_FOUND/empty and card writes run under the `shikanime`
  identity — under the blocked identity the card output is a reported
  skip carrying the issue node-id for the delegating pass, and the
  generic "token lacks scope" exemption stays off because the
  delegation path is known. Settle visibility cheaply before any card
  write: GraphQL `organization(login:"cloud-pi-native")
  {projectsV2(first:20){totalCount}}` returning 0 means no board is
  visible to the token — report the skip naming the probe, never an
  `item-add` against a recalled project number.
- Issue fields: the org defines `Effort`, `Priority`, `Start date`,
  `Target date` — mechanics and known ids in `references/issue-fields.md`;
  discovery and value writes run under the `shikanime` identity
  (`references/triage-field-rules.md`).
- Assignee default: `yorha-operator` is a READ-ONLY collaborator on
  `console` — every `--add-assignee` for it there is a silent no-op (exit
  0, no effect; a compound edit instead dies with a GraphQL
  `ReplaceActorsForAssignable` permission error and lands nothing) —
  verify with the `assignees` read-back, never the exit
  code). Fall back to the operator account (`shikanime`) per the
  current-user rule, and prove eligibility with
  `gh api repos/<R>/collaborators/<login>/permission --jq .permission`.
- The repo defines NO `task` label — refactor/internal work is tracked via
  the existing `refactor` + `technical debt` + `internal` labels; never
  invent the missing label (discover-first holds).
- **shikanime-labs mirror repos are a different case.** The Development
  link and Socle card requirements above hold on the upstream
  `cloud-pi-native/*` repos, not on shikanime-labs mirrors (e.g.
  `cloud-pi-native-console`, whose `parent` is `cloud-pi-native/console`).
  Mirrors carry `has_projects: false`, so no Socle card can exist there;
  the write-permission probe already returns `has_projects` and `parent`
  — no second call needed. On a `has_projects: false` mirror the project
  outputs degrade to reported skips (the generic exemption resumes) and
  the French artifact-language rule still applies. Upstream
  cloud-pi-native repos probe `triage: false` for the operator — the
  whole upstream sweep is a blocked report
  (`references/write-permissions.md`).
