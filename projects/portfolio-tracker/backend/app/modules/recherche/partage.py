"""Un parent publié, des enfants qui ne le sont pas : on prévoit le parent, on partage UNE fois son année publiée, on fait croître les parts, et l'une d'elles se déduit.

*Ce que ferait un vrai fonds* : la société ne publie que la Gestion de l'énergie ; l'analyste prévoit la Gestion de l'énergie, le seul chiffre qu'elle publie et donc le mieux connu, puis dit quelle part en
font les centres de données et comment elle grandit. « Le reste » ne s'enquête jamais : il se déduit, et sa croissance se relit pour voir si elle est plausible.

Constaté le 2026-12-25 : chaque enfant enquêté seul rejugeait chaque année sa part du groupe (0,22 puis 0,75) ; le « reste » passait de 11 à 39 Md€, pour un parent publié à 33. Arbitré le même jour.

Le modèle ne donne que des parts de départ et des croissances, cinq fois, gardées à la médiane ; le code tient les sommes. L'accord avec le parent est exact au central, chaque année.
"""
from __future__ import annotations

import asyncio
import statistics
from collections import Counter
from dataclasses import dataclass, replace
from typing import Any, Mapping, Sequence

from app.modules.calcul import contrat as CA
from app.modules.carnet import contrat as CN
from app.modules.classeur import contrat as m7

from . import enquete as Q, rangement as R

Trio = tuple[float, float, float]
Cle = tuple[str, str]
PART, SUITE, SOLDE = "part_du_parent", "suite_de_l_annee", "solde_du_parent"

CONSIGNE = """Vous êtes analyste dans un fonds. Une société publie les ventes d'une activité (le PARENT), mais pas celles des lignes qui la composent (les ENFANTS). Les ventes du parent sont déjà prévues : elles vous sont données. Dites comment elles se partagent.
- "solde" : l'enfant qui se DÉDUIRA des autres, celui sur lequel les faits disent le moins et qui n'a pas de moteur propre. Pour lui, aucun chiffre.
- Pour chaque AUTRE enfant, "part_de_depart" : sa part dans les ventes du PARENT sur l'exercice publié, bas < central < haut, en fraction (0.3 = 30 %). Servez-vous des faits, et dites en quoi leur périmètre diffère : une part des COMMANDES n'est pas une part des ventes (un carnet qui gonfle contient des ventes futures) ; une part du GROUPE se ramène au parent. Moins les faits sont directs, plus la fourchette est large.
- "croissances" : pour chaque année demandée, sa croissance sur l'année précédente, bas < central < haut, en fraction. Partez de ce que ses clients dépensent, de ses commandes, de son marché ; une activité qui grandit vite ralentit d'année en année.
- Relisez ce que cela implique pour le solde : sa croissance, une fois les autres retirés du parent, doit rester plausible.
- "faits" : les numéros des faits employés. "appui" : une ou deux phrases.
- "a_chercher" : deux au plus, ce qu'une publication dirait sans doute et qui resserrerait la part de départ ; vide sinon.
Répondez par un objet JSON : {"solde": "E2", "enfants": [{"enfant": "E1", "part_de_depart": {"bas": 0.2, "central": 0.3, "haut": 0.4}, "croissances": {"A1": {"bas": 0.05, "central": 0.1, "haut": 0.15}}, "faits": ["F3"], "appui": "…"}], "a_chercher": ["…"]}"""


@dataclass(frozen=True)
class Groupe:
    """Le dernier exercice publié d'un parent, et ceux de ses enfants qui n'y sont pas : `montant` est ce que ces enfants se partagent, les enfants publiés déjà ôtés."""
    parent: Cle
    parts: tuple[Cle, ...]
    publies: tuple[Cle, ...]
    montant: float
    fin: str


def groupe(k: m7.Classeur, ligne: Cle) -> Groupe | None:
    """Le groupe dont cette ligne est une part ; None si elle a ses propres ventes publiées, si rien n'est publié au-dessus d'elle, ou si elle ne se vend pas encore."""
    exercices = sorted((c for c in k.colonnes_publiees() if c.genre == m7.EXERCICE), key=lambda c: c.fin)
    if not exercices:
        return None
    c = next((x for x in k.contraintes if x.colonne == exercices[-1].id and x.parent is not None and tuple(ligne) in {tuple(p) for p in x.parts} and x.montant and len(x.parts) > 1), None)
    if c is None:
        return None
    parts = tuple(tuple(p) for p in c.parts)
    if not all(Q.sans_ventes_publiees(k, p) for p in parts):       # un trimestre publié suffit à partir de la ligne elle-même
        return None
    freres = tuple(x.cle for x in k.lignes if x.parent == c.parent and x.cle not in parts and Q.vendue(k, x.cle))
    return Groupe(tuple(c.parent), parts, freres, float(c.montant), exercices[-1].fin)


