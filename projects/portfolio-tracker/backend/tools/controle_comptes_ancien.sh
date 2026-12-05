#!/usr/bin/env bash
# M4 C3 — comptes de M4 contrôlés par l'ancien système (voir controle_comptes_ancien.py).
# Instance NEUVE de l'image, le code du dépôt monté par-dessus : jamais dans portfolio-backend.
set -euo pipefail
cd "$(dirname "$0")/.."
exec docker run --rm --network coolify --env-file .env -v "$PWD":/app -w /app \
  portfolio-tracker-backend python tools/controle_comptes_ancien.py "$@"
