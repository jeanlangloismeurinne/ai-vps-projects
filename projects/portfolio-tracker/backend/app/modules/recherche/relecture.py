"""La seconde lecture d'un fait avant qu'il n'entre au carnet : l'étiquette dit-elle bien ce que la phrase mesure ?

*Ce que ferait un vrai fonds* : un second analyste reprend chaque note sans avoir lu le dossier. Il ne voit que la phrase, le nombre et l'étiquette ; il dit
d'abord avec ses mots ce que le nombre compte, puis compare. Le code vérifie qu'un chiffre est écrit ; lui seul voit qu'il est mal nommé.
"""
from __future__ import annotations

import asyncio
import re
from typing import Any, Mapping, Sequence

CONFORME = "conforme"
VERDICTS = {
    CONFORME: "",
    "restriction_omise": "l'étiquette oublie une restriction que la phrase pose",
    "autre_grandeur": "ce nombre mesure autre chose",
    "partie_ou_total": "ce nombre est celui d'une partie, d'un total ou d'un autre élément de la phrase",
}
CONSIGNE = """Vous relisez les notes d'un autre analyste, sans connaître le dossier. Chaque note a un NOMBRE, une ÉTIQUETTE (ce que l'analyste dit que ce nombre mesure, et son périmètre) et la PHRASE du document d'où il vient, avec le passage autour. Pour chaque note :
1. "la_phrase_dit" : à partir de la phrase et du passage SEULS, dites en une ligne ce que CE nombre compte : quoi, de qui, avec quelles restrictions, et, pour un pourcentage, la part DE QUOI.
2. "verdict" : comparez avec l'étiquette et son périmètre, pris ensemble :
- "conforme" : l'étiquette dit la même chose ; des mots différents, une traduction, une précision en plus tirée du passage (dates, source, unité) ou un périmètre qui porte la restriction restent conformes ;
- "restriction_omise" : la phrase restreint le nombre (« porteurs de la mutation », « représentant 30 % des cas », « seulement les clients directs ») et ni l'étiquette ni le périmètre ne le disent, si bien qu'on prendrait la partie pour le tout ;
- "autre_grandeur" : le nombre mesure autre chose que l'étiquette (ceux qui NE reçoivent PAS au lieu de ceux qui reçoivent, une estimation au lieu d'un écart, une part de ventes au lieu d'un nombre de clients, une survie au lieu d'une durée de traitement) ;
- "partie_ou_total" : la phrase porte plusieurs nombres et l'étiquette décrit un autre que celui-ci (le total, un autre pays, un autre produit, un autre élément de la liste).
Ne jugez ni l'intérêt du fait, ni son arrondi, ni ses dates : seulement si l'étiquette nomme ce que le nombre mesure. Une ligne de tableau donne la MÊME grandeur sur plusieurs périodes (ce trimestre, le précédent, l'an dernier) : la note dit de quelle période est son nombre, "partie_ou_total" ne s'emploie jamais pour cela. Un tableau sans en-tête visible, dont l'étiquette ne contredit rien : "conforme".
Répondez par un objet JSON : {"notes": [{"id": "N1", "la_phrase_dit": "…", "verdict": "conforme"}]}"""


def ligne_de_tableau(phrase: str) -> bool:
    """Plusieurs nombres, presque pas de mots : la même grandeur sur plusieurs périodes, pas une énumération en prose."""
    nombres = re.findall(r"\d[\d.,]*", phrase)
    return len(nombres) >= 3 and len(re.findall(r"[^\W\d_]{2,}", phrase)) <= 2 * len(nombres)


def _note(i: str, f: Any) -> str:
    p = f.preuve
    autour = " ".join(p.passage.split())
    phrase = " ".join(p.phrase.split())
    return (f"{i}\nNOMBRE : {f.publie}\nÉTIQUETTE : {f.quoi}\nPÉRIMÈTRE : {f.perimetre}\nPÉRIODE DU NOMBRE : {f.debut or 'non dite'} au {f.fin or 'non dite'}\nPHRASE : « {phrase[:600]} »"
            + (f"\nPASSAGE : « {autour[:900]} »" if autour != phrase else ""))


async def relire(appel: Any, faits: Sequence[Any], *, par_lot: int = 12) -> dict[str, tuple[str, str]]:
    """clé du fait → (verdict, ce que la phrase dit). Un fait sans réponse lisible n'y est pas : à l'appelant de dire ce que vaut un silence."""
    async def lot(fs: Sequence[Any]) -> dict[str, tuple[str, str]]:
        ids = {f"N{i}": f for i, f in enumerate(fs, 1)}
        o = await appel(CONSIGNE, "NOTES À RELIRE\n\n" + "\n\n".join(_note(i, f) for i, f in ids.items()), 0.0)
        ns = o.get("notes") if isinstance(o, Mapping) else None
        # Dans un tableau, « un autre élément » est presque toujours une autre période, que le fait porte et que le code vérifie (mesuré : 14 fausses alertes sur 190).
        return {ids[n["id"]].cle: (CONFORME if n["verdict"] == "partie_ou_total" and ligne_de_tableau(ids[n["id"]].preuve.phrase) else n["verdict"], " ".join(str(n.get("la_phrase_dit") or "").split())[:300])
                for n in (ns if isinstance(ns, list) else ()) if isinstance(n, Mapping) and n.get("id") in ids and n.get("verdict") in VERDICTS}
    out: dict[str, tuple[str, str]] = {}
    for x in await asyncio.gather(*(lot(faits[i:i + par_lot]) for i in range(0, len(faits), par_lot))):
        out |= x
    return out
