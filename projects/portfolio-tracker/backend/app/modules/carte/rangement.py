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


def _debats(carte: C.Carte, debats: Sequence[Mapping[str, Any]], section: Mapping[str, Any]) -> tuple[C.DebatValide, ...]:
    if not int(section["debats_min"]) <= len(debats) <= int(section["debats_max"]):
        raise C.ValidationRefusee(f"retenez entre {section['debats_min']} et {section['debats_max']} débats "
                                  f"({len(debats)} reçus)")
    cles = carte.cles()   # les lignes de la carte (métiers, sous-marchés, lignes propres) et son inventaire
    rendus = []
    for i, d in enumerate(debats, start=1):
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
            rendus.append(C.DebatValide(question=question, lignes=lignes, origine=C.DEBAT_DU_GERANT))
            continue
        if isinstance(propose, bool) or not isinstance(propose, int) or not 1 <= propose <= len(carte.debats):
            raise C.ValidationRefusee(f"débat {i} : proposé n° {propose!r}, la carte en propose {len(carte.debats)}")
        rendus.append(C.DebatValide(question=question, lignes=lignes, origine=C.DEBAT_PROPOSE,
                                    piece=carte.debats[propose - 1].piece))
    return tuple(rendus)


def _axes(carte: C.Carte, axes: Sequence[Mapping[str, Any]]) -> tuple[C.AxeValide, ...]:
    """Les axes de suivi que vous retenez (contrat 2.1.0) : sans plafond, c'est vous qui limitez leur nombre. Chacun
    nomme ce qu'il suit, le paramètre, et au moins une LIGNE de la carte (pas un élément de l'inventaire)."""
    lignes_carte = {k for k, _ in carte.lignes()}
    rendus = []
    for i, a in enumerate(axes, start=1):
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
            rendus.append(C.AxeValide(origine=C.DEBAT_DU_GERANT, **commun))
            continue
        if isinstance(propose, bool) or not isinstance(propose, int) or not 1 <= propose <= len(carte.axes):
            raise C.ValidationRefusee(f"axe {i} : proposé n° {propose!r}, la carte en propose {len(carte.axes)}")
        rendus.append(C.AxeValide(origine=C.DEBAT_PROPOSE, piece=carte.axes[propose - 1].piece, **commun))
    return tuple(rendus)


async def valider(depot: Any, emetteur: str, *, carte: str, auteur: str, motif: str, le: str,
                  debats: Sequence[Mapping[str, Any]], axes: Sequence[Mapping[str, Any]] = ()) -> C.Validation:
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
    v = C.Validation(emetteur=emetteur, auteur=auteur.strip(), motif=motif.strip(), le=le, carte=carte,
                     debats=_debats(en_vigueur.carte, debats, section), axes=_axes(en_vigueur.carte, axes))
    await depot.ajouter_validation(S.vers_dict(v))
    return v


def _arrivee(carte: C.Carte, d: C.Debat) -> dict[str, Any]:
    if not d.arrivee:
        return {"lignes": None, "motif": "le débat ne décrit pas de point d'arrivée (carte antérieure au contrat 2.1.0)"}
    try:
        return {"lignes": [S.vers_dict(x) for x in carte.arrivee(d.arrivee)], "motif": ""}
    except C.GesteImpossible as exc:
        return {"lignes": None, "motif": str(exc)}


async def validation_en_vigueur(depot: Any, emetteur: str) -> C.Validation | None:
    lignes = await depot.validations(emetteur)
    return None if not lignes else S.depuis_dict(C.Validation, dict(lignes[-1]))


async def vue_ecran(depot: Any, emetteur: str, *, connaissance: Any = None,
                    connaissance_depot: Any = None) -> dict[str, Any]:
    if (connaissance is None) != (connaissance_depot is None):
        raise ValueError("l'écran de la carte reçoit la connaissance ET son dépôt, ou aucun des deux")
    c = await derniere(depot, emetteur)
    v = await validation_en_vigueur(depot, emetteur)
    pieces = None
    if connaissance is not None:
        from . import ecran
        validations = [S.depuis_dict(C.Validation, dict(x)) for x in await depot.validations(emetteur)]
        pieces = await ecran.pieces_a_l_ecran(ecran.pieces_de(None if c is None else c.carte, validations),
                                              connaissance=connaissance, connaissance_depot=connaissance_depot)
    section = _section()
    return {
        "pieces": pieces,
        "regles_validation": {k: int(section[k]) for k in ("motif_min", "debats_min", "debats_max")},
        "emetteur": emetteur,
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
                                         "relecture": None if c.relecture is None else S.vers_dict(c.relecture),
                                         "depense_usd": c.depense().total_usd, "en_echec": list(c.en_echec())},
        "cartes": [{"rang": h["rang"], "le": h["le"], "empreinte": h["empreinte"]} for h in await depot.cartes(emetteur)],
        "validations": [dict(x) for x in await depot.validations(emetteur)],
        "validation_en_vigueur": None if v is None else {**S.vers_dict(v),
                                                         "sur_la_carte_en_vigueur": c is not None and v.carte == c.empreinte},
    }
