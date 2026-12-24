"""Contrat du module « Carnet de faits » : CE QU'ON SAIT D'UNE SOCIÉTÉ, CHIFFRE PAR CHIFFRE, AVEC SA PREUVE.

*Ce que ferait un vrai fonds* : l'analyste ne jette pas ses notes. Un chiffre relevé en travaillant sur une ligne reste au
carnet et sert aux autres ; il garde son périmètre exact, sa période, sa source et la phrase qui le porte. Une note
fausse se raye avec un motif, elle ne s'efface pas. Une recherche déjà payée ne se refait pas la semaine suivante.

- **Rangé par société, lu par ligne** (arbitrage du 2026-12-23) : `noter` range un fait étiqueté des lignes qu'il éclaire
  (aucune : toute la société) et de sa portée (la société, ou le monde : une population, le budget de ses clients) ;
  `lire` rend ceux d'une ligne, les plus récents d'abord, avec leurs confirmations ; périmés et rayés à part ; et les
  contradictions entre faits en vigueur, que personne n'a à chercher.
- **Le code établit la valeur** (`etablir`) : le chiffre est écrit dans la phrase, la phrase est dans le passage du
  document, l'échelle et l'unité de durée s'y lisent, une part est entre 0 et 1 ; un montant sur une période devient un
  rythme annuel, la valeur publiée restant à côté. Un fait refusé l'est par son motif.
- **Ajout seul** : un fait noté deux fois l'est une fois ; rayer est une note de plus.

Module pur hors de son dépôt : aucun réseau, aucun modèle ; il ne lit aucun autre module.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Protocol, Sequence

VERSION_CONTRAT = "1.4.0"   # 1.4.0 (2026-12-24) : la monnaie des comptes et les cours de change (`Cours`) ; 1.1.0 (2026-12-23) : la base d'une ligne ; 1.2.0 : les contradictions rendues par la lecture ;
# 1.3.0 : une recherche payée se reconnaît à son besoin, pas seulement à ses mots
NOM_DU_MODULE = "carnet"

FAIT, RECHERCHE, RATURE, BASE = "fait", "recherche", "rature", "base"
GENRES = (FAIT, RECHERCHE, RATURE, BASE)
SOCIETE, MONDE = "societe", "monde"
PORTEES = (SOCIETE, MONDE)
REALISE, PREVU = "realise", "prevu"
STATUTS = (REALISE, PREVU)
CHIFFRE, ECHELLE, DUREE = "chiffre", "echelle", "duree"
GENRES_DE_CONTRADICTION = (CHIFFRE, ECHELLE, DUREE)


class FaitRefuse(ValueError):
    """Le fait n'entre pas au carnet ; le message dit pourquoi (#63)."""


@dataclass(frozen=True)
class Preuve:
    """D'où vient le chiffre : le document (empreinte, adresse, date), qui en répond, la phrase et le passage autour."""
    document: str
    adresse: str
    publie_le: str
    rang: str
    publieur: str
    phrase: str
    passage: str


@dataclass(frozen=True)
class Cours:
    """Les cours de change qu'un carnet emploie : pour chaque (monnaie, mois « AAAA-MM »), ce que vaut UNE unité de cette monnaie
    dans la monnaie des comptes, en moyenne du mois ; et qui les publie. Construits par l'appelant depuis une pièce collectée."""
    monnaie: str
    valeurs: Mapping[tuple[str, str], float]
    source: str = ""


@dataclass(frozen=True)
class Fait:
    """Un chiffre publié. `bas`, `central`, `haut` : ramenés à l'année par le code ; `publie` : tel que publié. `debut`,
    `fin` : la période qu'il décrit (vides : une date ou une grandeur sans période). `prevoit_ses_ventes` : une prévision
    des ventes de la société elle-même — elle recoupe une estimation, elle n'y entre pas."""
    emetteur: str
    quoi: str
    perimetre: str
    periode: str
    debut: str
    fin: str
    statut: str
    portee: str
    lignes: tuple[tuple[str, str], ...]
    genre_d_unite: str
    dimension: tuple[tuple[str, int], ...]
    bas: float
    central: float
    haut: float
    publie: str
    prevoit_ses_ventes: bool
    preuve: Preuve
    note_le: str
    cle: str
    version_contrat: str = VERSION_CONTRAT


