# sks-schedule: Mistral Vibe reference

The Mistral Vibe scheduler mechanics, behind the scheduler surface of
`sks-harness` `references/vibe.md`.

## (e) Scheduling

The `cron` tool of the Vibe toolset (`schedule` / `list` / `cancel`)
manages recurring prompts per agent: an interval in seconds or a
five-field cron expression, persisted across resumes. The loop's stable
id is the idempotency key — re-scheduling with the same id updates instead
of spawning a twin.
