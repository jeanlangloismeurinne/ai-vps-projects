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


async def calendrier(appel: Any, k: m7.Classeur, *, documents: str, textes: Mapping[str, str], raison: str, le: str, taux_de_base: str) -> tuple[tuple[Calendrier, ...], tuple[str, ...]]:
    ls = lignes(k)
    if not ls:
        return (), ()
    msg = (f"SOCIÉTÉ : {raison}\n\n{documents}\n\n{CONSIGNE}\n\nNous sommes le {le}.\nTAUX DE BASE (essais comparables)\n{taux_de_base or 'aucun fait : dites-le'}\n\nLIGNES\n"
           + json.dumps([{"id": f"P{i}", "ligne": x.nom} for i, x in enumerate(ls, 1)], ensure_ascii=False))
    n = int(coeur.referentiel()["societe"]["reponses"])
    premiere = await appel("Vous êtes analyste financier. Vous répondez en JSON.", msg, 0.3)      # la première met le dossier en cache, les autres le lisent
    autres = await asyncio.gather(*(appel("Vous êtes analyste financier. Vous répondez en JSON.", msg, 0.3) for _ in range(n - 1)))
    return retenir(ls, [premiere, *autres], textes, annee=int(le[:4]))
