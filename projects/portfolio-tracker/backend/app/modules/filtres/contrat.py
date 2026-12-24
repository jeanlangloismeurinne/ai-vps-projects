"""Contrat du module « Filtres » (M5) — l'objet de sortie versionné et sa fonction de lecture.

*Ce que ferait un vrai fonds* : avant d'engager l'analyste, le gérant passe une demi-heure de tri — la
société tient-elle sans lever d'argent, doit-elle plus qu'elle ne peut rembourser, ses prêteurs lui
lient-ils les mains, qui décide, est-ce un métier que nous savons juger ? Chaque réponse inquiétante est
notée avec sa pièce et remontée au gérant. Le tri n'arrête jamais un dossier tout seul.

Dossier d'ouverture, arbitrages et acceptation (F1-F12) : `roadmap/archive/V3-M5-filtres.md`.
Seul fichier du module qu'un autre module, l'ancien code ou l'API a le droit d'importer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Protocol, Sequence

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.comptes import contrat as m4

VERSION_CONTRAT = "1.3.0"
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
    signe: str = "$"                  # la monnaie des montants (1.3.0)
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


# ── Le dossier (lot 3, 2026-12-11) : besoins, versions classées, lecture rangée, geste du gérant ─────────

GESTE_CONTINUER = "continuer"
GESTE_ARRETER = "arreter"
GESTES = (GESTE_CONTINUER, GESTE_ARRETER)
AUTEUR_SYSTEME = "systeme"


class GesteRefuse(ValueError):
    """Un geste du gérant mal formé (geste inconnu, sans auteur, sans motif, signé du système) ou sans
    filtres établis sur lesquels il porterait."""


@dataclass(frozen=True)
class DemandeDesFiltres:
    """Ce que les filtres demandent à la collecte (genre de M2), au fil de leur pas : `depuis` vide pour un
    genre « dernier », la clôture de M4 sinon ; `filtres` : ceux que la pièce nourrit ; `motif` : pourquoi."""
    genre: str
    depuis: str
    filtres: tuple[str, ...]
    motif: str


@dataclass(frozen=True)
class Version:
    """Une version classée des filtres d'un émetteur (ajout seul) : établie le, empreinte (JSON canonique)."""
    emetteur: str
    empreinte: str
    etabli_le: str
    filtres: Filtres


@dataclass(frozen=True)
class LectureRangee:
    """Une lecture des textes rangée avec sa dépense. `cle` : les documents lus par M3 et la méthode de
    lecture (section `lecture` du référentiel) — une lecture ne se refait que si l'un des deux change."""
    rang: int
    emetteur: str
    cle: str
    le: str
    lectures: Lectures

    def en_echec(self) -> tuple[str, ...]:
        return tuple(f"{s.sujet} : {s.raison}" for s in self.lectures.sujets if s.statut == EN_ECHEC)


@dataclass(frozen=True)
class Geste:
    """Le geste du gérant sur les filtres : continuer ou arrêter, daté, motivé, signé, avec l'empreinte de
    la version qu'il a vue. Jamais pris par le système. Le plus récent est en vigueur."""
    emetteur: str
    geste: str
    auteur: str
    motif: str
    le: str
    version: str


@dataclass(frozen=True)
class VueFiltres:
    """Ce que le pas des filtres sait à ce passage (calculé par l'appelant, avant le pas) : la version qui
    fait foi, les demandes, si la lecture est à jour, ce qui l'attend ou l'a fait échouer, et la dépense de
    lecture que le chef de dossier ne connaît pas encore."""
    emetteur: str
    version: Version | None = None
    demandes: tuple[DemandeDesFiltres, ...] = ()
    lecture_a_jour: bool = False
    attente: str = ""
    sans_modele: bool = False       # la lecture attend un passage qui a reçu un modèle (une panne du passage)
    echec_lecture: str = ""
    a_declarer: tuple[tuple[int, Depense], ...] = ()     # (rang de la lecture rangée, sa dépense)
    erreur: str = ""


