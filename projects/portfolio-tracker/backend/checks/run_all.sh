#!/usr/bin/env bash
# Suite hors-ligne complète — une ligne par script, plus un total d'assertions.
#
# POURQUOI CE FICHIER EST VERSIONNÉ. Il vivait dans `/tmp`, donc il était réécrit à chaque session
# et ses défauts revenaient avec lui. Le dernier en date coûtait 47 assertions : le bilan était lu
# par `tail -1` sur stdout ET stderr fusionnés, or `check_runner_telemetry` émet une ligne de LOG
# après sa ligne de bilan — le filtre lisait donc « … après 2 essais — 850/170 tokens » et comptait
# **2** au lieu de **49**. Le total restait plausible (1 464 au lieu de 1 511), c'est-à-dire
# invisible. Le bilan est désormais reconnu par sa FORME, jamais par sa position.
#
#   bash checks/run_all.sh
#
# ⚠️ Les deux montages ne sont pas optionnels :
#   · `/contract_frozen` (= `roadmap/V3/provenance-cards`) — sans lui, 4 scripts sous-comptent en
#     sortant quand même à 0 (cf. checks/README.md) ;
#   · `/roadmap` — `check_frameworks_definitions` §7 y confronte le référentiel aux tables §4.1.1 /
#     §4.2.1 de la spec. La spec est PARSÉE, jamais recopiée dans le check : sans le montage, la
#     section sort en ÉCHEC plutôt que de se sauter.
cd "$(dirname "$0")/.." || exit 1
IMG=$(docker inspect portfolio-backend --format '{{.Config.Image}}')
# ── Parallélisme et sortie compacte (2026-12-19) ────────────────────────────────────────────────
#   JOBS=2   les checks HORS LIGNE tournent en parallèle ; les checks « base » restent EN SÉRIE, sur
#            une seule voie, parce qu'ils partagent `db_portfolio` : deux transactions sur les mêmes
#            clés fictives se bloqueraient l'une l'autre. Défaut 1 = l'ordre historique, un à un.
#            Ne pas dépasser 2 : le VPS a 2 vCPU et pas de swap (OOM du 2026-12-11).
#   QUIET=1  n'imprime que les scripts NON verts (avec leur détail, comme avant) ; le TOTAL et la ligne
#            de base sont toujours écrits. Le bilan reste reconnu par sa FORME, jamais par sa position.
JOBS="${JOBS:-1}"
QUIET="${QUIET:-0}"
RES=$(mktemp -d)
trap 'rm -rf "$RES"' EXIT

# Trois checks lisent l'ÉTAT persisté, pas seulement la règle : `check_entry_nature` §7
# (acceptation de la capacité 1), `check_collecte_persist` (lot 2c — le plan/les liens/les
# mandats s'écrivent vraiment) et `check_framework_persist` (lot 3 maillon 2 — les réponses/
# dispenses s'écrivent vraiment). Tous dans une transaction ROLLBACK, sans résidu. Ils exigent le
# réseau `coolify` + la vraie URL de base. Sans elles ils SORTENT EN ÉCHEC au lieu de sauter la
# section — une mesure incomplète ne doit jamais passer pour un 0 (`feedback_check_degrade_en_sortant_a_zero`).
# (`check_edgar_feed` a rejoint le lot hors-ligne : son §12bis « état persisté » est mort avec le
# socle data-first au maillon 5 — sa garantie F16/#43 est désormais tenue hors ligne, §3/§10/§12.)
BASE="
  check_entry_nature
  check_collecte_persist
  check_framework_persist
  check_appariement_persist
  check_manager_persist
  check_datation
  check_comite_persist
  check_note_flash_persist
  check_signature_modele_persist
  check_socle_persist
  check_ventilation_persist
  check_prompts_exemples
  check_emetteurs_persist
  check_recueil_persist
  check_connaissance_persist
  check_comptes_persist
  check_filtres_persist
  check_carte_persist
  check_classeur_persist
  check_classeur_gestes_persist
  check_carnet_persist
  check_estimations_persist
  check_travaux_persist
  check_jugements_persist
  check_comparables_persist
  check_seance_persist
  check_chronique_persist
  check_hypotheses_persist
  check_residu_persist
"
est_base() { [[ "$BASE" == *$'\n'"  $1"$'\n'* ]]; }

