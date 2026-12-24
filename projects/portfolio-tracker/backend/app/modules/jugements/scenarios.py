"""Et si la thèse est fausse (lot 3) : une cause unique, les jugements qu'elle fait bouger ensemble, et ce que la société devient.

*Ce que ferait un vrai fonds* : avant de signer, le comité demande à quelqu'un de défendre le contraire. Pas « et si tout allait mal », mais une cause précise,
appuyée sur un fait déjà publié, qui fait céder plusieurs jugements d'un coup ; et le signe qu'on verrait en premier.

Le modèle nomme la cause et dit quels jugements elle touche, dans quel sens ; il ne donne aucun chiffre. Le code retient l'accord des réponses, met chaque jugement
touché au bout de sa propre fourchette, et M8 refait la page : rien n'est estimé une seconde fois, un jugement touché n'est compté qu'une fois.
"""
from __future__ import annotations

import asyncio
import re
from collections import Counter
from typing import Any, Awaitable, Callable, Mapping, Sequence

from . import contrat as C

HAUSSE, BAISSE, NUL, ACQUIS = "hausse", "baisse", "nul", "acquis"
TRANCHE = {NUL: BAISSE, ACQUIS: HAUSSE}   # un événement qui tranche une chance, et le sens qu'il a s'il n'est pas dit par assez de réponses
CHANCE = "probabilite_de_succes"          # le seul jugement qu'un événement tranche : un essai raté n'a pas une « chance basse »

CAUSES = """Vous êtes l'avocat du diable d'un comité d'investissement. L'analyste a prévu les ventes, les coûts et les produits à venir d'une société. On vous donne ses JUGEMENTS et des FAITS publiés. Cherchez comment il pourrait se tromper lourdement, à cause d'UNE SEULE chose qui ferait bouger plusieurs de ses jugements ensemble.
- "cause" : un événement ou une évolution PRÉCIS qui peut arriver dans les cinq ans : qui fait quoi, à qui. Jamais une conséquence (« les ventes déçoivent »), jamais un risque valable pour toute société (« récession », « concurrence accrue »).
- "faits" : un à trois faits de la liste qui rendent cette cause possible. Sans fait, ne la citez pas.
- "signe" : ce qu'on verrait en premier, et où on le lirait.
- Écrivez pour un lecteur qui n'a pas ces listes : aucun numéro de jugement ni de fait dans "cause" et "signe".
- Des causes différentes l'une de l'autre, cinq au plus, la plus coûteuse d'abord.
Répondez par un objet JSON : {"causes": [{"cause": "…", "faits": ["F3"], "signe": "…"}]}"""

TOUCHES = """Vous êtes directeur de la recherche dans un fonds. Voici des CAUSES possibles, les JUGEMENTS d'un analyste sur une société, et des FAITS publiés. Pour chaque cause, SUPPOSEZ qu'elle est arrivée : quels jugements l'analyste devrait-il changer, et dans quel sens ?
- Un jugement est touché quand la cause agit DIRECTEMENT sur lui, par un mécanisme que vous pouvez dire en une phrase. Un jugement qui se recalcule tout seul parce qu'un autre a changé n'est pas touché. La plupart ne le sont pas : ne les citez pas.
- Pensez aux coûts autant qu'aux ventes : un engagement déjà signé se paie même si les ventes baissent, et pèse alors plus lourd dans chaque vente. Dites-le seulement si un fait le montre.
- "sens" : "hausse" (sa valeur monte) ou "baisse" (elle descend). Un coût qui monte est une hausse ; une date qui recule est une hausse. "nul", pour une probabilité de succès seulement : la cause EST l'échec de ce produit dans cet usage, il n'arrivera pas ; "acquis" : la cause suppose qu'il a réussi.
- Une cause qui vaut pour plusieurs lignes (un prix, un remboursement, un concurrent) les touche toutes : passez-les en revue une par une, celles déjà vendues d'abord.
Répondez par un objet JSON : {"causes": [{"cause": "S1", "touches": [{"jugement": "J3", "sens": "baisse", "mecanisme": "…"}]}]}"""

Appel = Callable[[str, str, float], Awaitable[Any]]


