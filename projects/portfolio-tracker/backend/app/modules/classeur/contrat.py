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

VERSION_CONTRAT = "1.6.0"   # 1.6.0 (2026-12-25) : une charge jamais déposée est inconnue, pas nulle ; 1.5.0 (2026-12-24) : `monnaie` ; 1.1.0 (lot 2) : rangement par empreintes ; 1.2.0 (lot 3) : vos gestes, rejoués à la lecture ;
                            # 1.3.0 (lot 5) : bas du classeur, repères, approximations, calage, triangulation ;
                            # 1.4.0 (lot 7) : le consensus des analystes lu (origine « prévu par un tiers », clé)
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
SAISI = "saisi"                          # lot 3 : une hypothèse saisie par vous (bas ≤ central ≤ haut, motif dit) ;
                                         # n'existe que dans le classeur RETENU (jamais dans le classeur rangé)
PREVU_PAR_UN_TIERS = "prevu_par_un_tiers"   # lot 7 : la prévision d'un tiers (consensus des analystes), lue par le
                                         # code dans une pièce de M2 : bas ≤ central ≤ haut, pièce obligatoire
ORIGINES = (PUBLIE, PAR_DIFFERENCE, DIFFERENCE_DE_CUMULS, CALCULE, PAS_ENCORE_VENDU, PART_A_ESTIMER, VIDE, SAISI,
            PREVU_PAR_UN_TIERS)
ORIGINES_AVEC_VALEUR = (PUBLIE, PAR_DIFFERENCE, DIFFERENCE_DE_CUMULS, CALCULE, PAS_ENCORE_VENDU)

# ── Raccords ────────────────────────────────────────────────────────────────────────────────────────
BOUCLE = "boucle"                        # la somme des lignes égale le total publié
ECART = "ecart"                          # la somme des lignes publiées diffère du total : écart nommé
RESTE_A_REPARTIR = "reste_a_repartir"    # des parts à estimer portent le reste, sous contrainte
PAS_DE_TOTAL = "pas_de_total"            # aucun total publié pour la colonne

# ── Genre d'une ligne ───────────────────────────────────────────────────────────────────────────────
REVENU = "revenu"
COUT = "cout"
SOCIETE = "societe"     # lot 5 : besoin en fonds de roulement, situation financière, actions, repères
GENRES_DE_LIGNE = (REVENU, COUT, SOCIETE)

# ── État du classeur ────────────────────────────────────────────────────────────────────────────────
ETABLI = "etabli"
PAS_DE_BASE = "pas_de_base"              # aucune colonne publiée (comptes sans compte de résultat) : nommé


# ── Vos gestes sur le classeur (lot 3) ──────────────────────────────────────────────────────────────
CHANGER_METHODE = "changer_methode"      # la ligne prend une autre méthode du référentiel (motif dit)
SAISIR = "saisir"                        # une hypothèse vide (ou une part à estimer) reçoit bas, central, haut
HORS_COMMANDE = "hors_commande"          # une hypothèse sort de la commande de M8 (elle reste vide, motif dit)
GESTES = (CHANGER_METHODE, SAISIR, HORS_COMMANDE)
# La qualification : celle des corrections de la carte (le décompte du directeur de la recherche).
QUALIFICATIONS = m6.QUALIFICATIONS
# Le sort d'un geste rejoué sur un classeur.
APPLIQUE, DEJA_ACQUIS, CONFLIT = m6.APPLIQUE, m6.DEJA_ACQUIS, m6.CONFLIT
SORTS = (APPLIQUE, DEJA_ACQUIS, CONFLIT)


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
    montant_de_base: float | None = None   # lot 5 : une ligne de la société, son montant au dernier exercice (poids)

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
    trianguler: bool = False   # lot 5 : à chiffrer par deux méthodes (poids au moins `triangulation.poids_min`)


