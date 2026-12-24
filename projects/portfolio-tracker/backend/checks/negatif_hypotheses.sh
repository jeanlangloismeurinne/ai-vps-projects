#!/usr/bin/env bash
# TEST NÉGATIF de `check_hypotheses.py` — au moins une mutation par garde.   bash checks/negatif_hypotheses.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_hypotheses.py"
mutations=(
"app/modules/recherche/societe.py¦tuple(cols[:1] if pente else cols)¦tuple(cols)¦[S1] un ratio régulier"
"app/modules/recherche/coeur.py¦    if len(passe) >= 2 and max(passe) >= f * min(passe):¦    if False:¦[S1] un historique cassé"
"app/modules/recherche/societe.py¦if v == \"depense_de_developpement\" else \"\")¦if False else \"\")¦[S1] la plateforme"
"app/modules/recherche/societe.py¦tuple(statistics.median(t[i] for t in v) for i in range(3))¦v[0]¦[S2] la médiane"
"app/modules/recherche/societe.py¦(len(projections) - 1 - i0)¦(len(projections) - i0)¦[S2] la pente"
"app/modules/recherche/societe.py¦                if not borne(d.horizon if p in HORIZON.values() else d.moteur, *t):¦                if True:¦[S2] une croissance"
"app/modules/recherche/societe.py¦if len(v) <= n // 2]¦if not v]¦[S2] deux réponses"
"app/modules/recherche/releve.py¦    for x in reversed(lignes[max(0, i - portee):i + 1]):¦    for x in lignes[max(0, i - portee):i + 1]:¦[S3] l'échelle est celle"
"app/modules/recherche/releve.py¦                if tete and tete != ech:¦                if False:¦[S3] un montant lu"
"app/modules/recherche/rangement.py¦\"faits\": sorted(s.cles),¦\"faits\": [],¦[S4] un fait montré"
"app/modules/recherche/rangement.py¦\"les ventes ont été estimées de nouveau\" if genre == SOCIETE and¦\"les ventes ont été estimées de nouveau\" if False and¦[S4] des ventes estimées"
"app/modules/recherche/rangement.py¦\"l'historique publié ou le classeur a changé\" if x[\"vu\"] != _vu(k, genre)¦\"l'historique publié ou le classeur a changé\" if False¦[S4] un historique publié"
"app/modules/recherche/rangement.py¦    if isinstance(e, HypothesesRangees):¦    if False:¦[S4] acceptées"
"app/modules/recherche/societe.py¦    if not reste:¦    if False:¦[S5] rien de neuf"
"app/modules/recherche/societe.py¦            gardees = {i: j for i, j in gardees.items() if i not in touchees}¦            pass¦[S5] un fait neuf sur l'impôt"
"app/modules/recherche/societe.py¦        if neufs and gardees:¦        if neufs and not gardees.clear():¦[S5] un fait neuf sans rapport"
"app/modules/recherche/societe.py¦    if derniere and not ventes_changees and¦    if derniere and¦[S5] des ventes prévues"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
