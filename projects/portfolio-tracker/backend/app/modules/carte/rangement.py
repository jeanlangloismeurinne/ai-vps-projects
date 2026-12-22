"""Le classement des cartes et de vos validations (M6 lot 3, migration 068).

*Ce que ferait un vrai fonds* : la carte remise au directeur de la recherche est classée, datée, avec la relecture
qui l'accompagne ; refaite sur de nouveaux documents, la nouvelle se classe À CÔTÉ. La validation du directeur est
une pièce : qui, quand, pourquoi, sur quelle carte, avec les débats retenus ; la plus récente l'emporte.

- Une carte est rangée avec sa relecture et sa dépense, réussie ou non (une dépense ne se perd pas) ; elle est
  déclarée au chef de dossier une seule fois (`declarer`, même transaction que l'état du dossier).
- Une validation ne porte que sur la carte EN VIGUEUR (la dernière rangée), désignée par son empreinte : une carte
  refaite entre votre lecture et votre geste fait refuser la validation (vous n'avez pas vu celle-là).
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

from . import coeur
from . import contrat as C
from . import serialisation as S


def empreinte(carte: C.Carte, relecture: C.Relecture | None) -> str:
    return S.empreinte({"carte": carte, "relecture": relecture})


def _rangee(rang: int, ligne: Mapping[str, Any]) -> C.CarteRangee:
    """Une carte rangée, relue à l'identique ; rangée sous un contrat d'une version majeure antérieure (lot 4b : les
    cartes 1.x), relue dans la forme en cours, ses champs disparus laissés — sa clé de relevé la fait refaire."""
    rl = ligne.get("relecture")
    ancienne = S.majeure((ligne["carte"] or {}).get("version_contrat")) != S.majeure(C.VERSION_CONTRAT)
    return C.CarteRangee(rang=rang, emetteur=ligne["emetteur"], cle=ligne["cle"], le=ligne["le"],
                         empreinte=ligne["empreinte"], carte=S.depuis_dict(C.Carte, ligne["carte"], tolerant=ancienne),
                         relecture=None if rl is None else S.depuis_dict(C.Relecture, rl, tolerant=ancienne))


async def ranger(depot: Any, carte: C.Carte, relecture: C.Relecture | None, *, cle: str) -> C.CarteRangee:
    e = empreinte(carte, relecture)
    ligne = {"emetteur": carte.emetteur, "cle": cle, "le": carte.le, "empreinte": e,
             "carte": S.vers_dict(carte), "relecture": None if relecture is None else S.vers_dict(relecture)}
    rang = await depot.ranger_carte(ligne)
    return C.CarteRangee(rang=rang, emetteur=carte.emetteur, cle=cle, le=carte.le, empreinte=e, carte=carte,
                         relecture=relecture)


async def rangees(depot: Any, emetteur: str) -> list[C.CarteRangee]:
    rendues = []
    for h in await depot.cartes(emetteur):
        l = await depot.carte(emetteur, h["rang"])
        if l is not None:
            rendues.append(_rangee(h["rang"], l))
    return rendues


async def derniere(depot: Any, emetteur: str) -> C.CarteRangee | None:
    entetes = await depot.cartes(emetteur)
    if not entetes:
        return None
    l = await depot.carte(emetteur, entetes[-1]["rang"])
    return None if l is None else _rangee(entetes[-1]["rang"], l)


def _section() -> Mapping[str, Any]:
    r = C.referentiel()
    return {**r["dossier"], "debats_max": int(r["parcours"]["debats_max"])}


def lignes_retrouvees(carte: C.Carte, lignes: Sequence[tuple[str, str]], depuis: C.Carte | None,
                      presentes: set) -> tuple[tuple[tuple[str, str], ...], list[str], list[str]]:
    """Lot C quater : les lignes d'un axe ou d'un débat retenu sur la carte relevée (`Carte.retrouver`) — rend les
    clés (retrouvées ou telles quelles), les mentions « ligne retrouvée », et les motifs de celles qui manquent."""
    cles, notes, manques = [], [], []
    for k in lignes:
        nouvelle, note = carte.retrouver(tuple(k), depuis, presentes)
        if nouvelle is None:
            manques.append(note)
            cles.append(tuple(k))
        else:
            cles.append(nouvelle)
            if note:
                notes.append(note)
    return tuple(cles), notes, manques


def _reconduit(x: Mapping[str, Any], anciens: Sequence[Any], quoi: str, presentes: set, le: str,
               carte: C.Carte | None = None, depuis: C.Carte | None = None) -> Any:
    """Lot C ter : un axe ou un débat de la validation précédente, reconduit tel quel (`{"reconduit": i}`) — sa
    pièce et la date où vous l'avez retenu suivent ; ses lignes doivent exister sur cette carte (lot C quater :
    retrouvées, le même produit sous un autre libellé ; il porte alors les clés de cette carte)."""
    from dataclasses import replace
    if set(x) != {"reconduit"}:
        raise C.ValidationRefusee(f"{quoi} reconduit : seulement son rang dans la validation précédente")
    n = x["reconduit"]
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= len(anciens):
        raise C.ValidationRefusee(f"{quoi} : reconduit n° {n!r}, la validation précédente en compte {len(anciens)}")
    ancien = anciens[n - 1]
    if carte is None:
        cles, manques = ancien.lignes, [str(list(l)) for l in ancien.lignes if l not in presentes]
    else:
        cles, _, manques = lignes_retrouvees(carte, ancien.lignes, depuis, presentes)
    if manques:
        raise C.ValidationRefusee(f"{quoi} : reconduit n° {n}, ligne(s) absente(s) de la carte relevée "
                                  f"({' ; '.join(manques)}) — réécrivez-le ou abandonnez-le")
    return replace(ancien, lignes=cles, origine=C.DEBAT_RECONDUIT, retenu_le=ancien.retenu_le or le)


def _debats(carte: C.Carte, debats: Sequence[Mapping[str, Any]], section: Mapping[str, Any],
            precedente: C.Validation | None = None, le: str = "",
            depuis: C.Carte | None = None) -> tuple[C.DebatValide, ...]:
    if not int(section["debats_min"]) <= len(debats) <= int(section["debats_max"]):
        raise C.ValidationRefusee(f"retenez entre {section['debats_min']} et {section['debats_max']} débats "
                                  f"({len(debats)} reçus)")
    cles = carte.cles()   # les lignes de la carte (métiers, sous-marchés, lignes propres) et son inventaire
    rendus = []
    anciens = () if precedente is None else precedente.debats
    for i, d in enumerate(debats, start=1):
        if isinstance(d, Mapping) and "reconduit" in d:
            rendus.append(_reconduit(d, anciens, f"débat {i}", set(cles), precedente.le if precedente else le,
                                     carte, depuis))
            continue
        if not isinstance(d, Mapping) or set(d) - {"question", "lignes", "propose"}:
            raise C.ValidationRefusee(f"débat {i} mal formé : question, lignes et, s'il est proposé, son rang")
        question = str(d.get("question") or "").strip()
        if not question:
            raise C.ValidationRefusee(f"débat {i} : la question est vide")
        try:
            # Le nom et le marché tels que vous les lisez à l'écran : ramenés à la forme comparable de la carte.
            lignes = tuple((coeur.forme(str(n)), coeur.forme(str(m or ""))) for n, m in d.get("lignes") or ())
        except (TypeError, ValueError):
            raise C.ValidationRefusee(f"débat {i} : une ligne se désigne par [nom, marché]") from None
        if not lignes:
            raise C.ValidationRefusee(f"débat {i} : il nomme au moins une ligne de la carte")
        inconnues = [l for l in lignes if l not in cles]
        if inconnues:
            raise C.ValidationRefusee(f"débat {i} : ligne(s) absente(s) de la carte {inconnues}")
        propose = d.get("propose")
        if propose is None:
            rendus.append(C.DebatValide(question=question, lignes=lignes, origine=C.DEBAT_DU_GERANT, retenu_le=le))
            continue
        if isinstance(propose, bool) or not isinstance(propose, int) or not 1 <= propose <= len(carte.debats):
            raise C.ValidationRefusee(f"débat {i} : proposé n° {propose!r}, la carte en propose {len(carte.debats)}")
        rendus.append(C.DebatValide(question=question, lignes=lignes, origine=C.DEBAT_PROPOSE,
                                    piece=carte.debats[propose - 1].piece, arrivee=carte.debats[propose - 1].arrivee,
                                    retenu_le=le))
    return tuple(rendus)


def _axes(carte: C.Carte, axes: Sequence[Mapping[str, Any]], precedente: C.Validation | None = None,
          le: str = "", depuis: C.Carte | None = None) -> tuple[C.AxeValide, ...]:
    """Les axes de suivi que vous retenez (contrat 2.1.0) : sans plafond, c'est vous qui limitez leur nombre. Chacun
    nomme ce qu'il suit, le paramètre, et au moins une LIGNE de la carte (pas un élément de l'inventaire)."""
    lignes_carte = {k for k, _ in carte.lignes()}
    rendus = []
    anciens = () if precedente is None else precedente.axes
    for i, a in enumerate(axes, start=1):
        if isinstance(a, Mapping) and "reconduit" in a:
            rendus.append(_reconduit(a, anciens, f"axe {i}", lignes_carte, precedente.le if precedente else le,
                                     carte, depuis))
            continue
        if not isinstance(a, Mapping) or set(a) - {"nom", "parametre", "lignes", "angle", "effet", "propose"}:
            raise C.ValidationRefusee(f"axe {i} mal formé : nom, paramètre, lignes, angle, effet et, s'il est "
                                      "proposé, son rang")
        nom, parametre = str(a.get("nom") or "").strip(), str(a.get("parametre") or "").strip()
        if not nom or not parametre:
            raise C.ValidationRefusee(f"axe {i} : il nomme ce qu'il suit et le paramètre mesuré")
        try:
            lignes = tuple((coeur.forme(str(n)), coeur.forme(str(m or ""))) for n, m in a.get("lignes") or ())
        except (TypeError, ValueError):
            raise C.ValidationRefusee(f"axe {i} : une ligne se désigne par [nom, marché]") from None
        if not lignes:
            raise C.ValidationRefusee(f"axe {i} : il informe au moins une ligne de la carte")
        hors = [l for l in lignes if l not in lignes_carte]
        if hors:
            raise C.ValidationRefusee(f"axe {i} : hors des lignes de la carte {hors} (un axe informe des lignes, "
                                      "il n'en crée pas)")
        propose = a.get("propose")
        commun = dict(nom=nom, parametre=parametre, lignes=lignes, angle=str(a.get("angle") or "").strip(),
                      effet=str(a.get("effet") or "").strip())
        if propose is None:
            rendus.append(C.AxeValide(origine=C.DEBAT_DU_GERANT, retenu_le=le, **commun))
            continue
        if isinstance(propose, bool) or not isinstance(propose, int) or not 1 <= propose <= len(carte.axes):
            raise C.ValidationRefusee(f"axe {i} : proposé n° {propose!r}, la carte en propose {len(carte.axes)}")
        rendus.append(C.AxeValide(origine=C.DEBAT_PROPOSE, piece=carte.axes[propose - 1].piece, retenu_le=le, **commun))
    return tuple(rendus)


def _abandons_retenus(quoi: str, anciens: Sequence[Any], envoyes: Sequence[Any], abandons: Sequence[Any],
                      relevee_depuis: bool) -> tuple[int, ...]:
    """Lot C ter : sur une carte relevée depuis la validation précédente, chacun de ses axes (débats) est reconduit
    ou abandonné par vous — jamais perdu en silence. Sur la même carte : vos abandons sont rangés, rien n'est exigé."""
    try:
        rangs = tuple(sorted({int(a) for a in abandons}))
    except (TypeError, ValueError):
        raise C.ValidationRefusee(f"{quoi} abandonnés : désignés par leur rang") from None
    if any(isinstance(a, bool) or not 1 <= int(a) <= len(anciens) for a in abandons):
        raise C.ValidationRefusee(f"{quoi} abandonnés {list(abandons)} : la validation précédente en compte "
                                  f"{len(anciens)}")
    liste = [x["reconduit"] for x in envoyes if isinstance(x, Mapping) and "reconduit" in x]
    reconduits = set(liste)
    if len(liste) != len(reconduits):
        raise C.ValidationRefusee(f"{quoi} : un même reconduit envoyé deux fois {sorted(liste)}")
    if reconduits & set(rangs):
        raise C.ValidationRefusee(f"{quoi} n° {sorted(reconduits & set(rangs))} à la fois reconduit(s) et abandonné(s)")
    if relevee_depuis:
        oublies = [i for i in range(1, len(anciens) + 1) if i not in reconduits and i not in rangs]
        if oublies:
            raise C.ValidationRefusee(f"{quoi} de la validation précédente ni reconduits ni abandonnés : n° "
                                      + ", ".join(f"{i} ({_nom(anciens[i - 1])})" for i in oublies))
    return rangs


