#!/usr/bin/env bash
set -euo pipefail

# Mutualized verification procedure for one sks-edit topic (skill topic owns
# this toolchain): rumdl over the topic files, then deterministic
# eval-schema and pointer checks (verify_topic.py). Per-topic entry
# points are the thin wrappers at evals/run-eval-<topic>.sh.
#
# Usage: verify-topic.sh <topic> [--base <rev>]
# --base also runs the contrastive probe of the topic body at <rev>
# against the current body over the same assertions (exit 1 on regression).

TOPIC=${1:?usage: verify-topic.sh <topic> [--base <rev>]}
BASE_REV=""
if [ "${2:-}" = "--base" ]; then
  BASE_REV=${3:?--base needs a revision}
fi

SCRIPTS_DIR=$(cd "$(dirname "$0")" && pwd)
SKILL_ROOT=$(cd "${SCRIPTS_DIR}/.." && pwd)
REPO_ROOT=$(cd "${SKILL_ROOT}/../../.." && pwd)
SKILL_DIR=skills/software-development/sks-edit
cd "${REPO_ROOT}"

shopt -s nullglob
TOPIC_FILES=(
  "${SKILL_DIR}/references/${TOPIC}.md"
  "${SKILL_DIR}/references/${TOPIC}-"*.md
)
shopt -u nullglob

echo "== verify stage 1: rumdl over topic files =="
if command -v rumdl >/dev/null 2>&1; then
  rumdl check "${TOPIC_FILES[@]}"
else
  uvx rumdl check "${TOPIC_FILES[@]}"
fi

echo "== verify stage 2: eval schema + pointer checks =="
python3 "${SCRIPTS_DIR}/verify_topic.py" "${SKILL_ROOT}" "${TOPIC}"

if [ -n "${BASE_REV}" ]; then
  echo "== verify stage 3: contrastive probe against ${BASE_REV} =="
  TMP_OLD=$(mktemp)
  trap 'rm -f "${TMP_OLD}"' EXIT
  jj file show -r "${BASE_REV}" "${SKILL_DIR}/references/${TOPIC}.md" > "${TMP_OLD}"
  python3 "${SCRIPTS_DIR}/probe.py" "${TMP_OLD}" \
    "${SKILL_DIR}/references/${TOPIC}.md" \
    "${SKILL_DIR}/evals/${TOPIC}.json"
fi

echo "EVAL PASS: ${TOPIC} verified (rumdl clean, eval schema and pointers ok)"
