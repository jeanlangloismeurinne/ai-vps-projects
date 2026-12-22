#!/usr/bin/env bash
# Mesure gratuite de M8 lot 1 (lecture seule) — voir mesurer_dossier_m8.py.
# Instance NEUVE de l'image, le code du dépôt monté par-dessus en lecture seule : jamais dans portfolio-backend.
#   bash tools/mesurer_dossier_m8.sh TICKER [N]
set -euo pipefail
cd "$(dirname "$0")/.."
exec docker run --rm --network coolify --env-file .env -v "$PWD":/app:ro -w /app \
  portfolio-tracker-backend python tools/mesurer_dossier_m8.py "$@"
