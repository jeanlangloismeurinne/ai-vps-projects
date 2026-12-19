"""Le classement des classeurs établis (M7 lot 2, migration 071).

*Ce que ferait un vrai fonds* : le classeur remis à l'analyste est classé, daté, avec ce qu'il a lu (quelle carte,
quelles corrections, quels comptes) ; si rien de cela n'a changé, on ne le refait pas ; si une des trois choses
change, le nouveau se classe À CÔTÉ — l'ancien reste lisible, celui qu'on avait sous les yeux ce jour-là.

- La clé d'un classeur (`coeur.cle`) : l'empreinte de la carte retenue (relevée + vos corrections), celle des
  comptes, la spécialité, les versions du contrat et du référentiel. Même clé : rien n'est refait ni rangé.
- Rangé en AJOUT SEUL ; une clé ne se range qu'une fois par émetteur (la base le refuse aussi). Le classeur « en
  vigueur » est celui dont la clé est celle des entrées d'aujourd'hui (`de_cle`), pas le dernier rangé : une carte
  corrigée puis remise comme avant retrouve son classeur d'avant, sans en ranger un second.
- Un classeur qui contredit le contrat (`coeur.defauts`) est refusé AVANT d'être rangé.
"""
from __future__ import annotations

from typing import Any, Mapping

from . import coeur
from . import contrat as C
from . import serialisation as S


def _rangee(rang: int, ligne: Mapping[str, Any]) -> C.ClasseurRange:
    ancien = str(ligne["version_contrat"]).split(".")[0] != C.VERSION_CONTRAT.split(".")[0]
    return C.ClasseurRange(rang=rang, emetteur=ligne["emetteur"], cle=ligne["cle"], le=ligne["le"],
                           carte_rang=int(ligne["carte_vue"]["rang"]), carte_empreinte=ligne["carte_vue"]["empreinte"],
                           corrections=int(ligne["corrections"]),
                           classeur=S.depuis_dict(C.Classeur, ligne["classeur"], tolerant=ancien))


async def ranger(depot: Any, classeur: C.Classeur, *, le: str, carte_rang: int, carte_empreinte: str,
                 corrections: int) -> C.ClasseurRange:
    """Range le classeur avec la carte vue (son rang et son empreinte chez M6) et le nombre de corrections rejouées.
    Refusé (`ClasseurRefuse`) s'il contredit le contrat ou si sa clé est déjà rangée pour cet émetteur."""
    manques = coeur.defauts(classeur)
    if manques:
        raise C.ClasseurRefuse("classeur refusé : " + " ; ".join(manques[:3]))
    cle = coeur.cle_du(classeur)
    if await de_cle(depot, classeur.emetteur, cle) is not None:
        raise C.ClasseurRefuse(f"le classeur de clé {cle[:12]}… est déjà rangé pour « {classeur.emetteur} » : "
                               "un classeur identique ne se range pas deux fois")
    ligne = {"emetteur": classeur.emetteur, "cle": cle, "le": le, "carte": classeur.carte, "comptes": classeur.comptes,
             "version_contrat": classeur.version_contrat, "version_referentiel": classeur.version_referentiel,
             "specialite": classeur.specialite, "corrections": int(corrections),
             "carte_vue": {"rang": int(carte_rang), "empreinte": carte_empreinte},
             "classeur": S.vers_dict(classeur)}
    rang = await depot.ranger_classeur(ligne)
    return C.ClasseurRange(rang=rang, emetteur=classeur.emetteur, cle=cle, le=le, carte_rang=int(carte_rang),
                           carte_empreinte=carte_empreinte, corrections=int(corrections), classeur=classeur)


async def rangees(depot: Any, emetteur: str) -> list[C.ClasseurRange]:
    """Tous les classeurs rangés de l'émetteur, dans l'ordre où ils ont été établis (le rang)."""
    rendues = []
    for h in await depot.classeurs(emetteur):
        ligne = await depot.classeur(emetteur, h["rang"])
        if ligne is not None:
            rendues.append(_rangee(h["rang"], ligne))
    return rendues


async def de_cle(depot: Any, emetteur: str, cle: str) -> C.ClasseurRange | None:
    for h in await depot.classeurs(emetteur):
        if h["cle"] == cle:
            ligne = await depot.classeur(emetteur, h["rang"])
            return None if ligne is None else _rangee(h["rang"], ligne)
    return None


async def derniere(depot: Any, emetteur: str) -> C.ClasseurRange | None:
    entetes = await depot.classeurs(emetteur)
    if not entetes:
        return None
    ligne = await depot.classeur(emetteur, entetes[-1]["rang"])
    return None if ligne is None else _rangee(entetes[-1]["rang"], ligne)
