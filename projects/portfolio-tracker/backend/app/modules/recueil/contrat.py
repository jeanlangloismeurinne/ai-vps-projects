"""Contrat de sortie du module « Collecte de sources » (M2) : LE RECUEIL D'UN ÉMETTEUR — à chaque
demande, des documents bruts avec leur origine, ou une indisponibilité nommée.

Ce que ferait un vrai fonds : la documentation reçoit une demande de l'analyste (« les derniers
comptes annuels de cette société », « ses annonces importantes depuis le 1er août ») et rend les
documents eux-mêmes, avec leur provenance, ou répond « ça n'existe pas » en disant pourquoi. Elle
sait où chaque société publie (la fiche, M1) et ne fait pas confiance à une source qu'elle ne connaît
pas sans la faire agréer. Elle ne lit pas les documents pour l'analyste : elle les trouve, les date,
les range tels quels.

Ce fichier est le SEUL que le reste du système a le droit d'importer. Il porte :
  · ce qu'on demande (`Demande` : un GENRE de document, jamais un formulaire) ;
  · ce que le module rend (`Recueil`, `Reponse`, `Document`, `Indisponibilite`) et LA fonction qui le
    lit : `lire_recueil` ; le contenu brut d'un document se lit par `lire_contenu` ;
  · les gestes : `collecter` (une demande), `traiter_les_travaux` (la tâche de fond qui répond aux
    demandes lancées), `evaluer_les_sources_rencontrees` ;
  · le pas déclaré au chef de dossier (`pas_collecte`) et ce qu'il laisse à ranger (`Envoi`) ;
  · le suivi des demandes qu'un module fait au fil du dossier (`suivre_demandes`, `Suivi`).

Rien ici ne connaît un formulaire, un registre, une société ni un pays : le genre de document est
traduit par l'adaptateur qui sait où le chercher (`adaptateurs/`, avec son propre référentiel).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Mapping, Protocol, Sequence

from app.modules.chef_de_dossier.contrat import (
    ECHEC,
    EN_COURS,
    FAIT,
    INDISPONIBLE,
    Contexte,
    Depense,
    Pas,
    Resultat,
)

VERSION_CONTRAT = "1.3.0"   # 1.3.0 (2026-12-22, M8) : `sujet_mots_max(genre)`, le plafond de mots propre au genre ; 1.1.0 (2026-12-12) : `Demande.sujet`, la recherche ciblée (M6 lot 4) ; 1.2.0 (2026-12-20) :
# le relevé du courrier (M4 rouvert, lot C) — une réponse rangée peut porter `courrier` (le dépôt qui l'a fait relancer)
# Les versions d'une réponse rangée que ce contrat relit : 1.1.0 n'a fait qu'AJOUTER un champ facultatif (le sujet,
# vide par défaut) ; une réponse 1.0.0 se relit telle quelle. Une version absente d'ici est refusée.
VERSIONS_LUES = ("1.0.0", "1.1.0", "1.2.0", "1.3.0")   # 1.2.0 n'ajoute qu'une clé facultative ; 1.3.0 ne change pas la réponse
NOM_DU_MODULE = "recueil"

# Qui signe ce que la collecte écrit chez M1 : la révision d'identité tirée d'un registre (#147).
# « documentation » n'est pas un rôle qui utilise les sources : elle ne les qualifie pas, elle range.
AUTEUR_DOCUMENTATION = "systeme:documentation"

# Statuts d'une demande lancée (la collecte est un travail suivi, #146).
LANCEE = "lancee"
REPONDUE = "repondue"
ECHOUEE = "echouee"
ESSAIS_PAR_DEMANDE = 2   # un échec d'infrastructure est relancé une fois, puis remonte


class DemandeRefusee(ValueError):
    """La demande elle-même est mal formée (genre inconnu, date illisible) : ce n'est pas une
    indisponibilité de la société, c'est une erreur de celui qui demande."""