def _nom(x: Any) -> str:
    return getattr(x, "nom", None) or getattr(x, "question", "")


def _cle(x: Any, quoi: str) -> tuple[str, str]:
    if not isinstance(x, (list, tuple)) or len(x) != 2 or not all(isinstance(v, str) for v in x):
        raise C.ValidationRefusee(f"{quoi} : une ligne se désigne par sa clé [nom, marché], telle que servie")
    return (x[0], x[1])


def _lire_gestes(gestes: Sequence[Mapping[str, Any]], *, qualifiees: bool) -> list[C.GesteValide]:
    rendus = []
    for i, g in enumerate(gestes, start=1):
        quoi = f"correction {i}"
        if not isinstance(g, Mapping) or set(g) - {"genre", "ligne", "vers", "noms", "qualification"}:
            raise C.ValidationRefusee(f"{quoi} mal formée : genre, ligne, vers, noms, qualification")
        if qualifiees and g.get("qualification") not in C.QUALIFICATIONS:
            raise C.ValidationRefusee(f"{quoi} : dites si elle est propre au dossier ou une cause de méthode "
                                      f"({', '.join(C.QUALIFICATIONS)})")
        noms = g.get("noms") or ()
        if not isinstance(noms, (list, tuple)) or not all(isinstance(n, str) for n in noms):
            raise C.ValidationRefusee(f"{quoi} : les noms sont des textes")
        vers = g.get("vers")
        geste = C.Geste(genre=str(g.get("genre") or ""), ligne=_cle(g.get("ligne"), quoi),
                        vers=None if vers is None else _cle(vers, quoi), noms=tuple(n.strip() for n in noms))
        rendus.append(C.GesteValide(geste=geste, qualification=str(g.get("qualification") or "")))
    return rendus


