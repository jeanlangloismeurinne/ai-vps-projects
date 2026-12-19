"""Contrat du module « Modèle de l'entreprise » (M7) : le classeur d'un émetteur.

*Ce que ferait un vrai fonds* : la carte relue, l'analyste ouvre le classeur — une ligne par source de profit, sous
chacune la méthode qui la chiffrera ; la première colonne calée sur les comptes publiés (la somme des lignes redonne
le chiffre d'affaires publié), puis chaque trimestre publié depuis ; la liste des cases vides, chacune avec son poids,
que la recherche (M8) ira remplir. Il ne remplit rien au jugé.

Dossier : `roadmap/V3/M7-modele-entreprise.md` (tri, acceptation H1-H13, arbitrages du 2026-12-19). Architecture :
`ARCHITECTURE.md` (même dossier). Seul fichier que les autres modules, l'ancien code et l'API importent.

Construit par le code, sans modèle de langage (dépense nulle), depuis deux contrats de sortie : la carte retenue de M6
(relevée + vos corrections) et les comptes de M4.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Protocol, Sequence

from app.modules.carte import contrat as m6
from app.modules.comptes import contrat as m4

VERSION_CONTRAT = "1.1.0"   # 1.1.0 (lot 2) : rangement par empreintes, dépôt, pas du chef de dossier ; rien ne change à l'objet
NOM_DU_MODULE = "classeur"

# ── Colonnes ────────────────────────────────────────────────────────────────────────────────────────
EXERCICE = "exercice"        # le dernier exercice déclaré
TRIMESTRE = "trimestre"      # un trimestre publié depuis (publié, ou différence de deux cumuls publiés)
PERIODE = "periode"          # un cumul publié qui ne se décompose pas en trimestres (tel que publié)
PROJECTION = "projection"    # une année projetée
GENRES_DE_COLONNE = (EXERCICE, TRIMESTRE, PERIODE, PROJECTION)
DETAILLE = "detaille"        # étage détaillé (années 1 à 5 par défaut)
CONVERGENCE = "convergence"  # étage de convergence vers l'état normatif

# ── Origine d'une case ──────────────────────────────────────────────────────────────────────────────
PUBLIE = "publie"                        # montant publié par la société (comptes de M4), avec sa pièce
PAR_DIFFERENCE = "par_difference"        # seule ligne qui vend sous un total publié : total − lignes publiées
DIFFERENCE_DE_CUMULS = "difference_de_cumuls"   # un trimestre = deux cumuls publiés soustraits
CALCULE = "calcule"                      # ratio ou somme calculés par le code, formule dite
PAS_ENCORE_VENDU = "pas_encore_vendu"    # zéro, par statut (en développement, en construction, plateforme)
PART_A_ESTIMER = "part_a_estimer"        # plusieurs lignes sous un total publié sans détail : vide, sous contrainte
VIDE = "vide"                            # une hypothèse à remplir (M8)
ORIGINES = (PUBLIE, PAR_DIFFERENCE, DIFFERENCE_DE_CUMULS, CALCULE, PAS_ENCORE_VENDU, PART_A_ESTIMER, VIDE)
ORIGINES_AVEC_VALEUR = (PUBLIE, PAR_DIFFERENCE, DIFFERENCE_DE_CUMULS, CALCULE, PAS_ENCORE_VENDU)

# ── Raccords ────────────────────────────────────────────────────────────────────────────────────────
BOUCLE = "boucle"                        # la somme des lignes égale le total publié
ECART = "ecart"                          # la somme des lignes publiées diffère du total : écart nommé
RESTE_A_REPARTIR = "reste_a_repartir"    # des parts à estimer portent le reste, sous contrainte
PAS_DE_TOTAL = "pas_de_total"            # aucun total publié pour la colonne

# ── Genre d'une ligne ───────────────────────────────────────────────────────────────────────────────
REVENU = "revenu"
COUT = "cout"

# ── État du classeur ────────────────────────────────────────────────────────────────────────────────
ETABLI = "etabli"
PAS_DE_BASE = "pas_de_base"              # aucune colonne publiée (comptes sans compte de résultat) : nommé


class ReferentielInvalide(Exception):
    pass


@dataclass(frozen=True)
class Colonne:
    """Une colonne : publiée (exercice, trimestre, période) ou projetée. `periode_m4` : la période des comptes de M4
    qui la porte (pour un trimestre calculé : les deux cumuls, séparés par « − »)."""
    id: str
    genre: str
    debut: str
    fin: str
    libelle: str
    periode_m4: str = ""
    etage: str = ""


@dataclass(frozen=True)
class Methode:
    """La méthode d'une ligne : ses moteurs et la formule qui les combine. `origine` : `gabarit`, `kit:<id>` ou
    `geste` (changée par M8 ou par vous, avec motif)."""
    id: str
    libelle: str
    moteurs: tuple[str, ...]
    formule: str
    convergence: tuple[str, ...] = ()
    origine: str = "gabarit"
    motif: str = ""


@dataclass(frozen=True)
class Ligne:
    """Une ligne du classeur. `cle` : la clé de la ligne de la carte (ou `("#couts", id)` pour un coût).
    `methodes` : l'historique, la dernière est en vigueur. `rappels` : les éléments de la carte rangés dans la ligne
    sans en faire une (« dans son métier », plateformes)."""
    cle: tuple[str, str]
    nom: str
    niveau: int
    parent: tuple[str, str] | None
    genre: str
    statut: str
    methodes: tuple[Methode, ...]
    membre: str = ""                 # le membre publié qui la porte (comptes de M4), s'il y en a un
    rappels: tuple[str, ...] = ()

    @property
    def methode(self) -> Methode:
        return self.methodes[-1]


@dataclass(frozen=True)
class Case:
    """Une case : ligne × variable × colonne (colonne vide : une hypothèse sans période). Trois valeurs (bas,
    central, haut) quand elle en a une ; une case publiée ou calculée a les trois égales. `pieces` : d'où vient la
    valeur (document, dépôt, concept, période des comptes)."""
    ligne: tuple[str, str]
    variable: str
    colonne: str
    origine: str
    bas: float | None = None
    central: float | None = None
    haut: float | None = None
    pieces: tuple[Mapping[str, Any], ...] = ()
    formule: str = ""


@dataclass(frozen=True)
class Raccord:
    """Le raccord d'une colonne publiée : la somme des lignes du premier niveau contre le total publié."""
    colonne: str
    total: float | None
    somme_connue: float
    reste: float
    statut: str
    detail: str = ""


