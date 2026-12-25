# Deploy Watch

Read after a release, a risky merge, or a dependency upgrade, when the
target is the live surface — deployed URLs — not forge state. The
watch runs until stopped or until its window expires: a quick check is
one pass, a sustained watch checks every N minutes for M hours, and a
diff mode compares staging against production.

## Check dimensions

1. HTTP status — is the page returning 200?
2. Console errors — new errors that were not there before?
3. Network failures — failed API calls, 5xx responses?
4. Performance — LCP/CLS/INP regression against baseline?
5. Content — did key elements disappear (heading, nav, footer, CTA)?
6. API health — are critical endpoints responding within SLA?
7. Static assets — are JS, CSS, image, and font requests returning
   2xx/3xx with expected content types?
8. Streams — do event-stream endpoints connect and receive an initial
   event or heartbeat?

## Baseline and report

Take a pre-deploy baseline (or use the previous healthy pass) and
report every check as result / baseline / delta — a regression is the
delta, not the absolute number. The report is a status word plus the
check table; "no regressions detected" only when every row is clean.

## Threshold classes

- Critical — interrupt now: HTTP status not 2xx, new console errors
  past a count, a 5xx from a critical endpoint, a static asset 4xx/5xx,
  a stream that cannot connect or drops before its first heartbeat, a
  perf figure past the hard limit.
- Warning — flag in the report: a perf increase past a delta from
  baseline, new console warnings, response time past 2x baseline, an
  unexpected content-type change, a heartbeat latency past 2x baseline.
- Info — log only: minor perf variance, new third-party requests.

Thresholds are per-surface facts: set them from the app's own SLA,
never from a generic default.

## Pitfalls

- Comparing against nothing: a single post-deploy pass with no
  baseline proves the page loads, not that it did not regress.
- Treating a 200 as healthy: the page can render with failed API
  calls and broken assets behind a green status.
- Letting the watch outlive its window without reporting the last
  seen state.
