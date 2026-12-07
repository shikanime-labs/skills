#!/usr/bin/env bash
set -euo pipefail
# Verification procedure for the kubernetes-manifests topic: rumdl + eval/pointer checks via the
# mutualized toolchain owned by the skill topic (scripts/verify-topic.sh).
exec "$(cd "$(dirname "$0")/../scripts" && pwd)/verify-topic.sh" kubernetes-manifests "$@"
