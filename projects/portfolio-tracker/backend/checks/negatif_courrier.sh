#!/usr/bin/env bash
# TEST NÉGATIF de `check_courrier.py` — le relevé du courrier (M4 rouvert, lot C : `roadmap/V3/M4-reouverture-refaits.md`,
# C1-C7), au moins une mutation par garde, chacune exigeant exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint
# (harnais `_negatif.sh`).
#   bash checks/negatif_courrier.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_courrier.py"
WITH_FRONT=1
RC="app/modules/recueil/coeur.py"
SEC="app/modules/recueil/adaptateurs/registre_sec.py"
M4="app/modules/comptes/contrat.py"
M4D="app/modules/comptes/dossier.py"
CD="app/modules/carte/dossier.py"
RG="app/modules/carte/rangement.py"
ET="app/modules/etude/coeur.py"

mutations=(
# [C1] un dépôt déjà rangé est relancé quand même.
"$RC¦        if await depot.parties_rangees(emetteur, adaptateur.nom, d.identifiant):¦        if False:¦[C1] le dernier rapport périodique déjà rangé : rien relancé"
# [C1] tous les travaux répondus sont relancés, quel que soit leur genre.
"$RC¦               if t[\"statut\"] == REPONDUE and Demande(**t[\"demande\"]).genre in ref[\"genres\"]]¦               if t[\"statut\"] == REPONDUE]¦[C1] un genre hors du courrier (annonces) n'est jamais relancé"
# [C1] la relance ne porte plus la marque du dépôt.
"$RC¦            await depot.ecrire_travail({**t, \"statut\": LANCEE, \"motif\": \"\", \"courrier\": marque})¦            await depot.ecrire_travail({**t, \"statut\": LANCEE, \"motif\": \"\"})¦[C1] les travaux des genres du courrier relancés, marqués du dépôt"
# [C1] un registre injoignable est passé sous silence.
"$RC¦        if d.raison:¦        if False:¦[C1] registre injoignable : dit, rien relancé"
# [C1] un amendement compte comme un rapport nouveau.
"$SEC¦        lignes = [l for l in self._lignes(depots) if l[\"form\"] in formes]¦        lignes = [l for l in self._lignes(depots) if l[\"form\"].split(\"/\")[0] in formes]¦[C1] un amendement n'est pas un rapport nouveau"
# [C2] le même dépôt est relancé à chaque passage.
"$RC¦        a_relancer = [t for t in travaux if t.get(\"courrier\") != marque]¦        a_relancer = list(travaux)¦[C2] relancé une fois sans se ranger : dit, jamais relancé en boucle"
# [C2] une relance vide remplace la réponse qui portait les pièces.
"$RC¦        if not (r.get(\"courrier\") and not r.get(\"documents\") and cle in dernieres):¦        if True:¦[C2] une relance qui ne rend rien ne retire pas les pièces que l'on avait"
# [C3] le courrier est relevé même en pause de dépense.
"$ET¦    courrier_permis = not (etat_0.arret is not None and etat_0.arret.motif == CD.ARRET_PAUSE_DEPENSE)¦    courrier_permis = True¦[C3] le passage relève le courrier hors pause de dépense (dossier terminé compris)"
# [C3] le courrier n'est plus relevé sur un dossier terminé.
"$ET¦    courrier_permis = not (etat_0.arret is not None and etat_0.arret.motif == CD.ARRET_PAUSE_DEPENSE)¦    courrier_permis = not suspendu¦[C3] le passage relève le courrier hors pause de dépense (dossier terminé compris)"
# [C3] terminé, la tâche de fond collecte tout.
"$ET¦                                                             seulement_courrier=suspendu)¦                                                             seulement_courrier=False)¦[C3] le passage relève le courrier hors pause de dépense (dossier terminé compris)"
# [C3] terminé, un travail hors courrier est collecté.
"$RC¦        if t[\"statut\"] != LANCEE or (seulement_courrier and not t.get(\"courrier\")):¦        if t[\"statut\"] != LANCEE:¦[C3] dossier terminé : un travail hors courrier n'est pas collecté"
# [C3] terminé, le courrier passe par le web (payant).
"$RC¦        outils = _SeulementLesRegistres(outils)¦        pass¦[C3] dossier terminé : le courrier est collecté, par les seuls registres (rien de payant)"
# [C4] la réponse ne porte plus le dépôt qui l'a fait relancer.
"$RC¦        rangee[\"courrier\"] = courrier¦        pass¦[C4] le courrier n'apporte que le nouveau rapport et les données mises à jour, marqués du dépôt"
# [C4] la tâche de fond perd la marque du travail.
"$RC¦                                  courrier=str(t.get(\"courrier\") or \"\"))¦                                  courrier=\"\")¦[C4] le courrier n'apporte que le nouveau rapport et les données mises à jour, marqués du dépôt"
# [C5] les comptes établis ne portent pas leurs pièces.
"$M4D¦                                        correction=correction), entrees=await entrees(recueil_depot, emetteur))¦                                        correction=correction), entrees=())¦[C5] les comptes établis depuis le recueil portent les pièces lues"
# [C5] des pièces nouvelles ne font pas rétablir les comptes.
"$M4¦    return recueil_depot is not None and await dossier.entrees(recueil_depot, emetteur) != e.comptes.entrees¦    return False¦[C5] des pièces nouvelles (le courrier) : les comptes se rétablissent"
# [C5] les comptes se refont à chaque passage.
"$M4¦    return recueil_depot is not None and await dossier.entrees(recueil_depot, emetteur) != e.comptes.entrees¦    return recueil_depot is not None¦[C5] mêmes pièces : les comptes ne se refont pas"
# [C6] un document du courrier entre dans la clé de relevé.
"$CD¦    documents = sorted(f\"{e}:{l}\" for e, l in await K.lectures_lues(connaissance, emetteur) if e not in courrier)¦    documents = sorted(f\"{e}:{l}\" for e, l in await K.lectures_lues(connaissance, emetteur))¦[C6] un document du courrier ne change pas la clé de relevé de la carte"
# [C6] au dossier, les documents du courrier ne sont plus écartés de la clé.
"$CD¦                    else frozenset(await R.documents_du_courrier(recueil_depot, emetteur)))¦                    else frozenset())¦[C6] au dossier : un document du courrier lu, la carte n'est pas relevée de nouveau"
# [C7] tous les documents du courrier sont nommés, même arrivés avant la carte.
"$CD¦                   if m[\"collecte_le\"] >= depuis[:10]),   # le même jour : nommé (dire de trop plutôt que taire)¦                   if True),¦[C7] arrivés avant la carte : rien à nommer"
# [C7] l'écran ne rend plus les documents non lus.
"$RG¦        \"non_lus\": [] if c is None else await _non_lus(recueil_depot, emetteur, c.le),¦¦[C7] l'écran de la carte rend \`non_lus\`"
# [C7] l'écran ne les montre plus.
"FRONT:components/v2/CarteEmetteur.js¦            <NonLus nonLus={vue.non_lus} />¦¦[C7] l'écran de la carte les montre"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
