#!/usr/bin/env bash
# TEST NÉGATIF de `check_filtres.py` — au moins une mutation par garde du module des filtres (M5, lot 1 :
# `roadmap/V3/M5-filtres.md` §3, F1-F6), chacune exigeant exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint
# (harnais `_negatif.sh`).
#   bash checks/negatif_filtres.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_filtres.py"
C="app/modules/filtres/coeur.py"
K="app/modules/filtres/contrat.py"
J="app/modules/filtres/referentiel.json"

mutations=(
# [T0] le cœur ouvre lui-même une connexion.
"$C¦import json¦import json\nimport urllib.request¦[T0] ni réseau, ni base, ni modèle : coeur.py"
# [T0] le cœur lit l'intérieur de M4.
"$C¦from . import contrat as F¦from . import contrat as F\nfrom app.modules.comptes import coeur as _m4¦[T0] il ne lit M4 que par son contrat : coeur.py"
# [F1] une ligne des comptes écrite dans le cœur.
"$C¦_GRAVITE = {¦_LIGNE = \"tresorerie\"\n_GRAVITE = {¦[F1] aucune ligne des comptes dans le code : coeur.py"
# [F1] un seuil écrit dans le cœur.
"$C¦        if mois < float(a[\"alerte_sous_mois\"]):¦        if mois < 12 or mois < 18:¦[F1] aucun seuil dans le code : coeur.py"
# [F1] le seuil « à surveiller » ne vient plus du référentiel.
"$C¦        elif mois < float(a[\"a_surveiller_sous_mois\"]):¦        elif mois < float(referentiel()[\"autonomie\"][\"a_surveiller_sous_mois\"]):¦[F1] le seuil « à surveiller » vient des paramètres du fonds"
# [F1] la version des paramètres sort de l'empreinte.
"$K¦    return (filtres.version_contrat, filtres.version_referentiel, filtres.comptes_version_contrat,¦    return (filtres.version_contrat, filtres.comptes_version_contrat,¦[F1] changer les paramètres du fonds change l'empreinte"
# [F1] des seuils inversés passent.
"$C¦    if not 0 < float(a[\"alerte_sous_mois\"]) < float(a[\"a_surveiller_sous_mois\"]):¦    if not 0 < float(a[\"alerte_sous_mois\"]):¦[F1] paramètres incohérents refusés : seuils inversés"
# [F1] les paramètres ne sont plus validés du tout.
"$C¦    _valider(ref)¦    pass¦[F1] paramètres incohérents refusés : filtre inconnu"
# [F2] l'alerte disparaît (tout passe en « à surveiller »).
"$C¦        if mois < float(a[\"alerte_sous_mois\"]):¦        if False:¦[F2] fictif : sous 12 mois"
# [F2] la hausse de la consommation n'est plus lue.
"$C¦                if hausse > float(a[\"hausse_de_la_consommation\"]):¦                if False:¦[F2] RVMD réel : 30 mois sur le constaté"
# [F2] la bascule génération → consommation se tait.
"$C¦            if constatee > 0 >= conso_avant:¦            if False:¦[F2] fictif : bascule"
# [F2] la comparaison prend n'importe quelle période antérieure.
"$C¦    avant = [p for p in annuelles[1:] if bas <= _mois_entre(p.fin, recente.fin) <= haut]¦    avant = list(annuelles[1:])¦[F2] fictif : une période à deux ans n'est pas comparée"
# [F2] la fenêtre de comparaison revient à 9 mois : RVMD ne compare plus ses douze mois à son exercice.
"$J¦\"periode_un_an_avant_mois\": [6, 15]¦\"periode_un_an_avant_mois\": [9, 15]¦[F2] RVMD réel : 30 mois sur le constaté"
# [F2] la prévision de la direction l'emporte toujours (même plus faible : optimiste).
"$C¦        if prevision.valeur > constatee:¦        if True:¦[F2] fictif : une prévision plus faible ne l'emporte pas"
# [F2] la prévision n'est plus lue (le constaté seul, #105 perdu).
"$C¦        if prevision.valeur > constatee:¦        if False:¦[F2] fictif : la prévision la plus prudente l'emporte"
# [F2] la réserve d'une autonomie minorée se tait.
"$C¦    reserve = (f\" (minorée : {¦    reserve = \"\" and (f\" (minorée : {¦[F2] fictif : placements non relevés"
# [F2] une trésorerie non relevée donne un chiffre.
"$C¦    if set(manquantes) & set(L[\"liquidites_indispensables\"]):¦    if False:¦[F2] fictif : trésorerie non relevée"
# [F2] une banque reçoit une autonomie non examinée au lieu de « sans objet ».
"$C¦        return F.Filtre(\"autonomie\", lib, F.SANS_OBJET, raison=(¦        return F.Filtre(\"autonomie\", lib, F.NON_EXAMINE, raison=(¦[F2] fictif : banque — sans objet"
# [F2] une société qui génère du cash reçoit un nombre de mois négatif.
"$C¦    if retenue <= 0:¦    if False:¦[F2] fictif : génère"
# [F3] le flux calculé ne renvoie plus à ses composantes.
"$C¦    return out¦    return []¦[F3] RVMD réel : le flux calculé renvoie à ses deux composantes"
# [F3] une case perd son origine.
"$C¦                   origines=tuple(dict(o) for o in case.origines))¦                   origines=())¦[F3] RVMD réel : la trésorerie au 30/09/2026, avec son document"
# [F4] les échéances de l'année ne sont plus confrontées aux liquidités.
"$C¦    if a_un_an > liq:¦    if False:¦[F4] fictif : échéances au-delà des liquidités"
# [F4] la dette nette est recalculée sur la trésorerie seule quand un placement manque (#104).
"$C¦    nette = None if m3 else brute - liq¦    nette = brute - liq¦[F4] fictif : dette nette non établie"
# [F4] le seuil en années de flux n'est plus lu.
"$C¦            if annees > seuil:¦            if False:¦[F4] fictif : au-delà de 3 ans de flux"
# [F4] le financement contre redevances ne compte plus (référentiel).
"$J¦\"dette_au_dela\": [\"dette_financiere_non_courante\", \"autres_financements_portant_interet\"],¦\"dette_au_dela\": [\"dette_financiere_non_courante\"],¦[F4] RVMD réel : dette brute 1 060 M\$"
# [F4] les obligations locatives sont comptées dans la dette.
"$C¦    brute = a_un_an + au_dela¦    brute = a_un_an + au_dela + locatif¦[F4] fictif : autres financements comptés"
# [F5] un filtre non lu passe pour « rien à signaler ».
"$C¦        \"clauses\": F.Filtre(\"clauses\", lib[\"clauses\"], F.NON_EXAMINE, raison=_LECTURE_NON_FAITE),¦        \"clauses\": F.Filtre(\"clauses\", lib[\"clauses\"], F.RIEN_A_SIGNALER),¦[F5] fictif : clauses non lu"
# [F5] idem pour « qui décide ».
"$C¦        \"qui_decide\": F.Filtre(\"qui_decide\", lib[\"qui_decide\"], F.NON_EXAMINE, raison=_LECTURE_NON_FAITE),¦        \"qui_decide\": F.Filtre(\"qui_decide\", lib[\"qui_decide\"], F.RIEN_A_SIGNALER),¦[F5] fictif : qui_decide non lu"
# [F6] une famille sans grille n'est plus hors compétence.
"$C¦    if not fam.a_un_gabarit:¦    if False:¦[F6] JPM réel : banque"
# [F6] les exclusions du fonds ne sont plus lues.
"$C¦    if specialite and specialite in exclues:¦    if False:¦[F1] les exclusions viennent des paramètres du fonds"
# [F6] toute spécialité déclarée passe pour exclue.
"$C¦    if specialite and specialite in exclues:¦    if specialite:¦[F6] fictif : une spécialité non exclue n'est pas signalée"
)
HOTE_SI_SANS_CONTENEUR=0
source "$(dirname "$0")/_negatif.sh"
run_mutations
