"""Contrat du module « Comptes et segments » (M4).

Ce que ferait un vrai fonds : avant tout jugement, quelqu'un remet les comptes au gabarit maison — cinq
exercices et les douze derniers mois, résultat, bilan, flux, chaque case avec son origine et le bouclage
des totaux — puis lit les ratios maison, toujours calculés de la même façon. Une banque ne passe pas au
gabarit d'un industriel : elle a sa grille, ou elle n'est pas traitée. Personne ne juge ici.

L'objet de sortie est `Comptes` (VERSION_CONTRAT) : la famille de comptes déterminée par le système (et
son motif), les cases reconstituées avec leur état et leur origine, les bouclages, les reclassements
appliqués, et ce qui manque, nommé, avec le genre de document qui le comblerait. Les ratios maison ne
sont PAS dans l'objet : `ratios(comptes)` les recalcule à chaque lecture (#53), leur version entre dans
`empreinte`.

Lot 1 (2026-11-28, hors ligne) : comptes, famille, ratios, manques. Lot 2 (2.1.0, ajout seul) : la règle
générale des titres de participation, lue dans les données détaillées des rapports (`participations`). Lot 3
(2.2.0, ajout seul) : la ventilation publiée, ses découpages (superposés compris) et le périmètre
(`Ventilation`). Lot 4 (2.3.0, ajout seul) : les manques datés (`Manque.periodes`), ce que M4 demande à la
collecte au fil du dossier (`demandes_au_fil`), les comptes établis depuis le recueil d'un dossier
(`vue_comptes`) et le pas déclaré au chef de dossier (`pas_comptes`) — `roadmap/archive/V3-M4-comptes-segments.md`.
Lot 5 (2.4.0, ajout seul) : le classement des comptes établis, version par version (`Etablissement`,
`ranger`, `lire_comptes_classes`), les corrections de famille (`corriger_famille`), le dépôt (`Depot`,
`DepotMemoire`, `depot_base` — tables `comptes_*`, migration 066) et la vue de l'écran (`vue_ecran`).
2.5.0 (2026-12-05, passage réel) : un bilan se lit dans le rapport qui situe le mieux ses titres (règle
changée : les comptes établis sous 2.4.0 sont à refaire) ; `a_retablir` dit quand une méthode a changé.
2.5.1 (même jour) : le rapport qui SITUE le plus de titres, puis qui en MENTIONNE le plus (un rapport muet ne
fait plus taire un montant nommé ailleurs).
2.7.0 (2026-12-20, M4 rouvert lot C, le relevé du courrier) : les comptes portent les pièces qu'ils ont lues
(`Comptes.entrees`) ; `a_retablir` les refait aussi quand le recueil en porte d'autres (un rapport arrivé par le
courrier), même pas fait. 2.7.1 (même jour, NVDA réel) : un rapport récent continue la version la plus récente d'un
découpage (`perimetre.etablir_regimes`) — le 10-Q de T3 ramenait le T1 d'avant le refait.
2.8.0 (2026-12-21, M7 lot 6, le nombre d'actions) : gabarit généraliste 2.1.0, lignes « décompte » (nombre moyen
d'actions de base et dilué, actions en circulation) — la valeur déposée pour la période exacte, jamais additionnée ;
douze mois = le trimestre clos à leur date ; les divisions d'actions CONSTATÉES dans les dépôts ramènent l'historique à
la base d'aujourd'hui (case « calculé », facteur et preuve). Méthode changée : les comptes se refont au passage suivant.
Rien ici ne connaît une société, un pays, un formulaire ni un concept comptable : ce sont des données
(`referentiel.json`, `gabarit_*.yaml`).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Protocol, Sequence

VERSION_CONTRAT = "2.9.0"
NOM_DU_MODULE = "comptes"

_REFERENTIEL = Path(__file__).resolve().parent / "referentiel.json"

# L'auteur d'une famille déterminée par le système (une correction porte le nom de son auteur).
AUTEUR_SYSTEME = "systeme"

# Ce que le module rend pour un émetteur (`Comptes.etat`).
RECONSTITUES = "reconstitues"                 # au moins une période reconstituée
FAMILLE_SANS_GABARIT = "famille_sans_gabarit"  # une banque : aucune case, jamais des comptes industriels
SANS_DONNEES = "sans_donnees"                  # aucune période lisible dans les données structurées


class CorrectionRefusee(Exception):
    """Votre correction de famille est refusée (famille inconnue, sans auteur, sans motif) : le motif le dit."""


class ReferentielInvalide(Exception):
    """Le référentiel du module est incohérent (exception sans motif ni pièce, famille inconnue, ligne
    hors du gabarit). Lève à la lecture : des comptes à demi corrects auraient l'air justes."""


