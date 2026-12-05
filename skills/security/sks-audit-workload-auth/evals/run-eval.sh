#!/usr/bin/env bash
set -euo pipefail

TS=$(date +%s)
NAMESPACE=kube-system
EXIT_POD=auth-eval-exit-${TS}
CRASH_POD=auth-eval-crash-${TS}
STATE=$(mktemp /tmp/auth-eval-state.XXXXXX.json)
SCRIPT_DIR=$(cd "$(dirname "$0")/../scripts" && pwd)
SWEEP=${SCRIPT_DIR}/sweep-auth-failures.py
MARKER_SET='Unauthorized|image pull access denied|authentication required|no basic auth credentials|x509|certificate signed by unknown authority'

cleanup() {
  kubectl delete pod "${EXIT_POD}" -n "${NAMESPACE}" --ignore-not-found >/dev/null 2>&1
  kubectl delete pod "${CRASH_POD}" -n "${NAMESPACE}" --ignore-not-found >/dev/null 2>&1
  rm -f "${STATE}"
}
trap cleanup EXIT

echo "== eval stage 1: grep stage matches the synthetic log line =="
kubectl run "${EXIT_POD}" -n "${NAMESPACE}" --image=busybox:latest --restart=Never -- \
  /bin/sh -c 'echo image pull access denied for eval/synthetic; echo Unauthorized; exit 1' >/dev/null
for _ in $(seq 1 30); do
  PHASE=$(kubectl get pod "${EXIT_POD}" -n "${NAMESPACE}" -o jsonpath='{.status.phase}' 2>/dev/null || true)
  [ "${PHASE}" = "Failed" ] && break
  sleep 2
done
kubectl get pod "${EXIT_POD}" -n "${NAMESPACE}" -o jsonpath='{.status.phase}{"\n"}'
LOG_LINES=$(kubectl logs "${EXIT_POD}" -n "${NAMESPACE}" --tail=20 | grep -iE "${MARKER_SET}")
echo "grep matched:"
echo "${LOG_LINES}"
echo "${LOG_LINES}" | grep -qi 'image pull access denied'
echo "${LOG_LINES}" | grep -qi 'Unauthorized'

echo "== eval stage 2: restart delta detection across two sweeps =="
python3 "${SWEEP}" --state "${STATE}" --dry-run > "${STATE}.first"
grep -q 'baseline recorded' "${STATE}.first"
echo "sweep 1: $(tr '\n' ' ' < "${STATE}.first")"
kubectl run "${CRASH_POD}" -n "${NAMESPACE}" --image=busybox:latest --restart=Always -- \
  /bin/sh -c '[ -f /tmp/auth-eval-flag ] || { touch /tmp/auth-eval-flag; echo authentication required by eval/synthetic; exit 1; }; sleep 600; exit 1' >/dev/null
for _ in $(seq 1 60); do
  RC=$(kubectl get pod "${CRASH_POD}" -n "${NAMESPACE}" -o jsonpath='{.status.containerStatuses[0].restartCount}' 2>/dev/null || echo 0)
  [ "${RC}" -ge 1 ] && break
  sleep 2
done
echo "crash pod restartCount: ${RC}"
PREV_LINE=""
for _ in $(seq 1 24); do
  PREV_LINE=$(kubectl logs "${CRASH_POD}" -n "${NAMESPACE}" --previous 2>/dev/null | grep -iE "${MARKER_SET}" | head -1 || true)
  [ -n "${PREV_LINE}" ] && break
  sleep 5
done
echo "previous-log grep matched: ${PREV_LINE}"
echo "${PREV_LINE}" | grep -qi 'authentication required'
python3 "${SWEEP}" --state "${STATE}" --dry-run > "${STATE}.second"
echo "sweep 2 raw:"
cat "${STATE}.second"

echo "== eval stage 3: dedup identity and finding text =="
IDENTITY=$(echo "${CRASH_POD}" | sed -E 's/-[a-z0-9]{1,10}$//')
grep -q "workload auth failure kube-system/${IDENTITY}" "${STATE}.second"
grep -q 'authentication required by eval/synthetic' "${STATE}.second"
grep -q 'exit reason:' "${STATE}.second" || grep -qi 'Error' "${STATE}.second"

echo "== eval stage 4: bare numerals are not markers =="
if echo 'response_code: 401 bytes 401043456 id 87ee62e7-4036' | grep -qiE "${MARKER_SET}"; then
  echo 'FAIL: bare-numeral line matched the anchored set' && exit 1
fi
echo 'bare-numeral line did not match: ok'

echo "EVAL PASS: ${IDENTITY} (pod ${CRASH_POD} deleted)"