@dataclass(frozen=True)
class Contrainte:
    """Sous un parent (ou sous le total : `parent` = None), la somme des `parts` à estimer égale `montant` dans la
    colonne : jamais réparti au prorata par le code."""
    colonne: str
    parent: tuple[str, str] | None
    parts: tuple[tuple[str, str], ...]
    montant: float | None


@dataclass(frozen=True)
class Pont:
    """Une colonne où le découpage retenu par la carte n'est pas publié : le découpage publié est montré à côté
    (« Compute & Networking 193,5 = Data Center + une part d'Edge »), le total est respecté."""
    colonne: str
    axe: str
    montants: tuple[tuple[str, str, float], ...]    # (membre, libellé, valeur)


@dataclass(frozen=True)
class Suivi:
    """Un axe de suivi de la carte (Chine, neoclouds…) : hors somme, il informe les hypothèses des lignes qu'il
    nomme ; une case vide jusqu'à ce que M8 le chiffre."""
    nom: str
    angle: str
    parametre: str
    lignes: tuple[tuple[str, str], ...]
    piece: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Commande:
    """Une hypothèse à remplir par M8 : une ligne × une variable (et ses colonnes). `poids` : part de la ligne dans
    le chiffre d'affaires de la dernière colonne publiée (`au_plus` : celle de son parent, la part n'étant pas
    publiée) ; None pour une ligne qui ne vend pas encore. `debats` : les débats de la carte qui la touchent."""
    ligne: tuple[str, str]
    variable: str
    colonnes: tuple[str, ...]
    poids: float | None
    au_plus: bool
    debats: tuple[str, ...] = ()


