#!/usr/bin/env bash
# Mesure de la carte des sources de profit (M6, lots 4 et 4b), à la main — voir mesurer_carte.py.
# Instance NEUVE de l'image, le code du dépôt monté par-dessus : jamais dans portfolio-backend.
#   bash tools/mesurer_carte.sh a-blanc|credit|passage|reproduire|deux|montrer [TICKER] [--plafond=0.40]
set -euo pipefail
cd "$(dirname "$0")/.."
exec docker run --rm --network coolify --env-file .env -v "$PWD":/app -w /app \
  portfolio-tracker-backend python tools/mesurer_carte.py "$@"
