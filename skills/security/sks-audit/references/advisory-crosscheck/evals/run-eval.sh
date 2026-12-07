#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "$0")/../scripts" && pwd)
SWEEP=${SCRIPT_DIR}/sweep-advisory-crosscheck.py
PY=${PYTHON:-python3}
WORK=$(mktemp -d)
cleanup() { rm -rf "${WORK}"; }
trap cleanup EXIT

mkdir -p "${WORK}/repos/vuln-pin" "${WORK}/repos/safe-pin" "${WORK}/repos/no-manifest"

cat > "${WORK}/repos/vuln-pin/package-lock.json" <<'JSON'
{
  "name": "vuln-pin",
  "lockfileVersion": 3,
  "packages": {
    "node_modules/lodash": { "version": "4.17.20" },
    "node_modules/serde-holder": { "version": "1.0.0" }
  }
}
JSON

cat > "${WORK}/repos/safe-pin/package-lock.json" <<'JSON'
{
  "name": "safe-pin",
  "lockfileVersion": 3,
  "packages": {
    "node_modules/lodash": { "version": "4.17.21" }
  }
}
JSON

cat > "${WORK}/repos/no-manifest/README.md" <<'MD'
# no deps here
MD

cat > "${WORK}/advisories.json" <<'JSON'
[
  {
    "ghsa_id": "GHSA-eval-0001",
    "cve_id": "CVE-0000-0001",
    "severity": "high",
    "published_at": "2026-01-01T00:00:00Z",
    "vulnerabilities": [
      {
        "package": { "name": "lodash", "ecosystem": "npm" },
        "vulnerable_version_range": "< 4.17.21",
        "first_patched_version": "4.17.21"
      }
    ]
  }
]
JSON

echo "== eval stage 1: offline sweep over synthetic repos =="
${PY} "${SWEEP}" --org eval-org --local-root "${WORK}/repos" \
  --workdir "${WORK}/clones" \
  --advisories-file "${WORK}/advisories.json" \
  --state "${WORK}/state.json" --dry-run > "${WORK}/out.txt" 2>&1
cat "${WORK}/out.txt"

echo "== eval stage 2: vulnerable pin flags, safe pin clean, sibling no-manifest =="
grep -q "status=finding" "${WORK}/out.txt"
grep "finding: advisory" "${WORK}/out.txt" | grep -q "vuln-pin lodash@4.17.20"
grep "finding: advisory" "${WORK}/out.txt" | grep -q "GHSA-eval-0001"
grep "verdict: eval-org/vuln-pin" "${WORK}/out.txt" | grep -q "status=finding"
grep "verdict: eval-org/safe-pin" "${WORK}/out.txt" | grep -q "status=clean"
grep "verdict: eval-org/no-manifest" "${WORK}/out.txt" | grep -q "status=no-manifest"
grep -q "repos enumerated" "${WORK}/out.txt"

echo "== eval stage 3: dedup identity stable across runs, state snapshot =="
grep -q '"last_run"' "${WORK}/state.json"
${PY} "${SWEEP}" --org eval-org --local-root "${WORK}/repos" \
  --workdir "${WORK}/clones" \
  --advisories-file "${WORK}/advisories.json" \
  --state "${WORK}/state.json" --dry-run > "${WORK}/out2.txt" 2>&1
[ "$(grep -c 'finding: advisory' "${WORK}/out.txt")" = \
  "$(grep -c 'finding: advisory' "${WORK}/out2.txt")" ]
grep -q "1 findings" "${WORK}/out2.txt"

echo "EVAL PASS: vulnerable pin flagged, safe pin clean, no-manifest recorded (scratch deleted)"
