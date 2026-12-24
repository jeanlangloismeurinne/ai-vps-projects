"""Contrat du module « Comparables » : À QUI CETTE SOCIÉTÉ SE COMPARE-T-ELLE ?

*Ce que ferait un vrai fonds* : l'analyste tient une liste de comparables par société, une fois pour toutes, et chaque question y prend ceux qui lui parlent. Les rivaux disent où se
situe le métier et de combien ses ventes chutent ; ils ne disent pas à quelle vitesse une marge exceptionnelle s'use, faute d'en avoir jamais eu une : là, l'échantillon large sert encore.

Le modèle relève les noms que la société ÉCRIT (rivaux du rapport annuel, groupe auquel elle compare son action ou ses salaires), phrase à l'appui ; le code rattache chaque nom à un
déposant et compte ; vous retirez, ajoutez, et signez votre relecture. Demandé par l'utilisateur le 2026-12-24 ; méthode arbitrée le même jour (`roadmap/V3/M9-jugements.md` § 8).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Protocol, Sequence

VERSION_CONTRAT = "1.1.0"   # 1.1.0 : la marge avant recherche (M10)
NOM_DU_MODULE = "comparables"
RIVAL, PANEL, REMUNERATION, AJOUTE = "rival", "panel", "remuneration", "ajoute"
ROLES = {RIVAL: "rival nommé par la société", PANEL: "groupe auquel elle compare son action", REMUNERATION: "groupe de rémunération des dirigeants", AJOUTE: "ajouté par vous"}


class ListeRefusee(ValueError):
    """Une demande impossible, avec sa raison en clair."""


@dataclass(frozen=True)
class Metier:
    """La marge du métier : la médiane des sociétés suivies, chacune par la médiane de ses années. `complete` : le code d'industrie a complété les noms de la liste."""
    marge: float
    societes: int
    nommees: int
    complete: bool
    industrie: str
    meilleure: tuple[str, int, float]        # la meilleure année d'une société de la liste (nom, année, marge)


@dataclass(frozen=True)
class Usure:
    """Ce qu'une société de recherche garde, dix ans après, de son écart à la normale ; et la dispersion autour, sur celles parties de haut."""
    garde: float
    societes: int
    annees: int
    dispersion: tuple[float, float]          # quart le moins bon, quart le meilleur, en points de marge
    parties_de_haut: int
    depart_haut: float


@dataclass(frozen=True)
class Chute:
    """La chute des ventes du quart le plus touché du métier : ventes ÷ ventes d'avant, année par année."""
    trajectoire: tuple[float, ...]
    appuis: tuple[int, ...]                  # combien de sociétés portent chaque point
    cas: tuple[tuple[str, int, float], ...]  # (société, année du sommet, recul) des chutes retenues, la pire d'abord
    societes: int                            # suivies
    tombees: int                             # ont connu une chute
    industrie: str


class Depot(Protocol):
    async def ajouter(self, ligne: Mapping[str, Any]) -> None: ...

    async def lignes(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...


class DepotMemoire:
    def __init__(self) -> None:
        self._l: list[dict[str, Any]] = []

    async def ajouter(self, ligne: Mapping[str, Any]) -> None:
        self._l.append(json.loads(json.dumps(ligne)))

    async def lignes(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [l for l in self._l if l["emetteur"] == emetteur]


class DepotBase:
    """Table `comparables_listes` (migration 084), ajout seul."""

    def __init__(self, connexion: Any) -> None:
        self._c = connexion

    async def ajouter(self, ligne: Mapping[str, Any]) -> None:
        await self._c.execute("INSERT INTO comparables_listes (emetteur, contenu) VALUES ($1, $2::text::jsonb)", ligne["emetteur"], json.dumps(ligne, ensure_ascii=False))

    async def lignes(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [json.loads(l["contenu"]) for l in await self._c.fetch("SELECT contenu::text AS contenu FROM comparables_listes WHERE emetteur = $1 ORDER BY rang", emetteur)]


def depot_base(connexion: Any) -> Depot:
    return DepotBase(connexion)


@lru_cache(maxsize=1)
def _texte() -> str:
    return (Path(__file__).parent / "referentiel.json").read_text(encoding="utf-8")


def referentiel() -> dict[str, Any]:
    return json.loads(_texte())


async def relever(depot: Depot, emetteur: str, *, connaissance: Any, fiche: Any, modele: Any, le: str) -> None:
    """Votre demande : une lecture des derniers comptes annuels et du document de convocation (≈ 0,005 $), rangée avec ce qu'elle a coûté."""
    from . import liste
    await liste.relever(depot, emetteur, connaissance=connaissance, fiche=fiche, modele=modele, le=le)


async def relire(depot: Depot, emetteur: str, *, retirer: Sequence[Mapping[str, str]], ajouter: Sequence[Mapping[str, str]], auteur: str, le: str) -> None:
    """Votre relecture : les sociétés retirées et ajoutées, chacune avec son motif. Elle remplace la précédente et tient après un nouveau relevé."""
    from . import liste
    await liste.relire(depot, emetteur, retirer=retirer, ajouter=ajouter, auteur=auteur, le=le)


async def lire(depot: Depot, emetteur: str, fiche: Any) -> dict[str, Any]:
    """La liste d'aujourd'hui : chaque société, son rôle, sa phrase, son rattachement et son sort ; et si vous l'avez relue. `le` vide : jamais relevée."""
    from . import liste
    return liste.etat(await depot.lignes(emetteur), fiche)


def metier(etat: Mapping[str, Any]) -> Metier | None:
    from . import mesures
    return mesures.metier(etat)


def avant_recherche(etat: Mapping[str, Any]) -> tuple[float, float, float] | None:
    """La marge d'exploitation AVANT recherche des mêmes sociétés : la médiane, le quart le meilleur, et autant au-dessus. Ce que laisse un produit réussi une fois ses ventes et sa structure payées :
    le quart le meilleur, parce qu'on ne pose la question que d'un produit supposé réussi."""
    from . import mesures
    return mesures.avant_recherche(etat)


def usure() -> Usure | None:
    from . import mesures
    return mesures.usure()


def chute(etat: Mapping[str, Any]) -> Chute | None:
    from . import mesures
    return mesures.chute(etat)


def croissances(ventes: float, annees: int, multiple: float) -> tuple[int, int, tuple[str, int, float]] | None:
    """(sociétés parties d'aussi haut, celles qui ont fait au moins `multiple` en `annees`, la meilleure). À cette taille, il n'y a pas de rivaux : c'est l'échelle qui freine."""
    from . import mesures
    return mesures.croissances(ventes, annees, multiple)


__all__: Sequence[str] = ("VERSION_CONTRAT", "NOM_DU_MODULE", "RIVAL", "PANEL", "REMUNERATION", "AJOUTE", "ROLES", "ListeRefusee", "Metier", "Usure", "Chute", "Depot", "DepotMemoire", "DepotBase",
                          "depot_base", "referentiel", "relever", "relire", "lire", "metier", "avant_recherche", "usure", "chute", "croissances")
