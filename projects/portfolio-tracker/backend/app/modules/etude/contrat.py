"""Contrat du module « Étude » : LES SOCIÉTÉS MISES À L'ÉTUDE ET LE PASSAGE DE LEURS DOSSIERS.

Ce que ferait un vrai fonds : c'est le gérant qui dit quoi analyser ; une fois un titre « mis à
l'étude », l'analyste fait avancer son dossier chaque jour sans qu'on le relance — il relève le
courrier, lit ce qui est arrivé, avance ce qui peut l'être — et ne revient vers le gérant que pour une
décision. Il ne dépense rien sur un dossier que le gérant a mis en pause.

Ce module est le DÉCLENCHEUR du chef de dossier (M3 §2) : vous mettez une société à l'étude
(`mettre_a_l_etude`) ; ensuite une tâche de fond (`traiter_les_dossiers`) passe sur chaque dossier :
elle relève les collectes lancées, fait évaluer les sources inconnues rencontrées, met en lecture les
documents arrivés, puis fait avancer le dossier et range, dans UNE transaction, l'état du dossier et
ce qu'il a lancé. Un dossier non mis à l'étude n'avance jamais ; deux passages simultanés sur un même
dossier : le second ne fait rien.

Ce fichier est le SEUL que l'API et la tâche planifiée importent. Il porte :
  · ce que le module rend (`Etude`, `Passage`, `EtudeLue`) et LA fonction qui le lit : `lire_etudes` ;
  · les gestes : `mettre_a_l_etude`, `passer` (un dossier), `traiter_les_dossiers` (la tâche de fond),
    et les gestes qui lèvent un arrêt du dossier (`enregistrer_acte`, `lever_pause`, `relancer`) ;
  · ce que le passage reçoit du dehors (`Monde` : les dépôts des modules, les outils de collecte,
    l'évaluateur, la transaction) — injecté : sur une société fictive, tout est en mémoire.

Rien ici ne connaît une société, un pays, un formulaire ni un fournisseur.
"""
from __future__ import annotations

import contextlib
from dataclasses import dataclass, field
from typing import Any, AsyncContextManager, Callable, Mapping, Protocol, Sequence

from app.modules.emetteurs.contrat import UTILISATEUR  # noqa: F401 — l'auteur des gestes de l'écran (détenteur : M1)

VERSION_CONTRAT = "1.4.0"   # 1.4.0 (2026-12-24) : l'enquête, menée à côté du passage (`enqueter`)
NOM_DU_MODULE = "etude"

# Ce qu'un passage a fait sur un dossier.
AVANCE = "avance"                 # quelque chose a bougé (un travail relevé, un document lu, un pas)
RIEN_DE_NEUF = "rien_de_neuf"     # passage fait, rien n'a bougé (non journalisé)
DEJA_EN_COURS = "deja_en_cours"   # un autre passage tient ce dossier : celui-ci ne fait rien
NON_ETUDIE = "non_etudie"         # la société n'est pas à l'étude : rien ne se fait
INTERROMPU = "interrompu"         # le passage a dépassé sa durée : arrêté, noté ; le suivant reprend
ARRETE = "arrete"                 # le gérant a arrêté le dossier (geste « arrêter » des filtres, M5) : rien ne se fait
ISSUES = (AVANCE, RIEN_DE_NEUF, DEJA_EN_COURS, NON_ETUDIE, INTERROMPU, ARRETE)


class GesteRefuse(ValueError):
    """Le geste demandé ne peut pas être fait (société sans fiche, acte non attendu…), motif nommé."""


@dataclass(frozen=True)
class Etude:
    """Une société mise à l'étude : par qui, quand, pourquoi. Jamais modifiée."""
    dossier: str
    mise_le: str
    par: str
    motif: str


