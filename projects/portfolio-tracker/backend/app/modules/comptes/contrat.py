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
(`vue_comptes`) et le pas déclaré au chef de dossier (`pas_comptes`) — `roadmap/V3/M4-comptes-segments.md`.
Rien ici ne connaît une société, un pays, un formulaire ni un concept comptable : ce sont des données
(`referentiel.json`, `gabarit_*.yaml`).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

VERSION_CONTRAT = "2.3.0"
NOM_DU_MODULE = "comptes"

_REFERENTIEL = Path(__file__).resolve().parent / "referentiel.json"

# L'auteur d'une famille déterminée par le système (une correction porte le nom de son auteur).
AUTEUR_SYSTEME = "systeme"

# Ce que le module rend pour un émetteur (`Comptes.etat`).
RECONSTITUES = "reconstitues"                 # au moins une période reconstituée
FAMILLE_SANS_GABARIT = "famille_sans_gabarit"  # une banque : aucune case, jamais des comptes industriels
SANS_DONNEES = "sans_donnees"                  # aucune période lisible dans les données structurées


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
    a changé), `anterieur` (publié dans un découpage antérieur, tel quel, hors de la série). `parent` :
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

    def case(self, ligne: str, periode: str) -> Case | None:
        for c in self.cases:
            if c.ligne == ligne and c.periode == periode:
                return c
        return None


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


async def vue_comptes(recueil_depot: Any, emetteur: str) -> VueComptes:
    """Les comptes d'un dossier, établis depuis ce que sa collecte a rangé (les données structurées les
    plus récentes, les données détaillées de chaque rapport), et ce qu'ils font demander. Lit le recueil
    par son contrat ; n'écrit rien. Une panne se rend dans `erreur`, elle ne lève pas."""
    from . import dossier
    return await dossier.vue_comptes(recueil_depot, emetteur)


def pas_comptes(nom: str, emetteur: str, vue: VueComptes | None, vue_recueil: Any, envoi: Any, *,
                apres: tuple[str, ...] = ()) -> Any:
    """Le pas des comptes déclaré au chef de dossier (charte, point 8). Il demande à la collecte ce qui
    lui manque (dans `envoi`, rangé par l'appelant avec l'état du dossier) et reste « en cours » tant
    qu'une demande attend ; une demande de plus lancée en route est journalisée. Puis « fait », ou
    « indisponible » quand un manque reste nommé (la réserve le dit). `vue` None : les comptes n'ont pas
    été établis à ce passage, le pas attend le suivant."""
    from . import dossier
    return dossier.pas_comptes(nom, emetteur, vue, vue_recueil, envoi, apres=apres)
