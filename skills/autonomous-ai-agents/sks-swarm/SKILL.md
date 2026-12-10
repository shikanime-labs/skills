---
name: sks-swarm
description:
  Use when distributing a task across a cluster of agents over A2A — route by
  capability need, machine resource, and runner pressure, optionally in a
  disposable sks-adversarial sandbox.
version: 0.2.1
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - swarm
      - a2a
      - multi-agent
      - fan-out
      - delegation
      - resource-aware
    related_skills:
      - sks-adversarial
      - sks-async
      - sks-investigate
      - sks-gc
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Agent Swarm

Distribute one task across a cluster of agents over the Hermes A2A protocol
(<https://hermes-agent.nousresearch.com/docs/user-guide/messaging/a2a>). Route
each unit by the capability it needs, the machine it should run on, and the live
resource pressure on the runner — then optionally run the whole swarm inside a
disposable `sks-adversarial` sandbox so a misroute costs nothing.

Read `references/shikanime.md` when working in a shikanime org repo;
linked-issue conventions live there. Read `references/cloud-pi-native.md`
when working in the cloud-pi-native/console repository (reconciliation repo,
French issue language, no-swarm-for-siblings rule).

This skill is a router, not a transport. It decides *what goes where*; A2A and
the harness delegation primitive (mapping:
`sks-async/references/harness-delegation.md`) do the delivery. It does NOT
replace them.

## Plan lookup

Before working an item, read the `sks-plan` that produced it and use its unit
table and dates. The plan owns Start date and Target date; never replace them
with a guess. If no plan exists, say so and route the item back to `sks-plan`
before proceeding.

## When to Use

- One task fragments into units that need different capabilities (model, tool,
  permission) or different machines (GPU vs CPU, isolated vs shared).
- The runner is under resource pressure and units must be spread, not stacked.
- A fan-out result is uncertain → wrap the swarm in `sks-adversarial` first.

## When NOT to Use

- A few sibling PRs in one repo → `sks-async` (jj workspaces, no cluster).
- One unit, one machine → `sks-delegate`; do not spin up a swarm.
- Root cause only → `sks-investigate`; this skill executes, not analyzes.

## Procedure

Track the wave in the harness todo toolset (`todo_list`): one entry per unit in
the swarm, marked complete only when the unit's gate has re-run in the parent
and its board card is reconciled, and marked skipped when a unit does not apply
— the todo list is the execution record; status prose only reports outcomes.

1. **Enable A2A on every host that will run a unit.** Publish the inbound
   Agent Card and register peers (config keys and enablement command per
   harness: `references/a2a.md`). Inbound serves the Agent Card at
   `GET /.well-known/agent-card.json` and JSON-RPC 2.0 at `POST /`; tasks
   inject into the live session, keyed by `contextId` for multi-turn.

2. **Enumerate units** with their requirements — capability tag (model/tool/
   permission), target machine, and a rough resource weight (cpu/mem/io). Record
   the list in the linked issue before dispatching. Create one card per unit
   under a parent swarm card
   (`kanban_create(title, assignee, body, parents=[...], skills=[...])`) — see
   *Board state*.

3. **Probe runner pressure** before assigning. Read live load on candidate
   machines; a unit whose weight exceeds a host's headroom must move or wait.
   Never co-locate two heavy units on a pressured runner. Re-probe before each
   (re)dispatch, not once at the start — pressure re-checks are cheap, a
   misroute onto a loaded runner is not.

4. **Route each unit** by capability match → resource fit → least-loaded
   eligible host. The target host must be A2A-callable (verify its Agent Card
   over A2A discovery). Override the default host only with an explicit reason
   (`# ponytail: manual placement — <reason>`).

5. **Dispatch over A2A.** Fan one task to every peer advertising a
   capability —
   modes `all` (every reply), `first` (first success), `best` (longest
   successful reply; an all-error fan-out reports the failures instead of
   picking one); for a single targeted unit, send one task (multi-turn via
   context id). Tool names and signatures: `references/a2a.md`. With a board,
   reference the unit's card id in the dispatched task so replies map to the
   card. Parent
   re-verifies every child's gate via `terminal` before trusting the
   aggregate — child reports are not proof. If sandboxed, pass the unit its
   promote/discard contract from `sks-adversarial`.

6. **Reconcile.** Collect results, surface a blocked child as a `BLOCKED:`
   report with evidence, and merge only units that passed. On a board, close
   each unit card with `kanban_complete(summary, metadata)` carrying the
   evidence, or `kanban_block(kind=dependency|needs_input|capability|transient,
   reason)` for a structured stall. Reclaim idle agents /
   workspaces with `sks-gc`.

## Board state

The linked issue stays the contract ledger; the harness kanban board is the
live state. It is durable across restarts, while delegation fan-out is
process-local — a swarm that dies mid-wave resumes from the board, not from
memory.

- One card per unit under a parent swarm card
  (`kanban_create(title, assignee, body, parents=[ids], priority,
  skills=[...])`); assignee = the profile/host that will run the unit.
- A card stays in `todo` until every parent reaches `done`, then auto-promotes
  to `ready`; the gateway dispatcher claims ready cards and spawns the
  assigned profile in an isolated workspace.
- Long units send `kanban_heartbeat(task)` so the dispatcher sees liveness
  instead of reclaiming a still-working card.
- Reconcile each unit with `kanban_complete(summary, metadata)` — metadata
  carries `changed_files`/`findings` — or `kanban_block` with a `kind` and a
  reason. A child self-report is still not proof: re-verify the unit's gate in
  the parent before marking its card done.
- Time- or event-gated units go to `kanban_schedule` instead of sleeping; the
  card resumes on its own when the time or event arrives.
- `kanban_list` / `kanban_show` read board state; `kanban_comment` leaves
  durable notes that survive across worker runs.
- No kanban in the harness → fall back to the linked-issue ledger as before.

## Pitfalls

- Routing purely by capability and ignoring live pressure stacks heavy units on
  a hot runner — measure headroom, then place.
- Treating a child's "done" self-report as verified — re-run its gate in the
  parent before promoting.
- Spinning a swarm for one unit — `sks-delegate` is the smaller, correct tool.
- A sandboxed swarm that merges un-reviewed skips the `sks-adversarial` promote
  gate; the sandbox is a trial, not an approved change.
- Unauthenticated A2A binds `127.0.0.1` only; remote needs a bearer token.
  Full security model (tokens, injection filtering, audit log, turn caps):
  `references/a2a.md`.

## Verification

```bash
# after dispatch: every unit has a host + capability tag recorded
# pressure: re-probe candidate hosts before each (re)dispatch
# reconcile: gh issue view <N> --repo <org>/<repo>  # units + gates listed
# sks-gc reclaims idle agents/workspaces once reconciled
# host reachable: a2a_discover(url) returns a parsed Agent Card
curl --fail --silent --show-error http://<host>:9900/.well-known/agent-card.json
```

Validate the Agent Card with the harness A2A discovery tool; plain curl works
when A2A tooling is unavailable. With a board, `kanban_show` the parent swarm
card: every unit has a child card, and each child ends `done` with evidence
metadata or `blocked` with a kind — never silently missing.

## A2A API

Transport setup, the Hermes toolset (`a2a_discover`, `a2a_call`, …), security
model, and a quick test live in `references/a2a.md` — read it when enabling or
debugging A2A delivery.

## See also

- `sks-adversarial` — wrap an uncertain swarm in a disposable sandbox.
- `sks-async` — in-repo parallel streams when no agent cluster is needed.
- `sks-investigate` — root-cause discipline before executing a swarm.
- `sks-gc` — reclaim idle agents / workspaces after reconcile.
- `sks-report` — one block per swarm unit at reconcile.
- Harness kanban primitives (`kanban_create` / `kanban_link` /
  `kanban_complete` / `kanban_block` / `kanban_schedule`) — the durable board
  behind *Board state*; fall back to the linked-issue ledger when absent.