@dataclass(frozen=True)
class Passage:
    """Ce qu'un passage a fait sur un dossier : les collectes relevées, les sources évaluées, les
    documents mis en lecture, les pas du dossier (journal de l'état), et l'arrêt où il s'est posé.
    `payant_suspendu` : le dossier était en pause de dépense (ou terminé) ; rien de payant n'a été
    lancé. Les montants du dossier sont ceux de son état (chef de dossier), pas recopiés ici."""
    dossier: str
    le: str
    issue: str
    collectes: tuple[Mapping[str, Any], ...] = ()
    sources: tuple[Mapping[str, Any], ...] = ()
    lectures: tuple[Mapping[str, Any], ...] = ()
    evenements: tuple[str, ...] = ()
    arret: str = ""
    payant_suspendu: bool = False
    detail: str = ""

    def __post_init__(self) -> None:
        if self.issue not in ISSUES:
            raise ValueError(f"issue de passage inconnue : {self.issue!r}")


@dataclass(frozen=True)
class EtudeLue:
    """Ce que le module rend pour une société à l'étude : l'étude, son dernier passage qui a fait
    quelque chose, et l'état de son dossier en clair."""
    etude: Etude
    dernier_passage: Passage | None
    dossier_en_clair: str
    version_contrat: str = VERSION_CONTRAT


# ── Le dépôt du module (interface ; en mémoire pour les contrôles) ────────────────────────────

class Depot(Protocol):
    """Où le module range. Les études et les passages sont en AJOUT SEUL. Le verrou dit qu'un passage
    tient un dossier : `prendre` rend faux si un autre le tient déjà."""

    async def etudes(self) -> Sequence[Mapping[str, Any]]: ...

    async def etude(self, dossier: str) -> Mapping[str, Any] | None: ...

    async def ajouter_etude(self, etude: Mapping[str, Any]) -> bool: ...

    async def noter_passage(self, passage: Mapping[str, Any]) -> None: ...

    async def passages(self, dossier: str) -> Sequence[Mapping[str, Any]]: ...

    async def prendre(self, dossier: str) -> bool: ...

    async def rendre(self, dossier: str) -> None: ...


class DepotMemoire:
    """Dépôt en mémoire : celui des contrôles et de la société fictive (aucune base)."""

    def __init__(self) -> None:
        self._etudes: dict[str, dict[str, Any]] = {}
        self._passages: list[dict[str, Any]] = []
        self._tenus: set[str] = set()

    async def etudes(self) -> Sequence[Mapping[str, Any]]:
        return [dict(e) for _, e in sorted(self._etudes.items())]

    async def etude(self, dossier: str) -> Mapping[str, Any] | None:
        e = self._etudes.get(dossier)
        return None if e is None else dict(e)

    async def ajouter_etude(self, etude: Mapping[str, Any]) -> bool:
        if etude["dossier"] in self._etudes:
            return False            # déjà à l'étude : jamais réécrite
        self._etudes[etude["dossier"]] = dict(etude)
        return True

    async def noter_passage(self, passage: Mapping[str, Any]) -> None:
        self._passages.append(dict(passage))

    async def passages(self, dossier: str) -> Sequence[Mapping[str, Any]]:
        return [dict(p) for p in self._passages if p["dossier"] == dossier]

    async def prendre(self, dossier: str) -> bool:
        if dossier in self._tenus:
            return False
        self._tenus.add(dossier)
        return True

    async def rendre(self, dossier: str) -> None:
        self._tenus.discard(dossier)


def depot_base(connexion: Any) -> Depot:
    """Le dépôt en base (tables `etude_*`), sur une connexion que l'appelant possède."""
    from .depot_base import DepotBase
    return DepotBase(connexion)


# ── Ce que le passage reçoit du dehors ──────────────────────────────────────────────────────────

@contextlib.asynccontextmanager
async def _sans_transaction():
    yield


