#!/usr/bin/env bash
# TEST NÉGATIF de `check_filtres_persist.py` — le rangement en base des filtres (M5 lot 3, migration
# 067). Deux parties, sur une base JETABLE (`db_067_neg`, recréée vide ; 063 → 066 appliquées d'abord) :
#
#   1. le CODE du rangement est muté (`filtres/depot_base.py`, le passage chez `etude`, harnais
#      `_negatif.sh`), le contrôle joué sur la base jetable où 063 → 067 sont appliquées ;
#   2. la MIGRATION 067 est mutée et appliquée sur la base jetable recréée : le contrôle doit rougir
#      sur l'assert visé, ou la migration se refuser elle-même par sa garde [067/K1].
#
#   bash checks/negatif_filtres_persist.sh
#
# Sur le VPS : rien à régler (`shared-postgres`, image de `portfolio-backend`, `DATABASE_URL` du `.env`,
# dont seul le nom de base change). Ailleurs (un conteneur Postgres jetable) : CHECK_DB_URL (son URL
# d'administration), ADM_CONTENEUR, ADM_UTILISATEUR, NET.
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_filtres_persist.py"
SQL="app/db/migrations/067_v3_filtres.sql"
SCRATCH="${SCRATCH_DB:-db_067_neg}"
DB="app/modules/filtres/depot_base.py"
TE="app/modules/etude/coeur.py"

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

appliquer() {  # $1 = motif, $2 = remplaçant (vides : 067 intacte) ; exit ≠ 0 si une migration lève
  psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" -c "CREATE DATABASE $SCRATCH;" >/dev/null 2>&1 \
    || { echo "ERREUR : base jetable"; return 2; }
  for f in 063_v3_emetteurs_et_chef_de_dossier 064_v3_recueil 065_v3_connaissance_etude 066_v3_comptes; do
    psql_adm -d "$SCRATCH" < "app/db/migrations/$f.sql" >/dev/null 2>&1 || { echo "ERREUR : $f préalable"; return 2; }
  done
  python3 -c "
import sys, pathlib
s = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')
if sys.argv[2] and sys.argv[2] not in s:
    sys.exit(3)
sys.stdout.write(s.replace(sys.argv[2], sys.argv[3], 1) if sys.argv[2] else s)
" "$SQL" "$1" "$2" > "$MUTEE" || { echo "MOTIF INTROUVABLE"; return 3; }
  psql_adm -d "$SCRATCH" < "$MUTEE" 2>&1
}

echo "── 1. le code du rangement, muté (base jetable $SCRATCH, 063-067 intactes)"
appliquer "" "" >/dev/null || { echo "FAIL la base jetable ne se prépare pas"; exit 1; }
export CHECK_DB_URL="$SCRATCH_URL"
mutations=(
# [B1] les versions relues à l'envers : la plus ancienne ferait foi.
"$DB¦FROM filtres_versions WHERE emetteur = \$1 ORDER BY rang\", emetteur)¦FROM filtres_versions WHERE emetteur = \$1 ORDER BY rang DESC\", emetteur)¦[B1] FICTIVE-FILTRES-PERSIST : même vue de l'écran en base et en mémoire"
# [B1] les gestes d'un émetteur vus par tous.
"$DB¦FROM filtres_gestes WHERE emetteur = \$1 ORDER BY rang\", emetteur)¦FROM filtres_gestes WHERE emetteur = \$1 OR true ORDER BY rang\", emetteur)¦[B1] NVDA-PERSIST : même vue de l'écran en base et en mémoire"
# [B1] les déclarations d'un émetteur comptées pour tous.
"$DB¦FROM filtres_declarations WHERE emetteur = \$1\", emetteur)¦FROM filtres_declarations WHERE emetteur = \$1 OR true\", emetteur)¦[B1] NVDA-PERSIST : mêmes lectures, déclarations et geste en vigueur"
# [B4] le JSON n'est plus passé en texte : avec le codec du service, il serait encodé deux fois.
"$DB¦\"VALUES (\$1, \$2, \$3, \$4::text::jsonb)\",¦\"VALUES (\$1, \$2, \$3, \$4::jsonb)\",¦(codec JSON)"
# [B5] le passage ne range plus les déclarations (chez `etude`, détenteur du passage).
"$TE¦            await FILTRES.ranger_envoi(depot_filtres, envoi_filtres)¦            pass¦[B5] le passage range en base"
)
source "$(dirname "$0")/_negatif.sh"
( NET="$NET" run_mutations ); partie1=$?

echo
echo "── 2. la migration 067, mutée (base jetable $SCRATCH)"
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
se_refuse() {  # la migration mutée doit LEVER par sa garde [067/K1]
  local out
  if out=$(appliquer "$1" "$2"); then echo "  FAIL $3 — la migration mutée s'applique"; ko=$((ko+1))
  elif printf '%s' "$out" | grep -q '067/K1'; then echo "  ok   $3"; ok=$((ok+1))
  else echo "  FAIL $3 — refusée, mais pas par [067/K1] : $(printf '%s' "$out" | tail -1)"; ko=$((ko+1)); fi
}
if out=$(appliquer "" "") && out=$(lancer_check) && printf '%s' "$out" | grep -q ' 0 échec'; then
  echo "  ok   [sat] la 067 non mutée : contrôle vert"; ok=$((ok+1))
