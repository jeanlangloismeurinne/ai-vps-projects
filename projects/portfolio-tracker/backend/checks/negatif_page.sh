#!/usr/bin/env bash
# TEST NÉGATIF de `check_page.py` — au moins une mutation par garde.   bash checks/negatif_page.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_page.py"
P=app/modules/recherche/page.py
R=app/modules/recherche/correction.py
mutations=(
"$P¦            manquent.append({\"ligne\": list(lg.cle), \"nom\": lg.nom, \"poids\": p[0], \"au_plus\": p[1]})¦            pass¦[P1] une grosse ligne"
"$P¦        if not par and lg.cle not in dans:¦        if False:¦[P1] une petite ligne"
"$P¦\"dans la fourchette\" if cons[\"bas\"] <= t[\"central\"] <= cons[\"haut\"]¦\"dans la fourchette\" if True¦[P1] hors de la fourchette"
"$P¦        if deja and f.preuve.publie_le and f.preuve.publie_le <= deja[1]:¦        if False:¦[P1] la prévision du dernier"
"$P¦        op = t[\"central\"] - sum(x[\"montant\"] for x in postes)¦        op = t[\"central\"]¦[P1] la marge"
"$P¦* marge.get(a[\"colonne\"], 1.0) / n¦/ n¦[P2] l'effet"
"$P¦key=lambda x: (-x[\"effet\"], ¦key=lambda x: (x[\"effet\"], ¦[P2] cinq"
"$P¦base *= taux.get(c, (0, 0, 0))[1]¦pass¦[P2] un amortissement"
"$P¦            out += [{\"ou\": nom, \"quoi\": s} for s in e.contenu[\"signaux\"]]¦            pass¦[P3] ce que l'estimation"
"$P¦ if e and e.etat == R.EN_VIGUEUR else {}¦ if e else {}¦[P3] un fait rayé"
"$R¦        visees = c.annees or tuple(¦        visees = tuple(¦[P4] une seule année"
"$R¦        if moteur is not None and arrivee is not None¦        if False and arrivee is not None¦[P4] le niveau normal"
"$R¦    if len(motif) < int(¦    if 0 > int(¦[P4] refusée : sans motif"
"$P¦    if restent:¦    if False:¦[P4] refusée : d'une autre estimation"
"$P¦    if cle_ != cle(d, c):¦    if False:¦[P4] refusée : sur une page"
"$P¦    if cle_ != cle(d, k):¦    if False:¦[P5] ni le système"
"$P¦            if b is not None and (a is not b or suit):¦            if b is not None and a is not b:¦[P5] votre version"
"$P¦        if _au_classeur(d, gs) < len(gs):¦        if False:¦[P5] tout entre"
"app/modules/recherche/rangement.py¦def _corrige(x: Mapping[str, Any]) -> str:¦def _corrige(x: Mapping[str, Any]) -> str:\n    return \"\"¦[P5] tout entre"
"$R¦        if any(z[\"nom\"] == \"suite_de_l_annee\" for z in an[y][\"calculs\"]) and¦        if False and¦[P4] une année prolongée"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