@dataclass(frozen=True)
class Famille:
    """La famille de comptes de l'émetteur : la grille qui lit ses comptes. `auteur` : le système, ou
    l'auteur d'une correction (qui l'emporte). `indices` : chaque indice mesuré (famille, valeur, seuil),
    `None` quand il n'a pas pu être lu."""
    id: str
    libelle: str
    a_un_gabarit: bool
    auteur: str
    motif: str
    indices: tuple[tuple[str, float | None, float], ...] = ()
    recoupement: str = ""


@dataclass(frozen=True)
class Periode:
    id: str
    nature: str      # exercice | douze_mois | dernier_bilan | ouverture
    cadrage: str     # flux | instant
    fin: str
    libelle: str


@dataclass(frozen=True)
class Case:
    """Une case des comptes : une ligne du gabarit à une période. `etat` : depose, par_difference,
    par_somme, calcule, compte_zero, non_depose (vocabulaire de la reconstitution reprise). `origines` : chaque lecture déposée qui la compose —
    le document de la collecte, le concept, la période, le dépôt."""
    ligne: str
    periode: str
    etat: str
    valeur: float | None
    origines: tuple[Mapping[str, Any], ...] = ()
    equation: str = ""


@dataclass(frozen=True)
class Bouclage:
    equation: str
    periode: str
    statut: str      # ok | ecart
    ecart: float


@dataclass(frozen=True)
class Classement:
    """Un reclassement appliqué : la ligne qu'il alimente, les concepts, d'où il vient (`exception` du
    référentiel, ou `regle_generale`), son motif et sa pièce."""
    ligne: str
    concepts: tuple[str, ...]
    origine: str
    motif: str
    piece: str


@dataclass(frozen=True)
class Participation:
    """Un relevé de titres de participation à un instant de bilan (règle générale, lot 2) : la ligne du
    bilan de la société qui les contient (`""` : emplacement non lu), le montant, la décision
    (`deja_hors`, `separe`, `range_ailleurs`, `non_localise`, `non_rapproche`, `refuse`), la ligne du gabarit qui les
    reçoit quand ils sont séparés, le motif, et les faits lus avec le document et le dépôt du rapport."""
    instant: str
    ligne_du_bilan: str
    montant: float
    decision: str
    vers: str
    motif: str
    faits: tuple[Mapping[str, Any], ...]
    document: str
    depot: str


# Ce que la ventilation rend pour un émetteur (`Ventilation.statut`, vocabulaire du relevé repris).
VENTILEE = "ventilee"                # au moins un axe à deux membres ou plus
SECTEUR_UNIQUE = "secteur_unique"    # la société n'a qu'un secteur : rien à ventiler, ce n'est pas un manque
SANS_VENTILATION = "sans_ventilation"


@dataclass(frozen=True)
class CelluleVentilee:
    """Un montant publié par membre d'un axe : (axe, ligne du gabarit, membre, période). `origine` :
    `publie` (déposé par la société), `passage` (addition vérifiée d'anciens membres, quand le découpage
    a changé), `anterieur` (publié dans un découpage antérieur, tel quel, hors de la série), `refait` (2.6.0 : période
    refaite par la société, cumul − trimestre seul du même rapport, qui remplace la version d'un rapport ancien). `parent` :
    le membre qui le contient selon la hiérarchie déclarée (`""` : premier niveau). Une proportion
    (axe sans raccord) porte sa `base`. `document` et `depot` : le rapport de la collecte qui la porte."""
    axe: str
    ligne: str
    membre: str
    libelle: str
    periode: str
    valeur: float
    origine: str
    parent: str
    concept: str
    document: str
    depot: str
    base: str = ""


@dataclass(frozen=True)
class Decoupage:
    """Un découpage d'un axe : les membres dont la somme fait le total. Un axe a un découpage (son
    premier niveau) ou plusieurs quand la société en publie de superposés sur le même axe (reconnus par
    les montants) : chacun est raccordé à part, jamais additionné à un autre. `hors_decoupage` : les
    membres de l'axe qui ne tombent dans aucun découpage (vue transversale), jamais sommés."""
    axe: str
    id: str
    membres: tuple[str, ...]
    motif: str
    hors_decoupage: tuple[str, ...] = ()


