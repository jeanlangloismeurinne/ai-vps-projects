"""Ce qui décide : la thèse en une phrase, et les deux ou trois débats qui font gagner ou perdre de l'argent. Voir `contrat.py`.

*Ce que ferait un vrai fonds* : le comité n'examine pas soixante jugements. Il en discute trois, et pour chacun : notre position, le meilleur fait pour, le pire fait contre, ce que cela
pèse, et ce qu'on verrait en premier si l'on se trompe. Constaté le 2026-12-24 : les débats retenus sur la carte portent sur le rangement des lignes, pas sur ce qui fait gagner.

Le code choisit les débats : les lignes que nos propres fourchettes déplacent le plus. Le modèle les met en mots et désigne, dans une liste fermée, le fait pour et le fait contre ; un fait que trois
réponses sur cinq ne désignent pas n'est pas montré, et son absence se dit. Aucun chiffre n'en sort.
"""
from __future__ import annotations

import asyncio
from collections import Counter
from typing import Any, Awaitable, Callable, Mapping, Sequence

from . import contrat as C

CONSIGNE = """Vous êtes directeur de la recherche dans un fonds. Vous préparez la page que le comité lira en premier. On vous donne les DÉBATS dont dépend l'investissement, choisis parce qu'ils pèsent le plus dans le résultat, avec nos prévisions, et des FAITS publiés.
- "these" : en une phrase de 40 mots au plus, ce qu'il faut croire pour que nos prévisions se réalisent. Concret : qui achète quoi, et pourquoi cela dure. Aucun chiffre inventé.
- Pour chaque débat, "question" : la question à trancher, dont la réponse peut être oui ou non, 30 mots au plus. Jamais une question de présentation ou de rangement.
- "pour" : le fait de la liste qui appuie le mieux notre prévision. "contre" : le fait de la liste qui la contredit le plus, même s'il est ancien ou partiel ; vide si aucun ne la contredit vraiment. Jamais le même fait des deux côtés.
- "parce_que" : en une phrase, pourquoi ce fait contre nous gêne.
- "signe" : ce qu'on verrait en premier si nous nous trompons, et où on le lirait.
- Écrivez pour un lecteur qui n'a pas ces listes : aucun numéro de débat ni de fait dans les phrases.
Répondez par un objet JSON : {"these": "…", "debats": [{"debat": "D1", "question": "…", "pour": "F3", "contre": "F8", "parce_que": "…", "signe": "…"}]}"""

Appel = Callable[[str, str, float], Awaitable[Any]]
_PHRASES = ("question", "parce_que", "signe")


def _poids(j: Mapping[str, Any]) -> tuple[float, float]:
    """Ce que sa fourchette déplace, à deux chiffres près ; à égalité, la plus grosse grandeur : entre deux coûts aussi incertains, celui qui prend le plus dans une vente."""
    return float(f"{j['effet']:.1e}"), max((abs(t["central"]) for t in j["valeurs"].values()), default=0.0)


