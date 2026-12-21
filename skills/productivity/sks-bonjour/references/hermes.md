# Hermes Overnight-Run Paths

The concrete locations the morning brief reads on a Hermes fleet host:

- Cron output: `~/.hermes/cron/output/` — one directory per job;
  the newest file carries the run's status, what landed, and links.
- Read the newest file only; anything older than the overnight window
  is a missed run, not a result.
