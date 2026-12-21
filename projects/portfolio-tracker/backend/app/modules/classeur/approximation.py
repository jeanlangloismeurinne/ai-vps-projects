"""Approximations du classeur (M7, lot 5 — arbitrage du 2026-12-21) : pur, sans base, sans réseau, sans modèle.

*Ce que ferait un vrai fonds* : quand la taille d'un marché n'est publiée nulle part, l'analyste la reconstruit depuis
des grandeurs observables (véhicules vendus × part à forte autonomie × électronique par véhicule). Il vérifie que les
unités se composent jusqu'au chiffre d'affaires, puis il juge l'approximation sur le passé : le lien entre la grandeur
et les ventes publiées de la ligne est-il stable ? prédit-il la dernière période sans l'avoir vue ? À chaque
publication, il compare le prévu au réalisé et cherche quelle grandeur s'est trompée.

Ce que le fonds décide (seuils, nombre de points) est au référentiel, section `calage`. Seul `contrat.py` est lu du
dehors.
"""
from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

from . import contrat as C


# ── La composition des dimensions ───────────────────────────────────────────────────────────────────

def _somme(dims: Sequence[Mapping[str, int]]) -> dict[str, int]:
    out: dict[str, int] = {}
    for d in dims:
        for k, e in d.items():
            out[k] = out.get(k, 0) + int(e)
    return {k: e for k, e in out.items() if e}


def dimension(ref: Mapping[str, Any], methode: str) -> dict[str, int]:
    """La dimension du produit des moteurs `produit` de la méthode (exposants additionnés, les nuls retirés)."""
    m = ref["methodes"][methode]
    return _somme([ref["variables"][v]["dimension"] for v in m.get("produit", ())])


def defauts_des_produits(ref: Mapping[str, Any]) -> list[str]:
    """Ce qui rend une méthode-produit incohérente : un moteur du produit absent des moteurs, sans dimension, ou des
    dimensions qui ne se composent pas jusqu'à celle de la variable de base. Lu par `coeur.valider`."""
    out = []
    base = ref["variables"][ref["variable_de_base"]]
    if "dimension" not in base:
        return ["variable de base sans dimension"]
    cible = _somme([base["dimension"]])
    for mid, m in ref["methodes"].items():
        if mid.startswith("_") or "produit" not in m:
            continue
        for v in m["produit"]:
            if v not in m["moteurs"]:
                out.append(f"méthode {mid} : {v} est dans le produit mais pas parmi les moteurs")
            elif "dimension" not in ref["variables"][v]:
                out.append(f"méthode {mid} : {v} sans dimension")
        if out:
            continue
        d = dimension(ref, mid)
        if d != cible:
            out.append(f"méthode {mid} : le produit a la dimension {d}, le chiffre d'affaires {cible}")
    return out


# ── Le calage sur les colonnes publiées ─────────────────────────────────────────────────────────────

def _tendance(ys: Sequence[float]) -> tuple[float, float]:
    """Moindres carrés sur le rang (0, 1, …) : (ordonnée, pente). Un seul point : pente nulle."""
    n = len(ys)
    if n < 2:
        return (ys[0] if ys else 0.0), 0.0
    xm, ym = (n - 1) / 2, sum(ys) / n
    sxx = sum((i - xm) ** 2 for i in range(n))
    pente = sum((i - xm) * (y - ym) for i, y in enumerate(ys)) / sxx
    return ym - pente * xm, pente


def caler(ventes: Sequence[tuple[str, float]], observable: Sequence[tuple[str, float]], *,
          ref: Mapping[str, Any] | None = None) -> C.Calage:
    if ref is None:
        from . import coeur
        ref = coeur.referentiel()
    p = ref["calage"]
    points_min, disp_max, hors_max = int(p["points_min"]), float(p["dispersion_max"]), \
        float(p["ecart_hors_echantillon_max"])
    obs = {c: float(v) for c, v in observable}
    liens, ecartees = [], []
    for col, v in ventes:
        o = obs.get(col)
        if o is None or not o > 0 or v is None or float(v) < 0:
            ecartees.append(col)
            continue
        liens.append((col, float(v) / o))
    motif = f"colonnes sans grandeur observable positive ou sans ventes : {', '.join(ecartees)}" if ecartees else ""
    if not liens:
        return C.Calage(C.FAIBLE, (), None, None, None, None, None, None,
                        "; ".join(x for x in ("aucune colonne commune aux ventes et à la grandeur", motif) if x))
    ys = [y for _, y in liens]
    n = len(ys)
    a, b = _tendance(ys)
    residus = [y - (a + b * i) for i, y in enumerate(ys)]
    moyenne = sum(ys) / n
    dispersion = (math.sqrt(sum(r * r for r in residus) / n) / moyenne) if moyenne > 0 else None
    marge = max(abs(r) for r in residus)
    central = max(0.0, a + b * n)
    bas, haut = max(0.0, central - marge), central + marge
    hors, predit = None, None
    if n >= 3:
        a2, b2 = _tendance(ys[:-1])
        prevu = a2 + b2 * (n - 1)
        hors = abs(ys[-1] - prevu) / ys[-1] if ys[-1] > 0 else None
        predit = None if hors is None else hors <= hors_max
    if n < points_min:
        statut = C.FAIBLE
        motif = "; ".join(x for x in (f"{n} colonne(s) publiée(s), il en faut {points_min} pour juger", motif) if x)
    elif dispersion is None or dispersion > disp_max:
        statut = C.ERRATIQUE
        motif = "; ".join(x for x in (f"le lien s'écarte de sa tendance de {dispersion:.0%} (au plus {disp_max:.0%})"
                                      if dispersion is not None else "lien moyen nul", motif) if x)
    else:
        statut = C.STABLE
    return C.Calage(statut, tuple(liens), dispersion, bas, central, haut, hors, predit, motif)


# ── Prévu contre réalisé ────────────────────────────────────────────────────────────────────────────

def decomposer_ecart(prevu: Mapping[str, float], realise: Mapping[str, float]) -> C.EcartDecompose:
    """Pour un produit de moteurs, ln(réalisé ÷ prévu) est la somme des ln de chaque moteur : la part de chacun dans
    l'écart est exacte. Un moteur nul, négatif ou absent d'un côté rend l'écart non décomposable, dit."""
    vars_ = sorted(set(prevu) | set(realise))
    manque = [v for v in vars_ if v not in prevu or v not in realise
              or not float(prevu[v]) > 0 or not float(realise[v]) > 0]
    if manque or not vars_:
        return C.EcartDecompose(total=0.0, moteurs=(),
                                motif="non décomposable : moteur absent, nul ou négatif — " + ", ".join(manque))
    rapports = {v: float(realise[v]) / float(prevu[v]) for v in vars_}
    logs = {v: math.log(r) for v, r in rapports.items()}
    lt = sum(logs.values())
    total = math.exp(lt)
    if abs(lt) < 1e-12:
        return C.EcartDecompose(total=total, moteurs=tuple((v, rapports[v], 0.0) for v in vars_),
                                motif="aucun écart d'ensemble : le réalisé égale le prévu (des écarts de moteurs peuvent se compenser, "
                                      "lus dans leurs rapports)")
    return C.EcartDecompose(total=total, moteurs=tuple((v, rapports[v], logs[v] / lt) for v in vars_))