def _gestes(carte: C.Carte, gestes: Sequence[Mapping[str, Any]]) -> tuple[C.GesteValide, ...]:
    """Vos corrections (lot 5a), dans l'ordre joué, chacune qualifiée ; rejouées sur la carte vue : une correction
    qui ne s'applique pas, ou qui ne change rien, fait refuser la validation (motif nommé)."""
    rendus = _lire_gestes(gestes, qualifiees=True)
    _, sorts = carte.rejouer([r.geste for r in rendus])
    for s in sorts:
        if s.sort == C.CONFLIT:
            raise C.ValidationRefusee(s.motif)
        if s.sort == C.DEJA_ACQUIS:
            raise C.ValidationRefusee(f"correction {s.rang} : elle ne change rien ({s.motif})")
    return tuple(rendus)


def _abandons(carte: C.Carte, precedente: C.Validation | None, gestes: tuple[C.GesteValide, ...],
              abandons: Sequence[Any], depuis: C.Carte | None = None) -> tuple[int, ...]:
    """Chaque correction de la validation précédente est reprise (le même geste figure dans les vôtres), déjà
    acquise sur cette carte, ou abandonnée par vous — jamais perdue en silence (arbitrage du 2026-12-19)."""
    anciennes = () if precedente is None else precedente.gestes
    try:
        rangs = tuple(sorted({int(a) for a in abandons}))
    except (TypeError, ValueError):
        raise C.ValidationRefusee("les corrections abandonnées se désignent par leur rang") from None
    if any(isinstance(a, bool) or not 1 <= int(a) <= len(anciennes) for a in abandons):
        raise C.ValidationRefusee(f"corrections abandonnées {list(abandons)} : la validation précédente en compte "
                                  f"{len(anciennes)}")
    _, sorts = carte.rejouer([a.geste for a in anciennes], depuis)
    reprises = {r.geste for r in gestes}
    # lot C quater : une correction reprise l'est avec les clés de cette carte (ses lignes retrouvées)
    oubliees = [s for s, a in zip(sorts, anciennes)
                if a.geste not in reprises and carte.reancrer(a.geste, depuis)[0] not in reprises
                and s.sort != C.DEJA_ACQUIS and s.rang not in rangs]
    if oubliees:
        raise C.ValidationRefusee("corrections de la validation précédente ni reprises ni abandonnées : " + " ; ".join(
            f"n° {s.rang} ({anciennes[s.rang - 1].geste.genre}" + (f" — {s.motif}" if s.motif else "") + ")"
            for s in oubliees))
    return rangs


