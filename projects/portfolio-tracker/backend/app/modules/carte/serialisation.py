"""La carte, sa relecture et vos validations en JSON et retour (M6 lot 3) — pour les ranger telles qu'établies et
les relire à l'identique (`depuis_dict(type, vers_dict(x)) == x`, éprouvé par `check_carte_dossier`). Même forme
que `filtres/serialisation.py` (les deux modules ne s'importent pas : la charte l'interdit).

*Ce que ferait un vrai fonds* : la carte remise au directeur de la recherche est classée telle quelle ; la relire,
c'est relire CETTE carte, pas en refaire une.

La forme suit les types déclarés du contrat (aucune liste de champs ici). Un nombre non fini est REFUSÉ à
l'écriture : la base le refuserait.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import types
import typing
from typing import Any, Mapping

from . import contrat as C


def vers_dict(objet: Any) -> Any:
    if dataclasses.is_dataclass(objet) and not isinstance(objet, type):
        return {f.name: vers_dict(getattr(objet, f.name)) for f in dataclasses.fields(objet)}
    if isinstance(objet, Mapping):
        return {str(k): vers_dict(v) for k, v in objet.items()}
    if isinstance(objet, (list, tuple)):
        return [vers_dict(v) for v in objet]
    return objet


def en_texte(objet: Any) -> str:
    """Le JSON canonique (clés triées) : deux objets égaux donnent le même texte, donc la même empreinte."""
    return json.dumps(vers_dict(objet), ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(",", ":"))


def empreinte(objet: Any) -> str:
    return hashlib.sha256(en_texte(objet).encode("utf-8")).hexdigest()


def _relire(type_: Any, valeur: Any, tolerant: bool = False) -> Any:
    if valeur is None:
        return None
    origine = typing.get_origin(type_)
    if origine in (typing.Union, types.UnionType):
        candidats = [t for t in typing.get_args(type_) if t is not type(None)]
        return _relire(candidats[0], valeur, tolerant) if len(candidats) == 1 else valeur
    if dataclasses.is_dataclass(type_):
        indices = typing.get_type_hints(type_, vars(C))
        inconnus = set(valeur) - {f.name for f in dataclasses.fields(type_)}
        if inconnus and not tolerant:
            raise ValueError(f"{type_.__name__} : champs inconnus {sorted(inconnus)}")
        return type_(**{f.name: _relire(indices[f.name], valeur[f.name], tolerant)
                        for f in dataclasses.fields(type_) if f.name in valeur})
    if type_ is tuple:      # un tuple sans type d'éléments (l'empreinte relue par le relecteur) : relu tel quel
        return tuple(valeur)
    if origine is tuple:
        args = typing.get_args(type_)
        if len(args) == 2 and args[1] is Ellipsis:
            return tuple(_relire(args[0], v, tolerant) for v in valeur)
        return tuple(_relire(t, v, tolerant) for t, v in zip(args, valeur, strict=True))
    return valeur          # nombres, textes, et les dicts du JSON (mesures, origines) tels quels


def depuis_dict(type_: Any, valeur: Any, *, tolerant: bool = False) -> Any:
    """`tolerant` : une pièce rangée sous un contrat d'une version majeure antérieure (une carte 1.x relue en 2.0.0) —
    ses champs disparus sont laissés, ses champs nouveaux prennent leur valeur par défaut. Jamais pour une pièce de
    la version en cours : un champ inconnu y reste une erreur."""
    return _relire(type_, valeur, tolerant)


def majeure(version: Any) -> str:
    return str(version or "").split(".")[0]
