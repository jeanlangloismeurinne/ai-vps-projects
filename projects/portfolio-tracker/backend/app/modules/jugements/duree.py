"""La durée (lot 4, partie gratuite) : ce que nos chiffres supposent APRÈS l'année 5, dit en clair (pur). Voir `contrat.py`.

*Ce que ferait un vrai fonds* : la valeur se joue surtout après les années détaillées. Le directeur de la recherche demande : combien de temps l'avantage
dure-t-il, et qu'est-ce qui l'use ? Constaté le 2026-12-24 : une marge de long terme égale à celle des meilleures années, dont même le bas ne revient pas à
une année publiée deux ans plus tôt ; un produit vendu qui croît sans fin, alors que son brevet en a une.

Le jugement vient des comparables (module « Comparables ») : ils disent la marge du métier ; l'échantillon large ne dit plus que la vitesse à laquelle une marge exceptionnelle s'use.
Au-dessus de la fourchette, il faut une raison propre à la société. Sans assez de comparables, le constat nomme l'écart, et rien n'est proposé.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Mapping

from app.modules.comparables import contrat as Q

from . import contrat as C


def _marge(parts: Mapping[str, float], postes: list[str]) -> float | None:
    return 1 - sum(parts[p] for p in postes) if all(p in parts for p in postes) else None


def duree(plan: Mapping[str, Any], liste: Mapping[str, Any] | None = None) -> tuple[list[C.Jugement], list[str]]:
    """Les objections et constats, et ce qui empêche de conclure. `plan` : celui de M8, avec `normal`, `passe` et `sans_fin`."""
    postes = list(C.referentiel()["argent"]["charges"])
    face, tus = _face_aux_autres(plan, postes, liste)
    return (face or _marge_de_long_terme(plan, postes)) + _ventes_face_aux_autres(plan) + _produits_sans_fin(plan), _manques(plan, postes) + tus


def _depart(plan: Mapping[str, Any], postes: list[str]) -> tuple[float, float] | None:
    """(marge, recherche ÷ ventes) de l'année qui vient, coûts en part ou en montant."""
    a, parts = plan["annees"][0], {}
    for p in postes:
        if p not in a["couts"] or a["ventes"][1] <= 0:
            return None
        unite, trio = a["couts"][p]
        parts[p] = trio[1] if unite == "part" else trio[1] / a["ventes"][1]
    return 1 - sum(parts.values()), parts.get("recherche_developpement", 0.0)


