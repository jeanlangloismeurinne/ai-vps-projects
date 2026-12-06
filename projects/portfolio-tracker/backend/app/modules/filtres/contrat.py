"""Contrat du module « Filtres » (M5) — l'objet de sortie versionné et sa fonction de lecture.

*Ce que ferait un vrai fonds* : avant d'engager l'analyste, le gérant passe une demi-heure de tri — la
société tient-elle sans lever d'argent, doit-elle plus qu'elle ne peut rembourser, ses prêteurs lui
lient-ils les mains, qui décide, est-ce un métier que nous savons juger ? Chaque réponse inquiétante est
notée avec sa pièce et remontée au gérant. Le tri n'arrête jamais un dossier tout seul.

Dossier d'ouverture, arbitrages et acceptation (F1-F12) : `roadmap/V3/M5-filtres.md`.
Seul fichier du module qu'un autre module, l'ancien code ou l'API a le droit d'importer.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from app.modules.comptes import contrat as m4

VERSION_CONTRAT = "1.0.0"
NOM_DU_MODULE = "filtres"

# Le niveau d'un filtre. Aucun n'arrête le dossier (question 2 → b, 2026-12-06).
RIEN_A_SIGNALER = "rien_a_signaler"
A_SURVEILLER = "a_surveiller"
ALERTE = "alerte"
NON_EXAMINE = "non_examine"     # la mesure n'a pas pu être faite : la raison est dite, jamais « rien »
SANS_OBJET = "sans_objet"       # la question ne se pose pas pour cette famille : le motif est dit
NIVEAUX = (RIEN_A_SIGNALER, A_SURVEILLER, ALERTE, NON_EXAMINE, SANS_OBJET)


class ReferentielInvalide(Exception):
    """Les paramètres du fonds sont incohérents (seuils inversés, filtre inconnu, ligne absente) : lève à
    la lecture — des filtres réglés de travers auraient l'air justes."""


@dataclass(frozen=True)
class Piece:
    """Ce sur quoi un filtre s'appuie. `genre` : `case` (une case des comptes de M4, avec son origine),
    `famille` (la famille de comptes et son motif), `citation` (une ligne de document citée par M3, lot 2),
    `parametre` (un paramètre du fonds). `origines` : ce que M4 dit de la case (document de la collecte,
    concept, période, dépôt)."""
    genre: str
    libelle: str
    valeur: float | None = None
    periode: str = ""
    etat: str = ""
    origines: tuple[Mapping[str, Any], ...] = ()


@dataclass(frozen=True)
class Filtre:
    """Un filtre : son niveau, sa mesure (chiffres nommés, en dollars ou en mois), ses motifs en phrases de
    gérant (un par raison de signaler), ses pièces ; `raison` quand il n'est pas examiné."""
    id: str
    libelle: str
    niveau: str
    motifs: tuple[str, ...] = ()
    mesure: Mapping[str, Any] | None = None
    pieces: tuple[Piece, ...] = ()
    raison: str = ""


@dataclass(frozen=True)
class Prevision:
    """La prévision de consommation annuelle de la direction (lot 2 : lue dans un document, citée mot pour
    mot). `valeur` : dépense annuelle, en dollars, telle qu'annoncée (borne haute)."""
    valeur: float
    libelle: str
    piece: Piece


@dataclass(frozen=True)
class Filtres:
    """Les filtres d'un émetteur, établis sur une version des comptes de M4."""
    emetteur: str
    filtres: tuple[Filtre, ...]
    comptes_document: str
    comptes_version_contrat: str
    version_referentiel: str
    version_contrat: str = VERSION_CONTRAT

    def filtre(self, id_: str) -> Filtre | None:
        for f in self.filtres:
            if f.id == id_:
                return f
        return None

    def signales(self) -> tuple[Filtre, ...]:
        """Ce qui remonte au gérant : alertes et points à surveiller."""
        return tuple(f for f in self.filtres if f.niveau in (ALERTE, A_SURVEILLER))


def referentiel() -> dict[str, Any]:
    """Les paramètres du fonds (une copie)."""
    from . import coeur
    return coeur.referentiel()


def etablir_filtres(comptes: m4.Comptes, *, specialite: str = "",
                    prevision: Prevision | None = None,
                    referentiel_: Mapping[str, Any] | None = None) -> Filtres:
    """Les filtres d'un émetteur depuis ses comptes (M4) et sa spécialité (fiche, M1). Pure : ni base, ni
    réseau, ni modèle. `prevision` : la prévision de la direction (lot 2), facultative. `referentiel_` :
    pour les contrôles seulement (par défaut, celui du module)."""
    from . import coeur
    return coeur.etablir(comptes, specialite=specialite, prevision=prevision, ref=referentiel_)


def empreinte(filtres: Filtres) -> tuple:
    """Ce qui dit sous quelle méthode les filtres ont été établis : contrat, paramètres du fonds, comptes."""
    return (filtres.version_contrat, filtres.version_referentiel, filtres.comptes_version_contrat,
            filtres.comptes_document)
