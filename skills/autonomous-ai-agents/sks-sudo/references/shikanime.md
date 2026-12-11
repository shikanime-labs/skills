# Shikanime Org Identities

- Operator identity and default active account: `shikanime`.
- Agent identity for automation, pushes, and PR posts: `yorha-automata`.
- `sks-land` Gate 2 posts the approval as `yorha-operator`; locally that is
  the `yorha-automata` account — switch to it, confirm, post, restore
  `shikanime` immediately after.
- Both accounts authenticate on `github.com` on the workstations running the
  dev loop; `gh auth status --hostname github.com` lists them. On an agent
  host the active default is the agent account, so the switch runs from the
  agent account to the operator there; always confirm the active account
  rather than assuming the workstation default.
- The agent account is pull-only on some repos (e.g.
  `cloud-pi-native/console`): any write there — resolve thread, request
  reviewer, re-trigger run, queue — is a switch to the operator.
- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.
