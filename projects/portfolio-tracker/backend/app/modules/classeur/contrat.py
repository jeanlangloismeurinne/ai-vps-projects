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
from typing import Any, Mapping, Sequence

from app.modules.carte import contrat as m6
from app.modules.comptes import contrat as m4

VERSION_CONTRAT = "1.0.0"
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
