# GitHub rulesets for auto-merge

## Required status check contexts must be stable

Deriving required contexts from a merged PR's check-runs over-collects
volatile matrix jobs: `nix / Packages (..., <attr>)`,
`skaffold / Build & Render (Profile) (...)`, bot checks (`triage`,
CodeRabbit, Copilot). A required context that stops being reported (matrix
entry removed) wedges every future PR on "Expected — Waiting for status to
be reported".

Safe required set for the org's nix repos: the stable pair
`nix / Checks (x86_64-linux, ubuntu-latest)` +
`nix / Checks (aarch64-linux, ubuntu-24.04-arm)`. Repos whose CI is a pure
matrix (minishells) get no required checks — auto-merge gates on approval
only. Repos emitting only setup jobs (actions, knix) gate on
`nix / Setup Checks Jobs`.

## Ruleset API param names

The `required_status_checks` rule parameters are
`strict_required_status_checks_policy` + `required_status_checks`
(list of `{context}`) — the documented `strict`/`checks` names are rejected
by the live schema. Scope with
`conditions.ref_name.include: ["~DEFAULT_BRANCH"]`.

Update flow: GET `/repos/{o}/{r}/rulesets/{id}`, drop `version`, PUT with
modified rules. The list endpoint omits rule details — GET the id.

## Membership role check

`gh api orgs/{org}/memberships/{user} --jq .role` — repo PATCH
(`allow_auto_merge`) and ruleset writes need `admin`; `maintain` is not
enough.
