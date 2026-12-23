#!/usr/bin/env bash
# TEST NÉGATIF de `check_carnet_persist.py` — le carnet de faits en base (migration 076), sur une base JETABLE (`db_076_neg`) :
#   1. le CODE du dépôt muté ; 2. la MIGRATION mutée (chaque refus nommé par sa contrainte), ou absente ([P0] nommé).
#   bash checks/negatif_carnet_persist.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_carnet_persist.py"
SQL="app/db/migrations/076_v3_carnet.sql"
SCRATCH="${SCRATCH_DB:-db_076_neg}"
DB="app/modules/carnet/depot_base.py"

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

appliquer() {  # $1 = motif, $2 = remplaçant (vides : intacte) ; "SANS" en $1 : la 076 n'est pas appliquée
  local out
  psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" -c "CREATE DATABASE $SCRATCH;" >/dev/null 2>&1 \
    || { echo "ERREUR : base jetable"; return 2; }
  [ "$1" = "SANS" ] && return 0
  python3 -c "
import sys, pathlib
s = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')
if sys.argv[2] and sys.argv[2] not in s:
    sys.exit(3)
sys.stdout.write(s.replace(sys.argv[2], sys.argv[3], 1) if sys.argv[2] else s)
" "$SQL" "$1" "$2" > "$MUTEE" || { echo "MOTIF INTROUVABLE"; return 3; }
  out=$(psql_adm -d "$SCRATCH" < "$MUTEE" 2>&1) || { printf '%s\n' "$out"; return 1; }
  sed "${MUT77:-}" app/db/migrations/077_v3_carnet_base.sql | psql_adm -d "$SCRATCH" >/dev/null 2>&1 || { echo "ERREUR : 077"; return 1; }
  printf '%s\n' "$out"
}

echo "── 1. le code du dépôt, muté (base jetable $SCRATCH)"
appliquer "" "" >/dev/null || { echo "FAIL la base jetable ne se prépare pas"; exit 1; }
export CHECK_DB_URL="$SCRATCH_URL"
mutations=(
"$DB¦ORDER BY rang\",¦ORDER BY rang DESC\",¦[P1] les mêmes notes rendent la même lecture"
"$DB¦\$4, \$5::text::jsonb) \"¦\$4, \$5::jsonb) \"¦[P1] (codec JSON)"
)
source "$(dirname "$0")/_negatif.sh"
( NET="$NET" run_mutations ); partie1=$?

echo
echo "── 2. la migration 076, mutée (base jetable $SCRATCH)"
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
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -F 'FAIL' | grep -qF "[P0] migrations 076 et 077 appliquées sur cette base — tables absentes : carnet_notes"; then
  echo "  ok   [P0] la migration 076 absente : échec NOMMÉ"; ok=$((ok+1))
else echo "  FAIL [P0] la migration 076 absente : pas d'échec nommé : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi
if out=$(appliquer "" "") && out=$(lancer_check) && printf '%s' "$out" | grep -q ' 0 échec'; then
  echo "  ok   [sat] la 076 non mutée : contrôle vert"; ok=$((ok+1))
else echo "  FAIL [sat] la 076 non mutée ne passe pas : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi

MUT77="s/ AND jsonb_array_length(contenu -> 'contient') > 0//" rougit "" "" "[P3] refusé par la base : base sans fait"
MUT77="s/, 'base')/, 'base', 'note')/" rougit "" "" "[P3] refusé par la base : genre inconnu"
MUT77="s/ AND le ~ '[^']*'//" rougit "" "" "[P3] refusé par la base : date mal formée"
rougit "AND btrim(contenu ->> 'perimetre') <> ''" "" "[P3] refusé par la base : fait sans périmètre"
rougit "btrim(contenu -> 'preuve' ->> 'phrase') <> '' AND" "" "[P3] refusé par la base : fait sans phrase"
rougit "AND contenu ->> 'statut' IN ('realise', 'prevu')" "" "[P3] refusé par la base : fait sans statut"
rougit "AND (contenu ->> 'bas')::float8 <= (contenu ->> 'central')::float8" "" "[P3] refusé par la base : fourchette à l'envers"
rougit "contenu ->> 'emetteur' = emetteur AND" "" "[P3] refusé par la base : fait d'un autre émetteur"
rougit "length(btrim(contenu ->> 'motif')) >= 5 AND" "" "[P3] refusé par la base : rature sans motif"
rougit "btrim(contenu ->> 'mots') <> '' AND" "" "[P3] refusé par la base : recherche sans mots"
rougit "CREATE TRIGGER carnet_notes_immuable BEFORE UPDATE OR DELETE ON public.carnet_notes
    FOR EACH ROW EXECUTE FUNCTION public.carnet_registre_immuable();" "" "[P2] le carnet est en ajout seul"
rougit "    CONSTRAINT carnet_notes_unique UNIQUE (emetteur, genre, cle),
" "" "[P1]"
out=$(appliquer "GRANT SELECT, INSERT ON public.carnet_notes" "GRANT SELECT, INSERT, UPDATE ON public.carnet_notes"); rc=$?
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q "076/K1"; then echo "  ok   [076/K1] le carnet réécrivable : la migration se refuse"; ok=$((ok+1))
else echo "  FAIL [076/K1] la migration mutée s'applique"; ko=$((ko+1)); fi

psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" >/dev/null 2>&1
rm -f "$MUTEE"
echo
echo "============================================================"
echo "partie 2 : $ok ok / $ko FAIL"
[ "$partie1" -eq 0 ] && [ "$ko" -eq 0 ] || exit 1
