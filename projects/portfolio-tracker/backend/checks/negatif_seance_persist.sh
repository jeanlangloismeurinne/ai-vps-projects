#!/usr/bin/env bash
# TEST NÉGATIF de `check_seance_persist.py` — la séance en base (migration 086), sur une base JETABLE (`db_086_neg`) :
#   1. le CODE du dépôt muté ; 2. la MIGRATION mutée, ou absente ([W0] nommé).
#   bash checks/negatif_seance_persist.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_seance_persist.py"
SQL="app/db/migrations/086_v3_seance.sql"
SCRATCH="${SCRATCH_DB:-db_086_neg}"
DB="app/modules/seance/contrat.py"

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

appliquer() {  # $1 = motif, $2 = remplaçant (vides : intacte) ; "SANS" en $1 : la 086 n'est pas appliquée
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
  printf '%s\n' "$out"
}

echo "── 1. le code du dépôt, muté (base jetable $SCRATCH)"
appliquer "" "" >/dev/null || { echo "FAIL la base jetable ne se prépare pas"; exit 1; }
export CHECK_DB_URL="$SCRATCH_URL"
mutations=(
"$DB¦WHERE emetteur = \$1 ORDER BY rang\"¦WHERE emetteur = \$1 ORDER BY rang DESC\"¦[W1] décisions"
"$DB¦ ON CONFLICT (emetteur, remplace) DO NOTHING RETURNING rang\"¦ RETURNING rang\"¦[W2] deux signatures"
)
source "$(dirname "$0")/_negatif.sh"
( NET="$NET" run_mutations ); partie1=$?

echo
echo "── 2. la migration 086, mutée (base jetable $SCRATCH)"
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
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -F 'FAIL' | grep -qF "[W0] migration 086 appliquée sur cette base"; then
  echo "  ok   [W0] la migration 086 absente : échec NOMMÉ"; ok=$((ok+1))
else echo "  FAIL [W0] la migration 086 absente : pas d'échec nommé : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi
if out=$(appliquer "" "") && out=$(lancer_check) && printf '%s' "$out" | grep -q ' 0 échec'; then
  echo "  ok   [sat] la 086 non mutée : contrôle vert"; ok=$((ok+1))
else echo "  FAIL [sat] la 086 non mutée ne passe pas : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi

rougit "UNIQUE (emetteur, remplace)" "CHECK (true)" "[W1] décisions et constats"
rougit "UNIQUE (decision, cle)" "CHECK (true)" "[W1] décisions et constats"
rougit "contenu ->> 'decision' IN ('investir', 'attendre', 'ecarter', 'sortir') AND " "" "[W3] la base refuse une décision inconnue"
rougit "jsonb_typeof(contenu -> 'reserves') = 'array', false" "jsonb_typeof(contenu -> 'reserves') = 'array', true" "[W3] la base refuse une décision absente"
rougit " AND contenu ->> 'conviction' IN ('faible', 'moyenne', 'forte')" "" "[W3] la base refuse une conviction absente"
rougit "length(btrim(contenu ->> 'motif')) >= 10 AND " "" "[W3] la base refuse un motif trop court"
rougit "btrim(contenu ->> 'auteur') <> '' AND contenu ->> 'le'" "contenu ->> 'le'" "[W3] la base refuse une décision sans auteur"
rougit "contenu ->> 'revue_le' > contenu ->> 'le'" "true" "[W3] la base refuse une revue passée"
rougit "jsonb_typeof(contenu -> 'prix_max') = 'number'" "true" "[W3] la base refuse un achat sans prix maximal"
rougit "AND contenu -> 'photo' ->> 'empreinte' = contenu ->> 'empreinte'" "" "[W3] la base refuse la photo d'un autre mémo"
rougit "contenu ->> 'niveau' IN ('dit', 'a_lire', 'revue_demandee') AND " "" "[W3] la base refuse un niveau inconnu"
rougit "contenu ->> 'genre' <> 'vous' OR " "true OR " "[W3] la base refuse votre lecture sans auteur"

psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" >/dev/null 2>&1
rm -f "$MUTEE"
echo
echo "============================================================"
echo "partie 2 : $ok ok / $ko FAIL"
[ "$partie1" -eq 0 ] && [ "$ko" -eq 0 ] || exit 1
