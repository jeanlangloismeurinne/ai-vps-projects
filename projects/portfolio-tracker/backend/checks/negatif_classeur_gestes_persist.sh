#!/usr/bin/env bash
# TEST NÉGATIF de `check_classeur_gestes_persist.py` — le journal de vos gestes sur le classeur en base (M7 lot 3,
# migration 072). Sur une base JETABLE (`db_072_neg`, recréée vide ; 063 → 071 appliquées d'abord) :
#
#   1. le CODE du dépôt est muté (harnais `_negatif.sh`), le contrôle joué sur la base où 063 → 072 sont appliquées ;
#   2. la MIGRATION 072 est mutée et appliquée : le contrôle doit rougir sur l'assert visé (chaque refus nommé par sa
#      contrainte), ou la migration se refuser elle-même par sa garde [072/K1] ; SANS elle, l'échec [P0] est nommé.
#
#   bash checks/negatif_classeur_gestes_persist.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_classeur_gestes_persist.py"
SQL="app/db/migrations/072_v3_chiffrage_gestes.sql"
SCRATCH="${SCRATCH_DB:-db_072_neg}"
DB="app/modules/classeur/depot_base.py"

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

appliquer() {  # $1 = motif, $2 = remplaçant (vides : intacte) ; "SANS" en $1 : la 072 n'est pas appliquée
  local out
  psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" -c "CREATE DATABASE $SCRATCH;" >/dev/null 2>&1 \
    || { echo "ERREUR : base jetable"; return 2; }
  for f in 063_v3_emetteurs_et_chef_de_dossier 064_v3_recueil 065_v3_connaissance_etude 066_v3_comptes 067_v3_filtres \
           068_v3_carte 069_v3_carte_chat 070_v3_carte_recherches 073_v3_carte_releves_courrier 071_v3_chiffrage 074_v3_chiffrage_lignes_societe \
           075_v3_chiffrage_prevision_d_un_tiers; do
    psql_adm -d "$SCRATCH" < "app/db/migrations/$f.sql" >/dev/null 2>&1 || { echo "ERREUR : $f préalable"; return 2; }
  done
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

echo "── 1. le code du dépôt, muté (base jetable $SCRATCH, 063-072 intactes)"
appliquer "" "" >/dev/null || { echo "FAIL la base jetable ne se prépare pas"; exit 1; }
export CHECK_DB_URL="$SCRATCH_URL"
mutations=(
# [P1] le journal relu à l'envers.
"$DB¦FROM chiffrage_gestes WHERE emetteur = \$1 ORDER BY rang\", emetteur)¦FROM chiffrage_gestes WHERE emetteur = \$1 ORDER BY rang DESC\", emetteur)¦[P1] les mêmes gestes rendent le même journal en base et en mémoire"
# [P4] le JSON n'est plus passé en texte : avec le codec du service, il serait encodé deux fois.
"$DB¦\"INSERT INTO chiffrage_gestes (emetteur, le, auteur, contenu) VALUES (\$1, \$2, \$3, \$4::text::jsonb) \"¦\"INSERT INTO chiffrage_gestes (emetteur, le, auteur, contenu) VALUES (\$1, \$2, \$3, \$4::jsonb) \"¦(codec JSON)"
)
source "$(dirname "$0")/_negatif.sh"
( NET="$NET" run_mutations ); partie1=$?

echo
echo "── 2. la migration 072, mutée (base jetable $SCRATCH)"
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
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -F 'FAIL' | grep -qF "[P0] migration 072 appliquée sur cette base — tables absentes : chiffrage_gestes"; then
  echo "  ok   [P0] la migration 072 absente : échec NOMMÉ"; ok=$((ok+1))
else echo "  FAIL [P0] la migration 072 absente : pas d'échec nommé : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi
if out=$(appliquer "" "") && out=$(lancer_check) && printf '%s' "$out" | grep -q ' 0 échec'; then
  echo "  ok   [sat] la 072 non mutée : contrôle vert"; ok=$((ok+1))
else echo "  FAIL [sat] la 072 non mutée ne passe pas : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi

rougit "btrim(emetteur) <> '' AND " "" "[P3] émetteur vide refusé"
rougit "AND le ~ '^\d{4}-\d{2}-\d{2}\$'" "" "[P3] date mal formée refusée"
rougit "AND contenu ->> 'auteur' = auteur" "" "[P3] contenu qui contredit sa colonne refusé"
rougit "AND jsonb_typeof(contenu -> 'annule') = 'number', false" ", false" "[P3] annule qui n'est pas un nombre refusé"
rougit "IN ('changer_methode', 'saisir', 'hors_commande')" "IS NOT NULL" "[P3] genre inconnu refusé"
rougit "contenu ->> 'qualification' IN ('propre_au_dossier', 'cause_de_methode')" "COALESCE(contenu ->> 'qualification' IN ('propre_au_dossier', 'cause_de_methode'), true)" \
       "[P3] qualification ABSENTE refusée"
rougit "AND jsonb_array_length(contenu -> 'geste' -> 'ligne') = 2" "" "[P3] ligne qui n'est pas une clé refusée"
rougit "AND length(btrim(contenu -> 'geste' ->> 'motif')) > 0" "" "[P3] motif vide refusé"
rougit "OR btrim(contenu -> 'geste' ->> 'methode') <> '')" "OR true)" "[P3] changer de méthode sans méthode refusé"
rougit "OR btrim(contenu -> 'geste' ->> 'variable') <> '')" "OR true)" "[P3] saisie sans variable refusée"
rougit "AND (contenu -> 'geste' ->> 'bas')::float8 <= (contenu -> 'geste' ->> 'central')::float8" "" "[P3] saisie non ordonnée refusée"
rougit "AND jsonb_typeof(contenu -> 'geste' -> 'central') = 'number'" "" "[P3] saisie non numérique refusée"
# « haut » absent est refusé deux fois : par son type ET par la comparaison qui rend NULL (COALESCE → refus) — la
# mutation retire les deux.
rougit "AND jsonb_typeof(contenu -> 'geste' -> 'haut') = 'number'
                  AND (contenu -> 'geste' ->> 'bas')::float8 <= (contenu -> 'geste' ->> 'central')::float8
                  AND (contenu -> 'geste' ->> 'central')::float8 <= (contenu -> 'geste' ->> 'haut')::float8)))" \
       "AND (contenu -> 'geste' ->> 'bas')::float8 <= (contenu -> 'geste' ->> 'central')::float8)))" \
       "[P3] saisie dont le champ « haut » est ABSENT refusée"
