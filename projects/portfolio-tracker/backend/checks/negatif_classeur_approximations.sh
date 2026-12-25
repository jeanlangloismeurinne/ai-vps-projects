#!/usr/bin/env bash
# TEST NÉGATIF de `check_classeur_approximations.py` — au moins une mutation par garde du lot 5 du classeur (M7 :
# `roadmap/V3/M7-modele-entreprise.md` §6, [P1]-[P9]), chacune exigeant exit≠0 + FAIL sur l'assert NOMMÉ + bilan
# atteint (harnais `_negatif.sh`).
#   bash checks/negatif_classeur_approximations.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_classeur_approximations.py"
A="app/modules/classeur/approximation.py"
C="app/modules/classeur/coeur.py"
G="app/modules/classeur/gestes.py"
J="app/modules/classeur/referentiel.json"

mutations=(
"$C¦    return etats == {\"compte_zero\"}¦    return False¦[P4] une charge jamais déposée"
"$C¦    return etats == {\"compte_zero\"}¦    return \"compte_zero\" in etats¦[P4] déposée une année"
"$C¦            if suit or inconnu:¦            if suit:¦[P4] une charge jamais déposée"
# [P3] un coût né des ventes repasse en montant, avec son passé nul.
"$J¦        \"suit_les_ventes\": true¦        \"suit_ignore\": true¦[P3] fictif : presque rien n'est encore vendu"
"$C¦            if suit or inconnu:¦            if inconnu:¦[P3] fictif : presque rien n'est encore vendu"
# [P3] un financement portant intérêt oublié de la dette.
"$J¦      \"dette_financiere_non_courante\",¦      \"dette_financiere_non_courante\"], \"ignore\": [¦[P3] la dette du classeur est celle des filtres"
# [P1] les dimensions ne sont plus comparées.
"$A¦        if d != cible:¦        if False:¦[P1] un moteur de mauvaise dimension fait refuser le référentiel"
# [P1] un moteur du produit hors des moteurs passe.
"$A¦            if v not in m[\"moteurs\"]:¦            if False:¦[P1] un moteur du produit absent des moteurs fait refuser le référentiel"
# [P1] l'approximation de départ n'est plus vérifiée.
"$C¦    if a is not None and not (a in r[\"methodes\"] and r[\"methodes\"][a].get(\"approximation\")):¦    if False:¦[P1] une approximation de départ qui n'en est pas une est refusée"
# [P2] plus d'approximation de départ.
"$C¦                and origines.get(x.cle) == {C.PART_A_ESTIMER}):¦                and False):¦[P2] fictif : un sous-marché sans aucun chiffre publié reconstruit son marché"
# [P2] une seule colonne à estimer suffit (Hyperscale, publié aux trimestres, serait approximé).
"$C¦                and origines.get(x.cle) == {C.PART_A_ESTIMER}):¦                and C.PART_A_ESTIMER in origines.get(x.cle, set())):¦[P2] NVDA réel, interrupteur allumé : les six sous-marchés d'Edge reconstruisent leur marché, Hyperscale (publié) non"
# [P2] le kit ne passe plus avant.
"$C¦        if (x.genre == C.REVENU and x.methode.origine == \"gabarit\" and x.methode.id != \"somme_des_sous_lignes\"¦        if (x.genre == C.REVENU and x.methode.id != \"somme_des_sous_lignes\"¦[P2] fictif : le kit passe avant l'approximation de départ"
# [P2] une ligne somme de ses sous-lignes est approximée.
"$C¦        if (x.genre == C.REVENU and x.methode.origine == \"gabarit\" and x.methode.id != \"somme_des_sous_lignes\"¦        if (x.genre == C.REVENU and x.methode.origine == \"gabarit\"¦[P2] fictif : une ligne somme de ses sous-lignes n'est jamais approximée"
# [P3] l'impôt rapporté au chiffre d'affaires.
"$J¦\"denominateur\": \"resultat_avant_impot\",¦\"denominateur_ignore\": \"resultat_avant_impot\",¦[P3] fictif : l'impôt en taux du résultat avant impôt"
# [P3] un dénominateur négatif passe pour un ratio.
"$C¦        en_ratio = den is not None and den > 0 and (¦        en_ratio = den is not None and den != 0 and (¦[P3] fictif : résultat avant impôt négatif → l'impôt en montant, motivé"
# [P3] les postes de bilan lus à l'exercice (date de flux).
"$C¦    per = _instant(e) if spec.get(\"instant\") else e¦    per = e¦[P3] fictif : besoin en fonds de roulement"
# [P3] « -x » ne se soustrait plus.
"$C¦        signe, nom = (-1.0, t[1:]) if t.startswith(\"-\") else (1.0, t)¦        signe, nom = (1.0, t[1:]) if t.startswith(\"-\") else (1.0, t)¦[P3] fictif : besoin en fonds de roulement"
# [P3] la trésorerie nette hors de la colonne de sa date.
"$C¦        col = next((c.id for c in cols if c.fin == b[1:]), \"\")¦        col = \"\"¦[P3] fictif : trésorerie nette au dernier bilan"
# [P3] les dettes ne se soustraient plus.
"$C¦            tn = liq - det¦            tn = liq¦[P3] fictif : trésorerie nette au dernier bilan"
# [P3] « compté zéro » devient un absent.
"$C¦    if c.etat == \"compte_zero\":¦    if False:¦[P3] fictif : trésorerie nette au dernier bilan"
# [P3] des mois de survie pour une société qui ne consomme pas.
"$C¦            if fl is not None and fl[0] < 0:¦            if fl is not None:¦[P3] fictif : une société qui ne consomme pas sa trésorerie"
# [P3] les rachats s'ajoutent aux émissions.
"$C¦        n = abs(em[0] if em else 0.0) - abs(ra[0] if ra else 0.0)¦        n = abs(em[0] if em else 0.0) + abs(ra[0] if ra else 0.0)¦[P3] fictif : émissions nettes d'actions"
# [P3] le nombre d'actions disparaît en silence.
"$C¦        out.append(C.Case(cle_a, \"nombre_d_actions\", \"\", C.VIDE,¦        (C.Case(cle_a, \"nombre_d_actions\", \"\", C.VIDE,¦[P3] fictif : sans actions dans les comptes"
# [P3] le flux disponible perd son signe.
"$C¦            cases.append(C.Case(cle_f, \"flux_de_tresorerie_disponible\", e, C.CALCULE, fl[0], fl[0], fl[0], fl[1],¦            cases.append(C.Case(cle_f, \"flux_de_tresorerie_disponible\", e, C.CALCULE, abs(fl[0]), abs(fl[0]), abs(fl[0]), fl[1],¦[P3] fictif : le flux de trésorerie disponible des comptes"
# [P4] les repères ne pèsent plus.
"$C¦            return 1.0, False     # les repères portent sur tout le chiffre d'affaires¦            return None, False¦[P4] fictif : prévision de la direction et consensus"
# [P4] les repères à trianguler.
"$C¦                              trianguler=p is not None and p >= seuil and cle != (\"#societe\", \"reperes\")))¦                              trianguler=p is not None and p >= seuil))¦[P4] fictif : prévision de la direction et consensus"
# [P4] le consensus sur toutes les années.
"$C¦proj[:int(ref[\"reperes\"][\"annees_du_consensus\"])], consensus, ref)¦proj, consensus, ref)¦[P4] fictif : prévision de la direction et consensus"
# [P5] la triangulation ignore le seuil du référentiel.
"$C¦                              trianguler=p is not None and p >= seuil and¦                              trianguler=p is not None and p >= 0.10 and¦[P5] fictif : le seuil de triangulation est lu au référentiel"
# [P5] plus rien à trianguler.
"$C¦                              trianguler=p is not None and p >= seuil and¦                              trianguler=False and¦[P5] fictif : à trianguler ssi le poids atteint le seuil du référentiel"
# [P6] la dispersion n'est plus jugée.
"$A¦    elif dispersion is None or dispersion > disp_max:¦    elif dispersion is None:¦[P6] un lien erratique : approximation rejetée"
# [P6] trop peu de colonnes passe pour un jugement.
"$A¦    if n < points_min:¦    if False:¦[P6] trop peu de colonnes : faible"
# [P6] la tendance n'est plus lue (la moyenne).
"$A¦    a, b = _tendance(ys)¦    a, b = sum(ys) / n, 0.0¦[P6] un lien qui suit sa tendance"
# [P6] la prédiction voit la colonne qu'elle prédit.
"$A¦        a2, b2 = _tendance(ys[:-1])¦        a2, b2 = _tendance(ys)¦[P6] une rupture à la dernière colonne"
# [P6] une grandeur nulle n'est plus écartée.
"$A¦        if o is None or not o > 0 or v is None or float(v) < 0:¦        if o is None:¦[P6] une colonne sans grandeur positive est écartée et nommée"
# [P6] le seuil de dispersion écrit dans le code.
"$A¦    points_min, disp_max, hors_max = int(p[\"points_min\"]), float(p[\"dispersion_max\"]), \\¦    points_min, disp_max, hors_max = int(p[\"points_min\"]), 0.25, \\¦[P6] le seuil de dispersion est lu au référentiel"
# [P7] les parts réparties également.
"$A¦    return C.EcartDecompose(total=total, moteurs=tuple((v, rapports[v], logs[v] / lt) for v in vars_))¦    return C.EcartDecompose(total=total, moteurs=tuple((v, rapports[v], 1.0 / len(vars_)) for v in vars_))¦[P7] l'écart vient d'un seul moteur"
# [P7] un moteur nul n'est plus refusé.
"$A¦              or not float(prevu[v]) > 0 or not float(realise[v]) > 0]¦              ]¦[P7] un moteur nul : non décomposable"
# [P8] une méthode fixe se change.
"$G¦        if x.methode.id not in catalogue(self.ref, x.genre) and x.methode.id != \"somme_des_sous_lignes\":¦        if False:¦[P8] une méthode de la situation financière ne se change pas"
# [P8] les lignes de la société sans catalogue.
"$G¦    if genre in (C.COUT, C.SOCIETE):¦    if genre == C.COUT:¦[P8] le besoin en fonds de roulement passe en montant annuel"
# [P9] le genre « societe » refusé par le contrat.
"$C¦for x in classeur.lignes if x.genre not in C.GENRES_DE_LIGNE]¦for x in classeur.lignes if x.genre not in (C.REVENU, C.COUT)]¦[P9] fictif : le classeur passe \`defauts\`"
# Lot 6 — le plus PETIT des deux nombres d'actions (RVMD : 214,9 M au lieu de 216,3 M).
"$C¦        v, lib, pieces = max(candidats, key=lambda x: x[0])¦        v, lib, pieces = min(candidats, key=lambda x: x[0])¦en circulation (125) plus grand"
# Lot 6 — un bilan antérieur au dernier trimestre n'est plus écarté.
"$C¦    if circ and (not dil or circ[0].fin >= fin_dil):¦    if circ:¦bilan ANTÉRIEUR au dernier trimestre"
# Lot 6 — la dilution passée sur un exercice sur deux (le précédent oublié : rapport à lui-même).
"$C¦            d = b[0] / a[0] - 1.0¦            d = b[0] / b[0] - 1.0¦dilution passée 100 ÷ 80"
# Lot 6 — données : le classeur lit les actions de base au lieu des diluées.
"$J¦  \"actions_diluees\": \"actions_moyennes_diluees\",¦  \"actions_diluees\": \"actions_moyennes_de_base\",¦NVDA réel : 24 186 M dilués"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