@dataclass(frozen=True)
class Demande:
    """Ce qu'un module demande : un GENRE de document (au référentiel du module), pour un émetteur
    (identifiant maison), depuis une date pour les genres qui s'étendent dans le temps, ou à une
    adresse pour une page précise. `sujet` (contrat 1.1.0) : ce que le document doit traiter, en
    quelques mots (« Data Center », un nom de produit) — une recherche CIBLÉE, pour les seuls genres
    qui l'admettent ; vide : le genre seul."""
    genre: str
    emetteur: str
    depuis: str = ""
    adresse: str = ""
    sujet: str = ""

    @property
    def cle(self) -> str:
        base = f"{self.emetteur}|{self.genre}|{self.depuis}|{self.adresse}"
        return f"{base}|{self.sujet}" if self.sujet else base   # sans sujet : la clé d'avant 1.1.0


@dataclass(frozen=True)
class Provenance:
    """D'où vient un document. `adaptateur` : qui l'a trouvé ; `registre` : le registre officiel
    qui le tient (vide hors registre) ; `identifiant` : son numéro chez ce registre (ou son adresse) ;
    `partie` : la pièce du dépôt (le document principal, une pièce jointe) ; `publie_le` : date de
    publication (vide si la page ne la dit pas — jamais devinée) ; `faits_au` : date des faits
    couverts ; `remplace` : l'identifiant du document qu'il amende ; `mention` : ce qu'il faut savoir
    pour s'en servir (un prospectus qui tient lieu de comptes annuels)."""
    adaptateur: str
    adresse: str
    registre: str = ""
    identifiant: str = ""
    partie: str = ""
    publie_le: str = ""
    faits_au: str = ""
    remplace: str = ""
    mention: str = ""


@dataclass(frozen=True)
class Qualification:
    """Ce que M1 disait de l'adresse du document, pour la nature d'information du genre, AU JOUR de
    la collecte. Un document d'une source non admise est gardé, marqué, jamais présenté comme admis."""
    admise: bool
    niveau: str
    motif: str
    source: str = ""


@dataclass(frozen=True)
class Document:
    """Un document rangé : brut, jamais modifié, identifié par l'empreinte de son contenu."""
    empreinte: str
    emetteur: str
    genre: str
    provenance: Provenance
    type_media: str
    taille: int
    qualification: Qualification
    collecte_le: str


@dataclass(frozen=True)
class Indisponibilite:
    """Une demande à laquelle rien n'a répondu, avec sa raison (vocabulaire du référentiel) et les
    adaptateurs essayés, chacun avec ce qu'il a constaté."""
    genre: str
    emetteur: str
    raison: str
    detail: str
    essais: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Reponse:
    """La réponse à une demande : des documents, ou une indisponibilité — jamais les deux vides."""
    demande: Demande
    documents: tuple[Document, ...]
    indisponibilite: Indisponibilite | None
    depense: Depense
    collecte_le: str
    # L'acte qui vous revient pour que cette demande aboutisse (un homonyme au registre : #147).
    acte_attendu: str = ""
    # Ce que la consultation du registre a fait à la fiche (révision d'identité), s'il y a lieu.
    identite: Mapping[str, Any] = field(default_factory=dict)
    # Les sources essayées AVANT celle qui a répondu, et ce qu'elles ont dit (un PDF non lu sur le
    # site, trouvé ensuite sur le web) : la trace reste, même quand la demande aboutit.
    essais: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.documents and self.indisponibilite is None:
            raise ValueError("une réponse sans document nomme son indisponibilité")
        if self.documents and self.indisponibilite is not None:
            raise ValueError("une réponse qui rend des documents n'est pas indisponible")


@dataclass(frozen=True)
class Recueil:
    """L'objet de sortie du module : pour un émetteur, la dernière réponse à chacune de ses
    demandes, les demandes encore en cours, et la dépense de collecte."""
    emetteur: str
    reponses: tuple[Reponse, ...] = ()
    en_cours: tuple[Demande, ...] = ()
    depense: Depense = field(default_factory=Depense)
    version_contrat: str = VERSION_CONTRAT


# ── Le dépôt (interface ; en mémoire pour les contrôles) ────────────────────────────────────────

