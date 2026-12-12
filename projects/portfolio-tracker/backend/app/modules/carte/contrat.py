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
Lot 3 (2026-12-12, contrat 1.2.0) : la carte DANS LE DOSSIER — relevée une fois le tri des filtres fait, relue par le
relecteur dans la même étape, rangée avec sa dépense (tables `profits_*`, migration 068) et déclarée une fois au
chef de dossier ; votre VALIDATION de la carte et des débats en un lot (question 3 → a ; l'arrêt pour relecture
est l'interrupteur `carte` de l'étude).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Protocol, Sequence

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.comptes import contrat as m4

VERSION_CONTRAT = "1.6.0"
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
                  referentiel_: Mapping[str, Any] | None = None, fiche: Any = None,
                  documents_demandes: frozenset[str] | None = None) -> Carte:
    """Relève la carte d'un émetteur : passages par la recherche en contexte de M3 (gratuite), deux lectures
    distinctes par le modèle (les listes que la société écrit ; les éléments × marchés), chaque phrase vérifiée
    contre le passage montré et citée par M3 (pièce rangée — en base, écriture en ajout seul), doublons fusionnés,
    puis le contrôle d'exhaustivité contre les listes de l'émetteur. `le` : la date du jour (aucune horloge).
    Montré au modèle (contrat 1.5.0) : les documents que la carte a demandés, EN ENTIER, puis les passages trouvés
    par expressions ; `fiche` (M1) : un document dont la source n'est pas admise n'est montré nulle part (sans
    fiche, rien n'est écarté et la carte le signale). `documents_demandes` (lot 4) : seuls ces documents (les
    réponses aux demandes en cours de la carte, `documents_des_demandes`) sont montrés en entier."""
    from . import releve
    return await releve.relever(connaissance, emetteur=emetteur, comptes=comptes, modele=modele, le=le,
                                ref=referentiel_, fiche=fiche, documents_demandes=documents_demandes)


async def documents_des_demandes(recueil_depot: Any, emetteur: str, demandes: Sequence[DemandeDeLaCarte]
                                 ) -> frozenset[str]:
    """Les documents (empreintes) de la dernière réponse de la collecte à chacune de ces demandes de la carte."""
    from . import dossier
    return await dossier.documents_des_demandes(recueil_depot, emetteur, demandes)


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


# ── Le dossier (lot 3, 2026-12-12) : la carte relevée une fois, rangée, déclarée ; votre validation ─────────

AUTEUR_SYSTEME = "systeme"
DEBAT_PROPOSE = "propose"          # proposé par le classement, avec sa pièce
DEBAT_DU_GERANT = "gerant"         # écrit par vous à la validation (sans pièce : c'est votre question)
ORIGINES_DEBAT = (DEBAT_PROPOSE, DEBAT_DU_GERANT)


class ValidationRefusee(ValueError):
    """Une validation mal formée (sans auteur, signée du système, sans motif, débats hors des bornes ou nommant
    une ligne inconnue) ou qui ne porte pas sur la carte en vigueur."""


@dataclass(frozen=True)
class CarteRangee:
    """Une carte relevée et sa relecture indépendante, rangées avec leur dépense (réussies ou non : une dépense
    ne se perd pas). `cle` : les documents lus par M3, les comptes lus et la méthode (référentiel) — une carte ne
    se relève que si l'un d'eux change. `empreinte` : le JSON canonique de la carte et de sa relecture, ce que
    votre validation désigne."""
    rang: int
    emetteur: str
    cle: str
    le: str
    empreinte: str
    carte: Carte
    relecture: Relecture | None = None

    def depense(self) -> Depense:
        r = self.relecture.depense if self.relecture is not None else Depense()
        return Depense(modeles_usd=self.carte.depense.modeles_usd + r.modeles_usd,
                       web_usd=self.carte.depense.web_usd + r.web_usd)

    def en_echec(self) -> tuple[str, ...]:
        rendus = []
        if self.carte.statut_lecture == EN_ECHEC:
            rendus.append(f"carte : {self.carte.raison}")
        if self.relecture is not None and self.relecture.statut == EN_ECHEC:
            rendus.append(f"relecteur : {self.relecture.raison}")
        return tuple(rendus)


