#!/usr/bin/env bash
# TEST NÉGATIF de `check_carte_reconduction.py` — une relève part de la carte validée (M4 rouvert, lot C ter :
# `roadmap/V3/M4-reouverture-refaits.md`, T1-T6, T8, T9) ; au moins une mutation par garde, chacune exigeant exit≠0 +
# FAIL sur l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`).
#   bash checks/negatif_carte_reconduction.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_carte_reconduction.py"
WITH_FRONT=1
PA="app/modules/carte/parcours.py"
RG="app/modules/carte/rangement.py"
CD="app/modules/carte/dossier.py"
CT="app/modules/carte/contrat.py"

mutations=(
# [T6] la consigne des retenus ajoutée même sans validation.
"$PA¦    deja, en_plus = \"\", \"\"¦    deja, en_plus = \"\", str(pa[\"consigne_retenus\"])¦[T6] sans validation : ni la consigne des retenus"
# [T6] une marque posée sans validation.
"$PA¦                                 nouveau=None if retenus is None else retenus.nouveau(pc)))¦                                 nouveau=False))¦[T6] sans validation : aucune marque"
# [T4] la consigne des retenus n'est plus donnée aux débats.
"$PA¦        \"4 débats\", str(pa[\"consigne_debats\"]).replace(\"{debats_max}\", str(debats_max)) + en_plus,¦        \"4 débats\", str(pa[\"consigne_debats\"]).replace(\"{debats_max}\", str(debats_max)),¦[T4] relevée après validation : la consigne des retenus"
# [T4] le message ne montre plus ce que vous avez retenu.
"$PA¦Déjà retenus par le gérant :¦Ailleurs :¦[T4] relevée après validation : la consigne des retenus"
# [T4] le dossier ne passe plus ce que vous avez retenu à la lecture.
"$CD¦                                    retenus=await C.retenus_de(depot, emetteur, recueil_depot=recueil_depot))¦                                    retenus=None)¦[T4] relevée après validation : la consigne des retenus"
# [T4] un débat qui répète un retenu n'est plus retiré.
"$PA¦        if arrivee in arrivees_retenues:¦        if False:¦[T4] un débat au point d'arrivée d'un débat retenu est retiré"
# [T4] un axe qui répète un retenu n'est plus retiré.
"$PA¦        if coeur.forme(str(a[\"nom\"]).strip()) in noms_retenus:¦        if False:¦[T4] un axe au nom d'un axe retenu est retiré"
# [T4] une validation antérieure ne retrouve plus le point d'arrivée de ses débats.
"$RG¦            if meme is not None:¦            if False:¦[T4] validation antérieure au contrat 2.6.0"
# [T5] la carte ne garde plus ses documents lus.
"$PA¦    base = dict(emetteur=emetteur, comptes_document=getattr(comptes, \"document\", \"\") or \"\", documents_lus=lus_ici,¦    base = dict(emetteur=emetteur, comptes_document=getattr(comptes, \"document\", \"\") or \"\", documents_lus=(),¦[T5] la carte garde les documents"
# [T5] la marque inversée.
"$CT¦            return bool(doc) and doc not in self.documents_lus¦            return bool(doc) and doc in self.documents_lus¦[T5] proposition tirée du document arrivé après la validation"
# [T5] le repli (carte antérieure) ne marque plus le courrier.
"$CT¦        return doc in self.documents_nouveaux¦        return False¦[T5] la marque : hors des documents lus"
# [T1] la carte validée elle-même montre des reconduits.
"$RG¦    if v is None or v.carte == c.empreinte:¦    if v is None:¦[T1] sur la carte validée elle-même : rien à reconduire"
# [T1] la date où vous l'avez retenu n'est plus montrée.
"$RG¦                \"retenu_le\": x.retenu_le or v.le, \"reconductible\": not manques, \"retrouvees\": notes,¦                \"retenu_le\": \"\", \"reconductible\": not manques, \"retrouvees\": notes,¦[T1] relevée après validation : chaque axe et débat retenu montré reconductible"
# [T2] une ligne disparue n'empêche plus la reconduction à l'écran.
"$RG¦                \"retenu_le\": x.retenu_le or v.le, \"reconductible\": not manques, \"retrouvees\": notes,¦                \"retenu_le\": x.retenu_le or v.le, \"reconductible\": True, \"retrouvees\": notes,¦[T2] une ligne disparue : non reconductible"
# [T2] reconduit malgré la ligne disparue : accepté.
"$RG¦    if manques:¦    if False:¦[T2] reconduit malgré la ligne disparue"
# [T3] un retenu oublié ne fait plus refuser.
"$RG¦    if relevee_depuis:¦    if False:¦[T3] rien reconduit ni abandonné"
# [T3] « relevée depuis » calculé à l'envers.
"$RG¦    relevee_depuis = precedente is not None and precedente.carte != carte¦    relevee_depuis = precedente is not None and precedente.carte == carte¦[T3] rien reconduit ni abandonné"
# [T3] le reconduit perd son origine.
"$RG¦    return replace(ancien, lignes=cles, origine=C.DEBAT_RECONDUIT, retenu_le=ancien.retenu_le or le)¦    return replace(ancien, lignes=cles, retenu_le=ancien.retenu_le or le)¦[T3] reconduit : origine"
# [T3] le reconduit perd sa date d'origine.
"$RG¦    return replace(ancien, lignes=cles, origine=C.DEBAT_RECONDUIT, retenu_le=ancien.retenu_le or le)¦    return replace(ancien, lignes=cles, origine=C.DEBAT_RECONDUIT, retenu_le=\"\")¦[T3] reconduit : origine"
# [T3] un reconduit en double accepté.
"$RG¦    if len(liste) != len(reconduits):¦    if False:¦[T3] rang hors bornes, reconduit en double"
# [T3] reconduit ET abandonné accepté.
"$RG¦    if reconduits & set(rangs):¦    if False:¦[T3] rang hors bornes, reconduit en double"
# [T3] un champ en plus accepté.
"$RG¦    if set(x) != {\"reconduit\"}:¦    if False:¦[T3] rang hors bornes, reconduit en double"
# [T3] un rang hors bornes accepté.
"$RG¦    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= len(anciens):¦    if False:¦[T3] rang hors bornes, reconduit en double"
# [T9] le découpage validé n'est plus reconduit : le modèle le redécide.
"$PA¦        if v is not None and m[\"statut\"] != C.CANDIDAT:¦        if False:¦[T9] relevée après validation : chaque métier garde son découpage"
# [T9] le dossier ne passe plus les métiers validés.
"$RG¦                     metiers=() if validee is None else tuple(validee.carte.metiers))¦                     metiers=())¦[T9] relevée après validation : chaque métier garde son découpage"
# [T9] les sous-marchés reconduits sans leurs pièces.
"$PA¦piece=sm[\"piece_reconduite\"] if \"piece_reconduite\" in sm¦piece=None if \"piece_reconduite\" in sm¦[T9] relevée après validation : chaque métier garde son découpage"
# [T9] le modèle interrogé quand même sur les métiers reconduits.
"$PA¦    o3a, gardes = ({}, []) if not a_decouper else await L.appeler(¦    o3a, gardes = ({}, []) if not metiers else await L.appeler(¦[T9] tous reconduits : aucun appel"
# [T9] tous les métiers redemandés au modèle quand un seul a changé.
"$PA¦    a_decouper = [m for m in metiers if id(m) not in reconduits]¦    a_decouper = metiers if len(reconduits) < len(metiers) else []¦[T9] présentation changée : seul le métier renommé"
# [T9] le rapprochement par nom voisin (inclusion) au lieu du nom exact.
"$PA¦        elif (alias(v.nom) | {F(a) for a in v.anciens_noms}) & (alias(m[\"nom\"]) | {F(a) for a in m[\"anciens_noms\"]}):¦        elif True:¦[T9] présentation changée : seul le métier renommé"
# [T9] l'ancien nom ignoré au rapprochement.
"$PA¦        elif (alias(v.nom) | {F(a) for a in v.anciens_noms}) & (alias(m[\"nom\"]) | {F(a) for a in m[\"anciens_noms\"]}):¦        elif alias(v.nom) & alias(m[\"nom\"]):¦[T9] rapprochement"
# [T9] des segments différents tenus pour les mêmes.
"$PA¦            if set(m[\"segments\"]) == set(v.segments):¦            if True:¦[T9] rapprochement"
# [T9] un segment apparu tenu pour une absence de changement.
"$PA¦        if m[\"segments\"] or v.segments:¦        if m[\"segments\"] and v.segments:¦[T9] rapprochement"
# [T9] le motif ne dit plus « reconduit ».
"$PA¦            m[\"motif\"] = f\"découpage reconduit de la carte validée le {retenus.le} (« {v.nom} »)\"¦            m[\"motif\"] = \"\"¦[T9] le motif et un signal"
# [T8] l'écran n'envoie plus vos abandons.
"FRONT:components/v2/CarteEmetteur.js¦                               abandons_axes: (rec ? rec.axes : []).filter((x, i) => !recAxes[i]).map(x => x.rang),¦¦[T8] l'écran montre les reconduits"
# [T8] l'écran ne montre plus la marque.
"FRONT:components/v2/CarteEmetteur.js¦  if (nouveau === true) return <p className=\"text-emerald-400\">document nouveau (non lu par la carte validée)</p>¦¦[T8] l'écran montre la marque"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
