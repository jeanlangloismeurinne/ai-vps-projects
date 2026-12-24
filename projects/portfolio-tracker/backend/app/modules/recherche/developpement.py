"""Les lignes pas encore vendues : leur calendrier et leur chance d'arriver, puis leurs ventes au pic par la même enquête.

*Ce que ferait un vrai fonds* : pour un produit en développement, l'analyste pose quatre questions distinctes. Quand arrive-t-il ? (l'essai en
cours, sa fin de recrutement, le dépôt.) Quand atteint-il son pic, et jusqu'à quand est-il protégé ? Quelle chance a-t-il d'arriver ? (le taux des
essais comparables, corrigé de ce qu'on sait déjà de CE produit.) Et, s'il arrive, combien vendra-t-il au pic ? Il ne mélange jamais la
dernière avec la chance : les ventes au pic se chiffrent « supposé approuvé », la probabilité s'applique à part.
"""
from __future__ import annotations

import asyncio
import json
import statistics
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from app.modules.classeur import contrat as m7

from . import coeur

CONSIGNE = """Vous êtes analyste dans un fonds. La société ci-dessus développe des produits pas encore vendus. Pour CHAQUE ligne demandée, à partir des documents, donnez :
- "lancement" : l'année civile de la première vente ; partez de l'essai qui décide (fin de recrutement, résultats attendus), ajoutez le suivi des malades, le dépôt et l'examen ;
- "pic" : l'année civile où ses ventes seraient les plus hautes, s'il est approuvé ;
- "exclusivite" : l'année civile où il perd sa protection (brevet, exclusivité réglementaire) ;
- "probabilite" : la probabilité (0 à 1) qu'il arrive sur le marché pour CET usage ; partez du TAUX DE BASE donné, puis corrigez de ce que les documents montrent déjà de ce produit (efficacité dans un usage voisin, approbation déjà obtenue, sécurité) ; ne dépassez jamais 0.95.
Chacun : bas <= central <= haut ("lancement", "pic", "exclusivite" : des années entières ; bas = la plus proche). "preuves" : pour chacun, la phrase du document qui le fonde, recopiée mot pour mot, et son "document" (D1, D2…) ; vide si aucune phrase ne le fonde. "raisonnement" : une phrase par grandeur.
Répondez par un objet JSON : {"lignes": [{"id": "P1", "lancement": {"bas": 2028, "central": 2029, "haut": 2030}, "pic": {…}, "exclusivite": {…}, "probabilite": {"bas": 0.4, "central": 0.55, "haut": 0.7}, "preuves": {"lancement": {"document": "D1", "phrase": "…"}}, "raisonnement": {"lancement": "…", "pic": "…", "exclusivite": "…", "probabilite": "…"}}]}"""

# clé rendue → variable du classeur
VARIABLES = {"lancement": "annee_de_lancement", "pic": "annee_du_pic", "exclusivite": "fin_d_exclusivite", "probabilite": "probabilite_de_succes"}
PIC = "ventes_au_pic"


@dataclass(frozen=True)
class Calendrier:
    """Une ligne en développement : par variable du classeur, le trio (médiane), son raisonnement, et la phrase vérifiée qui la fonde (vide sinon)."""
    ligne: tuple[str, str]
    nom: str
    valeurs: Mapping[str, tuple[float, float, float]]
    appuis: Mapping[str, str]
    preuves: Mapping[str, tuple[str, str]]


def lignes(k: m7.Classeur) -> tuple[m7.Ligne, ...]:
    """Les lignes dont la méthode est « lancement et pic »."""
    return tuple(x for x in k.lignes if x.genre == m7.REVENU and x.methode.id == "lancement_et_pic")


def _trio(cle: str, x: Any, annee: int) -> tuple[float, float, float] | None:
    try:
        b, c, h = (float(x[z]) for z in ("bas", "central", "haut"))
    except (KeyError, TypeError, ValueError):
        return None
    if not b <= c <= h:
        return None
    if cle == "probabilite":
        return (b, c, h) if 0 <= b and h <= 0.95 else None
    return (b, c, h) if annee <= b and h <= annee + 40 and all(v == int(v) for v in (b, c, h)) else None


