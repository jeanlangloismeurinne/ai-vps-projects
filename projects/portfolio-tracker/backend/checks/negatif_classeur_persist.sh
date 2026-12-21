#!/usr/bin/env bash
# TEST NÉGATIF de `check_classeur_persist.py` — le rangement en base du classeur (M7 lot 2, migration 071). Deux
# parties, sur une base JETABLE (`db_071_neg`, recréée vide ; 063 → 070 appliquées d'abord) :
#
#   1. le CODE du rangement est muté (`classeur/*.py`, le passage chez `etude`, harnais `_negatif.sh`), le contrôle
#      joué sur la base jetable où 063 → 071 sont appliquées ;
#   2. la MIGRATION 071 est mutée et appliquée sur la base jetable recréée : le contrôle doit rougir sur l'assert
#      visé (chaque refus est nommé par sa contrainte), ou la migration se refuser elle-même par sa garde [071/K1] ;
#      et SANS la migration, le contrôle doit échouer par l'assert [B0] nommé (jamais un saut).
#
#   bash checks/negatif_classeur_persist.sh
#
# Sur le VPS : rien à régler (`shared-postgres`, image de `portfolio-backend`, `DATABASE_URL` du `.env`,
# dont seul le nom de base change). Ailleurs (un conteneur Postgres jetable) : CHECK_DB_URL (son URL
# d'administration), ADM_CONTENEUR, ADM_UTILISATEUR, NET.
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_classeur_persist.py"
SQL="app/db/migrations/071_v3_chiffrage.sql"
SQL72="app/db/migrations/072_v3_chiffrage_gestes.sql"
SQL74="app/db/migrations/074_v3_chiffrage_lignes_societe.sql"   # lot 5 : le genre « societe » ; la contrainte des lignes y vit désormais
SQL75="app/db/migrations/075_v3_chiffrage_prevision_d_un_tiers.sql"   # lot 7 : la prévision d'un tiers ; la contrainte des cases y vit désormais
SCRATCH="${SCRATCH_DB:-db_071_neg}"
DB="app/modules/classeur/depot_base.py"
CO="app/modules/classeur/coeur.py"
DO="app/modules/classeur/dossier.py"
RA="app/modules/classeur/rangement.py"
SE="app/modules/classeur/serialisation.py"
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

appliquer() {  # $1 = motif, $2 = remplaçant (vides : intactes) ; le motif est cherché dans la migration la plus récente
               # qui le porte (075, puis 074, puis 071 : la contrainte vit là où elle a été remplacée en dernier) ; les
               # autres sont appliquées intactes, dans l'ordre 071, 072, 074, 075 ; "SANS" en $1 : aucune du classeur ;
               # "SANS74" : 071 et 072 seules ; "SANS75" : 071, 072, 074 ; exit ≠ 0 si une migration lève
  local m out f cible="" tout=""
  psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" -c "CREATE DATABASE $SCRATCH;" >/dev/null 2>&1 \
    || { echo "ERREUR : base jetable"; return 2; }
  for f in 063_v3_emetteurs_et_chef_de_dossier 064_v3_recueil 065_v3_connaissance_etude 066_v3_comptes 067_v3_filtres \
           068_v3_carte 069_v3_carte_chat 070_v3_carte_recherches 073_v3_carte_releves_courrier; do
    psql_adm -d "$SCRATCH" < "app/db/migrations/$f.sql" >/dev/null 2>&1 || { echo "ERREUR : $f préalable"; return 2; }
  done
  [ "$1" = "SANS" ] && return 0
  local chaine=("$SQL" "$SQL72" "$SQL74" "$SQL75")
  [ "$1" = "SANS74" ] && chaine=("$SQL" "$SQL72")
  [ "$1" = "SANS75" ] && chaine=("$SQL" "$SQL72" "$SQL74")
  case "$1" in SANS74|SANS75) set -- "" "";; esac
  if [ -n "$1" ]; then
    for f in "$SQL75" "$SQL74" "$SQL"; do
      if grep -qF -- "$1" "$f"; then cible="$f"; break; fi
    done
    [ -n "$cible" ] || { echo "MOTIF INTROUVABLE"; return 3; }
  fi
  for f in "${chaine[@]}"; do
    if [ "$f" = "$cible" ]; then
      python3 -c "
import sys, pathlib
s = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')
sys.stdout.write(s.replace(sys.argv[2], sys.argv[3], 1))
" "$f" "$1" "$2" > "$MUTEE"
      out=$(psql_adm -d "$SCRATCH" < "$MUTEE" 2>&1) || { printf '%s\n' "$tout$out"; return 1; }
    else
      out=$(psql_adm -d "$SCRATCH" < "$f" 2>&1) || { printf '%s\n' "$tout$out"; return 1; }
    fi
    tout="$tout$out