@dataclass(frozen=True)
class Raccord:
    """Un découpage (ou un parent et ses enfants) rapproché de son total à une période. `statut` :
    `boucle`, `non_ventile` (le reste est dit), `ecart` (emboîtement), `sans_total`, `incomplet` (un
    membre du découpage manque à cette période)."""
    axe: str
    ligne: str
    periode: str
    niveau: str           # total | emboitement
    decoupage: str        # id du découpage (niveau total) ; "" pour un emboîtement
    statut: str
    total: float | None
    somme: float
    reste: float | None
    parent: str = ""


@dataclass(frozen=True)
class Transition:
    """Un changement de découpage, typé par les montants (vocabulaire du périmètre repris : renommage,
    regroupement, detail_ajoute, rupture, meme_nom_contenu_change…)."""
    type: str
    anciens: tuple[str, ...]
    nouveaux: tuple[str, ...]
    periode_recouvrement: str
    motif: str


@dataclass(frozen=True)
class Acquisition:
    """Une acquisition significative (au-dessus du seuil du référentiel) : la date, la contrepartie, ce
    à quoi elle est rapportée et la part estimée. La série l'inclut : la croissance n'est pas organique."""
    date: str
    montant: float
    base: str
    part_estimee: float


@dataclass(frozen=True)
class Refait:
    """Une période refaite par la société (2.6.0) : la version d'un rapport plus ancien (`ancien`, `depot_ancien`)
    remplacée par celle que le rapport récent implique (`nouveau` = son cumul − son trimestre seul, `depot`)."""
    axe: str
    ligne: str
    membre: str
    libelle: str
    periode: str
    ancien: float
    nouveau: float
    depot_ancien: str
    depot: str


@dataclass(frozen=True)
class Perimetre:
    """Le périmètre d'une série (axe × ligne) : le découpage de référence (le plus récent), le nombre de
    découpages successifs, les transitions typées, la date d'où la série est comparable, et ce que la
    série comparable EXCLUT, en clair (périodes d'avant une rupture, membres d'un découpage antérieur,
    périodes incomplètes, douze mois non établis), et les acquisitions qu'elle inclut."""
    axe: str
    ligne: str
    membres_de_reference: tuple[str, ...]
    decoupages_successifs: int
    transitions: tuple[Transition, ...]
    comparable_depuis: str
    exclut: tuple[str, ...]
    acquisitions: tuple[Acquisition, ...] = ()


@dataclass(frozen=True)
class NonRattache:
    """Un fait publié sur un axe relevé dont le concept n'a pas de ligne du gabarit : listé, jamais perdu."""
    axe: str
    membre: str
    periode: str
    concept: str
    valeur: float
    depot: str


@dataclass(frozen=True)
class Ventilation:
    """La ventilation publiée d'un émetteur (lot 3) : les cellules de la série servie (le découpage le
    plus récent, plus ce qui a été publié dans un découpage antérieur, marqué), les découpages de chaque
    axe, les raccords, le périmètre, les faits non rattachés, et ce qui n'a pas pu être lu."""
    statut: str
    axes: tuple[str, ...]
    cellules: tuple[CelluleVentilee, ...] = ()
    decoupages: tuple[Decoupage, ...] = ()
    raccords: tuple[Raccord, ...] = ()
    perimetres: tuple[Perimetre, ...] = ()
    non_rattaches: tuple[NonRattache, ...] = ()
    acquisitions: tuple[Acquisition, ...] = ()
    sous_details: int = 0                  # faits portant un axe de plus (comptés, jamais relevés)
    conflits: tuple[str, ...] = ()         # hiérarchie déclarée contradictoire, dite
    refus: tuple[str, ...] = ()            # rapports illisibles, invariants rompus
    rapports: tuple[tuple[str, str, str], ...] = ()   # (dépôt, formulaire, publié le) lus
    refaits: tuple[Refait, ...] = ()       # 2.6.0 : périodes refaites par la société, nommées

    def cellule(self, axe: str, ligne: str, membre: str, periode: str) -> CelluleVentilee | None:
        for c in self.cellules:
            if (c.axe, c.ligne, c.membre, c.periode) == (axe, ligne, membre, periode) and c.origine != "anterieur":
                return c
        return None

    def raccord(self, axe: str, ligne: str, periode: str, decoupage: str = "d1") -> Raccord | None:
        for r in self.raccords:
            if (r.axe, r.ligne, r.periode, r.niveau, r.decoupage) == (axe, ligne, periode, "total", decoupage):
                return r
        return None


