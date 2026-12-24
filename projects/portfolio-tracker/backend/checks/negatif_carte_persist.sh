#!/usr/bin/env bash
# TEST NÉGATIF de `check_carte_persist.py` — le rangement en base de la carte (M6 lot 3, migration 068 ; lot 5b-1,
# migration 069 : la dépense du chat). Deux
# parties, sur une base JETABLE (`db_068_neg`, recréée vide ; 063 → 067 appliquées d'abord) :
#
#   1. le CODE du rangement est muté (`carte/depot_base.py`, le passage chez `etude`, harnais `_negatif.sh`), le
#      contrôle joué sur la base jetable où 063 → 068 sont appliquées ;
#   2. la MIGRATION 068 est mutée et appliquée sur la base jetable recréée : le contrôle doit rougir sur l'assert
#      visé, ou la migration se refuser elle-même par sa garde [068/K1].
#
#   bash checks/negatif_carte_persist.sh
#
# Sur le VPS : rien à régler (`shared-postgres`, image de `portfolio-backend`, `DATABASE_URL` du `.env`,
# dont seul le nom de base change). Ailleurs (un conteneur Postgres jetable) : CHECK_DB_URL (son URL
# d'administration), ADM_CONTENEUR, ADM_UTILISATEUR, NET.
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_carte_persist.py"
SQL="app/db/migrations/068_v3_carte.sql"
SQL_CHAT="app/db/migrations/069_v3_carte_chat.sql"
SQL_RECH="app/db/migrations/070_v3_carte_recherches.sql"
SQL_REL="app/db/migrations/073_v3_carte_releves_courrier.sql"
SQL_DEC="app/db/migrations/083_v3_carte_decoupages.sql"
SCRATCH="${SCRATCH_DB:-db_068_neg}"
DB="app/modules/carte/depot_base.py"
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

appliquer() {  # $1 = motif, $2 = remplaçant (vides : intactes), $3 = la migration mutée (068 par défaut) ;
               # 068 puis 069 appliquées ; exit ≠ 0 si une migration lève
  local cible="${3:-$SQL}" m out
  psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" -c "CREATE DATABASE $SCRATCH;" >/dev/null 2>&1 \
    || { echo "ERREUR : base jetable"; return 2; }
  for f in 063_v3_emetteurs_et_chef_de_dossier 064_v3_recueil 065_v3_connaissance_etude 066_v3_comptes 067_v3_filtres; do
    psql_adm -d "$SCRATCH" < "app/db/migrations/$f.sql" >/dev/null 2>&1 || { echo "ERREUR : $f préalable"; return 2; }
  done
  for m in "$SQL" "$SQL_CHAT" "$SQL_RECH" "$SQL_REL" "$SQL_DEC"; do
    if [ "$m" = "$cible" ]; then
      python3 -c "
import sys, pathlib
s = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')
if sys.argv[2] and sys.argv[2] not in s:
    sys.exit(3)
sys.stdout.write(s.replace(sys.argv[2], sys.argv[3], 1) if sys.argv[2] else s)
" "$m" "$1" "$2" > "$MUTEE" || { echo "MOTIF INTROUVABLE"; return 3; }
      out=$(psql_adm -d "$SCRATCH" < "$MUTEE" 2>&1) || { printf '%s\n' "$out"; return 1; }
    else
      out=$(psql_adm -d "$SCRATCH" < "$m" 2>&1) || { printf '%s\n' "$out"; return 1; }
    fi
    printf '%s\n' "$out"
  done
}

