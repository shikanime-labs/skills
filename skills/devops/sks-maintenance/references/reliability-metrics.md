# Reliability Metrics

Use this reference when recording incident, recovery, or reliability timing.
It defines the measurement contract, not live values. Every number must come
from a named source; never infer one from a timeout, PR merge, or prose claim.

## Metric contract

Each metric carries: start and end ISO timestamps, window, denominator,
source, and median beside p90 when the population is large enough. Standardize
on detection, mitigation, restoration, and resolution separately. MTTR may
mean restore service or finish postmortem cleanup; label which one is used.

## Incident timing

- MTTD: time from failure start to first detection.
- MTTA: time from alert firing to ownership acknowledgment.
- MTTI: time from detection to diagnosed root cause.
- MTTC: time from detection to containment.
- MTTR restore: time from the chosen failure or detection timestamp to
  verified service restoration.
- MTTR resolve: time from restoration to postmortem and cleanup completion.
- MTTv: time from applying a fix to confirming steady-state health.
- MTBF: mean time between repairable failures.
- MTTF: expected operating life of non-repairable components.
- MTBSI: mean time between system incidents, including planned and unplanned
  interruptions.

## Delivery timing

Time-to-prod is verified production deployment time minus the chosen
change-start timestamp. DORA change failure rate is failed production changes
divided by all production changes in the same population. Failed-deployment
recovery time is verified restoration time minus the chosen failure or
detection timestamp. PR review and merge latency remain separate delivery
metrics and never substitute for production latency.

## SLI, SLO, and error budget

Derive SLI, SLO, SLA, error budget, and burn rate only after the service has a
specific SLI definition, target, window, and data source. An error budget is
`1 - SLO` over a rolling window; burn rate is how fast that budget is being
consumed. Do not invent targets or values for a service that lacks them.

## Noise metrics

When alert or triage data exists, track false-positive rate, duplicate rate,
and recurrence rate. Deduplicate before filing; issue counts alone do not
prove noise. Keep alert hygiene separate from incident recovery metrics.

## Sources and connections

Use alert `startsAt` and closure timestamps from the alert reference,
deployment signals from the host-health reference, and health inputs from the
deploy-watch reference. Delivery metrics stay in the SDLC efficiency reference;
reporting uses the before/after ledger. Do not create a new skill for a single
metric definition.
