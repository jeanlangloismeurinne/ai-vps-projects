"""Contrat du module « Comptes et segments » (M4).

Ce que ferait un vrai fonds : avant tout jugement, quelqu'un remet les comptes au gabarit maison — cinq
exercices et les douze derniers mois, résultat, bilan, flux, chaque case avec son origine et le bouclage
des totaux — puis lit les ratios maison, toujours calculés de la même façon. Une banque ne passe pas au
gabarit d'un industriel : elle a sa grille, ou elle n'est pas traitée. Personne ne juge ici.

L'objet de sortie est `Comptes` (VERSION_CONTRAT) : la famille de comptes déterminée par le système (et
son motif), les cases reconstituées avec leur état et leur origine, les bouclages, les reclassements
appliqués, et ce qui manque, nommé, avec le genre de document qui le comblerait. Les ratios maison ne
sont PAS dans l'objet : `ratios(comptes)` les recalcule à chaque lecture (#53), leur version entre dans
`empreinte`.

Lot 1 (2026-11-28, hors ligne) : comptes, famille, ratios, manques. Lot 2 (2.1.0, ajout seul) : la règle
générale des titres de participation, lue dans les données détaillées des rapports (`participations`). La
ventilation, le périmètre et les demandes au fil du dossier viennent aux lots suivants
(`roadmap/V3/M4-comptes-segments.md`). Rien ici ne connaît une société, un pays, un formulaire ni un
concept comptable : ce sont des données (`referentiel.json`, `gabarit_*.yaml`).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

VERSION_CONTRAT = "2.1.0"
NOM_DU_MODULE = "comptes"

_REFERENTIEL = Path(__file__).resolve().parent / "referentiel.json"

# L'auteur d'une famille déterminée par le système (une correction porte le nom de son auteur).
AUTEUR_SYSTEME = "systeme"

# Ce que le module rend pour un émetteur (`Comptes.etat`).
RECONSTITUES = "reconstitues"                 # au moins une période reconstituée
FAMILLE_SANS_GABARIT = "famille_sans_gabarit"  # une banque : aucune case, jamais des comptes industriels
SANS_DONNEES = "sans_donnees"                  # aucune période lisible dans les données structurées


class ReferentielInvalide(Exception):
    """Le référentiel du module est incohérent (exception sans motif ni pièce, famille inconnue, ligne
    hors du gabarit). Lève à la lecture : des comptes à demi corrects auraient l'air justes."""


@dataclass(frozen=True)
class Famille:
    """La famille de comptes de l'émetteur : la grille qui lit ses comptes. `auteur` : le système, ou
    l'auteur d'une correction (qui l'emporte). `indices` : chaque indice mesuré (famille, valeur, seuil),
    `None` quand il n'a pas pu être lu."""
    id: str
    libelle: str
    a_un_gabarit: bool
    auteur: str
    motif: str
    indices: tuple[tuple[str, float | None, float], ...] = ()
    recoupement: str = ""


@dataclass(frozen=True)
class Periode:
    id: str
    nature: str      # exercice | douze_mois | dernier_bilan | ouverture
    cadrage: str     # flux | instant
    fin: str
    libelle: str


@dataclass(frozen=True)
class Case:
    """Une case des comptes : une ligne du gabarit à une période. `etat` : depose, par_difference,
    par_somme, calcule, compte_zero, non_depose (vocabulaire de la reconstitution reprise). `origines` : chaque lecture déposée qui la compose —
    le document de la collecte, le concept, la période, le dépôt."""
    ligne: str
    periode: str
    etat: str
    valeur: float | None
    origines: tuple[Mapping[str, Any], ...] = ()
    equation: str = ""


@dataclass(frozen=True)
class Bouclage:
    equation: str
    periode: str
    statut: str      # ok | ecart
    ecart: float


@dataclass(frozen=True)
class Classement:
    """Un reclassement appliqué : la ligne qu'il alimente, les concepts, d'où il vient (`exception` du
    référentiel, ou `regle_generale`), son motif et sa pièce."""
    ligne: str
    concepts: tuple[str, ...]
    origine: str
    motif: str
    piece: str


