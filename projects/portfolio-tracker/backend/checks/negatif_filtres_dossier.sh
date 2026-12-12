#!/usr/bin/env bash
# TEST NÉGATIF de `check_filtres_dossier.py` — les filtres dans le dossier (M5, lot 3 : demandes au fil du
# dossier, lecture faite une fois et déclarée une fois, versions, geste du gérant ; `roadmap/archive/V3-M5-filtres.md`
# F7, F9, F11). Chaque mutation exige exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`).
#   bash checks/negatif_filtres_dossier.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_filtres_dossier.py"
D="app/modules/filtres/dossier.py"
RG="app/modules/filtres/rangement.py"
K="app/modules/filtres/contrat.py"
SE="app/modules/filtres/serialisation.py"
ET="app/modules/etude/coeur.py"
RC="app/modules/recueil/contrat.py"
DI="app/modules/recueil/adaptateurs/deepinfra.py"

mutations=(
# [D] les annonces sont demandées depuis une date fixe, pas depuis la clôture de M4.
"$D¦depuis=cloture if x[\"depuis\"] else \"\",¦depuis=\"2020-01-01\" if x[\"depuis\"] else \"\",¦[D] les annonces importantes depuis la clôture de M4"
# [D] sans clôture, une demande « depuis » part quand même (sans date).
"$D¦            continue          # sans clôture connue¦            pass          # sans clôture connue¦[D] sans clôture connue"
# [D] un genre inconnu de la collecte n'est plus refusé nommément.
"$D¦        if g is None:¦        if False:¦[D] demande mal formée refusée (genre inconnu de la collecte)"
# [D] l'étendue du genre n'est plus confrontée à « depuis ».
"$D¦        if (g[\"etendue\"] == \"depuis\") != (x[\"depuis\"] == DEPUIS_LA_CLOTURE):¦        if False:¦[D] un genre « dernier » demandé depuis une date"
# [S] la relecture rend le JSON brut au lieu de l'objet.
"$SE¦    return _relire(type_, valeur)¦    return valeur¦[S] NVDA réel"
# [V] les mêmes filtres refaits ajoutent une version à chaque passage.
"$RG¦    if entetes and entetes[-1][\"empreinte\"] == empreinte:¦    if False:¦[V] les mêmes filtres refaits n'ajoutent pas de version"
# [V] un retour à des filtres déjà vus n'est pas classé (A → B → A : la dernière ne fait plus foi).
"$RG¦    if entetes and entetes[-1][\"empreinte\"] == empreinte:¦    if any(e[\"empreinte\"] == empreinte for e in entetes):¦[V] A → B → A"
# [V] le geste ne garde pas la version qu'il a vue.
"$RG¦                version=v.empreinte)¦                version=\"\")¦[V] le geste reste lisible avec la version qu'il a vue"
# [G] un geste signé du système passe.
"$RG¦    if not auteur.strip() or auteur.strip() == F.AUTEUR_SYSTEME:¦    if not auteur.strip():¦[G] geste inconnu, signé du système"
# [G] le déclencheur ignore votre « arrêter ».
"$ET¦    if monde.filtres is not None and await FILTRES.arrete(monde.filtres, dossier) is not None:¦    if False:¦[G] « arrêter »"
# [G] n'importe quel geste arrête (« continuer » aussi).
"$K¦    return g if g is not None and g.geste == GESTE_ARRETER else None¦    return g¦[G] « continuer »"
# [B] la lecture part avant l'arrivée des pièces demandées.
"$D¦        elif a_lire and not reglees:¦        elif False:¦[B] la lecture se fait une fois les pièces demandées arrivées"
# [B] la lecture se refait à chaque passage.
"$D¦        a_lire = courante is None or (bool(courante.en_echec()) and echecs < ECHECS_AVANT_ARRET)¦        a_lire = True¦[P] les mêmes documents lus : la lecture ne se refait pas"
# [B] les déclarations ne sont pas rangées avec l'état : la dépense est redéclarée à chaque passage.
"$ET¦            await FILTRES.ranger_envoi(depot_filtres, envoi_filtres)¦            pass¦[B] la dépense de lecture est déclarée au chef de dossier une fois"
# [B] le pas ne demande plus ses pièces au fil du dossier.
"$D¦            s = R.suivre_demandes(_demandes_collecte(emetteur, vue.demandes), vue_recueil, envoi,¦            s = R.suivre_demandes(_demandes_collecte(emetteur, ()), vue_recueil, envoi,¦[B] les filtres demandent la convocation"
# [B] F7 : un filtre signalé arrête le dossier (attend un acte de votre part).
"$D¦        bilan, restes = _bilan(vue.version.filtres)¦        if vue.version.filtres.signales():\n            return Resultat(ACTE_HUMAIN, depense=depense, acte=\"décider\")\n        bilan, restes = _bilan(vue.version.filtres)¦[B] le dossier va au bout"
# [M] sans modèle, une lecture « en échec » est rangée comme si elle avait eu lieu.
"$D¦            if isinstance(lecteur, _SansModele) and lecteur.appele:¦            if False:¦[M] sans modèle : la lecture attend"
# [M] la panne « aucun modèle » n'est pas dite dans le passage.
"$ET¦        elif vue_filtres.sans_modele:¦        elif False:¦[M] la panne est dite dans le passage"
# [E] une lecture en échec n'est jamais refaite.
"$D¦        a_lire = courante is None or (bool(courante.en_echec()) and echecs < ECHECS_AVANT_ARRET)¦        a_lire = courante is None¦[E] le modèle en échec : relu une fois"
# [E] une lecture en échec est refaite sans fin, même à l'arrêt.
"$D¦        a_lire = courante is None or (bool(courante.en_echec()) and echecs < ECHECS_AVANT_ARRET)¦        a_lire = courante is None or bool(courante.en_echec())¦[E] à l'arrêt, les passages ne relisent rien"
# [E] le pas rejoué dans le même passage rend deux échecs sur une seule lecture.
"$D¦            if envoi_filtres.echec_signale:¦            if False:¦[E] le modèle en échec : relu une fois"
# [E] le pas rejoué dans le même passage redéclare la même dépense.
"$D¦        nouvelles = [(r, d) for r, d in vue.a_declarer if r not in envoi_filtres.declarees]¦        nouvelles = list(vue.a_declarer)¦[E] chaque essai échoué est compté et déclaré"
# [P] la lecture se fait même quand elle n'est pas permise.
"$D¦        if a_lire and not lecture_permise:¦        if False:¦[P] lecture non permise"
# [R] la fabrique du modèle réel perd la clef qu'on lui donne.
"$RC¦    return ModeleDeepInfra(outils.transport, clef_modele)¦    return ModeleDeepInfra(outils.transport, \"\")¦[R] le modèle réel lit pour les filtres"
# [R] l'appel n'exige plus un objet JSON.
"$DI¦                 \"response_format\": {\"type\": \"json_object\"},¦                 # format de réponse retiré¦[R] l'appel porte le modèle"
# [R] le coût déclaré par le fournisseur est ignoré.
"$DI¦    if isinstance(declare, (int, float)) and not isinstance(declare, bool) and declare >= 0:¦    if False:¦[R] la dépense est celle que le fournisseur déclare"
# [L] l'interrupteur n'est plus lu : un dossier terminé n'est jamais relu (le défaut du 2026-12-11).
"$ET¦                                               or bool(referentiel()[\"relire_dossier_termine\"])),¦                                               or False),¦[L] interrupteur allumé"
# [L] l'interrupteur est ignoré : le dossier terminé est relu même coupé.
"$ET¦                                               or bool(referentiel()[\"relire_dossier_termine\"])),¦                                               or True),¦[L] interrupteur coupé"
# [L] la relecture ne rouvre pas le pas : sa dépense n'est jamais déclarée au chef.
"$ET¦            if vue_filtres is not None and vue_filtres.a_declarer and referentiel()[\"pas\"][\"filtres\"] in avant.faits:¦            if False:¦[L] la dépense de la relecture"
)
HOTE_SI_SANS_CONTENEUR=0
source "$(dirname "$0")/_negatif.sh"
run_mutations
