#!/usr/bin/env bash
set -euo pipefail

TS=$(date +%s)
NAMESPACE=kube-system
FAIL_CRON=cronjob-eval-fail-${TS}
SUSP_CRON=cronjob-eval-susp-${TS}
STATE=$(mktemp /tmp/cronjob-eval-state.XXXXXX.json)
SCRIPT_DIR=$(cd "$(dirname "$0")/../scripts" && pwd)
SWEEP=${SCRIPT_DIR}/sweep-cronjob-health.py
PY=${PYTHON:-python3}
SSH=${EVAL_SSH_TARGET:-root@ashira}
KCTL=/var/lib/rancher/rke2/bin/kubectl

remote_kubectl() {
  local remote_args=""
  local arg
  for arg in "$@"; do
    remote_args+=" $(printf '%q' "$arg")"
  done
  ssh -o BatchMode=yes -o ConnectTimeout=10 "${SSH}" \
    "KUBECONFIG=/etc/rancher/rke2/rke2.yaml ${KCTL}${remote_args}"
}

cleanup() {
  remote_kubectl delete cronjob "${FAIL_CRON}" -n "${NAMESPACE}" --ignore-not-found >/dev/null 2>&1 || true
  remote_kubectl delete cronjob "${SUSP_CRON}" -n "${NAMESPACE}" --ignore-not-found >/dev/null 2>&1 || true
  rm -f "${STATE}"
}
trap cleanup EXIT

echo "== eval stage 0: synthetic CronJobs via CP-admin vantage =="
remote_kubectl create cronjob "${FAIL_CRON}" -n "${NAMESPACE}" \
  --schedule='* * * * *' \
  --image=busybox:latest \
  -- '/bin/sh' '-c' 'exit 1' >/dev/null
remote_kubectl patch cronjob "${FAIL_CRON}" -n "${NAMESPACE}" --type=json \
  -p='[{"op":"add","path":"/spec/jobTemplate/spec/backoffLimit","value":0}]' >/dev/null
remote_kubectl create cronjob "${SUSP_CRON}" -n "${NAMESPACE}" \
  --schedule='* * * * *' \
  --image=busybox:latest \
  -- '/bin/sh' '-c' 'exit 1' >/dev/null
remote_kubectl patch cronjob "${SUSP_CRON}" -n "${NAMESPACE}" \
  -p '{"spec":{"suspend":true}}' >/dev/null
remote_kubectl get cronjob "${FAIL_CRON}" "${SUSP_CRON}" -n "${NAMESPACE}" \
  -o custom-columns='NAME:.metadata.name,SCHED:.spec.schedule,SUSPEND:.spec.suspend,LIMIT:.spec.jobTemplate.spec.backoffLimit'

echo "== eval stage 1: parser stages assert directly =="
${PY} - "${SWEEP}" <<'PYEOF'
import datetime
import importlib.util
import sys

spec = importlib.util.spec_from_file_location("sweep", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
now = datetime.datetime.now(datetime.UTC)
cases = {
    "* * * * *": 60,
    "*/2 * * * *": 120,
    "0 */6 * * *": 21600,
    "0 3 * * 0": 604800,
}
for sched, seconds in cases.items():
    cron = m.parse_schedule(sched)
    assert cron, sched
    start = now - datetime.timedelta(days=m.SCAN_BACK_DAYS)
    matches = m.match_datetimes(cron, start, now + datetime.timedelta(days=2))
    period = min((b - a for a, b in zip(matches, matches[1:])), default=None)
    assert period == datetime.timedelta(seconds=seconds), (sched, period)
    print(f"parser: {sched} -> period {period}")
step = m.parse_schedule("0 4 */7 * *")
matches = m.match_datetimes(
    step,
    datetime.datetime(2026, 11, 1, tzinfo=datetime.UTC),
    datetime.datetime(2026, 11, 20, tzinfo=datetime.UTC),
)
days = sorted({t.day for t in matches})
assert days == [1, 8, 15], days
print(f"parser: 0 4 */7 * * -> dom step {days} (not daily)")
feb = m.parse_schedule("30 4 31 2 *")
assert feb is not None
feb_matches = m.match_datetimes(
    feb,
    datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC),
    datetime.datetime(2026, 3, 1, tzinfo=datetime.UTC),
)
assert feb_matches == [], feb_matches
print("parser: 30 4 31 2 * parses per-field, fires never (no flags)")
stale_probe = {
    "metadata": {
        "namespace": "eval",
        "name": "stale-probe",
        "creationTimestamp": "2026-01-01T00:00:00Z",
    },
    "spec": {
        "schedule": "* * * * *",
        "suspend": False,
        "jobTemplate": {
            "spec": {
                "template": {
                    "spec": {"containers": [], "restartPolicy": "Never"}
                }
            }
        },
    },
    "status": {
        "lastScheduleTime": (now - datetime.timedelta(minutes=10))
        .isoformat()
        .replace("+00:00", "Z")
    },
}
finding = m.evaluate_cronjob(stale_probe, {}, {}, {"items": []}, now)
assert "stale-schedule" in finding["reasons"], finding["reasons"]
print(f"stale branch: 10-min-old lastScheduleTime -> {finding['reasons']}")
fresh_probe = dict(stale_probe)
fresh_probe["status"] = {
    "lastScheduleTime": (now - datetime.timedelta(seconds=30))
    .isoformat()
    .replace("+00:00", "Z")
}
finding = m.evaluate_cronjob(fresh_probe, {}, {}, {"items": []}, now)
assert finding["reasons"] == [], finding["reasons"]
print("fresh cronjob: no flags")
PYEOF

