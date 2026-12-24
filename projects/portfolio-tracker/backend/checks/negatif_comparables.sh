#!/usr/bin/env bash
# TEST NÉGATIF de `check_comparables.py` — au moins une mutation par garde.   bash checks/negatif_comparables.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_comparables.py"
L=app/modules/comparables/liste.py
M=app/modules/comparables/mesures.py
mutations=(
"$L¦sorted({k for k in otes if k in ss} |¦sorted(set() |¦[Q3] un retrait vaut aussi"
"$L¦ or nom not in phrase or¦ or¦[Q1] chaque nom retrouvé"
"$L¦ or phrase not in _norme(p[\"texte\"]):¦:¦[Q1] chaque nom retrouvé"
"$L¦        if any(y[\"role\"] == x[\"role\"] and cle(y[\"nom\"]) == cle(nom) for y in out):¦        if False:¦[Q1] chaque nom retrouvé"
"$L¦        if _NOMS.search(x) and _SUJET.search(¦        if _NOMS.search(x) or _SUJET.search(¦[Q1] une liste de noms"
"$L¦ for d, ks in debuts.items() if len(ks) == 1}¦ for d, ks in debuts.items()}¦[Q2] un nom que deux"
"$L¦        for n in (s[\"nom\"], *s[\"aussi\"]):¦        for n in (s[\"nom\"],):¦[Q2] sigle coté"
"$L¦        if n and n == soi:¦        if False:¦[Q3] retenues"
"$L¦ if y[\"pour_soi\"] and¦ if False and¦[Q3] chacune des autres"
"$L¦ if seul else¦ if False else¦[Q3] chacune des autres"
"$L¦ and C.AJOUTE not in y[\"roles\"]¦¦[Q3] vos retraits"
"$L¦next((c for c, n in codes.most_common(1) if n >= 2), \"\")¦\"\"¦[Q3] une société hors"
"$L¦next((l for l in reversed(lignes) if l[\"genre\"] == \"relecture\"), None)¦next((l for l in lignes[-1:] if l[\"genre\"] == \"relecture\"), None)¦[Q7] votre relecture"
"$M¦ and _de_recherche(n) == cote]¦]¦[Q4] un code d'industrie"
"$L¦ if n >= 2), \"\")¦), \"\")¦[Q3] une société hors"
"$M¦    ms, complete = dict(nommees), False¦    ms, complete = {}, False¦[Q4] huit nommées"
"$M¦ for n in _industrie(etat) if n not in _otees(etat) and¦ for n in _industrie(etat) if¦[Q4] ce que vous retirez"
"$M¦ if len(ms) >= int(C.referentiel()[\"metier\"][\"annees_min\"]) else None¦ if ms else None¦[Q4] trois années"
"$M¦        xs = [x[MARGE] + x[RECHERCHE] for x¦        xs = [x[MARGE] for x¦[Q4] la marge avant recherche"
"$M¦    if len(xs) < mini:¦    if len(xs) < 2:¦[Q4] la marge avant recherche"
"$M¦    return statistics.median(ms) if¦    return max(ms) if¦[Q4] l'industrie complète"
"$M¦             and y[a][RECHERCHE] >= float(r[\"recherche_min\"]) and¦             and¦[Q5] une foncière"
"$M¦ for p, q in paires if p >= float(r[\"depart_haut\"])]¦ for p, q in paires]¦[Q5] ce qu'une société"
"$M¦    if len(paires) < 30:¦    if len(paires) < 2:¦[Q5] trop peu"
"$M¦ or y[a + j][CEDE] for j¦ for j¦[Q6] une branche cédée"
"$M¦int(r[\"duree_max\"])¦9¦[Q6] quatre chutes"
"$M¦    if len(quart) < int(r[\"societes_min\"]):¦    if not quart:¦[Q6] quatre chutes"
"$M¦x[VENTES] * 1e6 >= ventes * .5 and¦¦[Q6] la croissance"
"$L¦reverse=True):¦reverse=False):¦[Q7] le document le plus récent"
"$L¦            if ws:¦            if True:¦[Q7] un document qui"
"$L¦ or K.date_ecrite(lignes, au_plus=le) or \"\"¦ or \"\"¦[Q7] un document qui"
"$L¦    if sum(l[\"usd\"] for l in recents) >= float(r[\"plafond_usd\"]):¦    if False:¦[Q7] au plafond"
"$L¦    if not ps:¦    if False:¦[Q7] rien à lire"
"$L¦ or len(_norme(x.get(\"motif\"))) < 3:¦:¦[Q7] un retrait sans motif"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