@dataclass(frozen=True)
class DebatValide:
    """Un débat que vous retenez : la question, les lignes qu'il déplace (clés de la carte), son origine
    (proposé ou le vôtre) et, proposé, sa pièce."""
    question: str
    lignes: tuple[tuple[str, str], ...]
    origine: str
    piece: Piece | None = None


@dataclass(frozen=True)
class Validation:
    """Votre validation de la carte et des débats, en un lot (G7) : signée, motivée, datée, sur la carte que vous
    avez vue (son empreinte). Jamais prise par le système. La plus récente est en vigueur."""
    emetteur: str
    auteur: str
    motif: str
    le: str
    carte: str
    debats: tuple[DebatValide, ...]


@dataclass(frozen=True)
class DemandeDeLaCarte:
    """Ce que la carte demande à la collecte (genre de M2), au fil de son pas : `depuis` vide pour un genre
    « dernier », la clôture des derniers comptes de M4 sinon ; `motif` : pourquoi (lot 3b, contrat 1.3.0)."""
    genre: str
    depuis: str
    motif: str
    sujet: str = ""    # contrat 1.6.0 (lot 4) : la recherche ciblée — un métier publié, ou un nom non couvert


@dataclass(frozen=True)
class VueCarte:
    """Ce que le pas de la carte sait à ce passage (calculé par l'appelant, avant le pas) : la carte en vigueur,
    si elle est à jour, ce qui l'attend ou l'a fait échouer, la dépense que le chef ne connaît pas encore."""
    emetteur: str
    rangee: CarteRangee | None = None
    a_jour: bool = False
    attente: str = ""
    sans_modele: bool = False
    echec: str = ""
    a_declarer: tuple[tuple[int, Depense], ...] = ()
    erreur: str = ""
    demandes: tuple[DemandeDeLaCarte, ...] = ()
    # Lot 4 : la carte est à refaire et des documents sont à demander — que seul son pas lance ; l'étude rouvre le
    # pas s'il est déjà fait (sinon la carte attendrait des documents que personne ne demande).
    a_demander: bool = False


@dataclass
class EnvoiCarte:
    """Ce que le pas a déclaré au chef de dossier, rangé avec l'état du dossier (même transaction) ; un rejeu du
    pas dans le même passage ne déclare rien deux fois, et l'échec n'est rendu qu'une fois."""
    emetteur: str
    declarees: list[int] = field(default_factory=list)
    echec_signale: bool = False


