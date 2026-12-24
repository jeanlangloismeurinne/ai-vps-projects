"""Ce que disent les comparables : la marge du métier, l'usure d'une marge exceptionnelle, une vraie chute des ventes (pur, gratuit). Voir `contrat.py`.

La table : toutes les sociétés déposant leurs comptes au registre américain au-dessus d'un milliard de ventes, depuis 2009 (`tools/relever_societes_cotees.sh`, une fois l'an).
Une société compte UNE fois, par la médiane de ses propres années : dix départs de la même société ne sont pas dix preuves. Trop peu de sociétés : rien n'est dit.
"""
from __future__ import annotations

import json
import statistics
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import contrat as C

VENTES, MARGE, RECHERCHE, CEDE = 0, 1, 2, 3


@lru_cache(maxsize=1)
def table() -> Mapping[str, Any]:
    return json.loads((Path(__file__).parent / "societes_cotees.json").read_text(encoding="utf-8"))


def retenu(numero: str) -> str:
    return numero if numero in table()["societes"] else ""


@lru_cache(maxsize=1)
def _derniere() -> int:
    """La dernière année complète : la plus récente est encore en cours de dépôt."""
    return max(int(a) for s in table()["societes"].values() for a in s["ans"]) - 1


def _ans(n: str) -> dict[int, Sequence[Any]]:
    return {int(a): x for a, x in table()["societes"][n]["ans"].items()}


def _de_recherche(n: str) -> bool:
    return statistics.median(x[RECHERCHE] for x in _ans(n).values()) >= float(C.referentiel()["usure"]["recherche_min"])


def _industrie(etat: Mapping[str, Any]) -> list[str]:
    """Le même code d'industrie, et du même côté de la recherche : un code mêle des métiers. Constaté le 2026-12-24 : celui des puces contient les panneaux solaires, qui faisaient
    à eux seuls la moitié des pires chutes."""
    if not etat["industrie"]:
        return []
    cotes = [_de_recherche(n) for n in (etat["retenues"] or [etat["soi"]] if etat["soi"] or etat["retenues"] else [])]
    cote = sum(cotes) * 2 >= len(cotes)
    return [n for n, s in table()["societes"].items() if s["sic"] == etat["industrie"] and n != etat["soi"] and _de_recherche(n) == cote]


def _otees(etat: Mapping[str, Any]) -> set[str]:
    """Ce qui ne revient pas par le code d'industrie : vos retraits, et qui fait ces produits pour lui-même."""
    return set(etat["otees"])


def _marge(n: str) -> float | None:
    ms = [x[MARGE] for x in _ans(n).values() if x[MARGE] is not None]
    return statistics.median(ms) if len(ms) >= int(C.referentiel()["metier"]["annees_min"]) else None


def metier(etat: Mapping[str, Any]) -> C.Metier | None:
    """Les sociétés de la liste ; moins de huit suivies, celles du même code d'industrie les complètent, disparues comprises, et c'est dit."""
    mini = int(C.referentiel()["metier"]["societes_min"])
    nommees = {n: m for n in etat["retenues"] if (m := _marge(n)) is not None}
    ms, complete = dict(nommees), False
    if len(ms) < mini:
        ms |= {n: m for n in _industrie(etat) if n not in _otees(etat) and (m := _marge(n)) is not None}
        complete = True
    if len(ms) < mini:
        return None
    ss = table()["societes"]
    meilleure = max(((ss[n]["nom"], a, x[MARGE]) for n in (nommees or ms) for a, x in _ans(n).items() if x[MARGE] is not None), key=lambda z: z[2])
    return C.Metier(statistics.median(ms.values()), len(ms), len(nommees), complete, etat["industrie_dite"], meilleure)


def avant_recherche(etat: Mapping[str, Any]) -> tuple[float, float, float] | None:
    """Les sociétés de `metier`, et la même règle pour les compléter : une voix chacune, par la médiane de ses années."""
    mini, ans = int(C.referentiel()["metier"]["societes_min"]), int(C.referentiel()["metier"]["annees_min"])

    def une(n: str) -> float | None:
        xs = [x[MARGE] + x[RECHERCHE] for x in _ans(n).values() if x[MARGE] is not None]
        return statistics.median(xs) if len(xs) >= ans else None
    noms = list(etat["retenues"])
    if sum(une(n) is not None for n in noms) < mini:
        noms = list(dict.fromkeys((*noms, *(n for n in _industrie(etat) if n not in _otees(etat)))))
    xs = [x for n in noms if (x := une(n)) is not None]
    if len(xs) < mini:
        return None
    _, milieu, haut = statistics.quantiles(xs, n=4, method="inclusive")
    return milieu, haut, min(2 * haut - milieu, 1.0)