"
  done
  printf '%s\n' "$tout"
}

echo "── 1. le code du rangement, muté (base jetable $SCRATCH, 063-071 intactes)"
appliquer "" "" >/dev/null || { echo "FAIL la base jetable ne se prépare pas"; exit 1; }
export CHECK_DB_URL="$SCRATCH_URL"
mutations=(
# [B1] les classeurs relus à l'envers : le plus ancien ferait foi.
"$DB¦FROM chiffrage_classeurs WHERE emetteur = \$1 ORDER BY rang\", emetteur)¦FROM chiffrage_classeurs WHERE emetteur = \$1 ORDER BY rang DESC\", emetteur)¦[B1] NVDA : les mêmes gestes rendent la même lecture en base et en mémoire"
# [B4] le JSON n'est plus passé en texte : avec le codec du service, il serait encodé deux fois.
"$DB¦VALUES (\$1, \$2, \$3, \$4::text::jsonb) \"¦VALUES (\$1, \$2, \$3, \$4::jsonb) \"¦(codec JSON)"
# [B1] la clé ignore les comptes : des comptes changés ne referaient pas le classeur.
"$CO¦entrees = [version_contrat, version_referentiel, carte_, comptes_, specialite]¦entrees = [version_contrat, version_referentiel, carte_, '', specialite]¦[B1] NVDA : des comptes changés : un troisième classeur"
# [B1] la clé ignore la spécialité.
"$CO¦entrees = [version_contrat, version_referentiel, carte_, comptes_, specialite]¦entrees = [version_contrat, version_referentiel, carte_, comptes_, '']¦[B1] NVDA : une autre spécialité : un autre classeur, à côté"
# [B1] la clé ignore la version du référentiel (la méthode change, le classeur ne se refait pas).
"$CO¦entrees = [version_contrat, version_referentiel, carte_, comptes_, specialite]¦entrees = [version_contrat, '', carte_, comptes_, specialite]¦[B1] NVDA : la clé change avec la carte retenue"
# [B1] la clé ignore la carte retenue : votre correction ne referait pas le classeur.
"$CO¦entrees = [version_contrat, version_referentiel, carte_, comptes_, specialite]¦entrees = [version_contrat, version_referentiel, '', comptes_, specialite]¦[B1] NVDA : votre correction change la carte retenue"
# [B1] vos corrections ne sont plus rejouées : la carte retenue serait la carte relevée.
"$DO¦    gestes = await m6.gestes_retenus(carte_depot, emetteur, rangee.carte) if validation is not None else ()¦    gestes = ()¦[B1] NVDA : votre correction change la carte retenue"
# [B1] une carte refaite depuis votre validation n'est plus signalée.
"$DO¦        if validation.carte != rangee.empreinte:¦        if False:¦[B1] NVDA : une carte refaite depuis votre validation"
# [B1] le classeur s'établit sans que vous ayez validé la carte.
"$DO¦        if validation is None:¦        if False:¦[B1] NVDA : sans votre validation de la carte, le classeur attend"
# [B1] la même clé : le classeur est refait à chaque passage.
"$DO¦        if existant is not None:¦        if False:¦[B1] NVDA : validé, le classeur est établi et rangé ; la même clé, rien n'est refait (H9)"
# [B1] le classeur relu n'est plus celui qu'on a rangé (les tuples deviennent des listes).
"$SE¦            return tuple(_relire(args[0], v, tolerant) for v in valeur)¦            return list(_relire(args[0], v, tolerant) for v in valeur)¦[B1] NVDA : retour aux entrées d'avant"
# [B3] le rangement ne refuse plus un classeur qui contredit le contrat.
"$RA¦    if manques:¦    if False:¦[B3] code : un publié sans pièce est refusé avant la base"
# [B3] un publié sans pièce n'est plus un défaut.
"$CO¦            if c.origine == C.PUBLIE and not c.pieces:¦            if False:¦[B3] code : un publié sans pièce est refusé avant la base"
# [B3] une clé déjà rangée n'est plus refusée par le rangement.
"$RA¦    if await de_cle(depot, classeur.emetteur, cle) is not None:¦    if False:¦[B3] code : la même clé ne se range pas deux fois"
# [B5] le passage ne range plus le classeur dans le dépôt du monde.
"$TE¦    depot_classeur = monde.classeurs if monde.classeurs is not None else CLASSEUR.DepotMemoire()¦    depot_classeur = CLASSEUR.DepotMemoire()¦[B5] validée, la carte laisse le pas du classeur s'exécuter"
# [B5] le classeur s'établit sans votre validation (la lecture humaine de la carte passe pour coupée).
"$TE¦            \"validation_requise\": bool(¦            \"validation_requise\": False and bool(¦[B5] avant votre validation de la carte : le pas du classeur n'est pas fait"
# [B5] le pas du classeur ne dépend plus de celui de la carte.
"$TE¦        CLASSEUR.pas_classeur(noms[\"classeur\"], vue_classeur, apres=(noms[\"carte\"],)),¦        CLASSEUR.pas_classeur(noms[\"classeur\"], vue_classeur, apres=()),¦[B5] avant votre validation de la carte : le pas du classeur n'est pas fait"
# [B5] un classeur refait sur un pas déjà fait ne rouvre pas le pas.
"$TE¦            if (vue_classeur is not None and vue_classeur.nouveau¦            if (False and vue_classeur is not None and vue_classeur.nouveau¦[B5] revalidée avec une correction"
# [B6] le pas déclare une dépense.
"$DO¦        return CD.Resultat(CD.FAIT, motif=bilan(vue.rangee))¦        return CD.Resultat(CD.FAIT, depense=CD.Depense(0.01), motif=bilan(vue.rangee))¦[B6] classeur établi : le pas est fait, avec son bilan, sans aucune dépense"
# [B6] le pas ne dépend plus de la carte.
"$DO¦apres=tuple(apres), executer¦apres=(), executer¦[B6] le pas s'ouvre après la carte"
# [B6] une carte jamais lue fait attendre le pas sans fin.
"$DO¦        if vue.sans_carte:¦        if False:¦[B6] carte jamais lue : indisponible"
# [B6] « pas de base » passe pour un classeur fait.
"$DO¦        if vue.rangee.classeur.etat == C.PAS_DE_BASE:¦        if False:¦[B6] sans compte de résultat : indisponible"
)
source "$(dirname "$0")/_negatif.sh"
( NET="$NET" run_mutations ); partie1=$?

