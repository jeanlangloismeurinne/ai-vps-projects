"""L'objet `Comptes` en JSON et retour (lot 5) — pour le ranger tel qu'établi et le relire à l'identique.

*Ce que ferait un vrai fonds* : le dossier de comptes établi est classé tel quel, signé et daté ; le
relire, c'est relire CE dossier, pas en refaire un. La relecture rend donc un objet ÉGAL à celui qui a
été rangé (`depuis_dict(vers_dict(c)) == c`, éprouvé sur les fixtures réelles), et les ratios maison se
recalculent dessus à la lecture, comme sur des comptes fraîchement établis.

La forme suit les types déclarés du contrat (aucune liste de champs ici) : ajouter un champ au contrat
ne touche pas ce fichier. Un nombre non fini (NaN, infini) est REFUSÉ à l'écriture : la base le
refuserait, et des comptes qui en portent un ne sont pas des comptes à classer.
"""
from __future__ import annotations

import dataclasses
import json
import types
import typing
from typing import Any, Mapping

from . import contrat as C


def vers_dict(objet: Any) -> Any:
    """Un objet du contrat (dataclass) en structures JSON : tuples → listes, dataclasses → dicts."""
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


def _relire(type_: Any, valeur: Any) -> Any:
    if valeur is None:
        return None
    origine = typing.get_origin(type_)
    if origine in (typing.Union, types.UnionType):
        candidats = [t for t in typing.get_args(type_) if t is not type(None)]
        return _relire(candidats[0], valeur) if len(candidats) == 1 else valeur
    if dataclasses.is_dataclass(type_):
        indices = typing.get_type_hints(type_, vars(C))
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
    return valeur          # nombres, textes, et les dicts du JSON (origines, faits) tels quels


def depuis_dict(d: Mapping[str, Any]) -> C.Comptes:
    """Les comptes relus depuis leur forme JSON (celle de `vers_dict`)."""
    return _relire(C.Comptes, d)


def demandes_depuis(liste: Any) -> tuple[C.DemandeAuFil, ...]:
    return tuple(_relire(C.DemandeAuFil, d) for d in liste or ())