echo "── 1. le code du rangement, muté (base jetable $SCRATCH, 063-068 intactes)"
appliquer "" "" >/dev/null || { echo "FAIL la base jetable ne se prépare pas"; exit 1; }
export CHECK_DB_URL="$SCRATCH_URL"
mutations=(
# [B9] les découpages relus à l'envers ne se verraient pas : ceux d'un autre émetteur, si.
"$DB¦FROM profits_decoupages WHERE emetteur = \$1 ORDER BY rang\", emetteur)¦FROM profits_decoupages WHERE emetteur <> \$1 ORDER BY rang\", emetteur)¦[B9] les découpages relevés relus"
# [B1] les cartes relues à l'envers : la plus ancienne (en échec) ferait foi.
"$DB¦FROM profits_cartes WHERE emetteur = \$1 ORDER BY rang\", emetteur)¦FROM profits_cartes WHERE emetteur = \$1 ORDER BY rang DESC\", emetteur)¦[B1] même vue de l'écran en base et en mémoire"
# [B1] les validations relues à l'envers : la plus ancienne ferait foi.
"$DB¦FROM profits_validations WHERE emetteur = \$1 ORDER BY rang\", emetteur)¦FROM profits_validations WHERE emetteur = \$1 ORDER BY rang DESC\", emetteur)¦[B1] même validation en vigueur"
# [B1] les déclarations d'un émetteur comptées pour tous.
"$DB¦FROM profits_declarations WHERE emetteur = \$1\", emetteur)¦FROM profits_declarations WHERE emetteur = \$1 OR true\", emetteur)¦[B5] le passage range en base"
# [B4] le JSON n'est plus passé en texte : avec le codec du service, il serait encodé deux fois.
"$DB¦\"VALUES (\$1, \$2, \$3, \$4, \$5::text::jsonb) RETURNING rang\",¦\"VALUES (\$1, \$2, \$3, \$4, \$5::jsonb) RETURNING rang\",¦(codec JSON)"
# [B6] la dépense du chat relue à l'envers (lot 5b-1).
"$DB¦FROM profits_chat WHERE emetteur = \$1 ORDER BY rang\", emetteur)¦FROM profits_chat WHERE emetteur = \$1 ORDER BY rang DESC\", emetteur)¦[B6] la dépense du chat relue de la base comme en mémoire"
# [B8] vos demandes de relevé lues pour un autre émetteur (migration 073).
"$DB¦FROM profits_releves WHERE emetteur = \$1 ORDER BY rang\", emetteur)¦FROM profits_releves WHERE emetteur <> \$1 ORDER BY rang\", emetteur)¦[B8] vos demandes de relevé relues de la base comme en mémoire"
# [B5] le passage ne range plus les déclarations (chez `etude`, détenteur du passage).
"$TE¦            await CARTE.ranger_envoi(depot_carte, envoi_carte)¦            pass¦[B5] le passage range en base"
)
source "$(dirname "$0")/_negatif.sh"
( NET="$NET" run_mutations ); partie1=$?

echo
echo "── 2. la migration 068, mutée (base jetable $SCRATCH)"
ok=0; ko=0
lancer_check() {
  docker run --rm --network "$NET" -v "$PWD:/app:ro" -w /app -e PYTHONPATH=/app -e PYTHONDONTWRITEBYTECODE=1 \
    --env-file checks/env.checks -e "CHECK_DB_URL=$SCRATCH_URL" "$IMG" python "$CHECK" 2>&1
}
rougit() {  # $1 = motif SQL, $2 = remplaçant, $3 = assert attendu, $4 = migration mutée (068 par défaut)
  local out rc
  out=$(appliquer "$1" "$2" "${4:-$SQL}"); rc=$?
  if [ "$rc" -ne 0 ]; then echo "  FAIL $3 — la migration mutée ne s'applique pas : $(printf '%s' "$out" | tail -1)"; ko=$((ko+1)); return; fi
  out=$(lancer_check); rc=$?
  if ! printf '%s' "$out" | grep -q 'vérifications OK'; then echo "  FAIL $3 — contrôle mort avant son bilan"; ko=$((ko+1))
  elif [ "$rc" -eq 0 ]; then echo "  FAIL $3 — le contrôle reste VERT"; ko=$((ko+1))
  elif printf '%s' "$out" | grep -F 'FAIL' | grep -qF -- "$3"; then echo "  ok   $3"; ok=$((ok+1))
  else echo "  FAIL $3 — rouge, mais pas sur l'assert visé : $(printf '%s' "$out" | grep -F FAIL | head -1)"; ko=$((ko+1)); fi
}
se_refuse() {  # la migration mutée doit LEVER par sa garde [068/K1] ($4 = 069 : par [069/K1])
  local out garde="068/K1"
  [ "${4:-$SQL}" = "$SQL_CHAT" ] && garde="069/K1"
  [ "${4:-$SQL}" = "$SQL_RECH" ] && garde="070/K1"
  [ "${4:-$SQL}" = "$SQL_REL" ] && garde="073/K1"
  if out=$(appliquer "$1" "$2" "${4:-$SQL}"); then echo "  FAIL $3 — la migration mutée s'applique"; ko=$((ko+1))
  elif printf '%s' "$out" | grep -q "$garde"; then echo "  ok   $3"; ok=$((ok+1))
  else echo "  FAIL $3 — refusée, mais pas par [068/K1] : $(printf '%s' "$out" | tail -1)"; ko=$((ko+1)); fi
}
if out=$(appliquer "" "") && out=$(lancer_check) && printf '%s' "$out" | grep -q ' 0 échec'; then
  echo "  ok   [sat] la 068 non mutée : contrôle vert"; ok=$((ok+1))