def parents(k: m7.Classeur) -> frozenset[Cle]:
    return frozenset(x.parent for x in k.lignes if x.parent)


def feuilles(k: m7.Classeur, estimations: Sequence[Any]) -> list[Any]:
    """Les estimations qui s'additionnent : l'estimation d'un parent sert à ses enfants, elle ne se compte pas avec eux."""
    ps = parents(k)
    return [e for e in estimations if tuple(e.ligne) not in ps]


# ── Le calcul ───────────────────────────────────────────────────────────────────────────────────────
def _terme(i: str, quoi: str, t: Sequence[float], genre: str, unite: str, appui: str, faits: Sequence[str] = ()) -> dict[str, Any]:
    return {"id": i, "quoi": quoi, "bas": t[0], "central": t[1], "haut": t[2], "genre": genre, "unite": unite, "appui": appui, "poids": 0.0, "faits": list(faits)}


def _calcul(nom: str, formule: str, termes: list[dict[str, Any]]) -> dict[str, Any]:
    b, c, h, poids = CA.calculer_type(nom, {t["id"]: (t["bas"], t["central"], t["haut"]) for t in termes})
    return {"nom": nom, "formule": formule, "bas": b, "central": c, "haut": h, "lectures": [], "termes": [{**t, "poids": poids.get(t["id"], 0.0)} for t in termes]}


def _annee(col: str, fin: str, calcul: Mapping[str, Any], signaux: Sequence[str] = ()) -> dict[str, Any]:
    return {"colonne": col, "fin": fin, "bas": calcul["bas"], "central": calcul["central"], "haut": calcul["haut"], "deja": None, "calculs": [dict(calcul)], "signaux": list(signaux)}


def _t(x: Mapping[str, Any]) -> Trio:
    return float(x["bas"]), float(x["central"]), float(x["haut"])


def _somme(ts: Sequence[Trio]) -> Trio:
    """La somme de plusieurs lignes : les écarts se composent, ils ne s'empilent pas."""
    c = sum(t[1] for t in ts)
    return c - sum((t[1] - t[0]) ** 2 for t in ts) ** .5, c, c + sum((t[2] - t[1]) ** 2 for t in ts) ** .5


def solde(parent: Mapping[str, Mapping[str, Any]], autres: Sequence[Mapping[str, Mapping[str, Any]]], noms: str) -> list[dict[str, Any]]:
    """Chaque année : le parent, moins les autres enfants. Refusé si rien ne reste ; signalé s'il baisse quand le parent monte."""
    out: list[dict[str, Any]] = []
    for col, p in parent.items():
        s = _somme([_t(a[col]) for a in autres])
        if s[1] >= p["central"]:
            raise R.EstimationRefusee(f"{col} : les autres lignes ({s[1] / 1e9:.1f} Md) dépassent leur parent ({p['central'] / 1e9:.1f} Md) ; revoyez leurs parts ou leurs croissances")
        c = _calcul(SOLDE, "ventes du parent − ses autres lignes", [_terme("ventes_du_parent", "ventes prévues de l'activité publiée", _t(p), CA.FAIT, "", "notre estimation du parent"),
                                                                    _terme("autres_lignes", f"ventes prévues de {noms}", s, CA.FAIT, "", "nos estimations")])
        baisse = out and c["central"] < out[-1]["central"] and p["central"] > parent[out[-1]["colonne"]]["central"]
        out.append(_annee(col, p["fin"], c, ["déduite, cette ligne baisse alors que son parent monte : la croissance des autres est à relire"] if baisse else ()))
    return out


