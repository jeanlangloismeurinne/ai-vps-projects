#!/usr/bin/env bash
# TEST NÉGATIF de `check_travaux_persist.py` — le journal des travaux en base (migration 080), sur une base JETABLE (`db_080_neg`) :
#   1. le CODE du dépôt muté ; 2. la MIGRATION mutée, ou absente ([W0] nommé).
#   bash checks/negatif_travaux_persist.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_travaux_persist.py"
SQL="app/db/migrations/080_v3_enquete_travaux.sql"
SCRATCH="${SCRATCH_DB:-db_080_neg}"
DB="app/modules/recherche/fond.py"

IMG=$(docker inspect portfolio-backend --format '{{.Config.Image}}' 2>/dev/null)
if [ -z "${CHECK_DB_URL:-}" ] && [ -f .env ]; then
  CHECK_DB_URL=$(grep -m1 '^DATABASE_URL=' .env | cut -d= -f2-)
fi
[ -n "${CHECK_DB_URL:-}" ] || { echo "FAIL CHECK_DB_URL absente : rien ne serait mesuré"; exit 1; }
SCRATCH_URL="${CHECK_DB_URL%/*}/$SCRATCH"
ADM_CONTENEUR="${ADM_CONTENEUR:-shared-postgres}"
ADM_UTILISATEUR="${ADM_UTILISATEUR:-admin}"
NET="${NET:-coolify}"
MUTEE=$(mktemp)
psql_adm() { docker exec -i "$ADM_CONTENEUR" psql -U "$ADM_UTILISATEUR" -v ON_ERROR_STOP=1 -q "$@"; }

appliquer() {  # $1 = motif, $2 = remplaçant (vides : intacte) ; "SANS" en $1 : la 080 n'est pas appliquée
  local out
  psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" -c "CREATE DATABASE $SCRATCH;" >/dev/null 2>&1 \
    || { echo "ERREUR : base jetable"; return 2; }
  [ "$1" = "SANS" ] && return 0
  psql_adm -d "$SCRATCH" < app/db/migrations/078_v3_enquete_estimations.sql >/dev/null 2>&1 || { echo "ERREUR : 078"; return 1; }
  python3 -c "
import sys, pathlib
s = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')
if sys.argv[2] and sys.argv[2] not in s:
    sys.exit(3)
sys.stdout.write(s.replace(sys.argv[2], sys.argv[3], 1) if sys.argv[2] else s)
" "$SQL" "$1" "$2" > "$MUTEE" || { echo "MOTIF INTROUVABLE"; return 3; }
  out=$(psql_adm -d "$SCRATCH" < "$MUTEE" 2>&1) || { printf '%s\n' "$out"; return 1; }
  printf '%s\n' "$out"
}

echo "── 1. le code du dépôt, muté (base jetable $SCRATCH)"
appliquer "" "" >/dev/null || { echo "FAIL la base jetable ne se prépare pas"; exit 1; }
export CHECK_DB_URL="$SCRATCH_URL"
mutations=(
"$DB¦WHERE t.emetteur = \$1 ORDER BY t.rang\"¦WHERE t.emetteur = \$1 ORDER BY t.rang DESC\"¦[W1] le journal"
"$DB¦d.travail IS NOT NULL AS declare¦false AS declare¦[W1] le journal"
)
source "$(dirname "$0")/_negatif.sh"
( NET="$NET" run_mutations ); partie1=$?

echo
echo "── 2. la migration 080, mutée (base jetable $SCRATCH)"
ok=0; ko=0
lancer_check() {
  docker run --rm --network "$NET" -v "$PWD:/app:ro" -w /app -e PYTHONPATH=/app -e PYTHONDONTWRITEBYTECODE=1 \
    --env-file checks/env.checks -e "CHECK_DB_URL=$SCRATCH_URL" "$IMG" python "$CHECK" 2>&1
}
rougit() {  # $1 = motif SQL, $2 = remplaçant, $3 = assert attendu
  local out rc
  out=$(appliquer "$1" "$2"); rc=$?
  if [ "$rc" -ne 0 ]; then echo "  FAIL $3 — la migration mutée ne s'applique pas : $(printf '%s' "$out" | tail -1)"; ko=$((ko+1)); return; fi
  out=$(lancer_check); rc=$?
  if ! printf '%s' "$out" | grep -q 'vérifications OK'; then echo "  FAIL $3 — contrôle mort avant son bilan"; ko=$((ko+1))
  elif [ "$rc" -eq 0 ]; then echo "  FAIL $3 — le contrôle reste VERT"; ko=$((ko+1))
  elif printf '%s' "$out" | grep -F 'FAIL' | grep -qF -- "$3"; then echo "  ok   $3"; ok=$((ok+1))
  else echo "  FAIL $3 — rouge, mais pas sur l'assert visé : $(printf '%s' "$out" | grep -F FAIL | head -1)"; ko=$((ko+1)); fi
}
out=$(appliquer SANS ""); out=$(lancer_check); rc=$?
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -F 'FAIL' | grep -qF "[W0] migration 080 appliquée sur cette base"; then
  echo "  ok   [W0] la migration 080 absente : échec NOMMÉ"; ok=$((ok+1))
else echo "  FAIL [W0] la migration 080 absente : pas d'échec nommé : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi
if out=$(appliquer "" "") && out=$(lancer_check) && printf '%s' "$out" | grep -q ' 0 échec'; then
  echo "  ok   [sat] la 080 non mutée : contrôle vert"; ok=$((ok+1))
else echo "  FAIL [sat] la 080 non mutée ne passe pas : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi

rougit "nature IN ('ventes', 'societe', 'developpement') AND " "" "[W3] la base refuse une nature inconnue"
rougit "(issue <> 'echec' OR btrim(motif) <> '') AND " "" "[W3] la base refuse un échec sans motif"
rougit " AND (issue <> 'commence' OR modeles_usd + web_usd = 0)" "" "[W3] la base refuse un début qui coûte"
rougit "modeles_usd >= 0 AND " "" "[W3] la base refuse une dépense négative"
rougit " AND le ~ '^\\d{4}-\\d{2}-\\d{2}\$'" "" "[W3] la base refuse une date écrite autrement"
rougit "integer     PRIMARY KEY REFERENCES" "integer     REFERENCES" "[W2] une dépense"
out=$(appliquer "GRANT SELECT, INSERT ON public.enquete_travaux" "GRANT SELECT, INSERT, UPDATE ON public.enquete_travaux"); rc=$?
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q "080/K1"; then echo "  ok   [080/K1] un journal réécrivable : la migration se refuse"; ok=$((ok+1))
else echo "  FAIL [080/K1] la migration mutée s'applique"; ko=$((ko+1)); fi

psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" >/dev/null 2>&1
rm -f "$MUTEE"
echo
echo "============================================================"
echo "partie 2 : $ok ok / $ko FAIL"
[ "$partie1" -eq 0 ] && [ "$ko" -eq 0 ] || exit 1
