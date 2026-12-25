#!/usr/bin/env bash
# TEST NÉGATIF de `check_courrier.py` — le relevé du courrier (M4 rouvert, lot C : `roadmap/V3/M4-reouverture-refaits.md`,
# C1-C7), au moins une mutation par garde, chacune exigeant exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint
# (harnais `_negatif.sh`). Lot C bis (L1-L6) : « relever la carte avec ces documents ».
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
"app/modules/recueil/coeur.py¦ and x[\"depose_le\"] < depot[\"depose_le\"])¦)¦[C9] le rapport d'avant"
"app/modules/recueil/coeur.py¦for x in t.trouves if x.contenu is not None], \"panne\": \"\"}¦for x in t.trouves[:1] if x.contenu is not None], \"panne\": \"\"}¦[C9] un dépôt s'ouvre"
"app/modules/recueil/coeur.py¦\"panne\": f\"{t.raison} : {t.detail}\" if t is not None else¦\"panne\": \"\" if t is not None else¦[C9] un dépôt qui ne"
"app/modules/recueil/adaptateurs/site.py¦                a = a.split(\"#\", 1)[0]¦                a = a[:]¦[C9] sans registre"
"app/modules/recueil/adaptateurs/site.py¦                if any(m in (texte + \" \" + a).casefold() for m in mots):¦                if True:¦[C9] sans registre"
"app/modules/recueil/coeur.py¦\"panne\": lu[1], \"publications\": lu[0]}¦\"panne\": \"\", \"publications\": lu[0]}¦[C9] une page en panne"
"app/modules/connaissance/contrat.py¦else ((), f\"{t.raison} {t.detail}\".strip() or t.statut)¦else ((), \"\")¦[C9] une publication se lit"
"$SEC¦if l[\"filingDate\"] >= depuis and l¦if l¦[C8] les dépôts depuis la date"
"$SEC¦ and l[\"form\"].removesuffix(ref[\"suffixe_amendement\"]) in genre], \"\"¦ and l[\"form\"] in genre], \"\"¦[C8] les dépôts depuis la date"
"$SEC¦            return [], ou¦            return [], \"\"¦[C8] un registre injoignable"
"$SEC¦dossier=l[\"accessionNumber\"].replace(\"-\", \"\")¦dossier=l[\"accessionNumber\"]¦[C8] chacun avec son adresse"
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
"$CD¦                    else frozenset(await R.documents_du_courrier(recueil_depot, emetteur))¦                    else frozenset()¦[C6] au dossier : un document du courrier lu, la carte n'est pas relevée de nouveau"
# [C7] tous les documents du courrier sont nommés, même arrivés avant la carte.
"$CD¦                   if m[\"collecte_le\"] >= depuis[:10]   # le même jour : nommé (dire de trop plutôt que taire)¦                   if True¦[C7] arrivés avant la carte : rien à nommer"
# [C7] l'écran ne rend plus les documents non lus.
"$RG¦        \"non_lus\": [] if c is None else await _non_lus(depot, recueil_depot, emetteur, c.le),¦¦[C7] l'écran de la carte rend \`non_lus\`"
# [C7] l'écran ne les montre plus.
"FRONT:components/v2/CarteEmetteur.js¦            <NonLus nonLus={vue.non_lus} releves={vue.releves} emetteur={emetteur} carte={c.empreinte} onFait={charger} />¦¦[C7] l'écran de la carte les montre"
# [L1] une carte refaite n'arrête plus la demande.
"$RG¦        raise C.ReleveRefuse(\"la carte a été refaite depuis celle que vous avez vue : relisez la carte en vigueur\")¦        pass¦[L1] carte refaite depuis celle vue : refusée, rien rangé"
# [L1] une demande sans document est rangée.
"$RG¦for d in await _non_lus(depot, recueil_depot, emetteur, en_vigueur.le)})¦for d in await _non_lus(depot, recueil_depot, emetteur, en_vigueur.le)}) or [\"doc-fantome\"]¦[L1] aucun document du courrier : demande refusée"
# [L1] des documents déjà demandés le sont de nouveau.
"$RG¦                                   documents_demandes_a_lire(await depot.releves(emetteur)))¦                                   frozenset())¦[L1] les mêmes documents déjà demandés : refusée"
# [L2] votre demande ne permet plus le relevé d'une carte validée.
"$CD¦            releve_permis = True¦            pass¦[L2] votre demande : la carte relevée une fois avec le courrier, même relevé ordinaire non permis"
# [L2] les documents demandés restent hors de la clé.
"$CD¦                    - documents_demandes_a_lire(releves))¦                    )¦[L2] votre demande : la carte relevée une fois avec le courrier, même relevé ordinaire non permis"
# [L3] une demande servie relève encore la carte quand sa clé change pour une autre cause.
"$CD¦                and any(int(x[\"rang_carte\"]) == rangees[-1].rang for x in releves)):¦                and releves):¦[L3] la demande servie ne relève plus la carte validée quand sa clé change pour une autre cause"
# [L4] la demande est servie en pause de dépense.
"$CD¦        if (recherches_permises and courante is None and rangees¦        if (courante is None and rangees¦[L4] en pause : rien relevé, la demande attend"
# [L5] une demande fait entrer tout le courrier dans la clé, même arrivé après elle.
"$CD¦        courrier = (frozenset() if recueil_depot is None¦        courrier = (frozenset() if recueil_depot is None or releves¦[L5] un courrier arrivé après la demande reste hors de la clé : pas de relevé"
# [L6] l'écran ne dit plus le sort de vos demandes.
"$RG¦        \"releves\": await releves_a_l_ecran(depot, emetteur),¦        \"releves\": [],¦[L6] l'écran dit la carte relevée après votre demande"
# [L6] la route du bouton disparaît.
"app/api/carte_v2.py¦@router.post(\"/v2/emetteurs/{emetteur}/carte/releve\")¦@router.post(\"/v2/emetteurs/{emetteur}/carte/releve-x\")¦[L6] la route du bouton existe et dit ses refus"
# [L6] l'écran ne porte plus le bouton.
"FRONT:components/v2/CarteEmetteur.js¦      const r = await fetch(\`\${API}/v2/emetteurs/\${encodeURIComponent(emetteur)}/carte/releve\`, {¦¦[L6] l'écran de la carte porte le bouton et le sort de vos demandes"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
