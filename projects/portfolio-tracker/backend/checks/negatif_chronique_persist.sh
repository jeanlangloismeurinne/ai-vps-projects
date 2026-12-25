#!/usr/bin/env bash
# TEST NÉGATIF de `check_chronique_persist.py` — la chronique en base (migration 087), sur une base JETABLE (`db_087_neg`) :
#   1. le CODE du dépôt muté ; 2. la MIGRATION mutée, ou absente ([K0] nommé).
#   bash checks/negatif_chronique_persist.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_chronique_persist.py"
SQL="app/db/migrations/087_v3_chronique.sql"
SCRATCH="${SCRATCH_DB:-db_087_neg}"
DB="app/modules/chronique/contrat.py"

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

appliquer() {  # $1 = motif, $2 = remplaçant (vides : intacte) ; "SANS" en $1 : la 087 n'est pas appliquée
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
"$DB¦ORDER BY chronique_releves.le, genre¦ORDER BY chronique_releves.le DESC, genre¦[K1] relevés"
"$DB¦VALUES (\$1, \$2::text::jsonb) ON CONFLICT (empreinte) DO NOTHING¦VALUES (\$1, \$2::text::jsonb)¦[K1] relevés"
)
source "$(dirname "$0")/_negatif.sh"
( NET="$NET" run_mutations ); partie1=$?

echo
echo "── 2. la migration 087, mutée (base jetable $SCRATCH)"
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
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -F 'FAIL' | grep -qF "[K0] migration 087 appliquée sur cette base"; then
  echo "  ok   [K0] la migration 087 absente : échec NOMMÉ"; ok=$((ok+1))
else echo "  FAIL [K0] la migration 087 absente : pas d'échec nommé : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi
if out=$(appliquer "" "") && out=$(lancer_check) && printf '%s' "$out" | grep -q ' 0 échec'; then
  echo "  ok   [sat] la 087 non mutée : contrôle vert"; ok=$((ok+1))
else echo "  FAIL [sat] la 087 non mutée ne passe pas : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi

rougit "UNIQUE (emetteur, genre, le)" "CHECK (true)" "[K1] relevés et pièces"
rougit "ELSE false END, false)" "ELSE true END, false)" "[K3] la base refuse un genre inconnu"
rougit "jsonb_typeof(contenu -> 'valeur') = 'number' AND " "" "[K3] la base refuse un cours sans montant"
rougit "jsonb_typeof(contenu -> 'valeur') = 'number' AND btrim(contenu ->> 'monnaie') <> ''" "jsonb_typeof(contenu -> 'valeur') = 'number'" "[K3] la base refuse un cours sans monnaie"
rougit "jsonb_typeof(contenu -> 'central') = 'number' AND " "" "[K3] la base refuse une valeur sans montant"
rougit "btrim(contenu ->> 'monnaie') <> '' AND contenu ->> 'piece' IS NOT NULL" "btrim(contenu ->> 'monnaie') <> ''" "[K3] la base refuse une valeur sans ses chiffres"
rougit "btrim(contenu ->> 'fournisseur') <> '' AND " "" "[K3] la base refuse un consensus sans fournisseur"
rougit "btrim(contenu ->> 'fournisseur') <> '' AND contenu ->> 'piece' IS NOT NULL" "btrim(contenu ->> 'fournisseur') <> ''" "[K3] la base refuse un consensus sans ses lignes"
rougit " REFERENCES public.chronique_pieces (empreinte)" "" "[K3] la base refuse une pièce qui n'existe pas"

psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" >/dev/null 2>&1
rm -f "$MUTEE"
echo
echo "============================================================"
echo "partie 2 : $ok ok / $ko FAIL"
[ "$partie1" -eq 0 ] && [ "$ko" -eq 0 ] || exit 1
