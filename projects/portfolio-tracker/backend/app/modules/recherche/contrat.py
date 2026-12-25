"""Contrat du module « Enquête » (M8, `recherche`) : chiffrer le classeur d'une société, faits en main.

*Ce que ferait un vrai fonds* : l'analyste lit le dossier et note, choisit le calcul que ses notes permettent, cherche ce qui manque, déroule cinq ans, puis remet au
directeur de la recherche les quelques jugements qui font la valeur. Celui-ci corrige et signe ; rien n'entre au classeur sans lui.

- `trajectoire` : une ligne vendue ; `juger_la_societe` : coûts, impôt, dilution, long terme ; `developper` : les produits à venir.
- `ranger_*`, `estimations`, `hypotheses` : ce qui est rangé, et ce qui ne vaut plus ; `derniere_estimation`, `derniers_jugements` : de quoi réviser.
- `page_de_synthese`, `donner_accord` : ce que vous relisez, corrigez, signez.
- `travailler`, `vue_au_dossier`, `pas_enquete` : le travail de fond et son pas au chef de dossier.

Dossier : `roadmap/V3/M8-recherche-ciblee.md`. Architecture : `ARCHITECTURE.md`. Seul fichier que les autres modules, l'API et la tâche planifiée importent.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from app.modules.classeur import contrat as m7
from app.modules.recueil import contrat as m2

VERSION_CONTRAT = "2.2.0"   # 2.2.0 (2026-12-25) : `classeur_complete`, les trimestres publiés en texte ; 2.1.0 (2026-12-24) : `plan_chiffre`, pour M9 ; 2.0.0 (2026-12-24) : les lots 1 à 4b retirés (fiches, lecture case par case, décomposition ; étiquette `savepoint/m8-avant-tri`) ; 1.x : `git log`
NOM_DU_MODULE = "recherche"


# ── Le rang d'une source (arbitrage n° 4 du 2026-12-22) ─────────────────────────────────────────────
SOCIETE = "societe"              # ce que la société affirme sous sa responsabilité (dépôts, présentations, appels)
TIERS_PUBLIE = "tiers_publie"    # concurrents et clients, sous leur responsabilité
CABINET_CITE = "cabinet_cite"    # presse ou dépôt citant un cabinet d'études : cabinet et date obligatoires
RANGS_DE_SOURCE = (SOCIETE, TIERS_PUBLIE, CABINET_CITE)


@dataclass(frozen=True)
class Piece:
    """D'où vient une valeur : le document (empreinte de M3 ou adresse), l'extrait cité mot pour mot, le rang de la
    source, sa date ; pour un chiffre de cabinet, le cabinet nommé."""
    document: str
    extrait: str
    rang: str
    date: str = ""
    cabinet: str = ""
    periode: str = ""        # lot 2 : la période que la source attribue au chiffre (dite par elle, jamais devinée)


@dataclass(frozen=True)
class Perimetre:
    """Ce qu'un passage chiffre : `dans`, par poids décroissant ; `hors`, laissé à la tendance ; `en_attente`, les lignes pas encore vendues ; la part
    du chiffre d'affaires couverte ; pourquoi chaque hypothèse est retenue."""
    dans: tuple[m7.Commande, ...]
    hors: tuple[m7.Commande, ...]
    en_attente: tuple[m7.Commande, ...]
    couverture: float
    motifs: Mapping[tuple[tuple[str, str], str], str]


class ReferentielInvalide(Exception):
    pass


# ── La lecture des documents ───────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class DocumentMontre:
    """Un document de la chemise : son identifiant dans le message (D1…), sa lecture par M3, sa taille."""
    id: str
    empreinte: str
    lecteur: str
    genre: str
    publie_le: str
    adresse: str
    lignes: int
    caracteres: int


@dataclass(frozen=True)
class Chemise:
    """Ce que la lecture montre au modèle : des documents ENTIERS (jamais coupés), les derniers de chaque genre
    d'abord ; chaque document omis est nommé avec son motif (plafond, source non admise). `texte` : le début du
    message, le même pour toutes les lectures d'un passage."""
    documents: tuple[DocumentMontre, ...]
    omis: tuple[tuple[str, str, str], ...]      # (empreinte, adresse, motif)
    texte: str


def referentiel() -> dict[str, Any]:
    from app.modules.recherche import coeur
    return coeur.referentiel()


def perimetre(classeur: m7.Classeur, *, referentiel_: Mapping[str, Any] | None = None) -> Perimetre:
    """Le périmètre d'un passage sur la commande du classeur."""
    from app.modules.recherche import coeur
    return coeur.perimetre(classeur, ref=referentiel_)


