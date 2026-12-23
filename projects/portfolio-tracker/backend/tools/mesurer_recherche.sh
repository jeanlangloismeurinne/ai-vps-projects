#!/usr/bin/env bash
# Mesure de M8 lot 2 (transaction annulée) — voir mesurer_recherche.py.
# Instance NEUVE de l'image, le code du dépôt monté par-dessus en lecture seule : jamais dans portfolio-backend.
#   bash tools/mesurer_recherche.sh a-blanc|lire TICKER [--plafond=1.0] [--lignes=N]
set -euo pipefail
cd "$(dirname "$0")/.."
CACHE="${HOME}/.cache/portfolio-mesures/evaluations-sources"; mkdir -p "$CACHE"   # évaluations déjà payées
exec docker run --rm -v "$CACHE":/cache --network coolify --env-file .env -v "$PWD":/app:ro -w /app \
  portfolio-tracker-backend python tools/mesurer_recherche.py "$@"
