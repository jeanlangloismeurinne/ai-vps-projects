#!/usr/bin/env bash
# TEST NÉGATIF de `check_publies.py` — au moins une mutation par garde.   bash checks/negatif_publies.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_publies.py"
U="app/modules/recherche/publies.py"; P="app/modules/recherche/page.py"
mutations=(
"$U¦    if not prouvees:¦    if True:¦[U1] le trimestre prouvé"
"$U¦(*k.colonnes[:n], *colonnes, *k.colonnes[n:])¦(*k.colonnes, *colonnes)¦[U1] à sa place"
"$U¦if abs(somme / t - 1) <= float(r[\"tolerance\"])¦if abs(somme / t - 1) <= 9¦[U2] n'entre pas : une période qui ne tombe pas juste"
"$U¦setdefault(f.preuve.document, {})¦setdefault(\"\", {})¦[U2] n'entre pas : une période dont le total"
"$U¦            if any((c,) not in ls for c in premieres):¦            premieres = tuple(c for c in premieres if (c,) in ls) or premieres\n            if any((c,) not in ls for c in premieres):¦[U2] n'entre pas : une période sans une des"
"$U¦ or f.preuve.rang != \"societe\"¦¦[U2] n'entre pas : une période dite par un tiers"
"$U¦f.statut != CN.REALISE or ¦¦[U2] n'entre pas : une période prévue"
"$U¦ or f.fin <= jusqu_au¦¦[U2] n'entre pas : une période déjà aux comptes"
"$U¦t > prouvees.get((debut, fin), (0.0, {}))[0] and¦True and¦[U3] la région s'additionne"
"$U¦float(r[\"poids_min\"]) <=¦0 <=¦[U3] la région seule"
"$U¦not (fait and fait[1] >= p[1])¦True¦[U4] les deux trimestres"
"$U¦            gardees[p] = x¦            pass¦[U4] le cumul seul"
"$U¦raccords=(*k.raccords, *raccords)¦raccords=k.raccords¦[U5] et le total vendu"
"$U¦m7.TRIMESTRE if a <= _jours(debut, fin) <= b else m7.PERIODE¦m7.PERIODE¦[U5] il est le point de départ"
"$U¦cases=(*k.cases, *cases)¦cases=k.cases¦[U5] l'année entamée"
"$P¦ + (\" ; change et périmètre non compris\" if organique else \"\")¦¦[U6] « +12 %"
"$P¦    if cons is None and direction: ¦    if False: ¦[U6] sans consensus"
"$P¦    if verdict.startswith(\"au-\") and¦    if False and¦[U6] une prévision organique"
"$P¦    x = max(xs, key=lambda z: (z.fait.preuve.publie_le, z.rang))¦    x = max(xs, key=lambda z: z.rang)¦[U6] la dernière annonce"
"$P¦ and not _RESULTAT_DIT.search(f\"{f.quoi} {f.preuve.phrase}\")¦¦[U6] la croissance d'un résultat"
"$P¦    if not base or not 330 <= (date.fromisoformat(col.fin) - date.fromisoformat(exercices[-1].fin)).days <= 400:¦    if not base:¦[U6] elle ne vaut"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