else echo "  FAIL [sat] la 068 non mutée ne passe pas : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi
for t in profits_cartes profits_declarations profits_validations profits_chat profits_recherches profits_releves; do
  n=$(psql_adm -d "$SCRATCH" -tA -c "SELECT count(*) FROM pg_trigger WHERE tgrelid = 'public.$t'::regclass AND tgname = '${t}_immuable'")
  if [ "$n" = "1" ]; then echo "  ok   [B2] $t : le trigger d'ajout seul est posé"; ok=$((ok+1))
  else echo "  FAIL [B2] $t : trigger d'ajout seul absent"; ko=$((ko+1)); fi
done

rougit "btrim(emetteur) <> '' AND cle ~ '^[0-9a-f]{64}\$' AND empreinte" "btrim(emetteur) <> '' AND empreinte" \
       "[B3] carte : clé mal formée refusée"
rougit "AND cle ~ '^[0-9a-f]{64}\$' AND empreinte ~ '^[0-9a-f]{64}\$')," "AND cle ~ '^[0-9a-f]{64}\$')," \
       "[B3] carte : empreinte mal formée refusée"
rougit "CONSTRAINT profits_cartes_date CHECK (le ~ '^\d{4}-\d{2}-\d{2}\$')," \
       "CONSTRAINT profits_cartes_date CHECK (true)," "[B3] carte : date mal formée refusée"
rougit "        contenu ->> 'emetteur' = emetteur AND contenu ->> 'cle' = cle" \
       "        true AND contenu ->> 'cle' = cle" "[B3] carte : contenu qui contredit ses colonnes refusé"
rougit "        AND contenu -> 'carte' ->> 'emetteur' = emetteur AND" "        AND" \
       "[B3] carte : carte d'un autre émetteur refusée"
rougit "contenu -> 'carte' ->> 'statut_lecture' IN ('lue', 'sans_passage', 'en_echec')" "true" \
       "[B3] carte : statut inconnu refusé"
rougit "(contenu -> 'carte' -> 'depense' ->> 'modeles_usd')::numeric >= 0" "true" \
       "[B3] carte : dépense négative refusée"
rougit "OR ((contenu -> 'relecture' -> 'depense' ->> 'modeles_usd')::numeric >= 0" "OR (true" \
       "[B3] carte : dépense négative du relecteur refusée"
rougit "CONSTRAINT profits_declarations_une_fois UNIQUE (carte)," "" \
       "[B3] une carte déclarée deux fois : refusée"
rougit "    CONSTRAINT profits_declarations_carte FOREIGN KEY (carte, emetteur)
        REFERENCES public.profits_cartes (rang, emetteur)" "    CONSTRAINT profits_declarations_ok CHECK (true)" \
       "[B3] une carte déclarée pour un autre émetteur : refusée"
rougit "AND btrim(contenu ->> 'auteur') NOT IN ('', 'systeme')" "AND btrim(contenu ->> 'auteur') NOT IN ('')" \
       "[B3] validation signée du système : refusée"
rougit "AND length(btrim(contenu ->> 'motif')) >= 10" "AND true" "[B3] validation sans motif suffisant : refusée"
rougit "AND contenu ->> 'carte' ~ '^[0-9a-f]{64}\$' AND" "AND" "[B3] validation sans carte vue : refusée"
rougit "AND jsonb_array_length(contenu -> 'debats') BETWEEN 1 AND 3)," "AND jsonb_array_length(contenu -> 'debats') <= 3)," \
       "[B3] validation sans débat : refusée"
rougit "AND jsonb_array_length(contenu -> 'debats') BETWEEN 1 AND 3)," "AND jsonb_array_length(contenu -> 'debats') >= 1)," \
       "[B3] validation avec trop de débats : refusée"
rougit "CONSTRAINT profits_validations_coherence CHECK (contenu ->> 'emetteur' = emetteur)" \
       "CONSTRAINT profits_validations_coherence CHECK (true)" "[B3] validation qui contredit sa colonne : refusée"
