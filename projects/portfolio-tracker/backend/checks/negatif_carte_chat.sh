#!/usr/bin/env bash
# TEST NÉGATIF de `check_carte_chat.py` — le chat de la relecture de la carte (M6, lot 5b-1). Chaque mutation casse
# une promesse du chat et exige exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`).
#   bash checks/negatif_carte_chat.sh   (depuis backend/)
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_carte_chat.py"
CH="app/modules/carte/chat.py"
RG="app/modules/carte/rangement.py"
CC="app/modules/carte/coeur.py"
DS="app/modules/carte/dossier.py"
CO="app/modules/carte/contrat.py"

mutations=(
# [H1] la ligne interrogée n'est plus dite au modèle.
"$CH¦    sujet = f\"Ligne interrogée : [{lid_de[ligne]}] {_nom_de(carte, rangs, ligne)}\\n\" if ligne in lid_de else \"\"¦    sujet = \"\"¦[H1] le modèle sait quelle ligne est interrogée"
# [H1] les pièces de la ligne ne sont plus montrées en premier ni marquées.
"$CH¦    focus = _pieces_de_la_ligne(carte, ligne)¦    focus = []¦[H1] la pièce de la ligne interrogée est montrée et marquée"
# [H1] l'extrait n'est plus vérifié (toute citation « retrouvée »).
"$CH¦            retrouvee = K.normaliser(extrait) in K.normaliser(p[\"texte\"])¦            retrouvee = True¦[H2] une citation fausse : renvoyée une fois"
# [H1] la conversation rangée avec la dépense.
"$RG¦        \"emetteur\": emetteur, \"carte\": en_vigueur.empreinte, \"validations\": budget[\"validations\"], \"le\": le,¦        \"emetteur\": emetteur, \"question\": q, \"carte\": en_vigueur.empreinte, \"validations\": budget[\"validations\"], \"le\": le,¦[H1] la conversation n'est pas gardée"
# [H1] la dépense n'est plus rangée.
"$RG¦    await depot.ajouter_question({¦    0 and await depot.ajouter_question({¦[H1] la dépense de la question est rangée"
# [H1] le seuil de l'extrait non écrit dans la consigne.
"$CH¦    return str(rc[\"consigne\"]).replace(\"{extrait_mots_min}\", str(int(rc[\"extrait_mots_min\"])))¦    return str(rc[\"consigne\"])¦[H1] le modèle et la consigne du référentiel"
# [H2] jamais de renvoi.
"$CH¦        if not refus:¦        if True:¦[H2] une citation fausse : renvoyée une fois"
# [H2] renvoyée sans fin (un troisième appel).
"$CH¦    for tour in (1, 2):¦    for tour in (1, 2, 3):¦[H2] encore fautive : jamais un troisième appel"
# [H2] le renvoi ne nomme pas le refus.
"$CH¦               + \"\\n\".join(f\"- {r}\" for r in refus) + \"\\nRépondez de nouveau, en entier.\")¦               + \"\\nRépondez de nouveau, en entier.\")¦[H2] le renvoi nomme le refus"
# [H2] une pièce inconnue passe.
"$CH¦            refus.append(f\"citation {i} : pièce inconnue {pid!r} (seules P1…P{len(pieces)} existent)\")¦            pass¦[H2] une pièce inconnue : renvoyée"
# [H2] une réponse vide passe.
"$CH¦        refus.append(\"« reponse » vide : répondez à la question du gérant\")¦        pass¦[H2] une réponse vide : renvoyée"
# [H2] un extrait trop court passe.
"$CH¦    mots_min = int(ref[\"extrait_mots_min\"])¦    mots_min = 1¦[H2] un extrait trop court : renvoyé"
# [H2] la seconde dépense oubliée.
"$CH¦        depense = _plus(depense, d)¦        depense = d¦[H2] la seconde réponse est rendue ; les deux appels sont comptés"
# [H3] une correction proposée n'est plus rejouée (montrée même impossible).
"$CH¦            if sorts[-1].sort != C.APPLIQUE:¦            if False:¦[H4] une proposition déjà faite"
# [H3] une ligne inconnue n'est plus refusée.
"$CH¦            if str(g.get(\"ligne\")) not in ids:¦            if False:¦[H3] les deux corrections impossibles sont écartées"
# [H3] un geste inconnu passe.
"$CH¦            if genre not in C.GESTES:¦            if False:¦[H3] chacune avec son motif"
# [H3] une correction écartée fait renvoyer la réponse.
"$CH¦            ecartees.append({\"rang\": i, \"motif\": str(exc)})¦            ecartees.append({\"rang\": i, \"motif\": str(exc)})\n            refus.append(str(exc))¦[H3] une correction écartée ne fait pas renvoyer"
# [H3] l'après rendu sans la correction.
"$CH¦\"avant\": [S.vers_dict(x) for x in rangs], \"apres\": [S.vers_dict(x) for x in apres]})¦\"avant\": [S.vers_dict(x) for x in rangs], \"apres\": [S.vers_dict(x) for x in rangs]})¦[H3] l'avant et l'après sont rendus par le code"
# [H4] le modèle voit la carte relevée, pas vos corrections en cours.
"$CH¦    rangs, _ = carte.rejouer(tuple(en_cours))¦    rangs = carte.arbre()¦[H4] le tableau montré est celui de vos corrections en cours"
# [H4] la proposition rejouée sans vos corrections en cours.
"$CH¦            apres, sorts = carte.rejouer(tuple(en_cours) + (geste,))¦            apres, sorts = carte.rejouer((geste,))¦[H4] une proposition déjà faite"
# [H5] la carte refaite n'est plus refusée.
"$RG¦    if en_vigueur is None or en_vigueur.empreinte != carte:¦    if en_vigueur is None:¦[H5] carte refaite"
# [H5] la question trop longue passe.
"$RG¦    if len(q) > int(ref[\"chat\"][\"question_max\"]):¦    if False:¦[H5] question trop longue"
# [H5] la ligne absente passe.
"$RG¦        if cle not in {r.cle for r in rangs}:¦        if False:¦[H5] ligne absente"
# [H5] une correction en conflit passe.
"$RG¦    if any(x.sort == C.CONFLIT for x in sorts):¦    if False:¦[H5] correction en conflit"
# [H5] le plafond n'est plus tenu.
"$RG¦    if budget[\"depense_usd\"] >= budget[\"plafond_usd\"]:¦    if False:¦[H5] plafond atteint"
# [H5] le plafond ne repart plus à la validation.
"$RG¦                  for q in await depot.questions(emetteur) if int(q[\"validations\"]) == vues)¦                  for q in await depot.questions(emetteur))¦[H5] après une validation, le plafond repart"
# [H6] l'échec du modèle perd sa dépense.
"$CH¦            if isinstance(d, Depense):¦            if False:¦[H6] sa dépense est rangée"
# [H7] la consigne n'est plus vérifiée.
"$CC¦    for mot in C.GESTES:   # une consigne qui ne nomme pas un geste ferait écarter toutes ses propositions¦    for mot in ():¦[H7] une consigne du chat qui ne nomme pas un geste"
# [H7] le plafond n'est plus exigé.
"$CC¦    manque = [k for k in (\"modele\", \"temperature\", \"max_jetons\", \"plafond_usd\", \"extrait_mots_min\", \"question_max\",¦    manque = [k for k in (\"modele\", \"temperature\", \"max_jetons\", \"extrait_mots_min\", \"question_max\",¦[H7] un chat sans plafond est refusé"
# [H7] la section du chat change la clé de relevé (régler le chat referait toutes les cartes).
"$DS¦    return bool(mots) and (plafond is None or len(mots) <= plafond) and any(c.isalpha() for c in nom)¦    return bool(mots) and any(c.isalpha() for c in nom)¦[H8] trop long pour la collecte"
"$DS¦_SECTIONS_SANS_EFFET = (\"dossier\", \"ecran\", \"chat\", \"version\")¦_SECTIONS_SANS_EFFET = (\"dossier\", \"ecran\", \"version\")¦[H7] régler le chat ne change pas la clé de relevé"
# [H7] l'écran ne reçoit plus le budget.
"$RG¦        \"chat\": await budget_du_chat(depot, emetteur),¦        \"chat\": None,¦[H7] l'écran reçoit la dépense du chat"
# [H7] (lot 5b-2) la consigne sans le champ « manque » passe.
"$CC¦    if '\"manque\"' not in str(ch[\"consigne\"]):¦    if False:¦[H7] une consigne du chat qui ne nomme pas le champ « manque »"
"$CC¦                          \"recherches_max\", \"consigne\") if k not in ch]¦                          \"consigne\") if k not in ch]¦[H7] un chat sans plafond de recherches"
# [H8] « manque » n'est plus lu.
"$CH¦    brut = objet.get(\"manque\")¦    brut = None¦[H8] un nom que rien ne range ni ne nomme"
# [H8] un nom déjà rangé est proposé.
"$CH¦        return None, f\"la carte range déjà « {x} » (« {ou['nom']} »)\"¦        pass¦[H8] déjà rangé par la carte"
# [H8] un nom que les pièces nomment est proposé.
"$CH¦    if nommee:¦    if False:¦[H8] nommé par une pièce montrée"
# [H8] un nom trop long est proposé.
"$CH¦        return None, f\"« {brut} » n'est pas un sujet de recherche (un nom court)\"¦        pass¦[H8] trop long pour la collecte"
# [H8] un « manque » écarté fait renvoyer la réponse.
"$CH¦        if not refus:¦        if not refus and not recherche_ecartee:¦[H8] déjà rangé par la carte"
# [H9] la recherche n'est plus rangée.
"$RG¦    await depot.ajouter_recherche({¦    0 and await depot.ajouter_recherche({¦[H9] votre recherche est rangée"
# [H9] carte refaite acceptée.
"$RG¦        raise C.RechercheRefusee(\"la carte a été refaite¦        0 and print(\"la carte a été refaite¦[H9] carte refaite"
# [H9] les documents du dossier ne sont plus interrogés.
"$RG¦    if passages:¦    if False:¦[H9] nommée par les documents du dossier"
# [H9] la collecte n'est plus consultée.
"$RG¦    if t is not None:¦    if False:¦[H9] déjà cherchée par la collecte"
# [H9] la carte qui range déjà le sujet n'est plus consultée.
"$RG¦        raise C.RechercheRefusee(f\"la carte range déjà¦        0 and print(f\"la carte range déjà¦[H9] déjà rangée par la carte"
# [H9] un sujet invalide passe.
"$RG¦        raise C.RechercheRefusee(f\"« {x} » n'est pas un sujet¦        0 and print(f\"« {x} » n'est pas un sujet¦[H9] pas un sujet"
# [H9] la même recherche demandée deux fois passe.
"$RG¦        raise C.RechercheRefusee(f\"« {x} » est déjà demandé\")¦        pass¦[H9] la même recherche demandée deux fois"
# [H9] plafond non tenu.
"$RG¦    if _recherches_validations(recherches, vues) >= plafond:¦    if False:¦[H9] plafond de recherches atteint"
# [H9] le plafond ne repart plus à la validation.
"$RG¦    return sum(1 for x in recherches if int(x[\"validations\"]) == vues)¦    return len(recherches)¦[H9] après une validation, le plafond de recherches repart"
# [H9] la carte relevée après reconnue par son empreinte (une carte relevée à l'identique serait ignorée).
"$RG¦        apres = next((r for r in rangs if r.rang > int(x[\"rang_carte\"])), None)¦        apres = next((r for r in rangs if r.empreinte != x[\"carte\"]), None)¦[H9] une carte relevée après la recherche"
# [H9] l'écran ne reçoit plus les recherches.
"$RG¦        \"recherches\": await recherches_a_l_ecran(depot, emetteur, vue_recueil=vue_recueil),   # lot 5b-2¦        \"recherches\": [],¦[H9] une carte relevée après la recherche"
# [H9] la ligne exacte n'est plus cherchée d'abord.
"$RG¦    if exacte is not None:¦    if False:¦[H9] un nom qui est celui d'une ligne"
)

source "$(dirname "$0")/_negatif.sh"
run_mutations
