"""Le cœur de la carte (M6, lot 1) : les paramètres, les segments publiés, le contrôle d'exhaustivité. Pur."""
from __future__ import annotations

import copy
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import contrat as C

_REF = Path(__file__).with_name("referentiel.json")
_CLES_LECTURE = ("modele", "temperature", "max_jetons", "auteur", "mots_intercales_max", "passages_max",
                 "lignes_voisines", "caracteres_voisins", "expressions", "consigne_listes", "consigne_elements")


def valider(r: Mapping[str, Any]) -> None:
    """Lève `ReferentielInvalide` sur des paramètres incomplets : une lecture réglée de travers aurait l'air juste."""
    if not str(r.get("version", "")).strip():
        raise C.ReferentielInvalide("version absente")
    lec = r.get("lecture")
    if not isinstance(lec, Mapping):
        raise C.ReferentielInvalide("section « lecture » absente")
    manque = [k for k in _CLES_LECTURE if k not in lec]
    if manque:
        raise C.ReferentielInvalide(f"lecture : paramètre(s) absent(s) {manque}")
    if not lec["expressions"] or not all(isinstance(e, str) and e.strip() for e in lec["expressions"]):
        raise C.ReferentielInvalide("lecture : aucune expression, ou une expression vide")
    for statut in C.STATUTS:
        if statut not in lec["consigne_elements"]:
            raise C.ReferentielInvalide(f"la consigne ne nomme pas le statut {statut!r}")
    if int(r.get("couverture", {}).get("nom_min_caracteres", 0)) < 1:
        raise C.ReferentielInvalide("couverture : nom_min_caracteres absent ou nul")


@lru_cache(maxsize=1)
def _charge() -> dict[str, Any]:
    r = json.loads(_REF.read_text(encoding="utf-8"))
    valider(r)
    return r


def referentiel() -> dict[str, Any]:
    return copy.deepcopy(_charge())


def forme(texte: str) -> str:
    """Forme comparable d'un nom : sans accents ni casse, ponctuation et espaces réduits à une espace."""
    t = unicodedata.normalize("NFKD", texte or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).casefold()
    t = t.replace("&amp;", "&").replace("’", "'")
    return " ".join(re.findall(r"[\w&]+", t))


# ── Les segments publiés (comptes de M4, relevés par le code) ────────────────────────────────────────

def segments_publies(comptes: Any) -> tuple[C.EntreeDeListe, ...]:
    v = getattr(comptes, "ventilation", None) if comptes is not None else None
    if v is None:
        return ()
    libelles: dict[tuple[str, str], str] = {}
    for c in v.cellules:
        libelles.setdefault((c.axe, c.membre), c.libelle or c.membre)
    vus: set[tuple[str, str]] = set()
    out: list[C.EntreeDeListe] = []
    for d in v.decoupages:
        for m in d.membres:
            if (d.axe, m) in vus:
                continue
            vus.add((d.axe, m))
            out.append(C.EntreeDeListe(source=C.SEGMENT_PUBLIE, nom=libelles.get((d.axe, m), m), axe=d.axe,
                                       membre=m))
    return tuple(out)


def membre_de(texte: str, segments: Sequence[C.EntreeDeListe]) -> C.EntreeDeListe | None:
    """Le segment désigné par son identifiant ou son libellé (forme comparable) ; None s'il n'est pas publié."""
    f = forme(texte)
    for s in segments:
        if f and (f == forme(s.membre) or f == forme(s.nom)):
            return s
    return None


# ── Le contrôle d'exhaustivité (G3) ──────────────────────────────────────────────────────────────────

def _couvre(nom_element: str, nom_liste: str, minimum: int) -> bool:
    a, b = forme(nom_element), forme(nom_liste)
    if len(b) < minimum or len(a) < minimum:
        return a == b and bool(a)
    return b in a or a in b


def couvrir(elements: Sequence[C.Element], listes: Sequence[C.EntreeDeListe],
            ref: Mapping[str, Any]) -> tuple[C.EntreeDeListe, ...]:
    """Chaque entrée de liste avec les clés des éléments qui la couvrent : un segment publié par un élément
    rattaché à lui (un nom écrit qui désigne un segment publié aussi) ; un autre nom écrit par un élément dont le
    nom le contient ou qu'il contient."""
    minimum = int(ref["couverture"]["nom_min_caracteres"])
    segments = [e for e in listes if e.source == C.SEGMENT_PUBLIE]
    out = []
    for e in listes:
        seg = e if e.source == C.SEGMENT_PUBLIE else membre_de(e.nom, segments)
        if seg is not None:
            # un segment publié, ou un nom écrit qui en désigne un : couvert par les lignes qui s'y rattachent
            par = tuple(el.cle() for el in elements if seg.membre in el.segments)
        else:
            par = tuple(el.cle() for el in elements if _couvre(el.nom, e.nom, minimum))
        out.append(C.EntreeDeListe(source=e.source, nom=e.nom, axe=e.axe, membre=e.membre, piece=e.piece,
                                   couvert_par=tuple(dict.fromkeys(par))))
    return tuple(out)