async def valider(depot: Any, emetteur: str, *, carte: str, auteur: str, motif: str, le: str,
                  debats: Sequence[Mapping[str, Any]], axes: Sequence[Mapping[str, Any]] = (),
                  gestes: Sequence[Mapping[str, Any]] = (), abandons: Sequence[Any] = (),
                  abandons_axes: Sequence[Any] = (), abandons_debats: Sequence[Any] = ()) -> C.Validation:
    section = _section()
    if not auteur.strip() or auteur.strip() == C.AUTEUR_SYSTEME:
        raise C.ValidationRefusee("une validation porte le nom de celui qui la fait (jamais celui du système)")
    if len(motif.strip()) < int(section["motif_min"]):
        raise C.ValidationRefusee(f"une validation dit pourquoi (au moins {section['motif_min']} caractères)")
    en_vigueur = await derniere(depot, emetteur)
    if en_vigueur is None:
        raise C.ValidationRefusee(f"aucune carte n'est rangée pour « {emetteur} » : une validation porte sur une "
                                  "carte vue")
    if carte != en_vigueur.empreinte:
        raise C.ValidationRefusee("la carte a été refaite depuis celle que vous avez vue : relisez la carte en vigueur")
    if en_vigueur.carte.statut_lecture != C.LUE:
        raise C.ValidationRefusee(f"la carte en vigueur n'est pas lue ({en_vigueur.carte.statut_lecture} : "
                                  f"{en_vigueur.carte.raison})")
    corrections = _gestes(en_vigueur.carte, gestes)
    precedente = await validation_en_vigueur(depot, emetteur)
    relevee_depuis = precedente is not None and precedente.carte != carte
    depuis = await carte_validee(depot, emetteur, precedente)
    vd = _debats(en_vigueur.carte, debats, section, precedente, le, depuis)
    va = _axes(en_vigueur.carte, axes, precedente, le, depuis)
    v = C.Validation(emetteur=emetteur, auteur=auteur.strip(), motif=motif.strip(), le=le, carte=carte,
                     debats=vd, axes=va, gestes=corrections,
                     abandons=_abandons(en_vigueur.carte, precedente, corrections, abandons, depuis),
                     abandons_axes=_abandons_retenus("axes", () if precedente is None else precedente.axes, axes,
                                                     abandons_axes, relevee_depuis),
                     abandons_debats=_abandons_retenus("débats", () if precedente is None else precedente.debats,
                                                       debats, abandons_debats, relevee_depuis))
    await depot.ajouter_validation(S.vers_dict(v))
    return v


def _arrivee(carte: C.Carte, d: C.Debat) -> dict[str, Any]:
    if not d.arrivee:
        return {"lignes": None, "motif": "le débat ne décrit pas de point d'arrivée (carte antérieure au contrat 2.1.0)"}
    try:
        return {"lignes": [S.vers_dict(x) for x in carte.arrivee(d.arrivee)], "motif": ""}
    except C.GesteImpossible as exc:
        return {"lignes": None, "motif": str(exc)}