def _plat(x: Any) -> str:
    return " ".join(str(x or "").casefold().split())


def retenir(ls: Sequence[m7.Ligne], reponses: Sequence[Any], textes: Mapping[str, str], *, annee: int) -> tuple[tuple[Calendrier, ...], tuple[str, ...]]:
    """Médiane des réponses valides et cohérentes (lancement ≤ pic ≤ fin d'exclusivité) ; une preuve ne compte que si sa phrase est dans son document."""
    n, out, manques = len(reponses), [], []
    for i, lg in enumerate(ls, 1):
        rs = []
        for r in reponses:
            hs = r.get("lignes") if isinstance(r, Mapping) else None
            x = next((h for h in hs if isinstance(h, Mapping) and h.get("id") == f"P{i}"), None) if isinstance(hs, list) else None
            if x is None:
                continue
            t = {c: _trio(c, x.get(c), annee) for c in VARIABLES}
            if any(v is None for v in t.values()) or not t["lancement"][1] <= t["pic"][1] <= t["exclusivite"][1]:  # type: ignore[index]
                continue
            rs.append((x, t))
        if len(rs) <= n // 2:
            manques.append(f"{lg.nom} : {len(rs)} réponse(s) valide(s) sur {n}, pas de majorité")
            continue
        vals = {VARIABLES[c]: tuple(statistics.median(t[c][z] for _, t in rs) for z in range(3)) for c in VARIABLES}  # type: ignore[index]
        appuis, preuves = {}, {}
        for c, v in VARIABLES.items():
            proche = min(rs, key=lambda z: abs(z[1][c][1] - vals[v][1]))[0]             # la réponse la plus proche de la médiane parle pour elle
            appuis[v] = str((proche.get("raisonnement") or {}).get(c) or "")[:400] if isinstance(proche.get("raisonnement"), Mapping) else ""
            for x, _ in rs:
                p = (x.get("preuves") or {}).get(c) if isinstance(x.get("preuves"), Mapping) else None
                if isinstance(p, Mapping) and len(_plat(p.get("phrase"))) >= 20 and _plat(p.get("phrase")) in _plat(textes.get(str(p.get("document")), "")):
                    preuves[v] = (str(p["document"]), " ".join(str(p["phrase"]).split())[:400])
                    break
        out.append(Calendrier(lg.cle, lg.nom, vals, appuis, preuves))
    return tuple(out), tuple(manques)


async def calendrier(appel: Any, k: m7.Classeur, *, documents: str, textes: Mapping[str, str], raison: str, le: str, taux_de_base: str, derniere: Mapping[str, Any] | None = None) -> tuple[tuple[Calendrier, ...], tuple[str, ...]]:
    ls = lignes(k)
    if not ls:
        return (), ()
    msg = (f"SOCIÉTÉ : {raison}\n\n{documents}\n\n{CONSIGNE}\n\nNous sommes le {le}.\nTAUX DE BASE (essais comparables)\n{taux_de_base or 'aucun fait : dites-le'}\n\nLIGNES\n"
           + json.dumps([{"id": f"P{i}", "ligne": x.nom} for i, x in enumerate(ls, 1)], ensure_ascii=False))
    avant = {(tuple(h["ligne"]), h["variable"]): h["valeurs"][0] for h in (derniere or {}).get("hypotheses", ())}
    dits = [f"P{i} : " + " ; ".join(f"{c} {v['bas']:g} / {v['central']:g} / {v['haut']:g}" for c, w in VARIABLES.items() if (v := avant.get((x.cle, w)))) for i, x in enumerate(ls, 1) if any((x.cle, w) in avant for w in VARIABLES.values())]
    if dits:                                # on révise, on ne refait pas
        msg += "\n\nVOTRE DERNIÈRE ESTIMATION (reprenez-la telle quelle, sauf si un document la contredit : dites alors lequel dans \"raisonnement\")\n" + "\n".join(dits)
    n = int(coeur.referentiel()["societe"]["reponses"])
    premiere = await appel("Vous êtes analyste financier. Vous répondez en JSON.", msg, 0.3)      # la première met le dossier en cache, les autres le lisent
    autres = await asyncio.gather(*(appel("Vous êtes analyste financier. Vous répondez en JSON.", msg, 0.3) for _ in range(n - 1)))
    return retenir(ls, [premiere, *autres], textes, annee=int(le[:4]))


