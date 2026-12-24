#!/usr/bin/env bash
# Mener l enquête du module recherche (transaction annulée) — voir mesurer_developpement.py.
# Instance NEUVE de l'image, le code du dépôt monté par-dessus en lecture seule : jamais dans portfolio-backend.
set -euo pipefail
cd "$(dirname "$0")/.."
CACHE="${HOME}/.cache/portfolio-mesures/evaluations-sources"; mkdir -p "$CACHE"   # évaluations déjà payées
exec docker run --rm -v "$CACHE":/cache --network coolify --env-file .env -v "$PWD":/app:ro -w /app \
  portfolio-tracker-backend python tools/mesurer_developpement.py "$@"