@dataclass(frozen=True)
class ConsensusLu:
    """Ce que le dossier donne au classeur du consensus des analystes (lot 7) : le document que M2 a rangé (son
    adaptateur, son adresse, son empreinte, son jour de collecte, sa mention, son contenu brut) ; ou, sans document,
    pourquoi (`manque` : l'indisponibilité nommée par M2, ou « pas encore collecté »)."""
    adaptateur: str = ""
    adresse: str = ""
    empreinte: str = ""
    collecte_le: str = ""
    mention: str = ""
    contenu: bytes = b""
    manque: str = ""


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
    monnaie: str = ""                           # 1.5.0 : celle des comptes (trois lettres ; vide : le dollar, avant la 1.5.0)
    consensus: str = ""                         # lot 7 : empreinte du document du consensus lu (vide : aucun)

    def case(self, ligne: tuple[str, str], variable: str, colonne: str) -> Case | None:
        for c in self.cases:
            if c.ligne == ligne and c.variable == variable and c.colonne == colonne:
                return c
        return None

    def ligne(self, cle: tuple[str, str]) -> Ligne | None:
        return next((x for x in self.lignes if x.cle == cle), None)

    def colonnes_publiees(self) -> tuple[Colonne, ...]:
        return tuple(c for c in self.colonnes if c.genre != PROJECTION)


@dataclass(frozen=True)
class Geste:
    """Un de vos gestes sur le classeur (lot 3). La ligne par sa clé (jamais sa position) ; `variable` et `colonne`
    désignent l'hypothèse (`saisir`, `hors_commande` : toutes ses colonnes) ; `methode` : l'identifiant au
    référentiel (`changer_methode`) ; `bas`, `central`, `haut` : la saisie. Le motif fait partie du geste."""
    genre: str
    ligne: tuple[str, str]
    motif: str
    variable: str = ""
    colonne: str = ""
    methode: str = ""
    bas: float | None = None
    central: float | None = None
    haut: float | None = None


@dataclass(frozen=True)
class GesteRange:
    """Une inscription au journal de vos gestes (ajout seul) : un geste qualifié, ou l'annulation (`annule` : le rang
    du geste annulé, avec son motif). Les gestes en vigueur sont ceux qu'aucune annulation ne vise, dans l'ordre."""
    rang: int
    emetteur: str
    le: str
    auteur: str
    geste: Geste | None = None
    qualification: str = ""
    annule: int = 0
    motif_annulation: str = ""


@dataclass(frozen=True)
class Sort:
    """Ce qu'il advient d'un geste rejoué sur un classeur : son rang dans la suite rejouée (à partir de 1), son sort
    (`SORTS`), le motif (un conflit dit pourquoi le geste ne s'applique plus)."""
    rang: int
    sort: str
    motif: str = ""


# ── Le calage d'une approximation (lot 5, arbitrage du 2026-12-21) ─────────────────────────────────
STABLE = "stable"          # le lien implicite suit sa tendance : l'approximation tient
ERRATIQUE = "erratique"    # le lien varie sans relation : la grandeur n'explique rien, approximation rejetée
FAIBLE = "faible"          # trop peu de colonnes publiées pour juger : dit, jamais présenté comme établi
STATUTS_DE_CALAGE = (STABLE, ERRATIQUE, FAIBLE)


@dataclass(frozen=True)
class Calage:
    """*Ce que ferait un vrai fonds* : avant de croire une approximation, l'analyste regarde si la grandeur observable
    explique les ventes PASSÉES de la ligne. `liens` : (colonne, ventes ÷ grandeur) colonne par colonne ; la tendance
    du lien et la dispersion autour d'elle (`dispersion` : écart type des résidus ÷ lien moyen) ; la fourchette du lien
    pour la période suivante (`bas`, `central`, `haut` : tendance prolongée ± plus grand résidu) ; `hors_echantillon` :
    l'écart relatif entre la dernière colonne et sa prédiction depuis les autres (None : trop peu de colonnes)."""
    statut: str
    liens: tuple[tuple[str, float], ...]
    dispersion: float | None
    bas: float | None
    central: float | None
    haut: float | None
    hors_echantillon: float | None
    predit: bool | None          # la dernière colonne est prédite à `ecart_hors_echantillon_max` près
    motif: str = ""


@dataclass(frozen=True)
class EcartDecompose:
    """Prévu contre réalisé sur une ligne chiffrée par un produit de moteurs : l'écart total (réalisé ÷ prévu) et, par
    moteur, son rapport et sa part de l'écart (en logarithme, les parts somment à 1) — quelle grandeur s'est trompée."""
    total: float
    moteurs: tuple[tuple[str, float, float], ...]   # (variable, réalisé ÷ prévu, part de l'écart)
    motif: str = ""


