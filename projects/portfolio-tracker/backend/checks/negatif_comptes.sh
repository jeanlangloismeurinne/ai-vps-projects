#!/usr/bin/env bash
# TEST NÉGATIF de `check_comptes.py` — au moins une mutation par garde du module des comptes (M4, lot 1 :
# `roadmap/V3/M4-comptes-segments.md` §3, C1, C2, C4, C9, C10 et les exceptions), chacune exigeant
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
"$C¦             tuple({**l, \"document\": document} for l in c.lectures), c.equation or \"\")¦             tuple(dict(l) for l in c.lectures), c.equation or \"\")¦[C2] chaque case déposée dit son origine"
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
"$J¦    \"sans_donnees_structurees\": {\"libelle\": \"aucune donnée comptable structurée\", \"genre\": \"donnees_comptables_structurees\"},¦    \"sans_donnees_structurees\": {\"libelle\": \"aucune donnée comptable structurée\", \"genre\": null},¦[C10] sans données structurées"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
