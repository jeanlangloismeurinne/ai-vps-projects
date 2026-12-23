#!/usr/bin/env bash
# TEST NÉGATIF de `check_estimations.py` — au moins une mutation par garde.   bash checks/negatif_estimations.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_estimations.py"
R="app/modules/recherche/rangement.py"
mutations=(
"$R¦        if any((x[\"emetteur\"], x[\"cle\"]) == (n[\"emetteur\"], n[\"cle\"]) for x in self._l):¦        if False:¦[R1] la même estimation"
"$R¦            manquent.append({\"colonne\": e.colonne,¦            [].append({\"colonne\": e.colonne,¦[R1] une année sans estimation"
"$R¦    if not annees:¦    if False:¦[R1] une trajectoire vide"
"$R¦\"faits\": list(g.cles)}¦\"faits\": []}¦[R1] chaque année garde"
"$R¦        derniere[ligne] = ¦        derniere[ligne] = derniere.get(ligne) or ¦[R2] la dernière estimation"
"$R¦    if touches:¦    if False:¦[R2] un fait employé"
"$R¦    if ventes_vues(k, ligne) != x[\"ventes_vues\"]:¦    if False:¦[R2] des ventes publiées"
"$R¦    if k.ligne(ligne) is None:¦    if False:¦[R2] une ligne disparue"
"$R¦    if e.etat != EN_VIGUEUR:¦    if False:¦[R3] une estimation périmée"
"$R¦ or str(auteur).startswith(\"systeme\"):¦:¦[R3] seul un humain"
"$R¦        if not a_faire:¦        if False:¦[R3] la même estimation acceptée"
"$R¦estimation n° {e.rang} de l'enquête, acceptée¦estimation acceptée¦[R3] acceptée, elle remplit"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
