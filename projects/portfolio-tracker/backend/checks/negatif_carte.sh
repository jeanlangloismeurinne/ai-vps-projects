#!/usr/bin/env bash
# TEST NÉGATIF de `check_carte.py` — au moins une mutation par garde du relevé de la carte (M6, lot 1 :
# `roadmap/V3/M6-carte-sources-profit.md` §3), chacune exigeant exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint
# (harnais `_negatif.sh`).
#   bash checks/negatif_carte.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_carte.py"
R="app/modules/carte/releve.py"
C="app/modules/carte/coeur.py"
J="app/modules/carte/referentiel.json"
K="app/modules/carte/contrat.py"

mutations=(
# [G2] une seule lecture : les listes ne sont plus lues à part.
"$R¦    for quoi, consigne in ((\"listes\", \"consigne_listes\"), (\"elements\", \"consigne_elements\")):¦    reponses[\"listes\"] = {\"listes\": []}\n    for quoi, consigne in ((\"elements\", \"consigne_elements\"),):¦[G2] deux lectures distinctes"
# [G2] une molécule dans deux indications : le marché sort de la clé, les deux lignes fusionnent.
"$K¦        return coeur.forme(self.nom), coeur.forme(self.marche)¦        return coeur.forme(self.nom), \"\"¦[G2] fictif : une molécule dans deux indications"
# [G2] les éléments comptés non nommés se perdent.
"$R¦    nn = objet.get(\"non_nommes\")¦    nn = None¦[G2] fictif : la plateforme compte trois programmes"
# [G3] les segments publiés ne sont plus relevés.
"$C¦    v = getattr(comptes, \"ventilation\", None) if comptes is not None else None¦    v = None¦[G3] les segments publiés viennent des comptes"
# [G3] un segment est couvert dès qu'il existe une ligne, rattachée ou non.
"$C¦            par = tuple(el.cle() for el in elements if seg.membre in el.segments)¦            par = tuple(el.cle() for el in elements)¦[G3] un segment publié sans aucune ligne"
# [G3] un nom de liste est couvert par n'importe quelle ligne.
"$C¦            par = tuple(el.cle() for el in elements if _couvre(el.nom, e.nom, minimum))¦            par = tuple(el.cle() for el in elements)¦[G3] un élément oublié par la carte"
# [G3] un nom de liste qui désigne un segment n'est plus rapproché de lui.
"$C¦        seg = e if e.source == C.SEGMENT_PUBLIE else membre_de(e.nom, segments)¦        seg = e if e.source == C.SEGMENT_PUBLIE else None¦[G3] fictif complet"
# [G3] un élément sans segment n'est plus signalé.
"$R¦        if segments and not el.segments:¦        if False:¦[G3] un élément rattaché à aucun segment"
# [G5] un marché non recopié est gardé.
"$R¦            marche = \"\"¦            pass¦[G5] un marché non recopié"
# [G5] le nom n'est plus confronté au passage.
"$R¦        if not _dans(nom, p[\"texte\"]):¦        if not nom:¦[G5] un nom inventé"
# [G5] la phrase n'est plus confrontée au passage.
"$R¦        if not _dans(phrase, p[\"texte\"]):  # la phrase de l'élément¦        if not phrase:¦[G5] une phrase paraphrasée"
# [G5] un statut hors de la liste passe.
"$R¦        if statut not in C.STATUTS:¦        if False:¦[G5] un statut hors de la liste"
# [G5] un nom de liste n'est plus confronté à sa phrase.
"$R¦            if not _dans(nom, phrase):¦            if not nom:¦[G5] un nom de liste non écrit"
# [G5] une réponse hors contrat fait tomber la carte.
"$R¦        refus.append(\"éléments : la réponse ne porte pas de liste « elements »\")¦        raise ValueError(\"hors contrat\")¦[G5] une réponse hors contrat"
# [G5] un passage inconnu est remplacé par le premier montré.
"$R¦        p = par_id.get(str(e.get(\"passage\", \"\")))¦        p = par_id.get(str(e.get(\"passage\", \"\"))) or next(iter(par_id.values()))¦[G5] un passage inconnu"
# [G6] deux segments du même axe passent.
"$R¦            elif seg.axe in axes:¦            elif False:¦[G6] deux segments du même axe"
# [G6] un segment non publié est gardé tel quel.
"$R¦            if seg is None:¦            if seg is None and False:¦[G6] un segment non publié"
# [G6] plus de fusion des doublons.
"$R¦        deja = fusion.get(cle)¦        deja = None\n        cle = (cle, i)¦[G6] le même élément × marché relevé deux fois"
# [G11] la dépense de la seconde lecture se perd.
"$R¦        total = _somme(total, depense)¦        total = depense¦[G11] la dépense des deux lectures"
# [G11] un échec du modèle n'est plus compté.
"$R¦            if isinstance(d, Depense):¦            if False:¦[G11] un échec du modèle"
# [G11] le modèle est appelé même sans passage.
"$R¦    if not passages:¦    if False:¦[G11] sans document : aucun appel"
# [G11] la date sort de l'empreinte.
"$K¦    return (carte.version_contrat, carte.version_referentiel, carte.comptes_document, carte.modele, carte.le)¦    return (carte.version_contrat, carte.version_referentiel, carte.comptes_document)¦[G11] le modèle, la date"
# [G13] un mot maison entre dans une consigne.
"$J¦Vous êtes analyste financier. On vous montre des passages des documents d'une société cotée et les segments¦Vous êtes analyste financier. On vous montre des passages du classeur d'une société cotée et les segments¦[G13] aucun mot maison"
# [R] des paramètres incomplets passent.
"$C¦    if manque:¦    if False:¦[R] paramètres refusés : plafond de passages absent"
"$C¦        if statut not in lec[\"consigne_elements\"]:¦        if False:¦[R] paramètres refusés : la consigne ne nomme pas un statut"
"$C¦    if not lec[\"expressions\"] or¦    if False and¦[R] paramètres refusés : aucune expression"
# [R] l'esperluette encodée n'est plus ramenée.
"$C¦    t = t.replace(\"&amp;\", \"&\").replace(\"’\", \"'\")¦    t = t.replace(\"’\", \"'\")¦[R] forme comparable"
)
HOTE_SI_SANS_CONTENEUR=0
source "$(dirname "$0")/_negatif.sh"
run_mutations
