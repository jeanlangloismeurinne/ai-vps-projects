"""La recherche de passages EN CONTEXTE (M3) — détenteur unique, partagé par les modules qui lisent (M5, M6).

Reprise telle quelle de la lecture des filtres (M5, lots 2 et 4) le 2026-12-12, à l'ouverture de M6 : la même
recherche servait deux modules, une copie aurait divergé au premier correctif (#46).

1. `chercher` (M3) sort les lignes qui contiennent tous les mots d'une expression ;
2. ici, on ne garde que celles où ces mots sont dans l'ORDRE, à peu de mots d'écart (un mot vaut pour ses
   flexions, un mot court pour lui seul) ; une phrase répétée d'un dépôt à l'autre n'est gardée que dans le plus
   récent (#111) ; chaque passage est montré avec ses lignes voisines, sous un plafond de passages MONTRÉS.
Gratuit, reproductible, sans modèle.
"""
from __future__ import annotations

import re
from typing import Any, Mapping, Sequence

from . import contrat as C

_LUE_M3 = "lue"


# ── Les passages en contexte (gratuit) ──────────────────────────────────────────────────────────────

async def _lectures_lues(depot: Any, emetteur: str) -> dict[tuple[str, str], Mapping[str, Any]]:
    return {(l["empreinte"], l["lecteur"]): l for l in await depot.lectures(emetteur) if l.get("statut") == _LUE_M3}


async def _lignes_du_passage(depot: Any, lues: Mapping[tuple[str, str], Mapping[str, Any]], p: C.Passage):
    """La lecture (lecteur) dont la ligne `p.ligne` est le texte trouvé, et toutes ses lignes."""
    for (empreinte, lecteur) in sorted(lues, reverse=True):
        if empreinte != p.empreinte:
            continue
        lignes = await C.lire_lignes(depot, empreinte, lecteur)
        if len(lignes) >= p.ligne and lignes[p.ligne - 1] == p.texte:
            return lecteur, lignes
    return None, ()


def _mots(texte: str) -> list[str]:
    return re.findall(r"\w+", C.normaliser(texte))


def _vaut(attendu: str, mot: str) -> bool:
    """Un mot de l'expression vaut pour ses flexions (« expense » → « expenses ») ; un mot court (« b », « of »)
    seulement pour lui-même — « class b common stock » attrapait tout mot commençant par b."""
    return mot == attendu or (len(attendu) >= 4 and mot.startswith(attendu))


def _dans_l_ordre(expression: list[str], mots: list[str], ecart: int) -> bool:
    """Les mots de l'expression figurent dans la ligne, dans l'ordre, chacun au plus `ecart` mots après le
    précédent ; un mot vaut pour ses flexions (`_vaut`). Une prévision s'écrit
    avec des qualificatifs intercalés : « expects full year 2026 GAAP operating expenses »."""
    if not expression:
        return False
    for depart, m in enumerate(mots):
        if not _vaut(expression[0], m):
            continue
        position, trouve = depart, True
        for attendu in expression[1:]:
            suivant = next((i for i in range(position + 1, min(len(mots), position + 2 + ecart))
                            if _vaut(attendu, mots[i])), None)
            if suivant is None:
                trouve = False
                break
            position = suivant
        if trouve:
            return True
    return False


def _fenetre(lignes: tuple[str, ...], ligne: int, voisines: int, cars: int) -> tuple[int, int]:
    """Les lignes [debut, fin] (à partir de 1) autour de `ligne` : au plus `voisines` de chaque côté, et au
    plus `cars` caractères de chaque côté."""
    debut = fin = ligne
    total = 0
    while debut > 1 and ligne - debut < voisines and total + len(lignes[debut - 2]) <= cars:
        debut -= 1
        total += len(lignes[debut - 1])
    total = 0
    while fin < len(lignes) and fin - ligne < voisines and total + len(lignes[fin]) <= cars:
        fin += 1
        total += len(lignes[fin - 1])
    return debut, fin


async def candidats(depot: Any, *, emetteur: str, expressions: Sequence[str], lecture: Mapping[str, Any]):
    """Les passages à montrer : liste de dicts {id, empreinte, lecteur, genre, publie_le, adresse, debut, fin,
    texte}, dans l'ordre des expressions puis du plus récent. `lecture` porte `mots_intercales_max`,
    `passages_max`, `lignes_voisines`, `caracteres_voisins`."""
    lues = await _lectures_lues(depot, emetteur)
    retenus: dict[str, tuple[tuple, C.Passage]] = {}
    for rang, expression in enumerate(expressions):
        forme = _mots(expression)
        for p in await C.chercher(depot, emetteur=emetteur, mots=expression):
            texte = C.normaliser(p.texte)
            # M3 cherche tous les mots n'importe où : ici, dans l'ordre, à peu de mots d'écart
            if not _dans_l_ordre(forme, _mots(texte), int(lecture["mots_intercales_max"])):
                continue
            cle = (rang, tuple(-int(x) for x in (p.publie_le or "0-0-0").split("-")), p.empreinte, p.ligne)
            deja = retenus.get(texte)
            # la même phrase dans plusieurs dépôts : le plus récent (#111) ; à date égale, la première expression
            if deja is None or (cle[1], cle[0]) < (deja[0][1], deja[0][0]):
                retenus[texte] = (cle, p)
    ordonnes = [p for _, p in sorted(retenus.values(), key=lambda x: x[0])]
    passages, couverts = [], set()
    for p in ordonnes:
        if len(passages) >= int(lecture["passages_max"]):     # le plafond porte sur ce qui est MONTRÉ
            break
        if (p.empreinte, p.ligne) in couverts:
            continue
        lecteur, lignes = await _lignes_du_passage(depot, lues, p)
        if lecteur is None:
            continue
        debut, fin = _fenetre(lignes, p.ligne, int(lecture["lignes_voisines"]), int(lecture["caracteres_voisins"]))
        couverts.update((p.empreinte, i) for i in range(debut, fin + 1))
        passages.append({"id": f"P{len(passages) + 1}", "empreinte": p.empreinte, "lecteur": lecteur,
                         "genre": p.genre, "publie_le": p.publie_le, "adresse": p.adresse, "debut": debut,
                         "fin": fin, "texte": "\n".join(lignes[debut - 1:fin])})
    documents = len({e for e, _ in lues})
    return passages, documents
