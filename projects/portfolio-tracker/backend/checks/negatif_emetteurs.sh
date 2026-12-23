#!/usr/bin/env bash
# TEST NÉGATIF de `check_emetteurs.py` — au moins une mutation par ligne d'acceptation du module M1
# (`roadmap/V3/M1-fiche-emetteur.md` §2), chacune exigeant exit≠0 + FAIL sur l'assert NOMMÉ + bilan
# atteint (harnais `_negatif.sh`). Le module est pur bibliothèque standard : sans conteneur, le
# harnais tourne sur l'hôte et le dit.
#   bash checks/negatif_emetteurs.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_emetteurs.py"
HOTE_SI_SANS_CONTENEUR=1
REG="app/modules/emetteurs/regles.py"
CTR="app/modules/emetteurs/contrat.py"

mutations=(
# [A1] n'importe quelle chaîne devient un identifiant maison.
"$REG¦    if not _IDENTIFIANT.match(emetteur or \"\"):¦    if False:¦[A1] un identifiant maison mal formé est refusé"
# [A1] « www. » reste dans l'adresse rangée : le même site aurait deux écritures.
"$REG¦    if hote.startswith(\"www.\"):¦    if False:¦[A1] les lieux de publication sont rangés sans protocole"
# [A2] le pays devient obligatoire : une société dont on ne sait pas le pays n'aurait plus de fiche.
"$REG¦    if pays and not _PAYS.match(pays):¦    if not _PAYS.match(pays):¦[A2]"
# [A3] la spécialité n'ouvre plus ses sources.
"$REG¦    if contenu[\"specialite\"]:¦    if False:¦[A3] avec spécialité : générale + spécialité + propre à l'émetteur"
# [A3] toutes les sources valent pour tout le monde : la portée ne filtre plus.
"$REG¦        sources=tuple(s for s in admises.values() if s.portee in portees),¦        sources=tuple(admises.values()),¦[A3] sans spécialité, la fiche porte les sources générales"
# [A4] redire la même fiche empile des révisions vides.
"$REG¦    if rangees and all(rangees[-1].get(k) == v for k, v in declare.items()):¦    if False:¦[A4] redire exactement la même fiche"
# [A4] une révision passe sans motif.
"$REG¦\"motif\": _texte(motif, \"motif\"), \"le\": _date(le)}¦\"motif\": motif, \"le\": _date(le)}¦[A4] une révision sans motif est refusée"
# [A5] une source admise pour une nature vaut pour toutes.
"$REG¦        if nature in s.natures:¦        if True:¦[A5] la même page n'est pas admise pour une mesure"
# [A5] un chemin voisin passe pour celui des relations investisseurs.
"$REG¦chemin.startswith(chemin_lieu + \"/\")¦chemin.startswith(chemin_lieu)¦[A5] un chemin qui ressemble"
# [A5] le lieu le MOINS précis l'emporte : les relations investisseurs tombent au niveau du site.
"$REG¦        lieu = max(lieux, key=lambda x: (x[0], x[1]))[2]¦        lieu = min(lieux, key=lambda x: (x[0], x[1]))[2]¦[A5] les pages de relations investisseurs"
# [A6] le système admet sans citer de critère.
"$REG¦            if not critere:¦            if False:¦[A6]"
# [A6] le système accorde plus que le plafond de son critère.
"$REG¦            if _rang_niveau(niveau) < _rang_niveau(regle[\"niveau_max\"]):¦            if False:¦[A6] le système n'accorde pas plus que le plafond"
# [A6] le système admet pour une nature que son critère ne couvre pas.
"$REG¦            if hors:¦            if False:¦[A6] le système n'admet pas pour une nature"
# [A6] une page passe pour une source.
"$REG¦    if hc is None or hc[1]:¦    if hc is None:¦[A6] une source se nomme par son domaine"
# [A6] une admission vise un émetteur qui n'existe pas.
"$REG¦        if not await depot.fiches(emetteur):¦        if False:¦[A6] une portée sur un émetteur sans fiche"
# [A6] une admission passe sans date.
"$REG¦    le = _date(le)¦    le = le¦[A6] une admission sans date est refusée"
# [A7] celui qui utilise une source la qualifie.
"$REG¦    if role in referentiel()[\"roles_qui_utilisent_les_sources\"]:¦    if False:¦[A7] le rôle « collecteur »"
# [A8] le système revient sur la décision de l'utilisateur.
"$REG¦        if dernier.get(cle) == UTILISATEUR:¦        if False:¦[A8] le système ne réadmet pas"
# [A9] la révocation signale aussi les pièces d'une autre nature d'information.
"$REG¦            touchee = _couvre(r.source, hc[0]) and o.nature in r.natures¦            touchee = _couvre(r.source, hc[0])¦[A9] une seule pièce"
# [A9] une pièce encore couverte par une autre admission est signalée à tort.
"$REG¦            if touchee and not qualifier(fiche, o.adresse, o.nature).admise:¦            if touchee:¦[A9] une pièce couverte par une autre admission"
# [A9] la révocation ne retire rien : la source reste admise.
"$REG¦            retiree = admises.pop(cle, None)¦            retiree = admises.get(cle)¦[A9] une seule pièce"
# [A10] un domaine qui finit comme une source admise passe pour elle.
"$REG¦    return hote == domaine or hote.endswith(\".\" + domaine)¦    return hote.endswith(domaine)¦[A10] un domaine qui ressemble"
# [A10] une adresse illisible est rangée au niveau d'une source inconnue mais nommée.
"$REG¦        return Qualification(False, ref[\"niveau_adresse_illisible\"],¦        return Qualification(False, plancher,¦[A10] une adresse illisible"
# [A6] un domaine mal formé est rangé « au mieux ».
"$REG¦    if not _DOMAINE.match(hote):¦    if not hote:¦[A6] une source qui n'est pas un domaine"
# [A11] sans fiche, le dossier avance quand même.
"$CTR¦        if fiche is None:¦        if False:¦[A11] sans fiche, le chef de dossier s'arrête"
# [A11] la fiche d'une société fait avancer le dossier d'une autre.
"$CTR¦        if fiche.emetteur != contexte.dossier:¦        if False:¦[A11] la fiche d'une société ne fait pas avancer"
# [A16] n'importe quel premier élément de nom de domaine passe pour une page de relations investisseurs.
"$REG¦    if hote.split(\".\", 1)[0] not in referentiel()[\"prefixes_relations_investisseurs\"]:¦    if False:¦[A16] seules les adresses DÉDIÉES"
# [A16] un domaine entier (« investors.example ») passe pour la section d'une société.
"$REG¦    if hote.count(\".\") < 2:¦    if False:¦[A16] seules les adresses DÉDIÉES"
# [A16] le système rétablit une page que l'utilisateur a révoquée.
"$REG¦        if dernier.get(cle) == UTILISATEUR:  # l'utilisateur a statué : on n'y revient pas¦        if False:¦[A16]"
# [A16] le geste ne reconnaît plus une page déjà admise : le second passage tombe sur un refus.
"$REG¦        if cle in admises:¦        if False:¦[A16] section interrompue"
# [A16] le geste du système ne cite plus son critère : l'admission serait refusée, rien n'entre.
"$REG¦auteur=AUTEUR_PAGES_INVESTISSEURS, critere=critere, motif=motif, le=le)¦auteur=AUTEUR_PAGES_INVESTISSEURS, critere=\"\", motif=motif, le=le)¦[A16]"
# [A18] organismes publics et publications scientifiques, reconnus à l'adresse (Q12, 2026-12-23).
"$REG¦        if any(_couvre(h, hote) for h in x.get(\"sauf_hotes\") or ()):¦        if False:¦[A18] organismes publics"
"$REG¦        if len(fin) == 2 and len(fin[1]) == 2 and fin[0] in¦        if len(fin) == 2 and fin[0] in¦[A18] organismes publics"
"$REG¦        if x.get(\"article_enregistre\") and¦        if False and¦[A18] organismes publics"
"$CTR¦VERSIONS_LUES = (\"1.1.0\", VERSION_CONTRAT)¦VERSIONS_LUES = (VERSION_CONTRAT,)¦[A18] une fiche rangée sous le contrat 1.1.0"
"$REG¦if s.source == q.source and nature in s.natures¦if False¦[A18] le système les admet au niveau"
# [A17] la note égale au seuil ne suffit plus : le seuil écrit ne dit plus ce qu'il dit.
"$REG¦    elif note < seuil:¦    elif note <= seuil:¦[A17] note égale au seuil : admise"
# [A17] sous le seuil, le système admet quand même : plus d'arbitrage de l'utilisateur.
"$REG¦    acte = SUSPENDRE if verdict else ADMETTRE¦    acte = ADMETTRE if verdict and note >= 0 else ADMETTRE¦[A17] note 0,67 : en suspens"
# [A17] la note n'est plus la part des « oui » : un seul chiffre pour toutes les évaluations.
"$REG¦    note = round(oui / total, 4) if total else 0.0¦    note = 1.0¦[A17] note 0,67 : en suspens"
# [A17] on juge une source sur une ou deux publications.
"$REG¦    if n < minimum:¦    if False:¦[A17] deux publications lues sur trois"
# [A17] aucun critère : le système tente d'admettre quand même.
"$REG¦    elif not critere:¦    elif False:¦[A17] section interrompue"
# [A17] une publication d'un autre site compte pour la source évaluée.
"$REG¦        if hc is None or not _couvre(source, hc[0]):¦        if hc is None:¦[A17] évaluation refusée : une publication d'un autre site"
# [A17] une question peut rester sans réponse.
"$REG¦        if sorted(repondues) != sorted(questions):¦        if False:¦[A17] évaluation refusée : une question sans réponse"
# [A17] une réponse passe sans constat.
"$REG¦            if not (r.constat or \"\").strip():¦            if False:¦[A17] évaluation refusée : une réponse sans constat"
# [A17] la même publication compte trois fois.
"$REG¦        if any(l[\"adresse\"] == ex.adresse for l in lues):¦        if False:¦[A17] évaluation refusée : la même publication deux fois"
# [A17] une source en suspens se lit comme une source inconnue : le motif ne dit plus qu'elle attend votre arbitrage.
"$REG¦    for x in fiche.en_suspens:¦    for x in ():¦[A17] en suspens, la source n'est pas admise"
# [A17] l'utilisateur met lui-même une source « en suspens » (ce n'est pas un arbitrage).
"$REG¦        if acte == SUSPENDRE and (not _est_systeme(auteur) or not evaluation):¦        if False:¦[A17] seul le système met une source en suspens"
# [A17] une évaluation faible remet en suspens une source admise.
"$REG¦        if acte == SUSPENDRE and en_vigueur:¦        if False:¦[A17] une source admise n'est pas remise en suspens"
# [A17] admise par l'utilisateur, la source reste aussi « en suspens ».
"$REG¦            suspendues.pop(cle, None)  # admise : plus en suspens¦            pass¦[A17] admise par vous : elle sort des sources en suspens"
# [A17] l'utilisateur ne peut pas écarter une source en suspens.
"$REG¦        if cle not in admises and cle not in suspendues:¦        if cle not in admises:¦[A17] section interrompue"
# [A17] la fiche ne porte plus ce qui est en suspens.
"$REG¦        en_suspens=tuple(x for x in suspendues.values() if x.portee in portees),¦        en_suspens=(),¦[A17] la fiche porte la source en suspens"
# [A17] l'évaluation n'est pas gardée au journal : l'admission ne se justifie plus.
"$REG¦                 \"evaluation\": dict(evaluation or {})}¦                 \"evaluation\": {}}¦[A17] l'admission garde l'évaluation entière"
# [A17] l'écran ne montre plus ce qui attend votre arbitrage.
"$REG¦        \"en_suspens\": [asdict(x) for x in sorted(suspendues.values(), key=lambda x: x.rang)],¦        \"en_suspens\": [],¦[A17] l'écran montre ce qui attend votre arbitrage"
# [A0] le module se met à parler au réseau.
"$REG¦import json¦import json\nimport socket¦[A0] regles.py importe \`socket\`"
)

source "$(dirname "$0")/_negatif.sh"
run_mutations
