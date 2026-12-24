#!/usr/bin/env bash
# Lanceur de `tools/recollecter.py` (M2) : redemander un document, sans modèle ni moteur payant.
#   bash tools/recollecter.sh TICKER GENRE [AAAA-MM-JJ]      ⚠️ ÉCRIT au recueil (ajout seul)
cd "$(dirname "$0")/.." || exit 2
IMG=$(docker inspect portfolio-backend --format '{{.Config.Image}}')
exec docker run --rm --network coolify -v "$PWD:/app:ro" -w /app -e PYTHONPATH=/app \
  --env-file checks/env.checks --env-file .env "$IMG" python tools/recollecter.py "$@"