class GesteRefuse(ValueError):
    """Un geste refusé avant d'être rangé (motif trop court, qualification absente, sans effet, en conflit, classeur
    refait depuis celui que vous avez vu) : le motif le dit, rien n'est écrit."""


def referentiel() -> dict[str, Any]:
    """Le référentiel du classeur, validé (`ReferentielInvalide` sinon)."""
    from . import coeur
    return coeur.referentiel()


def etablir(carte: m6.Carte, gestes: Sequence[m6.Geste], comptes: m4.Comptes | None, *, specialite: str = "",
            referentiel_: Mapping[str, Any] | None = None, consensus: ConsensusLu | None = None) -> Classeur:
    """Le classeur d'un émetteur : la carte retenue (la carte relevée et vos corrections, rejouées), les comptes de
    M4, la spécialité de l'émetteur (son kit, s'il en existe un), le consensus des analystes rangé par M2 (lot 7).
    Pure, sans dépense."""
    from . import coeur
    return coeur.etablir(carte, gestes, comptes, specialite=specialite, ref=referentiel_, consensus=consensus)


def dimension(referentiel_: Mapping[str, Any], methode_: str) -> dict[str, int]:
    """La dimension du produit des moteurs d'une méthode (`produit` au référentiel) : elle doit être celle du chiffre
    d'affaires de la ligne, sinon le référentiel est refusé à la lecture."""
    from . import approximation
    return approximation.dimension(referentiel_, methode_)


def caler(ventes: Sequence[tuple[str, float]], observable: Sequence[tuple[str, float]], *,
          referentiel_: Mapping[str, Any] | None = None) -> Calage:
    """Le calage d'une approximation sur les colonnes publiées : `ventes` de la ligne et `observable` (la grandeur
    publiée qui la porte), par colonne. Pure."""
    from . import approximation
    return approximation.caler(ventes, observable, ref=referentiel_)


def decomposer_ecart(prevu: Mapping[str, float], realise: Mapping[str, float]) -> EcartDecompose:
    """Prévu contre réalisé, moteur par moteur, pour une ligne chiffrée par un produit de moteurs. Pure."""
    from . import approximation
    return approximation.decomposer_ecart(prevu, realise)


def empreinte(classeur: Classeur) -> tuple:
    """Ce qui fait qu'un classeur est le même : ses versions et ce qu'il a lu."""
    return (classeur.version_contrat, classeur.version_referentiel, classeur.carte, classeur.comptes,
            classeur.specialite)


# ── Dans le dossier (lot 2) ─────────────────────────────────────────────────────────────────────────

