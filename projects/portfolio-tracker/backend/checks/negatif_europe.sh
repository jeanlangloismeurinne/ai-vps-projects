#!/usr/bin/env bash
# TEST NÉGATIF de `check_europe.py` — au moins une mutation par garde.   bash checks/negatif_europe.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_europe.py"
E=app/modules/recueil/adaptateurs/registre_esef.py
D=app/modules/comptes/adaptateurs/donnees_structurees.py
N=app/modules/comptes/adaptateurs/notes.py
K=app/modules/comptes/coeur.py
G=app/modules/comptes/gabarit_generaliste.yaml
C=app/modules/carnet/coeur.py
H=app/modules/recherche/change.py
T=app/modules/calcul/contrat.py
mutations=(
"$G¦-participations, -participations_publiees, -droits¦-participations, -droits¦[U2] une participation"
"$K¦\"synthese\": dans(synthese)}¦\"synthese\": synthese}¦[U2] les ratios maison"
"$E¦        d = max((a for a in ds¦        d = min((a for a in ds¦[U1] le courrier"
"app/modules/recueil/adaptateurs/site.py¦                if contenu is not None and regle.get(\"descendre\")¦                if False and regle.get(\"descendre\")¦[U1] une page qui liste"
"app/modules/recueil/adaptateurs/site.py¦(lu is None or lu.startswith(b\"%PDF-\"))¦True¦[U1] sans document au bout"
"$E¦            if lu.statut not in PASSAGERES:¦            if lu.statut != 429:¦[U1] un registre muet"
"$K¦    if europeens and not any(¦    if False and not any(¦[U2] les semestres"
"app/modules/emetteurs/regles.py¦    if not propose[\"cotations\"]:¦    if False:¦[U1] la fiche se complète"
"$E¦        if len(trouves) > 1 and fiche.pays:¦        if False:¦[U1] des filiales"
"app/modules/recueil/adaptateurs/registre_sec.py¦            symboles = ici if fiche.cotations else {fiche.emetteur}¦            symboles = {fiche.emetteur} | {c.symbole for c in fiche.cotations}¦[U1] « SU » à Paris"
"app/modules/recueil/adaptateurs/registre_sec.py¦            symboles = ici if fiche.cotations else {fiche.emetteur}¦            symboles = {fiche.emetteur} if not fiche.cotations else set()¦[U1] cotée sur une place"
"app/modules/recueil/adaptateurs/site.json¦\"hy-results\", ¦¦[U1] sur le site"
"$E¦    while len(mots) > 1 and mots[-1] in formes:¦    while False:¦[U1] trouvée par son nom"
"$E¦e.get(\"status\") == ref[\"statut_actif\"] and ¦¦[U1] trouvée par son nom"
"$E¦        if any(fiche.reference(r) for r in ref[\"sauf_references\"]):¦        if False:¦[U1] une société du registre américain"
"$E¦        if len(trouves) > 1:¦        if False:¦[U1] deux entités"
"$E¦            if deja:¦            if False:¦[U1] un dépôt déjà rangé"
"$E¦>= str(avant.get(\"date_added\") or \"\"):¦< str(avant.get(\"date_added\") or \"\"):¦[U1] un exercice déposé deux fois"
"$D¦timedelta(days=1) if fin and \"T00:00:00\" in instant else d)¦timedelta(days=0) if fin and \"T00:00:00\" in instant else d)¦[U2] une fin de période"
"$D¦ or set(dims) - _AXES_COMMUNS:¦:¦[U2] une composante"
"$G¦[ProfitLossAttributableToOwnersOfParent]¦[Absent]¦[U2] le résultat net"
"$G¦[Equity]¦[Absent]¦[U2] le bilan boucle"
"$K¦        return m is None or m.group(1) == monnaie¦        return True¦[U2] une conversion"
"$K¦            if actif is not None and any(l.get(\"accn\") in europeens for l in actif.lectures):¦            if False:¦[U2] la monnaie des comptes"
"$N¦re.sub(r\"['’]\", \" \", libelle)¦libelle¦[U3] tout retombe"
"$N¦    return exactes[0] if len(exactes) == 1 else None¦    return exactes[0] if exactes else None¦[U3] deux additions"
"$N¦            for grille in (table, [list(c) for c in zip(*table)]):¦            for grille in (table,):¦[U3] les secteurs en lignes"
"$N¦            if any(not n for n, _ in noms) or¦            if False or¦[U3] une colonne sans titre"
"$N¦    return -v if negatif else v¦    return v¦[U3] une élimination"
"$N¦ <= 0.5 * k]¦ <= 50 * k]¦[U3] une addition fausse"
"$C¦        vals = [v * c[0] for v in vals]¦        pass¦[U4] trente milliards"
"$C¦        if ecrite not in r[\"monnaies\"]:¦        ecrite = ecrite or monnaie\n        if False:¦[U4] ni signe ni code"
"$C¦    dans = [m for m in mois if (debut or fin)[:7] <= m <= fin[:7]] if¦    dans = [m for m in mois if m == fin[:7]] if¦[U4] une monnaie dite"
"$C¦        dans = [m for m in mois if repere and m <= repere][-1:]¦        dans = mois[-1:]¦[U4] sans cours"
"$C¦        dans = [m for m in mois if repere and m <= repere][-1:]¦        dans = mois[:1]¦[U4] une année à venir"
"$C¦ if en_argent and ecrite in r['monnaies'] else unite}¦ if False else unite}¦[U4] un montant déjà en euros"
"$H¦vs[monnaie] / v for mois¦v / vs[monnaie] for mois¦[U4] les cours, dans le bon sens"
"app/modules/recueil/adaptateurs/banque_centrale.py¦ or ref[\"colonne_attendue\"].encode() not in lu.contenu[:400]:¦:¦[U4] les cours collectés"
"app/modules/recherche/releve.py¦                + T.C_MONNAIE¦                + \"\" and T.C_MONNAIE¦[U5] la consigne"
"app/modules/recherche/releve.py¦        return self.k.monnaie or \"USD\"¦        return self.k.monnaie or \"EUR\"¦[U5] en dollars"
"$T¦    return dire(gabarits.carnet_texte({g.id: gabarits._vers(g) for g in faits}), monnaie)¦    return gabarits.carnet_texte({g.id: gabarits._vers(g) for g in faits})¦[U5] nos unités"
"$T¦: v.replace(monnaie, \"¤\") if k¦: v.replace(monnaie, \"\$\") if k¦[U5] le calcul parle"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