@dataclass(frozen=True)
class FaitLu:
    """Un fait du carnet à la lecture, et les autres sources qui donnent le même chiffre."""
    rang: int
    fait: Fait
    confirmations: tuple[Preuve, ...] = ()


@dataclass(frozen=True)
class Contradiction:
    """Deux faits en vigueur qui ne peuvent pas être lus ensemble sans choisir : `chiffre`, la même grandeur sur la même
    période a deux valeurs ; `echelle`, les mêmes chiffres à mille près ; `duree`, le même montant rapporté à deux durées.
    Un signalement, pas un verdict : les deux faits restent lus ; rayer le faux la fait disparaître."""
    genre: str
    a: int
    b: int
    motif: str


@dataclass(frozen=True)
class CarnetLu:
    emetteur: str
    ligne: tuple[str, str] | None
    faits: tuple[FaitLu, ...]
    perimes: tuple[FaitLu, ...]
    rayes: tuple[tuple[FaitLu, str], ...]
    version_referentiel: str = ""
    contradictions: tuple[Contradiction, ...] = ()


@dataclass(frozen=True)
class Base:
    """Ce que la ligne a vendu sur la dernière période publiée, au rythme annuel, encadré par des faits du carnet : `contient`,
    ceux dont la somme contient toute la ligne ; `retranche`, ceux dont il faut ôter la part étrangère — (clé, tout) : `tout`
    vrai, le montant est étranger en entier ; faux, il l'est au plus (la base est alors une fourchette)."""
    emetteur: str
    ligne: tuple[str, str]
    contient: tuple[str, ...]
    retranche: tuple[tuple[str, bool], ...]
    bas: float
    central: float
    haut: float
    debut: str
    fin: str
    motif: str
    auteur: str
    le: str