@dataclass
class Monde:
    """Tout ce dont un passage a besoin, INJECTÉ : en mémoire pour les contrôles, en base (une même
    connexion pour tous les dépôts) pour la tâche planifiée.

    `chef` : le rangement de l'état des dossiers (`ouvrir` / `refermer`, du contrat du chef de
    dossier). `outils` et `evaluateur` : la collecte et l'évaluateur de sources ; absents, rien de
    payant ne peut être lancé, et le passage le dit. `transaction` : ouvre une transaction sur la
    connexion des dépôts (en mémoire : rien)."""
    etude: Depot
    chef: Any
    emetteurs: Any
    recueil: Any
    connaissance: Any
    outils: Any = None
    evaluateur: Any = None
    transaction: Callable[[], AsyncContextManager] = field(default=_sans_transaction)
    comptes: Any = None     # le classement des comptes (M4) ; absent : les comptes ne sont pas classés
    filtres: Any = None     # le rangement des filtres (M5) ; absent : rangés en mémoire le temps du passage
    lecteur_filtres: Any = None  # le modèle qui lit les textes pour les filtres (M5) ; absent : la lecture attend
    cartes: Any = None      # le rangement de la carte (M6) ; absent : rangée en mémoire le temps du passage
    lecteur_carte: Any = None  # le modèle qui relève, classe et relit la carte (M6) ; absent : la carte attend
    classeurs: Any = None   # le rangement du classeur (M7) ; absent : rangé en mémoire le temps du passage
    travaux: Any = None     # le journal des travaux de l'enquête (M8) ; absent : le dossier n'a pas de pas d'enquête
    pages: Any = None       # les rangements de l'enquête (M8 : estimations, hypothèses, carnet, classeurs)
    de_fond: frozenset[str] = frozenset()  # les sociétés dont l'enquête se mène seule, en plus de l'interrupteur général (`travail_de_fond`) : un réglage du service, pas de la méthode


# ── LA lecture ──────────────────────────────────────────────────────────────────────────────

async def lire_etudes(monde: Monde) -> list[EtudeLue]:
    """LA fonction de lecture du contrat : chaque société à l'étude, son dernier passage qui a fait
    quelque chose, et l'état de son dossier en clair."""
    from . import coeur
    return await coeur.lire_etudes(monde)


# ── Les gestes ────────────────────────────────────────────────────────────────────────────────

async def mettre_a_l_etude(monde: Monde, dossier: str, *, par: str, motif: str, le: str) -> Etude:
    """Vous mettez une société à l'étude. Refusé (motif nommé) si elle n'a pas de fiche : on n'ouvre
    pas de dossier sur une société qu'on n'a pas identifiée. Déjà à l'étude : l'étude d'origine est
    rendue, rien n'est réécrit."""
    from . import coeur
    return await coeur.mettre_a_l_etude(monde, dossier, par=par, motif=motif, le=le)


async def passer(monde: Monde, dossier: str, *, le: str) -> Passage:
    """Un passage sur un dossier : relever, lire, avancer, ranger. Ne lève jamais pour une société :
    ce qui échoue en route est un échec nommé du pas concerné, porté par l'état du dossier."""
    from . import coeur
    return await coeur.passer(monde, dossier, le=le)


async def traiter_les_dossiers(monde: Monde, *, le: str, delai_par_dossier_s: float | None = None) -> list[Passage]:
    """La tâche de fond : un passage sur chaque société à l'étude, l'une après l'autre. Un passage qui
    dépasse sa durée (par défaut celle du référentiel) est arrêté et noté « interrompu » : un dossier
    bloqué ne bloque ni les autres, ni la tâche suivante, et il se voit au journal."""
    from . import coeur
    return await coeur.traiter_les_dossiers(monde, le=le, delai_par_dossier_s=delai_par_dossier_s)


async def enqueter(monde: Monde, *, le: str, faire: Callable[[str], Any]) -> list[Mapping[str, Any]]:
    """Le travail de fond de l'enquête (M8) : UN travail par société à l'étude, hors pause et hors arrêt, une fois son classeur établi. À appeler
    HORS du passage, sans transaction : un travail prend un quart d'heure. `faire` : pour une société, de quoi mener ses travaux. Rien tant que
    l'interrupteur `travail_de_fond` est coupé."""
    from . import coeur
    return await coeur.enqueter(monde, le=le, faire=faire)


