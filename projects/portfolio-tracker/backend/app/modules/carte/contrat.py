"""Contrat du module « Carte des sources de profit » (M6) — l'objet de sortie versionné et sa fonction de lecture.

*Ce que ferait un vrai fonds* : avant de construire le modèle, l'analyste dresse la liste de ce qui rapporte ou
rapportera de l'argent — métiers qui vendent, produits en développement, accords signés non conclus — et pour
chacun le marché qu'il vise. Il part des listes que la société publie elle-même (segments, tableau de
programmes, gamme), vérifie qu'il n'en oublie aucune, et ne compte rien deux fois.

Dossier d'ouverture, arbitrages et acceptation (G1-G14) : `roadmap/V3/M6-carte-sources-profit.md`.
Seul fichier du module qu'un autre module, l'ancien code ou l'API a le droit d'importer.

Lot 1 (2026-12-12) : RELEVER — les éléments × marchés, cités mot pour mot par M3 ; les listes de l'émetteur
(segments publiés par les comptes de M4, listes écrites dans ses documents) ; le contrôle d'exhaustivité. Le
classement (ligne propre, rattachée, hors modèle), les débats et le relecteur viennent au lot 2.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Protocol

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.comptes import contrat as m4

VERSION_CONTRAT = "1.0.0"
NOM_DU_MODULE = "carte"

# Le statut d'un élément (fermé ; arbitrage du 2026-12-12, question 1 → a).
VENDU = "vendu"                              # vendu aujourd'hui
EN_DEVELOPPEMENT = "en_developpement"        # produit ou molécule pas encore vendu
ACCORD_NON_CONCLU = "accord_non_conclu"      # acquisition ou accord signé, pas encore conclu
PLATEFORME = "plateforme"                    # recherche amont : des éléments non nommés un à un
STATUTS = (VENDU, EN_DEVELOPPEMENT, ACCORD_NON_CONCLU, PLATEFORME)

ORIGINES = ("interne", "acquisition", "licence", "partenariat", "non_dit")

# D'où vient une entrée des listes de l'émetteur.
SEGMENT_PUBLIE = "segment_publie"            # un membre d'un découpage publié (comptes de M4), relevé par le code
LISTE_DU_DOCUMENT = "liste_du_document"      # un nom d'une énumération écrite par la société, recopié et vérifié


class ReferentielInvalide(Exception):
    """Les paramètres de la carte sont incohérents (statut inconnu, lecture incomplète) : lève à la lecture."""


class Modele(Protocol):
    """Le modèle qui lit : un objet JSON et ce qu'il a coûté (même forme que le modèle réel de M2). Une
    exception est un échec de lecture, nommé ; si elle porte `depense`, celle-ci est comptée."""

    async def completer(self, *, modele: str, consigne: str, message: str, temperature: float,
                        max_jetons: int) -> tuple[dict[str, Any], Depense]: ...


@dataclass(frozen=True)
class Piece:
    """Une phrase d'un document, citée mot pour mot par M3 : son texte, et ce que M3 en dit (identifiant de la
    pièce, document, lecture, lignes, genre, adresse, date de publication)."""
    libelle: str
    origines: Mapping[str, Any]


@dataclass(frozen=True)
class Jalon:
    libelle: str
    date: str = ""                 # telle que le document l'écrit (« 2026-08-26 », « T4 2026 ») ; "" : non datée


@dataclass(frozen=True)
class Element:
    """Un élément × un marché. `nom` et `marche` sont recopiés d'un passage montré (`marche` vide : le dossier
    n'en nomme aucun). `segments` : les membres publiés qui le contiennent, AU PLUS UN PAR AXE (deux axes publiés se
    croisent, ils ne s'emboîtent pas — G6) ; vide : non rattaché, signalé."""
    nom: str
    marche: str
    statut: str
    origine: str
    segments: tuple[str, ...] = ()
    stade: str = ""
    dernier_jalon: Jalon | None = None
    prochain_jalon: Jalon | None = None
    pieces: tuple[Piece, ...] = ()

    def cle(self) -> tuple[str, str]:
        from . import coeur
        return coeur.forme(self.nom), coeur.forme(self.marche)