async def chemise(depot_connaissance: Any, *, emetteur: str, fiche_emetteur: Any = None,
                  referentiel_: Mapping[str, Any] | None = None) -> Chemise:
    """La chemise d'un passage (gratuite) : les documents lus par M3, d'une source admise par la fiche de l'émetteur,
    en entier, sous le plafond du référentiel."""
    from app.modules.recherche import dossier
    return await dossier.chemise(depot_connaissance, emetteur=emetteur, fiche_emetteur=fiche_emetteur,
                                 ref=referentiel_)


@dataclass(frozen=True)
class DemandeAuDehors:
    """Une recherche portée à la collecte (M2) : son genre, ses mots, la date au-delà de laquelle une publication est trop ancienne."""
    genre: str
    sujet: str
    depuis: str

    def demande(self, emetteur: str) -> m2.Demande:
        return m2.Demande(genre=self.genre, emetteur=emetteur, depuis=self.depuis, sujet=self.sujet)


# ── L'enquête sur une ligne (2026-12-23) ────────────────────────────────────────────────────────────
def moyens_reels(**kw: Any) -> Any:
    """Le modèle, les documents et la collecte réels (dépôts de M1, M2, M3 sur la connexion de l'appelant, qui valide ou annule)."""
    from app.modules.recherche import releve
    return releve.MoyensReels(**kw)


async def enqueter(classeur: m7.Classeur, *, emetteur: str, ligne: tuple[str, str], colonne: str, raison_sociale: str, moyens: Any, carnet: Any, le: str,
                   plafond_usd: float | None = None, au_dehors: bool = True, choix: Sequence[Any] = (), precedent: Any = None) -> Any:
    """Le chiffre d'affaires d'une ligne sur une année à venir : dossier, carnet, calcul, recherche de ce qui manque ; rend une
    `Enquete` (estimation ou motifs, signaux, recherches faites et évitées, dépense). `au_dehors` faux : aucune recherche payée."""
    from app.modules.recherche import releve
    return await releve.enqueter(classeur, emetteur=emetteur, ligne=ligne, colonne=colonne, raison_sociale=raison_sociale, moyens=moyens, carnet=carnet,
                                 le=le, plafond_usd=plafond_usd, au_dehors=au_dehors, choix=choix, precedent=precedent)


async def trajectoire(classeur: m7.Classeur, *, emetteur: str, ligne: tuple[str, str], colonnes: Sequence[str], plafond_usd: float, **kw: Any) -> Any:
    """Le chiffre d'affaires d'une ligne pour chaque année détaillée du classeur (`enqueter`, année par année, même carnet, plafond commun)."""
    from app.modules.recherche import releve
    return await releve.trajectoire(classeur, emetteur=emetteur, ligne=ligne, colonnes=colonnes, plafond_usd=plafond_usd, **kw)


# ── Ranger, relire, accepter (étape 2b, 2026-12-23 ; migration 078) ─────────────────────────────────
def groupe_publie(classeur: m7.Classeur, ligne: tuple[str, str]) -> Any:
    """L'activité publiée dont cette ligne est une part non publiée (parent, parts, montant du dernier exercice) ; None si la ligne se chiffre par elle-même."""
    from . import partage
    return partage.groupe(classeur, ligne)


async def partager(classeur: m7.Classeur, **kw: Any) -> Any:
    """Les lignes non publiées d'une activité publiée, toutes ensemble : (contenus à ranger, modèle, web). Payant (≈ 0,02 $, plus une recherche)."""
    from . import partage
    return await partage.partager(classeur, **kw)


async def ranger_partage(depot: Any, parts: Any, *, emetteur: str, le: str, usd: float) -> list[int | None]:
    from . import partage
    return await partage.ranger(depot, parts, emetteur=emetteur, le=le, usd=usd)


def depot_des_estimations(connexion: Any = None) -> Any:
    """Le rangement des estimations : en base sur la connexion de l'appelant, en mémoire sans connexion."""
    from app.modules.recherche import rangement
    return rangement.DepotMemoire() if connexion is None else rangement.DepotBase(connexion)


async def ranger_estimation(depot: Any, classeur: m7.Classeur, trajectoire_: Any, *, emetteur: str, ligne: tuple[str, str], le: str) -> int | None:
    from app.modules.recherche import rangement
    return await rangement.ranger(depot, classeur, trajectoire_, emetteur=emetteur, ligne=ligne, le=le)