def _face_aux_autres(plan: Mapping[str, Any], postes: list[str], liste: Mapping[str, Any] | None) -> tuple[list[C.Jugement], list[str]]:
    """La marge de dans dix ans, face à la marge du MÉTIER (les comparables) et à ce qu'une société garde, dix ans après, de son écart à la normale (toutes les sociétés de recherche).
    Au-dessus de la fourchette que cela donne, une objection ; l'écart se répartit sur les coûts au prorata, faute de savoir lequel cédera."""
    normal, d = plan.get("normal", {}), _depart(plan, postes)
    if d is None or any(p not in normal for p in postes) or d[1] < float(Q.referentiel()["usure"]["recherche_min"]):
        return [], []
    if not liste or not liste["le"] and not liste["retenues"]:
        return [], ["la marge de dans dix ans ne se compare pas encore : la liste des comparables n'est pas relevée"]
    m, u = Q.metier(liste), Q.usure()
    if m is None or u is None:
        return [], ["la marge de dans dix ans ne se compare pas : moins de huit comparables ont cinq ans de comptes dans la table"]
    if d[0] <= m.marge:
        return [], []
    juste = m.marge + u.garde * (d[0] - m.marge)
    plancher, plafond = juste + u.dispersion[0], juste + u.dispersion[1]
    m_haut, m_central, m_bas = (1 - sum(normal[p][i] for p in postes) for i in (0, 1, 2))
    n_central = juste if m_central > plafond else m_central
    n_bas, n_haut = min(m_bas, plancher, n_central), max(n_central, min(m_haut, plafond)) if m_central > plafond else m_haut
    if max(m_central - n_central, m_bas - n_bas) < float(C.referentiel()["comparables"]["ecart_min"]):
        return [], []
    poids = {p: normal[p][1] / sum(normal[q][1] for q in postes) for p in postes}
    noms, ventes = plan.get("noms", {}), plan["annees"][-1]["ventes"][1]
    qui = (f"{m.societes} sociétés du métier, dont {m.nommees} nommées par la société et les autres du même code d'industrie ({m.industrie})" if m.complete else f"{m.societes} comparables")
    dit = (f"dans dix ans, nos chiffres gardent {100 * m_central:.0f} % de marge d'exploitation, {100 * m_bas:.0f} % au bas, pour {100 * d[0]:.0f} % aujourd'hui. La marge médiane de {qui} est de {100 * m.marge:.0f} %. "
           f"Une société de recherche garde en moyenne {100 * u.garde:.0f} % de son écart à la normale dix ans après ({u.societes} sociétés suivies) : cela mène à {100 * juste:.0f} %, entre {100 * plancher:.0f} et "
           f"{100 * plafond:.0f} %" + (f". Aucun comparable n'est jamais parti d'aussi haut (la meilleure année : {m.meilleure[0].title()}, {100 * m.meilleure[2]:.0f} % en {m.meilleure[1]}) : ce chiffre est prolongé, pas observé"
                                       if d[0] > m.meilleure[2] else "")
           + (f". Le central proposé coûterait {(m_central - n_central) * ventes / 1e9:,.0f} Md{plan['monnaie']} de résultat par an sur les ventes de la cinquième année" if m_central > n_central else "")
           + ("" if liste["relue_le"] else ". Liste des comparables pas encore relue par vous"))
    out = []
    for p in postes:
        b, c, h = normal[p]
        b2, c2, h2 = b + (m_haut - n_haut) * poids[p], c + (m_central - n_central) * poids[p], h + (m_bas - n_bas) * poids[p]
        out.append(C.Jugement("duree", C.OBJECTION, ("#couts", p), "part_normative", ("",), "une marge qui s'use", dit, nom=noms.get(p, p),
                              vu={"": (b, c, h)}, propose={"": (min(b2, c2), c2, max(h2, c2))},
                              changerait="une raison propre à la société de tenir mieux que son métier : contrats longs, norme de fait, coûts de sortie du client"))
    return [replace(out[0], avec=tuple(out[1:]))], []


def _ventes_face_aux_autres(plan: Mapping[str, Any]) -> list[C.Jugement]:
    """La croissance prévue, face à ce qu'a fait la meilleure des sociétés parties d'aussi haut. Dit seulement quand aucune ne l'a fait : au-dessous, c'est l'affaire de l'enquête."""
    a, z = plan["annees"][0]["ventes"], plan["annees"][-1]["ventes"]
    n = len(plan["annees"]) - 1
    if n < 2 or a[1] <= 0 or not plan.get("ligne_principale") or plan["monnaie"] != "$":            # la table est en dollars
        return []
    f = Q.croissances(a[1], n, z[1] / a[1])
    if f is None or f[1] or z[1] <= a[1]:
        return []
    nom, an, m = f[2]
    return [C.Jugement("duree", C.CONSTAT, tuple(plan["ligne_principale"]), "chiffre_affaires_estime", tuple(x["id"] for x in plan["annees"]), "une croissance sans précédent",
                       f"nos ventes sont multipliées par {z[1] / a[1]:.1f} en {n} ans ; aucune des {f[0]} sociétés cotées aux États-Unis parties d'une taille comparable ne l'a fait depuis 2009 (la meilleure, {nom.title()}, "
                       f"× {m:.1f} à partir de {an})" + (f". Même notre bas (× {z[0] / a[0]:.1f}) dépasse ce record" if a[0] > 0 and z[0] / a[0] > m else ""),
                       changerait="des commandes fermes couvrant ces années, ou un marché dont la taille est déjà financée")]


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