async def relever_le_cours(connexion: Any, dossier: str, *, le: str) -> str:
    """Le dernier cours coté d'une société (M9), demandé à la collecte : registres et données de marché gratuites, jamais le moteur payant. Rend vide, ou
    ce qui a manqué. À appeler dans une transaction."""
    from app.modules.jugements import contrat as M9
    from app.modules.recueil import contrat as R
    monde = monde_en_base(connexion)
    tous = R.outils_reels(clef_moteur="")
    gratuits = R.OutilsReels(tous.transport, None, tuple(a for a in tous.adaptateurs if a.famille != "web"))
    return await M9.relever_le_cours(dossier, recueil=monde.recueil, emetteurs=monde.emetteurs, outils=gratuits, le=le)


async def consensus_du_jour(connexion: Any, dossier: str, *, clef_agregateur: str, le: str) -> tuple[dict[str, Any] | None, str]:
    """Le consensus des analystes tel que l'agrégateur gratuit le rend aujourd'hui, ou ce qui a manqué. Lu pour la chronique, rien n'entre au dossier."""
    from app.modules.emetteurs import contrat as E
    from app.modules.recueil import contrat as R
    return await R.consensus_du_jour(emetteurs_depot=E.depot_base(connexion), outils=R.outils_reels(clef_moteur="", clef_agregateur=clef_agregateur), emetteur=dossier, le=le)


async def relever_les_decoupages(monde: Monde, dossier: str, *, carte: str, modele: Any, le: str) -> None:
    """« Faut-il chiffrer cette ligne à part ? » (M6) : relever les découpages que la société publie, avec la fiche de l'émetteur (≈ 0,002 $). À votre demande seulement."""
    from app.modules.carte import contrat as CARTE
    from app.modules.emetteurs import contrat as E
    await CARTE.demander_les_decoupages(monde.cartes, dossier, connaissance=monde.connaissance, fiche=await E.lire_fiche(monde.emetteurs, dossier), modele=modele, carte=carte, le=le)


async def raison_sociale_du_dossier(connexion: Any, dossier: str) -> str:
    from app.modules.emetteurs import contrat as E
    return (await E.lire_fiche(E.depot_base(connexion), dossier)).raison_sociale


async def depots_du_dossier(connexion: Any, dossier: str, *, depuis: str) -> dict[str, Any]:
    """Ce que la société a déposé à son registre à partir de cette date (M11) : listé, gratuit, rien n'est collecté."""
    from app.modules.emetteurs import contrat as E
    from app.modules.recueil import contrat as R
    return await R.depots_depuis(emetteurs_depot=E.depot_base(connexion), outils=R.outils_reels(clef_moteur=""), emetteur=dossier, depuis=depuis)


async def ouvrir_un_depot(connexion: Any, dossier: str, depot: Mapping[str, str]) -> tuple[list[dict[str, Any]], str]:
    """Le texte d'un dépôt ou d'une publication listés (M11) : une partie par pièce lisible, en lignes ; ou aucune, et pourquoi. Gratuit, rien n'est rangé."""
    from app.modules.connaissance import contrat as K
    from app.modules.emetteurs import contrat as E
    from app.modules.recueil import contrat as R
    lu = await R.ouvrir_un_document(emetteurs_depot=E.depot_base(connexion), outils=R.outils_reels(clef_moteur=""), emetteur=dossier, depot=depot)
    parties, pannes = [], [lu["panne"]] if lu["panne"] else []
    for p in lu["parties"]:
        lignes, pourquoi = await K.lire_un_texte(p["contenu"], p["type_media"])
        if lignes:
            parties.append({"partie": p["partie"], "lignes": lignes})
        else:
            pannes.append(f"{p['partie']} : {pourquoi}")
    return parties, "" if parties else " ; ".join(pannes)


