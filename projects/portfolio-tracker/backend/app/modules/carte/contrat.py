"""Contrat du module « Carte des sources de profit » (M6) — l'objet de sortie versionné et sa fonction de lecture.

*Ce que ferait un vrai fonds* : avant de construire le modèle, l'analyste dresse la liste de ce qui rapporte ou
rapportera de l'argent — métiers qui vendent, produits en développement, accords signés non conclus — et pour
chacun le marché qu'il vise. Il part des listes que la société publie elle-même (segments, tableau de
programmes, gamme), vérifie qu'il n'en oublie aucune, et ne compte rien deux fois.

Dossier d'ouverture, arbitrages et acceptation (G1-G14) : `roadmap/V3/M6-carte-sources-profit.md`.
Seul fichier du module qu'un autre module, l'ancien code ou l'API a le droit d'importer.

Lot 1 (2026-12-12) : RELEVER — les éléments × marchés, cités mot pour mot par M3 ; les listes de l'émetteur
(segments publiés par les comptes de M4, listes écrites dans ses documents) ; le contrôle d'exhaustivité.
Lot 2 (2026-12-12, contrat 1.1.0) : CLASSER (ligne propre, rattachée, hors modèle — troisième lecture distincte,
règles de la question 1 au référentiel), les débats de la thèse proposés ; RELIRE (relecteur indépendant, qui ne
voit que la carte et ses pièces) et mesurer le relecteur sur des erreurs injectées ; COMPARER deux passages
(question 2 → a).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Protocol

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.comptes import contrat as m4

VERSION_CONTRAT = "1.1.0"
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


# Le traitement d'une ligne dans le futur modèle (arbitrage du 2026-12-12, question 1 → a).
LIGNE_PROPRE = "ligne_propre"                # aura sa propre prévision de ventes
RATTACHEE = "rattachee"                      # prévue avec une autre ligne (génération suivante, nouveau client)
HORS_MODELE = "hors_modele"                  # ni prévue, ni rattachée (motif dit)
TRAITEMENTS = (LIGNE_PROPRE, RATTACHEE, HORS_MODELE)

# L'axe par lequel une ligne propre découpe son segment : un segment n'en a qu'un (G6, [S19]).
DECOUPES = ("produit", "client")

# Ce que le relecteur peut relever (fermé).
OUBLI = "oubli"                              # un élément que les pièces nomment et que la carte n'a pas
MARCHE_NON_SOUTENU = "marche_non_soutenu"    # un marché que la pièce de la ligne n'écrit pas
DOUBLE_COMPTE = "double_compte"              # la même source de revenus comptée dans deux lignes propres
CLASSEMENT = "classement"                    # un traitement contraire aux règles
NATURES = (OUBLI, MARCHE_NON_SOUTENU, DOUBLE_COMPTE, CLASSEMENT)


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
    # le classement (lot 2) — vide : non classé
    traitement: str = ""
    rattachee_a: tuple[str, str] | None = None   # la clé de la ligne propre qui la porte (une seule)
    decoupe: str = ""                            # pour une ligne propre : produit ou client
    motif: str = ""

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
class Debat:
    """Un débat dont dépend la thèse : la question, les lignes qu'il déplace (leurs clés), sa pièce."""
    question: str
    lignes: tuple[tuple[str, str], ...]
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
    debats: tuple[Debat, ...] = ()
    modele_classement: str = ""
    version_contrat: str = VERSION_CONTRAT

    def non_classes(self) -> tuple[Element, ...]:
        """Les lignes sans traitement (classement refusé ou absent) : signalées, jamais devinées."""
        return tuple(e for e in self.elements if e.traitement not in TRAITEMENTS)

    def lignes_propres(self) -> tuple[Element, ...]:
        return tuple(e for e in self.elements if e.traitement == LIGNE_PROPRE)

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
    """Ce qui dit sous quelle méthode la carte a été relevée : contrat, paramètres, comptes, modèles, date."""
    return (carte.version_contrat, carte.version_referentiel, carte.comptes_document, carte.modele,
            carte.modele_classement, carte.le)