async def apercu(depot: Any, emetteur: str, *, carte: str, gestes: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Le tableau des lignes après vos corrections en cours, avant toute validation (lot 5a) : rejouées par le code
    sur la carte en vigueur (détenteur unique — l'écran ne recalcule rien), chacune avec son sort. Rien d'écrit ;
    la qualification n'est exigée qu'à la validation."""
    en_vigueur = await derniere(depot, emetteur)
    if en_vigueur is None or carte != en_vigueur.empreinte:
        raise C.ValidationRefusee("la carte a été refaite depuis celle que vous avez vue : relisez la carte en vigueur")
    rangs, sorts = en_vigueur.carte.rejouer([g.geste for g in _lire_gestes(gestes, qualifiees=False)])
    return {"arbre": [S.vers_dict(x) for x in rangs], "sorts": [S.vers_dict(x) for x in sorts]}


async def budget_du_chat(depot: Any, emetteur: str) -> dict[str, Any]:
    """La dépense du chat depuis votre dernière validation (lot 5b-1) et son plafond (`chat.plafond_usd`) : le
    compteur repart à chaque validation (une question se range avec le nombre de validations qu'elle a vues)."""
    vues = len(await depot.validations(emetteur))
    depense = sum(float(q["depense"]["modeles_usd"]) + float(q["depense"]["web_usd"])
                  for q in await depot.questions(emetteur) if int(q["validations"]) == vues)
    return {"depense_usd": round(depense, 6), "plafond_usd": float(coeur.referentiel()["chat"]["plafond_usd"]),
            "validations": vues}


async def demander_au_chat(depot: Any, emetteur: str, *, carte: str, gestes: Sequence[Mapping[str, Any]],
                           ligne: Sequence[str] | None, question: str, pieces: Mapping[str, Any], modele: Any,
                           le: str) -> dict[str, Any]:
    """Voir `contrat.demander_au_chat`. Tout ce qui se refuse se refuse AVANT l'appel au modèle ; la dépense est
    rangée même quand le modèle échoue (une dépense ne se perd pas)."""
    from . import chat
    ref = coeur.referentiel()
    en_vigueur = await derniere(depot, emetteur)
    if en_vigueur is None or en_vigueur.empreinte != carte:
        raise C.QuestionRefusee("la carte a été refaite depuis celle que vous avez vue : relisez la carte en vigueur")
    q = str(question or "").strip()
    if not q:
        raise C.QuestionRefusee("question vide")
    if len(q) > int(ref["chat"]["question_max"]):
        raise C.QuestionRefusee(f"question de plus de {int(ref['chat']['question_max'])} caractères")
    try:
        en_cours = [g.geste for g in _lire_gestes(gestes, qualifiees=False)]
    except C.ValidationRefusee as exc:
        raise C.QuestionRefusee(str(exc)) from None
    rangs, sorts = en_vigueur.carte.rejouer(en_cours)
    if any(x.sort == C.CONFLIT for x in sorts):
        raise C.QuestionRefusee("une de vos corrections en cours ne s'applique pas : reprenez-la avant de questionner")
    cle = None
    if ligne is not None:
        try:
            cle = _cle(ligne, "ligne interrogée")
        except C.ValidationRefusee as exc:
            raise C.QuestionRefusee(str(exc)) from None
        if cle not in {r.cle for r in rangs}:
            raise C.QuestionRefusee("la ligne interrogée n'est pas au tableau")
    if modele is None:
        raise C.QuestionRefusee("le modèle n'est pas branché (clef absente) : le chat ne peut pas répondre")
    budget = await budget_du_chat(depot, emetteur)
    if budget["depense_usd"] >= budget["plafond_usd"]:
        raise C.QuestionRefusee(f"plafond du chat atteint ({budget['depense_usd']:.3f} $ sur {budget['plafond_usd']:.2f} $ "
                                f"depuis votre dernière validation) : validez la carte pour le rouvrir")
    r = await chat.repondre(en_vigueur.carte, en_cours=en_cours, ligne=cle, question=q, pieces_ecran=pieces,
                            modele=modele, ref=ref)
    d = r.pop("depense")
    await depot.ajouter_question({
        "emetteur": emetteur, "carte": en_vigueur.empreinte, "validations": budget["validations"], "le": le,
        "statut": r["statut"], "depense": {"modeles_usd": d.modeles_usd, "web_usd": d.web_usd},
        "renvoyee": r["renvoyee"], "citations": len(r["citations"]),
        "citations_non_retrouvees": sum(not c["retrouvee"] for c in r["citations"]),
        "propositions": len(r["propositions"]), "ecartees": len(r["ecartees"])})
    return {**r, "depense_usd": d.total_usd, "budget": await budget_du_chat(depot, emetteur)}


def ou_est(carte: C.Carte, sujet: str) -> dict[str, Any]:
    """Où la carte range `sujet` (lot 5b-2), par la même règle que le contrôle d'exhaustivité (`coeur.couvrir`) :
    une ligne du tableau, un élément de l'inventaire hors des lignes (avec sa décision), ou nulle part."""
    lignes = {r.cle: r for r in carte.arbre()}
    # une ligne qui porte exactement ce nom d'abord (« Data Center » est un métier, pas le marché d'un produit)
    exacte = next((r for r in lignes.values() if coeur.forme(r.nom) == coeur.forme(sujet)), None)
    if exacte is not None:
        return {"ou": "ligne", "cle": list(exacte.cle), "nom": exacte.nom, "niveau": exacte.niveau}
    entree = C.EntreeDeListe(source=C.LISTE_DU_DOCUMENT, nom=sujet)
    par = coeur.couvrir(carte.metiers, carte.elements, [entree], coeur.referentiel())[0].couvert_par
    for k in par:
        if k in lignes:
            return {"ou": "ligne", "cle": list(k), "nom": lignes[k].nom, "niveau": lignes[k].niveau}
    for e in carte.elements:
        if e.cle() in par:
            return {"ou": "inventaire", "cle": list(e.cle()), "nom": e.nom + (f" × {e.marche}" if e.marche else ""),
                    "metier": e.metier, "decision": e.traitement or "non classé"}
    return {"ou": "nulle_part"}


def _recherches_validations(recherches: Sequence[Mapping[str, Any]], vues: int) -> int:
    return sum(1 for x in recherches if int(x["validations"]) == vues)


async def demander_une_recherche(depot: Any, emetteur: str, *, carte: str, sujet: str, connaissance: Any,
                                 vue_recueil: Any, le: str) -> dict[str, Any]:
    """Voir `contrat.demander_une_recherche`. Tout se refuse AVANT de ranger ; rien n'est cherché ici."""
    from app.modules.connaissance import contrat as K
    from app.modules.recueil import contrat as R
    from . import dossier
    ref = coeur.referentiel()
    en_vigueur = await derniere(depot, emetteur)
    if en_vigueur is None or en_vigueur.empreinte != carte:
        raise C.RechercheRefusee("la carte a été refaite depuis celle que vous avez vue : relisez la carte en vigueur")
    x = " ".join(str(sujet or "").split())
    if not dossier._sujet_valable(x):
        raise C.RechercheRefusee(f"« {x} » n'est pas un sujet de recherche : un nom d'au plus "
                                 f"{dossier.mots_max()} mots, avec une lettre")
    genre = dossier.genre_cible(ref)
    if not genre:
        raise C.RechercheRefusee("la carte ne demande rien sur un sujet (aucune demande « par métier » au référentiel)")
    ou = ou_est(en_vigueur.carte, x)
    if ou["ou"] != "nulle_part":
        raise C.RechercheRefusee(f"la carte range déjà « {x} » ({'ligne' if ou['ou'] == 'ligne' else 'inventaire'} "
                                 f"« {ou['nom']} ») : rien ne manque — corrigez le tableau si elle est mal placée")
    passages = await K.chercher(connaissance, emetteur=emetteur, mots=x)
    if passages:
        p = passages[0]
        raise C.RechercheRefusee(
            f"les documents du dossier nomment déjà « {x} » ({len(passages)} passage(s), dont {p.genre or 'un document'}"
            f"{' du ' + p.publie_le if p.publie_le else ''} : « {p.texte[:160]} ») : un document ne manque pas, le "
            f"relevé l'a manqué — une cause de méthode, à qualifier comme telle")
    demande = R.Demande(genre=genre, emetteur=emetteur, depuis="", sujet=x)
    t = (getattr(vue_recueil, "travaux", None) or {}).get(demande.cle)
    if t is not None:
        raise C.RechercheRefusee(f"« {x} » a déjà été cherché par la collecte (statut : {t.get('statut')}) : "
                                 f"la même recherche ne rapporterait rien de neuf")
    recherches = list(await depot.recherches(emetteur))
    if any(coeur.forme(str(r["sujet"])) == coeur.forme(x) for r in recherches):
        raise C.RechercheRefusee(f"« {x} » est déjà demandé")
    vues = len(await depot.validations(emetteur))
    plafond = int(ref["chat"]["recherches_max"])
    if _recherches_validations(recherches, vues) >= plafond:
        raise C.RechercheRefusee(f"{plafond} recherche(s) déjà demandée(s) depuis votre dernière validation : "
                                 f"validez la carte pour en demander d'autres")
    await depot.ajouter_recherche({"emetteur": emetteur, "carte": carte, "rang_carte": en_vigueur.rang, "sujet": x,
                                   "genre": genre, "le": le, "par": "utilisateur", "validations": vues})
    return {"recherches": await recherches_a_l_ecran(depot, emetteur, vue_recueil=vue_recueil)}


async def recherches_a_l_ecran(depot: Any, emetteur: str, *, vue_recueil: Any = None) -> list[dict[str, Any]]:
    """L'état de chacune de vos recherches (lot 5b-2) : sa collecte (M2 : pas encore lancée, en cours, documents
    rapportés, rien trouvé) et, une fois une carte relevée après elle, où cette carte range le sujet — nulle part
    avec un document arrivé : une cause de méthode probable (le relevé n'a pas su le placer)."""
    from app.modules.recueil import contrat as R
    rangs = await rangees(depot, emetteur)
    travaux = getattr(vue_recueil, "travaux", None) or {}
    out = []
    for x in await depot.recherches(emetteur):
        t = travaux.get(R.Demande(genre=str(x["genre"]), emetteur=emetteur, depuis="", sujet=str(x["sujet"])).cle)
        # la première carte rangée APRÈS celle que vous avez vue (par son rang : une carte relevée à l'identique a
        # la même empreinte, pas le même rang)
        apres = next((r for r in rangs if r.rang > int(x["rang_carte"])), None)
        out.append({"sujet": x["sujet"], "le": x["le"],
                    # une réponse « rien trouvé » est rangée répondue avec son indisponibilité : dite comme telle
                    "collecte": None if vue_recueil is None else ("pas_encore_lancee" if not t
                                                                  else "indisponible" if t.get("indisponible")
                                                                  else t.get("statut")),
                    "detail": "" if not t else str(t.get("indisponible") or t.get("motif") or ""),
                    "carte_relevee": None if apres is None else {"rang": apres.rang, "le": apres.le,
                                                                 **ou_est(apres.carte, str(x["sujet"]))}})
    return out


def mesure(carte: C.Carte, v: C.Validation) -> dict[str, Any]:
    """Le journal des corrections chiffré (lot 5a) : sur une carte, les corrections par qualification et la part
    des lignes touchées par une cause de méthode (ce qui, un jour, justifiera de couper l'arrêt pour relecture)."""
    lignes = len(carte.arbre())
    touchees = {g.geste.ligne for g in v.gestes if g.qualification == C.CAUSE_DE_METHODE}
    return {"corrections": len(v.gestes),
            "propres_au_dossier": sum(g.qualification == C.PROPRE_AU_DOSSIER for g in v.gestes),
            "causes_de_methode": sum(g.qualification == C.CAUSE_DE_METHODE for g in v.gestes),
            "lignes": lignes, "lignes_touchees_par_la_methode": len(touchees),
            "part_methode": round(len(touchees) / lignes, 4) if lignes else None}


async def carte_validee(depot: Any, emetteur: str, v: C.Validation | None) -> C.Carte | None:
    """La carte sur laquelle la validation `v` a été faite (lot C quater : ses lignes se retrouvent sur une carte
    relevée depuis). None sans validation ou si elle n'est plus rangée."""
    if v is None:
        return None
    r = next((x for x in await rangees(depot, emetteur) if x.empreinte == v.carte), None)
    return None if r is None else r.carte


def retenue(carte: C.Carte, v: C.Validation | None, depuis: C.Carte | None = None) -> dict[str, Any]:
    """La carte retenue (lot 5a) : la carte relevée + les corrections de la validation en vigueur, rejouées une à
    une. Sur la carte qu'elle a validée, tout s'applique ; sur une carte relevée depuis, chaque correction dit son
    sort, et un conflit attend votre arbitrage (repris ou abandonné à la prochaine validation)."""
    gestes = () if v is None else tuple(g.geste for g in v.gestes)
    rangs, sorts = carte.rejouer(gestes, depuis)
    # lot C quater : chaque correction avec les clés de cette carte (ses lignes retrouvées) — ce que l'écran reprend
    return {"arbre": [S.vers_dict(x) for x in rangs], "sorts": [S.vers_dict(x) for x in sorts],
            "gestes": [S.vers_dict(carte.reancrer(g, depuis)[0] if depuis is not None else g) for g in gestes],
            "conflits": sum(s.sort == C.CONFLIT for s in sorts)}


def reconduction(c: C.CarteRangee, v: C.Validation | None, depuis: C.Carte | None = None) -> dict[str, Any] | None:
    """Lot C ter : sur une carte relevée depuis votre validation, chacun de ses axes et débats, montré à reconduire —
    coché d'avance si ses lignes existent sur cette carte, sinon décoché, motif nommé. Rien sur la carte validée.
    Lot C quater : une ligne retrouvée (le même produit sous un autre libellé, `Carte.retrouver`) compte, mentionnée
    « ligne retrouvée : ancienne → nouvelle » ; `lignes` dit les clés de cette carte."""
    if v is None or v.carte == c.empreinte:
        return None
    lignes = {k for k, _ in c.carte.lignes()}
    cles = set(c.carte.cles())

    def un(rang: int, x: Any, presentes: set) -> dict[str, Any]:
        cles_ici, notes, manques = lignes_retrouvees(c.carte, x.lignes, depuis, presentes)
        return {"rang": rang, **S.vers_dict(x), "lignes": [list(k) for k in cles_ici],
                "retenu_le": x.retenu_le or v.le, "reconductible": not manques, "retrouvees": notes,
                "motif": "" if not manques else "ligne(s) absente(s) de la carte relevée : " + " ; ".join(manques)}
    return {"le": v.le, "axes": [un(i, a, lignes) for i, a in enumerate(v.axes, 1)],
            "debats": [un(i, d, cles) for i, d in enumerate(v.debats, 1)]}


async def retenus_de(depot: Any, emetteur: str, *, recueil_depot: Any = None) -> C.Retenus | None:
    """Voir `contrat.retenus_de`. Une validation antérieure au contrat 2.6.0 ne gardait ni le point d'arrivée de ses
    débats ni les documents lus de sa carte : l'un se reprend du débat de la carte validée qui porte la même pièce,
    l'autre se remplace par les documents arrivés par le courrier depuis elle (`documents_non_lus`)."""
    from dataclasses import replace
    v = await validation_en_vigueur(depot, emetteur)
    if v is None:
        return None
    validee = next((r for r in await rangees(depot, emetteur) if r.empreinte == v.carte), None)
    debats = []
    for d in v.debats:
        if not d.arrivee and d.piece is not None and validee is not None:
            meme = next((x for x in validee.carte.debats if x.piece == d.piece), None)
            if meme is not None:
                d = replace(d, arrivee=meme.arrivee)
        debats.append(d)
    lus = None if validee is None or not validee.carte.documents_lus else frozenset(validee.carte.documents_lus)
    nouveaux = frozenset()
    if lus is None and validee is not None:
        from .dossier import documents_non_lus    # tous, vos demandes de relevé comprises
        nouveaux = frozenset(m["empreinte"] for m in await documents_non_lus(recueil_depot, emetteur, validee.le))
    return C.Retenus(le=v.le, axes=v.axes, debats=tuple(debats), documents_lus=lus, documents_nouveaux=nouveaux,
                     metiers=() if validee is None else tuple(validee.carte.metiers))


async def _non_lus(depot: Any, recueil_depot: Any, emetteur: str, depuis: str) -> list[dict[str, str]]:
    from .dossier import documents_demandes_a_lire, documents_non_lus
    return await documents_non_lus(recueil_depot, emetteur, depuis,
                                   documents_demandes_a_lire(await depot.releves(emetteur)))


async def demander_releve_courrier(depot: Any, emetteur: str, *, carte: str, recueil_depot: Any,
                                   le: str) -> dict[str, Any]:
    """Voir `contrat.demander_releve_courrier`. Tout se refuse AVANT de ranger ; rien n'est relevé ici."""
    en_vigueur = await derniere(depot, emetteur)
    if en_vigueur is None or en_vigueur.empreinte != carte:
        raise C.ReleveRefuse("la carte a été refaite depuis celle que vous avez vue : relisez la carte en vigueur")
    documents = sorted({d["empreinte"] for d in await _non_lus(depot, recueil_depot, emetteur, en_vigueur.le)})
    if not documents:
        raise C.ReleveRefuse("aucun document arrivé par le courrier depuis cette carte qui ne soit déjà lu ou "
                             "demandé : rien de neuf à lire")
    await depot.ajouter_releve({"emetteur": emetteur, "carte": carte, "rang_carte": en_vigueur.rang,
                                "documents": documents, "le": le, "par": "utilisateur"})
    return {"releves": await releves_a_l_ecran(depot, emetteur)}


async def releves_a_l_ecran(depot: Any, emetteur: str) -> list[dict[str, Any]]:
    """Le sort de chacune de vos demandes de relever la carte avec le courrier (lot C bis) : en attente du passage
    de la tâche de fond, ou la carte relevée après elle (la première rangée après celle que vous avez vue)."""
    rangs = await rangees(depot, emetteur)
    out = []
    for x in await depot.releves(emetteur):
        apres = next((r for r in rangs if r.rang > int(x["rang_carte"])), None)
        out.append({"le": x["le"], "documents": len(x["documents"]),
                    "carte_relevee": None if apres is None else {"rang": apres.rang, "le": apres.le,
                                                                 "en_echec": list(apres.en_echec())}})
    return out


async def validation_en_vigueur(depot: Any, emetteur: str) -> C.Validation | None:
    lignes = await depot.validations(emetteur)
    return None if not lignes else S.depuis_dict(C.Validation, dict(lignes[-1]))


async def vue_ecran(depot: Any, emetteur: str, *, connaissance: Any = None,
                    connaissance_depot: Any = None, vue_recueil: Any = None,
                    recueil_depot: Any = None) -> dict[str, Any]:
    if (connaissance is None) != (connaissance_depot is None):
        raise ValueError("l'écran de la carte reçoit la connaissance ET son dépôt, ou aucun des deux")
    c = await derniere(depot, emetteur)
    v = await validation_en_vigueur(depot, emetteur)
    depuis = await carte_validee(depot, emetteur, v)
    pieces = None
    if connaissance is not None:
        from . import ecran
        validations = [S.depuis_dict(C.Validation, dict(x)) for x in await depot.validations(emetteur)]
        pieces = await ecran.pieces_a_l_ecran(ecran.pieces_de(None if c is None else c.carte, validations),
                                              connaissance=connaissance, connaissance_depot=connaissance_depot)
    section = _section()
    return {
        "pieces": pieces,
        "regles_validation": {**{k: int(section[k]) for k in ("motif_min", "debats_min", "debats_max",
                                                                "tableau_niveaux")},
                              "qualifications": list(C.QUALIFICATIONS), "gestes": list(C.GESTES)},
        "emetteur": emetteur,
        "chat": await budget_du_chat(depot, emetteur),   # lot 5b-1 : sa dépense depuis votre validation, son plafond
        "recherches": await recherches_a_l_ecran(depot, emetteur, vue_recueil=vue_recueil),   # lot 5b-2
        # M4 rouvert, lot C : les documents arrivés par le relevé du courrier depuis la carte en vigueur (non lus par
        # elle ; ils ne la font pas relever)
        "non_lus": [] if c is None else await _non_lus(depot, recueil_depot, emetteur, c.le),
        "releves": await releves_a_l_ecran(depot, emetteur),   # lot C bis : vos demandes de relevé et leur sort
        "carte": None if c is None else {"rang": c.rang, "le": c.le, "empreinte": c.empreinte,
                                         "carte": S.vers_dict(c.carte),
                                         # la clé de chaque élément (même ordre) : ce que les remarques du
                                         # relecteur et les débats désignent — l'écran ne recalcule pas la forme
                                         "cles": [list(e.cle()) for e in c.carte.elements],
                                         # contrat 2.0.0 : les lignes du futur modèle, dans l'ordre de la carte
                                         "lignes": [{"cle": list(k), "description": d} for k, d in c.carte.lignes()],
                                         # contrat 2.1.0 : le tableau des lignes et, par débat, son point
                                         # d'arrivée appliqué par le code (ou le motif s'il ne s'applique plus)
                                         "arbre": [S.vers_dict(x) for x in c.carte.arbre()],
                                         "arrivees": [_arrivee(c.carte, d) for d in c.carte.debats],
                                         "cles_metiers": [list(m.cle()) for m in c.carte.metiers],
                                         # lot 5a : la carte retenue (vos corrections rejouées) et leur mesure
                                         "retenue": retenue(c.carte, v, depuis),
                                         # lot C ter : vos axes et débats de la validation précédente, à reconduire
                                         "reconduction": reconduction(c, v, depuis),
                                         "mesure": None if v is None or v.carte != c.empreinte
                                         else mesure(c.carte, v),
                                         # les éléments non classés (le bac) : leur clé
                                         "non_classes": [list(e.cle()) for e in c.carte.non_classes()],
                                         "relecture": None if c.relecture is None else S.vers_dict(c.relecture),
                                         "depense_usd": c.depense().total_usd, "en_echec": list(c.en_echec())},
        "cartes": [{"rang": h["rang"], "le": h["le"], "empreinte": h["empreinte"]} for h in await depot.cartes(emetteur)],
        "validations": [dict(x) for x in await depot.validations(emetteur)],
        "validation_en_vigueur": None if v is None else {**S.vers_dict(v),
                                                         "sur_la_carte_en_vigueur": c is not None and v.carte == c.empreinte},
    }
