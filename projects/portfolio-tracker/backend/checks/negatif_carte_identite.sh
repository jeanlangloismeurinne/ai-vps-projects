#!/usr/bin/env bash
# TEST NÉGATIF de `check_carte_identite.py` — une ligne garde son identité d'une relève à l'autre (M4 rouvert, lot C
# quater : `roadmap/V3/M4-reouverture-refaits.md`, Q1-Q7) ; au moins une mutation par garde, chacune exigeant exit≠0 +
# FAIL sur l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`).
#   bash checks/negatif_carte_identite.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_carte_identite.py"
WITH_FRONT=1
PA="app/modules/carte/parcours.py"
RG="app/modules/carte/rangement.py"
CT="app/modules/carte/contrat.py"

mutations=(
# [Q1] plus aucune recherche du même produit : seule la clé exacte compte.
"$CT¦        if len(trouves) == 1:¦        if False:¦[Q1] même nom, marché changé"
# [Q2] le libellé ignoré même pour une ligne propre.
"$CT¦            (ancien.traitement != LIGNE_PROPRE and e.traitement != LIGNE_PROPRE) or _compatibles(cle[1], e.cle()[1]))})¦            True)})¦[Q2] ligne propre"
# [Q2] des libellés tenus pour compatibles dès qu'ils partagent un mot.
"$CT¦    return not ma or not mb or ma <= mb or mb <= ma¦    return True¦[Q2] ligne propre"
# [Q3] les autres noms ignorés.
"$CT¦            [e for e in self.elements if noms(e) & noms(ancien)]¦            []¦[Q3] renommé, l'ancien nom en autre nom"
# [Q3] le même nom ne prime plus : tous les porteurs du nom mêlés.
"$CT¦        candidats = [e for e in self.elements if coeur.forme(e.nom) == cle[0]] or \\¦        candidats = [e for e in self.elements if coeur.forme(e.nom) == cle[0]] + \\¦[Q3] le même nom prime"
# [Q3] une ligne de métier « retrouvée » par son nom.
"$CT¦        ancien = None if depuis is None else next((e for e in depuis.elements if e.cle() == cle), None)¦        ancien = None if depuis is None else next((e for e in depuis.elements if e.cle()[0] == cle[0]), None) or (depuis.elements[0] if depuis else None)¦[Q3] une ligne de métier disparue"
# [Q4] l'ambiguïté tranchée : le premier candidat choisi.
"$CT¦        if len(trouves) == 1:¦        if len(trouves) >= 1:¦[Q4] sans marché sur la carte précédente"
# [Q4] le rejeu ne dit plus pourquoi la correction tombe.
"$CT¦                sorts.append(Sort(n, CONFLIT, str(exc) + (f\" — {note}\" if note else \"\")))¦                sorts.append(Sort(n, CONFLIT, str(exc)))¦[Q4] rejeu d'une correction sur une ligne ambiguë"
# [Q5] la reconduction à l'écran sans la carte validée.
"$RG¦                                         \"reconduction\": reconduction(c, v, depuis),¦                                         \"reconduction\": reconduction(c, v),¦[Q5] relevée, les produits reclassés"
# [Q5] reconduit avec les anciennes clés.
"$RG¦    return replace(ancien, lignes=cles, origine=C.DEBAT_RECONDUIT, retenu_le=ancien.retenu_le or le)¦    return replace(ancien, origine=C.DEBAT_RECONDUIT, retenu_le=ancien.retenu_le or le)¦[Q5] reconduits"
# [Q5] la validation ne retrouve plus les lignes des reconduits.
"$RG¦    depuis = await carte_validee(depot, emetteur, precedente)¦    depuis = None¦[Q5] reconduits"
# [Q5] la mention « ligne retrouvée » perdue.
"$RG¦                notes.append(note)¦                pass¦[Q5] relevée, les produits reclassés"
# [Q6] l'écran rejoue sans la carte validée.
"$RG¦    rangs, sorts = carte.rejouer(gestes, depuis)¦    rangs, sorts = carte.rejouer(gestes)¦[Q6] la correction sur une ligne reclassée"
# [Q6] l'écran reçoit les corrections avec leurs anciennes clés.
"$RG¦            \"gestes\": [S.vers_dict(carte.reancrer(g, depuis)[0] if depuis is not None else g) for g in gestes],¦            \"gestes\": [S.vers_dict(g) for g in gestes],¦[Q6] la correction sur une ligne reclassée"
# [Q6] le sort ne dit plus « retrouvée ».
"$CT¦                sorts[-1] = Sort(n, sorts[-1].sort, \" ; \".join(x for x in (sorts[-1].motif, note) if x))¦                pass¦[Q6] la correction sur une ligne reclassée"
# [Q6] le classeur reçoit les anciennes clés.
"$CT¦    return tuple(carte.reancrer(g.geste, depuis)[0] if depuis is not None and depuis != carte else g.geste¦    return tuple(g.geste¦[Q6] le classeur reçoit"
# [Q6] une correction reprise avec la nouvelle clé comptée comme oubliée.
"$RG¦                if a.geste not in reprises and carte.reancrer(a.geste, depuis)[0] not in reprises¦                if a.geste not in reprises¦[Q6] reprise avec la nouvelle clé"
# [Q6] l'écran ne reprend plus les corrections réancrées.
"FRONT:components/v2/CarteEmetteur.js¦  const ici = (c.retenue && c.retenue.gestes) || []¦  const ici = []¦[Q6] l'écran reprend"
# [Q7] le nom relu remplace le nom validé.
"$PA¦                m[\"nom\"] = v.nom¦                pass¦[Q7] métier relu"
# [Q7] le nom relu perdu (pas en ancien nom).
"$PA¦                m[\"anciens_noms\"] = list(dict.fromkeys([*m[\"anciens_noms\"], m[\"nom\"]]))¦                pass¦[Q7] métier relu"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