async def rapport_precedent(connexion: Any, dossier: str, depot: Mapping[str, str]) -> tuple[str, ...]:
    """Les lignes du dernier rapport périodique déposé AVANT celui-ci ; vide si ce dépôt n'en est pas un, ou s'il n'y en a pas d'autre depuis un an. Un registre qui ne répond pas lève : comparer à rien ferait
    passer de vieilles phrases pour neuves."""
    from app.modules.emetteurs import contrat as E
    from app.modules.recueil import contrat as R
    avant, panne = await R.rapport_precedent(emetteurs_depot=E.depot_base(connexion), outils=R.outils_reels(clef_moteur=""), emetteur=dossier, depot=depot)
    if panne:
        raise RuntimeError(f"rapport précédent non retrouvé : {panne}")
    if avant is None:
        return ()
    parties, panne = await ouvrir_un_depot(connexion, dossier, avant)
    if panne:
        raise RuntimeError(f"rapport précédent illisible : {panne}")
    return tuple(z for p in parties for z in p["lignes"])


async def comparables_du_dossier(connexion: Any, dossier: str) -> dict[str, Any]:
    """À qui la société se compare (module « Comparables ») : la liste d'aujourd'hui, avec la fiche de l'émetteur. Rien de payant."""
    from app.modules.comparables import contrat as Q
    from app.modules.emetteurs import contrat as E
    return await Q.lire(Q.depot_base(connexion), dossier, await E.lire_fiche(E.depot_base(connexion), dossier))


async def relever_les_comparables(connexion: Any, dossier: str, *, modele: Any, le: str) -> None:
    """Relever les noms que la société écrit dans ses derniers documents (≈ 0,005 $). À votre demande seulement."""
    from app.modules.comparables import contrat as Q
    from app.modules.connaissance import contrat as K
    from app.modules.emetteurs import contrat as E
    await Q.relever(Q.depot_base(connexion), dossier, connaissance=K.depot_base(connexion), fiche=await E.lire_fiche(E.depot_base(connexion), dossier), modele=modele, le=le)


async def eprouver_l_enquete(connexion: Any, dossier: str, nature: str, *, clef_modele: str, le: str) -> Mapping[str, Any]:
    """Un passage payant de M9 (≈ 0,01 $), à mener dans sa tâche, HORS transaction : `liens`, chercher les faits qu'une case n'a jamais vus ; `scenarios`, dire quelles causes rendraient la thèse fausse et ce que
    chacune touche ; `rejuger`, refaire avec
    eux les cases de coût et de société (une estimation de plus, qui attend votre accord ; celle d'avant reste)."""
    from app.modules.connaissance import contrat as K
    from app.modules.emetteurs import contrat as E
    from app.modules.jugements import contrat as M9
    from app.modules.recherche import contrat as M8
    from app.modules.recueil import contrat as R
    monde, ds, m1 = monde_en_base(connexion), M8.depots_de_la_page(connexion), E.depot_base(connexion)
    vue = await classeur_du_dossier(monde, dossier)
    matiere = await M8.matiere_a_eprouver(ds, vue, le=le)
    if matiere is None or not matiere["cases"]:
        raise M9.passage_refuse()("rien d'estimé sur cette société : il n'y a rien à éprouver")
    raison = (await E.lire_fiche(m1, dossier)).raison_sociale
    modele = R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=clef_modele)
    passages = M9.depot_des_passages(connexion)
    if nature == "liens":
        return await M9.chercher_les_oublis(passages, dossier, matiere, modele, raison=raison, le=le)
    if nature == "debats":
        page = (await M8.page_de_synthese(ds, vue, le=le))["page"]
        return await M9.chercher_les_debats(passages, dossier, page, matiere, modele, raison=raison, le=le)
    if nature == "scenarios":
        page = (await M8.page_de_synthese(ds, vue, le=le))["page"]
        return await M9.chercher_les_scenarios(passages, dossier, page, matiere, modele, raison=raison, le=le)

    async def refaire(aussi: Mapping[str, Any]) -> Any:
        hyp, carnet = M8.depot_des_hypotheses(connexion), ds.carnet
        k = await M8.classeur_complete(carnet, vue.rangee.classeur, dossier, le=le)
        moyens = M8.moyens_reels(emetteur=dossier, connaissance=K.depot_base(connexion), recueil=R.depot_base(connexion), emetteurs=m1, outils=R.outils_reels(clef_moteur=""), evaluateur=None, modele=modele, le=le)
        s = await M8.juger_la_societe(k, emetteur=dossier, raison_sociale=raison, moyens=moyens, carnet=carnet, le=le, lire_le_dossier=False, aussi=aussi,
                                      estimations=await M8.estimations(ds.estimations, carnet, k, dossier), derniere=await M8.derniers_jugements(hyp, dossier))
        rang = await M8.ranger_hypotheses(hyp, k, s, emetteur=dossier, le=le)
        return [{"estimation": rang, "lignes": sorted({"/".join(x) for ls in aussi.values() for x in ls})}], s.usd
    return await M9.rejuger(passages, dossier, matiere, refaire, le=le)


