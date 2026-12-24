"""La durée (lot 4, partie gratuite) : ce que nos chiffres supposent APRÈS l'année 5, dit en clair (pur). Voir `contrat.py`.

*Ce que ferait un vrai fonds* : la valeur se joue surtout après les années détaillées. Le directeur de la recherche demande : combien de temps l'avantage
dure-t-il, et qu'est-ce qui l'use ? Constaté le 2026-12-24 : une marge de long terme égale à celle des meilleures années, dont même le bas ne revient pas à
une année publiée deux ans plus tôt ; un produit vendu qui croît sans fin, alors que son brevet en a une.

Rien n'est proposé ici : sans cas comparables, le bon niveau reste indécis. Le constat nomme la case, l'écart, et ce qui trancherait.
"""
from __future__ import annotations

from typing import Any, Mapping

from . import contrat as C


def _marge(parts: Mapping[str, float], postes: list[str]) -> float | None:
    return 1 - sum(parts[p] for p in postes) if all(p in parts for p in postes) else None


def duree(plan: Mapping[str, Any]) -> tuple[list[C.Jugement], list[str]]:
    """Les constats, et ce qui empêche de conclure. `plan` : celui de M8, avec `normal`, `passe` et `sans_fin`."""
    postes = list(C.referentiel()["argent"]["charges"])
    return _marge_de_long_terme(plan, postes) + _produits_sans_fin(plan), _manques(plan, postes)


def _manques(plan: Mapping[str, Any], postes: list[str]) -> list[str]:
    absents = [plan.get("noms", {}).get(p, p) for p in postes if p not in plan.get("normal", {})]
    if absents:
        return [f"la marge de dans dix ans ne se lit pas : pas de niveau normal en part des ventes pour {', '.join(absents)}"]
    return [] if any(_marge(x["parts"], postes) is not None for x in plan.get("passe", ())) else ["la marge de dans dix ans ne se compare à rien : aucun exercice publié complet au classeur"]


def _marge_de_long_terme(plan: Mapping[str, Any], postes: list[str]) -> list[C.Jugement]:
    """La marge de long terme, face à la plus basse publiée. Dit seulement si même son bas reste au-dessus : la fourchette ne contient alors aucune usure."""
    normal = plan.get("normal", {})
    passe = [(m, x) for x in plan.get("passe", ()) if (m := _marge(x["parts"], postes)) is not None]
    if any(p not in normal for p in postes) or not passe:
        return []
    central, bas = (1 - sum(normal[p][i] for p in postes) for i in (1, 2))
    pire, annee = min(passe, key=lambda z: z[0])
    if bas <= pire:
        return []
    poste = max(postes, key=lambda p: annee["parts"][p] - normal[p][1])
    ventes = plan["annees"][-1]["ventes"][1]
    m = plan["monnaie"]
    return [C.Jugement("duree", C.CONSTAT, ("#couts", poste), "part_normative", ("",), "un avantage que rien n'use",
                       f"dans dix ans, nos chiffres gardent {100 * central:.0f} % de marge d'exploitation, {100 * bas:.0f} % au bas ; la société faisait {100 * pire:.0f} % à l'exercice {annee['fin'][:7]}, "
                       f"et même notre bas n'y revient pas. Y revenir coûterait {(central - pire) * ventes / 1e9:,.0f} Md{m} de résultat par an sur les ventes de la cinquième année ; l'écart vient surtout de la ligne "
                       f"« {plan.get('noms', {}).get(poste, poste)} »",
                       vu={"": tuple(normal[poste])}, condition="concurrence, clients qui négocient, ou ventes moins fortes sur les mêmes dépenses",
                       changerait="des sociétés comparables ayant tenu ce niveau de marge dix ans, ou l'inverse")]


def _produits_sans_fin(plan: Mapping[str, Any]) -> list[C.Jugement]:
    return [C.Jugement("duree", C.CONSTAT, tuple(x["ligne"]), "croissance_de_long_terme", ("",), "un produit sans fin",
                       f"« {x['nom']} » croît de {100 * x['croissance']:.0f} % par an sans limite, alors que le même produit perd sa protection vers {x['fin']:.0f} dans ses autres usages",
                       condition=f"copies autorisées vers {x['fin']:.0f}", changerait="une protection propre à cet usage, plus longue que les autres") for x in plan.get("sans_fin", ())]