@dataclass(frozen=True)
class Manque:
    """Ce qui manque, nommé : l'objet (vocabulaire du référentiel), le détail, et le genre de document
    de la collecte qui le comblerait (`""` : aucune collecte ne le comble dans cette version)."""
    objet: str
    libelle: str
    detail: str
    genre: str = ""
    periodes: tuple[str, ...] = ()   # les dates qu'il touche (fin de période), quand il en a (lot 4)


@dataclass(frozen=True)
class DemandeAuFil:
    """Ce que M4 demande à la collecte au fil du dossier (M3 §2, 1 bis) : un genre de document (vocabulaire
    de la collecte), depuis quelle date, les règles du référentiel qui l'ont fait demander et pourquoi."""
    genre: str
    depuis: str
    regles: tuple[str, ...]
    motif: str


@dataclass(frozen=True)
class VueComptes:
    """Les comptes d'un dossier établis depuis son recueil, au début d'un passage, et ce qu'ils font
    demander. `erreur` : les comptes n'ont pas pu être établis (le pas échoue, motif nommé)."""
    emetteur: str
    comptes: Any = None                       # Comptes | None
    demandes: tuple[DemandeAuFil, ...] = ()
    erreur: str = ""


@dataclass(frozen=True)
class Comptes:
    emetteur: str
    etat: str
    famille: Famille
    document: str                     # l'empreinte du document de la collecte lu (données structurées)
    periodes: tuple[Periode, ...] = ()
    cases: tuple[Case, ...] = ()
    bouclages: tuple[Bouclage, ...] = ()
    classements: tuple[Classement, ...] = ()
    manques: tuple[Manque, ...] = ()
    participations: tuple[Participation, ...] = ()
    ventilation: Ventilation | None = None     # None : famille sans gabarit ou aucun compte reconstitué
    version_gabarit: str = ""
    version_referentiel: str = ""
    version_contrat: str = VERSION_CONTRAT
    entrees: tuple[str, ...] = ()     # 2.7.0 : les empreintes des pièces du recueil lues (triées)
    monnaie: str = ""                 # 2.9.0 : la monnaie des comptes (trois lettres), celle de toutes les cases

    def case(self, ligne: str, periode: str) -> Case | None:
        for c in self.cases:
            if c.ligne == ligne and c.periode == periode:
                return c
        return None


_SIGNES = {"": "$", "USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥"}


def signe(monnaie: str) -> str:
    """Comment s'écrit la monnaie des comptes à l'écran (vide : des comptes d'avant la 2.9.0, tous en dollars)."""
    return _SIGNES.get(monnaie, monnaie)


def besoins_initiaux() -> list[dict[str, Any]]:
    """Ce que le module demande pour ouvrir un dossier : une liste de genres de document (vocabulaire
    de la collecte), avec `depuis` pour un genre qui s'étend dans le temps. Une copie, jamais le
    référentiel lui-même."""
    with _REFERENTIEL.open(encoding="utf-8") as f:
        return [dict(b) for b in json.load(f)["besoins_initiaux"]]


def etablir_comptes(faits: Mapping[str, Any], *, emetteur: str, document: str,
                    code_activite: int | None = None,
                    correction: Mapping[str, str] | None = None,
                    rapports: Sequence[Mapping[str, Any]] = ()) -> Comptes:
    """Les comptes d'un émetteur, depuis ses données comptables structurées déjà lues (concept → points
    déposés). Pur : ni base, ni réseau, ni modèle. `code_activite` : le code d'activité du registre, en
    recoupement de la famille. `correction` : {famille, auteur, motif} — votre correction de la famille,
    qui l'emporte. `rapports` : les données détaillées des rapports rangées par la collecte, chacun
    {document, depot, publie_le, formulaire, fichiers : {nom : octets}} — la règle des titres de
    participation et la ventilation les lisent ; sans eux, rien n'est séparé ni ventilé, et les manques
    sont nommés."""
    from . import coeur
    return coeur.etablir(faits, emetteur=emetteur, document=document, code_activite=code_activite,
                         correction=correction, rapports=rapports)


