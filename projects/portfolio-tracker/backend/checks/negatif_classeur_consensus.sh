#!/usr/bin/env bash
# TEST NÉGATIF de `check_classeur_consensus.py` — le consensus des analystes dans le classeur (M7 lot 7,
# `roadmap/V3/M7-modele-entreprise.md` §8), au moins une mutation par garde, chacune exigeant exit≠0 + FAIL sur
# l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`).
#   bash checks/negatif_classeur_consensus.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_classeur_consensus.py"
CO="app/modules/classeur/coeur.py"
RF="app/modules/classeur/referentiel.json"
DO="app/modules/classeur/dossier.py"
ET="app/modules/etude/coeur.py"

mutations=(
# [K1] la moyenne lue dans le mauvais champ.
"$RF¦\"central\": \"revenueAvg\"¦\"central\": \"revenueHigh\"¦[K1] NVDA année 1 (clôture 2027-01-25) : 406,9 / 423,6 / 433,3 Md$"
# [K1] le nombre d'analystes perdu.
"$CO¦                 \"exercice_clos_le\": fin.isoformat(), \"analystes\": n, \"mention\": consensus.mention}¦                 \"exercice_clos_le\": fin.isoformat(), \"mention\": consensus.mention}¦[K1] la pièce : document, adresse, 43 analystes, jour du relevé, exercice"
# [K1] la formule ne dit plus le jour du relevé.
"$CO¦f\"prévision la plus basse, haut = la plus haute ; relevé le {consensus.collecte_le}\"¦f\"prévision la plus basse, haut = la plus haute\"¦[K1] la formule dit le nombre d'analystes, la fourchette et le jour"
# [K1] le consensus n'est plus lu (le repère reste vide).
"$CO¦    cases += cases_du_consensus(cle_r, proj[:int(ref[\"reperes\"][\"annees_du_consensus\"])], consensus, ref)¦    cases += cases_du_consensus(cle_r, proj[:int(ref[\"reperes\"][\"annees_du_consensus\"])], None, ref)¦[K1] NVDA année 1 (clôture 2027-01-25) : 406,9 / 423,6 / 433,3 Md$"
# [K2] une case vide qui ne dit plus pourquoi.
"$CO¦        return [vide(c, f\"aucun consensus : {pourquoi}\") for c in annees]¦        return [vide(c, \"\") for c in annees]¦[K2] sans consensus : vide, la raison dite"
# [K2] la raison de la collecte n'est plus reprise.
"$CO¦        pourquoi = (consensus.manque if consensus is not None and consensus.manque else \"consensus pas encore collecté\")¦        pourquoi = \"consensus pas encore collecté\"¦[K2] hors de l'offre gratuite : vide, la raison dite"
# [K3] un article est lu comme la réponse de l'agrégateur.
"$CO¦    champs = rp[\"lecture_du_consensus\"].get(consensus.adaptateur)¦    champs = rp[\"lecture_du_consensus\"][\"agregateur\"]¦[K3] un article (adaptateur non lu par le code) : vide, « chiffre à relever »"
# [K4] un exercice voisin pris pour l'année.
"$RF¦\"ecart_de_cloture_jours\": 45¦\"ecart_de_cloture_jours\": 400¦[K4] l'exercice de l'année 1 absent : jamais l'exercice voisin à sa place"
# [K4] l'écart de clôture n'est plus vérifié.
"$CO¦                         if abs((fin - fin_col).days) <= ecart)¦                         )¦[K4] aucun exercice proche : vide, la date de clôture nommée"
# [K4] la date absente n'est plus nommée.
"$CO¦            out.append(vide(col, \"le consensus ne porte pas d'exercice clos vers le \" + col.fin))¦            out.append(vide(col, \"le consensus ne porte pas cet exercice\"))¦[K4] aucun exercice proche : vide, la date de clôture nommée"
# [K5] une fourchette inversée est gardée.
"$CO¦        if all(math.isfinite(v) for v in valeurs) and valeurs[0] <= valeurs[1] <= valeurs[2]:¦        if all(math.isfinite(v) for v in valeurs):¦[K5] fourchette inversée ou moyenne absente : l'entrée est écartée"
# [K5] un document illisible fait tomber le classeur.
"$CO¦        return [vide(c, f\"consensus illisible ({exc})\") for c in annees]¦        raise¦[K5] document illisible : vide, dit"
# [K6] le consensus n'entre plus dans la clé.
"$CO¦               C.VERSION_CONTRAT, empreinte_du_consensus(consensus))¦               C.VERSION_CONTRAT)¦[K6] le document du consensus entre dans la clé (un autre consensus, un autre classeur)"
# [K6] la clé d'avant le lot 7 change pour tous.
"$CO¦    entrees = [version_contrat, version_referentiel, carte_, comptes_, specialite] + ([consensus_] if consensus_ else [])¦    entrees = [version_contrat, version_referentiel, carte_, comptes_, specialite, consensus_]¦[K6] sans consensus : la clé d'avant le lot 7, inchangée"
# [K6] le classeur ne porte plus son consensus.
"$CO¦        specialite=specialite, version_referentiel=str(ref[\"version\"]), consensus=empreinte_du_consensus(consensus))¦        specialite=specialite, version_referentiel=str(ref[\"version\"]))¦[K6] la clé du classeur établi est la clé à venir (le consensus porté par le classeur)"
# [K7] la fourchette d'un tiers n'est plus vérifiée.
"$CO¦                out.append(f\"prévision d'un tiers sans ses trois valeurs ordonnées {c.ligne} {c.variable}\")¦                pass¦[K7] une prévision d'un tiers à la fourchette inversée est refusée"
# [K7] la pièce d'un tiers n'est plus exigée.
"$CO¦                out.append(f\"prévision d'un tiers sans pièce {c.ligne} {c.variable}\")¦                pass¦[K7] une prévision d'un tiers sans pièce est refusée"
# [K8] une source non admise est lue quand même.
"$DO¦    if not d.qualification.admise:¦    if False:¦[K8] source non admise : pas lue, dit"
# [K8] la raison de la collecte perdue.
"$DO¦        return C.ConsensusLu(manque=f\"{i.raison} — {i.detail}\" if i is not None else \"rien rendu\")¦        return C.ConsensusLu(manque=\"rien rendu\")¦[K8] hors de l'offre : la raison de la collecte reprise"
# [K9] rien trouvé passe pour fait.
"$DO¦        if s.indisponibles:¦        if False:¦[K9] rien n'a répondu : indisponible, la raison nommée (réserve, pas un arrêt)"
# [K9] la demande n'est pas lancée (mauvais genre).
"$DO¦GENRE_DU_CONSENSUS = \"consensus_des_analystes\"¦GENRE_DU_CONSENSUS = \"page_web\"¦[K9] exécuté : le consensus demandé à la collecte"
# [K9] le pas du parcours ne demande plus le consensus.
"$ET¦        CLASSEUR.pas_consensus(noms[\"consensus\"], dossier, vue_recueil, envoi, apres=(noms[\"collecte\"],)),¦¦[K9] au parcours : le pas du consensus après la collecte"
# [K8] le passage ne donne plus le consensus au classeur.
"$ET¦            \"consensus\": await CLASSEUR.consensus_du_recueil(monde.recueil, dossier),¦¦[K8] au passage : le consensus de la collecte donné au classeur"
# [K6] la raison du manque n'entre plus dans la clé.
"$CO¦    return \"\" if not raison or raison == \"pas encore collecté\" else f\"manque:{raison}\"¦    return \"\"¦[K6] une réponse sans document (hors offre) refait le classeur établi avant elle"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