class Depot(Protocol):
    """Où le module range. Les documents et les réponses sont en AJOUT SEUL : un document ne se
    modifie pas, une réponse nouvelle s'ajoute à la précédente."""

    async def document(self, empreinte: str) -> Mapping[str, Any] | None: ...

    async def contenu(self, empreinte: str) -> bytes | None: ...

    async def ranger_document(self, fiche_document: Mapping[str, Any], contenu: bytes) -> bool: ...

    async def parties_rangees(self, emetteur: str, adaptateur: str, identifiant: str) -> Mapping[str, str]: ...

    async def ajouter_reponse(self, reponse: Mapping[str, Any]) -> None: ...

    async def reponses(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    async def travaux(self, emetteur: str | None = None) -> Sequence[Mapping[str, Any]]: ...

    async def ecrire_travail(self, travail: Mapping[str, Any]) -> None: ...

    async def sources_rencontrees(self) -> Sequence[Mapping[str, Any]]: ...

    async def noter_source_rencontree(self, ligne: Mapping[str, Any]) -> None: ...

    async def marquer_source(self, source: str, champs: Mapping[str, Any]) -> None: ...


class DepotMemoire:
    """Dépôt en mémoire : celui des contrôles et de la société fictive (aucune base)."""

    def __init__(self) -> None:
        self._documents: dict[str, dict[str, Any]] = {}
        self._contenus: dict[str, bytes] = {}
        self._reponses: list[dict[str, Any]] = []
        self._travaux: dict[str, dict[str, Any]] = {}
        self._sources: dict[str, dict[str, Any]] = {}

    async def document(self, empreinte: str) -> Mapping[str, Any] | None:
        d = self._documents.get(empreinte)
        return None if d is None else dict(d)

    async def contenu(self, empreinte: str) -> bytes | None:
        return self._contenus.get(empreinte)

    async def ranger_document(self, fiche_document: Mapping[str, Any], contenu: bytes) -> bool:
        e = fiche_document["empreinte"]
        if e in self._documents:
            return False            # déjà rangé : jamais réécrit
        self._documents[e] = dict(fiche_document)
        self._contenus[e] = bytes(contenu)
        return True

    async def parties_rangees(self, emetteur: str, adaptateur: str, identifiant: str) -> Mapping[str, str]:
        return {d["provenance"]["partie"]: e for e, d in self._documents.items()
                if identifiant and (d["emetteur"], d["provenance"]["adaptateur"],
                                    d["provenance"]["identifiant"]) == (emetteur, adaptateur, identifiant)}

    async def ajouter_reponse(self, reponse: Mapping[str, Any]) -> None:
        self._reponses.append(dict(reponse))

    async def reponses(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [dict(r) for r in self._reponses if r["demande"]["emetteur"] == emetteur]

    async def travaux(self, emetteur: str | None = None) -> Sequence[Mapping[str, Any]]:
        return [dict(t) for t in self._travaux.values()
                if emetteur is None or t["demande"]["emetteur"] == emetteur]

    async def ecrire_travail(self, travail: Mapping[str, Any]) -> None:
        self._travaux[travail["cle"]] = dict(travail)

    async def sources_rencontrees(self) -> Sequence[Mapping[str, Any]]:
        return [dict(s) for s in self._sources.values()]

    async def noter_source_rencontree(self, ligne: Mapping[str, Any]) -> None:
        anc = self._sources.get(ligne["source"])
        if anc is None:
            self._sources[ligne["source"]] = dict(ligne)
        else:  # une source déjà notée garde son état ; seules ses adresses s'ajoutent
            vues = list(dict.fromkeys(list(anc["adresses"]) + list(ligne["adresses"])))
            self._sources[ligne["source"]] = {**anc, "adresses": vues}

    async def marquer_source(self, source: str, champs: Mapping[str, Any]) -> None:
        self._sources[source] = {**self._sources[source], **dict(champs)}


def depot_base(connexion: Any) -> Depot:
    """Le dépôt en base (tables `recueil_*`, migration 064), sur une connexion que l'appelant
    possède (et dont il tient la transaction). Le module ne sait pas d'où vient la connexion."""
    from .depot_base import DepotBase
    return DepotBase(connexion)


# ── Ce que la collecte reçoit du dehors (injecté : les contrôles le simulent) ─────────────────

class Outils(Protocol):
    """Ce dont les adaptateurs ont besoin pour atteindre le monde. Réseau et moteur de recherche
    sont INJECTÉS : sur une société fictive, ils sont simulés, sans réseau ni dépense."""
    transport: Any
    moteur: Any


# L'évaluateur de sources (M1, #145) : un rôle distinct de celui qui collecte. Il reçoit la source
# et les adresses de publications rencontrées, rend l'`Evaluation` de M1 et ce qu'il a dépensé.
Evaluateur = Callable[[str, Sequence[str]], Awaitable[tuple[Any, Depense]]]


# ── LA lecture ──────────────────────────────────────────────────────────────────────────────

async def lire_recueil(depot: Depot, emetteur: str) -> Recueil:
    """LA fonction de lecture du contrat : la dernière réponse à chaque demande de cet émetteur,
    ses demandes en cours, et ce que sa collecte a dépensé."""
    from . import coeur
    return await coeur.lire_recueil(depot, emetteur)


async def lire_contenu(depot: Depot, empreinte: str) -> bytes:
    """Le contenu brut d'un document rangé, tel qu'il a été collecté. `KeyError` s'il n'existe pas."""
    brut = await depot.contenu(empreinte)
    if brut is None:
        raise KeyError(f"aucun document d'empreinte {empreinte}")
    return brut


# ── Les gestes ────────────────────────────────────────────────────────────────────────────────

async def collecter(demande: Demande, *, depot: Depot, emetteurs_depot: Any, outils: Outils,
                    le: str) -> Reponse:
    """Répond à une demande : interroge les adaptateurs qui savent ce genre, dans l'ordre du
    référentiel (le registre officiel, puis le site de l'émetteur, puis le web), range les documents
    trouvés, et rend la réponse. Ne lève jamais pour une société : une société sans numéro de
    registre, non cotée ou sans fiche reçoit une indisponibilité nommée."""
    from . import coeur
    return await coeur.collecter(demande, depot=depot, emetteurs_depot=emetteurs_depot, outils=outils, le=le)


async def traiter_les_travaux(*, depot: Depot, emetteurs_depot: Any, outils: Outils, le: str,
                              emetteur: str | None = None, seulement_courrier: bool = False) -> list[dict[str, Any]]:
    """La tâche de fond : répond à chaque demande lancée et pas encore répondue (une collecte
    interrompue reprend là ; ce qui est déjà rangé n'est pas recollecté). Rend une ligne par demande
    traitée. `seulement_courrier` (1.2.0) : les seuls travaux relancés par le courrier, par les seuls registres
    officiels (gratuits) — le courrier d'un dossier terminé."""
    from . import coeur
    return await coeur.traiter_les_travaux(depot=depot, emetteurs_depot=emetteurs_depot, outils=outils,
                                           le=le, emetteur=emetteur, seulement_courrier=seulement_courrier)


async def relever_le_courrier(*, depot: Depot, emetteurs_depot: Any, outils: Outils, emetteur: str,
                              le: str) -> list[dict[str, Any]]:
    """Le relevé du courrier (M4 rouvert, lot C ; référentiel `courrier`) : le dernier rapport périodique que le
    registre dit (lecture gratuite) ; s'il n'est pas rangé, les travaux déjà répondus des genres du courrier sont
    relancés, même clé, marqués de ce dépôt — une fois par dépôt. Rend ce que le passage dit (issue `relance`,
    `deja_range`, `non_range_apres_relance` ou la raison d'un registre injoignable)."""
    from . import coeur
    return await coeur.relever_le_courrier(depot=depot, emetteurs_depot=emetteurs_depot, outils=outils,
                                           emetteur=emetteur, le=le)


async def depots_depuis(*, emetteurs_depot: Any, outils: Outils, emetteur: str, depuis: str) -> dict[str, Any]:
    """Ce que la société a déposé à partir de cette date (rapports, annonces importantes, convocation), listé sans rien collecter ni payer (M11) : `registre` vide si aucun registre
    officiel ne liste les annonces de cette société, `panne` si celui qui les liste n'a pas répondu — jamais confondu avec « rien de nouveau ». Sans registre, `publications` : ce que ses pages de relations
    investisseurs proposent aujourd'hui, sans date (à l'appelant de reconnaître les nouvelles)."""
    from . import coeur
    return await coeur.depots_depuis(emetteurs_depot=emetteurs_depot, outils=outils, emetteur=emetteur, depuis=depuis)


async def rapport_precedent(*, emetteurs_depot: Any, outils: Outils, emetteur: str, depot: Mapping[str, str]) -> tuple[dict[str, str] | None, str]:
    """(le rapport périodique déposé juste avant celui-ci, ce qui a empêché de le savoir). None sans panne : ce dépôt n'est pas un rapport périodique, ou il est le premier."""
    from . import coeur
    return await coeur.rapport_precedent(emetteurs_depot=emetteurs_depot, outils=outils, emetteur=emetteur, depot=depot)


async def ouvrir_un_document(*, emetteurs_depot: Any, outils: Outils, emetteur: str, depot: Mapping[str, str]) -> dict[str, Any]:
    """Un dépôt ou une publication que `depots_depuis` a listé, ouvert pour être lu tout de suite : {parties : [{partie, contenu, type_media}], panne}. Rien n'est rangé au dossier (l'y faire entrer est une
    collecte, qui rouvrirait ce qui en dépend) ; gratuit."""
    from . import coeur
    return await coeur.ouvrir(emetteurs_depot=emetteurs_depot, outils=outils, emetteur=emetteur, depot=depot)


async def consensus_du_jour(*, emetteurs_depot: Any, outils: Outils, emetteur: str, le: str) -> tuple[dict[str, Any] | None, str]:
    """({fournisseur, lignes} tel que l'agrégateur gratuit le rend aujourd'hui, ce qui a manqué). Lu, RIEN n'est rangé : au dossier, il changerait chaque jour la clé du classeur et rouvrirait ce qui en dépend."""
    from . import coeur
    return await coeur.consensus_du_jour(emetteurs_depot=emetteurs_depot, outils=outils, emetteur=emetteur, le=le)


async def documents_du_courrier(depot: Depot, emetteur: str) -> dict[str, dict[str, str]]:
    """Les documents arrivés par le relevé du courrier (empreinte → courrier, genre, identifiant, dates) : ceux que
    la carte ne compte pas dans sa clé de relevé et qu'elle nomme à l'écran."""
    from . import coeur
    return await coeur.documents_du_courrier(depot, emetteur)


async def evaluer_les_sources_rencontrees(*, depot: Depot, emetteurs_depot: Any, evaluateur: Evaluateur,
                                          le: str, emetteur: str | None = None) -> list[dict[str, Any]]:
    """Présente à l'évaluateur chaque source inconnue rencontrée en collectant, et range son jugement
    chez M1 (admise au seuil, en suspens dessous). La collecte n'attend pas ce verdict. `emetteur` :
    seulement les sources rencontrées pour ce dossier (un dossier en pause ne paie rien)."""
    from . import coeur
    return await coeur.evaluer_les_sources_rencontrees(depot=depot, emetteurs_depot=emetteurs_depot,
                                                       evaluateur=evaluateur, le=le, emetteur=emetteur)


def sujet_mots_max(genre: str) -> int | None:
    """Le nombre de mots au plus d'un sujet de recherche pour ce genre, ou None s'il n'a pas de plafond (contrat
    1.3.0 : le plafond vient du site, où un lien retenu porte tous les mots du sujet ; un genre cherché sur le web
    ouvert seulement n'en a pas). Un module qui forme des sujets le lit ici ; un genre inconnu lève KeyError."""
    from .coeur import referentiel
    plafond = referentiel()["genres"][genre].get("sujet_mots_max")
    return None if plafond is None else int(plafond)


def genres() -> dict[str, dict[str, Any]]:
    """Le vocabulaire des demandes : chaque genre de document, son libellé, son étendue (« dernier »,
    « depuis » une date, « adresse ») et la nature d'information que M1 qualifie pour lui. C'est le
    vocabulaire dans lequel un module déclare ses besoins (M3 §2) ; une copie, jamais le référentiel."""
    from . import coeur
    return {nom: dict(g) for nom, g in coeur.referentiel()["genres"].items()}


async def vue_ecran(depot: Depot, emetteur: str) -> dict[str, Any]:
    """Ce que l'écran montre pour un émetteur : demandes, documents (origine, qualification, date),
    indisponibilités et leur raison, dépense. Aucun module ne s'appuie sur cette vue."""
    from . import coeur
    return await coeur.vue_ecran(depot, emetteur)


# ── Le pas déclaré au chef de dossier (charte, point 8 ; #146) ─────────────────────────────────

@dataclass
class Envoi:
    """Ce que le pas a décidé pendant un passage du chef de dossier et que l'appelant range ensuite,
    dans la même transaction que l'état du dossier : les demandes à lancer, et la dépense de
    collecte désormais déclarée au chef de dossier. Le pas lui-même n'écrit rien."""
    a_lancer: list[Demande] = field(default_factory=list)
    declare: dict[str, Depense] = field(default_factory=dict)
    actes_traites: dict[str, int] = field(default_factory=dict)
    # Le pas d'évaluation des sources : sources à représenter à l'évaluateur, dépense déclarée.
    sources_a_relancer: list[str] = field(default_factory=list)
    declare_sources: dict[str, Depense] = field(default_factory=dict)


@dataclass(frozen=True)
class VueTravaux:
    """Ce que les pas savent des travaux de collecte et des sources rencontrées au début du passage
    (lu par l'appelant)."""
    travaux: Mapping[str, Mapping[str, Any]]
    sources: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)


async def vue_travaux(depot: Depot, emetteur: str) -> VueTravaux:
    return VueTravaux({t["cle"]: t for t in await depot.travaux(emetteur)},
                      {s["source"]: s for s in await depot.sources_rencontrees() if s["emetteur"] == emetteur})


async def ranger_envoi(depot: Depot, envoi: Envoi) -> None:
    """Range ce que le pas a décidé : lance les demandes, note la dépense déclarée."""
    from . import coeur
    await coeur.ranger_envoi(depot, envoi)


def pas_collecte(nom: str, demandes: Sequence[Demande], vue: VueTravaux, envoi: Envoi, *,
                 apres: tuple[str, ...] = (), cout_estime_usd: float = 0.0) -> Pas:
    """Le pas de collecte d'un dossier. À son lancement il demande les documents (rangés dans
    `envoi`) et rend « en cours » ; le chef de dossier le suit à chaque passage jusqu'à ce que toutes
    les demandes aient répondu : « fait », ou « indisponible » si l'une au moins n'a rien rendu (la
    réserve dit lesquelles et pourquoi). Chaque passage déclare la dépense de collecte nouvelle."""
    from . import coeur
    return coeur.pas_collecte(nom, demandes, vue, envoi, apres=apres, cout_estime_usd=cout_estime_usd)


@dataclass(frozen=True)
class Suivi:
    """Où en sont des demandes faites AU FIL du dossier par un module consommateur (M3 §2, 1 bis) :
    celles mises dans l'envoi à ce passage, celles qui attendent leur réponse, celles en échec, celles
    auxquelles rien n'a répondu (avec la raison), les actes qui vous reviennent, et la dépense de
    collecte nouvelle, déclarée dans l'envoi. Le module qui demande en fait l'issue de SON pas."""
    lancees: tuple[Demande, ...] = ()
    attendues: tuple[Demande, ...] = ()
    echouees: tuple[tuple[Demande, str], ...] = ()
    indisponibles: tuple[tuple[Demande, str], ...] = ()
    actes: tuple[str, ...] = ()
    depense: Depense = field(default_factory=Depense)


def suivre_demandes(demandes: Sequence[Demande], vue: VueTravaux, envoi: Envoi, *,
                    relancer_echouees: bool) -> Suivi:
    """Le suivi de demandes faites au fil du dossier : une demande jamais lancée l'est (dans `envoi`) ;
    une demande en échec l'est de nouveau si `relancer_echouees` (l'exécution du pas ; son suivi, non :
    l'échec remonte, et le chef de dossier relance le pas une fois) ; une même demande (même clé)
    n'est jamais collectée deux fois. Pur : le pas n'écrit rien, l'appelant range l'envoi."""
    from . import coeur
    return coeur.suivre_demandes(demandes, vue, envoi, relancer_echouees=relancer_echouees)


def pas_evaluation(nom: str, emetteur: str, vue: VueTravaux, envoi: Envoi, *, apres: tuple[str, ...] = (),
                   cout_estime_usd: float = 0.0) -> Pas:
    """Le pas qui suit l'évaluation des sources inconnues que la collecte de ce dossier a
    rencontrées. Personne n'a à en dépendre : le dossier avance pendant que l'évaluateur juge (#145,
    #146). Il reste « en cours » tant qu'une source attend son jugement, déclare ce que l'évaluateur
    a coûté, et échoue (motif nommé) quand l'évaluateur a planté deux fois sur une source."""
    from . import coeur
    return coeur.pas_evaluation(nom, emetteur, vue, envoi, apres=apres, cout_estime_usd=cout_estime_usd)


# ── Les outils réels (le déclencheur les construit ; les contrôles les simulent) ─────────────────

@dataclass(frozen=True)
class OutilsReels:
    transport: Any
    moteur: Any
    adaptateurs: tuple = ()   # vide : les adaptateurs construits sans clef (`adaptateurs.tous()`)


def outils_reels(*, clef_moteur: str, clef_agregateur: str = "") -> OutilsReels:
    """Le réseau réel, le moteur de recherche réel et les adaptateurs (celui de l'agrégateur avec sa clef, M7 lot 7).
    Les clefs viennent de l'appelant (la configuration du service) : le module n'en lit aucune."""
    from .adaptateurs import tous
    from .adaptateurs.exa import MoteurExa
    from .adaptateurs.transport import TransportReel
    transport = TransportReel()
    return OutilsReels(transport=transport, moteur=MoteurExa(transport, clef_moteur),
                       adaptateurs=tuple(tous(clef_agregateur=clef_agregateur)))


def evaluateur_reel(outils: OutilsReels, *, clef_modele: str) -> Evaluateur:
    """L'évaluateur réel des sources inconnues : il lit les publications par les outils donnés et
    juge par le modèle écrit à son référentiel (`evaluateur.json`)."""
    from .adaptateurs.deepinfra import ModeleDeepInfra
    from .evaluateur import EvaluateurDeSources
    return EvaluateurDeSources(transport=outils.transport, moteur=outils.moteur,
                               modele=ModeleDeepInfra(outils.transport, clef_modele))


def modele_reel(outils: OutilsReels, *, clef_modele: str) -> Any:
    """Le modèle réel (DeepInfra), seul : un objet JSON et ce qu'il a coûté (`completer`). Prêté aux modules
    qui lisent des textes par un modèle (les filtres de M5) : une seule façon d'appeler le fournisseur, de
    reprendre une erreur passagère et de compter la dépense. Échec : `ModeleEnEchec`, avec sa dépense."""
    from .adaptateurs.deepinfra import ModeleDeepInfra
    return ModeleDeepInfra(outils.transport, clef_modele)


__all__ = [
    "pas_evaluation", "sujet_mots_max", "OutilsReels", "outils_reels", "evaluateur_reel", "modele_reel", "genres",
    "VERSION_CONTRAT", "VERSIONS_LUES", "Demande", "Provenance", "Qualification", "Document", "Indisponibilite",
    "Reponse", "Recueil", "Depot", "DepotMemoire", "depot_base", "lire_recueil", "lire_contenu", "collecter",
    "traiter_les_travaux", "relever_le_courrier", "depots_depuis", "ouvrir_un_document", "rapport_precedent", "consensus_du_jour", "documents_du_courrier", "evaluer_les_sources_rencontrees", "vue_ecran", "pas_collecte", "Envoi",
    "VueTravaux", "vue_travaux", "ranger_envoi", "DemandeRefusee", "Contexte", "Resultat", "FAIT",
    "INDISPONIBLE", "EN_COURS", "ECHEC",
]
