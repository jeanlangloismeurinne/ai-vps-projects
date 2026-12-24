"""La date qu'un document écrit en tête, quand sa source n'en donne pas (pur).

Constaté le 2026-12-24 sur un émetteur européen : un site de société ne date pas ses fichiers. Sans date, un communiqué d'octobre ne se distingue plus d'un communiqué
d'avril, et « le plus récent » ne veut rien dire. La première date COMPLÈTE écrite en tête est celle du document ; une date à venir (la prochaine publication) n'en est pas une.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Sequence

_EN = "january february march april may june july august september october november december".split()
_FR = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
_MOIS = {**{m[:3]: i for i, m in enumerate(_EN, 1)}, **{m: i for i, m in enumerate(_EN, 1)}, **{m: i for i, m in enumerate(_FR, 1)}, "sept": 9, "fevrier": 2, "aout": 8, "decembre": 12}
_NOM = "|".join(sorted(_MOIS, key=len, reverse=True))
_MOIS_JOUR = re.compile(rf"\b({_NOM})\.? (\d{{1,2}})(?:st|nd|rd|th)?,? (20\d\d)\b", re.I)
_JOUR_MOIS = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th|er)? ({_NOM})\.?,? (20\d\d)\b", re.I)


def date_ecrite(lignes: Sequence[str], *, au_plus: str, tete: int = 60) -> str:
    """AAAA-MM-JJ de la première date complète des `tete` premières lignes, au plus tard `au_plus` ; vide sinon."""
    t = " ".join(lignes[:tete])
    vues = [(m.start(), m[3], m[1], m[2]) for m in _MOIS_JOUR.finditer(t)] + [(m.start(), m[3], m[2], m[1]) for m in _JOUR_MOIS.finditer(t)]
    for _, an, mois, jour in sorted(vues):
        try:
            x = date(int(an), _MOIS[mois.lower()], int(jour)).isoformat()
        except ValueError:
            continue
        if x <= au_plus:
            return x
    return ""