@dataclass(frozen=True)
class Classeur:
    emetteur: str
    etat: str
    colonnes: tuple[Colonne, ...]
    lignes: tuple[Ligne, ...]
    cases: tuple[Case, ...]
    raccords: tuple[Raccord, ...]
    contraintes: tuple[Contrainte, ...]
    ponts: tuple[Pont, ...]
    suivis: tuple[Suivi, ...]
    commande: tuple[Commande, ...]
    ecartes: tuple[tuple[str, str], ...]        # (élément de la carte, motif) : jamais compté
    signaux: tuple[str, ...]
    raison: str
    carte: str                                  # empreinte de la carte retenue lue
    comptes: str                                # empreinte des comptes lus
    specialite: str
    version_referentiel: str
    version_contrat: str = VERSION_CONTRAT

    def case(self, ligne: tuple[str, str], variable: str, colonne: str) -> Case | None:
        for c in self.cases:
            if c.ligne == ligne and c.variable == variable and c.colonne == colonne:
                return c
        return None

    def ligne(self, cle: tuple[str, str]) -> Ligne | None:
        return next((x for x in self.lignes if x.cle == cle), None)

    def colonnes_publiees(self) -> tuple[Colonne, ...]:
        return tuple(c for c in self.colonnes if c.genre != PROJECTION)


def referentiel() -> dict[str, Any]:
    """Le référentiel du classeur, validé (`ReferentielInvalide` sinon)."""
    from . import coeur
    return coeur.referentiel()


def etablir(carte: m6.Carte, gestes: Sequence[m6.Geste], comptes: m4.Comptes | None, *, specialite: str = "",
            referentiel_: Mapping[str, Any] | None = None) -> Classeur:
    """Le classeur d'un émetteur : la carte retenue (la carte relevée et vos corrections, rejouées), les comptes de
    M4, la spécialité de l'émetteur (son kit, s'il en existe un). Pure, sans dépense."""
    from . import coeur
    return coeur.etablir(carte, gestes, comptes, specialite=specialite, ref=referentiel_)


def empreinte(classeur: Classeur) -> tuple:
    """Ce qui fait qu'un classeur est le même : ses versions et ce qu'il a lu."""
    return (classeur.version_contrat, classeur.version_referentiel, classeur.carte, classeur.comptes,
            classeur.specialite)


# ── Dans le dossier (lot 2) ─────────────────────────────────────────────────────────────────────────

def cle(carte: m6.Carte, gestes: Sequence[m6.Geste], comptes: m4.Comptes | None, *, specialite: str = "",
        referentiel_: Mapping[str, Any] | None = None) -> str:
    """La clé de rangement du classeur de ces entrées, SANS l'établir : la carte retenue (relevée + corrections),
    les comptes, la spécialité, les versions du contrat et du référentiel. Même clé : même classeur."""
    from . import coeur
    return coeur.cle_a_venir(carte, gestes, comptes, specialite=specialite, ref=referentiel_)


class ClasseurRefuse(ValueError):
    """Un classeur qui contredit le contrat, ou dont la clé est déjà rangée : refusé AVANT d'être rangé."""


@dataclass(frozen=True)
class ClasseurRange:
    """Un classeur rangé avec ce qu'il a lu : `cle` (voir `cle`), la carte vue chez M6 (son rang et son empreinte) et le
    nombre de corrections de votre validation rejouées. Rangé tel qu'établi, relu à l'identique."""
    rang: int
    emetteur: str
    cle: str
    le: str
    carte_rang: int
    carte_empreinte: str
    corrections: int
    classeur: Classeur


@dataclass(frozen=True)
class VueClasseur:
    """Ce que le pas du classeur sait à ce passage (calculé par l'appelant, avant le pas) : le classeur en vigueur,
    s'il a été établi à CE passage (`nouveau` : une clé neuve, le pas déjà fait se rouvre), ce qui l'attend, ou la
    panne nommée."""
    emetteur: str
    rangee: ClasseurRange | None = None
    a_jour: bool = False
    nouveau: bool = False
    attente: str = ""
    erreur: str = ""
    sans_carte: bool = False     # la carte n'est pas lue (jamais relevée, sans passage, en échec) : rien à chiffrer


