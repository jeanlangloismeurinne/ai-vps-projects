#!/usr/bin/env bash
# TEST NÉGATIF de `check_comptes.py` — au moins une mutation par garde du module des comptes (M4, lots 1
# à 3 : `roadmap/archive/V3-M4-comptes-segments.md` §3, C1, C2, C4, C5, C6, C7, C9, C9 bis, C10 et les exceptions ; [RF] réouverture du 2026-12-20 : périodes refaites), chacune exigeant
# exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`). Les gardes déléguées à la
# reconstitution reprise (`socle_comptes.py`) se mutent chez leur détenteur.
#   bash checks/negatif_comptes.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_comptes.py"
C="app/modules/comptes/coeur.py"
K="app/modules/comptes/contrat.py"
J="app/modules/comptes/referentiel.json"
G="app/modules/comptes/gabarit_generaliste.yaml"
S="app/knowledge/socle_comptes.py"
P="app/modules/comptes/participations.py"
D="app/modules/comptes/rapport_detaille.py"
SG="app/modules/comptes/segments.py"
BA="app/modules/comptes/adaptateurs/balisage.py"

mutations=(
# [T0] le cœur ouvre lui-même une connexion.
"$C¦import json¦import json\nimport urllib.request¦[T0] ni réseau, ni base, ni modèle : coeur.py"
# [C1] un concept comptable écrit dans le cœur.
"$C¦LIGNE_ANCRE_BILAN = \"total_actif\"¦LIGNE_ANCRE_BILAN = \"total_actif\"\nCONCEPT = \"Deposits\"¦[C1] aucun concept comptable dans le code : coeur.py"
# [C1] … même un concept que le vocabulaire ne connaît pas (le filet de forme).
"$K¦AUTEUR_SYSTEME = \"systeme\"¦AUTEUR_SYSTEME = \"systeme\"\n_X = \"LoansReceivableNet\"¦[C1] aucun concept comptable dans le code : contrat.py"
# [C1] la famille ne vient plus du référentiel (liste figée dans le code).
"$C¦    for f in referentiel()[\"familles\"][\"liste\"]:¦    for f in [x for x in referentiel()[\"familles\"][\"liste\"] if x[\"id\"] in (\"bancaire\", \"assurance\", \"generaliste\")]:¦[C1] une famille ajoutée au référentiel est reconnue sans code"
# [C1] le gabarit ne vient plus du référentiel.
"$C¦    gabarit = _gabarit(_familles()[famille.id][\"gabarit\"])¦    gabarit = _gabarit(\"gabarit_generaliste.yaml\")¦[C1] une ligne ajoutée au gabarit est reconstituée sans code"
# [C2] l'origine d'une case perd son document.
"$C¦             tuple({\"document\": document, **l} for l in c.lectures), c.equation or \"\")¦             tuple(dict(l) for l in c.lectures), c.equation or \"\")¦[C2] chaque case déposée dit son origine"
# [C2] un écart de bouclage est absorbé (chez le détenteur : la reconstitution reprise).
"$S¦        statut = \"ok\" if abs(gauche - droite) <= _tolerance(gauche, droite) else \"ecart\"¦        statut = \"ok\"¦[C2] un total qui ne retombe pas publie son écart"
# [C2] les cases « par différence » disparaissent du contrat.
"$C¦        for c in socle.cellules.values())¦        for c in socle.cellules.values() if c.etat != \"par_difference\")¦[C2] le solde d'une équation est calculé par différence, visible"
# [C2] le dernier bilan d'une société qui a ses exercices est perdu.
"$C¦    if periodes:¦    if periodes:\n        periodes = [p for p in periodes if p.nature != \"dernier_bilan\"]¦[C2] le dernier bilan (30/06/2026)"
# [C4] les ratios ne sont plus recalculés : une valeur figée.
"$C¦    structure = _structure(comptes)¦    structure = globals().setdefault(\"_fige_\" + comptes.emetteur, _structure(comptes))¦[C4] les ratios suivent les cases à la lecture"
# [C4] la version des ratios sort de l'empreinte.
"$C¦    return (VERSION_CONTRAT, comptes.version_gabarit, comptes.version_referentiel, RM.VERSION_RATIOS,¦    return (VERSION_CONTRAT, comptes.version_gabarit, comptes.version_referentiel,¦[C4] changer les conventions des ratios change l'empreinte"
# [C4] la version du gabarit sort de l'empreinte.
"$C¦    return (VERSION_CONTRAT, comptes.version_gabarit, comptes.version_referentiel, RM.VERSION_RATIOS,¦    return (VERSION_CONTRAT, comptes.version_referentiel, RM.VERSION_RATIOS,¦[C4] changer de gabarit change l'empreinte"
# [C9] le seuil n'est plus lu (tout indice non nul suffit).
"$C¦        if choisie == defaut and valeur is not None and valeur >= float(ind[\"seuil\"]):¦        if choisie == defaut and valeur:¦[C9] sous le seuil, la famille par défaut"
# [C9] l'indice n'est plus lu du tout : tout le monde est généraliste.
"$C¦        if choisie == defaut and valeur is not None and valeur >= float(ind[\"seuil\"]):¦        if False:¦[C9] une banque fictive"
# [C9] une famille sans gabarit reçoit tout de même des comptes industriels.
"$C¦    if not famille.a_un_gabarit:¦    if False:¦[C9] une banque fictive"
# [C9] le seuil bancaire passe au-dessus de JPM (le référentiel décide).
"$J¦\"concepts\": [\"Deposits\"], \"rapporte_a\": \"Assets\", \"seuil\": 0.2}¦\"concepts\": [\"Deposits\"], \"rapporte_a\": \"Assets\", \"seuil\": 0.9}¦[C9] JPM réel : famille « bancaire »"
# [C9] le code d'activité décide la famille au lieu de la recouper.
"$C¦    recoupement = _recoupement(choisie, code_activite, familles)¦    recoupement = _recoupement(choisie, code_activite, familles)\n    if \"DÉSACCORD\" in recoupement:\n        choisie = \"bancaire\"¦[C9] un désaccord du code d'activité est dit, sans changer la famille"
# [C9] le désaccord se tait.
"$C¦    return (f\"code d'activité {code_activite} : DÉSACCORD — il désigne la famille « {attendue} » ; \"¦    return (f\"code d'activité {code_activite} : concordant — il désigne la famille « {attendue} » ; \"¦[C9] un désaccord du code d'activité est dit"
# [C9] votre correction ne l'emporte plus.
"$C¦        choisie, auteur = correction[\"famille\"], correction[\"auteur\"]¦        auteur = correction[\"auteur\"]¦[C9] votre correction l'emporte"
# [C9] une correction sans motif passe.
"$C¦        if not str(correction.get(\"auteur\") or \"\").strip() or len(str(correction.get(\"motif\") or \"\").strip()) < 10:¦        if not str(correction.get(\"auteur\") or \"\").strip():¦[C9] une correction sans motif est refusée"
# [C9] la famille n'est plus motivée par son indice.
"$C¦            motif = (f\"{ind['libelle']} = {valeur:.0%} du total de l'actif au {fin} \"¦            motif = (f\"{ind['libelle']} au {fin} \"¦[C9] la famille sans gabarit est un manque nommé, la famille motivée"
# [X1] les exceptions ne sont plus filtrées par émetteur.
"$C¦        if e.get(\"emetteur\") != emetteur:¦        if False:¦[X1] l'exception d'un émetteur ne s'applique pas à un autre"
# [X1] une exception sans pièce passe.
"$C¦        if len(motif) < 40 or not piece.startswith(\"http\"):¦        if len(motif) < 40:¦[X1] une exception sans pièce est refusée"
# [X1] l'exception n'est plus transmise à la reconstitution.
"$C¦    socle = SC.reconstituer(dict(faits), gabarit, reclassements=reclassements, periodes=(periodes, refus))¦    socle = SC.reconstituer(dict(faits), gabarit, periodes=(periodes, refus))¦[X1] l'exception porte son motif et sa pièce, et alimente sa ligne"
# [X1] l'ancien reclassement NVDA revient (en donnée).
"$J¦  \"exceptions\": [¦  \"exceptions\": [\n    {\"emetteur\": \"NVDA\", \"ligne\": \"participations\", \"concepts\": [\"EquitySecuritiesWithoutReadilyDeterminableFairValueAmount\"], \"motif\": \"un reclassement par société, que la règle générale doit remplacer\", \"piece\": \"https://example.org\"},¦[X1] NVDA : aucune exception"
# [C10] une société sans exercice ne reçoit plus son dernier bilan (chez le détenteur des périodes du module).
"$C¦    if dernier is not None:¦    if False:¦[C10] un seul trimestre : le dernier bilan est reconstitué"
# [C10] le manque de l'exercice se tait.
"$C¦        manques.append(m(\"sans_exercice\", \"; \".join(r for r in refus if \"exercice\" in r)¦        (m(\"sans_exercice\", \"; \".join(r for r in refus if \"exercice\" in r)¦[C10] le manque est nommé"
# [C10] le manque des exercices incomplets se tait.
"$C¦    elif len(exercices) < SC.NB_EXERCICES:¦    elif False:¦[C10] moins de cinq exercices"
# [C10] le genre qui comble l'absence de données se perd.
# ── Lot 2 : la règle générale des titres de participation [P] ──
# [T0] le lecteur des rapports va lui-même au réseau.
"$D¦import json¦import json\nimport urllib.request¦[T0] ni réseau, ni base, ni modèle : rapport_detaille.py"
# [C1] un axe écrit dans la règle.
"$P¦REFUSE = \"refuse\"¦REFUSE = \"refuse\"\n_AXE = \"BalanceSheetLocationAxis\"¦[C1] aucun concept comptable dans le code : participations.py"
# un emplacement propre à la société n'est plus reconnu par la ligne qui le déclare.
"$P¦        if declare is not None and abs(declare.valeur - valeur) <= _tol(valeur):¦        if False:¦[P] NVDA réel au 25/01/2026"
# la table des emplacements standard n'est plus lue.
"$P¦        elif ligne in (table.get(m) or ()):¦        elif False:¦[P] un emplacement standard"
# une ligne propre au bilan n'est plus reconnue.
"$P¦        if ligne in titres:¦        if False:¦[P] une ligne propre au bilan"
# ce que la grille sort déjà du capital est séparé une seconde fois.
"$P¦        if lecteur in hors:¦        if False:¦[P] MSFT réel : 27 240"
# une ligne de placements déclinée par instrument n'est plus lue.
"$P¦        if instr:¦        if False:¦[P] une ligne de placements déclinée par instrument"
# deux concepts au même emplacement sont additionnés.
"$P¦                montant, faits = max(par_concept, key=lambda x: x[0])¦                montant, faits = sum(x[0] for x in par_concept), [f for x in par_concept for f in x[1]]¦[P] deux concepts de titres au même emplacement"
# deux faits identiques : le dernier lu, pas le plus précis (4 800 arrondi au lieu de 4 840).
"$P¦        if f.axes not in par_axes or f.precision > par_axes[f.axes].precision:¦        if True:¦[P] NVDA réel au 25/01/2026"
# un emplacement qui ne désigne aucune ligne se tait.
"$P¦    for m in sorted(membres - set(designe)):¦    for m in []:¦[P] un emplacement qui ne désigne aucune ligne"
# le rapprochement se tait.
"$P¦    out += _non_rapproches(r, instant, titres, axe, out)¦    out += []¦[P] NVDA réel au 26/01/2025"
# le rapprochement ne sait plus qu'une ligne de placements contient des titres (faux signalements MSFT).
"$P¦                    or any(x.decision == DEJA_HORS and total <= x.montant + _tol(total) for x in vus))¦                    )¦[P] MSFT réel : aucun classement, aucun titre non rapproché"
# la garde contre le double comptage ne lit plus le solde.
"$P¦        if solde is None or total > solde + _tol(total, solde):¦        if solde is None:¦[P] plus que le solde"
# une ligne lue par une autre ligne du gabarit est vidée quand même.
"$P¦        elif lecteur:¦        elif False:¦[P] dans une ligne lue par une autre ligne du gabarit"
# le plus ancien rapport fait foi.
"$C¦    return sorted(lus, key=lambda r: (r.publie_le, r.depot), reverse=True), illisibles¦    return sorted(lus, key=lambda r: (r.publie_le, r.depot)), illisibles¦[P] deux rapports couvrent le même bilan"
# le premier rapport venu sert à tous les bilans.
"$C¦        couvrants = [r for r in rapports if any(r.valeur(c, p.fin) is not None for c in concepts_actif)]¦        couvrants = list(rapports)¦[P] un instant sans rapport"
# la seconde reconstitution n'a pas lieu : les titres ne sont dans aucune case.
"$C¦    if imposees:¦    if False:¦[P] NVDA réel : les cases reçoivent"
# … ou la reconstitution reprise ignore les cases imposées (chez le détenteur).
"$S¦            if ligne.recettes_par_emetteur and (ligne.id, periode.id) in (imposees or {}):¦            if False:¦[P] NVDA réel : les cases reçoivent"
# l'origine d'un titre séparé perd le document du rapport.
"$C¦            lectures = [{**f, \"document\": x.document, \"accn\": x.depot, \"filed\": r.publie_le,¦            lectures = [{**f, \"accn\": x.depot, \"filed\": r.publie_le,¦[P] NVDA réel : chaque titre séparé dit son origine"
# les bilans sans rapport se taisent.
"$C¦    if non_lus or illisibles:¦    if False:¦[P] sans données détaillées"
# un rapport illisible se tait.
"$C¦            illisibles.append(f\"{x.get('depot') or x['document']} : {exc}\")¦            pass¦[P] un rapport sans instance"
# les titres non localisés ne sont plus un manque.
"$C¦    if douteux:¦    if False:¦[P] un emplacement qui ne désigne aucune ligne"
# une exception par société vers les titres de participation passe.
"$C¦        if e.get(\"ligne\") in referentiel()[\"titres_de_participation\"][\"vers\"].values():¦        if False:¦[P] une exception par société"
# le référentiel décide du côté du bilan (inversé).
"$J¦    \"vers\": {\"courant\": \"participations_courantes\", \"non_courant\": \"participations\"}¦    \"vers\": {\"courant\": \"participations\", \"non_courant\": \"participations_courantes\"}¦[P] NVDA réel au 25/01/2026"
# le référentiel décide ce qui est déjà hors du capital (placements à long terme retirés).
"$J¦    \"lignes_hors_capital\": [\"tresorerie\", \"placements_court_terme\", \"placements_long_terme\"],¦    \"lignes_hors_capital\": [\"tresorerie\", \"placements_court_terme\"],¦[P] MSFT réel : 27 240"
"$J¦    \"sans_donnees_structurees\": {\"libelle\": \"aucune donnée comptable structurée\", \"genre\": \"donnees_comptables_structurees\"},¦    \"sans_donnees_structurees\": {\"libelle\": \"aucune donnée comptable structurée\", \"genre\": null},¦[C10] sans données structurées"
# ── Lot 3 : ventilation [V] (C5), découpages superposés [D] (C6), périmètre [R] (C7) ──
# [T0] l'adaptateur du format ouvre une connexion.
"$BA¦from typing import Any, Mapping, Sequence¦from typing import Any, Mapping, Sequence\nimport httpx¦[T0] ni réseau, ni base, ni modèle : balisage.py"
# [C1] un axe écrit dans le module de la ventilation.
"$SG¦ANTERIEUR = \"anterieur\"¦ANTERIEUR = \"anterieur\"\n_AXE = \"BusinessAcquisitionAxis\"¦[C1] aucun concept comptable dans le code : segments.py"
# [V] le reste d'un raccord est absorbé (tout boucle).
"$SG¦TOTAL, \"d1\", r[\"statut\"], r[\"total\"]¦TOTAL, \"d1\", \"boucle\", r[\"total\"]¦[V] le résultat sectoriel qui dépasse"
# [V] une cellule perd le rapport de la collecte qui la porte.
"$SG¦                           document_de.get(c.get(\"accn\") or \"\", \"\"), c.get(\"accn\")¦                           \"\", c.get(\"accn\")¦[V] chaque cellule publiée dit le rapport"
# [V] les faits non rattachés sont perdus.
"$SG¦        tuple(NonRattache(n.axe, n.membre, n.periode, n.concept, n.valeur, n.accn) for n in releve.non_rattaches),¦        (),¦[V] les faits sans ligne du gabarit sont listés"
# [V] sans rapport, la ventilation manquante se tait.
"$C¦        return [m(\"ventilation_non_lue\", \"; \".join(illisibles) or \"aucun rapport détaillé collecté\")]¦        return []¦[V] aucun rapport : la ventilation manque"
# [V] un rapport illisible se tait (chez l'adaptateur).
"$BA¦            illisibles.append(f\"rapport {nom} illisible : {exc}\")¦            pass¦[V] un rapport illisible : nommé dans le manque"
# [V] un chiffre d'affaires non raccordé n'est plus un manque.
"$C¦if r.niveau == SG.TOTAL and r.ligne == SG.LIGNE_QUI_BOUCLE and r.statut == SG.NON_VENTILE]¦if r.niveau == SG.TOTAL and r.ligne == SG.LIGNE_QUI_BOUCLE and r.statut == \"jamais\"]¦[V] un chiffre d'affaires ventilé qui ne retombe pas"
# [V] toute ligne doit retomber (un reste sectoriel devient un manque).
"$C¦if r.niveau == SG.TOTAL and r.ligne == SG.LIGNE_QUI_BOUCLE and r.statut == SG.NON_VENTILE]¦if r.niveau == SG.TOTAL and r.statut == SG.NON_VENTILE]¦[V] le résultat sectoriel qui dépasse"
# [D] les découpages superposés ne sont plus cherchés.
"$SG¦    if not depasse:¦    if True:¦[D] deux découpages superposés reconnus par les montants"
# [D] un ensemble qui retombe à UNE période suffit.
"$SG¦                      if all(e in par_periode[p] for p in depasse if e <= premier[p])),¦                      if any(e in par_periode[p] for p in depasse if e <= premier[p])),¦[D] un membre d'aucun découpage est dit hors découpage"
# [D] la recherche n'est plus bornée.
"$SG¦    if len(candidats) > max_membres:¦    if False:¦[D] trop de membres au premier niveau"
# [D] les membres hors découpage se taisent.
"$SG¦    hors = tuple(sorted(tous - frozenset().union(*retenus)))¦    hors = ()¦[D] un membre d'aucun découpage est dit hors découpage"
# [D] le lien entre deux découpages n'est plus dit.
"$SG¦            if j != i and len(seul) == 1 and reste:¦            if False:¦[D] le découpage dit ce qui le relie à l'autre"
# [D] les découpages superposés sont raccordés comme un seul (la somme des deux).
"$SG¦        if superposes:¦        if False:¦[D] chaque découpage est raccordé à part"
# [D] l'invariant rompu reste un refus alors que les découpages l'expliquent.
"$SG¦            expliques.add(f\"[{axe}]\")¦            pass¦[D] jamais additionnés"
# [D] la recherche porte sur toute ligne (un résultat sectoriel « superposé »).
"$SG¦    a_boucler = {p: ms for (l, p), ms in groupes.items() if l == LIGNE_QUI_BOUCLE and (l, p) in totaux}¦    a_boucler = {p: ms for (l, p), ms in groupes.items() if l == \"resultat_exploitation\" and (LIGNE_QUI_BOUCLE, p) in totaux}¦[D] deux découpages superposés reconnus par les montants"
# [D] la hiérarchie déclarée est ignorée (chez l'adaptateur) : NVDA reçoit des découpages superposés.
"$BA¦                hierarchie.setdefault(enfant, parent)¦                pass¦[D] NVDA réel avec sa hiérarchie"
# [R] une addition vérifiée passe pour une valeur publiée.
"$SG¦                               in marques else c.get(\"origine\") or \"publie\", document_de) for c in vue[\"cellules\"]]¦                               in marques else \"publie\", document_de) for c in vue[\"cellules\"]]¦[R] NVDA réel, activités"
# [R] la série comparable ne dit plus d'où elle part.
"$SG¦        exclut.append(f\"périodes d'avant {ch['comparable_depuis']} : rupture de découpage, hors de la série comparable\")¦        pass¦[R] NVDA réel, zones"
# [R] le découpage antérieur rendu à part se tait.
"$SG¦        exclut.append(f\"le découpage antérieur, tel que publié, est rendu à part, hors de la série : {lib(anciens)}\")¦        pass¦[R] NVDA réel, activités"
# [R] l'acquisition significative n'est plus portée par la série.
"$SG¦                     acquisitions if ch[\"ligne\"] == LIGNE_QUI_BOUCLE else ())¦                     ())¦[R] fictif : une acquisition significative"
# [R] le seuil d'acquisition ne vient plus du référentiel (1 %).
"$J¦    \"seuil_acquisition_significative\": 0.05¦    \"seuil_acquisition_significative\": 0.01¦[R] fictif : sous le seuil du référentiel"
# [P] la règle d'avant le 2026-12-05 : le plus récent fait foi, point.
"$C¦        r, rels = min(enumerate(lectures_du_bilan), key=lambda ir: (¦        r, rels = min(enumerate(lectures_du_bilan), key=lambda ir: ir[0] if True else (¦[P] le rapport qui situe les titres l'emporte sur un rapport plus récent"
# [P] l'emplacement n'est plus le premier critère : le bilan clos d'abord.
"$C¦            -sum(x.montant for x in ir[1][1] if x.decision in _SITUES),¦            0,¦[P] le rapport qui situe les titres l'emporte sur le rapport que le bilan clôt"
# [P] « situé » réduit aux seuls titres séparés : un emplacement lu ailleurs ne compte plus.
"$C¦_SITUES = (PT.SEPARE, PT.DEJA_HORS, PT.RANGE_AILLEURS)¦_SITUES = ()¦[P] le rapport qui situe les titres l'emporte sur le rapport que le bilan clôt"
# [P] un rapport muet vaut un rapport qui nomme (la mention n'est plus un critère).
"$C¦            -sum(x.montant for x in ir[1][1]),¦            0,¦[P] un rapport muet sur les titres ne fait pas taire"
# [P] à égalité, le plus récent (le bilan clos n'est plus consulté).
"$C¦            _bilan_clos(ir[1][0], concepts_actif) != p.fin, ir[0]))[1]¦            ir[0]))[1]¦[P] à information égale, un bilan se lit dans le rapport qu'il clôt"
# [P] le bilan clos lu au PREMIER instant de l'actif : un rapport postérieur « clôt » le bilan qu'il reprend.
"$C¦    return max((i for i in r.instants() if any(r.valeur(c, i) is not None for c in concepts_actif)), default=\"\")¦    return min((i for i in r.instants() if any(r.valeur(c, i) is not None for c in concepts_actif)), default=\"\")¦[P] à information égale, un bilan se lit dans le rapport qu'il clôt"
# [RF] (réouverture du 2026-12-20) le refait n'est plus marqué : une période déduite passe pour publiée.
"$SG¦    marques = {(x[\"axe\"], x[\"ligne\"], x[\"membre\"], x[\"periode\"], x[\"accn\"]) for x in refaits}¦    marques = set()¦[RF] R2 la période sert la version du rapport récent"
# [RF] la période est refaite même sans écart (le rapport récent remplace tout).
"$SG¦            if abs(ancien.valeur - d.valeur) > 1.5 * _arrondi(cumul, trimestre, ancien.valeur, plafond=plafond):¦            if abs(ancien.valeur - d.valeur) > -1:¦[RF] R3 aucun écart"
# [RF] seuls les membres en écart sont repris : parents et enfants viennent de deux rapports.
"$SG¦        deduites += [d for d in retenues if d.periode in periodes]¦        deduites += [d for d, _ in ecarts]¦[RF] R3 NVDA réel"
# [RF] aucune tolérance d'arrondi : un million d'écart au million près devient un refait.
"$SG¦            if abs(ancien.valeur - d.valeur) > 1.5 * _arrondi(cumul, trimestre, ancien.valeur, plafond=plafond):¦            if abs(ancien.valeur - d.valeur) > 0:¦[RF] un écart d'un million sur des faits arrondis"
# [RF] l'unité d'arrondi n'est plus lue sur les montants (toujours le plafond).
"$SG¦    u = 1.0¦    u = plafond¦[RF] au dollar près"
# [RF] la durée d'un trimestre seul ne vient plus du référentiel.
"$J¦\"jours_d_un_trimestre\": [80, 100]¦\"jours_d_un_trimestre\": [200, 300]¦[RF] R3 un reclassement entre membres"
# [RF] (lot C) un rapport récent rejoint le PREMIER régime compatible, pas le plus récent : le T1 d'avant le refait revient.
"app/knowledge/perimetre.py¦            (i for i in reversed(range(len(regimes)))¦            (i for i in range(len(regimes))¦[RF] un rapport plus récent, cohérent avec le refait, le garde"
"app/knowledge/perimetre.py¦            (i for i in reversed(range(len(regimes)))¦            (i for i in range(len(regimes))¦[RF] NVDA réel avec le 10-Q de T3"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