def ratios(comptes: Comptes) -> dict[str, Any]:
    """Les ratios maison, RECALCULÉS à chaque lecture depuis les cases (jamais rangés) : une ligne par
    exercice et les ratios de synthèse, chacun établi ou absent avec son motif, et la version de leurs
    conventions."""
    from . import coeur
    return coeur.ratios(comptes)


def empreinte(comptes: Comptes) -> tuple:
    """Ce qui fait que des comptes sont les MÊMES que d'autres : versions (gabarit, référentiel, ratios,
    contrat), famille, document lu, cases, reclassements. Changer une convention change l'empreinte."""
    from . import coeur
    return coeur.empreinte(comptes)


# ── Lot 4 : les demandes au fil du dossier et le pas du chef de dossier ─────────────────────────────

def demandes_au_fil(comptes: Comptes) -> tuple[DemandeAuFil, ...]:
    """Ce que M4 demande à la collecte au vu des comptes établis (pur, sans modèle) : les comptes
    intermédiaires depuis la clôture quand des cases en viennent ; les données détaillées des rapports
    depuis la clôture quand un manque touche la clôture ou après ; les seuls rapports annuels antérieurs
    quand il ne reste qu'un manque d'avant la clôture. Règles : `referentiel.json`."""
    from . import coeur
    return coeur.demandes_au_fil(comptes)


def cloture(comptes: Comptes) -> str:
    """La date d'où M4 compte « depuis la clôture » : la fin du dernier exercice reconstitué ; sans
    exercice, la plus ancienne des périodes intermédiaires ; sans rien, "". Lue par les modules qui
    demandent eux aussi « depuis la clôture » (M5, 2026-12-11) : une seule définition, celle de M4.
    Ajout d'une lecture : l'objet `Comptes` ne change pas, la version du contrat non plus."""
    from . import coeur
    return coeur._cloture(comptes)


async def vue_comptes(recueil_depot: Any, emetteur: str, *,
                      correction: Mapping[str, str] | None = None) -> VueComptes:
    """Les comptes d'un dossier, établis depuis ce que sa collecte a rangé (les données structurées les
    plus récentes, les données détaillées de chaque rapport), et ce qu'ils font demander. Lit le recueil
    par son contrat ; n'écrit rien. `correction` : la correction de famille en vigueur
    (`correction_en_vigueur`). Une panne se rend dans `erreur`, elle ne lève pas."""
    from . import dossier
    return await dossier.vue_comptes(recueil_depot, emetteur, correction=correction)


def pas_comptes(nom: str, emetteur: str, vue: VueComptes | None, vue_recueil: Any, envoi: Any, *,
                apres: tuple[str, ...] = ()) -> Any:
    """Le pas des comptes déclaré au chef de dossier (charte, point 8). Il demande à la collecte ce qui
    lui manque (dans `envoi`, rangé par l'appelant avec l'état du dossier) et reste « en cours » tant
    qu'une demande attend ; une demande de plus lancée en route est journalisée. Puis « fait », ou
    « indisponible » quand un manque reste nommé (la réserve le dit). `vue` None : les comptes n'ont pas
    été établis à ce passage, le pas attend le suivant."""
    from . import dossier
    return dossier.pas_comptes(nom, emetteur, vue, vue_recueil, envoi, apres=apres)


# ── Lot 5 : le classement des comptes établis et les corrections de famille ──────────────────────────

@dataclass(frozen=True)
class Etablissement:
    """Une version classée des comptes d'un émetteur : les comptes tels qu'établis, ce qu'ils faisaient
    demander, la date, et l'empreinte (le JSON canonique des deux) qui dit si une version est la même
    qu'une autre. Ajout seul : refaire les comptes classe une version de plus, jamais une réécriture."""
    emetteur: str
    empreinte: str
    etabli_le: str
    comptes: Comptes
    demandes: tuple[DemandeAuFil, ...] = ()


@dataclass(frozen=True)
class CorrectionFamille:
    """Votre correction de la famille de comptes : la plus récente l'emporte, les autres restent lisibles."""
    emetteur: str
    famille: str
    auteur: str
    motif: str
    le: str