class Depot(Protocol):
    """Le rangement du classeur (table `chiffrage_classeurs`, migration 071) : en ajout seul. Les gestes typés du
    classeur (lot 3) n'ont pas encore de table."""

    async def ranger_classeur(self, ligne: Mapping[str, Any]) -> int: ...

    async def classeurs(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    async def classeur(self, emetteur: str, rang: int) -> Mapping[str, Any] | None: ...


class DepotMemoire:
    """Le même rangement en mémoire (contrôles ; passage sans base). Ajout seul, ordre d'arrivée ; refuse comme la
    base une clé déjà rangée pour l'émetteur."""

    def __init__(self) -> None:
        self.lignes: list[dict[str, Any]] = []

    async def ranger_classeur(self, ligne: Mapping[str, Any]) -> int:
        import json
        if any(l["emetteur"] == ligne["emetteur"] and l["cle"] == ligne["cle"] for l in self.lignes):
            raise ValueError("clé déjà rangée pour cet émetteur")   # la base refuse aussi (unicité)
        self.lignes.append({"rang": len(self.lignes) + 1, **json.loads(json.dumps(dict(ligne)))})
        return len(self.lignes)

    async def classeurs(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{"rang": l["rang"], "cle": l["cle"], "le": l["le"]} for l in self.lignes if l["emetteur"] == emetteur]

    async def classeur(self, emetteur: str, rang: int) -> Mapping[str, Any] | None:
        for l in self.lignes:
            if l["emetteur"] == emetteur and l["rang"] == rang:
                return {k: v for k, v in l.items() if k != "rang"}
        return None


def depot_base(connexion: Any) -> Depot:
    """Le rangement en base sur une connexion que l'appelant possède (migration 071)."""
    from .depot_base import DepotBase
    return DepotBase(connexion)


async def etablir_au_dossier(depot: Depot, *, carte_depot: m6.Depot, comptes: m4.Comptes | None, emetteur: str,
                             le: str, specialite: str = "", validation_requise: bool = True) -> VueClasseur:
    """Le classeur d'un émetteur à ce passage : gratuit (aucun modèle). Il attend — sans comptes, sans carte lue,
    sans votre validation de la carte en vigueur — et ne se fait jamais au jugé ; sinon il est établi depuis la
    carte retenue (relevée + corrections de votre validation, lues par le contrat de M6) et les comptes (M4) et rangé
    sous sa clé ; la même clé, rien n'est refait. `carte_depot` : le rangement de la carte (M6). `validation_requise`
    faux : la lecture humaine de la carte est coupée, la carte relevée suffit (aucune correction à rejouer)."""
    from . import dossier
    return await dossier.etablir_au_dossier(depot, carte_depot=carte_depot, comptes=comptes, emetteur=emetteur,
                                            le=le, specialite=specialite, validation_requise=validation_requise)


def pas_classeur(nom: str, vue: VueClasseur | None, *, apres: tuple[str, ...] = ()) -> Any:
    """Le pas du classeur déclaré au chef de dossier (H11) : après le pas de la carte, dont votre validation est la
    lecture humaine ; dépense nulle. « Fait » quand le classeur est établi, « indisponible » (le manque nommé) quand
    les comptes n'ont pas de base. Rouvert par l'appelant quand une clé neuve est rangée (`VueClasseur.nouveau`)."""
    from . import dossier
    return dossier.pas_classeur(nom, vue, apres=apres)


async def classeur_en_vigueur(depot: Depot, emetteur: str, *, cle_: str) -> ClasseurRange | None:
    """Le classeur rangé sous la clé `cle_` (voir `cle`) : celui des entrées d'aujourd'hui, relu à l'identique."""
    from . import rangement
    return await rangement.de_cle(depot, emetteur, cle_)


async def classeurs_ranges(depot: Depot, emetteur: str) -> list[ClasseurRange]:
    """Tous les classeurs rangés de l'émetteur, dans l'ordre où ils ont été établis : l'ancien reste lisible."""
    from . import rangement
    return await rangement.rangees(depot, emetteur)
