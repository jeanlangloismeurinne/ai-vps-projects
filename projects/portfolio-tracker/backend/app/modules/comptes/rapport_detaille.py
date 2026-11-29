"""Lecteur pur des DONNÉES DÉTAILLÉES d'un rapport périodique (M4, lot 2) : les faits avec leurs axes,
et les arbres de calcul de la société. Ni base, ni réseau, ni modèle.

Ce que ferait un vrai fonds : pour savoir OÙ une société range un poste, l'analyste ouvre l'annexe et
suit le renvoi du bilan à la note. Les données structurées agrégées n'ont ni les axes (« emplacement
au bilan ») ni les lignes propres à la société ; les données détaillées du rapport les ont.

Entrée : les fichiers du rapport tels que la collecte (M2) les a rangés, {nom : octets}. L'instance est
le fichier dont la racine est une instance ; les arbres de calcul se lisent dans TOUT fichier qui en
porte (fichier de calcul séparé, ou schéma qui les embarque). Les noms sont gardés en nom local (sans
préfixe) : le référentiel du module parle ce vocabulaire.
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Mapping


@lru_cache(maxsize=1)
def _format() -> dict[str, str]:
    """Le format des données détaillées : une donnée du référentiel du module (section
    `format_des_rapports`), jamais une constante du code (charte, [C7]). Les espaces de noms rendus
    sous la forme `{espace}` des noms d'éléments ; `racine` : l'élément racine d'une instance."""
    with (Path(__file__).resolve().parent / "referentiel.json").open(encoding="utf-8") as f:
        fmt = json.load(f)["format_des_rapports"]
    return {**{k: "{" + v + "}" for k, v in fmt["espaces"].items()}, "racine": fmt["racine_instance"]}


class RapportIllisible(Exception):
    """Aucune instance lisible parmi les fichiers : le rapport n'est pas lu, rien de partiel."""


@dataclass(frozen=True)
class Fait:
    concept: str                         # nom local
    valeur: float
    instant: str                         # date ISO ; "" pour un fait de période
    axes: tuple[tuple[str, str], ...]    # (axe, membre), noms locaux, triés
    precision: float                     # `decimals` (inf : exact) — deux faits identiques : le plus précis


@dataclass
class Rapport:
    document: str                        # l'empreinte du document de la collecte
    depot: str = ""                      # l'identifiant du dépôt au registre
    publie_le: str = ""                  # date ISO de publication : le plus récent rapport fait foi
    faits: list[Fait] = field(default_factory=list)
    # parent → enfants (noms locaux), tous arbres confondus, et le rôle de chaque arc
    arcs: list[tuple[str, str, str]] = field(default_factory=list)

    def instants(self) -> set[str]:
        return {f.instant for f in self.faits if f.instant}

    def enfants(self, parent: str, role: str | None = None) -> list[str]:
        return [e for p, e, r in self.arcs if p == parent and (role is None or r == role)]

    def parents(self, enfant: str) -> set[str]:
        return {p for p, e, _ in self.arcs if e == enfant}

    def roles_de(self, parent: str) -> set[str]:
        return {r for p, _, r in self.arcs if p == parent}

    def valeur(self, concept: str, instant: str, axes: tuple[tuple[str, str], ...] = ()) -> Fait | None:
        """Le fait le plus précis de ce concept, à cet instant, avec EXACTEMENT ces axes."""
        cands = [f for f in self.faits if f.concept == concept and f.instant == instant and f.axes == axes]
        return max(cands, key=lambda f: f.precision) if cands else None

    def avec_axe(self, concept: str, instant: str, axe: str, membre: str) -> list[Fait]:
        return [f for f in self.faits if f.concept == concept and f.instant == instant
                and (axe, membre) in f.axes]


def _local(nom: str) -> str:
    """`us-gaap:Assets` → `Assets` ; `…xsd#us-gaap_Assets` → `Assets` (l'identifiant d'élément du
    schéma est préfixe_nom par convention)."""
    nom = nom.split("#")[-1].strip()
    if ":" in nom:
        return nom.split(":", 1)[1]
    return nom.split("_", 1)[1] if "_" in nom else nom


def _precision(dec: str | None) -> float:
    if dec is None or dec.strip().upper() == "INF":
        return float("inf")
    try:
        return float(dec)
    except ValueError:
        return float("-inf")


def _instance(racine: ET.Element) -> list[Fait]:
    contextes: dict[str, tuple[str, tuple[tuple[str, str], ...]]] = {}
    ins, dim = _format()["instance"], _format()["dimensions"]
    for c in racine.iter(ins + "context"):
        inst = c.find(".//" + ins + "instant")
        axes = tuple(sorted((_local(m.get("dimension") or ""), _local(m.text or ""))
                            for m in c.iter(dim + "explicitMember")))
        contextes[c.get("id") or ""] = ((inst.text or "").strip() if inst is not None else "", axes)
    faits: list[Fait] = []
    for e in racine:
        ref = e.get("contextRef")
        if ref is None or ref not in contextes or e.get("unitRef") is None or not (e.text or "").strip():
            continue
        try:
            v = float(e.text.strip())
        except ValueError:
            continue
        instant, axes = contextes[ref]
        faits.append(Fait(_local(e.tag.split("}")[-1]), v, instant, axes, _precision(e.get("decimals"))))
    return faits


def _arcs(racine: ET.Element) -> list[tuple[str, str, str]]:
    out: list[tuple[str, str, str]] = []
    lk, xl = _format()["liens"], _format()["renvois"]
    for lien in racine.iter(lk + "calculationLink"):
        role = (lien.get(xl + "role") or "").rsplit("/", 1)[-1]
        locs = {l.get(xl + "label"): _local(l.get(xl + "href") or "") for l in lien.iter(lk + "loc")}
        for a in lien.iter(lk + "calculationArc"):
            p, e = locs.get(a.get(xl + "from")), locs.get(a.get(xl + "to"))
            if p and e:
                out.append((p, e, role))
    return out


def separer(fichiers: Mapping[str, bytes]) -> tuple[str, bytes, dict[str, bytes]]:
    """L'instance d'un rapport et ses autres fichiers (les liens : calcul, libellés, hiérarchie, schéma),
    reconnus par l'élément racine, jamais par le nom. Détenteur unique de cette reconnaissance : les
    titres de participation et la ventilation lisent la même instance. Lève `RapportIllisible` sans
    instance ou avec deux."""
    instance: tuple[str, bytes] | None = None
    autres: dict[str, bytes] = {}
    for nom in sorted(fichiers):
        try:
            racine = ET.fromstring(fichiers[nom])
        except ET.ParseError:
            continue
        if racine.tag == _format()["instance"] + _format()["racine"]:
            if instance is not None:
                raise RapportIllisible(f"deux instances dans le même rapport ({nom})")
            instance = (nom, fichiers[nom])
        else:
            autres[nom] = fichiers[nom]
    if instance is None:
        raise RapportIllisible(f"aucune instance parmi {sorted(fichiers)}")
    return instance[0], instance[1], autres


def lire_rapport(fichiers: Mapping[str, bytes], *, document: str, depot: str = "", publie_le: str = ""
                 ) -> Rapport:
    """Les faits et les arbres de calcul d'un rapport, depuis ses fichiers. Lève `RapportIllisible`
    sans instance."""
    _, instance, autres = separer(fichiers)
    rapport = Rapport(document, depot, publie_le)
    racine = ET.fromstring(instance)
    rapport.faits = _instance(racine)
    rapport.arcs = _arcs(racine)
    for nom in sorted(autres):
        rapport.arcs += _arcs(ET.fromstring(autres[nom]))
    return rapport
