#!/usr/bin/env bash
# Essai des coûts et de la société — voir mesurer_societe.py.
# Instance NEUVE de l'image, le code du dépôt monté par-dessus en lecture seule : jamais dans portfolio-backend.
set -euo pipefail
cd "$(dirname "$0")/.."
exec docker run --rm --network coolify --env-file .env -v "$PWD":/app:ro -w /app \
  portfolio-tracker-backend python tools/mesurer_societe.py "$@"
