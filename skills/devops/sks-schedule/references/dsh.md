# sks-schedule: dsh reference

The dsh scheduler mechanics, behind the scheduler surface of `sks-context`
`references/dsh.md`.

## (e) Scheduling

- The reminder tools manage recurring prompts (docs: shipped
  scheduler guide; observed in the session toolset):
  `schedule_create(title, prompt, rrule, target)` takes a name, an
  instruction, a start time in UTC or an IANA zone, and
  an RFC 5545 repeat rule. The target delivers to `this_session`,
  `new_once`, or `new`: this conversation; one new conversation its
  first delivery creates; or a new conversation at every delivery,
  using this conversation's working directory and preset.
- `schedule_list` lists the reminders of every conversation, active
  first; `schedule_view` reads one; `schedule_edit` changes name,
  instruction, rule, or target and pauses, resumes, or deletes one
  by id, keeping the task id and saved delivery records (docs).
- Delivery is not exactly-once (docs): a Host restart sends an
  overdue one-shot or the latest missed occurrence of a recurring
  task; closing the Host stops scheduling; saved delivery records
  confirm inbox persistence, not model completion.
- Docs: the `standard`, `cordis`, and `ptc` presets declare the four
  reminder tools; `minimal` and `chat` declare neither; a delegated
  subagent sees the tools but every call is refused. Degradation per
  `sks-context` `references/harness.md`: a profile without the Schedule service
  or a preset without the reminder tools records the no-op (the
  observed `headless` profile's bundles list none).