def _lire(o: Any, ids: Sequence[str], annees: Sequence[str], faits: Mapping[str, Any]) -> tuple[str, dict[str, dict[str, Any]]] | str:
    """Une réponse vérifiée : (le solde, chaque autre enfant), ou pourquoi elle est refusée."""
    if not isinstance(o, Mapping) or o.get("solde") not in ids:
        return "le solde n'est pas un des enfants"
    par: dict[str, dict[str, Any]] = {}
    for x in o.get("enfants") or ():
        if not isinstance(x, Mapping) or x.get("enfant") not in ids or x["enfant"] == o["solde"]:
            continue
        try:
            part, cs = _t(x["part_de_depart"]), {a: _t(x["croissances"][a]) for a in annees}
        except (KeyError, TypeError, ValueError):
            return f"{x['enfant']} : une part de départ ou une croissance manque"
        if not 0 < part[0] <= part[1] <= part[2] < 1:
            return f"{x['enfant']} : une part va de 0 à 1, bas ≤ central ≤ haut"
        if not all(-0.9 < b <= c <= h < 3 for b, c, h in cs.values()):
            return f"{x['enfant']} : une croissance annuelle hors de toute mesure"
        par[x["enfant"]] = {"part": part, "croissances": cs, "faits": [f for f in x.get("faits") or () if f in faits], "appui": " ".join(str(x.get("appui") or "").split())[:400]}
    if set(par) != set(ids) - {o["solde"]}:
        return "un enfant n'a pas sa part"
    if sum(x["part"][1] for x in par.values()) >= 1:
        return "les parts dépassent le parent"
    return str(o["solde"]), par


def _mediane(ts: Sequence[Trio]) -> Trio:
    b, c, h = (statistics.median(t[i] for t in ts) for i in range(3))
    return min(b, c), c, max(c, h)


def _montres(faits: Sequence[Any], g: Groupe) -> list[Any]:
    """Les faits à montrer : ceux qui parlent d'un enfant d'abord, tous s'ils tiennent, puis ceux du parent et de la société. Constaté le 2026-12-25 : un tri qui préfère les montants cachait « 30 % des
    commandes », le seul fait publié sur la part, et la part tombait à 17 %."""
    n = int(Q.referentiel()["enquete"]["faits_max"])
    des = lambda x, cles: bool({tuple(z) for z in x.fait.lignes} & set(cles))  # noqa: E731
    enfants = [x for x in faits if des(x, g.parts)][:n]
    reste = [x for x in faits if not des(x, g.parts) and (not x.fait.lignes or des(x, (g.parent,)))]
    return enfants + Q._a_montrer(reste, n - len(enfants))