def postes(page: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    """Les jugements que M8 sait corriger, les plus lourds d'abord : la liste fermée où le modèle choisit."""
    js = [j for j in page["tous"] if j.get("corrigeable") is not False]
    return {f"J{i}": j for i, j in enumerate(js[:int(C.referentiel()["scenarios"]["jugements"])], 1)}


def _dire_postes(ps: Mapping[str, Mapping[str, Any]]) -> str:
    return "JUGEMENTS\n" + "\n".join(f"{i} : {j['nom']} — {j['quoi']}" for i, j in ps.items())


def _texte(x: Any, n: int) -> str:
    return " ".join(str(x or "").split())[:n]


def _sans_numero(x: str, ps: Mapping[str, Mapping[str, Any]]) -> str:
    """Un numéro de la liste échappé dans une phrase : le nom du jugement à sa place."""
    return re.sub(r"\bJ\d+\b", lambda m: f"« {ps[m[0]]['nom']} »" if m[0] in ps else "un autre jugement", x)


def lire_causes(objet: Any, faits: Mapping[str, Any], ps: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Les causes dites, chacune avec un fait de la liste et un signe ; le reste est écarté."""
    ls = objet.get("causes") if isinstance(objet, Mapping) else None
    out = []
    for x in ls if isinstance(ls, list) else ():
        if not isinstance(x, Mapping):
            continue
        fs = [f for f in dict.fromkeys(map(str, x.get("faits") or ())) if f in faits] if isinstance(x.get("faits"), list) else []
        cause, signe = (_sans_numero(_texte(x.get(z), n), ps) for z, n in (("cause", 400), ("signe", 300)))
        if fs and len(cause) >= 20 and len(signe) >= 10:
            out.append({"cause": cause, "signe": signe, "faits": [faits[f]["cle"] for f in fs[:3]]})
    return out[:int(C.referentiel()["scenarios"]["causes"])]


def lire_touches(objet: Any, causes: Sequence[str], ps: Mapping[str, Any]) -> dict[tuple[str, str, str], str]:
    """(cause, jugement, sens) → mécanisme ; hors des listes : écarté. Un jugement dit à la hausse ET à la baisse par une même réponse ne compte pas."""
    out: dict[tuple[str, str, str], str] = {}
    ls = objet.get("causes") if isinstance(objet, Mapping) else None
    for x in ls if isinstance(ls, list) else ():
        for t in (x.get("touches") or ()) if isinstance(x, Mapping) and isinstance(x.get("touches"), list) else ():
            if isinstance(t, Mapping) and str(x.get("cause")) in causes and str(t.get("jugement")) in ps and (t.get("sens") in (HAUSSE, BAISSE) or t.get("sens") in TRANCHE and ps[str(t["jugement"])]["jugement"] == CHANCE):
                out.setdefault((str(x["cause"]), str(t["jugement"]), str(t["sens"])), _texte(t.get("mecanisme"), 300))
    return {k: m for k, m in out.items() if k[2] in TRANCHE or (k[0], k[1], BAISSE if k[2] == HAUSSE else HAUSSE) not in out}


async def chercher(appel: Appel, page: Mapping[str, Any], matiere: Mapping[str, Any], *, raison: str) -> list[dict[str, Any]]:
    """Les causes et ce que chacune touche, sans un chiffre. Une cause qui ne touche rien à la majorité exigée ne sort pas."""
    r = C.referentiel()["scenarios"]
    ps, faits = postes(page), {f"F{i}": f for i, f in enumerate((f for f in matiere["faits"] if not f["aux_comptes"]), 1)}
    if not ps or not faits:
        return []
    from .liens import _dit
    publies = "FAITS\n" + "\n".join(_dit(i, f) for i, f in faits.items())
    causes = lire_causes(await appel(CAUSES, f"SOCIÉTÉ : {raison}\n\n{_dire_postes(ps)}\n\n{publies}", float(r["temperature"])), faits, ps)
    if not causes:
        return []
    ids = {f"S{i}": c for i, c in enumerate(causes, 1)}
    msg = f"SOCIÉTÉ : {raison}\n\nCAUSES\n" + "\n".join(f"{i} : {c['cause']}" for i, c in ids.items()) + f"\n\n{_dire_postes(ps)}\n\n{publies}"
    n = int(r["reponses"])
    lues = [lire_touches(o, list(ids), ps) for o in await asyncio.gather(*(appel(TOUCHES, msg, float(r["temperature"])) for _ in range(n)))]
    voix = Counter(k for x in lues for k in x)
    for (s, j, sens), v in list(voix.items()):          # « nul » dit par trop peu de réponses reste une baisse ; dit par assez, il l'emporte
        if sens in TRANCHE:
            if v < float(r["accord"]) * n:
                voix[(s, j, TRANCHE[sens])] = sum((s, j, TRANCHE[sens]) in x or (s, j, sens) in x for x in lues)
                del voix[(s, j, sens)]
            else:
                voix.pop((s, j, TRANCHE[sens]), None)
    out = []
    for i, c in ids.items():
        touches = [{**{z: ps[j][z] for z in ("genre", "jugement", "nom", "quoi")}, "ligne": list(ps[j]["ligne"]), "sens": sens, "accord": v / n, "mecanisme": next(x[z] for x in lues for z in ((s, j, sens), *((s, j, t) for t, y in TRANCHE.items() if y == sens)) if z in x)}
                   for (s, j, sens), v in sorted(voix.items(), key=lambda z: int(z[0][1][1:])) if s == i and v >= float(r["accord"]) * n]
        eteintes = {tuple(t["ligne"]) for t in touches if t["sens"] == NUL}         # un produit qui n'arrivera pas n'a plus ni prix ni date
        touches = [t for t in touches if tuple(t["ligne"]) not in eteintes or t["sens"] == NUL]
        if touches:
            out.append({**c, "touches": touches})
    return out


def _cle(j: Mapping[str, Any]) -> tuple[str, tuple[str, ...], str]:
    return str(j["genre"]), tuple(j["ligne"]), str(j["jugement"])


def _bout(sens: str, trio: Mapping[str, float]) -> float:
    return {NUL: 0.0, ACQUIS: 1.0}[sens] if sens in TRANCHE else trio["bas" if sens == BAISSE else "haut"]


def corrections(scenario: Mapping[str, Any], page: Mapping[str, Any]) -> list[dict[str, Any]] | None:
    """Le scénario en corrections de M8 : chaque jugement touché, fixé au bout de SA fourchette d'aujourd'hui. None si l'un d'eux n'existe plus."""
    par, out = {_cle(j): j for j in page["tous"]}, []
    for t in scenario["touches"]:
        j = par.get(_cle(t))
        if j is None or j.get("corrigeable") is False:
            return None
        motif = f"M9, si la thèse est fausse : {scenario['cause']}"
        tete = {"genre": j["genre"], "rang": j["rang"], "ligne": list(j["ligne"]), "motif": motif}
        # Le niveau d'arrivée d'abord : les années qui en dépendent se refont, puis chacune prend sa propre valeur.
        if j.get("normal"):
            out.append({**tete, "jugement": "part_normative", "annees": [], **dict.fromkeys(C.CHAMPS_DU_TRIO, _bout(t["sens"], j["normal"]))})
        out += [{**tete, "jugement": j["jugement"], "annees": [c] if c else [], **dict.fromkeys(C.CHAMPS_DU_TRIO, _bout(t["sens"], v))} for c, v in j["valeurs"].items()]
    return out


def _espere(page: Mapping[str, Any]) -> float:
    return sum(x.get("espere") or 0.0 for x in page.get("developpement") or ())


def _caisse(ensemble: Mapping[str, Any] | None) -> tuple[float | None, float | None]:
    ch = next((c for c in (ensemble or {}).get("chemins", ()) if c["scenario"] == C.CENTRAL), None)
    return (ch["tresorerie"][-1], ch["besoin"]) if ch else (None, None)


def chiffrer(scenario: Mapping[str, Any], page: Mapping[str, Any], apres: Mapping[str, Any], ens: Mapping[str, Any] | None, ens_apres: Mapping[str, Any] | None) -> dict[str, Any]:
    """Ce que la société devient : les deux pages de M8 comparées. `perte` : ce que le résultat perd par an en moyenne ; `perte_a_venir` : ce que
    perdent les ventes au pic des produits à venir, en espérance. Deux grandeurs différentes : elles se montrent à part, et ne s'ajoutent que pour ranger."""
    par = {_cle(j): j for j in page["tous"]}
    t0, t1 = page["ventes"]["total"], apres["ventes"]["total"]
    cols = [c["id"] for c in page["ventes"]["colonnes"] if c["id"] in t0 and c["id"] in t1]
    r0, r1 = ({x["colonne"]: x["resultat"] for x in p["resultat"]} for p in (page, apres))
    (c0, b0), (c1, b1) = _caisse(ens), _caisse(ens_apres)
    e0, e1 = _espere(page), _espere(apres)
    ecarts = [r1[c] - r0[c] for c in cols if c in r0 and c in r1] or [t1[c]["central"] - t0[c]["central"] for c in cols]
    touches = [{**t, "unite": par[_cle(t)]["unite"], "valeurs": {c: [v["central"], _bout(t["sens"], v)] for c, v in par[_cle(t)]["valeurs"].items()}} for t in scenario["touches"]]
    return {**scenario, "touches": touches, "ventes": {c: [t0[c]["central"], t1[c]["central"]] for c in cols}, "resultat": {c: [r0[c], r1[c]] for c in cols if c in r0 and c in r1},
            "espere": [e0, e1], "caisse": [c0, c1], "a_lever": [b0, b1], "perte": -(sum(ecarts) / len(ecarts)) if ecarts else 0.0, "perte_a_venir": e0 - e1}


def ranger(chiffres: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Les plus coûteux d'abord ; un scénario qui ne coûte rien n'est pas une thèse fausse ; une cause dont tout l'effet est déjà dans un scénario plus coûteux n'apprend
    rien de plus : la place va à la suivante."""
    def poids(z: Mapping[str, Any]) -> float:
        return float(z["perte"] + z["perte_a_venir"])

    def touche(z: Mapping[str, Any]) -> set[Any]:
        return {(_cle(t), t["sens"]) for t in z["touches"]}
    out: list[Mapping[str, Any]] = []
    for x in sorted(chiffres, key=lambda z: -poids(z)):
        if poids(x) > 0 and not any(touche(x) <= touche(y) for y in out):
            out.append(x)
    return out[:int(C.referentiel()["scenarios"]["montres"])]
