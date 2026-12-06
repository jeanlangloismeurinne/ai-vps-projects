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
from typing import Any, Mapping, Protocol

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.comptes import contrat as m4

VERSION_CONTRAT = "1.1.0"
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
    concept, période, dépôt) ; pour une citation, ce que M3 dit de la pièce (identifiant, document, lecture,
    lignes, genre, adresse, date de publication) — `libelle` est alors le texte du document."""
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


# ── La lecture des textes (lot 2 ; question 1 → a) ────────────────────────────────────────────────────

LUE = "lue"                     # des passages ont été montrés au modèle et sa réponse vérifiée
SANS_PASSAGE = "sans_passage"   # aucun passage des documents lus ne parle du sujet
EN_ECHEC = "en_echec"           # le modèle n'a pas rendu de réponse lisible (la dépense reste comptée)


class Modele(Protocol):
    """Le modèle qui lit : un objet JSON et ce qu'il a coûté. Le modèle réel de M2 (DeepInfra) a cette forme ;
    les contrôles en simulent un. Une exception est un échec de lecture, nommé ; si elle porte `depense`,
    celle-ci est comptée."""

    async def completer(self, *, modele: str, consigne: str, message: str, temperature: float,
                        max_jetons: int) -> tuple[dict[str, Any], Depense]: ...


@dataclass(frozen=True)
class Constat:
    """Une phrase d'un document, citée mot pour mot par M3 et classée dans une nature fermée du référentiel.
    `niveau` : celui que le fonds attache à la nature (`None` : une information, montrée, qui ne fixe aucun
    niveau). `montant` : relevé par le code dans la phrase citée, en dollars (prévision de dépenses)."""
    sujet: str
    nature: str
    libelle: str
    niveau: str | None
    piece: Piece
    montant: float | None = None
    periode: str = ""


@dataclass(frozen=True)
class LectureSujet:
    """Ce que la lecture a rendu sur un sujet (`prevision`, `clauses`, `qui_decide`) : son statut (`LUE`,
    `SANS_PASSAGE`, `EN_ECHEC`), ses constats vérifiés, les constats refusés avec leur motif (une réponse
    hors contrat ne fait pas tomber la lecture, #128), le nombre de passages montrés, et la raison d'un
    échec."""
    sujet: str
    filtre: str
    statut: str
    constats: tuple[Constat, ...] = ()
    refuses: tuple[str, ...] = ()
    passages: int = 0
    documents: int = 0
    raison: str = ""


@dataclass(frozen=True)
class Lectures:
    """La lecture des textes d'un émetteur : un `LectureSujet` par sujet du référentiel, la dépense, le
    modèle et la date (donnée par l'appelant)."""
    emetteur: str
    sujets: tuple[LectureSujet, ...]
    depense: Depense
    modele: str
    le: str
    version_referentiel: str

    def sujet(self, id_: str) -> LectureSujet | None:
        for s in self.sujets:
            if s.sujet == id_:
                return s
        return None


@dataclass(frozen=True)
class Filtres:
    """Les filtres d'un émetteur, établis sur une version des comptes de M4."""
    emetteur: str
    filtres: tuple[Filtre, ...]
    comptes_document: str
    comptes_version_contrat: str
    version_referentiel: str
    version_contrat: str = VERSION_CONTRAT
    lecture_modele: str = ""        # le modèle qui a lu les textes ; vide : lecture non faite
    lecture_le: str = ""
    depense: Depense = Depense()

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
                    prevision: Prevision | None = None, lectures: Lectures | None = None,
                    referentiel_: Mapping[str, Any] | None = None) -> Filtres:
    """Les filtres d'un émetteur depuis ses comptes (M4), sa spécialité (fiche, M1) et la lecture de ses
    textes (`lire_textes`). Pure : ni base, ni réseau, ni modèle. Sans `lectures`, clauses et qui décide
    restent « non examinés ». `prevision` : une prévision donnée à la main (contrôles) — jamais avec
    `lectures`, qui porte la sienne. `referentiel_` : pour les contrôles seulement."""
    from . import coeur
    return coeur.etablir(comptes, specialite=specialite, prevision=prevision, lectures=lectures,
                         ref=referentiel_)


async def lire_textes(connaissance: Any, *, emetteur: str, modele: Modele, le: str,
                      referentiel_: Mapping[str, Any] | None = None) -> Lectures:
    """Lit les textes d'un émetteur pour les filtres qui s'y lisent : passages candidats par la recherche
    de M3 (gratuite), choix et classement par le modèle, chaque phrase citée par M3 (vérifiée mot pour mot,
    rangée comme pièce). `connaissance` : le dépôt de M3 (son contrat). `le` : la date du jour (aucune
    horloge). Une pièce citée est RANGÉE par M3 — en base, c'est une écriture en ajout seul."""
    from . import lecture
    return await lecture.lire(connaissance, emetteur=emetteur, modele=modele, le=le, ref=referentiel_)


def empreinte(filtres: Filtres) -> tuple:
    """Ce qui dit sous quelle méthode les filtres ont été établis : contrat, paramètres du fonds, comptes."""
    return (filtres.version_contrat, filtres.version_referentiel, filtres.comptes_version_contrat,
            filtres.comptes_document, filtres.lecture_modele, filtres.lecture_le)
