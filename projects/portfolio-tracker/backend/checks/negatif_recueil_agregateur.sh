#!/usr/bin/env bash
# TEST NÉGATIF de `check_recueil_agregateur.py` — l'agrégateur et le consensus des analystes (M7 lot 7,
# `roadmap/V3/M7-modele-entreprise.md` §8), au moins une mutation par garde, chacune exigeant exit≠0 + FAIL sur
# l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`).
#   bash checks/negatif_recueil_agregateur.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_recueil_agregateur.py"
AG="app/modules/recueil/adaptateurs/agregateur.py"
AGJ="app/modules/recueil/adaptateurs/agregateur.json"
AI="app/modules/recueil/adaptateurs/__init__.py"
RC="app/modules/recueil/coeur.py"
RJ="app/modules/recueil/referentiel.json"
RK="app/modules/recueil/contrat.py"

mutations=(
# [G1] l'agrégateur prétend savoir tous les genres.
"$AG¦        return genre in _ref()[\"genres\"]¦        return True¦[G1] l'agrégateur ne sait que le consensus"
# [G1] l'ordre des familles n'est plus suivi.
"$RC¦    return sorted(tous, key=lambda a: ordre.index(a.famille))¦    return sorted(tous, key=lambda a: -ordre.index(a.famille))¦[G1] la famille de l'agrégateur vient après le site et avant le web"
# [G1] la clef de l'appelant n'est pas transmise.
"$RK¦                       adaptateurs=tuple(tous(clef_agregateur=clef_agregateur)))¦                       adaptateurs=tuple(tous()))¦[G1] la clef de l'agrégateur vient de l'appelant (outils réels)"
# [G2] la clef s'écrit dans l'adresse rangée.
"$AG¦        prov = Provenance(adaptateur=self.nom, adresse=adresse, identifiant=adresse, partie=regle[\"partie\"],¦        prov = Provenance(adaptateur=self.nom, adresse=adresse + \"&apikey=\" + self._clef, identifiant=adresse, partie=regle[\"partie\"],¦[G2] la clef ne s'écrit nulle part dans ce qui est rangé"
# [G2] la date des faits devinée vide.
"$AG¦                          faits_au=appel.le,¦                          faits_au=\"\",¦[G2] le fournisseur ne date pas : date des faits = jour de la collecte, dit dans la mention"
# [G2] la clef n'est pas envoyée.
"$AG¦        lu = await lire_avec_reprise(appel.transport, f\"{adresse}&{ref['parametre_de_la_clef']}={self._clef}\")¦        lu = await lire_avec_reprise(appel.transport, adresse)¦[G2] couverte : un document rangé"
# [G3] un 402 passe pour injoignable.
"$AGJ¦  \"statuts_hors_offre\": [402, 403],¦  \"statuts_hors_offre\": [403],¦[G3] hors de l'offre gratuite : « hors_offre », rien de rangé"
# [G3] le motif porte la clef.
"$AG¦                              detail=f\"{fournisseur} : {sym} hors de l'offre gratuite (statut {lu.statut})\")¦                              detail=f\"{fournisseur} : {sym} hors de l'offre gratuite (statut {lu.statut}) {self._clef}\")¦[G3] la clef absente du motif"
# [G4] une liste vide est rangée comme un document.
"$AG¦        if not donnees:¦        if False:¦[G4] liste vide = rien publié"
# [G4] une erreur rendue en 200 est rangée.
"$AG¦        if not isinstance(donnees, list):¦        if False:¦[G4] erreur rendue en 200 = illisible"
# [G4] une clef refusée passe pour hors offre.
"$AG¦        if lu.statut != 200:
            return Trouvaille(raison=\"injoignable\"¦        if lu.statut != 200:
            return Trouvaille(raison=\"hors_offre\"¦[G4] clef refusée = injoignable"
# [G5] sans clef, on lit quand même.
"$AG¦        if not self._clef:¦        if False:¦[G5] sans clef : non applicable, nommé"
# [G5] une place inconnue est devinée sans suffixe.
"$AG¦        if c.place in places and c.symbole.strip():¦        if c.symbole.strip():¦[G5] place inconnue : non applicable, la place nommée"
# [G5] le suffixe de la place oublié.
"$AG¦            return c.symbole.strip() + places[c.place], \"\"¦            return c.symbole.strip(), \"\"¦[G5] la première cotation à une place connue, avec le suffixe de la place"
# [G5] le nom du dossier n'est plus préféré.
"$AG¦    for c in sorted(cotations, key=lambda c: c.symbole.strip().casefold() != nom):¦    for c in cotations:¦[G5] la cotation qui porte le nom du dossier d'abord (pas un bon de souscription classé avant)"
# [G6] le courrier d'un dossier terminé retombe sur les seuls registres.
"$RC¦        gratuites = set(referentiel()[\"familles_sans_depense\"])¦        gratuites = {A.REGISTRE}¦[G6] courrier d'un dossier terminé : registre et agrégateur, ni site ni web"
# [G6] le courrier consulte toutes les familles (le web, payant).
"$RC¦        self.adaptateurs = [a for a in _adaptateurs(outils) if a.famille in gratuites]¦        self.adaptateurs = list(_adaptateurs(outils))¦[G6] courrier d'un dossier terminé : registre et agrégateur, ni site ni web"
# [G7] le document est rangé sans demander à M1 ce que vaut son adresse.
"$RC¦        q = E.qualifier(fiche, t.provenance.adresse, genre[\"nature\"])¦        q = E.qualifier(fiche, t.provenance.adresse, \"mesure\")¦[G7] le fournisseur admis pour l'interprétation : document admis"
# [G8] le consensus sort du courrier.
"$RJ¦\"donnees_detaillees_des_rapports_annuels\", \"consensus_des_analystes\"]¦\"donnees_detaillees_des_rapports_annuels\"]¦[G8] le consensus se relève de nouveau au courrier"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
