#!/usr/bin/env bash
# TEST NÉGATIF du contrôle C3 de M4 (voir negatif_controle_comptes_ancien.py). Lecture seule.
# Instance NEUVE de l'image, le code du dépôt monté par-dessus : jamais dans portfolio-backend.
set -euo pipefail
cd "$(dirname "$0")/.."
exec docker run --rm --network coolify --env-file .env -v "$PWD":/app -w /app \
  portfolio-tracker-backend python tools/negatif_controle_comptes_ancien.py "$@"
