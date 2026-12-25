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


async def candidats(depot: Any, *, emetteur: str, expressions: Sequence[str], lecture: Mapping[str, Any],
                    exclues: frozenset[str] = frozenset()):
    """Les passages à montrer : liste de dicts {id, empreinte, lecteur, genre, publie_le, adresse, debut, fin,
    texte}, dans l'ordre des expressions puis du plus récent — ou, si `lecture["tour_par_expression"]` est vrai,
    un passage par expression à tour de rôle. `lecture` porte `mots_intercales_max`, `passages_max`,
    `lignes_voisines`, `caracteres_voisins`. `exclues` : les documents (empreintes) à ne pas
    montrer — montrés ailleurs en entier, ou d'une source non admise ; ils restent comptés parmi les lus."""
    lues = await _lectures_lues(depot, emetteur)
    retenus: dict[str, tuple[tuple, C.Passage]] = {}
    for rang, expression in enumerate(expressions):
        forme = _mots(expression)
        for p in await C.chercher(depot, emetteur=emetteur, mots=expression):
            if p.empreinte in exclues:
                continue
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
    if lecture.get("tour_par_expression"):
        # Chaque expression prend un passage à son tour (le plus récent d'abord) : une expression fréquente
        # n'épuise plus le plafond avant que les suivantes soient lues. Débrayable : absent, l'ordre des
        # expressions fait foi (M5).
        rangs: dict[int, int] = {}
        tour = []
        for cle, p in sorted(retenus.values(), key=lambda x: x[0]):
            rangs[cle[0]] = rangs.get(cle[0], -1) + 1
            tour.append(((rangs[cle[0]], cle[0]), p))
        ordonnes = [p for _, p in sorted(tour, key=lambda x: x[0])]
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


# ── Les documents montrés EN ENTIER (gratuit) ───────────────────────────────────────────────────────

def _garder(lignes: Sequence[str], par_document: int, mots_min: int, toujours: bool = False) -> tuple[str, bool]:
    """Le texte montré d'un document : entier s'il tient sous `par_document` caractères ; sinon, ses seules
    lignes d'au moins `mots_min` mots (un menu, une liste de pays, un en-tête de tableau sont des lignes courtes),
    coupé à la dernière ligne entière sous le plafond. Rend (texte, coupé ?). Une règle de FORME : aucun site
    n'est nommé."""
    texte = "\n".join(lignes)
    if len(texte) <= par_document and not toujours:
        return texte, False
    gardees, total = [], 0
    for l in lignes:
        if len(_mots(l)) < mots_min:
            continue
        if total + len(l) + 1 > par_document:
            break
        gardees.append(l)
        total += len(l) + 1
    return "\n".join(gardees), True


async def entiers(depot: Any, *, emetteur: str, genres: Sequence[str], lecture: Mapping[str, Any],
                  exclues: frozenset[str] = frozenset(), lignes_longues: Sequence[str] = (),
                  seulement: frozenset[str] | None = None):
    """Les documents des `genres` donnés, montrés EN ENTIER (lecture courante de chacun), dans l'ordre des genres
    puis du plus récent au plus ancien, sous les plafonds de `lecture["documents_entiers"]` (`caracteres_par_document`, `mots_min_si_long`,
    `caracteres_max`). Rend (passages, omis) : un passage par document (même forme que `candidats`, `debut`=1,
    `fin`=dernière ligne, `coupe` vrai si des lignes ont été retirées) ; `omis` : (empreinte, adresse, motif) de
    chaque document de ces genres non montré — jamais tu."""
    regles = lecture["documents_entiers"]
    par_document, mots_min, plafond = (int(regles["caracteres_par_document"]), int(regles["mots_min_si_long"]),
                                       int(regles["caracteres_max"]))
    from . import coeur
    # Ordre : celui des `genres` donnés (le premier compte le plus : une présentation passe avant une page de
    # produits), puis du plus récent au plus ancien dans un genre (2026-12-12 : des pages datées de leur collecte
    # passaient pour plus récentes que la présentation et la privaient du plafond).
    rang = {g: i for i, g in enumerate(dict.fromkeys(genres))}
    docs = sorted(((l["publie_le"] or "", e, l) for e, l in (await coeur._lectures_courantes(depot, emetteur)).items()
                  if l["genre"] in rang and l.get("statut") == _LUE_M3 and e not in exclues
                  and (seulement is None or e in seulement)),
                  key=lambda x: (x[0], x[1]), reverse=True)
    docs.sort(key=lambda x: rang[x[2]["genre"]])   # tri stable : la date reste l'ordre dans un genre
    passages: list[dict[str, Any]] = []
    omis: list[tuple[str, str, str]] = []
    total = 0
    for _, empreinte, l in docs:
        lignes = tuple(await C.lire_lignes(depot, empreinte, l["lecteur"]))
        texte, coupe = _garder(lignes, par_document, mots_min, toujours=l["genre"] in lignes_longues)
        if not texte.strip():
            omis.append((empreinte, l["adresse"], f"aucune ligne d'au moins {mots_min} mots dans un document de "
                                                   f"plus de {par_document} caractères"))
            continue
        if total + len(texte) > plafond:
            omis.append((empreinte, l["adresse"], f"plafond de {plafond} caractères atteint par des documents "
                                                   "prioritaires"))
            continue
        total += len(texte)
        passages.append({"id": f"D{len(passages) + 1}", "empreinte": empreinte, "lecteur": l["lecteur"],
                         "genre": l["genre"], "publie_le": l["publie_le"], "lue_le": l.get("lue_le", ""), "adresse": l["adresse"], "debut": 1,
                         "fin": len(lignes), "texte": texte, "coupe": coupe})
    return passages, tuple(omis)
