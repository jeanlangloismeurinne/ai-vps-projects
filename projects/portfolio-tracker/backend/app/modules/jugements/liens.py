"""Les faits importants jamais montrés à la case qu'ils touchent (lot 2).

*Ce que ferait un vrai fonds* : un fait est classé chez l'analyste qui l'a trouvé ; le directeur de la recherche le porte à celui dont il change la
prévision. Constaté le 2026-12-24 : 390 Md$ d'engagements d'achat rangés avec les ventes, jamais vus par qui prévoit les coûts ; des redevances de
4,55 % des ventes vues par personne.

Le modèle relie un fait à une case d'une liste fermée, sans voir ce que l'enquête y a mis ; le code garde la majorité, écarte ce que la case avait
déjà sous les yeux, et réunit les faits qui disent la même chose. La NATURE du fait se dit avant de le porter : l'argent rendu à un prêteur, même par une
part des ventes, est de la dette, jamais un coût des ventes (constaté le 2026-12-24 : des redevances versées à un financeur portées au coût des ventes). Il ne sort d'ici aucun chiffre : la case est à rejuger avec ces faits.
"""
from __future__ import annotations

import asyncio
from collections import Counter
from dataclasses import dataclass, replace
from typing import Any, Awaitable, Callable, Mapping, Sequence

from . import contrat as C

HAUSSE, BAISSE, INDECIS = "hausse", "baisse", "indecis"
POIDS = ("decisif", "notable")
NATURES = ("exploitation", "financement", "investissement", "impot", "aucune")

CONSIGNE = """Vous êtes directeur de la recherche dans un fonds. Vos analystes ont prévu les CASES ci-dessous pour une société, chacun de son côté. Voici des FAITS publiés que certains n'ont pas eus. Pour chaque fait, demandez-vous : l'analyste d'une case changerait-il sa prévision en l'apprenant, et pourquoi ?
- Un lien demande un MÉCANISME direct, en une phrase : ce fait oblige, plafonne, coûte ou rapporte à CETTE case. « C'est le même sujet » ou « cela montre que la société va bien » n'est pas un mécanisme.
- "sens" : l'effet sur la case si l'analyste en tient compte : "hausse" (la case monte) ou "baisse" (elle descend). Pour un coût, "hausse" veut dire qu'il coûte plus.
- "nature" : ce que le fait fait payer ou encaisser à la société, au sens des comptes, quelle que soit la case : "exploitation" (un coût ou un revenu de l'activité), "financement" (de l'argent prêté ou avancé à la société, ses intérêts, son remboursement, y compris par une part des ventes versée à celui qui a apporté l'argent), "investissement" (des équipements, des bâtiments), "impot", "aucune" (il ne fait rien payer : un volume, une durée, un prix, une règle).
- "poids" : "decisif" (la prévision serait refaite), "notable" (elle bougerait), "mineur".
- Chaque analyste a déjà les comptes publiés (ventes, dépenses, créances, trimestre par trimestre) et la description de ce qu'il prévoit : un fait qui ne fait que les redire ne lui apprend rien. Cherchez ce qui l'OBLIGERAIT à revoir son chiffre : un engagement, une dette, une redevance, un plafond, une règle, un client ou un concurrent qui change. La plupart des faits ne touchent rien : ne les citez pas. Au plus deux cases par fait, les plus directes.
Répondez par un objet JSON : {"liens": [{"fait": "F3", "case": "C2", "mecanisme": "…", "sens": "hausse", "nature": "exploitation", "poids": "decisif"}]}"""

Appel = Callable[[str, str, float], Awaitable[Any]]


@dataclass(frozen=True)
class Lien:
    """Un fait et une case qui ne l'a jamais vu. `ecarte` : pourquoi il ne se porte pas à cette case (sa nature n'y entre pas) ; vide s'il s'y porte. `accord` : la part des réponses qui le disent ; `semblables` : les autres faits qui disent pareil."""
    fait: str
    case: tuple[str, str]
    variable: str
    nom: str
    sens: str
    poids: str
    mecanisme: str
    accord: float
    semblables: tuple[str, ...] = ()
    nature: str = ""
    ecarte: str = ""


def _dit(i: str, f: Mapping[str, Any]) -> str:
    return f"{i} : {f['quoi']} — {f['perimetre']} — {f['periode'] or 'sans période'}{' (PRÉVU)' if f['prevu'] else ''} : {f['publie']} — « {' '.join(str(f['phrase']).split())[:220]} »"


def message(raison: str, cases: Mapping[str, Mapping[str, Any]], faits: Mapping[str, Mapping[str, Any]]) -> str:
    return (f"SOCIÉTÉ : {raison}\n\nCASES\n" + "\n".join(f"{i} : {c['nom']}" for i, c in cases.items()) + "\n\nFAITS\n" + "\n".join(_dit(i, f) for i, f in faits.items()))