class Depot(Protocol):
    """Où le module classe. Établissements et corrections sont en AJOUT SEUL, dans l'ordre d'arrivée.
    `etablissements` rend les en-têtes {rang, empreinte, etabli_le} dans l'ordre ; `etablissement` une
    version entière par son rang ; les lignes sont celles de `rangement` (formes JSON du contrat)."""

    async def ranger_etablissement(self, ligne: Mapping[str, Any]) -> None: ...

    async def etablissements(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    async def etablissement(self, emetteur: str, rang: int) -> Mapping[str, Any] | None: ...

    async def ajouter_correction(self, ligne: Mapping[str, Any]) -> None: ...

    async def corrections(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...


class DepotMemoire:
    """Dépôt en mémoire : celui des contrôles et de la société fictive (aucune base). Il copie en JSON à
    l'entrée et à la sortie, comme la base : rien de ce qu'on lui donne ne peut être modifié après coup."""

    def __init__(self) -> None:
        self._etablissements: list[str] = []
        self._corrections: list[str] = []

    async def ranger_etablissement(self, ligne: Mapping[str, Any]) -> None:
        self._etablissements.append(json.dumps(ligne, ensure_ascii=False, allow_nan=False))

    async def etablissements(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        rendus = []
        for rang, texte in enumerate(self._etablissements, start=1):
            l = json.loads(texte)
            if l["emetteur"] == emetteur:
                rendus.append({"rang": rang, "empreinte": l["empreinte"], "etabli_le": l["etabli_le"]})
        return rendus

    async def etablissement(self, emetteur: str, rang: int) -> Mapping[str, Any] | None:
        if not 1 <= rang <= len(self._etablissements):
            return None
        l = json.loads(self._etablissements[rang - 1])
        return l if l["emetteur"] == emetteur else None

    async def ajouter_correction(self, ligne: Mapping[str, Any]) -> None:
        self._corrections.append(json.dumps(ligne, ensure_ascii=False))

    async def corrections(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [l for l in map(json.loads, self._corrections) if l["emetteur"] == emetteur]


def depot_base(connexion: Any) -> Depot:
    """Le dépôt en base (tables `comptes_*`, migration 066) sur une connexion que l'appelant possède."""
    from .depot_base import DepotBase
    return DepotBase(connexion)


async def ranger(depot: Depot, vue: VueComptes | None, *, le: str) -> Etablissement | None:
    """Classe les comptes d'une vue s'ils diffèrent de la dernière version classée ; rend la version qui
    fait foi. Une vue en panne ou sans comptes : rien n'est classé (None)."""
    from . import rangement
    return await rangement.ranger(depot, vue, le=le)


async def lire_comptes_classes(depot: Depot, emetteur: str) -> Etablissement | None:
    """La version des comptes qui fait foi (la dernière classée), relue à l'identique ; ses ratios se
    recalculent par `ratios(e.comptes)`."""
    from . import rangement
    return await rangement.dernier(depot, emetteur)


async def a_retablir(depot: Depot, emetteur: str, recueil_depot: Any = None) -> bool:
    """Les comptes de l'émetteur sont à (r)établir même si leur pas est fait : aucune version classée, la
    dernière a été établie sous une autre méthode (contrat, référentiel ou gabarit), ou — `recueil_depot` donné —
    le recueil porte d'autres pièces que celles qu'elle a lues (2.7.0 : un rapport arrivé par le courrier)."""
    from . import coeur, dossier
    e = await lire_comptes_classes(depot, emetteur)
    if e is None or coeur.methode_perimee(e.comptes):
        return True
    return recueil_depot is not None and await dossier.entrees(recueil_depot, emetteur) != e.comptes.entrees


async def correction_en_vigueur(depot: Depot, emetteur: str) -> dict[str, str] | None:
    """La correction de famille la plus récente ({famille, auteur, motif}) — à passer à `vue_comptes`."""
    from . import rangement
    return await rangement.correction_en_vigueur(depot, emetteur)


async def corriger_famille(depot: Depot, recueil_depot: Any, emetteur: str, *, famille: str, auteur: str,
                           motif: str, le: str) -> Etablissement | None:
    """Vous corrigez la famille de comptes : la correction est classée, les comptes rétablis avec elle et
    classés. Refusée (`CorrectionRefusee`) pour une famille inconnue, sans auteur ou sans motif."""
    from . import rangement
    return await rangement.corriger_famille(depot, recueil_depot, emetteur, famille=famille, auteur=auteur,
                                            motif=motif, le=le)


async def vue_ecran(depot: Depot, emetteur: str) -> dict[str, Any]:
    """Ce que l'écran montre pour un émetteur : la version qui fait foi (comptes, demandes), les ratios
    recalculés, l'historique des versions, les corrections et les familles. Aucun module ne s'en sert."""
    from . import rangement
    return await rangement.vue_ecran(depot, emetteur)
