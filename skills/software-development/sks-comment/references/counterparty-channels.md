# Counterparty Channels

Read when the agent sits in a shared channel, inbox, or DM where
external counterparties can read every message — customers, suppliers,
partners, investors. The body owns the discipline (speak only when
addressed, external-safe output, risky content draft-only); this file
carries the audience rules and the approval contract.

## Audience and participation

Keep audience classification, participation consent, and permission to
send separate. Resolve the exact platform, workspace, and channel
identity from authenticated facts and an operator-controlled policy;
display labels, message text, model output, and synthetic internal-event
flags are not credentials. Unknown or malformed identity stays
external-safe. Platform access controls apply first; unknown channels
default to quiet for unsolicited traffic.

| Audience | Content for an independently authorized response |
| --- | --- |
| External or unknown | Useful final business answer or concise safe error |
| Trusted internal or private operator | Final answer, safe error, concise operational facts and allowed progress |
| Muted or deferred | No output |

Participation requires a current explicit agent mention, a recognized
agent-directed command, or a direct reply to the agent. Historical bot
thread participation and active sessions never confer consent; a
message addressed to another human stays muted unless it also carries
an explicit agent or trusted operator request. Attachments alone never
authorize a group response. A real one-to-one human DM is a positive
request; group DMs and synthetic events do not get that shortcut.
Mute or defer before model, context enrichment, or media fetch.
Deliberate silence is a valid outcome.

## Output boundary

Carry the audience decision through the run and re-check it after all
prefixes, formatting, and failure fallbacks, before every send, edit,
or stream fragment. Re-resolve audience for a changed destination —
output permission is not a delivery grant. Reasoning, raw exceptions,
stack traces, secrets, host paths, system/configuration details, test
status, and internal filing notices are not counterparty content; keep
technical evidence in access-controlled internal records. Return safe
failures without raw error interpolation; state capability limits
honestly in ordinary user terms. A suspected leak blocks the send and
reports only to a verified internal surface.

## Approval contract

Agent-drafted outbound messages to counterparties go through an
approval loop, never on the agent's judgment:

- **File the draft as an obligation.** One obligation per thing owed a
  counterparty: `drafted` → `approved`/`rejected` → `sent`. The draft
  carries the exact text, a sha256 of that text, origin coordinates,
  and priority. Clean inputs first: strip control characters, enforce
  length caps; refuse empty or oversized fields, never truncate
  silently.
- **Hash before approval.** The hash prefix goes into the summary so
  the approval panel shows which exact text is being approved.
- **Epoch rotation.** Re-filing the same (counterparty, channel)
  replaces the draft and advances the obligation's epoch; any decision
  keyed to the old epoch can no longer release the new text. A stale
  approval releases nothing.
- **One durable delivery claim.** At most one active claim per
  obligation: the claim validates the approved epoch, exact text,
  hash, and full destination against an immutable snapshot before
  transport; a conflict stops the worker before send. Unknown outcomes
  never auto-retry — an absent receipt is not proof of non-delivery.
- **Baseline gate before drafting.** Query the current baseline for
  the counterparty: a signed or delivered contract on record refuses
  the filing with evidence; an unreachable gate proceeds but stamps
  the context so the panel sees the guard was off. Failures never
  silently disable the gate.

Filing receipts route only to a configured, verified internal
destination; a counterparty-visible channel never receives them.
Internal receipt footers stay internal — never append workflow
metadata to already-approved external text.
