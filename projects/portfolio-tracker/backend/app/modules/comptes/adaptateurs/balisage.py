"""Adaptateur du format de balisage des comptes (M4, lot 3) : les données détaillées d'un rapport,
rangées par la collecte, lues pour le relevé de la ventilation repris de l'ancien système. Pur.

Le format (le standard de balisage des comptes : instance, libellés, hiérarchie des membres) vit ici,
dans l'adaptateur, comme le veut la charte des modules [C7] ; les lecteurs sont ceux de l'ancien
système (`app.knowledge.ventilation_xbrl`, au registre `reprises`), purs et éprouvés sur les mêmes
fichiers. L'instance est reconnue par `rapport_detaille.separer`, détenteur unique de cette
reconnaissance (les titres de participation lisent la même).
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

from app.knowledge import ventilation as VT
from app.knowledge import ventilation_xbrl as VX

from ..rapport_detaille import RapportIllisible, separer
from . import notes


def depots(rapports: Sequence[Mapping[str, Any]], regles_des_notes: Mapping[str, Any] | None = None) -> tuple[list[VT.Depot], dict[str, str], list[str]]:
    """Chaque rapport → un dépôt du relevé repris : les faits de l'instance, les libellés et la hiérarchie
    des membres lus dans TOUS ses autres fichiers (fichier dédié ou schéma qui les embarque). Un membre
    déclaré sous deux parents par deux fichiers est un conflit, dit. Rend aussi dépôt → document de la
    collecte, et les rapports illisibles. Un rapport annuel européen (`annuel_balise`) n'a pas ces fichiers :
    ses tableaux de notes en tiennent lieu (`notes.py`)."""
    lus: list[VT.Depot] = []
    document_de: dict[str, str] = {}
    illisibles: list[str] = []
    for x in rapports:
        nom = x.get("depot") or x["document"]
        if x.get("annuel_balise") is not None:      # rapport européen : la ventilation est dans les notes
            depot, refus = notes.lire(x["annuel_balise"], regles_des_notes or {}, depot=nom,
                                      publie_le=x.get("publie_le") or "")
            illisibles += refus
            if depot is not None:
                lus.append(depot)
                document_de[nom] = x["document"]
            continue
        try:
            _, instance, autres = separer(x["fichiers"])
        except RapportIllisible as exc:
            illisibles.append(f"rapport {nom} illisible : {exc}")
            continue
        etiquettes: dict[str, str] = {}
        hierarchie: dict[str, str] = {}
        conflits: list[str] = []
        for f in sorted(autres):
            for membre, libelle in VX.lire_etiquettes(autres[f]).items():
                etiquettes.setdefault(membre, libelle)
            parents, dits = VX.lire_hierarchie(autres[f])
            conflits += dits
            for enfant, parent in parents.items():
                if enfant in hierarchie and hierarchie[enfant] != parent:
                    conflits.append(f"« {enfant} » a deux parents : « {hierarchie[enfant]} » (retenu) et "
                                    f"« {parent} » ({f})")
                    continue
                hierarchie.setdefault(enfant, parent)
        lus.append(VT.Depot(nom, x.get("formulaire") or "", x.get("publie_le") or "",
                               tuple(VX.lire_instance(instance)), etiquettes, hierarchie, tuple(conflits)))
        document_de[nom] = x["document"]
    return lus, document_de, illisibles
