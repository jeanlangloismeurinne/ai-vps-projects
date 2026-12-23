#!/usr/bin/env bash
# TEST NÉGATIF de `check_recherche.py` — la recherche ciblée, contrat et cœur purs (M8 lot 1,
# `roadmap/V3/M8-recherche-ciblee.md`), au moins une mutation par garde, chacune exigeant exit≠0 + FAIL sur l'assert
# NOMMÉ + bilan atteint (harnais `_negatif.sh`).
#   bash checks/negatif_recherche.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_recherche.py"
CO="app/modules/recherche/coeur.py"
RF="app/modules/recherche/referentiel.json"
DO="app/modules/recherche/dossier.py"
DH="app/modules/recherche/dehors.py"
CT="app/modules/recherche/contrat.py"
MO="app/modules/recherche/modelisation.py"
AP="app/modules/recherche/approche.py"
GR="app/modules/recherche/grandeurs.py"
OG="app/modules/ordres/contrat.py"
OR="app/modules/ordres/referentiel.json"

mutations=(
# [L1] la couverture n'est plus vérifiée.
"$CO¦    exige(0 < float(p[\"couverture\"]) <= 1, \"perimetre.couverture hors de ]0, 1]\")¦    pass¦[L1] refusé : couverture nulle"
# [L1] le facteur de rupture n'est plus vérifié.
"$CO¦    exige(float(r[\"rupture\"][\"facteur\"]) > 1, \"rupture.facteur ≤ 1\")¦    pass¦[L1] refusé : facteur de rupture ≤ 1"
# [L1] une méthode inconnue passe.
"$CO¦        exige(mid in methodes, f\"passe_legere : méthode inconnue du classeur : {mid}\")¦        continue¦[L1] refusé : méthode inconnue"
# [L1] une unité sans bornes passe.
"$CO¦        exige(u in r[\"bornes\"][\"par_unite\"], f\"unité du classeur sans bornes : {u}\")¦        pass¦[L1] refusé : une unité du classeur sans bornes"
# [L2] le seuil de couverture lu à 50 %.
"$RF¦    \"couverture\": 0.9,¦    \"couverture\": 0.5,¦[L2] les lignes les plus lourdes d'abord (50 %, 25 %)"
# [L2] une part non publiée retenue sans ses sœurs.
"$CO¦    retenues = {cle for cle in lignes_revenu if groupe(cle) in groupes}¦    retenues = {cle for cle in lignes_revenu if cle in groupes or groupe(cle) == cle and groupe(cle) in groupes}¦[L2] une part non publiée vient avec ses sœurs"
# [L2] chaque part non publiée compte son parent (double compte).
"$CO¦        if groupe(cle) not in groupes:¦        if True:¦[L2] couverture : le parent d'une part non publiée compté une fois (93 %)"
# [L2] un débat ne fait plus entrer sa ligne.
"$CO¦        elif c.debats:¦        elif False:¦[L2] une hypothèse touchée par un débat entre quel que soit son poids"
# [L2] les coûts ne sont plus toujours dedans.
"$RF¦      \"cout\",¦      \"revenu\",¦[L2] coûts et société toujours dans le périmètre"
# [L2] les plateformes ne sont plus toujours dedans.
"$CO¦        elif lg is not None and lg.statut in statuts_toujours:¦        elif False:¦[L2] une plateforme (dépense) toujours dans le périmètre"
# [L2] le tri par poids perdu.
"$CO¦    dans.sort(key=rang)¦    pass¦[L2] le périmètre est trié par poids décroissant"
# [L3] la passe légère ignore la méthode.
"$CO¦            (legere if c.variable in legeres.get(lg.methode.id, ()) else attente).append(c)¦            legere.append(c)¦[L3] développement : les ventes au pic d'abord, le reste attend son poids"
# [L3] la passe légère d'un accord oubliée.
"$CO¦            (legere if c.variable in legeres.get(lg.methode.id, ()) else attente).append(c)¦            (legere if c.variable in legeres.get(\"lancement_et_pic\", ()) else attente).append(c)¦[L3] accord à conclure : marché et part visés d'abord, selon sa méthode"
# [L3] le poids provisoire n'est plus lu.
"$CO¦        elif c.poids is None and cle in prov:¦        elif False:¦[L3] relevée (300 pour un CA annuel de 1 040) : poids provisoire, la ligne entre au périmètre"
# [L3] le seuil du poids provisoire n'est plus appliqué.
"$CO¦            if prov[cle] >= part_min:¦            if True:¦[L3] sous le seuil (50 pour 1 040) : hors du périmètre"
# [L3] le poids provisoire ne range plus la ligne.
"$CO¦        return -(c.poids if c.poids is not None else prov.get(_cle(c.ligne), 0.0))¦        return -(c.poids if c.poids is not None else 0.0)¦[L3] le poids provisoire range la ligne parmi les autres"
# [L4] la fourchette n'est plus vérifiée.
"$CO¦            if not v.bas <= v.central <= v.haut:¦            if False:¦[L4] fourchette inversée"
# [L4] la borne haute n'est plus lue.
"$CO¦            if (lo is not None and v.bas < lo) or (hi is not None and v.haut > hi):¦            if (lo is not None and v.bas < lo):¦[L4] une part au-delà de 100 %"
# [L4] la borne basse n'est plus lue.
"$CO¦            if (lo is not None and v.bas < lo) or (hi is not None and v.haut > hi):¦            if (hi is not None and v.haut > hi):¦[L4] un marché négatif"
# [L4] les colonnes ne sont plus confrontées à la commande.
"$CO¦        if set(rendues) != attendues or len(rendues) != len(set(rendues)):¦        if False:¦[L4] des colonnes commandées manquent"
# [L4] une valeur sans pièce passe.
"$CO¦        if not fiche.pieces:¦        if False:¦[L4] une valeur sans pièce"
# [L4] l'extrait n'est plus exigé.
"$CO¦        if not p.document.strip() or not p.extrait.strip():¦        if not p.document.strip():¦[L4] une pièce sans extrait cité"
# [L4] le cabinet n'est plus exigé.
"$CO¦        if p.rang == C.CABINET_CITE and (not p.cabinet.strip() or not p.date.strip()):¦        if p.rang == C.CABINET_CITE and not p.date.strip():¦[L4] le chiffre d'un cabinet sans le cabinet nommé"
# [L4] le cabinet cité refusé d'office.
"$CO¦        if p.rang not in C.RANGS_DE_SOURCE:¦        if p.rang not in C.RANGS_DE_SOURCE or p.rang == C.CABINET_CITE:¦[L4] le chiffre d'un cabinet cité, nommé et daté, est admis (arbitrage n° 4)"
# [L4] la méthode d'une estimation n'est plus exigée.
"$CO¦        if fiche.sort == C.ESTIMEE and not fiche.methode.strip():¦        if False:¦[L4] une estimation sans méthode nommée"
# [L4] les recherches ne sont plus exigées.
"$CO¦    if not fiche.recherches:¦    if False:¦[L4] introuvable sans recherche nommée (I5)"
# [L4] le dehors sans le dossier passe.
"$CO¦    if C.DEHORS in lieux and (C.DOSSIER not in lieux or lieux.index(C.DOSSIER) > lieux.index(C.DEHORS)):¦    if C.DEHORS in lieux and C.DOSSIER in lieux and lieux.index(C.DOSSIER) > lieux.index(C.DEHORS):¦[L4] cherché au dehors sans le dossier (I6)"
# [L4] l'ordre dossier / dehors n'est plus vérifié.
"$CO¦    if C.DEHORS in lieux and (C.DOSSIER not in lieux or lieux.index(C.DOSSIER) > lieux.index(C.DEHORS)):¦    if C.DEHORS in lieux and C.DOSSIER not in lieux:¦[L4] cherché au dehors avant le dossier (I6)"
# [L4] l'ordre exigé à l'envers (faux rouge : le bon ordre refusé).
"$CO¦    if C.DEHORS in lieux and (C.DOSSIER not in lieux or lieux.index(C.DOSSIER) > lieux.index(C.DEHORS)):¦    if C.DEHORS in lieux:¦[L4] le dossier puis le dehors : admis"
# [L4] une hypothèse non commandée passe.
"$CO¦    if cmd is None:¦    if False:¦[L4] une hypothèse non commandée"
# [L4] déjà au dossier sans pièce passe.
"$CO¦    if fiche.sort == C.DEJA_AU_DOSSIER and not fiche.pieces:¦    if False:¦[L4] déjà au dossier sans la pièce qui y était"
# [L5] la rupture n'est plus vérifiée sur la fiche directe.
"$CO¦                s += _rupture(classeur, fiche.ligne, v.central, r)¦                pass¦[L5] un chiffre d'affaires × 10 : rupture avec le publié signalée"
# [L5] la rupture à la baisse n'est plus vue.
"$CO¦    if central > f * max(passe) or central < min(passe) / f:¦    if central > f * max(passe):¦[L5] un chiffre d'affaires ÷ 10 : rupture avec le publié signalée"
# [L5] le facteur de rupture desserré.
"$RF¦    \"facteur\": 3.0,¦    \"facteur\": 30.0,¦[L5] un chiffre d'affaires × 10 : rupture avec le publié signalée"
# [L5] le facteur de rupture trop serré (faux rouge).
"$RF¦    \"facteur\": 3.0,¦    \"facteur\": 1.05,¦[L5] un chiffre d'affaires plausible : aucun signal"
# [L5] la divergence de deux méthodes n'est plus vue.
"$CO¦                if max(abs(v1), abs(autre)) / min(abs(v1), abs(autre)) - 1 > ecart_max:¦                if False:¦[L5] deux méthodes qui divergent de plus de 25 %"
# [L5] l'écart de triangulation trop serré (faux rouge).
"$RF¦    \"ecart_max\": 0.25¦    \"ecart_max\": 0.01¦[L5] deux méthodes proches : aucun signal"
# [L5] la rupture d'un produit n'est plus portée sur ses moteurs.
"$CO¦                signaux[(cle, m)] += [x for x in rup if x not in signaux[(cle, m)]]¦                pass¦[L5] une feuille × 10 : la rupture signalée sur chaque moteur du produit"
# [L6] le produit des moteurs n'est plus calculé.
"$CO¦        if produit and len(trios) == len(produit):¦        if False:¦[L6] année 1 = 700 + 300 + 50 + 50 + 50 = 1 150, dans la fourchette du consensus 1 000 – 1 200"
# [L6] la fourchette du consensus n'est plus confrontée.
"$CO¦        if lo <= total[1] <= hi:¦        if True:¦[L6] année 1 hors de la fourchette : écart à justifier"
# [L6] la couverture minimale n'est plus exigée.
"$CO¦    elif not calc or couverture < float(r[\"repere\"][\"couverture_min\"]) - 1e-12:¦    elif not calc:¦[L6] lignes calculées sous 90 % du CA : partiel, les lignes manquantes nommées, jamais tranché"
# [L6] une part non publiée comptée sans ses sœurs.
"$CO¦            if all(s in calc for s in soeurs):¦            if True:¦[L6] lignes calculées sous 90 % du CA : partiel, les lignes manquantes nommées, jamais tranché"
# [L6] sans repère pris pour partiel.
"$CO¦    if consensus is None and prevision is None:¦    if False:¦[L6] ni consensus ni prévision : sans repère, dit"
# [L6] la prévision rendue par la recherche ignorée.
"$CO¦    f = fiches.get((ligne, variable))¦    f = None¦[L6] sans consensus : la prévision de la direction rendue par la recherche sert de repère"
# [L7] tout entre seul (plus d'exception).
"$CO¦        traitements.append(C.Traitement(fiche=f, issue=C.EXCEPTION if sig else C.ENTREE_SEULE,¦        traitements.append(C.Traitement(fiche=f, issue=C.ENTREE_SEULE,¦[L7] une estimation : exception"
# [L7] une estimation entre seule.
"$CO¦            sig.append(f\"estimation par la méthode « {f.methode} », sans source directe\")¦            pass¦[L7] une estimation : exception"
# [L7] introuvable sans sa méthode de rechange dite.
"$CO¦            sig.append(\"introuvable\" + (f\" : méthode de rechange proposée « {f.methode_proposee} »\"¦            sig.append(\"introuvable\" + (f\"\"¦[L7] introuvable : exception, la méthode de rechange dite"
# [L7] déjà au dossier entre seul.
"$CO¦            sig.append(\"la pièce était déjà au dossier : défaut de rangement renvoyé à M3\")¦            pass¦[L7] déjà au dossier : exception, défaut de rangement renvoyé à M3"
# [L7] le hors commande n'est plus refusé.
"$CO¦        if sig and sig[0].startswith((\"hors commande\", \"sort inconnu\")):¦        if False:¦[L7] refusée : hors commande"
# [L7] le périmètre n'est plus tenu.
"$CO¦        elif k not in autorisees:¦        elif False:¦[L7] refusée : hors du périmètre du passage (le plafond tient)"
# [L7] une seconde fiche remplace la première.
"$CO¦        elif k in retenues:¦        elif False:¦[L7] refusée : une seconde fiche pour la même hypothèse"
# [L7] les repères parmi les moteurs.
"$CO¦    candidats = [t for t in traitements if t.fiche.ligne != repere_ligne]¦    candidats = list(traitements)¦[L7] les cinq moteurs les plus lourds, sans les repères"
# [L7] les moteurs non triés par poids.
"$CO¦    candidats.sort(key=lambda t: (-(t.poids or 0.0), ordre.get((t.fiche.ligne, t.fiche.variable), 0)))¦    candidats.sort(key=lambda t: ordre.get((t.fiche.ligne, t.fiche.variable), 0), reverse=True)¦[L7] les cinq moteurs les plus lourds, sans les repères"
# [L7] le sondage pris parmi les moteurs.
"$CO¦    pool = sorted((t for t in entrees if (t.fiche.ligne, t.fiche.variable) not in ids_moteurs),¦    pool = sorted((t for t in entrees),¦[L7] sondage : trois entrées seules, hors des moteurs"
# [L7] le sondage pris parmi les exceptions aussi.
"$CO¦    pool = sorted((t for t in entrees if (t.fiche.ligne, t.fiche.variable) not in ids_moteurs),¦    pool = sorted((t for t in traitements if (t.fiche.ligne, t.fiche.variable) not in ids_moteurs),¦[L7] sondage : trois entrées seules, hors des moteurs"
# [L7] le sondage suit l'ordre des fiches.
"$CO¦                  key=lambda t: _tirage(graine, t.fiche))¦                  key=lambda t: 0)¦[L7] le sondage ne dépend pas de l'ordre des fiches"
# [L7] le sondage ignore la graine.
"$CO¦    return hashlib.sha256(f\"{graine}|{f.ligne[0]}|{f.ligne[1]}|{f.variable}\".encode()).hexdigest()¦    return hashlib.sha256(f\"{f.ligne[0]}|{f.ligne[1]}|{f.variable}\".encode()).hexdigest()¦[L7] le sondage change avec la graine du passage (tiré, pas choisi)"
# [L7] ce qui reste sans réponse n'est plus listé.
"$CO¦    sans = tuple(c for c in (*per.dans, *per.passe_legere) if (_cle(c.ligne), c.variable) not in repondues)¦    sans = tuple(c for c in per.dans if (_cle(c.ligne), c.variable) not in repondues)¦[L7] la passe légère sans réponse est listée"
# [L8] le consensus du classeur n'est plus lu.
"$CO¦        cs = classeur.case(ligne, variable, c)¦        cs = None¦[L8] NVDA : le consensus de l'année 1 lu comme repère (406,9 / 423,6 / 433,3 Md\$)"
# [L9] lot 2 — la chemise ne met plus le dernier de chaque genre d'abord.
"$DO¦    return premiers + [x for x in tries if x not in premiers]¦    return tries¦[L9] chemise : le dernier document de chaque genre d'abord"
# [L9] lignes non numérotées.
"$DO¦[f\"L{n}: {l}\" for n, l in enumerate(lignes, 1)]¦list(lignes)¦[L9] chemise : documents entiers, lignes numérotées"
# [L9] un document trop long est coupé au lieu d'être omis.
"$DO¦        if total + len(bloc) > plafond:¦        if False:¦[L9] plafond de la chemise : jamais un document coupé, chaque omis nommé"
# [L9] le chiffre n'est plus cherché dans la phrase.
"$DO¦    return n[0] if n[0] in _nombres(phrase) else None¦    return n[0]¦[L9] un chiffre absent de la phrase citée est refusé"
# [L9] l'échelle n'est plus confrontée à l'unité.
"$DO¦    if en_pourcent != (echelle == \"pourcent\"):¦    if False:¦[L9] une échelle contraire à l'unité est refusée"
# [L9] une citation refusée par M3 passe quand même (la phrase proposée gardée).
"$DO¦        return f\"citation refusée par la base de connaissance ({doc.id}) — {exc}\"¦        return n, C.Piece(document=doc.empreinte, extrait=phrase, rang=rang)¦[L9] une paraphrase est refusée par M3"
# [L9] le document montré n'est plus exigé.
"$DO¦    if doc is None:¦    if doc is None and False:¦[L9] un document non montré est refusé"
# [L9] un « pas au dossier » sans recherche accepté.
"$DO¦        if not rf:¦        if False:¦[L9] « pas au dossier » sans recherche nommée : refusé"
# [L9] le plus ou moins publié ignoré (écart du référentiel à la place).
"$DO¦        elif isinstance(v.get(\"plus_ou_moins\"), Mapping):¦        elif False:¦[L9] prévision : 280,0 M\$ ± 2 % publiés"
# [L9] l'écart d'un chiffre seul pris au rang « société » pour tous.
"$DO¦    e = d[\"ecart_d_un_chiffre_seul\"][rang]¦    e = d[\"ecart_d_un_chiffre_seul\"][\"societe\"]¦[L9] cabinet cité : nommé, daté"
# [L9] la fourchette seule prend le bas pour central.
"$DO¦                central, p_c, extra, methode = (bas + haut) / 2, p_b, [p_h], \"milieu de la fourchette publiée\"¦                central, p_c, extra, methode = bas, p_b, [p_h], \"milieu de la fourchette publiée\"¦[L9] fourchette seule : bas et haut cités, le milieu par le code"
# [L9] une colonne non commandée acceptée.
"$DO¦        if col not in c.colonnes:¦        if False:¦[L9] une colonne non commandée est refusée"
# [L9] une hypothèse inconnue avale la réponse.
"$DO¦                refus.append(f\"{nom} : hypothèse inconnue {hid!r} dans la réponse\")¦                pass¦[L9] une hypothèse inconnue de la réponse est refusée"
# [L9] la dépense d'un échec n'est plus comptée.
"$DO¦            depense += cout¦            pass¦[L9] une lecture en échec"
# [L9] le plafond ne coupe plus.
"$DO¦        if appels and depense + derniere > plafond:¦        if False:¦[L9] plafond : la lecture suivante n'est pas faite"
# [L9] une lecture pour tout (plus de groupe par ligne).
"$DO¦        par.setdefault(c.ligne, []).append(c)¦        par.setdefault((\"tout\", \"\"), []).append(c)¦[L9] une lecture par ligne"
# [L1] l'écart par rang n'est plus validé.
"$CO¦    exige(set(e1) == set(C.RANGS_DE_SOURCE) and all(¦    exige(True or set(e1) == set(C.RANGS_DE_SOURCE) and all(¦[L1] refusé : dossier — un écart manquant"
# [L1] un écart en nombre seul (symétrique, ancienne forme) passe.
"$CO¦        isinstance(x, Mapping) and set(x) == {\"bas\", \"haut\"} and all(0 < float(y) < 1 for y in x.values())¦        all(0 < float(y) < 1 for y in (x.values() if isinstance(x, Mapping) else [x]))¦[L1] refusé : écart d'un rang symétrique en nombre seul"
# [L1] une variable inconnue dans l'écart par consensus passe.
"$CO¦    exige(isinstance(ec.get(\"variables\"), list) and set(ec[\"variables\"]) <= set(variables),¦    exige(True,¦[L1] refusé : écart par consensus : variable inconnue"
# [L1] la cassure n'est plus validée.
"$CO¦    exige(float(pt[\"cassure\"]) > 1, \"pente.cassure ≤ 1\")¦    pass¦[L1] refusé : pente.cassure ≤ 1"
# [L1] un long terme hors de la méthode passe.
"$CO¦        exige(mid in mc and lt in (mc[mid].get(\"convergence\") or []),¦        exige(mid in mc,¦[L1] refusé : pente : long terme hors de la méthode"
# [L10] la pente atteint le long terme en année 5 au lieu de l'année 10.
"$CO¦            t = (rang[col] - rang[premiere]) / (n - rang[premiere])¦            t = (rang[col] - rang[premiere]) / (5 - rang[premiere])¦[L10] pente : A2-A5"
# [L10] la pente remplace une année publiée.
"$CO¦        manquantes = [col for col in cmd.colonnes if f.valeur(col) is None and col in rang]¦        manquantes = [col for col in cmd.colonnes if col in rang and col != \"A1\"]¦[L10] (a) une année publiée"
# [L10] la pièce du long terme perdue.
"$CO¦        pieces = tuple(dict.fromkeys(list(f.pieces) + list(g.pieces)))  # type: ignore[union-attr]¦        pieces = f.pieces¦[L10] la pente est nommée et porte les pièces"
# [L10] une pente sans long terme.
"$CO¦        if v1 is None or lt is None:¦        if v1 is None:¦[L10] sans niveau de long terme : aucune pente"
# [L10] un débat n'arrête plus la pente.
"$CO¦    if debats:¦    if False:¦[L10] (c) une ligne touchée par un débat"
# [L10] une cassure n'arrête plus la pente.
"$CO¦    if len(passe) >= 2 and max(passe) >= f * min(passe):¦    if False:¦[L10] (b) cassure dans l'historique"
# [L10] le calendrier propre n'est plus signalé.
"$CO¦        if k in propres:¦        if False:¦[L10] le calendrier propre est une exception"
# [L10] la synthèse n'applique plus la pente.
"$CO¦    fiches, propres = pente(classeur, fiches, ref=r)¦    propres = {}¦[L10] la ligne complétée par la pente entre seule"
# [L10] le consensus n'est plus lu.
"$DO¦    if variable in (d.get(\"ecart_par_consensus\") or {}).get(\"variables\", ()):¦    if False:¦[L10] chiffre d'affaires seul"
# [L10] l'écart du cabinet redevient symétrique.
"$DO¦    e_bas, e_haut = float(e[\"bas\"]), float(e[\"haut\"])¦    e_bas, e_haut = float(e[\"haut\"]), float(e[\"haut\"])¦[L10] chiffre d'un cabinet seul"
# [L9] la durée de la période n'est plus confrontée.
"$DO¦    if duree != int(attendus):¦    if False:¦[L9] le chiffre d'un trimestre n'est pas celui d'une année"
# [L9] la fin de la période n'est plus confrontée.
"$DO¦    if ecart > int(regle[\"jours_d_ecart\"]):¦    if False:¦[L9] le chiffre d'une autre année"
# [L9] la période n'est plus vérifiée du tout.
"$DO¦        if hors:¦        if False:¦[L9] le chiffre d'un trimestre n'est pas celui d'une année"
# [L9] la question ne date plus l'exercice.
"$DO¦    if col.genre in (m7.EXERCICE, m7.PROJECTION) and col.fin:¦    if False:¦[L9] la question nomme un exercice par l'année où il se termine"

# [L11] (lot 3) la recherche au dehors.
# I6 : une fiche déjà cherchée au dehors repart.
"$DH¦        if not f.recherches or any(x.lieu != C.DOSSIER for x in f.recherches):¦        if not f.recherches:¦[L11] I6 : au dehors, seulement"
# une variable hors de la liste part au dehors.
"$DH¦        if f.sort != C.INTROUVABLE or f.variable not in dh[\"variables\"]:¦        if f.sort != C.INTROUVABLE:¦[L11] I6 : au dehors, seulement"
# la proposition de la lecture n'est plus prise.
"$DH¦        if dh[\"sujet_propose\"] and f.sujet_au_dehors:¦        if False:¦[L11] les mots proposés par la lecture du dossier d'abord"
# une proposition trop longue n'est plus écartée.
"$DH¦    if mots_max is not None and len(mots) > mots_max:¦    if False:¦[L11] la règle de la collecte"
# le plafond d'un autre genre appliqué au web ouvert.
"$DH¦        mots_max = m2.sujet_mots_max(str(regle[\"genre\"]))¦        mots_max = 8¦[L11] les mots proposés par la lecture du dossier d'abord"
# le plafond du genre ignoré.
"$DH¦    if mots_max is not None:¦    if False:¦[L11] une ligne de la société ne nomme aucun marché"
# l'interrupteur n'est plus lu.
"$DH¦        if dh[\"sujet_propose\"] and f.sujet_au_dehors:¦        if f.sujet_au_dehors:¦[L11] interrupteur coupé"
# une ligne de la société nomme son libellé.
"$DH¦    if ligne[0].startswith(\"#\"):¦    if False:¦[L11] une ligne de la société ne nomme aucun marché"
# les termes sont raccourcis au lieu du nom.
"$DH¦        nom = nom[: max(0, mots_max - len(t))]¦        t = t[: max(0, mots_max - len(nom))]¦[L11] une ligne de la société ne nomme aucun marché"
# le genre au dehors de la proposition n'est plus vérifié.
"$CO¦    exige(ga is not None and bool(ga.get(\"sujet_obligatoire\")),¦    exige(True,¦[L1] refusé : approche : genre au dehors"
# des termes vides admis.
"$CO¦        exige(len(str(x.get(\"termes\", \"\")).split()) > 0 and (mots_max is None¦        exige(True and (mots_max is None¦[L1] refusé : dehors : termes vides"
# l'ancienneté n'est plus appliquée.
"$DH¦    date_min = depuis(le, int(dh[\"anciennete_mois\"]))¦    date_min = depuis(le, 0)¦[L11] une publication de plus de 18 mois"
# une source non admise est montrée.
"$DH¦        exclues = frozenset(e for e, _, _ in non_admis)¦        exclues = frozenset()¦[L11] chemise : les documents rapportés"
# la consigne passe avant les documents.
"$DH¦        depot, classeur, a_lire, modele=modele, docs=docs, debut=debut,¦        depot, classeur, a_lire, modele=modele, docs=docs, debut=str(dh[\"consigne\"]) + ch.texte,¦[L11] une lecture par ligne qui a des documents"
# le rang du tiers publié n'est plus reconnu.
"$DH¦        if E.page_investisseurs(doc.adresse):¦        if False:¦[L11] le rang de chaque source par le code"
# un lieu de la fiche n'est plus la société.
"$DH¦            if q.admise and q.source in lieux:¦            if False:¦[L11] un lieu de la fiche est la société"
# le cabinet n'est plus cherché dans la phrase.
"$DH¦        if _plat(cab) not in _plat(phrase):¦        if False:¦[L11] un cabinet qui n'est pas nommé dans la phrase citée"
# un chiffre sans cabinet passe.
"$DH¦        if not any(ch.isalpha() for ch in cab):¦        if False:¦[L11] un chiffre de presse sans cabinet"
# l'écart de dates n'est plus dit au modèle.
"$DH¦    consigne = str(dh[\"consigne\"]).replace(\"{jours_d_ecart}\", str(r[\"dossier\"][\"periode\"][\"jours_d_ecart\"]))¦    consigne = str(dh[\"consigne\"])¦[L11] la consigne dit au modèle l'écart de dates"
# I7 : un document déjà au dossier n'est plus nommé comme tel.
"$DH¦    if manquants:¦    if False:¦[L11] I7 : un document rapporté que le dossier avait déjà"
# la recherche du dossier n'est plus portée par la fiche du dehors.
"$DH¦        fiches.append(replace(f, recherches=du_dossier[h].recherches + (cherche[h],) + f.recherches))¦        fiches.append(replace(f, recherches=(cherche[h],) + f.recherches))¦[L11] une fiche du dehors porte la recherche du dossier"
# rien rapporté : la recherche du dehors n'est pas nommée.
"$DH¦                                      recherches=du_dossier[h].recherches + (rf,),¦                                      recherches=du_dossier[h].recherches,¦[L11] I5 : rien rapporté"
# rien rapporté : la lecture est faite quand même.
"$DH¦            if vus:¦            if True:¦[L11] I5 : rien rapporté"
# la fusion des fiches du passage ignore le dehors.
"$CT¦    return tuple(remplacees.get((f.ligne, f.variable), f) for f in lecture.fiches)¦    return lecture.fiches¦[L11] les fiches du passage"
# la lecture du dossier oublie les mots proposés.
"$DO¦                           sujet_au_dehors=\" \".join(str(h.get(\"au_dehors\") or \"\").split())), []¦                           ), []¦[L11] la lecture du dossier garde les mots proposés"
# [L1] (lot 3) un genre sans sujet obligatoire passe.
"$CO¦        exige(g is not None and bool(g.get(\"sujet_obligatoire\")),¦        exige(g is not None,¦[L1] refusé : dehors : genre sans sujet obligatoire"
# ── [L12] lot 4 : approcher ce qu'on ne trouve pas ──
"$MO¦                trio = [trio[0] * v.bas * f, trio[1] * v.central * f, trio[2] * v.haut * f]¦                trio = [trio[0] * v.bas, trio[1] * v.central, trio[2] * v.haut]¦[L12] une grandeur introuvable approchée par le produit"
"$MO¦    elif _somme(dims) != cible:¦    elif False:¦[L12] des unités qui ne se composent pas"
"$MO¦        manques.append(f\"{ou} : unités incompatibles, aucune valeur calculée\")¦        pass¦[L12] des unités qui ne se composent pas"
"$MO¦    if profondeur > pmax:¦    if False:¦[L12] un troisième étage dépasse la profondeur"
"$MO¦    pmax = int(mr[\"profondeur_max\"])¦    pmax = 2¦[L12] la profondeur se lit au référentiel"
"$MO¦            sous = _evaluer(ing.modelisation, u[0], colonnes, profondeur + 1, r)¦            sous = _evaluer(ing.modelisation, u[0], colonnes, profondeur, r)¦[L12] un troisième étage dépasse la profondeur"
"$MO¦            manques.append(f\"{oi} : introuvable — \" + (¦            signaux.append(f\"{oi} : introuvable — \" + (¦[L12] un ingrédient introuvable avant la profondeur maximale"
"$MO¦                \"à modéliser\" if profondeur < pmax else¦                \"à modéliser\" if True else¦[L12] introuvable à la profondeur maximale"
"$MO¦            if profondeur < pmax and ing.methode == C.METHODE_CLASSE:¦            if False:¦[L12] une classe de référence avant la profondeur maximale"
"$MO¦            if profondeur < pmax and ing.methode == C.METHODE_CLASSE:¦            if ing.methode == C.METHODE_CLASSE:¦[L12] une classe de référence à la profondeur maximale passe"
"$MO¦    if cible is None:¦    if False:¦[L12] une variable sans dimension"
"$MO¦    if len(m.ingredients) < int(mr[\"ingredients_min\"]):¦    if False:¦[L12] une modélisation décompose"
"$MO¦        manques.append(f\"{ou} : une unité inconnue empêche le calcul\")¦        pass¦[L12] une unité hors de la liste fermée"
"$MO¦        if not ing.pieces:¦        if False:¦[L12] un ingrédient trouvé sans pièce"
"$MO¦                v = vals.get(col) or vals.get(\"\")¦                v = vals.get(col) or vals.get(\"\") or next(iter(vals.values()))¦[L12] une colonne qu'un ingrédient ne couvre pas"
"$MO¦            pieces += list(sous.pieces)¦            pass¦[L12] la fiche porte les pièces"
"$CO¦        s += list(M.signaux_de_modelisation(fiche, classeur, r))¦        pass¦[L12] verifier rejoue une modélisation"
"$MO¦        elif {v.colonne: (v.bas, v.central, v.haut) for v in fiche.valeurs} != {¦        elif False and {¦[L12] des valeurs autres que celles du code"
"$MO¦    qb, qc, qh = (float(q) for q in cr[\"quantiles\"])¦    qb, qc, qh = 0.5, 0.5, 0.5¦[L12] classe de référence : quartiles"
"$MO¦            gardees.setdefault(_plat(o.nom), o)¦            gardees.setdefault(o.nom, o)¦[L12] classe de référence : quartiles"
"$MO¦    if n < int(cr[\"cas_min\"]):¦    if n < 1:¦[L12] une classe de référence trop petite"
"$MO¦            retenus.append(role)¦            pass¦[L12] clé : assiette × intensité"
"$MO¦        if not rr[\"raffinement\"]:¦        if False:¦[L12] raffinement débrayé"
"$MO¦    if len(sources) != 1:¦    if False:¦[L12] un raffinement de deux sources différentes"
"$MO¦    if any(f is None for f in facteurs):¦    if False:¦[L12] clé simple incomplète"
"$MO¦        if _commande_de(classeur, lg, reuni.variable) is None:¦        if False:¦[L12] une ligne qui ne commande pas la variable"
"$MO¦    cle = tuple((lg, w / total) for lg, w in zip(lignes, poids))¦    cle = tuple((lg, w / 1000) for lg, w in zip(lignes, poids))¦[L12] clé : assiette × intensité"
"$MO¦        valeurs.append(C.Valeur(colonne=col, bas=min(xs), central=sum(xs) / len(xs), haut=max(xs)))¦        valeurs.append(C.Valeur(colonne=col, bas=min(xs), central=(min(xs) + max(xs)) / 2, haut=max(xs)))¦[L12] consensus reconstitué : bas, moyenne, haut"
"$MO¦        if age > mmax:¦        if False:¦[L12] écartées et nommées"
"$MO¦            vieille, neuve = sorted((gardees[k], p), key=lambda x: x.date)¦            neuve, vieille = sorted((gardees[k], p), key=lambda x: x.date)¦[L12] consensus reconstitué : bas, moyenne, haut"
"$MO¦        if len(ps) < nmin:¦        if False:¦[L12] sous trois courtiers"
"$MO¦    nmin, mmax = int(cr[\"courtiers_min\"]), float(cr[\"mois_max\"])¦    nmin, mmax = 3, float(cr[\"mois_max\"])¦[L12] le minimum de courtiers se lit au référentiel"
"$MO¦    if not introuvables:¦    if False:¦[L12] rechange sans hypothèse introuvable"
"$MO¦    if not sorts or sorts[0].sort != m7.APPLIQUE:¦    if not sorts:¦[L12] rechange vers une méthode inconnue"
"$MO¦    if moteurs and moteurs <= introuvables:¦    if False:¦[L12] rechange vers une méthode dont tous les moteurs"
"$MO¦    if len(motif.strip()) < int(rk[\"gestes\"][\"motif_min\"]):¦    if False:¦[L12] rechange sans motif suffisant"
"$CO¦    exige(int(mo[\"profondeur_max\"]) >= 1, \"modelisation.profondeur_max < 1\")¦    pass¦[L1] refusé : modelisation.profondeur_max < 1"
"$CO¦        exige(variables[v].get(\"dimension\") is None,¦        exige(True,¦[L1] refusé : modelisation : dimension en double avec M7"
"$CO¦              and float(x.get(\"facteur\", 0)) > 0, f\"modelisation.unites : {u} — dimension entière et facteur > 0\")¦              , f\"modelisation.unites : {u} — dimension entière et facteur > 0\")¦[L1] refusé : modelisation : facteur nul"
"$CO¦    exige(int(cs[\"courtiers_min\"]) >= 2 and float(cs[\"mois_max\"]) > 0,¦    exige(float(cs[\"mois_max\"]) > 0,¦[L1] refusé : consensus : un seul courtier"
# [L13] lot 4b-1 : la proposition par le modèle.
"$AP¦    intro = {(tuple(f.ligne), f.variable) for f in fiches if f.sort == C.INTROUVABLE and f.modelisation is None}¦    intro = {(tuple(f.ligne), f.variable) for f in fiches}¦[L13] carte coupée"
"$AP¦        message = chemise_.texte + ¦        message = \"x\" + ¦[L13] une proposition par ligne"
"$AP¦        \"ingredients_au_plus\": int(r[\"modelisation\"][\"ingredients_max\"]),¦        \"ingredients_au_plus\": int(r[\"modelisation\"][\"ingredients_max\"]), \"mots_de_recherche_au_plus\": 8,¦[L13] la question porte"
"$AP¦        if signaux:¦        if False:¦[L13] des unités qui ne se composent pas"
"$AP¦            signaux.append(f\"« {nom} » : l'ingrédient est la grandeur visée elle-même\")¦            pass¦[L13] un ingrédient qui est la grandeur visée"
"$AP¦        if pq:¦        if False:¦[L13] des mots de recherche que la collecte refuserait"
"$AP¦        if hid not in hyps:¦        if False:¦[L13] une hypothèse inventée"
"$AP¦                sans_voie.append((tuple(c.ligne), c.variable, f\"aucune décomposition proposée : {motif}\"))¦                pass¦[L13] sans voie"
"$AP¦        if appels and depense + derniere > plafond:¦        if False:¦[L13] plafond"
"$AP¦            depense += cout¦            pass¦[L13] une proposition en échec"
"$MO¦            manques.append(f\"{oi} : à chercher\")¦            pass¦[L13] un ingrédient « à chercher » est un manque"
"$MO¦            if not ing.au_dehors.strip() and not ing.complete_par_le_code:¦            if False:¦[L13] un ingrédient « à chercher » est un manque"
"$CO¦    exige(str(ap.get(\"modele\", \"\")).strip() != \"\" and str(ap.get(\"consigne\", \"\")).strip() != \"\",¦    exige(True,¦[L1] refusé : approche sans consigne"
"$AP¦        if refusees and ap[\"renvoi\"]:¦        if False:¦[L13] une proposition refusée est renvoyée"
"$AP¦if hid not in hyps2] + ¦if True] + ¦[L13] corrigée au renvoi"
"$AP¦                    g, sv = g + g2, sv + sv2¦                    pass¦[L13] corrigée au renvoi"
"$AP¦            if depense + derniere > plafond:¦            if False:¦[L13] plafond"
"$AP¦                         [f\"(renvoi) {x}\" for x in rf2]¦                         []¦[L13] encore fautive au renvoi"
"$CO¦    exige(isinstance(ap.get(\"renvoi\"), bool), \"approche.renvoi : vrai ou faux\")¦    pass¦[L1] refusé : approche.renvoi"
"$AP¦    return tuple(c.ligne) == tuple(r[\"repere\"][\"ligne\"])¦    return False¦[L13] un repère"
"$AP¦        return C.COMPARABLES, \"sans dimension : \" + _MOTIFS[C.COMPARABLES]¦        return C.DECOMPOSER, \"\"¦[L13] une grandeur sans dimension"
"$AP¦        refus.append(f\"{nom} : méthode de rechange proposée — la méthode de la ligne est fixée par le code\")¦        pass¦[L13] une méthode de rechange proposée est refusée"
"$AP¦    sort = str(pb[\"a_defaut\"].get(c.variable, C.DECOMPOSER)) if pb[\"actif\"] else C.DECOMPOSER¦    sort = C.DECOMPOSER¦[L14] seules les grandeurs"
"$AP¦    sort = str(pb[\"a_defaut\"].get(c.variable, C.DECOMPOSER)) if pb[\"actif\"] else C.DECOMPOSER¦    sort = str(pb[\"a_defaut\"].get(c.variable, C.DECOMPOSER))¦[L13] carte coupée"
"$AP¦    sort = str(pb[\"a_defaut\"].get(c.variable, C.DECOMPOSER)) if pb[\"actif\"] else C.DECOMPOSER¦    sort = str(pb[\"a_defaut\"].get(c.variable, C.HISTORIQUE)) if pb[\"actif\"] else C.DECOMPOSER¦[L14] une grandeur absente de la carte"
"$AP¦        if sort_a_defaut(c, r)[0] == C.DECOMPOSER:¦        if True:¦[L14] seules les grandeurs"
"$AP¦        if sort != C.DECOMPOSER:¦        if sort not in (C.DECOMPOSER, C.HISTORIQUE):¦[L14] une part de coût"
"$AP¦    if _est_repere(c, r):¦    if False:¦[L13] un repère"
"$AP¦    return C.Approche(emetteur=classeur.emetteur, fiches=tuple(gardees), suites=suites(classeur, fiches, ref=r),¦    return C.Approche(emetteur=classeur.emetteur, fiches=tuple(gardees), suites=(),¦[L14] la proposition"
"$AP¦        \"deja_publie_pour_la_ligne\": deja_publie(classeur, a.ligne),¦        \"deja_publie_pour_la_ligne\": [],¦[L13] la question porte l'historique"
"$DO¦    cases.sort(key=lambda x: (publiees[x.colonne].fin or \"\", publiees[x.colonne].debut or \"\"), reverse=True)¦    pass¦[L13] l'historique publié d'une ligne"
"$DO¦    return [f\"{x.variable} · {_periode(classeur, x.colonne)} : {x.central:,.6g}\" for x in cases[:n]]¦    return [f\"{x.variable} · {_periode(classeur, x.colonne)} : {x.central:,.6g}\" for x in cases]¦[L13] l'historique publié d'une ligne"
"$CO¦    exige(\"publiabilite\" in r, \"section absente : publiabilite\")¦    pass¦[L1] refusé : publiabilite absente"
"$CO¦    exige(isinstance(pb.get(\"actif\"), bool), \"publiabilite.actif : vrai ou faux\")¦    pass¦[L1] refusé : publiabilite.actif"
"$CO¦          and set(pb[\"a_defaut\"].values()) <= set(C.SORTS_A_DEFAUT),¦          and True,¦[L1] refusé : une suite inconnue"
"$CO¦    exige(isinstance(pb.get(\"a_defaut\"), Mapping) and set(pb[\"a_defaut\"]) <= set(variables)¦    exige(isinstance(pb.get(\"a_defaut\"), Mapping)¦[L1] refusé : une variable inconnue de M7"
"$CO¦    exige(isinstance(pb.get(\"concurrents_et_clients\"), list) and set(pb[\"concurrents_et_clients\"]) <= set(variables),¦    exige(isinstance(pb.get(\"concurrents_et_clients\"), list),¦[L1] refusé : concurrents"
"$RF¦      \"croissance_de_long_terme\": \"comparables\",¦      \"croissance_de_long_terme\": \"historique\",¦[L14] une probabilité de succès"
"$RF¦      \"part_du_chiffre_affaires\": \"historique\",¦      \"part_du_chiffre_affaires\": \"decomposer\",¦[L14] seules les grandeurs"
"$RF¦La méthode de la ligne est fixée : ne la changez pas. ¦¦[L14] la consigne fixe la méthode"
"$RF¦    \"depense_des_clients\": {¦    \"volumes\": {¦[L14] la dépense des clients"
# [L15] lot 4b-3 : champs fixes, genre du publieur, circularité, plafond, part bornée, question, concordance.
"$AP¦        if vides:¦        if False:¦[L15] un champ fixe vide"
"$AP¦_CHAMPS = (\"nom\", \"unite\", \"perimetre\", \"publieur\", \"genre_du_publieur\", \"correspond_a\", \"au_dehors\")¦_CHAMPS = (\"nom\", \"unite\", \"genre_du_publieur\", \"correspond_a\", \"au_dehors\")¦[L15] un champ fixe vide"
"$AP¦        if genre and genre not in publieurs:¦        if False:¦[L15] un genre de publieur hors de la liste fermée"
"$AP¦        elif genre and publieurs[genre]:¦        elif False:¦[L15] circularité : une grandeur publiée par la société étudiée"
"$RF¦      \"société étudiée\": true¦      \"société étudiée\": false¦[L15] circularité : une grandeur publiée par la société étudiée"
"$AP¦        elif M._plat(nom) in propres:¦        elif False:¦[L15] circularité : une grandeur qui est une autre hypothèse"
"$AP¦        if tuple(c.ligne) == tuple(cle):¦        if False:¦[L15] circularité : une grandeur qui est une autre hypothèse"
"$MO¦    if len(proposes) > int(mr[\"ingredients_max\"]):¦    if False:¦[L15] plus de cinq grandeurs"
"$RF¦    \"ingredients_max\": 5,¦    \"ingredients_max\": 6,¦[L15] plus de cinq grandeurs"
"$MO¦            if not u[0] and not (0 <= v.bas and v.haut <= 1):¦            if False:¦[L15] une part chiffrée hors de [0, 1]"
"$AP¦                                 publieur=champs[\"publieur\"], genre_du_publieur=genre, au_dehors=mots,¦                                 au_dehors=mots,¦[L15] une décomposition en champs fixes"
"$AP¦        \"hypotheses_de_la_ligne\": _hypotheses_de_la_ligne(classeur, a.ligne),¦        \"hypotheses_de_la_ligne\": [],¦[L15] la question porte les hypothèses de la ligne"
"$AP¦        \"publieurs\": [g for g, circ in r[\"approche\"][\"publieurs\"].items() if not circ],¦        \"publieurs\": list(r[\"approche\"][\"publieurs\"]),¦[L15] la question porte les hypothèses de la ligne"
"$RF¦1. Partez large puis filtrez¦1. Filtrez¦[L15] la consigne porte les lignes directrices"
"$AP¦            issue = C.MEME_FORME if a[0] == b[0] else C.AUTRE_FORME¦            issue = C.MEME_FORME if a[1] == b[1] else C.AUTRE_FORME¦[L15] concordance de deux passages"
"$AP¦            out[(tuple(f.ligne), f.variable)] = (tuple(sorted(i.unite for i in ings)), tuple(i.nom for i in ings))¦            out[(tuple(f.ligne), f.variable)] = (tuple(i.unite for i in ings), tuple(i.nom for i in ings))¦[L15] concordance de deux passages"
"$AP¦        elif k in sv1 and k in sv2:¦        elif k in sv1 or k in sv2:¦[L15] concordance de deux passages"
"$CO¦    exige(int(mo.get(\"ingredients_max\", 0)) >= int(mo[\"ingredients_min\"]),¦    exige(True,¦[L1] refusé : ingredients_max < ingredients_min"
"$CO¦          and any(not v for v in pu.values()),¦          and True,¦[L1] refusé : approche.publieurs tous circulaires"
"$CO¦    exige(isinstance(pu, Mapping) and len(pu) > 0 and all(isinstance(v, bool) for v in pu.values())¦    exige(True¦[L1] refusé : approche.publieurs absent"
"$AP¦        elif corr in commandees:¦        elif False:¦[L15] circularité : une grandeur classée sur une hypothèse"
"$AP¦                  if tuple(x.ligne) == tuple(c.ligne)}¦                  if False}¦[L15] circularité : une grandeur classée sur une hypothèse"
"$AP¦        if corr and corr != AUCUNE and corr not in variables:¦        if False:¦[L15] « correspond_a » hors du vocabulaire"
"$AP¦        elif corr == c.variable:¦        elif False:¦[L15] une pénétration pour des ventes au pic"
"$AP¦        elif corr in commandees:¦        elif corr:¦[L15] une pénétration pour des ventes au pic"
"$RF¦ Aucune grandeur n'est une hypothèse de la ligne (« hypotheses_de_la_ligne ») : ce serait circulaire.¦¦[L15] la consigne porte les lignes directrices"
"$MO¦    return \" ; il manque un facteur en \" + \" ou \".join(noms(manque)) if noms(manque) else \"\"¦    return \"\"¦[L15] il manque « an » mais une durée est déjà là"
"$MO¦    return \" ; il manque un facteur en \" + \" ou \".join(noms(manque)) if noms(manque) else \"\"¦    return \" ; il manque un facteur en « an »\"¦[L15] sans unité qui comble l'écart"
# [L16] lot 4b-3bis : unités symétriques, durée complétée par le code, exemption gardée, trace, stabilité, validation.
"$AP¦    if cible is not None and not signaux:¦    if cible is not None:¦[L16] une proposition déjà refusée (champ vide)"
"$MO¦    proposes = [i for i in m.ingredients if not i.complete_par_le_code]¦    proposes = list(m.ingredients)¦[L17] au plafond d'ingrédients, la durée s'ajoute hors plafond"
"$MO¦    if len(m.ingredients) - len(proposes) > 1:¦    if False:¦[L17] deux durées « ajoutées par le code »"
"$RF¦      \"\$/client/an\": {¦      \"\$/client/an_\": {¦[L17] un patient compté en unités × un prix par client"
"$MO¦ or any(d == {\"an\": 1} for d in dims):¦:¦[L15] il manque « an » mais une durée est déjà là"
"$MO¦    if len(flux) != 1:¦    if not flux:¦[L16] deux flux"
"$MO¦ and any(d.get(p) == 1 for p in pops) and set(d) <= pops | {\"an\"}]¦]¦[L16] une fréquence sans compte"
"$MO¦    k = list(ingredients).index(f) + 1¦    k = len(ingredients)¦[L16] un flux × un prix par an sans durée"
"$MO¦            if not ing.au_dehors.strip() and not ing.complete_par_le_code:¦            if not ing.au_dehors.strip():¦[L16] la relecture (verifier) rejoue une fiche portant la durée"
"$MO¦        if ing.complete_par_le_code and u[0] != {\"an\": 1}:¦        if False:¦[L16] l'exemption de mots vaut pour la durée ajoutée seulement"
"$MO¦                       + \" [\" + \" × \".join(i.unite for i in m.ingredients) + \"]\")¦                       )¦[L16] un refus d'unités montre les unités proposées"
"$RF¦      \"clients/an\": {¦      \"clients/an_\": {¦[L16] unités symétriques"
"$RF¦      \"\$/client\": {¦      \"\$/client_\": {¦[L16] un flux × un prix par achat"
"$CT¦GARDEE_AUX_DEUX = (MEME_FORME, AUTRE_FORME)¦GARDEE_AUX_DEUX = (MEME_FORME,)¦[L16] la stabilité compte une hypothèse gardée aux deux passages"
"$CO¦    exige(len(pops) > 0 and set(pops) <= dims_connues,¦    exige(True,¦[L1] refusé : modelisation.populations vide"
"$CO¦    exige(dict(mo[\"unites\"].get(dc.get(\"unite\"), {}).get(\"dimension\") or {}) == {\"an\": 1},¦    exige(True,¦[L1] refusé : duree_completee.unite"
"$CO¦    exige(\"{flux}\" in str(dc.get(\"nom\", \"\")),¦    exige(True,¦[L1] refusé : duree_completee.nom sans {flux}"
# [L18] la phrase suit la règle du genre où elle se cherche (contrat M2 1.3.0) : aucun plafond au web ouvert, une lettre toujours.
"$AP¦        pq = motif_sujet(mots, m2.sujet_mots_max(str(r[\"approche\"][\"genre_au_dehors\"])))¦        pq = motif_sujet(mots, 8)¦[L18] une phrase de 11 mots au web ouvert"
"$AP¦        pq = motif_sujet(mots, m2.sujet_mots_max(str(r[\"approche\"][\"genre_au_dehors\"])))¦        pq = motif_sujet(mots, None)¦[L18] le plafond lu est celui du genre"
"$AP¦            signaux.append(f\"« {nom} » : mots de recherche refusés par la collecte ({pq})\")¦            pass¦[L18] le plafond lu est celui du genre"
# [L12] (Q9) une colonne non couverte vide toute la modélisation (ancienne règle).
"$MO¦        if not valeurs:¦        if True:¦[L12] une colonne qu'un ingrédient ne couvre pas reste vide"
"$MO¦            manques += trous     # aucune colonne couverte : un manque¦            pass¦[L12] aucune colonne couverte : un manque nommé"
# [L19] le module des ordres de grandeur.
"$OG¦            if haut < b.valeur:¦            if False:¦[L19] toute la fourchette sous un plancher ferme"
"$OG¦        franchie = refus if b.ferme else signaux   # une borne ferme franchie par toute la fourchette refuse¦        franchie = refus¦[L19] une borne souple franchie : un signal"
"$OG¦        franchie = refus if b.ferme else signaux   # une borne ferme franchie par toute la fourchette refuse¦        franchie = signaux¦[L19] toute la fourchette sous un plancher ferme"
"$OG¦            elif central < b.valeur:¦            elif False:¦[L19] le central seul sous le plancher"
"$OG¦            if bas > b.valeur:¦            if False:¦[L19] toute la fourchette au-dessus d'un plafond ferme"
"$OG¦        elif not b.valeur / f <= central <= b.valeur * f:¦        elif False:¦[L19] un repère à plus de 3 fois"
"$OG¦        if not (isinstance(b.valeur, (int, float)) and math.isfinite(b.valeur) and b.valeur > 0):¦        if False:¦[L19] valeur non finie, fourchette inversée"
"$OG¦    if not bas <= central <= haut:¦    if False:¦[L19] valeur non finie, fourchette inversée"
"$OG¦        rapports.append((b.nom, central / b.valeur))¦        pass¦[L19] une estimation au-dessus de son plancher tient"
"$OR¦  \"facteur_d_ecart_au_repere\": 3.0,¦  \"facteur_d_ecart_au_repere\": 2.0,¦[L19] un repère à plus de 3 fois"
"$OG¦    if not isinstance(r.get(\"version\"), str) or not isinstance(f, (int, float)) or not f > 1:¦    if False:¦[L19] un facteur d'écart ≤ 1 est refusé"
# [L20] la recherche des grandeurs.
"$GR¦        g = par.setdefault(sujet, {¦        g = par.setdefault(sujet + str(i), {¦[L20] une course par phrase distincte"
"$GR¦        return mots_de_la_duree(classeur, tuple(f.ligne), r), C.ORIGINE_DUREE¦        return x.au_dehors, C.ORIGINE_DUREE¦[L20] Q8 : la durée ajoutée par le code reçoit les mots du code"
"$GR¦    nom = re.sub(r\"[^\\w\\s'+-]\", \" \", D._nom(classeur, ligne))¦    nom = D._nom(classeur, ligne)¦[L20] les signes qui ne sont ni lettre ni chiffre"
"$GR¦    meilleur = sorted(cands, key=lambda c: (ordre.index(c[1].rang), _neg_date(c[1].date)))[0]¦    meilleur = sorted(cands, key=lambda c: (ordre.index(c[1].rang), c[1].date))[0]¦[L20] Q9 : deux sources"
"$GR¦    return min(vs), meilleur[0], max(vs),¦    return meilleur[0], meilleur[0], meilleur[0],¦[L20] Q9 : deux sources"
"$GR¦        e = r[\"dossier\"][\"ecart_d_un_chiffre_seul\"][p.rang]¦        e = {\"bas\": 0, \"haut\": 0}¦[L20] une part sans période reconduite"
"$GR¦        conversion = u[1] / u_ing[1]¦        conversion = 1.0¦[L20] le code convertit l'unité écrite"
"$GR¦        if u_ing is None or u[0] != u_ing[0]:¦        if u_ing is None:¦[L20] une unité écrite d'une autre dimension"
"$GR¦            if not col and periodes and not reconduire:¦            if False:¦[L20] un montant rendu sans colonne est refusé"
"$GR¦            methode += \" ; part sans période, reconduite à toutes les colonnes\"¦            pass¦[L20] une part sans période reconduite"
"$GR¦            hors = D.periode_accordee(classeur, col, v.get(\"fin\"), v.get(\"mois\"), r)¦            hors = \"\"¦[L20] un chiffre d'une autre période que sa colonne"
"$GR¦            return C.SOCIETE, \"\", doc.publie_le¦            return C.CABINET_CITE, \"x\", doc.publie_le¦[L20] I6 : une grandeur trouvée au dossier"
"$GR¦    controlees, controles = controler(classeur, calculees, ref=r)¦    controlees, controles = calculees, []¦[L20] Q10 : un marché estimé sous les ventes"
"$GR¦            if part and not 0 <= valeur <= 1:¦            if False:¦[L20] une part publiée au-delà de 100 %"
"$GR¦    return (str(gr[\"consigne\"]).replace(\"{provenance}\", str(gr[\"provenance\"][lieu]))¦    return (str(gr[\"consigne\"])¦[L20] la consigne dit d'où viennent les documents"
"$CO¦    exige(isinstance(du.get(\"termes\"), str) and any(ch.isalpha() for ch in du[\"termes\"])¦    exige(isinstance(du.get(\"termes\"), str)¦[L1] refusé : grandeurs — termes de la durée sans lettre"
"$CO¦            and x.get(\"variable\") in variables and x.get(\"variable\") != v and isinstance(x.get(\"ferme\"), bool)¦            and x.get(\"variable\") in variables and isinstance(x.get(\"ferme\"), bool)¦[L1] refusé : grandeurs — une hypothèse bornée par elle-même"
"$CO¦    exige(sorted(gr.get(\"rang_prefere\") or ()) == sorted(C.RANGS_DE_SOURCE),¦    exige(True,¦[L1] refusé : grandeurs — un ordre des rangs incomplet"
"$GR¦            out.append(O.Borne(nom=f\"{lib}, {colonne}\", valeur=v, sens=b[\"sens\"], ferme=bool(b[\"ferme\"])))¦            out.append(O.Borne(nom=f\"{lib}, {colonne}\", valeur=v, sens=b[\"sens\"], ferme=False))¦[L20] Q10 : un marché estimé sous les ventes"
"$GR¦        v = _connue(classeur, par, tuple(f.ligne), b[\"variable\"], colonne) if colonne else None¦        v = None¦[L20] Q10 : un marché estimé sous les ventes"
"$GR¦        ue = str(r[\"grandeurs\"][\"unites_ecrites\"].get(ue, ue))   # un nom naturel d'une unité de la liste fermée¦        pass¦[L20] une part sans période reconduite"
"$CO¦        v in (r.get(\"modelisation\") or {}).get(\"unites\", {}) for v in gr[\"unites_ecrites\"].values())¦        True for v in gr[\"unites_ecrites\"].values())¦[L1] refusé : grandeurs — un nom d'unité ramené hors"
"$AP¦        ings = list(M.completer_duree(ings, cible, r, mots))¦        pass¦[L16] un flux × un prix par an sans durée"
"$MO¦correspond_a=\"aucune\", complete_par_le_code=True,¦correspond_a=\"aucune\", complete_par_le_code=False,¦[L16] un flux × un prix par an sans durée"
# Lot 4b-4 suite (Q11-Q14, dossier d'abord ; 2026-12-23).
"$DH¦        if rang == C.TIERS_PUBLIE:¦        if False:¦[L11] Q11 : un organisme public"
"$DH¦        if rang == C.CABINET_CITE and _plat(cab) not in _plat(phrase) or rang and not cab:¦        if False:¦[L11] Q11 : un cabinet sur sa propre page"
"$RF¦      \"publication_scientifique\": \"tiers_publie\",¦¦[L11] Q11 : un organisme public"
"$CO¦          and set(dh[\"rang_par_critere\"].values()) <= {C.TIERS_PUBLIE, C.CABINET_CITE},¦          and True,¦[L1] refusé : dehors — un critère ramené au rang"
"$GR¦    gp = _groupes(approche.fiches, lambda f, i, x: True)¦    gp = _groupes(approche.fiches, lambda f, i, x: x.complete_par_le_code)¦[L20] I6 : toutes les grandeurs se lisent"
"$GR¦    return C.GrandeursAuDossier(approche=replace(approche, fiches=tuple(fiches)), refus=tuple(refus),¦    return C.GrandeursAuDossier(approche=approche, refus=tuple(refus),¦[L20] I6 : une grandeur trouvée au dossier"
"$GR¦ lieu=C.DOSSIER, requetes=req,¦ lieu=C.DEHORS, requetes=req,¦[L20] I6 : une grandeur trouvée au dossier"
"$GR¦        rangeur=_rangeur_du_dossier(), r=r, le=le, auteur=auteur, plafond=_plafond(r, plafond_usd))¦        rangeur=DH.rangeur(None), r=r, le=le, auteur=auteur, plafond=_plafond(r, plafond_usd))¦[L20] I6 : une grandeur trouvée au dossier"
"$GR¦        siennes = list(dict.fromkeys(course_de[k] for k in refs if k in course_de and not course_de[k].ecartee))¦        siennes = [c for c in courses if not c.ecartee]¦[L20] Q13 : une décomposition ne lit que"
"$GR¦    if x.complete_par_le_code and not x.au_dehors:¦    if x.complete_par_le_code:¦[L20] Q14 : la durée se cherche"
"$MO¦                         au_dehors=au_dehors)¦                         au_dehors=\"\")¦[L20] Q14 : la durée se cherche"
"$AP¦            mots = \"\"   # Q14¦            pass   # Q14¦[L20] Q14 : la proposition porte les mots"
"$GR¦            elif k in motif_non_lue:¦            elif False:¦[L20] une lecture en échec se dit"
"$GR¦        elif c is not None and not vus_de.get(k):¦        elif False:¦[L20] I5 : une grandeur sans rien rapporté"
"$DO¦    if echelle_non_ecrite(phrase, echelle, r):¦    if False:¦[L20] « 5,000 cases » lu en milliers"
"$DO¦and bool(_FIN_DE_PHRASE.search(phrase.strip())) and¦and¦[L20] l'échelle se lit dans la phrase"
"$GR¦            if duree and not D._mots(piece.extrait) & set(duree):¦            if False:¦[L20] « 18 months » rendu en années"
"$DO¦    echelle = {\"unité\": \"unite\", \"unités\": \"unite\"}.get(echelle, echelle)¦    pass¦[L20] le code convertit l'unité écrite"
"$CO¦    exige(set(me) == set(r[\"dossier\"][\"echelles\"]) - {\"unite\", \"pourcent\"} and all(me.values()),¦    exige(True,¦[L1] refusé : une durée ou une échelle"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