else echo "  FAIL [sat] la 067 non mutée ne passe pas : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi
for t in filtres_lectures filtres_declarations filtres_versions filtres_gestes; do
  n=$(psql_adm -d "$SCRATCH" -tA -c "SELECT count(*) FROM pg_trigger WHERE tgrelid = 'public.$t'::regclass AND tgname = '${t}_immuable'")
  if [ "$n" = "1" ]; then echo "  ok   [B2] $t : le trigger d'ajout seul est posé"; ok=$((ok+1))
  else echo "  FAIL [B2] $t : trigger d'ajout seul absent"; ko=$((ko+1)); fi
done

rougit "CHECK (btrim(emetteur) <> '' AND empreinte ~ '^[0-9a-f]{64}\$')," "CHECK (btrim(emetteur) <> '')," \
       "[B3] version : empreinte mal formée refusée"
rougit "CONSTRAINT filtres_versions_date CHECK (etabli_le ~ '^\d{4}-\d{2}-\d{2}\$')," \
       "CONSTRAINT filtres_versions_date CHECK (true)," "[B3] version : date mal formée refusée"
rougit "        contenu ->> 'emetteur' = emetteur AND contenu ->> 'empreinte' = empreinte" \
       "        true AND contenu ->> 'empreinte' = empreinte" "[B3] version : contenu qui contredit ses colonnes refusé"
rougit "AND contenu ->> 'etabli_le' = etabli_le AND contenu -> 'filtres' ->> 'emetteur' = emetteur)," \
       "AND contenu ->> 'etabli_le' = etabli_le)," "[B3] version : filtres d'un autre émetteur refusés"
rougit "CHECK (jsonb_array_length(contenu -> 'filtres' -> 'filtres') = 5)" "CHECK (true)" \
       "[B3] version : pas cinq filtres, refusée"
rougit "CHECK (btrim(emetteur) <> '' AND cle ~ '^[0-9a-f]{64}\$')," "CHECK (btrim(emetteur) <> '')," \
       "[B3] lecture : clé mal formée refusée"
rougit "        AND contenu -> 'lectures' ->> 'emetteur' = emetteur AND contenu -> 'lectures' ->> 'le' = le)," \
       "        AND contenu -> 'lectures' ->> 'le' = le)," "[B3] lecture : lectures d'un autre émetteur refusées"
rougit "(contenu -> 'lectures' -> 'depense' ->> 'modeles_usd')::numeric >= 0" "true" \
       "[B3] lecture : dépense négative refusée"
rougit "CONSTRAINT filtres_declarations_une_fois UNIQUE (lecture)," "" \
       "[B3] une lecture déclarée deux fois : refusée"
rougit "    CONSTRAINT filtres_declarations_lecture FOREIGN KEY (lecture, emetteur)
        REFERENCES public.filtres_lectures (rang, emetteur)" "    CONSTRAINT filtres_declarations_ok CHECK (true)" \
       "[B3] une lecture déclarée pour un autre émetteur : refusée"
rougit "contenu ->> 'geste' IN ('continuer', 'arreter')" "true" "[B3] geste inconnu : refusé"
rougit "NOT IN ('', 'systeme')" "NOT IN ('')" "[B3] geste signé du système : refusé"
rougit "AND length(btrim(contenu ->> 'motif')) >= 10" "AND true" "[B3] geste sans motif suffisant : refusé"
rougit "AND contenu ->> 'version' ~ '^[0-9a-f]{64}\$' AND" "AND" "[B3] geste sans version vue : refusé"
rougit "CONSTRAINT filtres_gestes_coherence CHECK (contenu ->> 'emetteur' = emetteur)" \
       "CONSTRAINT filtres_gestes_coherence CHECK (true)" "[B3] geste qui contredit sa colonne : refusé"
# Sans le trigger, seul le privilège protège : un administrateur (ici, le contrôle) réécrit le registre.
rougit "CREATE TRIGGER filtres_versions_immuable BEFORE UPDATE OR DELETE ON public.filtres_versions
    FOR EACH ROW EXECUTE FUNCTION public.filtres_registre_immuable();" "" \
       "[B2] filtres_versions : le trigger d'ajout seul est posé"
se_refuse "GRANT SELECT, INSERT ON public.filtres_lectures" \
          "GRANT SELECT, INSERT, UPDATE ON public.filtres_lectures" \
          "[067/K1] un registre réécrivable par le service : la migration se refuse"

psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" >/dev/null 2>&1
rm -f "$MUTEE"
echo
echo "============================================================"
echo "partie 2 : $ok ok / $ko FAIL"
[ "$partie1" -eq 0 ] && [ "$ko" -eq 0 ] || exit 1