echo
echo "── 2. la migration 071, mutée (base jetable $SCRATCH)"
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
se_refuse() {  # la migration mutée doit LEVER par sa garde [071/K1]
  local out
  if out=$(appliquer "$1" "$2"); then echo "  FAIL $3 — la migration mutée s'applique"; ko=$((ko+1))
  elif printf '%s' "$out" | grep -q "071/K1"; then echo "  ok   $3"; ok=$((ok+1))
  else echo "  FAIL $3 — refusée, mais pas par [071/K1] : $(printf '%s' "$out" | tail -1)"; ko=$((ko+1)); fi
}
# [B0] sans la migration : l'échec est NOMMÉ, jamais un saut qui sort à 0.
out=$(appliquer SANS ""); out=$(lancer_check); rc=$?
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q 'vérifications OK' \
   && printf '%s' "$out" | grep -F 'FAIL' | grep -qF "[B0] migration 071 (et 068-070 de la carte) appliquées sur cette base — tables absentes : chiffrage_classeurs"; then
  echo "  ok   [B0] la migration 071 absente : échec NOMMÉ"; ok=$((ok+1))
else echo "  FAIL [B0] la migration 071 absente : pas d'échec nommé : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi
# [B0] la 071 sans la 074 : l'échec est NOMMÉ (le genre « societe » manque).
out=$(appliquer SANS74 ""); out=$(lancer_check); rc=$?
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q 'vérifications OK' \
   && printf '%s' "$out" | grep -F 'FAIL' | grep -qF "[B0] migration 074 appliquée sur cette base"; then
  echo "  ok   [B0] la migration 074 absente : échec NOMMÉ"; ok=$((ok+1))
else echo "  FAIL [B0] la migration 074 absente : pas d'échec nommé : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi

# [B0] sans la 075 : l'échec est NOMMÉ (la prévision d'un tiers manque).
out=$(appliquer SANS75 ""); out=$(lancer_check); rc=$?
if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q 'vérifications OK' \
   && printf '%s' "$out" | grep -F 'FAIL' | grep -qF "[B0] migration 075 appliquée sur cette base"; then
  echo "  ok   [B0] la migration 075 absente : échec NOMMÉ"; ok=$((ok+1))
else echo "  FAIL [B0] la migration 075 absente : pas d'échec nommé : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi

if out=$(appliquer "" "") && out=$(lancer_check) && printf '%s' "$out" | grep -q ' 0 échec'; then
  echo "  ok   [sat] la 071 non mutée : contrôle vert"; ok=$((ok+1))