@lru_cache(maxsize=1)
def usure() -> C.Usure | None:
    """Sur toutes les sociétés de recherche suivies `horizon` ans : arrivée = normale + `garde` × (départ − normale). Les rivaux seuls ne le disent pas : aucun n'est parti d'assez haut."""
    r = C.referentiel()["usure"]
    h, paires = int(r["horizon"]), []
    for n in table()["societes"]:
        y = _ans(n)
        z = [(y[a][MARGE], y[a + h][MARGE]) for a in y if a + h in y and a + h <= _derniere() and None not in (y[a][MARGE], y[a + h][MARGE])
             and y[a][RECHERCHE] >= float(r["recherche_min"]) and float(r["marge_min"]) < y[a][MARGE] < 1]
        if z:
            paires.append((statistics.median(p for p, _ in z), statistics.median(q for _, q in z)))
    if len(paires) < 30:
        return None
    pente, base = statistics.linear_regression(*zip(*paires))
    haut = [q - base - pente * p for p, q in paires if p >= float(r["depart_haut"])]
    if len(haut) < int(C.referentiel()["metier"]["societes_min"]):
        return None
    q = statistics.quantiles(haut, n=4, method="inclusive")
    return C.Usure(pente, len(paires), h, (q[0], q[2]), len(haut), float(r["depart_haut"]))


def _pire(y: Mapping[int, Sequence[Any]], duree: int) -> tuple[float, int, int] | None:
    """(recul, année du sommet, durée) de la pire chute, années suivies une à une ; une branche cédée dans l'intervalle n'est pas une chute."""
    out = None
    for a in y:
        for k in range(1, duree + 1):
            if any(a + j not in y or y[a + j][CEDE] for j in range(k + 1)) or a + k > _derniere():
                break
            z = (y[a + k][VENTES] / y[a][VENTES] - 1, a, k)
            out = z if out is None or z < out else out
    return out


def chute(etat: Mapping[str, Any]) -> C.Chute | None:
    """La liste ET son industrie : une chute est rare, huit rivaux n'en montrent pas assez."""
    r, ss = C.referentiel()["chute"], table()["societes"]
    groupe = [n for n in dict.fromkeys((*etat["retenues"], *_industrie(etat))) if n not in _otees(etat)]
    pires = sorted((z, n) for n in groupe if (z := _pire(_ans(n), int(r["duree_max"]))) is not None)
    tombees = [(z, n) for z, n in pires if z[0] <= -float(r["recul_min"])]
    quart = tombees[:max(int(r["societes_min"]), round(len(pires) * float(r["quart"])))]
    if len(quart) < int(r["societes_min"]):
        return None
    points, appuis = [], []
    for j in range(1, int(r["suite"]) + 1):
        v = [_ans(n)[a + j][VENTES] / _ans(n)[a][VENTES] for (_, a, _), n in quart if a + j in _ans(n)]
        if len(v) < int(r["points_min"]):
            break
        points.append(statistics.median(v))
        appuis.append(len(v))
    return C.Chute(tuple(points), tuple(appuis), tuple((ss[n]["nom"], a, d) for (d, a, _), n in quart), len(pires), len(tombees), etat["industrie_dite"])


@lru_cache(maxsize=256)
def croissances(ventes: float, annees: int, multiple: float) -> tuple[int, int, tuple[str, int, float]] | None:
    """« Aussi haut » : au moins la moitié de `ventes`."""
    par: dict[str, tuple[int, float]] = {}
    for n, s in table()["societes"].items():
        y = _ans(n)
        for a, x in y.items():
            z = y.get(a + annees)
            if x[VENTES] * 1e6 >= ventes * .5 and z is not None and a + annees <= _derniere():
                par[s["nom"]] = max(par.get(s["nom"], (0, 0.0)), (a, z[VENTES] / x[VENTES]), key=lambda k: k[1])
    if len(par) < int(C.referentiel()["metier"]["societes_min"]):
        return None
    nom, (a, m) = max(par.items(), key=lambda k: k[1][1])
    return len(par), sum(m_ >= multiple for _, m_ in par.values()), (nom, a, m)