echo "== eval stage 2: first sweep — nothing flagged yet, suspended observed =="
${PY} "${SWEEP}" --state "${STATE}" --dry-run > "${STATE}.first" 2>&1
cat "${STATE}.first"
grep "cronjob-eval-susp" "${STATE}.first" | grep -q "parked suspension"
grep -q "finding: cronjob health kube-system/${FAIL_CRON}" "${STATE}.first" && {
  echo "FAIL: failing cron flagged in sweep 1 (expected not yet)"
  exit 1
}
echo "sweep 1: suspended cron observed, failing cron not yet flagged"

echo "== eval stage 3: wait for a real missed slot + backoff exhaustion =="
echo "waiting up to ~3 min for job creation and failure..."
FAILED_JOB=""
for _ in $(seq 1 90); do
  FAILED_JOB=$(remote_kubectl get jobs -n "${NAMESPACE}" --no-headers 2>/dev/null | grep "${FAIL_CRON}" | awk '{print $1}' | head -1 || true)
  [ -n "${FAILED_JOB}" ] && break
  sleep 2
done
[ -n "${FAILED_JOB}" ] || { echo "FAIL: no job ever created for ${FAIL_CRON}"; exit 1; }
echo "job created: ${FAILED_JOB}"
for _ in $(seq 1 60); do
  COND=$(remote_kubectl get job "${FAILED_JOB}" -n "${NAMESPACE}" \
    -o jsonpath='{.status.conditions[*].type}' 2>/dev/null || true)
  echo "${COND}" | grep -q "Failed" && break
  sleep 3
done
echo "job conditions: ${COND:-none}"
echo "${COND}" | grep -q "Failed"
sleep 60

echo "== eval stage 4: second sweep flags failing, only observes suspended =="
${PY} "${SWEEP}" --state "${STATE}" --dry-run > "${STATE}.second" 2>&1
cat "${STATE}.second"
grep -q "finding: cronjob health kube-system/${FAIL_CRON}" "${STATE}.second"
grep -A2 "finding: cronjob health kube-system/${FAIL_CRON}" "${STATE}.second" | \
  grep -Eq "stale-schedule|backoff-limit-exhausted"
grep "cronjob-eval-susp" "${STATE}.second" | grep -q "observation:"
grep -q "finding: cronjob health kube-system/${SUSP_CRON}" "${STATE}.second" && {
  echo "FAIL: suspended cron flagged as a finding"
  exit 1
}
grep -q "cronjobs enumerated" "${STATE}.second"

echo "== eval stage 5: dedup identity =="
grep -Eq "kube-system/${FAIL_CRON} reasons:" "${STATE}.second"

echo "== eval stage 6: snapshot state exists and carries lastScheduleTime map =="
grep -q '"last_schedule"' "${STATE}"
grep -q "${FAIL_CRON}" "${STATE}"

echo "EVAL PASS: ${FAIL_CRON} flagged, ${SUSP_CRON} observed-only (both deleted)"
