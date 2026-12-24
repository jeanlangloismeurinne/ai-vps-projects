"""La valeur, de combien on peut se tromper, et ce que le cours suppose (pur). Voir `contrat.py`."""
from __future__ import annotations

import math
from typing import Any, Callable, Mapping, Sequence

from . import contrat as C
from . import flux as F
from .flux import COUT, Matiere, Reglage

BAS, HAUT = 0, 2
NOMS = {"ventes": "les ventes", "longue": "la croissance de long terme", "chance": "les chances de succès", "calendrier": "le calendrier", "fin": "la fin de protection"}


def resoudre(f: Callable[[float], float], cible: float, a: float, b: float) -> float | None:
    """Le point où `f`, monotone, vaut `cible` ; None s'il n'est pas entre `a` et `b`."""
    fa, fb = f(a) - cible, f(b) - cible
    if fa * fb > 0:
        return None
    for _ in range(60):
        c = (a + b) / 2
        fc = f(c) - cible
        if fa * fc <= 0:
            b = c
        else:
            a, fa = c, fc
    return (a + b) / 2


def _familles(m: Matiere, noms: Mapping[str, str]) -> dict[tuple[str, str], tuple[str, list[tuple[Any, str]]]]:
    """Ce qui se trompe ensemble : une même variable, sur toutes les lignes d'un même produit ou d'un même marché."""
    out: dict[tuple[str, str], tuple[str, list[tuple[Any, str]]]] = {}

    def mettre(famille: str, variable: str, *cles: tuple[Any, str]) -> None:
        out.setdefault((famille, variable), (f"{famille} : {NOMS[variable]}", []))[1].extend(cles)
    for l in m.lignes:
        mettre(l.cle[0], "ventes", (l.cle, "ventes"))
        if l.longue is not None:
            mettre(l.cle[0], "longue", (l.cle, "longue"))
        if l.fin is not None and m.methode == C.PRODUITS:
            mettre(l.cle[0], "fin", (l.cle, "fin"))
    for p in m.produits:
        for v in ("ventes", "chance", "calendrier", "fin"):
            mettre(p.cle[0], v, (p.cle, v))
    for poste in m.annees[0]["couts"]:
        out[(COUT, poste)] = (noms.get(poste, poste.replace("_", " ")), [(COUT, poste)])
        if poste not in m.normal and poste in m.longues:
            out[(COUT, f"{poste}|longue")] = (f"{noms.get(poste, poste)} : la croissance de long terme", [(COUT, f"{poste}|longue")])
    if m.avant_recherche is not None and m.methode == C.PRODUITS:
        out[("#metier", "avant_recherche")] = ("la marge d'un produit réussi, avant recherche", [("#metier", "avant_recherche")])
    return out


def leviers(m: Matiere, noms: Mapping[str, str], central: float) -> list[dict[str, Any]]:
    """Chaque famille poussée seule à son bas puis à son haut : ce que l'action y perd et y gagne."""
    out = []
    for cle, (nom, choix) in _familles(m, noms).items():
        a, b = (F.valoriser(m, Reglage(choix={c: bout for c in choix})).par_action - central for bout in (BAS, HAUT))
        out.append({"cle": cle, "nom": nom, "moins": min(a, b, 0.0), "plus": max(a, b, 0.0)})
    return sorted(out, key=lambda x: (x["moins"] - x["plus"], x["nom"]))


def fourchette(central: float, ls: Sequence[Mapping[str, Any]], objections: Sequence[Mapping[str, Any]]) -> tuple[float, float]:
    """Les familles ne se trompent pas toutes le même jour : leurs écarts se combinent en racine de la somme des carrés. Une objection de M9 que vous n'avez pas tranchée remplace les écarts des
    cases qu'elle vise quand elle coûte (ou rapporte) davantage : elle parle des mêmes chiffres, elle ne s'y ajoute pas."""
    def combine(sens: str, signe: int) -> float:
        reste = {x["cle"]: abs(x[sens]) for x in ls}
        for o in sorted(objections, key=lambda o: -signe * o["ecart"]):
            pris = [k for k in o["cases"] if k in reste]
            if signe * o["ecart"] > math.hypot(*(reste[k] for k in pris)):
                for k in pris:
                    reste[k] = 0.0
                reste[("objection", o["dit"])] = abs(o["ecart"])
        return math.hypot(*reste.values()) if reste else 0.0
    return max(0.0, central - combine("moins", -1)), central + combine("plus", 1)


