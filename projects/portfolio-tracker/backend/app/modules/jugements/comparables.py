"""Ce qui est arrivé aux autres (lot 4) : la marge et la croissance de toutes les sociétés cotées aux États-Unis, dix-sept ans durant (pur, gratuit).

*Ce que ferait un vrai fonds* : avant de défendre une marge de 60 % dans dix ans, on regarde combien l'ont tenue. Pas trois cas choisis : TOUTES les sociétés parties du
même niveau, celles qu'on a oubliées comprises. Constaté le 2026-12-24 : au-dessus de 40 % de marge, les sociétés de recherche ont perdu en dix ans l'essentiel
de l'écart ; les bourses, les réseaux de paiement et l'immobilier, presque rien. Une société se compare donc à celles qui vivent, ou non, de leur recherche.

Une société compte UNE fois, par la médiane de ses propres années : dix départs de la même société ne sont pas dix preuves. Trop peu de sociétés : rien n'est dit.
"""
from __future__ import annotations

import json
import statistics
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import contrat as C


@dataclass(frozen=True)
class Frequence:
    """Des sociétés parties d'au moins `seuil`, `annees` plus tard. `quartiles` : la variation de marge du quart le moins bon, de la moitié, du quart le meilleur."""
    seuil: float
    annees: int
    recherche: bool
    societes: int
    sorties: int                         # plus dans la table à l'arrivée : disparues, rachetées, ou passées sous le seuil de ventes
    quartiles: tuple[float, float, float]
    exemples: tuple[tuple[str, int, float, float], ...]      # (société, année, marge de départ, marge d'arrivée)


@lru_cache(maxsize=1)
def table() -> Mapping[str, Any]:
    return json.loads((Path(__file__).parent / "societes_cotees.json").read_text(encoding="utf-8"))


def _r() -> Mapping[str, Any]:
    return C.referentiel()["comparables"]


def _apres(seuil: float, plafond: float, recherche: bool, annees: int, t: Mapping[str, Any]) -> tuple[dict[str, list[tuple[int, float, float]]], set[str]]:
    """Par société : (année, marge, marge `annees` plus tard) pour chaque départ d'au moins `seuil` ; et celles qu'on ne retrouve jamais."""
    suivies: dict[str, list[tuple[int, float, float]]] = {}
    sorties: set[str] = set()
    derniere = max(int(a) for y in t["societes"].values() for a in y) - 1          # la dernière année est encore incomplète
    for nom, y in t["societes"].items():
        for a, (_, m, rd) in y.items():
            if m is None or not seuil <= m <= plafond or (rd >= float(_r()["recherche_min"])) != recherche or int(a) + annees > derniere:
                continue
            z = y.get(str(int(a) + annees))
            if z is None or z[1] is None:
                sorties.add(nom)
            else:
                suivies.setdefault(nom, []).append((int(a), m, z[1]))
    return suivies, sorties - set(suivies)


@lru_cache(maxsize=256)
def marges(depart: float, *, recherche: bool) -> Frequence | None:
    """`marges_dans` sur la table rangée ; la page éprouve plusieurs jeux de chiffres à la fois."""
    return marges_dans(table(), round(depart, 3), recherche=recherche)


def marges_dans(t: Mapping[str, Any], depart: float, *, recherche: bool) -> Frequence | None:
    """Le groupe le plus proche de `depart` qui compte assez de sociétés : le seuil descend d'un cran jusque-là, sans jamais passer sous le plancher."""
    r = _r()
    n, pas = int(r["horizon"]), float(r["cran"])
    seuil = int(depart / pas + 1e-9) * pas
    while seuil >= float(r["plancher"]) - 1e-9:
        suivies, sorties = _apres(seuil, min(1.0, depart + 2 * pas), recherche, n, t)
        if len(suivies) >= int(r["societes_min"]):
            par = {nom: statistics.median(b - a for _, a, b in xs) for nom, xs in suivies.items()}
            q = statistics.quantiles(par.values(), n=4, method="inclusive")
            proches = sorted(((nom, *min(xs, key=lambda z: abs(z[1] - depart))) for nom, xs in suivies.items()), key=lambda z: (abs(z[2] - depart), z[0]))
            return Frequence(round(seuil, 4), n, recherche, len(suivies), len(sorties), (q[0], q[1], q[2]), tuple(proches[:int(r["exemples"])]))
        seuil -= pas
    return None


@lru_cache(maxsize=256)
def croissances(ventes: float, annees: int, multiple: float) -> tuple[int, int, tuple[str, int, float]] | None:
    return croissances_dans(table(), ventes, annees, multiple)


def croissances_dans(t: Mapping[str, Any], ventes: float, annees: int, multiple: float) -> tuple[int, int, tuple[str, int, float]] | None:
    """(sociétés parties d'aussi haut, celles qui ont fait au moins `multiple` en `annees`, la meilleure) ; « aussi haut » : au moins la moitié de `ventes`, l'échelle où la taille freine."""
    r = _r()
    derniere = max(int(a) for y in t["societes"].values() for a in y) - 1
    par: dict[str, tuple[int, float]] = {}
    for nom, y in t["societes"].items():
        for a, x in y.items():
            z = y.get(str(int(a) + annees))
            if x[0] * 1e6 >= ventes * float(r["taille"]) and z is not None and int(a) + annees <= derniere:
                par[nom] = max(par.get(nom, (0, 0.0)), (int(a), z[0] / x[0]), key=lambda k: k[1])
    if len(par) < int(r["societes_min"]):
        return None
    nom, (a, m) = max(par.items(), key=lambda k: k[1][1])
    return len(par), sum(m_ >= multiple for _, m_ in par.values()), (nom, a, m)
