#!/usr/bin/env bash
# Dispara a missão diária. Uso: AGENT_API_URL=... INTERNAL_API_KEY=... ./scripts/dispatch_missions.sh
set -euo pipefail

curl -fsS -X POST "$AGENT_API_URL/internal/missions/dispatch" \
  -H "X-Internal-Key: $INTERNAL_API_KEY"