class Depot(Protocol):
    """Le rangement de la carte (tables `profits_*`, migration 068) : tout en ajout seul."""

    async def ranger_carte(self, ligne: Mapping[str, Any]) -> int: ...

    async def cartes(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    async def carte(self, emetteur: str, rang: int) -> Mapping[str, Any] | None: ...

    async def declarer(self, emetteur: str, rangs: Sequence[int]) -> None: ...

    async def declarees(self, emetteur: str) -> set[int]: ...

    async def ajouter_validation(self, ligne: Mapping[str, Any]) -> None: ...

    async def validations(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...


class DepotMemoire:
    """Le même rangement en mémoire (contrôles ; passage sans base). Ajout seul, ordre d'arrivée."""

    def __init__(self) -> None:
        self.lignes: dict[str, list[dict[str, Any]]] = {"cartes": [], "declarations": [], "validations": []}

    def _ajouter(self, table: str, ligne: Mapping[str, Any]) -> int:
        import json
        rang = sum(len(v) for v in self.lignes.values()) + 1
        self.lignes[table].append({"rang": rang, **json.loads(json.dumps(dict(ligne)))})
        return rang

    def _de(self, table: str, emetteur: str) -> list[dict[str, Any]]:
        return [l for l in self.lignes[table] if l["emetteur"] == emetteur]

    async def ranger_carte(self, ligne: Mapping[str, Any]) -> int:
        return self._ajouter("cartes", ligne)

    async def cartes(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{"rang": l["rang"], "cle": l["cle"], "le": l["le"], "empreinte": l["empreinte"]}
                for l in self._de("cartes", emetteur)]

    async def carte(self, emetteur: str, rang: int) -> Mapping[str, Any] | None:
        for l in self._de("cartes", emetteur):
            if l["rang"] == rang:
                return {k: v for k, v in l.items() if k != "rang"}
        return None

    async def declarer(self, emetteur: str, rangs: Sequence[int]) -> None:
        for r in rangs:
            if int(r) in await self.declarees(emetteur):
                raise ValueError(f"carte {r} déjà déclarée")   # la base refuse aussi (unicité)
            self._ajouter("declarations", {"emetteur": emetteur, "carte": int(r)})

    async def declarees(self, emetteur: str) -> set[int]:
        return {l["carte"] for l in self._de("declarations", emetteur)}

    async def ajouter_validation(self, ligne: Mapping[str, Any]) -> None:
        self._ajouter("validations", ligne)

    async def validations(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{k: v for k, v in l.items() if k != "rang"} for l in self._de("validations", emetteur)]


def depot_base(connexion: Any) -> Depot:
    """Le rangement en base sur une connexion que l'appelant possède (migration 068)."""
    from .depot_base import DepotBase
    return DepotBase(connexion)


async def etablir_au_dossier(depot: Depot, *, comptes: m4.Comptes | None, connaissance: Any, emetteur: str,
                             modele: Modele | None, le: str, releve_permis: bool, echecs: int,
                             vue_recueil: Any, vue_lecture: Any, fiche: Any = None,
                             releve_si_perimee: bool = False, recueil_depot: Any = None) -> VueCarte:
    """La carte d'un émetteur à ce passage : relevée (payante : trois lectures, puis le relecteur) seulement si
    c'est permis (tri des filtres fait, pas de la carte pas encore fait, dossier hors pause), une fois ses demandes
    à la collecte réglées et chaque document collecté mis en lecture (`vue_recueil`, `vue_lecture` : lus par
    l'appelant), et si les documents lus, les comptes ou la méthode ont changé depuis la dernière ; après un échec,
    relevée de nouveau tant que le pas n'a pas échoué deux fois. Rangée avec sa dépense, réussie ou non. Sans
    modèle : elle attend. `releve_si_perimee` (lot 4) : hors de ce qui est permis, relevée quand même si sa clé a
    changé (une carte que vous n'avez pas encore relue suit la méthode et les documents en vigueur) — jamais pour
    réessayer un échec."""
    from . import dossier
    return await dossier.etablir_au_dossier(depot, comptes=comptes, connaissance=connaissance, emetteur=emetteur,
                                            modele=modele, le=le, releve_permis=releve_permis, echecs=echecs,
                                            vue_recueil=vue_recueil, vue_lecture=vue_lecture, fiche=fiche,
                                            releve_si_perimee=releve_si_perimee, recueil_depot=recueil_depot)


def demandes_du_dossier(comptes: m4.Comptes, ref: Mapping[str, Any] | None = None) -> tuple[DemandeDeLaCarte, ...]:
    """Ce que la carte demande à la collecte pour ces comptes (référentiel, section `dossier.demandes`)."""
    from . import dossier
    return dossier.demandes_du_dossier(comptes, ref)


def pas_carte(nom: str, vue: VueCarte | None, envoi: EnvoiCarte, *, apres: tuple[str, ...] = (),
              vue_recueil: Any = None, envoi_recueil: Any = None) -> Any:
    """Le pas de la carte déclaré au chef de dossier : il demande ses documents à la collecte (dans `envoi_recueil`,
    rangé par l'appelant) et les suit, attend la carte, déclare sa dépense une fois (et celle de ses demandes), et
    rend « fait » (ou « indisponible » quand une liste de l'émetteur reste non couverte, une ligne non classée,
    aucun passage, ou qu'un document demandé n'existe pas). Votre relecture, si l'interrupteur la demande, suit
    (acte « lecture:<pas> »)."""
    from . import dossier
    return dossier.pas_carte(nom, vue, envoi, apres=apres, vue_recueil=vue_recueil, envoi_recueil=envoi_recueil)


async def ranger_envoi(depot: Depot, envoi: EnvoiCarte) -> None:
    """Range ce que le pas a déclaré (à appeler dans la transaction qui range l'état du dossier)."""
    if envoi.declarees:
        await depot.declarer(envoi.emetteur, sorted(set(envoi.declarees)))


async def carte_en_vigueur(depot: Depot, emetteur: str) -> CarteRangee | None:
    """La dernière carte rangée, relue à l'identique."""
    from . import rangement
    return await rangement.derniere(depot, emetteur)


async def valider(depot: Depot, emetteur: str, *, carte: str, auteur: str, motif: str, le: str,
                  debats: Sequence[Mapping[str, Any]]) -> Validation:
    """Votre validation de la carte `carte` (son empreinte, celle que vous avez vue) et des débats retenus.
    `debats` : chacun `{"question", "lignes": [[nom, marche], …]}` et, pour un débat proposé, `"propose": i`
    (son rang dans les débats de la carte : sa pièce suit). Refusée si la carte n'est plus celle en vigueur."""
    from . import rangement
    return await rangement.valider(depot, emetteur, carte=carte, auteur=auteur, motif=motif, le=le, debats=debats)


async def validation_en_vigueur(depot: Depot, emetteur: str) -> Validation | None:
    from . import rangement
    return await rangement.validation_en_vigueur(depot, emetteur)


async def vue_ecran(depot: Depot, emetteur: str, *, connaissance: Any = None,
                    connaissance_depot: Any = None) -> dict[str, Any]:
    """Ce que l'écran montre (lot 3c) : la carte en vigueur et sa relecture, l'historique, les validations et,
    avec la connaissance de M3 (`lire_connaissance`) et son dépôt, `pieces` : pour chaque pièce citée, ses lignes
    surlignées dans le document, sa page et ce que vaut sa source aujourd'hui (G10). Les deux ou aucun."""
    from . import rangement
    return await rangement.vue_ecran(depot, emetteur, connaissance=connaissance,
                                     connaissance_depot=connaissance_depot)


__all__ = [
    "VERSION_CONTRAT", "NOM_DU_MODULE", "DemandeDeLaCarte", "demandes_du_dossier", "VENDU", "EN_DEVELOPPEMENT", "ACCORD_NON_CONCLU", "PLATEFORME", "STATUTS",
    "ORIGINES", "LIGNE_PROPRE", "RATTACHEE", "HORS_MODELE", "TRAITEMENTS", "DECOUPES", "OUBLI",
    "MARCHE_NON_SOUTENU", "DOUBLE_COMPTE", "CLASSEMENT", "NATURES", "Debat", "Remarque", "Relecture", "Injection",
    "MesureRelecteur", "Comparaison", "message_relecture", "relire", "mesurer_relecteur", "comparer",
    "SEGMENT_PUBLIE", "LISTE_DU_DOCUMENT", "ReferentielInvalide", "Modele", "Piece", "Jalon", "Element",
    "EntreeDeListe", "NonNommes", "Carte", "LUE", "SANS_PASSAGE", "EN_ECHEC", "referentiel", "segments_publies",
    "relever", "empreinte", "AUTEUR_SYSTEME", "DEBAT_PROPOSE", "DEBAT_DU_GERANT", "ORIGINES_DEBAT",
    "ValidationRefusee", "CarteRangee", "DebatValide", "Validation", "VueCarte", "EnvoiCarte", "Depot",
    "DepotMemoire", "depot_base", "etablir_au_dossier", "pas_carte", "ranger_envoi", "carte_en_vigueur", "valider",
    "validation_en_vigueur", "vue_ecran", "documents_des_demandes",
]