def suppose(m: Matiere, v: F.Valeur) -> dict[str, Any] | None:
    """Le niveau de ventes que le cours paie, toutes lignes ensemble, nos marges gardées."""
    part = resoudre(lambda x: F.valoriser(m, Reglage(part=x)).par_action, m.cours, -1.0, 12.0) if m.cours else None
    if part is None:
        return None
    w = F.valoriser(m, Reglage(part=part))
    n = len(m.annees)
    k = n - 1 if m.methode == C.ETABLIE else max(range(len(v.annees)), key=lambda i: v.annees[i]["ventes"])
    bas, haut = (sum(l.ventes[-1][i] for l in m.lignes) for i in (BAS, HAUT)) if m.methode == C.ETABLIE else (None, None)
    return {"an": v.annees[k]["an"], "au_sommet": m.methode == C.PRODUITS, "ventes": w.annees[k]["ventes"], "nous": v.annees[k]["ventes"], "bas": bas, "haut": haut}


def _seul(m: Matiere, v: F.Valeur, d: Mapping[str, Any]) -> dict[str, Any] | None:
    """Ce débat à lui seul, le reste tel que nous le voyons : où faudrait-il qu'il se tranche pour que le cours soit juste ?"""
    ligne = tuple(d.get("ligne") or ())
    n = len(m.annees)
    if ligne[:1] == (COUT,):
        x = resoudre(lambda p: F.valoriser(m, Reglage(marge=p)).par_action, m.cours, -1.0, 1.0)  # type: ignore[arg-type]
        nous = v.annees[n - 1]["resultat"] / v.annees[n - 1]["ventes"] if v.annees[n - 1]["ventes"] > 0 else None
        return None if nous is None else {"genre": "marge", "an": v.annees[n - 1]["an"], "nous": nous, "il_faudrait": nous - x if x is not None and nous - x < 1 else None}
    produit = next((p for p in m.produits if p.cle == ligne), None) if d.get("genre") == "developpement" else None
    vendue = next((l for l in m.lignes if l.cle == ligne), None)
    if produit is None and vendue is None:
        return None
    x = resoudre(lambda f: F.valoriser(m, Reglage(facteurs={ligne: f})).par_action, m.cours, 0.0, 50.0)  # type: ignore[arg-type]
    if produit is not None:
        nous = produit.chance[1] * produit.ventes[1]
        return {"genre": "sommet", "an": int(produit.sommet[1]), "nous": nous, "il_faudrait": None if x is None else x * nous, "bas": produit.chance[0] * produit.ventes[0], "haut": produit.ventes[2]}
    b, c, h = vendue.ventes[-1]  # type: ignore[union-attr]
    return {"genre": "ventes", "an": v.annees[n - 1]["an"], "nous": c, "il_faudrait": None if x is None else x * c, "bas": b, "haut": h}


