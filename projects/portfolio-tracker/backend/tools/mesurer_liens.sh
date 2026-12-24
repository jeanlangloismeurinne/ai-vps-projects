#!/usr/bin/env bash
# M9 lot 2 : les faits jamais montrés à la case qu'ils touchent (lecture seule) — voir mesurer_liens.py.
# Instance NEUVE de l'image, le code du dépôt monté par-dessus en lecture seule : jamais dans portfolio-backend.
set -euo pipefail
cd "$(dirname "$0")/.."
CACHE="${HOME}/.cache/portfolio-mesures/evaluations-sources"; mkdir -p "$CACHE"   # évaluations déjà payées
exec docker run --rm -v "$CACHE":/cache --network coolify --env-file .env -v "$PWD":/app:ro -w /app \
  portfolio-tracker-backend python tools/mesurer_liens.py "$@"
