# Hermes Cluster Resync (Whole-Catalog Pass Companion)

Read this when `whole-catalog.md` step 5 has resynced the local agent and
that agent has A2A peers. The local pass updates one home; this one brings
every other instance of the cluster to the same revision. `sks-swarm` owns the
routing, the waves and the reconcile; this file holds what is specific to a
resync.

A peer that receives the task below resyncs its own home and stops there.
Only the agent the user asked dispatches, or the peers would resync each
other in a loop.

## Read-only catalogs

Some instances load the catalog from a read-only folder named in
`skills.external_dirs`, such as a Nix store path. The agent can't update that
folder, and a copy in its own skills folder would hide the packaged one and
go stale. For such an instance:

- Update the version the folder is built from: for Nix, the `skills` input in
  the repository that builds the host, shipped with `sks-dev`. The deployment
  brings it to every host, so ship it once, before the dispatch.
- The dispatched resync then covers its profiles and plugins only, and reports
  the version the folder holds.

## First copy

An instance has no catalog of its own when it's new, or when it is leaving a
read-only folder. Give it one with `hermes-resync.md` (tap, then Manual copy
for what the scan blocks), all catalog skills included, and pin the commit:

- Put "This is the first copy: install the whole catalog into your own skills
  folder, also where a read-only folder has the same skills." into the task
  below, in place of its sentence about read-only folders.
- Hermes prefers a skill in its own folder over the same one in
  `skills.external_dirs`. So make and verify the copy first, and only then
  remove the read-only folder from the host's settings. No instance is
  without skills in between.
- A host that isn't an A2A peer, such as a workstation, makes its own copy.

## Dispatch

1. Resync and verify the local agent first. A resync that fails here would
   fail on every peer.
2. List the peers with `a2a_list()`, or `a2a_agents` in `config.yaml`. One
   unit per peer, none left out: capability tags don't filter a resync. An
   instance of the cluster the list doesn't hold is reported, never assumed
   current.
3. Check each peer with `a2a_discover(<url>)`. One that doesn't answer is
   `unreachable` in the report, and the wave goes on without it.
4. Send the task with `a2a_call`, one call per peer, and keep the context id
   each reply carries. Don't use `a2a_orchestrate`: it reaches every peer at
   once, and a slow one leaves no context id to ask again. Peers often share a
   model server, so keep two resyncs running at most: "started" is not the
   end, and the next peer waits until one of the two has reported its result.

```text
Resync your own Hermes home to shikanime-labs/skills at <sha>.
Follow sks-curate references/whole-catalog.md, step 5 only, for the main
agent, every installed profile and the plugins. If the main agent's skills
come from a read-only folder, leave them and don't copy them. Don't ship
anything, don't contact other agents, don't restart your gateway and don't
edit the main config.yaml. Note your current revision first. Start the work in
the background, reply "started" now, and answer later questions in this
conversation with its state.
Report when done: revision before and after, skills changed, profiles updated
(hermes profile info for each), plugins missing, skills folder read-only (yes
or no, and its version), local edits you kept, restart needed (yes or no),
errors.
```

A call gives up after 120 seconds and the peer's reply window is 300 seconds,
so a resync can't answer in one turn. Ask again with
`a2a_call(<peer>, "state?", <context_id>)`, at most four times: the peer stops
a conversation after five turns. A timeout is not a failure; ask in the same
context before sending the task again.

## Reconcile

- A peer's "done" is a claim. Ask it for the revision of the clone or export it
  resynced from and for the checksum of one updated `SKILL.md`, and compare
  both with the landed revision. Read the per-profile evidence too before
  marking a peer `current`: a profile can hold a stale copy of its own.
- A peer whose copy of this skill predates this file still knows step 5. A
  peer without `sks-curate` needs one manual resync
  (`hermes-resync.md`, Manual copy) before it can take the task.
- Plugins and gateway settings load at the next start. A peer can't restart
  its own gateway while it answers, so collect the peers that need it and ask
  the user, who decides when.
- Report one row per peer: revision before and after, state (`current`,
  `updated`, `restart needed`, `unreachable`, `failed`) and the evidence. The
  pass is complete only when every peer has a row.
