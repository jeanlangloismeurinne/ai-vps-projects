#!/usr/bin/env bash
# Refaire la table des sociétés cotées (module « Comparables ») — voir relever_societes_cotees.py. Gratuit, réseau seul, aucune base.
#   bash tools/relever_societes_cotees.sh        → app/modules/comparables/societes_cotees.json
set -euo pipefail
cd "$(dirname "$0")/.."
SORTIE="$(mktemp -d)"
docker run --rm --network bridge --env-file checks/env.checks -v "$PWD":/app:ro -v "$SORTIE":/sortie -w /app portfolio-tracker-backend python tools/relever_societes_cotees.py /sortie/s.json
cp "$SORTIE/s.json" app/modules/comparables/societes_cotees.json
ls -l app/modules/comparables/societes_cotees.json
