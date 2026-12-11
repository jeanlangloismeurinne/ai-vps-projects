#!/usr/bin/env bash
# TEST NÉGATIF de `check_comptes_dossier.py` — M4 lot 4, les demandes au fil du dossier (C8,
# `roadmap/archive/V3-M4-comptes-segments.md`) : au moins une mutation par garde, chacune exigeant exit≠0 + FAIL
# sur l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`). Les gardes déléguées se mutent chez leur
# détenteur : le suivi des demandes chez la collecte, la reprise d'un parcours allongé et le journal d'une
# demande lancée en route chez le chef de dossier, l'établissement des comptes au passage chez `etude`.
#   bash checks/negatif_comptes_dossier.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_comptes_dossier.py"
C="app/modules/comptes/coeur.py"
DS="app/modules/comptes/dossier.py"
J="app/modules/comptes/referentiel.json"
RC="app/modules/recueil/coeur.py"
A="app/modules/chef_de_dossier/automate.py"
TE="app/modules/etude/coeur.py"

mutations=(
# [F] les rapports détaillés demandés depuis le plus ancien bilan manquant au lieu de la clôture.
"$C¦                ajouter(regle, cloture, m.libelle + (f\" ({', '.join(apres)})\" if apres else \"\"))¦                ajouter(regle, min(m.periodes or (cloture,)), m.libelle)¦[F] sans rapport détaillé : les comptes intermédiaires et les rapports détaillés depuis la clôture, rien d'avant"
# [F] on remonte aux rapports annuels alors qu'un bilan d'après la clôture manque encore.
"$C¦            elif regle[\"quand\"] == QUAND_MANQUE_AVANT_LA_CLOTURE and avant and not apres:¦            elif regle[\"quand\"] == QUAND_MANQUE_AVANT_LA_CLOTURE and avant:¦[F] tant qu'un bilan d'après la clôture manque, on ne remonte pas aux rapports antérieurs"
# … le même défaut, vu sur NVDA réel.
"$C¦            elif regle[\"quand\"] == QUAND_MANQUE_AVANT_LA_CLOTURE and avant and not apres:¦            elif regle[\"quand\"] == QUAND_MANQUE_AVANT_LA_CLOTURE and avant:¦[N] NVDA réel avec son rapport annuel"
# [F] la remontée part du plus récent bilan manquant (les plus anciens ne seraient jamais couverts).
"$C¦                ajouter(regle, min(avant), f\"{m.libelle} ({', '.join(avant)})\")¦                ajouter(regle, max(avant), f\"{m.libelle} ({', '.join(avant)})\")¦[F] les bilans depuis la clôture lus : seuls les rapports annuels, depuis le plus ancien bilan manquant"
# [F] deux manques d'une même règle : la seconde demande écrase la première (motifs perdus).
"$C¦        if cle in rendues:¦        if False:¦[F] une (genre, date) demandée une fois, ses motifs réunis et datés"
# [F] les règles figées dans le code (les trois premières seulement).
"$C¦    for regle in tuple(section[\"regles\"]):¦    for regle in tuple(section[\"regles\"])[:3]:¦[F] une règle ajoutée au référentiel est appliquée sans code"
# [F] une règle mal formée n'est plus refusée.
"$C¦            raise ReferentielInvalide(f\"règle de demande au fil du dossier mal formée : {regle}\")¦            pass¦[F] une règle mal formée est refusée (condition inconnue)"
# [F] sans exercice, plus de clôture : la société récemment introduite ne demande rien.
"$C¦    return min(inter) if inter else \"\"¦    return \"\"¦[F] une société sans exercice : on compte depuis son dernier bilan"
# [F] le manque des titres perd ses dates.
"$C¦                              lib[\"titres_non_lus\"][\"genre\"] or \"\", periodes=tuple(non_lus)))¦                              lib[\"titres_non_lus\"][\"genre\"] or \"\"))¦[F] le manque des titres porte ses dates"
# [N] la clôture prise au plus ancien exercice.
"$C¦        return max(exercices)¦        return min(exercices)¦[N] NVDA réel : comptes intermédiaires et rapports détaillés depuis la clôture du 25/01/2026"
"$C¦        return max(exercices)¦        return min(exercices)¦[N] RVMD réel : les mêmes demandes, depuis sa propre clôture"
# [P] le suivi ne met plus les demandes dans l'envoi (chez la collecte, détenteur du suivi).
"$RC¦    envoi.a_lancer.extend(x for x in lancees if x not in envoi.a_lancer)¦    pass¦[P] le pas lance ses demandes (rangées avec l'état) et reste en cours"
# [P] le journal ne dit plus depuis quand.
"$DS¦    return f\"« {d.genre} » depuis le {d.depuis}\" if d.depuis else f\"« {d.genre} »\"¦    return f\"« {d.genre} »\"¦[P] ce qui est demandé, depuis quand et pourquoi est au journal du dossier"
# [P] une demande en route est relancée à chaque passage.
"$RC¦        if t is None or (t[\"statut\"] == ECHOUEE and relancer_echouees):¦        if t is None or t[\"statut\"] == LANCEE or (t[\"statut\"] == ECHOUEE and relancer_echouees):¦[P] une demande en route : suivie sans relance ni ligne de journal"
# [P] une demande lancée en route n'est plus signalée comme nouvelle (chez le pas)…
"$DS¦            return Resultat(EN_COURS, depense=s.depense, nouveau=suivi,¦            return Resultat(EN_COURS, depense=s.depense, nouveau=False,¦[P] une demande de plus en route : lancée et journalisée, le pas reste en cours"
# … ni journalisée par le chef de dossier (détenteur du journal).
"$A¦        if suivi and deja_en_cours and rendu.depense.total_usd == 0 and not rendu.nouveau:¦        if suivi and deja_en_cours and rendu.depense.total_usd == 0:¦[P] une demande de plus en route : lancée et journalisée, le pas reste en cours"
# [P] des comptes complets portent quand même une réserve.
"$DS¦        if restes or c.etat != RECONSTITUES:¦        if True:¦[P] rien ne manque : « fait », sans réserve"
# [P] une demande sans réponse est oubliée dans la réserve.
"$RC¦        elif t.get(\"indisponible\"):¦        elif False:¦[P] une demande à laquelle rien n'a répondu n'est pas relancée ; la réserve nomme ce qui manque"
# [P] une demande en échec n'est plus relancée quand le chef relance le pas.
"$RC¦        if t is None or (t[\"statut\"] == ECHOUEE and relancer_echouees):¦        if t is None:¦[P] une collecte en échec en route : le pas échoue (motif nommé), le chef le relance une fois et il relance ses demandes"
# [P] le suivi relance aussi les échecs : on ne s'arrête jamais.
"$DS¦               executer=lambda ctx: avancer(True, False), suivre=lambda ctx: avancer(False, True))¦               executer=lambda ctx: avancer(True, False), suivre=lambda ctx: avancer(True, True))¦[P] deuxième échec : arrêt qui nomme les comptes et la cause, pas de troisième essai"
# [P] une panne d'établissement des comptes n'est plus nommée.
"$DS¦        if vue.erreur:¦        if False:¦[P] des comptes qui n'ont pas pu être établis : un arrêt nommé, jamais un silence"
# [P] des comptes non établis passent pour faits.
"$DS¦            return Resultat(EN_COURS, motif=\"comptes à établir au passage suivant\")¦            return Resultat(FAIT)¦[P] comptes non établis à ce passage : le pas attend le suivant"
# [P] un dossier terminé ne reprend plus quand le parcours s'allonge (chez le chef de dossier).
"$A¦            and any(p.nom not in etat.faits for p in parcours)):¦            and False):¦[P] le parcours s'allonge : le dossier terminé reprend pour le seul pas nouveau, ce qui est fait reste fait"
# [P] … ou une pause de dépense se lève toute seule.
"$A¦    if (etat.arret is not None and etat.arret.motif == ARRET_PARCOURS_TERMINE¦    if (etat.arret is not None and etat.arret.motif in (ARRET_PARCOURS_TERMINE, ARRET_PAUSE_DEPENSE)¦[P] un dossier en pause de dépense ne reprend pas parce que le parcours s'allonge"
# [B] le passage n'établit plus les comptes (chez le déclencheur).
"$TE¦            vue_comptes = await COMPTES.vue_comptes(monde.recueil, dossier, correction=correction)¦            pass¦[B] le dossier va au bout seul, comptes compris"
"$TE¦        if (referentiel()[\"pas\"][\"comptes\"] not in (await _peek(monde, dossier)).faits¦        if (referentiel()[\"pas\"][\"comptes\"] in (await _peek(monde, dossier)).faits¦[B] le besoin initial, puis la première vague depuis la clôture, puis la remontée aux rapports annuels"
# [B] les rapports annuels collectés ne sont plus lus : la remontée ne sert à rien.
"$J¦    \"rapports_detailles\": [\"donnees_detaillees_du_rapport\", \"donnees_detaillees_des_rapports_annuels\"],¦    \"rapports_detailles\": [\"donnees_detaillees_du_rapport\"],¦[B] après la remontée, aucun bilan ne reste sans données détaillées"
# [B] le journal ne dit plus ce qui a été demandé (option C).
"$DS¦                            motif=\"demandé au fil du dossier : \" + \" ; \".join(¦                            motif=\"collecte en cours : \" + \" ; \".join(¦[B] option C : ce que les comptes ont demandé, depuis quand et à quelle date se lit aux passages notés"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