def _issues(m: Matiere, page: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Ce qui tranche, jamais mélangé à la fourchette ni pondéré : aucune probabilité n'est inventée ici."""
    out = []
    val = lambda z: F.valoriser(m, z).par_action  # noqa: E731
    noir = (page.get("ensemble") or {}).get("noir") or {}
    if m.methode == C.ETABLIE and noir.get("genre") == "chute":
        ids = [a["id"] for a in m.annees]
        i = ids.index(noir["a_partir_de"]) - 1
        out.append({"dit": "les ventes chutent comme elles sont déjà tombées dans ce métier", "valeur": val(Reglage(chute=(i, tuple(a["ventes"][1] for a in noir["annees"][i + 1:]))))})
    if m.methode == C.PRODUITS:
        par: dict[str, float] = {}
        for p in m.produits:
            par[p.cle[0]] = par.get(p.cle[0], 0.0) + p.chance[1] * p.ventes[1]
        gros = max(par, key=lambda x: par[x])
        out += [{"dit": f"{gros} échoue dans tous ses usages à venir", "valeur": val(Reglage(chances={p.cle: 0.0 for p in m.produits if p.cle[0] == gros}))},
                {"dit": "tous les produits à venir réussissent", "valeur": val(Reglage(chances={p.cle: 1.0 for p in m.produits}))},
                {"dit": "tous réussissent, avec des ventes au haut de nos fourchettes", "valeur": val(Reglage(chances={p.cle: 1.0 for p in m.produits}, choix={(p.cle, "ventes"): HAUT for p in m.produits}))},
                {"dit": "la recherche continue au rythme prévu sans rien trouver de plus", "valeur": val(Reglage(recherche_continue=True))}]
    return out


def valeur_seule(page: Mapping[str, Any], cours: Mapping[str, Any] | None, comparables: Mapping[str, Any] | None) -> float | None:
    try:
        return F.valoriser(F.lire(page, cours, comparables)).par_action
    except F.Impossible:
        return None


def valoriser(page: Mapping[str, Any], cours: Mapping[str, Any] | None, comparables: Mapping[str, Any] | None, variantes: Sequence[tuple[Mapping[str, Any], Mapping[str, Any] | None]]) -> dict[str, Any]:
    r = C.referentiel()
    try:
        m = F.lire(page, cours, comparables)
    except F.Impossible as e:
        return {"version_contrat": C.VERSION_CONTRAT, "possible": False, "pourquoi": str(e)}
    v = F.valoriser(m)
    central = v.par_action
    ls = leviers(m, page["plan"]["noms"], central)
    objections, scenarios = [], []
    for quoi, p in variantes:
        x = valeur_seule(p, cours, comparables) if p else None
        if x is None or abs(x - central) < 0.005 * abs(central):              # la dilution, par exemple, ne change pas la valeur : elle est déjà dans la rémunération
            continue
        if quoi["genre"] == "objection":
            objections.append({"dit": quoi["dit"], "cases": [tuple(c) for c in quoi["cases"]], "valeur": x, "ecart": x - central})
        else:
            scenarios.append({"dit": quoi["dit"], "valeur": x})
    bas, haut = fourchette(central, ls, objections)
    total = v.par_action * m.actions
    apres = v.apres / total if total > 0 else None
    benefice = v.annees[1]["resultat"] - v.annees[1]["impot"]
    manques = [*m.manques]
    if not m.cours:
        manques.append("aucun cours relevé : ni marge de sécurité, ni ce que le cours suppose")
    alertes = []
    if apres is not None and apres > float(r["fourchette"]["part_apres_dix_ans"]):
        alertes.append(f"{100 * apres:.0f} % de la valeur vient d'après la dixième année")
    rapport = central / m.cours if m.cours else None
    if rapport is not None and not r["fourchette"]["alerte"][0] <= rapport <= r["fourchette"]["alerte"][1]:
        alertes.append("notre valeur est très loin du cours : relire d'abord " + " ; ".join(x["nom"] for x in ls[:3]))
    debats = [{"nom": d["nom"], **s} for d in ((page.get("debats") or {}).get("debats") or ()) if m.cours and (s := _seul(m, v, d))]
    rendement = resoudre(lambda t: F.valoriser(m, Reglage(taux=t)).par_action, m.cours, v.croissance_finale + 0.01 if m.methode == C.ETABLIE else -0.2, 0.6) if m.cours else None
    return {
        "version_contrat": C.VERSION_CONTRAT, "possible": True, "pourquoi": "", "methode": m.methode, "methode_dite": C.METHODES[m.methode], "taux": C.taux(page.get("monnaie") or "USD"),
        "bas": bas, "central": central, "haut": haut, "cours": dict(cours) if cours else None, "marge_de_securite": 1 - m.cours / central if m.cours and central > 0 else None, "rendement_au_cours": rendement,
        "suppose": suppose(m, v), "debats": debats, "leviers": [{k: x[k] for k in ("nom", "moins", "plus")} for x in ls[:int(r["fourchette"]["leviers"])] if x["plus"] - x["moins"] > 0.01 * abs(central)],
        "objections": [{k: o[k] for k in ("dit", "valeur")} for o in objections], "scenarios": scenarios, "issues": _issues(m, page),
        "morceaux": {"caisse": v.caisse / m.actions, "plan": v.plan / m.actions, "suite": v.suite / m.actions, "apres": v.apres / m.actions}, "part_apres_dix_ans": apres,
        "benefice_annee_2": {"valeur": central * m.actions / benefice, "cours": m.cours * m.actions / benefice if m.cours else None} if benefice > 0 else None,
        "annees": [{k: a[k] for k in ("an", "ventes", "resultat", "impot", "flux")} for a in v.annees], "croissance_finale": v.croissance_finale, "marge_du_metier": m.marge_du_metier, "alertes": alertes, "manques": manques}