# Sans le trigger, seul le privilège protège : un administrateur (ici, le contrôle) réécrit le registre.
rougit "CREATE TRIGGER profits_cartes_immuable BEFORE UPDATE OR DELETE ON public.profits_cartes
    FOR EACH ROW EXECUTE FUNCTION public.profits_registre_immuable();" "" \
       "[B2] profits_cartes : le trigger d'ajout seul est posé"
se_refuse "GRANT SELECT, INSERT ON public.profits_cartes" \
          "GRANT SELECT, INSERT, UPDATE ON public.profits_cartes" \
          "[068/K1] un registre réécrivable par le service : la migration se refuse"

# ── la migration 069 (lot 5b-1 : la dépense du chat), mutée ──
rougit "        NOT (contenu ?| ARRAY['question', 'reponse', 'texte']))" "        true)" \
       "[B6] chat : le texte d'une question refusé" "$SQL_CHAT"
rougit "AND (contenu -> 'depense' ->> 'web_usd')::numeric >= 0, false))," "AND true, false))," \
       "[B6] chat : dépense web négative refusée" "$SQL_CHAT"
rougit "        (contenu -> 'depense' ->> 'modeles_usd')::numeric >= 0" "        true" \
       "[B6] chat : dépense négative refusée" "$SQL_CHAT"
rougit "AND contenu ->> 'statut' IN ('lue', 'en_echec')" "AND true" "[B6] chat : statut inconnu refusé" "$SQL_CHAT"
rougit "AND contenu ->> 'carte' ~ '^[0-9a-f]{64}\$' AND contenu ->> 'le'" "AND contenu ->> 'le'" \
       "[B6] chat : carte mal formée refusée" "$SQL_CHAT"
rougit "        AND jsonb_typeof(contenu -> 'validations') = 'number' AND" "        AND" \
       "[B6] chat : le nombre de validations écrit en texte, refusé" "$SQL_CHAT"
rougit "AND (contenu ->> 'validations')::int >= 0, false))," "AND (contenu ->> 'validations')::int >= 0))," \
       "[B6] chat : sans le nombre de validations vues, refusée" "$SQL_CHAT"
rougit "        AND (contenu -> 'depense' ->> 'web_usd')::numeric >= 0, false))," "        AND (contenu -> 'depense' ->> 'web_usd')::numeric >= 0))," \
       "[B6] chat : sans dépense, refusée" "$SQL_CHAT"
rougit "        btrim(emetteur) <> '' AND contenu ->> 'emetteur' = emetteur" "        btrim(emetteur) <> ''" \
       "[B6] chat : contenu qui contredit sa colonne refusé" "$SQL_CHAT"
rougit "CREATE TRIGGER profits_chat_immuable BEFORE UPDATE OR DELETE ON public.profits_chat
    FOR EACH ROW EXECUTE FUNCTION public.profits_registre_immuable();" "" \
       "[B2] profits_chat : le trigger d'ajout seul est posé" "$SQL_CHAT"
se_refuse "GRANT SELECT, INSERT ON public.profits_chat" "GRANT SELECT, INSERT, UPDATE ON public.profits_chat" \
          "[069/K1] la dépense du chat réécrivable par le service : la migration se refuse" "$SQL_CHAT"

# ── la migration 070 (lot 5b-2 : vos recherches ciblées), mutée ──
rougit "        NOT (contenu ?| ARRAY['question', 'reponse', 'texte']))" "        true)" \
       "[B7] recherche : le texte d'une question refusé" "$SQL_RECH"
rougit "jsonb_typeof(contenu -> 'decoupages') = 'array'" "true" "[B9] découpages : hors liste, refusé" "$SQL_DEC"
rougit "AND (contenu ->> 'usd')::double precision >= 0" "" "[B9] découpages : dépense négative refusée" "$SQL_DEC"
rougit " AND jsonb_typeof(contenu -> 'documents') = 'number'" "" "[B9] découpages : sans le nombre de documents, refusé" "$SQL_DEC"
rougit "AND contenu ->> 'emetteur' = emetteur" "" "[B9] découpages : contenu qui contredit sa colonne refusé" "$SQL_DEC"
rougit "AND contenu ->> 'par' <> 'systeme' AND" "AND" "[B7] recherche : signée du système, refusée" "$SQL_RECH"
rougit "AND btrim(contenu ->> 'par') <> ''" "" "[B7] recherche : sans auteur, refusée" "$SQL_RECH"
rougit "AND btrim(contenu ->> 'sujet') <> '' AND" "AND" "[B7] recherche : sans sujet, refusée" "$SQL_RECH"
rougit "AND btrim(contenu ->> 'genre') <> '' AND" "AND" "[B7] recherche : sans genre, refusée" "$SQL_RECH"
rougit "        AND jsonb_typeof(contenu -> 'rang_carte') = 'number' AND (contenu ->> 'rang_carte')::int >= 1" "" \
       "[B7] recherche : sans le rang de la carte vue, refusée" "$SQL_RECH"