@dataclass(frozen=True)
class EntreeDeListe:
    """Un élément d'une liste de l'émetteur et ce qui le couvre dans la carte. `source` : `SEGMENT_PUBLIE`
    (axe, membre, libellé, relevés par le code) ou `LISTE_DU_DOCUMENT` (nom recopié, sa pièce). `couvert_par` :
    les clés des éléments qui le couvrent ; vide : NON COUVERT (G3)."""
    source: str
    nom: str
    axe: str = ""
    membre: str = ""
    piece: Piece | None = None
    couvert_par: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class NonNommes:
    """Ce que la société compte sans le nommer un à un (recherche amont)."""
    nombre: int
    piece: Piece


@dataclass(frozen=True)
class Carte:
    """La carte d'un émetteur. `refus` : ce que le modèle a proposé et que le code a écarté, motif nommé
    (#128 : une proposition fautive ne fait pas tomber la carte) ; `signaux` : ce qui est gardé mais mérite
    l'œil (marché non recopié retiré, élément non rattaché)."""
    emetteur: str
    elements: tuple[Element, ...]
    listes: tuple[EntreeDeListe, ...]
    non_nommes: NonNommes | None
    refus: tuple[str, ...]
    signaux: tuple[str, ...]
    statut_lecture: str              # lue | sans_passage | en_echec
    raison: str
    passages: int
    documents: int
    comptes_document: str
    version_referentiel: str
    modele: str
    le: str
    depense: Depense = Depense()
    version_contrat: str = VERSION_CONTRAT

    def non_couverts(self) -> tuple[EntreeDeListe, ...]:
        """Les éléments des listes de l'émetteur qu'aucune ligne ne couvre (G3 : doit être vide)."""
        return tuple(e for e in self.listes if not e.couvert_par)


LUE = "lue"
SANS_PASSAGE = "sans_passage"
EN_ECHEC = "en_echec"


def referentiel() -> dict[str, Any]:
    """Les paramètres de la carte (une copie)."""
    from . import coeur
    return coeur.referentiel()


def segments_publies(comptes: m4.Comptes | None) -> tuple[EntreeDeListe, ...]:
    """Les membres des découpages publiés par la société (comptes de M4), un par (axe, membre), non couverts.
    Pure. Sans comptes ou sans ventilation : vide (le manque est celui de M4)."""
    from . import coeur
    return coeur.segments_publies(comptes)


async def relever(connaissance: Any, *, emetteur: str, comptes: m4.Comptes | None, modele: Modele, le: str,
                  referentiel_: Mapping[str, Any] | None = None) -> Carte:
    """Relève la carte d'un émetteur : passages par la recherche en contexte de M3 (gratuite), deux lectures
    distinctes par le modèle (les listes que la société écrit ; les éléments × marchés), chaque phrase vérifiée
    contre le passage montré et citée par M3 (pièce rangée — en base, écriture en ajout seul), doublons fusionnés,
    puis le contrôle d'exhaustivité contre les listes de l'émetteur. `le` : la date du jour (aucune horloge)."""
    from . import releve
    return await releve.relever(connaissance, emetteur=emetteur, comptes=comptes, modele=modele, le=le,
                                ref=referentiel_)


def empreinte(carte: Carte) -> tuple:
    """Ce qui dit sous quelle méthode la carte a été relevée : contrat, paramètres, comptes, modèle, date."""
    return (carte.version_contrat, carte.version_referentiel, carte.comptes_document, carte.modele, carte.le)


__all__ = [
    "VERSION_CONTRAT", "NOM_DU_MODULE", "VENDU", "EN_DEVELOPPEMENT", "ACCORD_NON_CONCLU", "PLATEFORME", "STATUTS",
    "ORIGINES", "SEGMENT_PUBLIE", "LISTE_DU_DOCUMENT", "ReferentielInvalide", "Modele", "Piece", "Jalon", "Element",
    "EntreeDeListe", "NonNommes", "Carte", "LUE", "SANS_PASSAGE", "EN_ECHEC", "referentiel", "segments_publies",
    "relever", "empreinte",
]