def faire_en_base(connexion: Any, *, outils: Any, clef_modele: str, le: str) -> Callable[[str], Any]:
    """De quoi mener les travaux d'enquête d'une société (`enqueter`), tout en base sur la connexion de l'appelant."""
    from app.modules.connaissance import contrat as K
    from app.modules.emetteurs import contrat as E
    from app.modules.recherche import contrat as M8
    from app.modules.recueil import contrat as R

    async def faire(emetteur: str) -> Any:
        m1 = E.depot_base(connexion)
        moyens = M8.moyens_reels(emetteur=emetteur, connaissance=K.depot_base(connexion), recueil=R.depot_base(connexion), emetteurs=m1, outils=outils,
                                 evaluateur=R.evaluateur_reel(outils, clef_modele=clef_modele), modele=R.modele_reel(outils, clef_modele=clef_modele), le=le)
        return M8.faire_reel(M8.depots_de_la_page(connexion), emetteur=emetteur, raison_sociale=(await E.lire_fiche(m1, emetteur)).raison_sociale, moyens=moyens, le=le)
    return faire


def monde_en_base(connexion: Any, *, outils: Any = None, evaluateur: Any = None,
                  lecteur_filtres: Any = None, lecteur_carte: Any = None, de_fond: str = "") -> Monde:
    """Le monde de la tâche planifiée : tous les dépôts en base sur UNE connexion que l'appelant
    possède (les transactions du passage s'y ouvrent). `outils` et `evaluateur` : ceux de la collecte
    (`recueil.outils_reels`, `recueil.evaluateur_reel`), construits par l'appelant avec les clefs du
    service ; absents, rien de payant ne se lance et le passage le dit."""
    from app.modules.chef_de_dossier import contrat as CD
    from app.modules.comptes import contrat as COMPTES
    from app.modules.connaissance import contrat as K
    from app.modules.carte import contrat as CARTE
    from app.modules.classeur import contrat as CLASSEUR
    from app.modules.filtres import contrat as FILTRES
    from app.modules.emetteurs import contrat as E
    from app.modules.recherche import contrat as M8
    from app.modules.recueil import contrat as R
    return Monde(etude=depot_base(connexion), chef=CD.depot_base(connexion), emetteurs=E.depot_base(connexion),
                 recueil=R.depot_base(connexion), connaissance=K.depot_base(connexion), outils=outils,
                 evaluateur=evaluateur, transaction=connexion.transaction,
                 comptes=COMPTES.depot_base(connexion), filtres=FILTRES.depot_base(connexion),
                 lecteur_filtres=lecteur_filtres, cartes=CARTE.depot_base(connexion), lecteur_carte=lecteur_carte,
                 classeurs=CLASSEUR.depot_base(connexion), travaux=M8.depot_des_travaux(connexion),
                 pages=M8.depots_de_la_page(connexion), de_fond=frozenset(x.strip() for x in de_fond.split(",") if x.strip()))