# Un check → `$RES/<nom>.out` (stdout+stderr) et `$RES/<nom>.rc`. Rien n'est imprimé ici : l'ordre
# d'affichage ne dépend jamais de l'ordre d'arrivée.
lancer() {
  local n="$1" net=none extra=()
  if est_base "$n"; then
    net=coolify
    extra=(-e "CHECK_DB_URL=$(grep -m1 '^DATABASE_URL=' .env | cut -d= -f2-)")
  fi
  docker run --rm --network "$net" -v "$PWD:/app:ro" \
        -v "$PWD/../roadmap/V3/provenance-cards:/contract_frozen:ro" \
        -v "$PWD/../roadmap:/roadmap:ro" \
        -v "$PWD/../frontend:/frontend:ro" \
        -w /app -e PYTHONPATH=/app --env-file checks/env.checks "${extra[@]}" "$IMG" python "checks/$n.py" \
        > "$RES/$n.out" 2>&1
  echo $? > "$RES/$n.rc"
}

noms=(); hors_ligne=(); en_base=()
for f in checks/check_*.py; do
  n=$(basename "$f" .py)
  # Les checks « live » sortent du périmètre hors-ligne : ils appellent le réseau ouvert.
  # `check_cours_cote_live` y ajoute la clé fournisseur et une écriture DB réelle — il se lance à
  # la main (`docker exec portfolio-backend python /app/checks/check_cours_cote_live.py`), pas ici.
  case "$n" in check_fetch_live|check_fetch_relevance|check_cours_cote_live) continue ;; esac
  noms+=("$n")
  if est_base "$n"; then en_base+=("$n"); else hors_ligne+=("$n"); fi
done

if [ "$JOBS" -le 1 ]; then
  for n in "${noms[@]}"; do lancer "$n"; done
else
  # La voie « base » occupe UN créneau du début à la fin ; les checks hors ligne prennent les autres.
  ( for n in "${en_base[@]}"; do lancer "$n"; done ) &
  for n in "${hors_ligne[@]}"; do
    while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do wait -n; done
    lancer "$n" &
  done
  wait
fi

total=0
worst=0
verts=0
for n in "${noms[@]}"; do
  out=$(cat "$RES/$n.out" 2>/dev/null)
  rc=$(cat "$RES/$n.rc" 2>/dev/null || echo 99)

  # Le bilan se reconnaît à sa forme (trois dialectes historiques), pas à sa place dans la sortie.
  bilan=$(printf '%s' "$out" | grep -E 'vérifications OK|[0-9]+ ok / [0-9]+ FAIL|[0-9]+ OK / [0-9]+ KO' | tail -1)
  if [ -z "$bilan" ]; then
    printf '%-34s exit=%d  *** AUCUNE LIGNE DE BILAN — script mort avant ses asserts ? ***\n' "$n" "$rc"
    worst=1
    printf '%s\n' "$out" | tail -5
    continue
  fi
  nb=$(printf '%s' "$bilan" | grep -oE '[0-9]+' | head -1)
  total=$((total + nb))
  if [ "$rc" -eq 0 ]; then
    verts=$((verts + 1))
    [ "$QUIET" = "1" ] || printf '%-34s exit=%d  %s\n' "$n" "$rc" "$bilan"
  else
    worst=1
    printf '%-34s exit=%d  %s\n' "$n" "$rc" "$bilan"
    printf '%s\n' "$out" | grep -E 'FAIL|KO|Traceback|Error' | head -10
  fi
done
echo "TOTAL assertions = $total  ($verts/${#noms[@]} scripts verts)"
# Ligne de base : écrite ICI et nulle part ailleurs (trois documents citaient trois totaux différents).
{
  echo "# Ligne de base de la suite — SEULE source du chiffre"
  echo
  echo "Ce fichier est **réécrit par \`checks/run_all.sh\`** à chaque passage. Aucun autre document ne recopie le total."
  echo
  echo "- Date : $(date -u +%Y-%m-%dT%H:%MZ)"
  echo "- Total d'assertions : $total"
  echo "- Sortie du lanceur : $worst (0 = aucun échec)"
  echo "- Scripts joués : $(ls checks/check_*.py | wc -l) présents, hors contrôles « live »"
  echo "- Commit : $(git rev-parse --short HEAD 2>/dev/null || echo inconnu)"
} > checks/LIGNE_DE_BASE.md 2>/dev/null || echo "(ligne de base non écrite : checks/ en lecture seule)"
exit $worst
