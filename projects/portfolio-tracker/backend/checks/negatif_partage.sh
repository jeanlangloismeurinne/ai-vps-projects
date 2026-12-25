#!/usr/bin/env bash
# TEST NÉGATIF de `check_partage.py` — au moins une mutation par garde.   bash checks/negatif_partage.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_partage.py"
A=app/modules/recherche/partage.py
P=app/modules/recherche/page.py
F=app/modules/recherche/fond.py
C=app/modules/recherche/correction.py
R=app/modules/recherche/rangement.py
mutations=(
"$A¦    if not all(Q.sans_ventes_publiees(k, p) for p in parts): ¦    if False: ¦[G1] un seul trimestre"
"$A¦    if not all(Q.sans_ventes_publiees(k, p) for p in parts): ¦    if False: ¦[G1] ni une ligne publiée"
"$A¦        s = _somme([_t(a[col]) for a in autres])¦        s = _somme([_t(a[col]) for a in autres[1:]])¦[G2] chaque année, les lignes"
"$A¦            avant = _t(calc)¦            avant = avant or _t(calc)¦[G2] une part de l'exercice"
"$A¦        if s[1] >= p[\"central\"]:¦        if False:¦[G2] des parts qui dépassent"
"$A¦] if baisse else ()))¦] if False else ()))¦[G2] des parts qui dépassent"
"$A¦{100 * (y / x - 1):+.0f} %¦¦[G2] le modèle voit"
"$A¦    return min(b, c), c, max(c, h)¦    return min(b, c), ts[0][1], max(c, h)¦[G3] la majorité désigne"
"$A¦        if n < 3:¦        if n < 1:¦[G3] sans majorité"
"$A¦ or o.get(\"solde\") not in ids:¦:¦[G3] refusé : un solde inconnu"
"$A¦        if not 0 < part[0] <= part[1] <= part[2] < 1:¦        if False:¦[G3] refusé : une part au-dessus"
"$A¦    if sum(x[\"part\"][1] for x in par.values()) >= 1:¦    if False:¦[G3] refusé : des parts qui"
"$A¦        if not all(-0.9 < b <= c <= h < 3 for b, c, h in cs.values()):¦        if False:¦[G3] refusé : une croissance"
"$A¦    if set(par) != set(ids) - {o[\"solde\"]}:¦    if False:¦[G3] refusé : un enfant oublié"
"$A¦    return enfants + Q._a_montrer(reste, n - len(enfants))¦    return Q._a_montrer([*reste, *enfants], n)¦[G4] le seul fait"
"$F¦            out.append(Tache(VENTES, g.parent, PA._nom(d.k, g.parent), R.ventes_vues(d.k, g.parent)))¦            pass¦[G5] la ligne publiée"
"$F¦ or g is not None and any(t.ligne in g.parts for t in out): ¦: ¦[G5] la ligne publiée"
"$F¦    out.sort(key=lambda t: PA.groupe(d.k, t.ligne) is not None)¦    out.sort(key=lambda t: PA.groupe(d.k, t.ligne) is None)¦[G5] la ligne publiée"
"$P¦            tot[i] = [a - sum(x[\"annees\"][i][z] for x in siens if i in x[\"annees\"]) + v for¦            tot[i] = [a + 0 * v for¦[G6] le total est celui"
"$P¦for e in PA.feuilles(d.k, d.ventes) if e.etat == R.EN_VIGUEUR),¦for e in d.ventes if e.etat == R.EN_VIGUEUR),¦[G6] votre accord"
"$P¦0.0 if e.contenu.get(\"partage\") else¦¦[G6] déplacer une part"
"$P¦tuple(PA.suivre(ventes_, d.k))¦tuple(ventes_)¦[G7] la part corrigée"
"$C¦    if (e.contenu.get(\"partage\") or {}).get(\"solde\"):¦    if False:¦[G7] la ligne déduite ne"
"$A¦ if g is not None else \"\"¦ if False else \"\"¦[G8] une ligne muette"
"$A¦            if abs(t[\"ventes_du_parent\"] - voulu[0]) > 1e-6 * voulu[0] or¦            if¦[G8] l'activité estimée"
"$A¦ or abs(t[\"autres_lignes\"] - sum(voulu[1:])) > 1e-6 * voulu[0]:¦:¦[G8] une ligne sœur"
"$A¦    if p is None or p.etat¦    if p is not None and p.etat¦[G8] sans l'estimation"
"$A¦ or abs(g.montant - x[\"montant\"]) > 1e-6 * g.montant:¦:¦[G8] un exercice publié"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