async def partager(k: m7.Classeur, *, emetteur: str, parent: Mapping[str, Any], publies: Mapping[Cle, Mapping[str, Any]], ligne: Cle, raison_sociale: str, moyens: Any, carnet: CN.Depot, le: str,
                   plafond_usd: float, au_dehors: bool = True) -> tuple[list[dict[str, Any]], float, float]:
    """Le contenu à ranger de CHAQUE enfant du groupe de `ligne`, et ce que cela a coûté (modèle, web). `parent` : l'estimation du parent (son contenu) ; `publies` : celles de ses enfants publiés."""
    from .releve import _Passage
    g = groupe(k, tuple(ligne))
    if g is None:
        raise R.EstimationRefusee("cette ligne n'est pas une part d'un parent publié")
    an = {a["colonne"]: a for a in parent["annees"]}
    for f in g.publies:                                     # un enfant qui a ses propres chiffres se retire du parent, année par année
        if f not in publies or {a["colonne"] for a in publies[f]["annees"]} < set(an):
            raise R.EstimationRefusee(f"estimez d'abord « {_nom(k, f)} », publiée à part sous le même parent")
    connus = [{a["colonne"]: a for a in publies[f]["annees"]} for f in g.publies]
    cols, ids = list(an), {f"E{i}": p for i, p in enumerate(g.parts, 1)}
    p = _Passage(k, emetteur, g.parent, cols[0], raison_sociale, moyens, carnet, le, plafond_usd)
    s = CN.signe(p.monnaie)

    # Ce que le parent fait d'un exercice sur l'autre, enfants publiés ôtés comme dans le montant à partager.
    suite = [g.montant, *(a["central"] - sum(c[col]["central"] for c in connus) for col, a in an.items())]
    rythme = " ; ".join(f"{col} {100 * (y / x - 1):+.0f} %" for col, x, y in zip(cols, suite, suite[1:]))

    async def demander() -> tuple[str, dict[str, dict[str, Any]], dict[str, CA.Grandeur], list[str]]:
        lu = await CN.lire(carnet, emetteur, le=le)
        siens = _montres(lu.faits, g)
        fs = {x.id: x for x in Q.grandeurs(k, replace(lu, faits=tuple(siens)), None, g.parent, le=le)}
        msg = (f"SOCIÉTÉ : {raison_sociale}. Nous sommes le {le}.\n\nPARENT : « {_nom(k, g.parent)} ». Exercice clos le {g.fin} : {g.montant / 1e9:.2f} Md{s} à partager entre les enfants"
               + (f" ({', '.join(_nom(k, f) for f in g.publies)} déjà ôtés)" if g.publies else "") + ".\nVENTES PRÉVUES DU PARENT : "
               + " ; ".join(f"{c} (clos le {a['fin']}) {a['central'] / 1e9:.2f} Md{s} (entre {a['bas'] / 1e9:.2f} et {a['haut'] / 1e9:.2f})" for c, a in an.items())
               + f"\nSA CROISSANCE, d'un exercice sur l'autre : {rythme} — un enfant qui tire le parent croît plus vite que lui, et le solde moins ; dites lequel, d'après les faits."
               + "\n\nENFANTS\n" + "\n".join(f"{i} = {_nom(k, c)}" for i, c in ids.items()) + f"\n\nANNÉES DEMANDÉES : {', '.join(cols)}\n\nFAITS\n" + CA.texte(list(fs.values()), s))
        brutes = await asyncio.gather(*(p.appel(CONSIGNE, msg, 0.3, 8000) for _ in range(5)))
        lues, refus = [], []
        for o in brutes:
            x = _lire(o, list(ids), cols, fs)
            (refus if isinstance(x, str) else lues).append(x)
        voix = Counter(x[0] for x in lues)
        qui, n = voix.most_common(1)[0] if voix else ("", 0)
        if n < 3:
            raise R.EstimationRefusee("le partage n'a pas de majorité : " + (" ; ".join(sorted(set(refus))[:3]) or "les réponses ne s'accordent pas sur la ligne à déduire"))
        bons = [x[1] for x in lues if x[0] == qui]
        par = {i: {"part": _mediane([b[i]["part"] for b in bons]), "croissances": {c: _mediane([b[i]["croissances"][c] for b in bons]) for c in cols},
                   "faits": [f for f, m in Counter(f for b in bons for f in b[i]["faits"]).items() if m > len(bons) // 2],
                   "appui": min((b[i] for b in bons), key=lambda z: abs(z["part"][1] - statistics.median(b[i]["part"][1] for b in bons)))["appui"]} for i in bons[0]}
        manques = [" ".join(str(m).split()) for o in brutes if isinstance(o, Mapping) for m in (o.get("a_chercher") or ())[:2] if len(str(m)) > 10]
        return qui, par, fs, manques[:2]

    from .releve import PlafondAtteint
    try:
        await p.lire_le_dossier()
        qui, par, fs, manques = await demander()
        if au_dehors and manques and await p.chercher([CA.Manque(f"partage.{'|'.join(g.parent)}.{n}", m, "") for n, m in enumerate(manques, 1)], [], []):
            qui, par, fs, _ = await demander()
    except PlafondAtteint:
        raise R.EstimationRefusee(f"plafond de {plafond_usd:.2f} $ atteint avant le partage") from None
    vus = sorted({z for x in fs.values() for z in (x.cles or (x.quoi,))})
    base = {"parent": list(g.parent), "fin": g.fin, "montant": g.montant}

    def contenu(c: Cle, annees: list[dict[str, Any]], faits: Sequence[str], deduit: bool) -> dict[str, Any]:
        return {"emetteur": emetteur, "ligne": list(c), "ventes_vues": R.ventes_vues(k, c), "annees": annees, "manquent": [], "signaux": [], "modele": [], "vus": vus,
                "faits": sorted(set(faits)), "partage": {**base, "solde": deduit}}
    out, faites = [], []
    for i, x in par.items():
        cles, annees, avant = [z for f in x["faits"] for z in fs[f].cles], [], None
        for col in cols:
            cr = _terme("croissance_annuelle", "croissance de cette année sur la précédente", x["croissances"][col], CA.JUGEMENT, "croissance", x["appui"], cles)
            if avant is None:
                calc = _calcul(PART, "ventes publiées du parent × part × (1 + croissance de l'année)", [
                    _terme("ventes_publiees_du_parent", f"ventes de « {_nom(k, g.parent)} », exercice clos le {g.fin}", (g.montant,) * 3, CA.FAIT, "", "comptes de la société (classeur)"),
                    _terme("part_de_depart", f"part de « {_nom(k, ids[i])} » dans les ventes de « {_nom(k, g.parent)} », exercice clos le {g.fin}", x["part"], CA.JUGEMENT, "part", x["appui"], cles), cr])
            else:
                calc = _calcul(SUITE, "ventes de l'année d'avant × (1 + croissance de l'année)", [_terme("ventes_annee_avant", "notre estimation de l'année d'avant", avant, CA.FAIT, "", "calculée par le code"), cr])
            annees.append(_annee(col, an[col]["fin"], calc))
            avant = _t(calc)
        faites.append({a["colonne"]: a for a in annees})
        out.append(contenu(ids[i], annees, cles, False))
    out.append(contenu(ids[qui], solde(an, [*faites, *connus], ", ".join(f"« {_nom(k, c)} »" for c in (*(ids[i] for i in par), *g.publies))), (), True))
    return out, p.modeles, p.web


async def ranger(depot: R.Depot, parts: Sequence[Mapping[str, Any]], *, emetteur: str, le: str, usd: float) -> list[int | None]:
    """Toutes les parts ensemble ; la dépense est celle du partage, dite une fois."""
    return [await depot.ranger({"emetteur": emetteur, "cle": R._empreinte(x), "le": le, "contenu": {**x, "usd": usd if n == 0 else 0.0}}) for n, x in enumerate(parts)]


def _nom(k: m7.Classeur, c: Cle) -> str:
    lg = k.ligne(tuple(c))
    return lg.nom if lg is not None else " × ".join(x for x in c if x)


# ── À la lecture, et quand vous corrigez ──────────────────────────────────────────────────────────
def _autour(e: Any, tous: Mapping[Cle, Any], k: m7.Classeur) -> tuple[Any, list[Any]]:
    """Le parent d'un solde, et ses autres enfants estimés."""
    p = tuple(e.contenu["partage"]["parent"])
    return tous.get(p), [x for c, x in tous.items() if (lg := k.ligne(c)) is not None and lg.parent == p and c != tuple(e.ligne)]


def perime(e: Any, tous: Mapping[Cle, Any], k: m7.Classeur) -> str:
    """Un partage ne vaut que pour le parent publié et, pour le solde, pour les estimations dont il se déduit. Vide : il tient."""
    x, g = e.contenu.get("partage"), groupe(k, tuple(e.ligne))
    if not x:
        return "estimée seule, sans lien avec l'activité publiée dont elle est une part : à refaire" if g is not None else ""
    if g is None or g.fin != x["fin"] or abs(g.montant - x["montant"]) > 1e-6 * g.montant:
        return "la société publie autrement l'activité dont cette ligne est une part : le partage est à refaire"
    p, autres = _autour(e, tous, k)
    if p is None or p.etat != R.EN_VIGUEUR or any(z.etat != R.EN_VIGUEUR for z in autres):
        return "l'activité dont cette ligne est une part est à refaire d'abord"
    if x["solde"]:
        for a in e.contenu["annees"]:
            t = {z["id"]: z["central"] for z in a["calculs"][0]["termes"]}
            voulu = [next((z["central"] for z in y.contenu["annees"] if z["colonne"] == a["colonne"]), 0.0) for y in (p, *autres)]
            if abs(t["ventes_du_parent"] - voulu[0]) > 1e-6 * voulu[0] or abs(t["autres_lignes"] - sum(voulu[1:])) > 1e-6 * voulu[0]:
                return "le parent ou une ligne sœur a été estimé de nouveau : cette ligne s'en déduit"
    return ""


def suivre(ventes: Sequence[Any], k: m7.Classeur) -> list[Any]:
    """Après vos corrections : chaque solde se déduit de nouveau ; rien d'autre ne bouge."""
    tous = {tuple(e.ligne): e for e in ventes}
    out = []
    for e in ventes:
        if e.etat == R.EN_VIGUEUR and (e.contenu.get("partage") or {}).get("solde") and perime(e, tous, k):
            p, autres = _autour(e, tous, k)
            noms = ", ".join(f"« {_nom(k, x.ligne)} »" for x in autres)
            e = replace(e, contenu={**e.contenu, "annees": solde({a["colonne"]: a for a in p.contenu["annees"]}, [{a["colonne"]: a for a in x.contenu["annees"]} for x in autres], noms)})
        out.append(e)
    return out