else echo "  FAIL [sat] la 071 non mutée ne passe pas : $(printf '%s' "$out" | tail -2)"; ko=$((ko+1)); fi
n=$(psql_adm -d "$SCRATCH" -tA -c "SELECT count(*) FROM pg_trigger WHERE tgrelid = 'public.chiffrage_classeurs'::regclass AND tgname = 'chiffrage_classeurs_immuable'")
if [ "$n" = "1" ]; then echo "  ok   [B2] chiffrage_classeurs : le trigger d'ajout seul est posé"; ok=$((ok+1))
else echo "  FAIL [B2] chiffrage_classeurs : trigger d'ajout seul absent"; ko=$((ko+1)); fi

# la forme et ce que le classeur a lu
rougit "cle ~ '^[0-9a-f]{64}\$' AND le" "le" "[B3] clé mal formée refusée"
rougit "AND le ~ '^\d{4}-\d{2}-\d{2}\$'" "" "[B3] date mal formée refusée"
rougit "AND contenu ->> 'emetteur' = emetteur AND contenu ->> 'cle' = cle" "AND contenu ->> 'cle' = cle" \
       "[B3] contenu qui contredit sa colonne refusé"
rougit "contenu ->> 'carte' ~ '^[0-9a-f]{16}\$'" "true" "[B3] empreinte de la carte mal formée refusée"
rougit "contenu ->> 'comptes' ~ '^[0-9a-f]{16}\$'" "true" "[B3] empreinte des comptes mal formée refusée"
rougit "btrim(contenu ->> 'version_contrat') <> ''" "true" "[B3] version du contrat absente refusée"
rougit "btrim(contenu ->> 'version_referentiel') <> ''" "true" "[B3] version du référentiel absente refusée"
rougit "AND jsonb_typeof(contenu -> 'specialite') = 'string'" "" "[B3] spécialité qui n'est pas un texte refusée"
rougit "AND jsonb_typeof(contenu -> 'corrections') = 'number' AND (contenu ->> 'corrections')::int >= 0" "" \
       "[B3] nombre de corrections négatif refusé"
rougit "AND jsonb_typeof(contenu -> 'carte_vue' -> 'rang') = 'number' AND (contenu -> 'carte_vue' ->> 'rang')::int >= 1" "" \
       "[B3] carte vue sans rang refusée"
rougit "AND contenu -> 'carte_vue' ->> 'empreinte' ~ '^[0-9a-f]{64}\$', false" ", false" \
       "[B3] carte vue à l'empreinte mal formée refusée"
# le classeur rangé dit la même chose que ses colonnes
rougit "contenu -> 'classeur' ->> 'emetteur' = emetteur" "true" "[B3] classeur d'un autre émetteur refusé"
rougit "AND contenu -> 'classeur' ->> 'carte' = contenu ->> 'carte'" "" "[B3] classeur d'une autre carte refusé"
rougit "AND contenu -> 'classeur' ->> 'comptes' = contenu ->> 'comptes'" "" "[B3] classeur d'autres comptes refusé"
rougit "AND contenu -> 'classeur' ->> 'specialite' = contenu ->> 'specialite'" "" \
       "[B3] classeur d'une autre spécialité refusé"
rougit "AND contenu -> 'classeur' ->> 'version_contrat' = contenu ->> 'version_contrat'" "" \
       "[B3] classeur d'une autre version du contrat refusé"
rougit "AND contenu -> 'classeur' ->> 'version_referentiel' = contenu ->> 'version_referentiel', false" ", false" \
       "[B3] classeur d'une autre version du référentiel refusé"
# l'état
rougit "contenu -> 'classeur' ->> 'etat' = 'etabli'" "true" "[B3] état inconnu refusé"
rougit "AND jsonb_path_exists(contenu, '\$.classeur.colonnes[*] ? (@.genre != \"projection\")')" "" \
       "[B3] « établi » sans colonne publiée refusé"
rougit "AND jsonb_array_length(contenu -> 'classeur' -> 'raccords') = 0" "" "[B3] « pas de base » avec un raccord refusé"
rougit "AND btrim(contenu -> 'classeur' ->> 'raison') <> ''" "" "[B3] « pas de base » sans raison refusé"
rougit "jsonb_typeof(contenu -> 'classeur' -> 'colonnes') = 'array'" "true" "[B3] colonnes qui ne sont pas une liste refusées"
# les cases (H6)
rougit "(@.origine == \"publie\" && @.pieces.size() > 0)" "(@.origine == \"publie\")" "[B3] case publiée sans pièce refusée"
rougit "@.central.type() == \"number\" && @.bas == @.central && @.haut == @.central" "1 == 1" \
       "[B3] case publiée dont le champ « central » est ABSENT refusée"