def cle(carte: m6.Carte, gestes: Sequence[m6.Geste], comptes: m4.Comptes | None, *, specialite: str = "",
        referentiel_: Mapping[str, Any] | None = None, consensus: ConsensusLu | None = None) -> str:
    """La clé de rangement du classeur de ces entrées, SANS l'établir : la carte retenue (relevée + corrections),
    les comptes, la spécialité, les versions du contrat et du référentiel, le document du consensus (lot 7). Même
    clé : même classeur."""
    from . import coeur
    return coeur.cle_a_venir(carte, gestes, comptes, specialite=specialite, ref=referentiel_, consensus=consensus)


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
    """Le rangement du classeur (table `chiffrage_classeurs`, migration 071) et le journal de vos gestes (table
    `chiffrage_gestes`, migration 072) : en ajout seul."""

    async def ranger_classeur(self, ligne: Mapping[str, Any]) -> int: ...

    async def ranger_geste(self, ligne: Mapping[str, Any]) -> int: ...

    async def gestes(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    async def classeurs(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    async def classeur(self, emetteur: str, rang: int) -> Mapping[str, Any] | None: ...


class DepotMemoire:
    """Le même rangement en mémoire (contrôles ; passage sans base). Ajout seul, ordre d'arrivée ; refuse comme la
    base une clé déjà rangée pour l'émetteur."""

    def __init__(self) -> None:
        self.lignes: list[dict[str, Any]] = []
        self.journal: list[dict[str, Any]] = []

    async def ranger_geste(self, ligne: Mapping[str, Any]) -> int:
        import json
        self.journal.append({"rang": len(self.journal) + 1, **json.loads(json.dumps(dict(ligne)))})
        return len(self.journal)

    async def gestes(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [dict(l) for l in self.journal if l["emetteur"] == emetteur]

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
                             le: str, specialite: str = "", validation_requise: bool = True,
                             consensus: ConsensusLu | None = None) -> VueClasseur:
    """Le classeur d'un émetteur à ce passage : gratuit (aucun modèle). Il attend — sans comptes, sans carte lue,
    sans votre validation de la carte en vigueur — et ne se fait jamais au jugé ; sinon il est établi depuis la
    carte retenue (relevée + corrections de votre validation, lues par le contrat de M6) et les comptes (M4) et rangé
    sous sa clé ; la même clé, rien n'est refait. `carte_depot` : le rangement de la carte (M6). `validation_requise`
    faux : la lecture humaine de la carte est coupée, la carte relevée suffit ; les corrections de votre dernière
    validation sont rejouées quand même (celles qui ne s'appliquent plus : nommées en réserve, arbitrage du 2026-12-19).
    `consensus` (lot 7) : le consensus des analystes rangé par M2 (`consensus_du_recueil`), qui entre dans la clé."""
    from . import dossier
    return await dossier.etablir_au_dossier(depot, carte_depot=carte_depot, comptes=comptes, emetteur=emetteur,
                                            le=le, specialite=specialite, validation_requise=validation_requise,
                                            consensus=consensus)


def pas_classeur(nom: str, vue: VueClasseur | None, *, apres: tuple[str, ...] = ()) -> Any:
    """Le pas du classeur déclaré au chef de dossier (H11) : après le pas de la carte, dont votre validation est la
    lecture humaine ; dépense nulle. « Fait » quand le classeur est établi, « indisponible » (le manque nommé) quand
    les comptes n'ont pas de base. Rouvert par l'appelant quand une clé neuve est rangée (`VueClasseur.nouveau`)."""
    from . import dossier
    return dossier.pas_classeur(nom, vue, apres=apres)


async def consensus_du_recueil(recueil_depot: Any, emetteur: str) -> ConsensusLu:
    """Le consensus des analystes que M2 a rangé pour l'émetteur, prêt pour le classeur (lot 7) — ou pourquoi il
    manque (pas encore collecté, indisponibilité nommée, source non admise)."""
    from . import dossier
    return await dossier.consensus_du_recueil(recueil_depot, emetteur)


def pas_consensus(nom: str, emetteur: str, vue_recueil: Any, envoi: Any, *, apres: tuple[str, ...] = ()) -> Any:
    """Le pas du consensus (lot 7) : demande le consensus des analystes à M2 et suit la demande ; personne ne l'attend,
    rien trouvé = indisponible (réserve nommée)."""
    from . import dossier
    return dossier.pas_consensus(nom, emetteur, vue_recueil, envoi, apres=apres)


async def classeur_en_vigueur(depot: Depot, emetteur: str, *, cle_: str) -> ClasseurRange | None:
    """Le classeur rangé sous la clé `cle_` (voir `cle`) : celui des entrées d'aujourd'hui, relu à l'identique."""
    from . import rangement
    return await rangement.de_cle(depot, emetteur, cle_)


async def classeurs_ranges(depot: Depot, emetteur: str) -> list[ClasseurRange]:
    """Tous les classeurs rangés de l'émetteur, dans l'ordre où ils ont été établis : l'ancien reste lisible."""
    from . import rangement
    return await rangement.rangees(depot, emetteur)


async def vue_au_dossier(depot: Depot, *, carte_depot: m6.Depot, comptes: m4.Comptes | None, emetteur: str,
                         specialite: str = "", validation_requise: bool = True,
                         consensus: ConsensusLu | None = None) -> VueClasseur:
    """Le classeur en vigueur d'un émetteur, SANS rien écrire (lecture de l'écran) : mêmes entrées et même clé que
    `etablir_au_dossier` ; pas encore rangé sous cette clé : il attend le passage suivant, et le dit."""
    from . import dossier
    return await dossier.vue_au_dossier(depot, carte_depot=carte_depot, comptes=comptes, emetteur=emetteur,
                                        specialite=specialite, validation_requise=validation_requise,
                                        consensus=consensus)


# ── Vos gestes (lot 3 : H9 seconde moitié, H10) ─────────────────────────────────────────────────────

def retenir(classeur: Classeur, gestes: Sequence[Geste], *, referentiel_: Mapping[str, Any] | None = None
            ) -> tuple[Classeur, tuple[Sort, ...]]:
    """Le classeur RETENU : le classeur établi et vos gestes, rejoués un par un (appliqué, déjà acquis, ou conflit
    nommé — jamais avalé) ; la commande de M8 recalculée. Pure. Le classeur rangé ne change jamais : vos gestes
    s'appliquent à la lecture, et se rejouent sur chaque classeur refait."""
    from . import gestes as G
    return G.retenir(classeur, gestes, ref=referentiel_)


def catalogue_des_methodes(genre: str, *, referentiel_: Mapping[str, Any] | None = None
                           ) -> dict[str, Mapping[str, Any]]:
    """Les méthodes qu'une ligne de ce genre peut prendre par le geste « changer de méthode » (détenteur unique :
    celui que le rejeu des gestes applique). Lecture seule ; n'entre pas dans la clé d'un classeur."""
    from . import gestes as G
    return G.catalogue(referentiel_ if referentiel_ is not None else referentiel(), genre)


async def journal(depot: Depot, emetteur: str) -> list[GesteRange]:
    """Le journal de vos gestes sur le classeur de l'émetteur, dans l'ordre (annulations comprises)."""
    from . import gestes as G
    return await G.journal(depot, emetteur)


def gestes_en_vigueur(inscriptions: Sequence[GesteRange]) -> tuple[GesteRange, ...]:
    """Les gestes qu'aucune annulation ne vise, dans l'ordre où vous les avez joués."""
    from . import gestes as G
    return G.en_vigueur(inscriptions)


async def apercu(depot: Depot, vue: VueClasseur, *, classeur: str, gestes: Sequence[Mapping[str, Any]]
                 ) -> dict[str, Any]:
    """Le classeur après vos gestes en vigueur ET ceux en cours (`gestes`, pas encore rangés), rejoués par le code
    (détenteur unique : l'écran ne recalcule rien), chacun avec son sort. Rien d'écrit. `classeur` : la clé du
    classeur que vous voyez (refait depuis : `GesteRefuse`)."""
    from . import gestes as G
    return await G.apercu(depot, vue, classeur=classeur, gestes=gestes)


async def ranger_geste(depot: Depot, vue: VueClasseur, *, classeur: str, geste: Mapping[str, Any],
                       qualification: str, auteur: str, le: str) -> GesteRange:
    """Range un de vos gestes, après l'avoir rejoué sur le classeur en vigueur : refusé (`GesteRefuse`, motif nommé)
    s'il est mal formé, sans motif suffisant ou sans qualification, sans effet (déjà acquis) ou en conflit, ou si
    le classeur a été refait depuis celui que vous avez vu."""
    from . import gestes as G
    return await G.ranger(depot, vue, classeur=classeur, geste=geste, qualification=qualification, auteur=auteur,
                          le=le)


async def annuler_geste(depot: Depot, emetteur: str, *, rang: int, motif: str, auteur: str, le: str) -> GesteRange:
    """Annule un de vos gestes (inscrit au journal, rien n'est effacé) : refusé si le rang ne désigne pas un geste en
    vigueur, ou sans motif suffisant."""
    from . import gestes as G
    return await G.annuler(depot, emetteur, rang=rang, motif=motif, auteur=auteur, le=le)


async def vue_ecran(depot: Depot, vue: VueClasseur) -> dict[str, Any]:
    """Ce que l'écran du classeur montre (H8, H12) : le classeur retenu (lignes, méthodes, colonnes, cases, raccords,
    ponts, contraintes, axes hors somme, commande de M8 triée, écartés, signaux), ce qui l'attend, le journal de vos
    gestes avec leur sort, les méthodes et variables du référentiel, les bornes des gestes."""
    from . import gestes as G
    return await G.vue_ecran(depot, vue)
