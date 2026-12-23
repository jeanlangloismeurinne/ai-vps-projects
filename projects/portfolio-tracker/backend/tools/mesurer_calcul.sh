#!/usr/bin/env bash
# Mesure du module calcul sur un carnet figé : lecture seule, sans web — voir mesurer_calcul.py.
# Instance NEUVE de l'image, le code du dépôt monté par-dessus en lecture seule : jamais dans portfolio-backend.
set -euo pipefail
cd "$(dirname "$0")/.."
exec docker run --rm --network coolify --env-file .env -v "$PWD":/app:ro -w /app \
  portfolio-tracker-backend python tools/mesurer_calcul.py "$@"
