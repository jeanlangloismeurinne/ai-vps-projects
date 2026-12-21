#!/usr/bin/env bash
# TEST NÉGATIF de `check_classeur.py` — au moins une mutation par garde du classeur (M7, lot 1 :
# `roadmap/V3/M7-modele-entreprise.md` §3, H2-H8), chacune exigeant exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint
# (harnais `_negatif.sh`).
#   bash checks/negatif_classeur.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_classeur.py"
C="app/modules/classeur/coeur.py"
J="app/modules/classeur/referentiel.json"
M6="app/modules/carte/coeur.py"

mutations=(
# [T0] le cœur ouvre lui-même une connexion.
"$C¦import json¦import json\nimport urllib.request¦[T0] ni réseau, ni base, ni modèle : coeur.py"
# [T0] le cœur lit l'intérieur de la carte.
"$C¦from . import contrat as C¦from . import contrat as C\nfrom app.modules.carte import coeur as _m6¦[T0] il ne lit la carte, les comptes, la collecte et le chef de dossier que par leur contrat : coeur.py"
# [H2] un trimestre n'est plus décomposé : le second cumul reste une période cumulée.
"$C¦        avant = precedent.get(deb)¦        avant = None¦[H2] fictif : dernier exercice, puis chaque trimestre publié depuis"
# [H2] l'horizon n'est plus lu au référentiel.
"$C¦    n_det, n_conv = int(h[\"annees_detaillees\"]), int(h[\"annees_de_convergence\"])¦    n_det, n_conv = 10, 0¦[H2] fictif : dix ans projetés, cinq détaillés puis cinq de convergence"
# [H3] un reste à répartir passe pour bouclé.
"$C¦            elif inconnus:¦            elif False:¦[H3] fictif : exercice dans l'ancien découpage → reste à répartir"
# [H3] le pont n'est plus montré.
"$C¦            ponts += P.pont(col, axe_retenu)¦            pass¦[H3] fictif : le pont montre l'ancien découpage de l'exercice (et lui seul)"
# [H3] le pont montre aussi le découpage retenu (un faux pont).
"$C¦            if per != col.periode_m4 or self.axes.get(mb) == axe_retenu:¦            if per != col.periode_m4:¦[H3] fictif : le pont montre l'ancien découpage de l'exercice (et lui seul)"
# [H3] sans compte de résultat, le classeur s'établit quand même (rien de nommé).
"$C¦        etat = C.PAS_DE_BASE¦        etat = C.ETABLI¦[H3] SpaceX réel : pas de base, le manque des comptes nommé, rien d'inventé"
# [H4] le sigle n'est plus lu (règle de noms de la carte).
"$M6¦        egaux = [m for m, lib in candidats if len(lib.split()) >= 2 and sigle(lib) == f]¦        egaux = []¦[H4] fictif : sous-marché publié relié par son sigle"
# [H4] un nom ambigu est tranché (le premier membre gagne).
"$M6¦    return egaux[0] if len(egaux) == 1 else None¦    return egaux[0] if egaux else None¦[H4] un nom qui désigne deux membres publiés n'en désigne aucun (jamais tranché)"
# [H4] la seule ligne qui vend ne reçoit plus la différence.
"$C¦        if len(inconnus) == 1 and reste is not None:¦        if False:¦[H4] fictif : seule ligne sans montant qui vend = total − lignes publiées"
# [H4] les parts à estimer sont réparties au prorata (inventé par le code).
"$C¦            cases.append(C.Case(x.cle, var, col.id, C.PART_A_ESTIMER,¦            cases.append(C.Case(x.cle, var, col.id, C.PART_A_ESTIMER, (reste or 0) / len(inconnus), (reste or 0) / len(inconnus), (reste or 0) / len(inconnus),¦[H4] fictif : plusieurs lignes qui vendent sans détail → parts à estimer, jamais réparties"
# [H4] la contrainte des parts n'est plus posée.
"$C¦        if inconnus:¦        if False:¦[H4] fictif : contrainte sœurs = parent publié"
# [H4] un trimestre se lit dans le cumul au lieu de la différence.
"$C¦                total += x[0] - y[0]¦                total += x[0]¦[H4] fictif : trimestre 2 = différence de deux cumuls publiés"
# [H4] un enfant publié n'est lu que si son parent l'est.
"$C¦            if lu is not None:¦            if lu is not None and valeur_parent is not None:¦[H4] fictif : un sous-marché publié reste publié quand son parent ne l'est pas"
# [H5] les plateformes ne font plus de ligne.
"$C¦        if plateformes:¦        if False:¦[H5] fictif : les plateformes d'un métier en une ligne, sans chiffre d'affaires"
# [H5] les écartés ne sont plus listés.
"$C¦               for e in carte.elements if e.traitement not in m6.TRAITEMENTS or e.traitement == m6.FONDU]¦               for e in carte.elements if False]¦[H5] fictif : ce que la carte écarte est listé"
# [H5] les corrections ne sont plus rejouées.
"$C¦    rangs, sorts = carte.rejouer(tuple(gestes))¦    rangs, sorts = carte.rejouer(()) ¦[H5] fictif : vos corrections de la carte sont rejouées (renommer)"
# [H5] une ligne scindée perd le statut de son origine.
"$C¦        base = (cle[0], cle[1].split(\"#\")[0]) if \"#\" in cle[1] else cle¦        base = cle¦[H5] fictif : une ligne scindée garde le statut de la ligne d'origine"
# [H5] un conflit est avalé.
"$C¦            signaux.append(f\"correction {s.rang} de la carte en conflit, non appliquée : {s.motif}\")¦            pass¦[H5] fictif : une correction en conflit est signalée"
# [H5] les corrections sortent de l'empreinte.
"$C¦    return _hache((m6.empreinte(carte), tuple(gestes)))¦    return _hache(m6.empreinte(carte))¦[H5] une correction change l'empreinte du classeur"
# [H6] une case publiée perd sa pièce.
"$C¦                cases.append(C.Case(x.cle, var, col.id, origine, v, v, v, pieces,¦                cases.append(C.Case(x.cle, var, col.id, origine, v, v, v, (),¦[H6] fictif : chaque case a son origine, trois valeurs ou aucune"
# [H7] la méthode de départ est écrite dans le code.
"$C¦    return methode(ref, ref[\"methode_de_depart\"][\"generique\"][statut])¦    return methode(ref, \"marche_et_part\")¦[H7] fictif : méthode de départ par statut, lue au référentiel"
# [H7] le kit n'est plus lu.
"$C¦    if statut in kit:¦    if False:¦[H7] fictif : le kit d'une spécialité remplace la méthode de départ"
# [H7] le référentiel n'est plus validé.
"$C¦        valider(ref)¦        pass¦[H7] un référentiel incohérent est refusé (méthode inconnue)"
# [H7] un moteur annuel reçoit les années de convergence aussi.
"$C¦    detail = [c.id for c in proj if c.etage == C.DETAILLE]¦    detail = [c.id for c in proj]¦[H7] fictif : un moteur annuel a une case par année détaillée"
# [H7] le seuil des coûts n'est plus lu : tout en part du chiffre d'affaires.
"$J¦    \"part_au_plus\": 1.0¦    \"part_au_plus\": 1000.0¦[H7] fictif : au-delà du seuil, un coût en montant annuel, motivé"
# [H8] la commande n'est plus triée.
"$C¦    out.sort(key=lambda c: (-(c.poids if c.poids is not None else -1.0), -len(c.debats), c.ligne, c.variable))¦    out.sort(key=lambda c: (c.ligne, c.variable))¦[H8] fictif : la commande est triée par poids, les poids inconnus à la fin"
# [H8] une ligne qui ne vend pas encore pèse zéro.
"$C¦        if c is not None and c.origine == C.PAS_ENCORE_VENDU:¦        if False:¦[H8] fictif : une ligne qui ne vend pas encore : poids inconnu, ses débats attachés"
# [H8] les débats ne sont plus attachés.
"$C¦            debats.setdefault(k, []).append(d.question)¦            pass¦[H8] fictif : une ligne qui ne vend pas encore : poids inconnu, ses débats attachés"
# [H8] une part à estimer pèse zéro au lieu de son parent.
"$C¦        if c is not None and c.origine == C.PART_A_ESTIMER and x.parent is not None:¦        if False:¦[H8] fictif : une part à estimer pèse au plus son parent"
# [H3] (réouverture du 2026-12-20) l'ancien découpage n'est plus lu pour le même membre.
"$C¦                    x = self.ant.get((mb, col.periode_m4))¦                    x = None¦[H3] NVDA réel : Data Center 2026"
# [H3] le chiffre de l'ancien découpage n'est plus marqué comme tel.
"$C¦                    formule = \"publié dans l'ancien découpage, même membre : le découpage retenu n'existe pas à cette période\"¦                    pass¦[H3] NVDA réel : Data Center 2026"
# [H3] une période refaite par la société n'est plus lue (seules « publie » et « passage »).
"$C¦            if c.ligne != \"chiffre_affaires\" or c.origine not in (\"publie\", \"passage\", \"refait\"):¦            if c.ligne != \"chiffre_affaires\" or c.origine not in (\"publie\", \"passage\"):¦[H3] NVDA réel, périodes refaites"
# [H6] la case refaite ne le dit plus.
"$C¦                if any(p.get(\"origine\") == \"refait\" for p in pieces):¦                if False:¦[H6] NVDA réel : la case refaite"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
