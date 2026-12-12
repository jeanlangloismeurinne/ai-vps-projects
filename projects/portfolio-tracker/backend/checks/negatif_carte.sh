#!/usr/bin/env bash
# TEST NÉGATIF de `check_carte.py` — au moins une mutation par garde de la carte (M6, lots 1 et 2 :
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
L="app/modules/carte/classement.py"
V="app/modules/carte/relecture.py"
D="app/modules/carte/dossier.py"
KP="app/modules/connaissance/passages.py"
KC="app/modules/connaissance/coeur.py"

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
"$C¦            par = tuple(el.cle() for el in elements if _couvre(el.nom, e.nom, minimum)¦            par = tuple(el.cle() for el in elements if True¦[G3] un élément oublié par la carte"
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
# [G11] la dépense de la lecture des éléments se perd.
"$R¦        total = _somme(total, depense)¦        total = depense¦[G11] la dépense des trois lectures"
# [G11] la dépense du classement se perd.
"$R¦    total = _somme(total, depense_cl)¦    pass¦[G11] la dépense des trois lectures"
# [G11] un échec du modèle n'est plus compté.
"$R¦            if isinstance(d, Depense):¦            if False:¦[G11] un échec du modèle"
# [G11] le modèle est appelé même sans passage.
"$R¦    if not passages:¦    if False:¦[G11] sans document : aucun appel"
# [G11] le classement repasse sur V4-Pro.
"$J¦    \"debats_max\": 3,¦    \"debats_max\": 3,\n    \"modele\": \"deepseek-ai/DeepSeek-V4-Pro-0813\",¦[G11] relevé, classement et relecteur sur le même modèle Flash"
# [G11] le relecteur repasse sur V4-Pro.
"$J¦    \"max_jetons\": 4000,¦    \"max_jetons\": 4000,\n    \"modele\": \"deepseek-ai/DeepSeek-V4-Pro-0813\",¦[G11] relevé, classement et relecteur sur le même modèle Flash"
# [G11] la date sort de l'empreinte.
"$K¦            carte.modele_classement, carte.le)¦            carte.le)¦[G11] les modèles, la date"
# [G13] un mot maison entre dans une consigne.
"$J¦Vous êtes analyste financier. On vous montre des passages des documents d'une société cotée et les segments¦Vous êtes analyste financier. On vous montre des passages du classeur d'une société cotée et les segments¦[G13] aucun mot maison"
# [R] des paramètres incomplets passent.
"$C¦    if manque:¦    if False:¦[R] paramètres refusés : plafond de passages absent"
"$C¦        if statut not in lec[\"consigne_elements\"]:¦        if False:¦[R] paramètres refusés : la consigne ne nomme pas un statut"
"$C¦    if not lec[\"expressions\"] or¦    if False and¦[R] paramètres refusés : aucune expression"
# [R] l'esperluette encodée n'est plus ramenée.
"$C¦    t = t.replace(\"&amp;\", \"&\").replace(\"’\", \"'\")¦    t = t.replace(\"’\", \"'\")¦[R] forme comparable"
# ── lot 2 ──
# [G8] le relecteur est lu par le modèle du relevé.
"$V¦            modele=str(rl[\"modele\"]), consigne=str(rl[\"consigne\"]), message=message(carte),¦            modele=str(r[\"lecture\"][\"modele\"]), consigne=str(rl[\"consigne\"]), message=message(carte),¦[G8] le relecteur est lu par le modèle de la relecture"
# [G2c] le classement n'est plus appelé.
"$L¦    if not elements:¦    if True:¦[G2c] le classement est une troisième lecture"
# [G2c] le classement est lu par le modèle du relevé.
"$L¦        modele=str(cl[\"modele\"]), consigne=consigne,¦        modele=str(ref[\"lecture\"][\"modele\"]), consigne=consigne,¦[G2c] le classement est lu par le modèle du classement"
# [G2c] un rattachement à soi-même passe.
"$L¦        if vers == lid:¦        if False:¦[G2c] une ligne rattachée à elle-même"
# [G2c] un rattachement vers une ligne non propre passe (chaîne).
"$L¦        elif cible is None or cible[\"traitement\"] != C.LIGNE_PROPRE:¦        elif cible is None:¦[G2c] une ligne rattachée à une ligne non propre"
# [G2c] un traitement hors liste passe.
"$L¦        if t not in C.TRAITEMENTS:¦        if False:¦[G2c] un traitement hors de la liste"
# [G2c] un traitement sans motif passe.
"$L¦        if not motif:¦        if False:¦[G2c] un traitement sans motif"
# [G2c] une ligne propre sans découpage passe.
"$L¦        if t == C.LIGNE_PROPRE and decoupe not in C.DECOUPES:¦        if False:¦[G2c] une ligne propre sans découpage"
# [G2c] une ligne non classée n'est plus signalée.
"$L¦            signaux.append(f\"« {e.nom} »\" + (f\" × « {e.marche} »\" if e.marche else \"\") + \" : non classée\")¦            pass¦[G2c] une ligne que le classement omet"
# [G2c] un échec du classement fait tomber le relevé.
"$R¦    except Exception as exc:  # noqa: BLE001 — le relevé payé est gardé¦    except ZeroDivisionError as exc:  # noqa: BLE001 — le relevé payé est gardé¦[G2c] un échec du classement"
# [G2c] un classement hors contrat fait tomber la carte.
"$L¦        refus.append(\"classement : la réponse ne porte pas de liste « classement »\")¦        raise ValueError(\"hors contrat\")¦[G2c] un classement hors contrat"
# [G6c] un segment découpé deux fois passe.
"$L¦        if len(decoupes) > 1:¦        if False:¦[G6c] un segment découpé par produit ET par client"
# [G7] plus de plafond de débats.
"$L¦        if len(out) >= maximum:¦        if False:¦[G7] au plus debats_max"
# [G7] la phrase d'un débat n'est plus confrontée au passage.
"$L¦        if p is None or not (phrase.strip() and K.normaliser(phrase) in K.normaliser(p[\"texte\"])):¦        if p is None:¦[G7] un débat dont la phrase"
# [G7] une ligne inconnue dans un débat passe.
"$L¦        if not lids or inconnues:¦        if False:¦[G7] un débat qui nomme une ligne inconnue"
# [G7] le gabarit du nombre de débats part tel quel.
"$L¦    consigne = str(cl[\"consigne\"]).replace(\"{debats_max}\", str(int(cl[\"debats_max\"])))¦    consigne = str(cl[\"consigne\"])¦[G7] la consigne du classement porte le nombre"
# [G8] le relecteur voit les passages du relevé (la carte entière avec ses phrases voisines) : on lui montre le message du classement.
"$V¦    enums = list(dict.fromkeys(e.piece.libelle for e in carte.listes¦    enums = [\"Rapport annuel fictif.\"] + list(dict.fromkeys(e.piece.libelle for e in carte.listes¦[G8] le relecteur ne voit que la carte"
# [G8] un oubli non écrit dans les pièces passe.
"$V¦            if not nom or not any(K.normaliser(nom) in K.normaliser(t) for t in textes):¦            if not nom:¦[G8] remarques vérifiées"
# [G8] un oubli déjà porté passe.
"$V¦            if porte:¦            if False:¦[G8] remarques vérifiées"
# [G8] une nature hors liste passe.
"$V¦        if nature not in C.NATURES:¦        if False:¦[G8] remarques vérifiées"
# [G8] le relecteur est lu par le modèle du relevé.
"$V¦            modele=str(rl[\"modele\"]), consigne=str(rl[\"consigne\"]), message=message(carte),¦            modele=\"x\", consigne=str(rl[\"consigne\"]), message=message(carte),¦[G8] une carte juste"
# [G8] l'oubli n'est plus injecté.
"$V¦    if choisi is None:¦    if True:¦[G8] la mesure injecte"
# [G8] toute remarque de la bonne nature compte comme trouvée.
"$V¦        elif r.ligne == inj.ligne:¦        elif True:¦[G8] une remarque d'une autre nature"
"$V¦        if r.nature != inj.nature:¦        if False:¦[G8] une remarque d'une autre nature"
"$V¦            if r.ligne is not None and r.ligne[0] == coeur.forme(inj.nom):¦            if r.ligne is not None:¦[G8] une remarque d'une autre nature"
# [G8] une nature non injectable n'empêche plus la mesure de suffire.
"$K¦        return bool(self.injections) and not self.impossibles and self.rappel >= self.seuil¦        return bool(self.injections) and self.rappel >= self.seuil¦[G8] une nature qu'on ne peut injecter"
"$V¦        impossibles.append(C.MARCHE_NON_SOUTENU)¦        pass¦[G8] une nature qu'on ne peut injecter"
# [G4] seules les clés comptent, pas les segments.
"$C¦    identique = (not seul_a and not seul_b and not segments_differents and not a.non_classes()¦    identique = (not seul_a and not seul_b and not a.non_classes()¦[G4] une ligne propre rattachée à un autre segment"
"$C¦                 and not b.non_classes() and bool(pa))¦                 and bool(pa))¦[G4] une carte non entièrement classée"
"$C¦    seul_a = tuple(k for k in pa if k not in pb)¦    seul_a = ()¦[G4] une ligne propre en moins"
"$C¦            variations.append(f\"{_decrire(x)} : {x.traitement or 'non classé'} puis {y.traitement or 'non classé'}\")¦            pass¦[G4] une ligne rattachée devenue hors modèle"
# [R] référentiel du lot 2.
"$C¦            if mot not in bloc[\"consigne\"]:¦            if False:¦[R] paramètres refusés : la consigne du classement"
"$C¦    if not 0.0 < float(r[\"relecture\"][\"rappel_min\"]) <= 1.0:¦    if False:¦[R] paramètres refusés : seuil du relecteur nul"
"$C¦        if not isinstance(bloc, Mapping):¦        if bloc is None and False:¦[R] paramètres refusés : section du relecteur absente"
# [L4] (lot 4) les documents demandés ne sont plus lus en entier.
"$R¦genres=tuple(modes), lecture=lecture,¦genres=(), lecture=lecture,¦[L4] la présentation demandée est montrée en entier"
"$R¦list(entiers) + list(trouves)¦list(trouves) + list(entiers)¦[L4] les documents demandés passent avant"
"$KP¦        if len(_mots(l)) < mots_min:¦        if False:¦[L4] une page trop longue ne garde que"
"$R¦for p in entiers if p[\"coupe\"]]¦for p in entiers if False]¦[L4] la page coupée est signalée"
"$R¦        exclues = frozenset(e for e, _, _ in non_admis)¦        exclues = frozenset()¦[L4] un document d'une source non admise"
"$KP¦            if p.empreinte in exclues:¦            if False:¦[L4] un document d'une source non admise"
"$KC¦        if not q.admise:¦        if False:¦[L4] un document d'une source non admise"
"$R¦source non admise : {a} ({m})\" for _, a, m in non_admis]¦source non admise : {a} ({m})\" for _, a, m in ()]¦[L4] le document écarté est nommé"
"$R¦        signaux.append(\"aucune fiche donnée : la source des documents n'a pas été vérifiée\")¦        pass¦[L4] sans fiche"
"$KP¦        if total + len(texte) > plafond:¦        if False:¦[L4] au-delà du plafond"
"$R¦non montré : {a} ({m})\" for _, a, m in omis]¦non montré : {a} ({m})\" for _, a, m in ()]¦[L4] au-delà du plafond"
"$D¦\"ecartes\": ecartes,¦\"ecartes\": None,¦[L4] une source admise après coup"
"$D¦    methode[\"genres_entiers\"] = coeur.genres_entiers(r)¦    pass¦[L4] les genres lus en entier entrent"
"$C¦            for d in (r.get(\"dossier\") or {}).get(\"demandes\") or ()}¦            for d in _charge()[\"dossier\"][\"demandes\"]}¦[L4] sans demande de la carte"
"$C¦    if not isinstance(de, Mapping) or any(¦    if de is None and False and any(¦[R] paramètres refusés : documents entiers sans plafonds"
"$C¦    if int(de[\"caracteres_max\"]) < int(de[\"caracteres_par_document\"]):¦    if False:¦[R] paramètres refusés : plafond d'ensemble"
# [L4] (référentiel 1.7.0) les noms d'un même élément.
"$R¦        cle = (coeur.canon(nom, groupes), coeur.forme(marche))¦        cle = (coeur.forme(nom), coeur.forme(marche))¦[L4] « Fictinib » et « Fictinib (FX-305) »"
"$C¦                        or (groupes and canon(el.nom, groupes) == canon(e.nom, groupes)))¦                        )¦[L4] un code écrit « nom (code) »"
"$C¦                if a in connus:¦                if True:¦[L4] « A (B) » dans un texte relie B"
"$C¦        return bool(t) and len(t.split()) <= mots_max and bool(re.search(r\"[a-z]\", t))¦        return bool(t)¦[L4] « A (B) » dans un texte relie B"
"$C¦            parent[max(ra, rb)] = min(ra, rb)¦            pass¦[L4] « Fictinib » et « Fictinib (FX-305) »"
"$R¦        if el.marche or j is None:¦        if True:¦[L4] la ligne restée sans marché est fondue"
"$C¦    if int(r.get(\"couverture\", {}).get(\"alias_mots_max\", 0)) < 1:¦    if False:¦[R] paramètres refusés : alias sans plafond"
"$KP¦    if lecture.get(\"tour_par_expression\"):¦    if False:¦[L4] au tour par expression"
"$KP¦            tour.append(((rangs[cle[0]], cle[0]), p))¦            tour.append(((cle[0], rangs[cle[0]]), p))¦[L4] au tour par expression"
"$KP¦    if lecture.get(\"tour_par_expression\"):¦    if True:¦[L4] sans tour (M5)"
"$J¦    \"tour_par_expression\": true,¦    \"tour_par_expression\": false,¦[L4] la carte lit au tour"
# [L4] (lot 4) le mode de lecture d'un document demandé.
"$KP¦        texte, coupe = _garder(lignes, par_document, mots_min, toujours=l[\"genre\"] in lignes_longues)¦        texte, coupe = _garder(lignes, par_document, mots_min)¦[L4] une page de produits (lecture « lignes_longues »)"
"$KP¦    if len(texte) <= par_document and not toujours:¦    if len(texte) <= par_document:¦[L4] une page de produits (lecture « lignes_longues »)"
"$C¦    return {str(d[\"genre\"]): str(d.get(\"lecture\") or \"entier\")¦    return {str(d[\"genre\"]): \"lignes_longues\"¦[L4] une page de produits (lecture « lignes_longues »)"
"$C¦    return {str(d[\"genre\"]): str(d.get(\"lecture\") or \"entier\")¦    return {str(d[\"genre\"]): \"entier\"¦[L4] une page de produits (lecture « lignes_longues »)"
"$R¦                                                lignes_longues=tuple(g for g, m in modes.items() if m == \"lignes_longues\"))¦                                                lignes_longues=tuple(modes))¦[L4] une page de produits (lecture « lignes_longues »)"
"$KP¦    docs.sort(key=lambda x: rang[x[2][\"genre\"]])   # tri stable : la date reste l'ordre dans un genre¦    pass¦[L4] l'ordre des demandes prime la date"
"$KP¦                  and (seulement is None or e in seulement)),¦                  ),¦[L4] seuls les documents qui répondent aux demandes en cours"
"$R¦                                                exclues=exclues, seulement=documents_demandes,¦                                                exclues=exclues,¦[L4] seuls les documents qui répondent aux demandes en cours"
"$C¦    if not isinstance(lec[\"fiches_max\"], int) or lec[\"fiches_max\"] < 1:¦    if False:¦[R] paramètres refusés : plafond de fiches nul"
"$R¦                consigne=coeur.consigne_elements(lecture) if quoi == \"elements\" else str(lecture[consigne]), message=msg,¦                consigne=str(lecture[consigne]), message=msg,¦[L4] le plafond de fiches est dit au modèle"
"$R¦    if isinstance(brut, list) and len(brut) > int(lecture[\"fiches_max\"]):¦    if False:¦[L4] un relevé qui dépasse le plafond de fiches"
)
HOTE_SI_SANS_CONTENEUR=0
source "$(dirname "$0")/_negatif.sh"
run_mutations
