#!/usr/bin/env bash
# TEST NÉGATIF de `check_carte.py` — refondu au lot 4b (contrat 2.0.0, parcours v6) : au moins une mutation par règle
# de code de la carte (`roadmap/V3/M6-carte-sources-profit.md` §5 lot 4b), chacune exigeant exit≠0 + FAIL sur
# l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`).
#   bash checks/negatif_carte.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_carte.py"
P="app/modules/carte/parcours.py"
R="app/modules/carte/releve.py"
C="app/modules/carte/coeur.py"
J="app/modules/carte/referentiel.json"
K="app/modules/carte/contrat.py"
V="app/modules/carte/relecture.py"
D="app/modules/carte/dossier.py"
S="app/modules/carte/serialisation.py"
G="app/modules/carte/rangement.py"
KP="app/modules/connaissance/passages.py"

mutations=(
# [P1] métiers
"$P¦        if s.membre not in couverts and F(s.nom) not in noms:¦        if False:¦[P1] un segment du plancher"
"$P¦            if seg is None:¦            if seg is None and False:¦[P1] un segment que le plancher ne publie pas"
"$P¦        return \"\" if x.get(\"statut\") in (C.METIER_VENDU, C.EN_CONSTRUCTION) else \\¦        return \"\" if True else \\¦[P1] un statut hors de la liste"
"$P¦        if avant:¦        if False:¦[P1] une phrase paraphrasée déclenche"
"$P¦            elif not dans(x.get(\"phrase\"), p[\"texte\"]):¦            elif False:¦[P1] une phrase paraphrasée déclenche"
"$P¦                objet = await self._un(f\"{etape} (correction)\", consigne, msg)¦                pass¦[P1] la correction juste est gardée"
# [P2] métier manquant
"$P¦            metiers.append({\"nom\": nom, \"statut\": C.CANDIDAT,¦            metiers.append({\"nom\": nom, \"statut\": C.METIER_VENDU,¦[P2] un produit d'aucun métier"
"$P¦            if rattacher(nom, metiers) is not None:¦            if False:¦[P2] un candidat qui est déjà un métier"
"$P¦            cite = [str(p[\"nom\"]) for p in produits if any(dans(p[\"nom\"], x[\"texte\"]) for x in synthese)]¦            cite = [str(p[\"nom\"]) for p in produits if any(dans(p[\"nom\"], x[\"texte\"]) for x in synthese + pages)]¦[P2] le candidat porte ses éléments"
"$P¦    if pages:¦    if False:¦[P2] un produit d'aucun métier"
# [P3a] découpage
"$P¦        if dec == C.PAR_SOUS_MARCHES and len(sms) < 2:¦        if False:¦[P3a] un sous-marché non écrit"
"$P¦        dec = x.get(\"decoupage\") if x.get(\"decoupage\") in C.DECOUPAGES else C.EN_BLOC¦        dec = x.get(\"decoupage\") or C.EN_BLOC¦[P3a] un découpage hors de la liste"
# [P3b] inventaire
"$P¦    for k in (1, 2):¦    for k in (1,):¦[P3b] deux lectures"
"$P¦    union = {**par_lecture[1], **par_lecture[0]}¦    union = dict(par_lecture[0])¦[P3b] deux lectures"
"$P¦                    for g, mk in set(par_lecture[0]) ^ set(par_lecture[1]))¦                    for g, mk in set())¦[P3b] deux lectures"
"$P¦            if F(str(e.get(\"nom\") or \"\")) in interdits:¦            if False:¦[P3b] un métier relevé comme élément"
"$P¦autres=(\"marche\",), en_plus=statut_element¦en_plus=statut_element¦[P3b] nom, marché, phrase"
"$P¦        return \"\" if x.get(\"statut\") in C.STATUTS else f\"statut hors de la liste {x.get('statut')!r}\"¦        return \"\"¦[P3b] nom, marché, phrase"
"$P¦            elif not dans(x.get(nom), p[\"texte\"]):¦            elif False:¦[P3b] nom, marché, phrase"
# [P3c] classement en champs fixes
"$P¦        nms = alias(e.get(\"nom\")) | alias(c.get(\"produit\")) | \\¦        nms = alias(e.get(\"nom\")) | \\¦[P3c] deux produits classés sous le même nom"
"$P¦        if len(compat) == 1:¦        if False:¦[P3c] une entrée moins précise"
"$P¦        elif len(compat) > 1:¦        elif False:¦[P3c] deux groupes compatibles"
"$P¦            anomalies.append(f\"entrée oubliée {i}¦            (f\"entrée oubliée {i}¦[P3c] une entrée oubliée"
"$P¦            c = dict(c, produit=e.get(\"nom\"))¦            pass¦[P3c] un produit retenu écrit nulle part"
"$P¦        if e.get(\"statut\") == C.ACCORD_NON_CONCLU and not accord_re.search(str(e.get(\"phrase\") or \"\")):¦        if False:¦[P3c] « accord signé » sans"
"$P¦            e[\"decision\"], e[\"critere\"] = C.LIGNE_PROPRE, \"accord signé non conclu (vérifié sur la phrase)\"¦            e[\"decision\"], e[\"critere\"] = C.EN_PLATEFORME, \"accord\"¦[P3c] une acquisition écrite dans la phrase"
"$P¦{str(a) for x in g[\"ids\"] for a in [*(entrees[x].get(\"autres_noms\") or []),¦{str(a) for x in g[\"ids\"][:0] for a in [*(entrees[x].get(\"autres_noms\") or []),¦[P3c] un code que seul le classement relie"
# [P3d] stade relevé par le code
"$P¦            if any(dans(n, f) for n in noms_e) and stade_re.search(f) and couvre(e, f):¦            if False:¦[P3d] un stade avancé écrit"
"$P¦        if not mots(e[\"quoi\"]) or not mots(e[\"quoi\"]) <= fm:¦        if False:¦[P3d] une phrase qui ne nomme pas le marché"
"$J¦(dose|recommended|candidate)¦(zzzz)¦[P3d] « Phase 2 dose »"
# [P4] la structure décide
"$P¦        elif m[\"decoupage\"] != C.PAR_PRODUITS:¦        elif False:¦[P4] métier par sous-marchés"
"$P¦        elif e[\"statut\"] == C.EN_DEVELOPPEMENT and stade_re.search(texte):¦        elif False:¦[P4] métier par produits"
"$P¦            e[\"decision\"], e[\"critere\"] = C.SANS_METIER, f\"métier « {e.get('metier')} » absent de la carte\"¦            e[\"decision\"], e[\"critere\"] = C.EN_PLATEFORME, \"x\"¦[P4] un élément d'un métier absent"
"$P¦        if f and any(len(a) > 3 and (a in f or f in a) for a in alias(m[\"nom\"])):¦        if f:¦[P4] un élément d'un métier absent"
"$P¦            x[\"decision\"], x[\"critere\"] = C.FONDU, \"déjà porté par ses lignes par marché\"¦            pass¦[P4] un produit sans marché déjà porté"
"$K¦                    if e.traitement == LIGNE_PROPRE and coeur.forme(e.metier) == m.cle()[0]]¦                    if coeur.forme(e.metier) == m.cle()[0]]¦[P4] les lignes"
# [G7] débats
"$P¦        if not lids or [v for v in lids if v not in ids]:¦        if not lids:¦[G7] un débat qui nomme une ligne inconnue"
"$P¦        if len(debats) >= debats_max:¦        if False:¦[G7] au plus debats_max"
"$P¦        L.signaux.append(f\"{etape} : en échec ({exc.exc}) — la carte reste lue sans cette étape\")¦        raise¦[G7] l'échec des débats"
"$P¦            lignes_txt.append(f\"[{lid}] (inventaire, {el.traitement}) [{el.metier}] {el.nom}\"¦            lignes_txt.append(f\"[{lid}] ({el.traitement}) [{el.metier}] {el.nom}\"¦[G7] les débats voient la carte décidée"
# [G3] contrôle contre les énumérations
"$C¦                            or (sigle(m.nom) and sigle(m.nom) in cible))¦                            or any(sigle(m.nom) and sigle(m.nom) in c for c in cible))¦[G3] un sigle couvre"
"$C¦    if len(b) < minimum or len(a) < minimum:¦    if False:¦[G3] un élément au nom court"
"$C¦    return bool(b) and f\" {b} \" in f\" {a} \"   # le nom écrit, en mots entiers, dans celui du métier ; jamais l'inverse¦    return bool(b) and b in a¦[G3] un nom court (« ACE »)"
"$C¦    return bool(b) and f\" {b} \" in f\" {a} \"   # le nom écrit, en mots entiers, dans celui du métier ; jamais l'inverse¦    return bool(b) and (f\" {b} \" in f\" {a} \" or a in b)¦[G3] un nom écrit qui CONTIENT le nom d'un métier"
"$C¦    return bool(b) and f\" {b} \" in f\" {a} \"   # le nom écrit, en mots entiers, dans celui du métier ; jamais l'inverse¦    return bool(b) and a == b¦[G3] un nom écrit qui est une partie du nom d'un métier"
"$C¦for x in (el.nom, *el.autres_noms, el.marche) if x¦for x in (el.nom, el.marche) if x¦[G3] un code de développement publié"
"$C¦            par = tuple(m.cle() for m in metiers if seg.membre in m.segments)¦            par = ()¦[G3] fictif complet"
"$P¦    listes = coeur.couvrir(metiers, elements, tuple(plancher) + tuple(listes_doc), r, groupes)¦    listes = coeur.couvrir(metiers, elements, tuple(listes_doc), r, groupes)¦[G3] un segment publié est couvert"
"$P¦            L.signaux.append(f\"nom publié par la société non couvert : « {x.nom} »\")¦            pass¦[G3] un produit oublié"
"$C¦                if a in connus:¦                if True:¦[L4] « A (B) » dans un texte relie B"
"$C¦        return bool(t) and len(t.split()) <= mots_max and bool(re.search(r\"[a-z]\", t))¦        return bool(t)¦[L4] « A (B) » dans un texte relie B"
# [G5] pièces
"$P¦            pc = await citer(x.get(\"passage\"), x.get(\"phrase\"), f\"élément « {e['nom']} »\")¦            pc = None¦[G5] chaque élément et chaque métier"
"$P¦            L.refus.append(f\"{quoi} : citation refusée par la base de connaissance — {exc}\")¦            pass¦[G5] une citation refusée"
# [G11] dépense, échec, empreinte, modèle
"$P¦    return Depense(modeles_usd=a.modeles_usd + b.modeles_usd, web_usd=a.web_usd + b.web_usd)¦    return b¦[G11] la dépense de chaque appel"
"$P¦            if isinstance(d, Depense):¦            if False:¦[G11] un échec à l'étape 1 métiers"
"$P¦                       raison=f\"étape « {exc.etape} » en échec : {exc.exc}\", depense=L.depense,¦                       raison=f\"en échec : {exc.exc}\", depense=L.depense,¦[G11] un échec à l'étape 1 métiers"
"$P¦                       refus=tuple(L.refus), signaux=tuple(L.signaux), statut_lecture=C.EN_ECHEC,¦                       refus=tuple(L.refus), signaux=tuple(L.signaux), statut_lecture=C.LUE,¦[G11] un échec à l'étape listes"
"$P¦    if not synthese:¦    if False:¦[G11] sans document"
"$K¦    return (carte.version_contrat, carte.version_referentiel, carte.comptes_document, carte.modele, carte.le)¦    return (carte.version_contrat, carte.version_referentiel, carte.comptes_document, carte.modele)¦[G11] le contrat, le modèle, la date"
"$P¦                modele=str(self.lec[\"modele\"]), consigne=consigne, message=message,¦                modele=\"un-autre-modele\", consigne=consigne, message=message,¦[G11] chaque étape est lue par le modèle"
"$J¦\"modele\": \"deepseek-ai/DeepSeek-V4.1-Flash-1017\",¦\"modele\": \"deepseek-ai/DeepSeek-V4-Pro\",¦[G11] le parcours et le relecteur"
# [G13] vocabulaire standard
"$J¦\"consigne_metiers\": \"Vous êtes analyste financier.¦\"consigne_metiers\": \"Vous êtes analyste financier du framework.¦[G13] aucun mot maison"
# [R] paramètres
"$C¦        absents = [m for m in mots if m not in str(pa[k])]¦        absents = []¦[R] paramètres refusés : la consigne de l'inventaire"
"$C¦            re.compile(str(motif))¦            pass¦[R] paramètres refusés : une règle du code"
"$C¦        if not isinstance(pa[k], int) or pa[k] < 1:¦        if False:¦[R] paramètres refusés : plafond de débats nul"
"$C¦    manque = [k for k in _CLES_PARCOURS if k not in pa]¦    manque = []¦[R] paramètres refusés : axes du plancher absents"
"$C¦    for mot in C.NATURES + C.TRAITEMENTS:¦    for mot in C.NATURES:¦[R] paramètres refusés : la consigne du relecteur"
"$C¦    if not 0 <= int(d.get(\"debats_min\", -1)) <= int(r[\"parcours\"][\"debats_max\"]):¦    if not 0 <= int(d.get(\"debats_min\", -1)):¦[R] paramètres refusés : plus de débats exigés"
"$C¦    if not isinstance(de, Mapping) or any(¦    if de is None and False and any(¦[R] paramètres refusés : documents entiers sans plafonds"
# [G8] relecteur
"$V¦        blocs.append(f\"[{lid_de.get(m.cle(), '?')}] MÉTIER {m.nom} — {m.statut} — prévu \"¦        blocs.append(f\"[{lid_de.get(m.cle(), '?')}] {m.nom} — {m.statut} — prévu \"¦[G8] le relecteur ne voit que la carte"
"$V¦            if coeur.noms_de(nom) & portes:¦            if False:¦[G8] remarques vérifiées"
"$V¦        if nature not in C.NATURES:¦        if False:¦[G8] remarques vérifiées"
"$V¦    rappel = (sum(i.trouvee for i in trouvees) / len(trouvees)) if trouvees else 0.0¦    rappel = 1.0¦[G8] un relecteur aveugle"
"$V¦        impossibles.append(C.MARCHE_NON_SOUTENU)¦        pass¦[G8] une nature qu'on ne peut injecter"
# [G4] deux passages
"$C¦        if x.decoupage != y.decoupage:¦        if False:¦[G4] un métier prévu autrement"
"$C¦    identique = (not seul_a and not seul_b and not differents and not a.non_classes() and not b.non_classes()¦    identique = (not differents and not a.non_classes() and not b.non_classes()¦[G4] une ligne propre en moins"
"$C¦    identique = (not seul_a and not seul_b and not differents and not a.non_classes() and not b.non_classes()¦    identique = (not seul_a and not seul_b and not differents¦[G4] une carte qui a un élément sans métier"
"$K¦        return coeur.forme(self.nom), coeur.forme(champs or self.marche)¦        return coeur.forme(self.nom), coeur.forme(self.marche)¦[G4] la même ligne recopiée avec une autre précision"
# [L4] ce qui est montré
"$P¦    passages = [p for p in passages if not (p.get(\"genre\") == genre_pages and \"coupe\" in p)]¦    pass¦[L4] une page produits n'est pas dans la synthèse"
"$P¦exclues=exclues, seulement=seulement, lignes_longues=longues)¦exclues=frozenset(), seulement=seulement, lignes_longues=longues)¦[L4] un document d'une source non admise"
"$P¦    seulement = None if documents_demandes is None else frozenset(documents_demandes) & pages_lues¦    seulement = None¦[L4] seules les pages qui répondent"
"$P¦        texte = ouverture(await K.lire_lignes(depot, e, l), pa)¦        texte = \"\"¦[L4] la section du rapport annuel est montrée"
"$P¦        if len(l.split()) < int(pa[\"ouverture_mots_min\"]) and gardees:¦        if False:¦[L4] le rapport annuel se lit par sa section"
"$P¦    passages.sort(key=lambda p: p.get(\"publie_le\") or \"\", reverse=True)¦    pass¦[L4] la synthèse va du plus récent"
"$P¦        longues = (genre_pages,) if coeur.genres_entiers(r).get(genre_pages, \"lignes_longues\") == \"lignes_longues\" else ()¦        longues = (genre_pages,)¦[L4] la même page en lecture « entier »"
"$R¦        exclues = frozenset(e for e, _, _ in non_admis)¦        exclues = frozenset()¦[L4] un document d'une source non admise"
"$R¦non montré : {a} ({m})\" for _, a, m in omis]¦non montré : {a} ({m})\" for _, a, m in ()]¦[L4] au-delà du plafond"
"$R¦                                                exclues=exclues, seulement=documents_demandes,¦                                                exclues=exclues,¦[L4] une page demandée est montrée"
"$R¦                                                lignes_longues=tuple(g for g, m in modes.items() if m == \"lignes_longues\"))¦                                                lignes_longues=tuple(modes))¦[L4] une page de produits (lecture « lignes_longues »)"
"$D¦\"ecartes\": ecartes,¦\"ecartes\": None,¦[L4] une source admise après coup"
"$D¦    methode[\"genres_entiers\"] = coeur.genres_entiers(r)¦    pass¦[L4] les genres lus en entier entrent"
"$C¦            for d in (r.get(\"dossier\") or {}).get(\"demandes\") or ()}¦            for d in _charge()[\"dossier\"][\"demandes\"]}¦[L4] sans demande de la carte"
"$C¦    return {str(d[\"genre\"]): str(d.get(\"lecture\") or \"entier\")¦    return {str(d[\"genre\"]): \"lignes_longues\"¦[L4] une page de produits (lecture « lignes_longues »)"
"$C¦    return {str(d[\"genre\"]): str(d.get(\"lecture\") or \"entier\")¦    return {str(d[\"genre\"]): \"entier\"¦[L4] une page de produits (lecture « lignes_longues »)"
"$KP¦    if lecture.get(\"tour_par_expression\"):¦    if False:¦[L4] au tour par expression"
"$KP¦            tour.append(((rangs[cle[0]], cle[0]), p))¦            tour.append(((cle[0], rangs[cle[0]]), p))¦[L4] au tour par expression"
"$KP¦    if lecture.get(\"tour_par_expression\"):¦    if True:¦[L4] sans tour (M5)"
"$J¦\"tour_par_expression\": true,¦\"tour_par_expression\": false,¦[L4] la carte lit au tour"
"$KP¦        texte, coupe = _garder(lignes, par_document, mots_min, toujours=l[\"genre\"] in lignes_longues)¦        texte, coupe = _garder(lignes, par_document, mots_min)¦[L4] une page de produits (lecture « lignes_longues »)"
"$KP¦    if len(texte) <= par_document and not toujours:¦    if len(texte) <= par_document:¦[L4] une page de produits (lecture « lignes_longues »)"
"$KP¦    docs.sort(key=lambda x: rang[x[2][\"genre\"]])   # tri stable : la date reste l'ordre dans un genre¦    pass¦[L4] l'ordre des demandes prime la date"
"$KP¦                  and (seulement is None or e in seulement)),¦                  ),¦[L4] une page demandée est montrée"
# [V] une carte 1.x se relit
"$S¦        if inconnus and not tolerant:¦        if inconnus:¦[V] le rangement relit une carte 1.x"
"$S¦        if inconnus and not tolerant:¦        if False:¦[V] une carte 1.x"
"$G¦    ancienne = S.majeure((ligne[\"carte\"] or {}).get(\"version_contrat\")) != S.majeure(C.VERSION_CONTRAT)¦    ancienne = False¦[V] le rangement relit une carte 1.x"
)
HOTE_SI_SANS_CONTENEUR=0
source "$(dirname "$0")/_negatif.sh"
run_mutations