class Depot(Protocol):
    """Le rangement du carnet (table `carnet_notes`, migration 076) : ajout seul ; une clé déjà rangée pour cette société
    et ce genre n'est pas rangée deux fois (rend None)."""

    async def ranger(self, note: Mapping[str, Any]) -> int | None: ...

    async def notes(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...


class DepotMemoire:
    def __init__(self) -> None:
        self._l: list[dict[str, Any]] = []

    async def ranger(self, note: Mapping[str, Any]) -> int | None:
        import json
        n = json.loads(json.dumps(dict(note), allow_nan=False))
        if any((x["emetteur"], x["genre"], x["cle"]) == (n["emetteur"], n["genre"], n["cle"]) for x in self._l):
            return None
        self._l.append({"rang": len(self._l) + 1, **n})
        return len(self._l)

    async def notes(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [dict(x) for x in self._l if x["emetteur"] == emetteur]


def depot_base(connexion: Any) -> Depot:
    from .depot_base import DepotBase
    return DepotBase(connexion)


def referentiel() -> dict[str, Any]:
    from . import coeur
    return coeur.referentiel()


def etablir(releve: Mapping[str, Any], *, emetteur: str, preuve: Preuve, lignes_connues: Sequence[tuple[str, str]],
            le: str, monnaie: str = "USD", cours: Cours | None = None) -> Fait:
    """`monnaie` : celle des comptes de la société. Hors du dollar, le relevé dit la monnaie de chaque montant ; un montant écrit
    dans une autre est converti par le code au cours moyen de sa période (`cours`), le chiffre publié et le cours restant écrits.

    Un relevé (quoi, perimetre, periode, debut, fin, statut, portee, lignes, unite, nature, jours_couverts, echelle,
    ecrit ou ecrit_bas et ecrit_haut, prevoit_ses_ventes) et sa preuve → le `Fait`, ou `FaitRefuse`."""
    from . import coeur
    return coeur.etablir(releve, emetteur=emetteur, preuve=preuve, lignes_connues=lignes_connues, le=le, monnaie=monnaie, cours=cours)


def signe(monnaie: str) -> str:
    """Le signe d'une monnaie (« $ », « € », ou son code) ; vide ou inconnue : le dollar, ou le code lui-même."""
    if not monnaie:
        return "$"
    return str((referentiel()["monnaies"].get(monnaie) or {"signe": monnaie})["signe"])


def mot(monnaie: str) -> str:
    return str((referentiel()["monnaies"].get(monnaie or "USD") or {"mot": monnaie})["mot"])


async def noter(depot: Depot, fait: Fait) -> int | None:
    """Range le fait ; None s'il y est déjà (même phrase, même chiffre)."""
    from . import coeur
    return await coeur.noter(depot, fait)


async def rayer(depot: Depot, emetteur: str, *, rang: int, motif: str, auteur: str, le: str) -> int | None:
    """Raye un fait (motif exigé) : il reste au carnet, hors des lectures."""
    from . import coeur
    return await coeur.rayer(depot, emetteur, rang=rang, motif=motif, auteur=auteur, le=le)


async def lire(depot: Depot, emetteur: str, *, le: str, ligne: tuple[str, str] | None = None) -> CarnetLu:
    """Le carnet d'une société ; `ligne` : seulement ce qui éclaire cette ligne (ses faits, ceux de toute la société, ceux
    du monde sans ligne)."""
    from . import coeur
    return await coeur.lire(depot, emetteur, le=le, ligne=ligne)


async def noter_recherche(depot: Depot, emetteur: str, *, mots: str, cherchait: str, documents: int, faits: int, le: str,
                          besoin: str = "", ligne: tuple[str, str] | None = None) -> int | None:
    """Garde trace d'une recherche payée et de ce qu'elle a rendu. `besoin` : ce qu'il fallait savoir, nommé de façon stable
    (la case d'un calcul), pour cette `ligne`."""
    from . import coeur
    return await coeur.noter_recherche(depot, emetteur, mots=mots, cherchait=cherchait, documents=documents, faits=faits,
                                       le=le, besoin=besoin, ligne=ligne)


async def deja_cherche(depot: Depot, emetteur: str, mots: str = "", *, le: str, besoin: str = "", ligne: tuple[str, str] | None = None
                       ) -> Mapping[str, Any] | None:
    """La dernière recherche encore valable des mêmes mots, ou du même besoin pour la même ligne ; None sinon."""
    from . import coeur
    return await coeur.deja_cherche(depot, emetteur, mots, le=le, besoin=besoin, ligne=ligne)


def etablir_base(carnet: CarnetLu, *, ligne: tuple[str, str], contient: Sequence[str], retranche: Sequence[tuple[str, bool]],
                 motif: str, auteur: str, le: str) -> Base:
    """La base d'une ligne depuis des faits du carnet (désignés par leur clé), ou `FaitRefuse` : des ventes réalisées, en rythme
    annuel, d'une même période, et la plus récente que ces faits décrivent."""
    from . import coeur
    return coeur.etablir_base(carnet, ligne=ligne, contient=contient, retranche=retranche, motif=motif, auteur=auteur, le=le)


async def noter_base(depot: Depot, base: Base) -> int | None:
    from . import coeur
    return await coeur.noter_base(depot, base)


async def base_de(depot: Depot, emetteur: str, ligne: tuple[str, str]) -> Base | None:
    """La base en vigueur d'une ligne : celle de la période la plus récente, la dernière notée ; None si aucune, ou si un de ses
    faits a été rayé depuis."""
    from . import coeur
    return await coeur.base_de(depot, emetteur, ligne)
