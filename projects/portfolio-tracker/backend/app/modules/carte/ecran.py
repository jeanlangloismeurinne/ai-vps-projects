"""Les pièces de la carte telles que l'écran les montre (lot 3c, G10 — K12/K14 restants) : pour chaque phrase
citée, les lignes du document autour d'elle, les siennes SURLIGNÉES, sa page quand le document est un PDF, et ce
que vaut sa source AUJOURD'HUI (M3 la qualifie au jour de la lecture, rien n'est rangé avec la carte).

Ce que ferait un vrai fonds : le gérant qui relit la carte ne croit pas une phrase sur parole, il la voit à sa
place dans le document, avec la page à ouvrir, et il sait si la source tient encore (révoquée depuis : signalé).

Les lignes se lisent dans la lecture SOUS LAQUELLE la pièce a été citée (son lecteur) : une nouvelle version du
lecteur ne déplace pas un surlignage. La page ne se dit que si cette lecture est la courante (M3 ne garde les pages
que des lectures courantes) ; sinon, le dire. Rien ici ne dépense ni n'écrit.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any, Iterable

from app.modules.connaissance import contrat as K

from . import contrat as C


def pieces_de(carte: C.Carte | None, validations: Iterable[C.Validation] = ()) -> list[C.Piece]:
    """Toutes les pièces que l'écran montre : métiers et sous-marchés, éléments, listes, débats proposés, débats
    validés, axes de suivi proposés et retenus."""
    out: list[C.Piece] = []
    if carte is not None:
        for m in carte.metiers:
            out.extend([m.piece] if m.piece is not None else [])
            out.extend(s.piece for s in m.sous_marches if s.piece is not None)
        for e in carte.elements:
            out.extend(e.pieces)
        out.extend(l.piece for l in carte.listes if l.piece is not None)
        out.extend(d.piece for d in carte.debats)
        out.extend(a.piece for a in carte.axes)
    for v in validations:
        out.extend(d.piece for d in v.debats if d.piece is not None)
        out.extend(a.piece for a in v.axes if a.piece is not None)
    return out


def page_de(pages: Iterable[tuple[int, int]], ligne: int) -> int | None:
    """La page d'une ligne : celle de la dernière page qui commence à cette ligne ou avant. None : pas de page."""
    page = None
    for premiere, numero in sorted(pages):
        if premiere <= ligne:
            page = numero
    return page


async def pieces_a_l_ecran(pieces: Iterable[C.Piece], *, connaissance: K.Connaissance,
                           connaissance_depot: K.Depot) -> dict[str, dict[str, Any]]:
    """Par identifiant de pièce M3 : son contexte surligné, ses pages, ce que vaut sa source. Une pièce que la base
    de connaissance ne connaît pas, ou dont la lecture a disparu, est NOMMÉE (`manque`), jamais omise."""
    reglage = C.referentiel()["ecran"]
    autour, citees_max = int(reglage["lignes_autour"]), int(reglage["lignes_citees_max"])
    lues = {p.piece.identifiant: p for p in connaissance.pieces}
    courantes = {l.empreinte: l for l in connaissance.lectures}
    out: dict[str, dict[str, Any]] = {}
    for piece in pieces:
        ident = str(piece.origines.get("piece") or "")
        if not ident or ident in out:
            continue
        pl = lues.get(ident)
        if pl is None:
            out[ident] = {"manque": "pièce inconnue de la base de connaissance : ni lignes ni valeur de la source",
                          "valeur": None, "contexte": [], "pages": None}
            continue
        p = pl.piece
        fin_montree = min(p.ligne_fin, p.ligne_debut + citees_max - 1)
        manque = ""
        try:
            lignes = await K.lire_lignes(connaissance_depot, p.empreinte, p.lecteur, p.ligne_debut - autour,
                                         fin_montree + autour)
        except KeyError:
            lignes, manque = (), f"la lecture {p.lecteur} du document n'existe plus : lignes non montrées"
        premiere = max(p.ligne_debut - autour, 1)
        contexte = [{"n": premiere + i, "texte": t, "citee": p.ligne_debut <= premiere + i <= fin_montree}
                    for i, t in enumerate(lignes)]
        courante = courantes.get(p.empreinte)
        if courante is not None and courante.lecteur == p.lecteur:
            pd, pf = page_de(courante.pages, p.ligne_debut), page_de(courante.pages, p.ligne_fin)
            pages = None if pd is None else {"debut": pd, "fin": pf}
            note_page = ""
        else:
            pages = None
            note_page = ("" if courante is None else
                         f"citée sous le lecteur {p.lecteur}, document relu depuis sous le lecteur {courante.lecteur} : "
                         "page non dite")
        out[ident] = {"manque": manque, "valeur": asdict(pl.valeur), "contexte": contexte, "pages": pages,
                      "note_page": note_page, "lignes_coupees": p.ligne_fin > fin_montree,
                      "autres_lignes": list(p.autres_lignes), "lecteur": p.lecteur}
    return out