# ── Les lignes face à face ──────────────────────────────────────────────────────────────────────────
CONSIGNE_PARTAGE = """Vous êtes analyste dans un fonds. La société ci-dessus aura PLUSIEURS produits pour les mêmes clients. Supposez-les tous approuvés et au plus haut de leurs ventes. Répartissez les clients de ce marché, qui font UN : la part que servira chaque produit de la société, et la part des AUTRES (concurrents, traitement ou produit d'aujourd'hui). Un client servi par un produit ne l'est pas par l'autre, sauf si un document dit que les deux s'emploient ensemble : dites-le alors dans "appui" et comptez-le dans chacun. Un produit réservé à un profil ne peut pas dépasser la part de ce profil, donnée comme "au plus". Les centraux, "autres" compris, font 1.
"bas" et "haut" : les valeurs que vous seriez surpris de voir dépassées.
Répondez par un objet JSON : {"parts": {"P1": {"bas": 0.2, "central": 0.3, "haut": 0.4}, "P2": {"bas": 0.05, "central": 0.1, "haut": 0.2}, "autres": {"bas": 0.4, "central": 0.6, "haut": 0.7}}, "appui": "une phrase par part"}"""
CONSIGNE_SUITES = """Vous êtes analyste dans un fonds. Voici les lignes de revenus d'une société. Certaines servent des clients qui ont déjà pu être servis par une AUTRE ligne, plus tôt dans leur parcours (une première ligne de traitement puis une deuxième, une première machine puis son renouvellement), et qui, une fois servis plus tôt par ce même produit, ne le seront plus à l'étape suivante. Citez ces couples, et eux seuls ; aucun si vous n'êtes pas certain.
Répondez par un objet JSON : {"couples": [{"avant": "P1", "apres": "P2", "pourquoi": "…"}]}"""


def clients(calcul: Any) -> float | None:
    """Les clients que se disputent les fournisseurs : la population et ses filtres, avant la part servie."""
    if calcul.nom != "clients_par_filtres":
        return None
    t = {g.id: g.central for g in calcul.termes}
    out = t["population"]
    for k in ("profil", "etape", "acces"):
        out *= t.get(k, 1.0)
    return out


def marches(pics: Mapping[tuple[str, str], Any]) -> dict[str, list[tuple[str, str]]]:
    """Les lignes de la société qui se disputent le même marché (la même case de marché à la carte), au moins deux."""
    par: dict[str, list[tuple[str, str]]] = {}
    for li, e in pics.items():
        if e.trio is not None and all(clients(c) is not None for c in e.estimation.retenus):
            par.setdefault(li[1], []).append(li)
    return {m: ls for m, ls in par.items() if m and len(ls) > 1}


def lire_partage(ids: Mapping[str, float], reponses: Sequence[Any]) -> dict[str, tuple[float, float, float]] | None:
    """Médiane des répartitions valides : elles font 1, et aucun produit ne sert plus que son profil (`ids` : son « au plus »). None sans majorité."""
    ok = []
    for r in reponses:
        ps = r.get("parts") if isinstance(r, Mapping) else None
        try:
            t = {i: tuple(float(ps[i][z]) for z in ("bas", "central", "haut")) for i in (*ids, "autres")}  # type: ignore[index]
        except (KeyError, TypeError, ValueError):
            continue
        if any(not 0 <= b <= c <= h <= 1 for b, c, h in t.values()) or abs(sum(x[1] for x in t.values()) - 1) > 0.02 or any(t[i][1] > m + 1e-9 for i, m in ids.items()):
            continue
        ok.append(t)
    if len(ok) <= len(reponses) // 2:
        return None
    med = {i: tuple(statistics.median(t[i][z] for t in ok) for z in range(3)) for i in ids}
    trop = sum(x[1] for x in med.values())
    return {i: tuple(min(v / max(1.0, trop), ids[i]) for v in x) for i, x in med.items()}  # type: ignore[misc]