@dataclass
class EnvoiFiltres:
    """Ce que le pas a déclaré au chef de dossier : rangé avec l'état du dossier (même transaction).
    L'automate peut rejouer un pas en échec dans le même passage : une lecture n'est déclarée qu'une fois
    par envoi, et l'échec d'une lecture n'est rendu qu'une fois (`echec_signale`) — la relire demande un
    passage de plus."""
    emetteur: str
    declarees: list[int] = field(default_factory=list)
    echec_signale: bool = False


class Depot(Protocol):
    """Le rangement des filtres (tables `filtres_*`, migration 067) : tout en ajout seul."""

    async def ranger_lecture(self, ligne: Mapping[str, Any]) -> int: ...

    async def lectures_rangees(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    async def lecture_rangee(self, emetteur: str, rang: int) -> Mapping[str, Any] | None: ...

    async def declarer(self, emetteur: str, rangs: Sequence[int]) -> None: ...

    async def declarees(self, emetteur: str) -> set[int]: ...

    async def ranger_version(self, ligne: Mapping[str, Any]) -> None: ...

    async def versions(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    async def version(self, emetteur: str, rang: int) -> Mapping[str, Any] | None: ...

    async def ajouter_geste(self, ligne: Mapping[str, Any]) -> None: ...

    async def gestes(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...


class DepotMemoire:
    """Le même rangement en mémoire (contrôles ; passage sans base). Ajout seul, ordre d'arrivée."""

    def __init__(self) -> None:
        self.lignes: dict[str, list[dict[str, Any]]] = {"lectures": [], "declarations": [], "versions": [],
                                                          "gestes": []}

    def _ajouter(self, table: str, ligne: Mapping[str, Any]) -> int:
        import json
        rang = sum(len(v) for v in self.lignes.values()) + 1
        self.lignes[table].append({"rang": rang, **json.loads(json.dumps(dict(ligne)))})
        return rang

    def _de(self, table: str, emetteur: str) -> list[dict[str, Any]]:
        return [l for l in self.lignes[table] if l["emetteur"] == emetteur]

    async def ranger_lecture(self, ligne: Mapping[str, Any]) -> int:
        return self._ajouter("lectures", ligne)

    async def lectures_rangees(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{"rang": l["rang"], "cle": l["cle"], "le": l["le"]} for l in self._de("lectures", emetteur)]

    async def lecture_rangee(self, emetteur: str, rang: int) -> Mapping[str, Any] | None:
        for l in self._de("lectures", emetteur):
            if l["rang"] == rang:
                return {k: v for k, v in l.items() if k != "rang"}
        return None

    async def declarer(self, emetteur: str, rangs: Sequence[int]) -> None:
        for r in rangs:
            self._ajouter("declarations", {"emetteur": emetteur, "lecture": int(r)})

    async def declarees(self, emetteur: str) -> set[int]:
        return {l["lecture"] for l in self._de("declarations", emetteur)}

    async def ranger_version(self, ligne: Mapping[str, Any]) -> None:
        self._ajouter("versions", ligne)

    async def versions(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{"rang": l["rang"], "empreinte": l["empreinte"], "etabli_le": l["etabli_le"]}
                for l in self._de("versions", emetteur)]

    async def version(self, emetteur: str, rang: int) -> Mapping[str, Any] | None:
        for l in self._de("versions", emetteur):
            if l["rang"] == rang:
                return {k: v for k, v in l.items() if k != "rang"}
        return None

    async def ajouter_geste(self, ligne: Mapping[str, Any]) -> None:
        self._ajouter("gestes", ligne)

    async def gestes(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{k: v for k, v in l.items() if k != "rang"} for l in self._de("gestes", emetteur)]


def depot_base(connexion: Any) -> Depot:
    """Le rangement en base sur une connexion que l'appelant possède (migration 067)."""
    from .depot_base import DepotBase
    return DepotBase(connexion)


def demandes_du_dossier(comptes: m4.Comptes) -> tuple[DemandeDesFiltres, ...]:
    """Ce que les filtres demandent à la collecte au vu des comptes de M4 (pur) : chaque demande du
    référentiel ; « depuis la clôture » prend la clôture de M4, et se tait sans clôture connue."""
    from . import dossier
    return dossier.demandes_du_dossier(comptes)


async def etablir_au_dossier(depot: Depot, *, comptes: m4.Comptes | None, connaissance: Any, vue_recueil: Any,
                             emetteur: str, specialite: str, modele: Modele | None, le: str, lecture_permise: bool,
                             echecs: int) -> VueFiltres:
    """Les filtres d'un émetteur à ce passage : la lecture des textes faite (payante, rangée avec sa dépense)
    seulement si elle est permise (pas encore faite par le pas, dossier hors pause), si les demandes des
    filtres sont réglées, et si les documents lus ou la méthode ont changé depuis la dernière ; après un
    échec, refaite tant que le pas n'a pas échoué deux fois. Puis les filtres établis (gratuit) et classés
    s'ils diffèrent de la dernière version (ajout seul)."""
    from . import dossier
    return await dossier.etablir_au_dossier(depot, comptes=comptes, connaissance=connaissance,
                                            vue_recueil=vue_recueil, emetteur=emetteur, specialite=specialite,
                                            modele=modele, le=le, lecture_permise=lecture_permise, echecs=echecs)


def pas_filtres(nom: str, emetteur: str, vue: VueFiltres | None, vue_recueil: Any, envoi: Any,
                envoi_filtres: EnvoiFiltres, *, apres: tuple[str, ...] = ()) -> Any:
    """Le pas des filtres déclaré au chef de dossier : il demande ses pièces au fil du dossier, attend la
    lecture, déclare la dépense de lecture une fois, et rend les filtres (« indisponible » quand un filtre
    n'a pas pu être examiné, la raison dite). Aucun niveau ne l'arrête (question 2 → b)."""
    from . import dossier
    return dossier.pas_filtres(nom, emetteur, vue, vue_recueil, envoi, envoi_filtres, apres=apres)


async def ranger_envoi(depot: Depot, envoi: EnvoiFiltres) -> None:
    """Range ce que le pas a déclaré (à appeler dans la transaction qui range l'état du dossier)."""
    if envoi.declarees:
        await depot.declarer(envoi.emetteur, sorted(set(envoi.declarees)))


async def lire_filtres_classes(depot: Depot, emetteur: str) -> Version | None:
    """La version des filtres qui fait foi (la dernière classée), relue à l'identique."""
    from . import rangement
    return await rangement.derniere_version(depot, emetteur)


async def enregistrer_geste(depot: Depot, emetteur: str, *, geste: str, auteur: str, motif: str, le: str) -> Geste:
    """Votre geste sur les filtres (continuer ou arrêter), rangé avec la version que vous avez vue."""
    from . import rangement
    return await rangement.enregistrer_geste(depot, emetteur, geste=geste, auteur=auteur, motif=motif, le=le)


async def geste_en_vigueur(depot: Depot, emetteur: str) -> Geste | None:
    from . import rangement
    return await rangement.geste_en_vigueur(depot, emetteur)


async def arrete(depot: Depot, emetteur: str) -> Geste | None:
    """Le geste « arrêter » en vigueur, ou rien : seul ce geste arrête le dossier (F7)."""
    g = await geste_en_vigueur(depot, emetteur)
    return g if g is not None and g.geste == GESTE_ARRETER else None


async def vue_ecran(depot: Depot, emetteur: str) -> dict[str, Any]:
    """Ce que l'écran montre (lot 4) : la version qui fait foi, l'historique des versions, les gestes."""
    from . import rangement
    return await rangement.vue_ecran(depot, emetteur)