@dataclass(frozen=True)
class Participation:
    """Un relevé de titres de participation à un instant de bilan (règle générale, lot 2) : la ligne du
    bilan de la société qui les contient (`""` : emplacement non lu), le montant, la décision
    (`deja_hors`, `separe`, `range_ailleurs`, `non_localise`, `non_rapproche`, `refuse`), la ligne du gabarit qui les
    reçoit quand ils sont séparés, le motif, et les faits lus avec le document et le dépôt du rapport."""
    instant: str
    ligne_du_bilan: str
    montant: float
    decision: str
    vers: str
    motif: str
    faits: tuple[Mapping[str, Any], ...]
    document: str
    depot: str


@dataclass(frozen=True)
class Manque:
    """Ce qui manque, nommé : l'objet (vocabulaire du référentiel), le détail, et le genre de document
    de la collecte qui le comblerait (`""` : aucune collecte ne le comble dans cette version)."""
    objet: str
    libelle: str
    detail: str
    genre: str = ""


@dataclass(frozen=True)
class Comptes:
    emetteur: str
    etat: str
    famille: Famille
    document: str                     # l'empreinte du document de la collecte lu (données structurées)
    periodes: tuple[Periode, ...] = ()
    cases: tuple[Case, ...] = ()
    bouclages: tuple[Bouclage, ...] = ()
    classements: tuple[Classement, ...] = ()
    manques: tuple[Manque, ...] = ()
    participations: tuple[Participation, ...] = ()
    version_gabarit: str = ""
    version_referentiel: str = ""
    version_contrat: str = VERSION_CONTRAT

    def case(self, ligne: str, periode: str) -> Case | None:
        for c in self.cases:
            if c.ligne == ligne and c.periode == periode:
                return c
        return None


def besoins_initiaux() -> list[dict[str, Any]]:
    """Ce que le module demande pour ouvrir un dossier : une liste de genres de document (vocabulaire
    de la collecte), avec `depuis` pour un genre qui s'étend dans le temps. Une copie, jamais le
    référentiel lui-même."""
    with _REFERENTIEL.open(encoding="utf-8") as f:
        return [dict(b) for b in json.load(f)["besoins_initiaux"]]


def etablir_comptes(faits: Mapping[str, Any], *, emetteur: str, document: str,
                    code_activite: int | None = None,
                    correction: Mapping[str, str] | None = None,
                    rapports: Sequence[Mapping[str, Any]] = ()) -> Comptes:
    """Les comptes d'un émetteur, depuis ses données comptables structurées déjà lues (concept → points
    déposés). Pur : ni base, ni réseau, ni modèle. `code_activite` : le code d'activité du registre, en
    recoupement de la famille. `correction` : {famille, auteur, motif} — votre correction de la famille,
    qui l'emporte. `rapports` : les données détaillées des rapports rangées par la collecte, chacun
    {document, depot, publie_le, fichiers : {nom : octets}} — la règle des titres de participation les
    lit ; sans eux, rien n'est séparé et le manque est nommé."""
    from . import coeur
    return coeur.etablir(faits, emetteur=emetteur, document=document, code_activite=code_activite,
                         correction=correction, rapports=rapports)


def ratios(comptes: Comptes) -> dict[str, Any]:
    """Les ratios maison, RECALCULÉS à chaque lecture depuis les cases (jamais rangés) : une ligne par
    exercice et les ratios de synthèse, chacun établi ou absent avec son motif, et la version de leurs
    conventions."""
    from . import coeur
    return coeur.ratios(comptes)


def empreinte(comptes: Comptes) -> tuple:
    """Ce qui fait que des comptes sont les MÊMES que d'autres : versions (gabarit, référentiel, ratios,
    contrat), famille, document lu, cases, reclassements. Changer une convention change l'empreinte."""
    from . import coeur
    return coeur.empreinte(comptes)