async def valider_carte(monde: Monde, dossier: str, *, carte: str, auteur: str, motif: str, le: str,
                        debats: Any, axes: Any = (), gestes: Any = (), abandons: Any = (),
                        abandons_axes: Any = (), abandons_debats: Any = ()) -> Any:
    """Vous validez la carte des sources de profit et les débats retenus, en un lot (M6, G7) : la validation est
    rangée chez la carte et, si le dossier attend votre relecture de la carte, l'acte est enregistré — ensemble ou
    pas du tout. Refusée (motif nommé) si la carte n'est plus celle que vous avez vue. `axes` : les axes de suivi
    retenus (contrat de la carte 2.1.0). `gestes`, `abandons` (contrat de la carte 2.2.0) : vos corrections au
    tableau des lignes, qualifiées, et les corrections précédentes abandonnées. `abandons_axes`, `abandons_debats`
    (contrat de la carte 2.6.0, lot C ter) : les axes et débats de la validation précédente que vous abandonnez."""
    from . import coeur
    return await coeur.valider_carte(monde, dossier, carte=carte, auteur=auteur, motif=motif, le=le, debats=debats,
                                     axes=axes, gestes=gestes, abandons=abandons, abandons_axes=abandons_axes,
                                     abandons_debats=abandons_debats)


async def enregistrer_acte(monde: Monde, dossier: str, cle: str, *, le: str) -> str:
    """Vous avez accompli l'acte attendu (valider les documents collectés, corriger une identité…).
    Rend l'état du dossier en clair ; le passage suivant fait avancer."""
    from . import coeur
    return await coeur.geste(monde, dossier, "acte", cle=cle, le=le)


async def lever_pause(monde: Monde, dossier: str, *, le: str) -> str:
    """Vous avez vu la dépense et le coût restant : le dossier peut consommer un palier de plus."""
    from . import coeur
    return await coeur.geste(monde, dossier, "pause", le=le)


async def relancer(monde: Monde, dossier: str, *, pas: str | None = None, le: str) -> str:
    """Après un échec répété : vous décidez de réessayer."""
    from . import coeur
    return await coeur.geste(monde, dossier, "relance", pas=pas, le=le)


async def vue_ecran(monde: Monde, dossier: str) -> dict[str, Any]:
    """Ce que l'écran montre pour une société : son étude (ou rien), ses derniers passages qui ont
    fait quelque chose, l'état de son dossier avec, pour chaque acte qui vous revient, son libellé en
    mots de gérant (`libelle`, référentiel) et la clé à renvoyer pour l'enregistrer. Une société non
    mise à l'étude se lit aussi (étude vide, dossier vierge). Aucun module ne s'appuie sur cette vue."""
    from . import coeur
    return await coeur.vue_ecran(monde, dossier)


async def classeur_du_dossier(monde: Monde, dossier: str) -> Any:
    """Le classeur en vigueur du dossier (M7), sans rien écrire : mêmes entrées qu'au passage (comptes, carte,
    spécialité, interrupteur de lecture de la carte) ; pas encore établi, il le dit."""
    from . import coeur
    return await coeur.classeur_du_dossier(monde, dossier)


def intervalle_min() -> int:
    """Tous les combien de minutes la tâche de fond repasse (référentiel)."""
    from . import coeur
    return int(coeur.referentiel()["passage"]["intervalle_min"])


def lecture_humaine() -> dict[str, bool]:
    """Les interrupteurs de relecture humaine en vigueur (une copie du référentiel)."""
    from . import coeur
    return dict(coeur.referentiel()["lecture_humaine"])


__all__ = [
    "VERSION_CONTRAT", "NOM_DU_MODULE", "UTILISATEUR", "AVANCE", "RIEN_DE_NEUF", "DEJA_EN_COURS", "NON_ETUDIE", "INTERROMPU",
    "monde_en_base", "faire_en_base", "relever_les_decoupages",
    "GesteRefuse", "Etude", "Passage", "EtudeLue", "Depot", "DepotMemoire", "depot_base", "Monde",
    "lire_etudes", "mettre_a_l_etude", "enqueter", "passer", "traiter_les_dossiers", "enregistrer_acte",
    "lever_pause", "relancer", "vue_ecran", "lecture_humaine", "intervalle_min",
]