rougit "AND length(btrim(contenu ->> 'motif_annulation')) > 0" "" "[P3] annulation sans motif refusée"
rougit "AND (contenu ->> 'annule')::int < rang" "" "[P3] annulation d'un rang à venir refusée"
rougit "AND (contenu ->> 'annule')::int = 0" "" "[P3] inscription à la fois geste et annulation refusée"
rougit "CREATE TRIGGER chiffrage_gestes_immuable BEFORE UPDATE OR DELETE ON public.chiffrage_gestes
    FOR EACH ROW EXECUTE FUNCTION public.chiffrage_registre_immuable();" "" "[P2] chiffrage_gestes : le trigger d'ajout seul est posé"
out=$(appliquer "GRANT SELECT, INSERT ON public.chiffrage_gestes" "GRANT SELECT, INSERT, UPDATE ON public.chiffrage_gestes"); rc=$?
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q "072/K1"; then echo "  ok   [072/K1] le journal réécrivable par le service : la migration se refuse"; ok=$((ok+1))
else echo "  FAIL [072/K1] la migration mutée s'applique ou se refuse pour une autre raison"; ko=$((ko+1)); fi

psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" >/dev/null 2>&1
rm -f "$MUTEE"
echo
echo "============================================================"
echo "partie 2 : $ok ok / $ko FAIL"
[ "$partie1" -eq 0 ] && [ "$ko" -eq 0 ] || exit 1