async def estimations(depot: Any, carnet: Any, classeur: m7.Classeur, emetteur: str) -> tuple[Any, ...]:
    """La dernière estimation de chaque ligne et son état (`en_vigueur`, ou `perimee` et pourquoi)."""
    from app.modules.recherche import rangement
    return await rangement.lire(depot, carnet, classeur, emetteur)


def gestes_d_une_estimation(estimation: Any) -> list[dict[str, Any]]:
    """Ce que votre accord jouerait au classeur : pour l'aperçu, rien d'écrit."""
    from app.modules.recherche import rangement
    return rangement.gestes(estimation)


async def accepter_estimation(estimation: Any, *, classeurs: Any, vue: Any, classeur: str, auteur: str, le: str) -> tuple[Any, ...]:
    """Votre accord : l'estimation entre au classeur par les gestes de M7, chacun annulable."""
    from app.modules.recherche import rangement
    return await rangement.accepter(estimation, classeurs=classeurs, vue=vue, classeur=classeur, auteur=auteur, le=le)


# ── Les coûts, la société et le long terme (étape 3, 2026-12-23 ; migration 079) ────────────────────
def depot_des_hypotheses(connexion: Any = None) -> Any:
    from app.modules.recherche import rangement
    return rangement.DepotMemoire() if connexion is None else rangement.DepotBase(connexion, "enquete_hypotheses")


async def juger_la_societe(classeur: m7.Classeur, **kw: Any) -> Any:
    """Toutes les hypothèses de coût et de société commandées, et la croissance de long terme des lignes vendues, jugées ensemble."""
    from app.modules.recherche import releve
    return await releve.juger_la_societe(classeur, **kw)


async def ranger_hypotheses(depot: Any, classeur: m7.Classeur, societe_: Any, *, emetteur: str, le: str) -> int | None:
    from app.modules.recherche import rangement
    return await rangement.ranger_hypotheses(depot, classeur, societe_, emetteur=emetteur, le=le)


async def hypotheses(depot: Any, carnet: Any, classeur: m7.Classeur, emetteur: str, estimations_: Sequence[Any] = (), genre: str = "societe") -> Any:
    """Le dernier jugement d'ensemble et son état ; s'accepte comme une estimation (`gestes_d_une_estimation`, `accepter_estimation`)."""
    from app.modules.recherche import rangement
    return await rangement.lire_hypotheses(depot, carnet, classeur, emetteur, estimations_, genre)


# ── Les lignes pas encore vendues (étape 4, 2026-12-23) ─────────────────────────────────────────────
async def developper(classeur: m7.Classeur, **kw: Any) -> Any:
    """Calendrier et probabilité de chaque ligne en développement, puis ses ventes au pic, supposé approuvée."""
    from app.modules.recherche import releve
    return await releve.developper(classeur, **kw)


async def ranger_developpement(depot: Any, classeur: m7.Classeur, developpement_: Any, *, emetteur: str, le: str) -> int | None:
    """Range au même endroit que les hypothèses de société, sous le genre `developpement` ; s'accepte de la même façon."""
    from app.modules.recherche import rangement
    return await rangement.ranger_developpement(depot, classeur, developpement_, emetteur=emetteur, le=le)


# ── La page de synthèse (étape 5, 2026-12-24) ───────────────────────────────────────────────────────
async def classeur_complete(depot_carnet: Any, classeur: m7.Classeur, emetteur: str, *, le: str) -> m7.Classeur:
    """Le classeur tel que l'enquête le lit : avec les ventes de l'exercice en cours que la société n'a publiées qu'en texte, quand l'addition les prouve."""
    from app.modules.carnet import contrat as CN
    from app.modules.recherche import publies
    return publies.completer(classeur, await CN.lire(depot_carnet, emetteur, le=le))


def depots_de_la_page(connexion: Any) -> Any:
    from app.modules.carnet import contrat as CN
    from app.modules.recherche import page
    return page.Depots(depot_des_estimations(connexion), depot_des_hypotheses(connexion), CN.depot_base(connexion), m7.depot_base(connexion))


async def page_de_synthese(depots: Any, vue: m7.VueClasseur, *, le: str, cle: str = "", corrections: Sequence[Any] = ()) -> dict[str, Any]:
    """Ce que vous relisez avant votre accord (année à venir, cinq jugements, exceptions, sondage) ; avec des corrections, l'aperçu. Rien d'écrit."""
    from app.modules.recherche import page
    return await page.montrer(depots, vue, le=le, cle_=cle, corrections=corrections)


