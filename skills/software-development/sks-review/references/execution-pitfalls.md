# Execution Pitfalls

Review-execution failure modes for `SKILL.md`. Load when a
delegated review stalls or a subagent loses its inputs.

- On flaky/long-latency providers, delegated reviewer fan-outs stall
  (2+ h, then connection errors) and may leave an empty PENDING review that
  blocks later posts (`gh api -X DELETE .../reviews/<id>` to clear). For
  diffs under ~30k chars, reviewing inline is faster and more reliable than
  delegating; verify posted inline comments via
  `pulls/<N>/comments?per_page=100` filtered on the returned review id
  (default page order hides recent comments on long threads).
- A reviewer subagent may find the diff file missing (tmp cleanup between
  steps): tell it to regenerate via `gh pr diff` if absent.
