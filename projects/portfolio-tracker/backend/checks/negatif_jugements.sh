#!/usr/bin/env bash
# TEST NÉGATIF de `check_jugements.py` — au moins une mutation par garde.   bash checks/negatif_jugements.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_jugements.py"
A=app/modules/jugements/argent.py
P=app/modules/recherche/page.py
B=app/modules/jugements/bourse.py
C=app/modules/jugements/contrat.py
L=app/modules/jugements/liens.py
S=app/modules/jugements/passages.py
N=app/modules/jugements/scenarios.py
mutations=(
"$N¦        if fs and len(cause) >= 20 and len(signe) >= 10:¦        if cause:¦[J10] une cause sans fait"
"$N¦ if m[0] in ps else¦ if False else¦[J10] une cause, son fait"
"$N¦ if j.get(\"corrigeable\") is not False]¦]¦[J10] une liste fermée"
"$N¦ and v >= float(r[\"accord\"]) * n]¦ and v > n / 2]¦[J10] quatre réponses"
"$N¦ or (k[0], k[1], BAISSE if k[2] == HAUSSE else HAUSSE) not in out}¦ or True}¦[J10] quatre réponses"
"$N¦ if tuple(t[\"ligne\"]) not in eteintes or t[\"sens\"] == NUL]¦]¦[J10] un essai raté annule"
"$N¦            if v < float(r[\"accord\"]) * n:¦            if False:¦[J10] un échec dit par trop peu"
"$N¦ and ps[str(t[\"jugement\"])][\"jugement\"] == CHANCE¦¦[J10] un échec dit par trop peu"
"$N¦trio[\"bas\" if sens == BAISSE else \"haut\"]¦trio[\"central\"]¦[J10] chaque jugement fixé"
"$N¦        if j.get(\"normal\"):¦        if False:¦[J10] chaque jugement fixé"
"$N¦{NUL: 0.0, ACQUIS: 1.0}[sens]¦trio[\"bas\"]¦[J10] raté : zéro"
"$N¦            return None¦            continue¦[J10] un jugement disparu"
"$N¦\"perte_a_venir\": e0 - e1¦\"perte_a_venir\": 0.0¦[J10] l'effet vient"
"$N¦        if poids(x) > 0 and¦        if¦[J10] une cause qui rapporte"
"$N¦ and not any(touche(x) <= touche(y) for y in out)¦¦[J10] une cause déjà comprise"
"$S¦\"a_refaire\": len(vivants) - len(chiffres)¦\"a_refaire\": 0¦[J10] une page que M8 refuse"
"$S¦ if any(f in faits for f in x[\"faits\"])]¦]¦[J10] le fait rayé"
"$S¦(p for p in reversed(ps) if p[\"nature\"] != SCENARIOS)¦(p for p in reversed(ps))¦[J10] l'échec d'un passage"
"$L¦    return str(r[\"ou_va\"][nature]) if nature in refusees else \"\"¦    return \"\"¦[J8] ce qu'on rend à un prêteur"
"$L¦ and x.get(\"nature\") in NATURES¦¦[J8] la nature se dit"
"$S¦        (ecartes if x.get(\"ecarte\") else ouverts).append¦        ouverts.append¦[J9] un financement ne se porte pas"
"$L¦not f[\"aux_comptes\"] and ¦¦[J8] ni un réalisé"
"$L¦faits[f][\"cle\"] in set(vus.get(g, ())) or any(_meme_chiffre(faits[f], y) for y in deja_vus.get(g, ()))¦False¦[J8] la case qui avait"
"$L¦ or any(_meme_chiffre(faits[f], y) for y in deja_vus.get(g, ()))¦¦[J8] le même chiffre venu"
"$L¦        if v < accord * n or¦        if v <= n // 2 or¦[J8] trois réponses"
"$L¦ and x.get(\"poids\") in POIDS¦¦[J8] mineur"
"$L¦sens=out[i].sens if out[i].sens == x.sens else INDECIS¦sens=out[i].sens¦[J8] le même chiffre lu"
"$S¦ or x[\"fait\"] in set(matiere[\"vus\"].get(g, ())):¦:¦[J9] la case a vu"
"$S¦        if f is None or g is None¦        if g is None¦[J9] un fait rayé"
"$S¦ and maintenant - ps[-1][\"commence_a\"] < 60 * float(C.referentiel()[\"liens\"][\"coupure_min\"])¦¦[J9] un passage coupé"
"$S¦    if _en_cours(ps, horloge()):¦    if False:¦[J9] un passage à la fois"
"$S¦    if recent >= float(r[\"plafond_usd\"]):¦    if False:¦[J9] au plafond"
"$S¦\"echec\": fin[\"motif\"] if¦\"echec\": \"\" if¦[J9] un échec"
"$B¦    if sienne != (monnaie or \"USD\"):¦    if False:¦[J6] un cours dans une autre"
"$B¦ * float(sous[1])¦¦[J6] une place qui cote"
"app/modules/recueil/adaptateurs/bourse.py¦symbole(appel.fiche, appel.demande.emetteur, ref[\"places\"])¦(appel.demande.emetteur, \"\")¦[J6] le symbole de SA place"
"app/modules/recueil/adaptateurs/bourse.py¦[\"meta\"][\"regularMarketPrice\"]¦¦[J6] non cotée"
"$C¦\"rang\": plan[\"rang\"]¦\"rang\": 0¦[J7] une objection porte"
"$C¦\"bas\": v[0], \"central\": v[1]¦\"bas\": v[0], \"central\": v[0] * 9¦[J7] acceptées telles"
"$C¦f\"{m} ({sans_cours})\" if sans_cours and¦f\"{m}\" if sans_cours and¦[J7] sans plan"
"$A¦ + sum(ch[p] for p in r[\"sans_sortie_d_argent\"])¦¦[J1] le flux"
"$A¦max(resultat, 0.0) * taux[1]¦resultat * taux[1]¦[J1] le flux"
"$A¦        flux.append(f * a.part_a_courir)¦        flux.append(f)¦[J1] l'année entamée"
"$A¦            f -= niveau - avant¦            pass¦[J1] des ventes qui montent"
"$A¦    return trio[1] * ventes if unite == \"part\" else trio[1]¦    return trio[1] * ventes if unite == \"part\" else trio[1] * ventes / 100¦[J2] au bas"
"$A¦max(-suivant, 0.0) * r[\"mois_de_reserve\"] / 12 - solde¦-solde¦[J2] on lève avant"
"$A¦quand or a.id¦a.id¦[J2] on lève avant"
"$A¦        propose[a.id] = (min(salaries, demande[a.id]), demande[a.id], salaries + max(leve.values()))¦        propose[a.id] = (salaries, salaries + max(leve.values()), salaries + max(leve.values()))¦[J3] une levée du seul"
"$A¦    if bas.besoin and not central.besoin:¦    if False:¦[J3] et le constat"
"$A¦ if plan.hors_du_plan else \"\"¦ if False else \"\"¦[J3] ce que les totaux"
"$A¦    if abs(ecart) < float(r[\"ecart_de_dilution\"]):¦    if False:¦[J3] un écart"
"$A¦    if sum(t[1] for t in vu.values()) <= 0:¦    if False:¦[J3] une société qui rachète"
"$A¦\"moins de dilution\" if ecart > 0 else \"plus de dilution\"¦\"moins de dilution\"¦[J3] un plan qui ne se finance pas"
"$A¦        if absents:¦        ch = {p: m or 0.0 for p, m in ch.items()}\n        if False:¦[J4] un coût absent"
"$A¦    manques = [] if plan.tresorerie is not None else¦    manques = [] if True else¦[J4] sans trésorerie"
"$A¦    elif not cours or not plan.actions:¦    elif False:¦[J4] sans cours"
"$P¦    if v[\"manquent\"] or not s:¦    if not s:¦[J5] des ventes manquent"
"$P¦min(1.0, max(0.0, jours / 365))¦1.0¦[J5] coûts, dilution"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