rougit "@.central.type() == \"number\" && " "" "[B3] case publiée sans valeur centrale refusée"
rougit "&& @.haut == @.central" "" "[B3] case publiée à trois valeurs inégales refusée"
rougit "&& @.bas == @.central" "" "[B3] case calculée à trois valeurs inégales refusée"
rougit "&& @.bas == @.central" "" "[B3] case calculée dont le champ « bas » est ABSENT refusée"
rougit "(@.origine == \"publie\" && @.pieces.size() > 0)" "(1 == 1 && @.pieces.size() > 0)" \
       "[B3] case d'origine inconnue refusée"
rougit "&& (@.pieces.size() > 0 || @.formule != \"\")" "" "[B3] case calculée sans formule ni pièce refusée"
rougit "@.bas == null && " "" "[B3] part à estimer qui porte une valeur refusée"
rougit "&& @.central == null" "" "[B3] case vide qui porte une valeur refusée"
rougit "&& @.haut == null" "" "[B3] case vide dont le champ « haut » est ABSENT refusée"
rougit "&& @.ligne.type() == \"array\" && @.ligne.size() == 2" "" "[B3] case dont la ligne n'est pas une clé refusée"
rougit "@.variable.type() == \"string\" && " "" "[B3] case sans variable refusée"
rougit "jsonb_typeof(contenu -> 'classeur' -> 'cases') = 'array'" "true" "[B3] cases qui ne sont pas une liste refusées"
# lot 7 (075) : la prévision d'un tiers
rougit "&& @.bas <= @.central && @.central <= @.haut" "" "[B3] prévision d'un tiers à la fourchette inversée refusée"
rougit "(@.origine == \"prevu_par_un_tiers\" && @.pieces.size() > 0" "(@.origine == \"prevu_par_un_tiers\"" \
       "[B3] prévision d'un tiers sans pièce refusée"
# (les tests de type de la 075 ne se rougissent pas seuls : une comparaison à null est « inconnue » en jsonpath, la
#  fourchette ordonnée refuse déjà une valeur absente — gardée par la mutation précédente)
rougit "&& @.haut.type() == \"number\"
                   && @.bas <= @.central && @.central <= @.haut" "&& @.bas <= @.central" \
       "[B3] prévision d'un tiers sans valeur haute refusée"
rougit "|| (@.origine == \"prevu_par_un_tiers\"" "|| (@.origine == \"prevu_par_un_tierz\"" \
       "[B3] (témoin) une prévision d'un tiers bien formée est acceptée"
# raccords, colonnes, lignes
rougit "'\$.classeur.raccords[*] ? (@.statut == \"boucle\" ||" "'\$.classeur.raccords[*] ? (1 == 1 ||" \
       "[B3] raccord de statut inconnu refusé"
rougit "'\$.classeur.colonnes[*] ? (@.genre == \"exercice\" ||" "'\$.classeur.colonnes[*] ? (1 == 1 ||" \
       "[B3] colonne de genre inconnu refusée"
rougit "? ((@.genre == \"revenu\" || @.genre == \"cout\" || @.genre == \"societe\")" "? ((1 == 1)" \
       "[B3] ligne de genre inconnu refusée"
rougit "&& @.methodes.type() == \"array\" && @.methodes.size() > 0)" "&& @.methodes.type() == \"array\")" \
       "[B3] ligne sans méthode refusée"
# H9 : une clé ne se range qu'une fois
rougit "CONSTRAINT chiffrage_classeurs_une_cle UNIQUE (emetteur, cle)," "" "[B3] la même clé rangée deux fois"
# Sans le trigger, seul le privilège protège : un administrateur (ici, le contrôle) réécrit le registre.
rougit "CREATE TRIGGER chiffrage_classeurs_immuable BEFORE UPDATE OR DELETE ON public.chiffrage_classeurs
    FOR EACH ROW EXECUTE FUNCTION public.chiffrage_registre_immuable();" "" \
       "[B2] chiffrage_classeurs : le trigger d'ajout seul est posé"
se_refuse "GRANT SELECT, INSERT ON public.chiffrage_classeurs" "GRANT SELECT, INSERT, UPDATE ON public.chiffrage_classeurs" \
          "[071/K1] le registre réécrivable par le service : la migration se refuse"

psql_adm -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;" >/dev/null 2>&1
rm -f "$MUTEE"
echo
echo "============================================================"
echo "partie 2 : $ok ok / $ko FAIL"
[ "$partie1" -eq 0 ] && [ "$ko" -eq 0 ] || exit 1
