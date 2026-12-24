"""Contrat du module « Jugements » (M9) : LES CHIFFRES DE L'ENQUÊTE ÉPROUVÉS ENSEMBLE.

*Ce que ferait un vrai fonds* : l'analyste a chiffré ligne par ligne ; le directeur de la recherche ne rechiffre pas. Il demande ce
qui relie ces chiffres. Lot 1, l'ARGENT : les flux prévus financent-ils le plan, au central et si les ventes déçoivent ? La
dilution retenue est-elle celle que ce plan demande ?

Ce module n'estime rien une seconde fois et n'écrit rien : il rend des `Jugement`, chacun nommant une case du classeur, ce que M8 y a
mis et ce que le plan implique. L'appliquer est une correction de M8, avec son aperçu, et votre accord.
Pur : aucune base, aucun réseau, aucun modèle. Spécification : `roadmap/V3/M9-jugements.md`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

VERSION_CONTRAT = "1.0.0"
NOM_DU_MODULE = "jugements"

Trio = tuple[float, float, float]
CENTRAL, BAS = "central", "bas"
OBJECTION, CONSTAT = "objection", "constat"      # une objection propose de remplacer une case ; un constat la commente


@dataclass(frozen=True)
class Annee:
    """Une année du plan, telle que l'enquête la rend. `ventes` : bas, central, haut. `couts` : poste → (« part » des ventes ou
    « montant », trio) ; `part_a_courir` : la fraction de l'année après le dernier bilan (1 : l'année entière)."""
    id: str
    fin: str
    ventes: Trio
    couts: Mapping[str, tuple[str, Trio]]
    dilution: Trio | None = None
    part_a_courir: float = 1.0


@dataclass(frozen=True)
class Plan:
    """Ce que M8 et le classeur disent de la société. `fonds_de_roulement` : son dernier niveau publié ; `hors_du_plan` : des ventes
    que ces totaux ne comptent pas (produits à venir), nommées."""
    monnaie: str
    annees: tuple[Annee, ...]
    tresorerie: float | None
    tresorerie_le: str = ""
    fonds_de_roulement: float | None = None
    actions: float | None = None
    hors_du_plan: tuple[str, ...] = ()


@dataclass(frozen=True)
class Cours:
    """Le dernier cours connu et sa date, dans la monnaie des comptes."""
    valeur: float
    le: str


@dataclass(frozen=True)
class Chemin:
    """L'argent année par année dans un scénario : flux, trésorerie en fin d'année, et ce qu'il faudrait lever, réserve comprise."""
    scenario: str
    flux: tuple[float, ...]
    tresorerie: tuple[float, ...]
    besoin: float
    annee_du_besoin: str = ""


@dataclass(frozen=True)
class Jugement:
    """Un jugement nomme une case (ligne, variable, années) ; `vu` : ce que M8 y a mis ; `propose` : ce que le plan implique (None : un
    constat) ; `mecanisme` : une phrase ; `changerait` : ce qui ferait changer d'avis."""
    question: str
    nature: str
    ligne: tuple[str, str]
    variable: str
    annees: tuple[str, ...]
    sens: str
    mecanisme: str
    vu: Mapping[str, Trio] = field(default_factory=dict)
    propose: Mapping[str, Trio] | None = None
    condition: str = ""
    changerait: str = ""


@dataclass(frozen=True)
class Argent:
    chemins: tuple[Chemin, ...]
    jugements: tuple[Jugement, ...]
    manques: tuple[str, ...]                 # ce qui empêche de conclure, nommé
    version_contrat: str = VERSION_CONTRAT


@lru_cache(maxsize=1)
def _texte_du_referentiel() -> str:
    return (Path(__file__).parent / "referentiel.json").read_text(encoding="utf-8")


def referentiel() -> dict[str, Any]:
    return json.loads(_texte_du_referentiel())


def argent(plan: Plan, cours: Cours | None = None) -> Argent:
    """Les flux du plan, au central et si les ventes sont au bas ; ce qu'il faudrait lever ; la dilution que cela demande. Sans
    trésorerie, sans coûts ou sans cours, ce qui ne peut pas se dire est nommé."""
    from . import argent as A
    return A.argent(plan, cours)


def plan_depuis(brut: Mapping[str, Any]) -> Plan:
    """Le plan rendu par M8 (`recherche.contrat.plan_chiffre`), en objet de ce module."""
    return Plan(brut["monnaie"], tuple(Annee(a["id"], a["fin"], tuple(a["ventes"]), {k: (u, tuple(t)) for k, (u, t) in a["couts"].items()},
                                             tuple(a["dilution"]) if a["dilution"] else None, float(a["part_a_courir"])) for a in brut["annees"]),
                brut["tresorerie"], brut["tresorerie_le"], brut["fonds_de_roulement"], brut["actions"], tuple(brut["hors_du_plan"]))


__all__: Sequence[str] = ("VERSION_CONTRAT", "NOM_DU_MODULE", "Annee", "Plan", "Cours", "Chemin", "Jugement", "Argent", "argent", "plan_depuis", "referentiel")
