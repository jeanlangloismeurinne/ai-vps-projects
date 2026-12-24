"""Le scénario noir : une VRAIE chute, telle que le métier en a connu (pur, gratuit). Voir `contrat.py`.

*Ce que ferait un vrai fonds* : il ne demande pas « et si nos prévisions étaient au bas de leur fourchette ? », mais « et si les ventes tombaient, comme elles sont déjà tombées dans ce
métier ? ». Constaté le 2026-12-24 : la pire cause trouvée laissait les ventes doubler en trois ans, parce qu'elle poussait chaque chiffre au bout de SA propre fourchette.

Les ventes suivent la chute du quart le plus touché des sociétés du métier ; les coûts restent ceux de l'année d'avant : une société qui déçoit ne coupe pas ses dépenses le jour même.
Aucune probabilité n'est affichée : la fréquence des chutes passées est dite, rien de plus.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Mapping

from . import argent as A
from . import contrat as C


def _resultats(plan: C.Plan, r: Mapping[str, Any]) -> list[float]:
    return [a.ventes[1] - sum(A._montant(a, p, a.ventes[1]) or 0.0 for p in r["charges"]) for a in plan.annees]


def _figer(plan: C.Plan, i: int, suite: tuple[float, ...], r: Mapping[str, Any]) -> C.Plan:
    """Le plan où les ventes tombent après l'année `i` : la trajectoire appliquée aux ventes de cette année-là, puis tenue ; les dépenses au montant de cette année-là."""
    avant, annees = plan.annees[i], []
    v0 = avant.ventes[1]
    figes = (*r["charges"], r["investissements"], *r["sans_sortie_d_argent"])
    for j, a in enumerate(plan.annees):
        if j <= i:
            annees.append(a)
            continue
        v = v0 * suite[min(j - i, len(suite)) - 1]
        couts = {p: ("montant", (m, m, m)) if p in figes and (m := A._montant(avant, p, v0)) is not None else x for p, x in a.couts.items()}
        annees.append(replace(a, ventes=(v, v, v), couts=couts))
    return replace(plan, annees=tuple(annees))


def noir(plan: C.Plan, brut: Mapping[str, Any], chute: Any, developpement: Any = ()) -> dict[str, Any]:
    """`chute` : `comparables.contrat.Chute` ou None. Rend ce que l'écran montre ; `genre` : « chute » (une activité établie), « produit » (tout tient à un produit à venir), ou vide avec `pourquoi`."""
    r, n = C.referentiel()["argent"], C.referentiel()["noir"]
    etablie = len(brut.get("passe") or ()) >= int(n["exercices_min"])
    if not etablie:
        return _un_seul_produit(developpement, n)
    if chute is None:
        return {"genre": "", "pourquoi": "trop peu de sociétés du métier ont connu une chute des ventes dans la table : la liste des comparables est à compléter"}
    i = int(n["annee_de_la_chute"]) - 2
    if len(plan.annees) < i + 3:
        return {"genre": "", "pourquoi": "le plan est trop court pour y placer une chute"}
    apres = _figer(plan, i, chute.trajectoire, r)
    (c0, m0), (c1, _) = A._chemin(plan, C.CENTRAL, r), A._chemin(apres, C.CENTRAL, r)
    if c0 is None or c1 is None:
        return {"genre": "", "pourquoi": m0[0] if m0 else "la trésorerie du dernier bilan n'est pas au classeur"}
    r0, r1 = _resultats(plan, r), _resultats(apres, r)
    colonnes = [{"id": a.id, "fin": a.fin, "ventes": [a.ventes[1], b.ventes[1]], "resultat": [x, y], "caisse": [s, t]}
                for a, b, x, y, s, t in zip(plan.annees, apres.annees, r0, r1, c0.tresorerie, c1.tresorerie)]
    return {"genre": "chute", "pourquoi": "", "annees": colonnes, "a_partir_de": plan.annees[i + 1].id, "perte": sum(r0) - sum(r1), "a_lever": [c0.besoin, c1.besoin],
            "recul": min(chute.trajectoire) - 1, "societes": chute.societes, "tombees": chute.tombees, "retenues": len(chute.cas), "appuis": list(chute.appuis), "industrie": chute.industrie,
            "cas": [{"nom": x, "annee": a, "recul": d} for x, a, d in chute.cas[:int(n["cas_montres"])]]}


def _un_seul_produit(developpement: Any, n: Mapping[str, Any]) -> dict[str, Any]:
    """Sans ventes établies, aucune chute passée ne dit rien. Ce qui casse, c'est la molécule, pas un seul de ses usages : ils tombent ensemble."""
    par: dict[str, list[float]] = {}
    for d in developpement or ():
        if d.get("espere"):
            par.setdefault(d["ligne"][0], []).append(d["espere"])
    total = sum(map(sum, par.values()))
    if not total:
        return {"genre": "", "pourquoi": "pas encore d'exercices de ventes à éprouver, ni de produit à venir chiffré"}
    nom, xs = max(par.items(), key=lambda z: sum(z[1]))
    if sum(xs) < float(n["part_d_un_produit"]) * total:
        return {"genre": "", "pourquoi": "aucun produit à venir ne porte à lui seul l'essentiel des ventes attendues"}
    return {"genre": "produit", "pourquoi": "", "produit": nom, "usages": len(xs), "perte_a_venir": sum(xs), "part": sum(xs) / total}
