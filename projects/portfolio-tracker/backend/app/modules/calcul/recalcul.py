"""Recalculer un calcul rangé quand un de ses jugements change, sans modèle.

*Ce que ferait un vrai fonds* : le gérant n'est pas d'accord avec une hypothèse ; il la change dans la case et regarde le total bouger.
Le reste du calcul, ses faits et sa formule, ne bouge pas.
"""
from __future__ import annotations

import math
from typing import Any, Mapping

from . import contrat as C
from . import gabarits as G

Trio = tuple[float, float, float]


def _borne(unite: str, t: Trio) -> str:
    b, c, h = t
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in t) or not b <= c <= h:
        return "bas ≤ central ≤ haut est attendu"
    if unite == "part" and not (0 <= b and h <= 1):
        return "une part va de 0 à 1"
    if unite in ("ratio", "an") and b <= 0:
        return "une valeur positive est attendue"
    if unite == "ajout" and b < 0:
        return "zéro ou plus est attendu"
    if unite == "croissance" and not (-0.9 < b and h < 3):
        return "une croissance par trimestre entre -90 % et +300 % est attendue"
    return ""


def cumul(calcul: Mapping[str, Any]) -> Trio | None:
    """Le facteur que cette année d'un calcul rangé laisse à la suivante (`gabarits.CUMULES`) ; None s'il n'y en a pas."""
    t = {x["id"]: (float(x["bas"]), float(x["central"]), float(x["haut"])) for x in calcul["termes"]}
    return G.cumul(str(calcul["nom"]), t, t)


def recalculer(calcul: Mapping[str, Any], jugements: Mapping[str, Trio]) -> dict[str, Any]:
    """Le même calcul rangé (nom, bas, central, haut, termes), les `jugements` donnés remplacés. Refusé si le calcul n'est pas un calcul type,
    si le terme n'est pas un jugement, ou si la formule ne redonne pas d'abord le chiffre rangé."""
    n = str(calcul["nom"])
    if n not in G.DEF:
        raise C.FormuleRefusee(f"« {n} » est une formule libre : un jugement seul ne s'y corrige pas ; corrigez le chiffre de l'année")
    t = {x["id"]: (float(x["bas"]), float(x["central"]), float(x["haut"])) for x in calcul["termes"]}
    genre = {x["id"]: (x["genre"], x["unite"]) for x in calcul["termes"]}
    o: dict[str, Any] = {k: v for k, v in t.items() if genre[k][0] != C.JUGEMENT}
    j = {k: v for k, v in t.items() if genre[k][0] == C.JUGEMENT}
    if n == "prolonger_les_ventes":                     # la distance n'est pas rangée : elle se relit dans le chiffre
        g = t["croissance_par_trimestre"][1]
        if g == 0:
            raise C.FormuleRefusee("croissance centrale nulle : la distance ne se relit pas ; corrigez le chiffre de l'année")
        o["_trimestres"] = math.log(float(calcul["central"]) / t["ventes_recentes"][1]) / math.log(1 + g)
    temoin = G.calculer(n, o, j)
    if any(abs(a / float(calcul[k]) - 1) > 1e-6 for a, k in zip(temoin, ("bas", "central", "haut"))):
        raise C.FormuleRefusee(f"« {n} » ne redonne pas le chiffre rangé : rien ne se corrige dessus ; l'estimation est à refaire")
    for k, v in jugements.items():
        if k in ("ventes_annee_avant", G.DEJA) and k in o:         # l'année d'avant a été corrigée : celle-ci en part
            o[k] = v
            continue
        if k not in j:
            raise C.FormuleRefusee(f"« {k} » n'est pas un jugement de ce calcul")
        if m := _borne(genre[k][1], v):
            raise C.FormuleRefusee(f"{k} : {m}")
        j[k] = tuple(float(x) for x in v)  # type: ignore[assignment]
    b, c, h, w, _ = G.calculer(n, o, j)
    if not (math.isfinite(c) and c > 0):
        raise C.FormuleRefusee("le calcul corrigé ne donne plus de ventes")
    poids = dict(w)
    termes = [{**x, "poids": poids.get(x["id"], 0.0), **dict(zip(("bas", "central", "haut"), j.get(x["id"]) or o[x["id"]]))} for x in calcul["termes"]]
    return {**calcul, "bas": b, "central": c, "haut": h, "termes": termes}