async def pages_corrigees(depots: Any, vue: m7.VueClasseur, jeux: Sequence[Sequence[Any]], *, le: str) -> list[dict[str, Any] | None]:
    """La même page sous plusieurs jeux de corrections (M9, si la thèse est fausse) ; None pour un jeu qui ne s'applique plus. Rien d'écrit."""
    from app.modules.recherche import page
    return await page.refaire(depots, vue, jeux, le=le)


async def plan_chiffre(depots: Any, vue: m7.VueClasseur, *, le: str) -> dict[str, Any] | None:
    """Ventes et coûts de chaque année, trésorerie, actions : ce que M9 éprouve d'ensemble. None tant que des chiffres manquent."""
    from app.modules.recherche import page
    d = await page.ouvrir(depots, vue, le=le)
    return page.plan(d) if d is not None else None


async def matiere_a_eprouver(depots: Any, vue: m7.VueClasseur, *, le: str) -> dict[str, Any] | None:
    """Les cases estimées, les faits en vigueur et ce que chaque passage avait vu (M9, lot 2)."""
    from app.modules.recherche import page
    d = await page.ouvrir(depots, vue, le=le)
    return page.matiere(d) if d is not None else None


async def donner_accord(depots: Any, vue: m7.VueClasseur, *, cle: str, corrections: Sequence[Any] = (), auteur: str, le: str) -> int:
    """Votre accord pour la société, corrections comprises ; rend le nombre de chiffres entrés au classeur. Dans une transaction."""
    from app.modules.recherche import page
    return await page.signer(depots, vue, cle_=cle, corrections=corrections, auteur=auteur, le=le)


def accord_refuse() -> type[Exception]:
    """L'erreur d'une page, d'une correction ou d'un accord refusé ; son message se montre tel quel."""
    from app.modules.recherche import rangement
    return rangement.EstimationRefusee


# ── Le travail de fond (2026-12-24 ; migration 080) ─────────────────────────────────────────────────
def depot_des_travaux(connexion: Any = None) -> Any:
    from app.modules.recherche import fond
    return fond.DepotMemoire() if connexion is None else fond.DepotBase(connexion)


async def travailler(depot: Any, depots: Any, vue: m7.VueClasseur, faire: Any, *, le: str) -> Mapping[str, Any] | None:
    """UN travail de fond, le prochain (une ligne vendue, les coûts, ou les produits à venir) ; None s'il n'y a rien à faire. Payant."""
    from app.modules.recherche import fond
    return await fond.travailler(depot, depots, vue, faire, le=le)


def faire_reel(depots: Any, **kw: Any) -> Any:
    """De quoi mener ces travaux : `emetteur`, `raison_sociale`, `moyens` (voir `moyens_reels`), `le`."""
    from app.modules.recherche import fond
    return fond.faire_reel(depots, **kw)


async def vue_au_dossier(depot: Any, depots: Any, vue: m7.VueClasseur, *, le: str) -> Any:
    """Où en est l'enquête et ce qu'elle a coûté depuis la dernière déclaration ; None sans classeur."""
    from app.modules.recherche import fond
    return await fond.vue_au_dossier(depot, depots, vue, le=le)


def envoi_enquete() -> Any:
    from app.modules.recherche import fond
    return fond.EnvoiEnquete()


async def ranger_envoi(depot: Any, envoi: Any) -> None:
    """Range ce que le pas a déclaré (dans la transaction qui range l'état du dossier)."""
    if envoi.declarees:
        await depot.declarer(sorted(set(envoi.declarees)))


def pas_enquete(nom: str, vue: Any, envoi: Any, *, apres: tuple[str, ...] = ()) -> Any:
    """Le pas de l'enquête au chef de dossier : lit l'avancement du travail de fond, en déclare la dépense."""
    from app.modules.recherche import fond
    return fond.pas_enquete(nom, vue, envoi, apres=apres)


async def derniere_estimation(depot: Any, emetteur: str, ligne: tuple[str, str]) -> Mapping[str, Any] | None:
    """La dernière estimation rangée d'une ligne, même périmée : `trajectoire(derniere=…)` la révise au lieu de repartir de zéro."""
    from app.modules.recherche import rangement
    return await rangement.derniere_estimation(depot, emetteur, ligne)


async def derniers_jugements(depot: Any, emetteur: str, genre: str = "societe") -> Mapping[str, Any] | None:
    """De même pour les coûts et la société, ou les produits à venir (`genre` developpement)."""
    from app.modules.recherche import rangement
    return await rangement.derniers_jugements(depot, emetteur, genre)
