#!/usr/bin/env bash
# Shared staged-runner harness for synthetic-reproduction evals, owned by
# the sks-edit skill topic. Per-surface runners source this file, call
# eval_init with their sweep basename, then declare stages; all fixture
# cleanup happens through the WORK trap set here.
#
#   source "<path-to>/eval-harness.sh"
#   eval_init sweep-<surface>.py
#   eval_stage "stage title"
#   ... deterministic logic in python via eval_py heredocs ...
#   eval_pass "one-line verdict"

EVAL_STAGE_N=0
PY=${PYTHON:-python3}
WORK=""
SWEEP=""

eval_init() {
  local sweep_name=$1
  local skill_root
  skill_root=$(cd "$(dirname "$0")/.." && pwd)
  SWEEP="${skill_root}/scripts/${sweep_name}"
  WORK=$(mktemp -d)
  trap 'rm -rf "${WORK}"' EXIT
}

eval_stage() {
  EVAL_STAGE_N=$((EVAL_STAGE_N + 1))
  echo "== eval stage ${EVAL_STAGE_N}: $1 =="
}

eval_pass() {
  echo "EVAL PASS: $1"
}

# Run a python heredoc with the sweep module path as argv[1]:
#   eval_py <<'PYEOF'
#   import importlib.util, sys
#   ... uses sys.argv[1] ...
#   PYEOF
eval_py() {
  "${PY}" - "${SWEEP}"
}