rougit "AND contenu ->> 'carte' ~ '^[0-9a-f]{64}\$' AND contenu ->> 'le'" "AND contenu ->> 'le'" \
       "[B7] recherche : carte mal formée refusée" "$SQL_RECH"
rougit "AND (contenu ->> 'validations')::int >= 0, false))," "AND (contenu ->> 'validations')::int >= 0))," \
       "[B7] recherche : sans le nombre de validations vues, refusée" "$SQL_RECH"
rougit "        btrim(emetteur) <> '' AND contenu ->> 'emetteur' = emetteur" "        btrim(emetteur) <> ''" \
       "[B7] recherche : contenu qui contredit sa colonne refusé" "$SQL_RECH"
rougit "CREATE TRIGGER profits_recherches_immuable BEFORE UPDATE OR DELETE ON public.profits_recherches
    FOR EACH ROW EXECUTE FUNCTION public.profits_registre_immuable();" "" \
       "[B2] profits_recherches : le trigger d'ajout seul est posé" "$SQL_RECH"
se_refuse "GRANT SELECT, INSERT ON public.profits_recherches" "GRANT SELECT, INSERT, UPDATE ON public.profits_recherches" \
          "[070/K1] vos recherches réécrivables par le service : la migration se refuse" "$SQL_RECH"

# ── la migration 073 (M4 rouvert, lot C bis : vos demandes de relever la carte avec le courrier), mutée ──
rougit "AND contenu ->> 'par' <> 'systeme' AND" "AND" "[B8] relevé : signé du système, refusé" "$SQL_REL"
rougit "AND btrim(contenu ->> 'par') <> ''" "" "[B8] relevé : sans auteur, refusé" "$SQL_REL"
rougit " AND jsonb_array_length(contenu -> 'documents') >= 1" "" "[B8] relevé : sans document, refusé" "$SQL_REL"
rougit "AND jsonb_typeof(contenu -> 'documents') = 'array' AND jsonb_array_length(contenu -> 'documents') >= 1" \
       "AND true" "[B8] relevé : documents hors liste, refusé" "$SQL_REL"
rougit "        AND jsonb_typeof(contenu -> 'rang_carte') = 'number' AND (contenu ->> 'rang_carte')::int >= 1" "" \
       "[B8] relevé : sans le rang de la carte vue, refusé" "$SQL_REL"
rougit "AND contenu ->> 'carte' ~ '^[0-9a-f]{64}\$' AND contenu ->> 'le'" "AND contenu ->> 'le'" \
       "[B8] relevé : carte mal formée refusée" "$SQL_REL"
rougit " AND contenu ->> 'le' ~ '^\d{4}-\d{2}-\d{2}\$'" "" "[B8] relevé : date mal formée refusée" "$SQL_REL"
rougit "        btrim(emetteur) <> '' AND contenu ->> 'emetteur' = emetteur" "        btrim(emetteur) <> ''" \
       "[B8] relevé : contenu qui contredit sa colonne refusé" "$SQL_REL"
rougit "CREATE TRIGGER profits_releves_immuable BEFORE UPDATE OR DELETE ON public.profits_releves
    FOR EACH ROW EXECUTE FUNCTION public.profits_registre_immuable();" "" \
       "[B2] profits_releves : le trigger d'ajout seul est posé" "$SQL_REL"
se_refuse "GRANT SELECT, INSERT ON public.profits_releves" "GRANT SELECT, INSERT, UPDATE ON public.profits_releves" \
          "[073/K1] vos demandes de relevé réécrivables par le service : la migration se refuse" "$SQL_REL"

psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" >/dev/null 2>&1
rm -f "$MUTEE"
echo
echo "============================================================"
echo "partie 2 : $ok ok / $ko FAIL"
[ "$partie1" -eq 0 ] && [ "$ko" -eq 0 ] || exit 1