def lire(objet: Any, cases: Mapping[str, Any], faits: Mapping[str, Any]) -> dict[tuple[str, str, str], tuple[str, str, str]]:
    """(fait, case, sens) → (poids, mécanisme, nature) ; hors des listes, sans mécanisme, sans nature ou mineur : écarté."""
    out: dict[tuple[str, str, str], tuple[str, str, str]] = {}
    ls = objet.get("liens") if isinstance(objet, Mapping) else None
    for x in ls if isinstance(ls, list) else ():
        if not isinstance(x, Mapping):
            continue
        cle = (str(x.get("fait")), str(x.get("case")), str(x.get("sens")))
        dit = " ".join(str(x.get("mecanisme") or "").split())
        if cle[0] in faits and cle[1] in cases and cle[2] in (HAUSSE, BAISSE) and x.get("poids") in POIDS and x.get("nature") in NATURES and len(dit) >= 15:
            out.setdefault(cle, (str(x["poids"]), dit[:400], str(x["nature"])))
    return out


def _pas_ici(ligne: Sequence[str], nature: str) -> str:
    """Pourquoi un fait de cette nature n'entre pas dans cette ligne ; vide s'il peut y entrer."""
    r = C.referentiel()["liens"]
    refusees = r["natures_refusees"].get(ligne[1] if ligne[0].startswith("#") else "ventes", ())
    return str(r["ou_va"][nature]) if nature in refusees else ""


def _meme_chiffre(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    """La même grandeur, la même valeur, des dates qui ne se contredisent pas : une autre source, ou un autre libellé, dit la même chose."""
    return (a["mesure"] == b["mesure"] and abs(a["valeur"] - b["valeur"]) <= .003 * max(abs(a["valeur"]), abs(b["valeur"])) and (not a["fin"] or not b["fin"] or a["fin"] == b["fin"]))


def retenir(reponses: Sequence[Mapping[tuple[str, str, str], tuple[str, str, str]]], cases: Mapping[str, Mapping[str, Any]], faits: Mapping[str, Mapping[str, Any]],
            vus: Mapping[str, Sequence[str]], *, accord: float, tous: Sequence[Mapping[str, Any]] = ()) -> list[Lien]:
    """L'accord des réponses, et seulement ce que la case n'avait jamais vu : ni ce fait, ni le même chiffre de la même période noté depuis une autre source
    (`tous` : les faits du carnet). Un fait relu sous deux libellés pour la même case et le même chiffre compte une fois."""
    deja_vus = {g: [f for f in tous if f["cle"] in set(cles)] for g, cles in vus.items()}
    n, voix = len(reponses), Counter(k for r in reponses for k in r)
    tenus: list[Lien] = []
    for (f, c, sens), v in voix.items():
        g = cases[c]["groupe"]
        if v < accord * n or faits[f]["cle"] in set(vus.get(g, ())) or any(_meme_chiffre(faits[f], y) for y in deja_vus.get(g, ())):
            continue
        dits = [r[(f, c, sens)] for r in reponses if (f, c, sens) in r]
        poids = POIDS[0] if sum(x[0] == POIDS[0] for x in dits) > len(dits) / 2 else POIDS[1]
        nature = Counter(x[2] for x in dits).most_common(1)[0][0]
        tenus.append(Lien(faits[f]["cle"], tuple(cases[c]["ligne"]), cases[c]["variable"], cases[c]["nom"], sens, poids, dits[0][1], v / n, nature=nature, ecarte=_pas_ici(cases[c]["ligne"], nature)))
    tenus.sort(key=lambda x: (POIDS.index(x.poids), -x.accord))
    par = {x["cle"]: x for x in faits.values()}
    out: list[Lien] = []
    for x in tenus:
        i = next((i for i, y in enumerate(out) if y.case == x.case and _meme_chiffre(par[y.fait], par[x.fait])), None)
        if i is None:
            out.append(x)
        else:       # le même chiffre lu à la hausse et à la baisse : il touche la case, le sens ne se dit pas
            out[i] = replace(out[i], semblables=(*out[i].semblables, x.fait), sens=out[i].sens if out[i].sens == x.sens else INDECIS)
    return out


async def relier(appel: Appel, matiere: Mapping[str, Any], *, raison: str) -> list[Lien]:
    """Un fait que toutes les cases ont vu ne se relit pas. Une case dont le passage n'a rien gardé de ce qu'il avait vu n'est pas dans `matiere`."""
    r = C.referentiel()["liens"]
    cases = {f"C{i}": c for i, c in enumerate(matiere["cases"], 1)}
    groupes = {c["groupe"] for c in matiere["cases"]}
    vus = {g: set(matiere["vus"].get(g, ())) for g in groupes}
    # Un montant que la société a réalisé sur une période close est aux comptes : chacun l'a, sous un nom ou un autre.
    a_lire = [f for f in matiere["faits"] if not f["aux_comptes"] and any(f["cle"] not in vus[g] for g in groupes)]
    if not cases or not a_lire:
        return []
    faits = {f"F{i}": f for i, f in enumerate(a_lire, 1)}
    ids, pas = list(faits), int(r["faits_par_lecture"])
    lots = [{i: faits[i] for i in ids[x:x + pas]} for x in range(0, len(ids), pas)]

    async def reponse() -> dict[tuple[str, str, str], tuple[str, str, str]]:
        os_ = await asyncio.gather(*(appel(CONSIGNE, message(raison, cases, lot), float(r["temperature"])) for lot in lots))
        return {k: v for o, lot in zip(os_, lots) for k, v in lire(o, cases, lot).items()}
    return retenir([await reponse() for _ in range(int(r["reponses"]))], cases, faits, matiere["vus"], accord=float(r["accord"]), tous=matiere["faits"])
