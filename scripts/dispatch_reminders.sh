#!/usr/bin/env bash
# Dispara os lembretes de estudo no horário de cada aluno.
# Uso: AGENT_API_URL=... INTERNAL_API_KEY=... ./scripts/dispatch_reminders.sh
set -euo pipefail

curl -fsS -X POST "$AGENT_API_URL/internal/reminders/dispatch" \
  -H "X-Internal-Key: $INTERNAL_API_KEY"
