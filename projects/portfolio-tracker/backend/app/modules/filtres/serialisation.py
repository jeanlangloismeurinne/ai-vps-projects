"""Les filtres et les lectures en JSON et retour (lot 3) — pour les ranger tels qu'établis et les relire à
l'identique (`depuis_dict(type, vers_dict(x)) == x`, éprouvé sur les fixtures réelles).

*Ce que ferait un vrai fonds* : la fiche de tri remise au gérant est classée telle quelle ; la relire, c'est
relire CETTE fiche, pas en refaire une.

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

from . import contrat as F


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


def _relire(type_: Any, valeur: Any) -> Any:
    if valeur is None:
        return None
    origine = typing.get_origin(type_)
    if origine in (typing.Union, types.UnionType):
        candidats = [t for t in typing.get_args(type_) if t is not type(None)]
        return _relire(candidats[0], valeur) if len(candidats) == 1 else valeur
    if dataclasses.is_dataclass(type_):
        indices = typing.get_type_hints(type_, vars(F))
        inconnus = set(valeur) - {f.name for f in dataclasses.fields(type_)}
        if inconnus:
            raise ValueError(f"{type_.__name__} : champs inconnus {sorted(inconnus)}")
        return type_(**{f.name: _relire(indices[f.name], valeur[f.name])
                        for f in dataclasses.fields(type_) if f.name in valeur})
    if origine is tuple:
        args = typing.get_args(type_)
        if len(args) == 2 and args[1] is Ellipsis:
            return tuple(_relire(args[0], v) for v in valeur)
        return tuple(_relire(t, v) for t, v in zip(args, valeur, strict=True))
    return valeur          # nombres, textes, et les dicts du JSON (mesures, origines) tels quels


def depuis_dict(type_: Any, valeur: Any) -> Any:
    return _relire(type_, valeur)
