#!/usr/bin/env bash
# TEST NÉGATIF de `check_socle_comptes.py` — une mutation par règle du socle des comptes, chacune
# exigeant exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`).
#   bash checks/negatif_socle_comptes.sh
#
# ⚠️ Les règles de PÉRIODE (douze mois, exercice, instant) sont DÉLÉGUÉES à `appariement_feed` /
# `edgar_facts` : elles s'éprouvent chez leur détenteur (`negatif_appariement_feed.sh`). Ici on mute
# ce que le socle décide LUI-MÊME : le gabarit, le choix de recette, la résolution, les contrôles.
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_socle_comptes.py"
SRC="app/knowledge/socle_comptes.py"
GAB="app/knowledge/socle_comptes.yaml"

mutations=(
# Gabarit : une ligne inconnue n'est plus refusée — l'équation lirait une ligne toujours vide.
"$SRC¦        raise GabaritInvalide(f\"{ou} : la ligne « {nom} » n'existe pas dans le gabarit\")¦        return Terme(nom, +1 if s[0] == \"+\" else -1)¦ligne inconnue dans une équation"
# Gabarit : un reste partagé — la même ligne « autres » servirait deux équations.
"$SRC¦                if reste.ligne in restes_vus:¦                if False:¦reste partagé par deux équations"
# Gabarit : flux et instant mêlés acceptés.
"$SRC¦            if len(cadrages) != 1:¦            if False:¦flux et instant mêlés"
# Gabarit : une ligne toujours vide acceptée.
"$SRC¦    if orphelines:¦    if False:¦ligne toujours vide"
# Recette : la première recette déposée À UNE AUTRE PÉRIODE gagne — NVDA perd ses placements 2026.
# (motif corrigé le 2026-12-21 : « for recette in ligne.recettes » visait d'abord `_libelles_des_concepts`, la
# mutation échappait déjà sur le code d'avant — on vise la condition de `_lire_ligne`.)
"$SRC¦        if all(l is not None for l in lus):¦        if recette is ligne.recettes[0] and all(l is not None for l in lus):¦placements sous un AUTRE concept"
# Résolution : un contrôle qui ÉCHOUE est absorbé (tolérance infinie) — l'écart MSFT disparaît.
"$SRC¦    return max(TOLERANCE_ABSOLUE, TOLERANCE_RELATIVE * max((abs(m) for m in montants), default=0.0))¦    return float(\"inf\")¦l'écart est publié"
# Résolution : une ligne « absent vaut zéro » est déduite par différence au lieu de rester comptée
# zéro — l'écart de change de MSFT devient un faux « effet de change » calculé.
"$SRC¦            elif ligne.absent_vaut_zero:¦            elif False:¦comptée zéro"
# Zéro fabriqué : une ligne absente publie 0.0 au lieu de None.
"$SRC¦                locales[ligne.id] = Cellule(ligne.id, periode.id, \"compte_zero\")¦                locales[ligne.id] = Cellule(ligne.id, periode.id, \"compte_zero\", 0.0)¦AUCUNE valeur publiée"
# Le reste ne nomme plus ce qu'il absorbe.
"$SRC¦                absorbe = [t.ligne for t in eq.composantes¦                absorbe = [] and [t.ligne for t in eq.composantes¦ABSORBE la ligne manquante"
# Douze mois : repli sur l'exercice clos quand un terme manque (le chiffre qu'on retire).
"$SRC¦            val, composantes = douze_mois_glissants(pts, fin, concept)¦            try:\n                val, composantes = douze_mois_glissants(pts, fin, concept)\n            except AppariementInexecutable:\n                return float(serie[-1][\"val\"]), [_lecture(concept, serie[-1])]¦l'exercice clos ne remplace pas"
# Périodes : plus de colonne douze mois.
"$SRC¦    if derniere and derniere > fins[-1]:¦    if False:¦flux d'exploitation sur douze mois"
# Données : le gabarit perd la recette des convertibles.
"$GAB¦          - [ConvertibleLongTermNotesPayable]¦¦convertibles au dernier bilan"
# 1.1.0 — Le capital employé garde les participations (leur revenu est hors exploitation).
"$GAB¦                 -participations_courantes, -participations, -droits_d_utilisation,¦                 -droits_d_utilisation,¦capital employé NVDA au 25/01/2026"
# 1.1.0 — Les loyers à un an ne sortent plus du solde des autres passifs courants (ligne hors équation ; sans recette, le chargeur la refuse déjà).
"$GAB¦        composantes: [+fournisseurs, +dette_financiere_courante, +obligations_locatives_courantes]¦        composantes: [+fournisseurs, +dette_financiere_courante]¦les loyers à un an SORTENT"
# 1.1.0 — Plus de bilan d'ouverture : le premier exercice n'a plus de capital moyen.
"$SRC¦    ouverture = toutes[-NB_EXERCICES - 1] if len(toutes) > NB_EXERCICES else None¦    ouverture = None¦BILAN D'OUVERTURE"
# 1.1.0 — Un bilan d'ouverture INVENTÉ quand aucun exercice antérieur n'est déposé.
"$SRC¦    ouverture = toutes[-NB_EXERCICES - 1] if len(toutes) > NB_EXERCICES else None¦    ouverture = toutes[-NB_EXERCICES - 1] if len(toutes) > NB_EXERCICES else toutes[0]¦pas de bilan d'ouverture inventé"
# §13 (M7 lot 6) — Un décompte relu comme un montant : douze mois par cumuls, exercice au dépôt d'origine.
"$SRC¦    if ligne.decompte:¦    if False:¦le trimestre (24 285 M)"
# §13 — Le dépôt le plus ANCIEN fait foi à période égale (l'historique d'avant la division).
"$SRC¦    p = max((p for p in candidats¦    p = min((p for p in candidats¦le dépôt le plus RÉCENT fait foi"
# §13 — La division constatée n'est plus appliquée.
"$SRC¦            facteur *= d.facteur¦            facteur *= 1.0¦ramenés à 25 350 M"
# §13 — Un rapport non entier (une émission) pris pour une division.
"$SRC¦            if n < 2 or abs((r if r >= 1 else 1 / r) - n) > DIVISION_PRECISION * n or n % ECHELLE_DE_BALISAGE == 0:¦            if n < 1 or n % ECHELLE_DE_BALISAGE == 0:¦une émission) n'est pas une division"
# §13 — Une erreur d'échelle (×1000) prise pour une division.
"$SRC¦ or n % ECHELLE_DE_BALISAGE == 0:¦:¦erreur d'échelle, pas une division"
# §13 — Un regroupement lu comme une division.
"$SRC¦            facteur = float(n) if r >= 1 else 1.0 / n¦            facteur = float(n)¦regroupement d'actions"
# §13 — La frontière d'une division : la plus TARDIVE (concept par concept) au lieu de la première de l'émetteur.
"$SRC¦            if facteur not in vus or str(b[\"filed\"]) < vus[facteur][0]:¦            if facteur not in vus or str(b[\"filed\"]) > vus[facteur][0]:¦frontière commune"
# §13 — Refus au chargement retirés, un à un.
"$SRC¦            if decompte and (any(len(r) != 1 for r in recettes)¦            if False and (any(len(r) != 1 for r in recettes)¦décompte en somme de deux concepts"
"$SRC¦                if any(lignes[t.ligne].decompte for t in termes):¦                if False:¦décompte dans un calcul"
"$SRC¦            if any(lignes[t.ligne].decompte for t in (Terme(q[\"total\"], 1),)¦            if False and any(lignes[t.ligne].decompte for t in (Terme(q[\"total\"], 1),)¦décompte dans une équation"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
