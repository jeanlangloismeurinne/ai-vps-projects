#!/usr/bin/env bash
# TEST NÉGATIF de `check_residu_persist.py` — le résidu des contrôles en base compté sur l'univers du test
# (`checks/_residu.py`). Chaque mutation exige exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint. Tourne contre la
# vraie base, dans une transaction annulée (aucune écriture ne reste).
#   bash checks/negatif_residu_persist.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_residu_persist.py"
RS="checks/_residu.py"
if [ -z "${CHECK_DB_URL:-}" ] && [ -f .env ]; then
  CHECK_DB_URL=$(grep -m1 '^DATABASE_URL=' .env | cut -d= -f2-)
fi
[ -n "${CHECK_DB_URL:-}" ] || { echo "FAIL CHECK_DB_URL absente : rien ne serait mesuré"; exit 1; }
export CHECK_DB_URL
NET="${NET:-coolify}"

mutations=(
# [U1] les lignes fictives ne se comptent plus : le résidu d'un contrôle serait invisible.
"$RS¦FICTIF = \"FICTIVE-%\"¦FICTIF = \"AUCUNE-%\"¦[U1] une ligne d'une société fictive se compte"
# [U2] la table entière comptée : les écritures de la production font rougir les contrôles.
"$RS¦        return \"emetteur LIKE \$1\"¦        return \"\$1 = \$1\"¦[U1] une ligne d'une société fictive se compte"
"$RS¦    \"chef_etats\": \"dossier LIKE \$1\",¦    \"chef_etats\": \"\$1 = \$1\",¦[U2] sur les vraies données"
"$RS¦    \"connaissance_lignes\": \"empreinte NOT IN¦    \"connaissance_lignes\": \"\$1 = \$1 OR empreinte NOT IN¦[U2] sur les vraies données"
"$RS¦    \"recueil_contenus\": \"empreinte NOT IN¦    \"recueil_contenus\": \"\$1 = \$1 OR empreinte NOT IN¦[U2] sur les vraies données"
# [U3] une table inconnue comptée entière en silence.
"$RS¦    raise KeyError(f\"table « {table} » inconnue¦    return \"\$1 = \$1\"\n    raise KeyError(f\"table « {table} » inconnue¦[U3] une table inconnue du compte : refusée"
# [U3] une table comptée par les contrôles oubliée du compte.
"$RS¦    \"profits_cartes\", \"profits_declarations\",¦    \"profits_declarations\",¦[U3] toutes les tables que les contrôles en base comptent sont connues"
)

source "$(dirname "$0")/_negatif.sh"
NET="$NET" run_mutations