async def partager(appel: Any, ls: Sequence[tuple[str, str]], pics: Mapping[tuple[str, str], Any], noms: Mapping[tuple[str, str], str], *, raison: str, le: str, faits: str,
                   dernieres: Mapping[tuple[str, str], tuple[float, float, float]] | None = None) -> dict[tuple[str, str], tuple[float, float, float]] | None:
    """La part servie de chaque ligne d'un même marché, jugées ensemble ; rend la part de SES clients possibles."""
    bassin = {li: clients(pics[li].estimation.retenus[0]) or 0.0 for li in ls}
    large = max(bassin.values())
    ids = {f"P{i}": li for i, li in enumerate(ls, 1)}
    plafonds = {i: bassin[li] / large for i, li in ids.items()}
    seuls = {li: next(g.central for g in pics[li].estimation.retenus[0].termes if g.id == "part_servie") for li in ls}
    msg = (f"SOCIÉTÉ : {raison}\n\n{CONSIGNE_PARTAGE}\n\nNous sommes le {le}. Clients de ce marché par an : {large:,.0f}.\nPRODUITS DE LA SOCIÉTÉ\n"
           + "\n".join(f"{i} = {noms[li]} : clients possibles {bassin[li]:,.0f}, soit au plus {plafonds[i]:.2f} du marché ; jugé SEUL, il en servait {seuls[li]:.0%}" for i, li in ids.items())
           + ("\n\nVOTRE DERNIÈRE RÉPARTITION (gardez-la, sauf si un fait la contredit)\n" + " ; ".join(f"{i} {' / '.join(f'{v * plafonds[i]:.2f}' for v in dernieres[li])}" for i, li in ids.items() if li in dernieres) if dernieres else "")
           + f"\n\nFAITS DU CARNET\n{faits}")
    n = int(coeur.referentiel()["societe"]["reponses"])
    med = lire_partage(plafonds, await asyncio.gather(*(appel("Vous êtes analyste financier. Vous répondez en JSON.", msg, 0.3) for _ in range(n))))
    return None if med is None else {li: tuple(min(1.0, v / plafonds[i]) for v in med[i]) for i, li in ids.items()}  # type: ignore[misc]


async def suites(appel: Any, noms: Mapping[tuple[str, str], str], *, raison: str) -> tuple[tuple[tuple[str, str], tuple[str, str], str], ...]:
    """Les couples (avant, après) de lignes où un client servi plus tôt ne l'est plus ensuite ; retenus à la majorité."""
    ids = {f"P{i}": li for i, li in enumerate(noms, 1)}
    if len(ids) < 2:
        return ()
    msg = f"SOCIÉTÉ : {raison}\n\n{CONSIGNE_SUITES}\n\nLIGNES\n" + "\n".join(f"{i} = {noms[li]}" for i, li in ids.items())
    voix: dict[tuple[str, str], list[str]] = {}
    n = int(coeur.referentiel()["societe"]["reponses"])
    for r in await asyncio.gather(*(appel("Vous êtes analyste financier. Vous répondez en JSON.", msg, 0.3) for _ in range(n))):
        cs = r.get("couples") if isinstance(r, Mapping) else None
        for (a, b), p in {(str(x.get("avant")), str(x.get("apres"))): str(x.get("pourquoi") or "")[:200] for x in (cs if isinstance(cs, list) else ()) if isinstance(x, Mapping)}.items():
            if a in ids and b in ids and a != b:
                voix.setdefault((a, b), []).append(p)
    return tuple((ids[a], ids[b], ps[0]) for (a, b), ps in voix.items() if len(ps) > n // 2)