def choisir(page: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Les lignes dont les fourchettes déplacent le plus le résultat, chacune par son jugement le plus lourd : au plus trois, jamais moins du dixième de la première. Les coûts ne font
    qu'UN débat, la marge : un comité ne discute pas la recherche à part du coût des ventes (constaté le 2026-12-24 : un débat de trop, avec un fait contraire hors sujet)."""
    r, par = C.referentiel()["debats"], {}
    for j in page["tous"]:
        par.setdefault(("#couts",) if j["ligne"][0] == "#couts" else (j["genre"] == "developpement", *j["ligne"]), []).append(j)
    js = []
    for xs in par.values():
        xs = sorted(xs, key=_poids, reverse=True)
        js.append(xs[0] | {"autres": [f"{j['nom']}, {j['quoi']}" for j in xs[1:3]]})
    js.sort(key=lambda j: (-j["effet"], j["nom"]))
    return [j for j in js[:int(r["nombre"])] if j["effet"] > 0 and j["effet"] >= float(r["poids_min"]) * js[0]["effet"]]


def _cle(j: Mapping[str, Any]) -> list[Any]:
    return [j["genre"], *j["ligne"], j["jugement"]]


def _dire(i: str, j: Mapping[str, Any]) -> str:
    v = "; ".join(f"{c or 'toutes années'} : {t['central']:.3g} (entre {t['bas']:.3g} et {t['haut']:.3g})" for c, t in j["valeurs"].items())
    return f"{i} : {j['nom']} — {j['quoi']} ({j['unite']}) — nous retenons {v}" + (f" — autres jugements de cette ligne : {' ; '.join(j['autres'])}" if j["autres"] else "")


def lire(objet: Any, ids: Sequence[str], faits: Mapping[str, Any]) -> dict[str, dict[str, str]]:
    """Débat → ses phrases et ses deux faits. Hors des listes : vide ; le même fait des deux côtés : aucun des deux."""
    out: dict[str, dict[str, str]] = {}
    ls = objet.get("debats") if isinstance(objet, Mapping) else None
    for x in ls if isinstance(ls, list) else ():
        if not isinstance(x, Mapping) or x.get("debat") not in ids or x["debat"] in out:
            continue
        p, k = (str(x.get(z) or "") if str(x.get(z) or "") in faits else "" for z in ("pour", "contre"))
        p, k = ("", "") if p == k else (p, k)
        out[x["debat"]] = {"pour": p, "contre": k, **{z: " ".join(str(x.get(z) or "").split())[:300] for z in _PHRASES}}
    return out


async def chercher(appel: Appel, page: Mapping[str, Any], matiere: Mapping[str, Any], *, raison: str) -> list[dict[str, Any]]:
    """Un seul élément : {these, debats}. Vide si rien ne pèse ou si rien n'est publié."""
    r = C.referentiel()["debats"]
    ds = {f"D{i}": j for i, j in enumerate(choisir(page), 1)}
    faits = {f"F{i}": f for i, f in enumerate((f for f in matiere["faits"] if not f["aux_comptes"]), 1)}
    if not ds or not faits:
        return []
    from .liens import _dit
    msg = f"SOCIÉTÉ : {raison}\n\nDÉBATS\n" + "\n".join(_dire(i, j) for i, j in ds.items()) + "\n\nFAITS\n" + "\n".join(_dit(i, f) for i, f in faits.items())
    brutes = await asyncio.gather(*(appel(CONSIGNE, msg, float(r["temperature"])) for _ in range(int(r["reponses"]))))
    lues = [lire(o, list(ds), faits) for o in brutes]
    out = []
    for i, j in ds.items():
        gagne = {}
        for z in ("pour", "contre"):
            voix = Counter(x[i][z] for x in lues if i in x and x[i][z])
            f, n = max(voix.items(), key=lambda t: (t[1], -int(t[0][1:]))) if voix else ("", 0)
            gagne[z] = f if n >= int(r["voix"]) else ""
        # Les phrases viennent d'une réponse qui a désigné les faits retenus : une phrase ne commente jamais un autre fait que celui qu'on montre.
        dites = [x[i] for x in lues if i in x and len(x[i]["question"]) >= 10]
        if not dites:
            continue
        s = max(dites, key=lambda x: ((x["contre"] == gagne["contre"]) * 2 + (x["pour"] == gagne["pour"])))
        out.append({"cle": _cle(j), "question": s["question"], "signe": s["signe"], "parce_que": s["parce_que"] if gagne["contre"] and s["contre"] == gagne["contre"] else "",
                    **{z: faits[f]["cle"] if f else "" for z, f in gagne.items()}})
    these = next((t for o in brutes if isinstance(o, Mapping) and len(t := " ".join(str(o.get("these") or "").split())[:400]) >= 20), "")
    return [{"these": these, "debats": out}] if out else []


def relire(contenu: Sequence[Mapping[str, Any]], page: Mapping[str, Any], matiere: Mapping[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    """Les débats d'aujourd'hui avec NOS chiffres d'aujourd'hui ; un fait rayé depuis disparaît de la page."""
    faits, dits = {f["cle"]: f for f in matiere["faits"]}, {tuple(d["cle"]): d for d in (contenu[0]["debats"] if contenu else ())}
    out = []
    for j in choisir(page):
        d = dits.get(tuple(_cle(j)))
        fait = lambda z: {k: faits[d[z]].get(k, "") for k in ("rang", "quoi", "publie", "phrase", "adresse", "publie_le")} if d and faits.get(d[z]) else None  # noqa: E731, B023
        out.append({"genre": j["genre"], "ligne": list(j["ligne"]), "nom": j["nom"], "quoi": j["quoi"], "unite": j["unite"], "autres": j["autres"], "valeurs": j["valeurs"], "effet": j["effet"], "question": d["question"] if d else "", "signe": d["signe"] if d else "",
                    "parce_que": d["parce_que"] if d and fait("contre") else "", "pour": fait("pour"), "contre": fait("contre")})
    return contenu[0]["these"] if contenu else "", out