# ── Le relecteur (G8) ────────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Remarque:
    """Ce que le relecteur relève : sa nature (`NATURES`), la ligne visée (clé ; None pour un oubli), le nom
    oublié (écrit dans une pièce de la carte), le motif en une phrase."""
    nature: str
    ligne: tuple[str, str] | None
    nom: str
    motif: str


@dataclass(frozen=True)
class Relecture:
    """La relecture indépendante d'une carte : le relecteur ne voit que la carte et ses pièces."""
    emetteur: str
    remarques: tuple[Remarque, ...]
    refus: tuple[str, ...]
    statut: str                      # lue | en_echec
    raison: str
    modele: str
    carte: tuple                     # l'empreinte de la carte relue
    depense: Depense = Depense()


@dataclass(frozen=True)
class Injection:
    """Une erreur injectée dans une carte pour mesurer le relecteur, et s'il l'a retrouvée."""
    nature: str
    ligne: tuple[str, str] | None
    nom: str
    detail: str
    trouvee: bool = False


@dataclass(frozen=True)
class MesureRelecteur:
    """Les erreurs injectées (élément oublié, marché inventé, double compte), celles retrouvées, les natures
    qu'on n'a pas pu injecter sur cette carte (nommées), le rappel et le seuil du référentiel."""
    injections: tuple[Injection, ...]
    impossibles: tuple[str, ...]
    rappel: float
    seuil: float
    relecture: Relecture

    def suffit(self) -> bool:
        return bool(self.injections) and not self.impossibles and self.rappel >= self.seuil


def message_relecture(carte: Carte) -> str:
    """Ce que voit le relecteur : la carte et ses pièces, rien d'autre (son indépendance tient à ce message)."""
    from . import relecture
    return relecture.message(carte)


async def relire(carte: Carte, *, modele: Modele, referentiel_: Mapping[str, Any] | None = None) -> Relecture:
    """Le relecteur indépendant lit la carte et ses pièces ; chaque remarque est vérifiée par le code (ligne
    connue, nature fermée, nom oublié écrit dans une pièce) ; une remarque fautive est refusée et nommée."""
    from . import relecture
    return await relecture.relire(carte, modele=modele, ref=referentiel_)


async def mesurer_relecteur(carte: Carte, *, modele: Modele,
                            referentiel_: Mapping[str, Any] | None = None) -> MesureRelecteur:
    """Injecte dans une copie de la carte un élément oublié, un marché inventé, un double compte ; fait relire
    la copie ; dit lesquels le relecteur retrouve. Une nature qu'on ne peut injecter sur cette carte est nommée
    (la mesure ne suffit pas alors)."""
    from . import relecture
    return await relecture.mesurer(carte, modele=modele, ref=referentiel_)


# ── Deux passages comparés (G4, question 2 → a) ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class Comparaison:
    """Deux cartes du même émetteur : les lignes propres (clé et segments) doivent être identiques ; le reste
    peut varier, chaque variation listée."""
    identique: bool
    propres_seulement_a: tuple[tuple[str, str], ...]
    propres_seulement_b: tuple[tuple[str, str], ...]
    variations: tuple[str, ...]


def comparer(a: Carte, b: Carte) -> Comparaison:
    from . import coeur
    return coeur.comparer(a, b)


__all__ = [
    "VERSION_CONTRAT", "NOM_DU_MODULE", "VENDU", "EN_DEVELOPPEMENT", "ACCORD_NON_CONCLU", "PLATEFORME", "STATUTS",
    "ORIGINES", "LIGNE_PROPRE", "RATTACHEE", "HORS_MODELE", "TRAITEMENTS", "DECOUPES", "OUBLI",
    "MARCHE_NON_SOUTENU", "DOUBLE_COMPTE", "CLASSEMENT", "NATURES", "Debat", "Remarque", "Relecture", "Injection",
    "MesureRelecteur", "Comparaison", "message_relecture", "relire", "mesurer_relecteur", "comparer",
    "SEGMENT_PUBLIE", "LISTE_DU_DOCUMENT", "ReferentielInvalide", "Modele", "Piece", "Jalon", "Element",
    "EntreeDeListe", "NonNommes", "Carte", "LUE", "SANS_PASSAGE", "EN_ECHEC", "referentiel", "segments_publies",
    "relever", "empreinte",
]
