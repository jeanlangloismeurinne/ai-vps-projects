"""Contrat du module « Recherche ciblée » (M8) : ce que la recherche rend pour la commande d'un classeur.

*Ce que ferait un vrai fonds* : le modélisateur remet à l'analyste la liste des cases vides du classeur, triée par poids.
L'analyste cherche d'abord dans le dossier, puis au dehors ; il rend trois chiffres (bas, central, haut) avec la pièce
de chacun, ou la méthode qui les a produits ; introuvable, il dit où il a cherché et propose une autre méthode. Le
directeur de la recherche ne relit pas chaque case : il revoit les quelques moteurs qui font la valeur, le pont avec le
consensus et les exceptions, signe, et tient la qualité par sondage (arbitrage du 2026-12-22, « pilotage senior »).

Dossier : `roadmap/V3/M8-recherche-ciblee.md` (tri, acceptation I1-I14, arbitrages du 2026-12-22). Architecture :
`ARCHITECTURE.md` (même dossier). Seul fichier que les autres modules, l'ancien code et l'API importent.

Lot 1 : le contrat et le cœur PURS (aucune base, aucun réseau, aucun modèle) — le périmètre d'un passage, les
vérifications du code sur une fiche, le repère extérieur (année 1 face au consensus) et la synthèse d'une société.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from app.modules.classeur import contrat as m7
from app.modules.recueil import contrat as m2

VERSION_CONTRAT = "1.19.0"   # 1.19.0 (2026-12-24) : seconde lecture de chaque fait ; une estimation se révise depuis la dernière. 1.18.0 (2026-12-24) : la page de synthèse, vos corrections et votre accord ; le travail de fond (080). 1.17.0 (2026-12-23) : lignes pas encore vendues (calendrier, probabilité, ventes au pic). 1.16.0 (2026-12-23) : coûts, société et long terme jugés ensemble (079). 1.15.0 (2026-12-23) : estimations rangées, périmées, acceptées (078). 1.14.0 (2026-12-23) : `enqueter`, l'enquête de bout en bout sur une ligne. 1.13.0 (lot 4b-4 suite, Q11-Q14, 2026-12-23) : toute grandeur lue au dossier avant de partir au dehors, une chemise du dehors par décomposition, un organisme sur sa propre page répond de ses chiffres, mots de la durée donnés par la proposition ; 1.12.0 (lot 4b-4, 2026-12-23) : la recherche des grandeurs d'une décomposition gardée (courses au dehors, durée lue au dossier d'abord, sources combinées, colonnes non couvertes vides et nommées, contrôle des ordres de grandeur par le module `ordres`) ; 1.11.0 (2026-12-22) : plus de plafond de mots pour une recherche au web ouvert (contrat M2 1.3.0 : le plafond est propre au genre) — `mots_a_raccourcir` retiré ; 1.10.0 (lot 4b-3quater) : une phrase de recherche trop longue ne refuse plus, elle est à raccourcir (4b-4) ; 1.9.0 (lot 4b-3ter) : un seul compte (unités = clients), la durée ajoutée hors plafond ; 1.8.0 (lot 4b-3bis) : la durée complétée par le code (un flux × un prix par période), stabilité = gardée aux deux passages ; 1.7.0 (lot 4b-3) : étape 3 en champs fixes (périmètre, publieur et son genre), circularité et plafond d'ingrédients par le code, concordance de deux passages ; 1.6.0 (lot 4b-2) : étape 0, la suite d'un introuvable par la carte de publiabilité, rechange retirée de la proposition ; 1.2.0 : pente des coûts, calendrier propre, écart d'un chiffre seul ; 1.3.0 (lot 3) : le dehors ;
#                             1.4.0 (lot 4) : modélisation, classe de référence, clé de répartition, consensus reconstitué, rechange ;
#                             1.5.0 (lot 4b-1) : la proposition par le modèle (méthode de rechange, ingrédients à chercher)
NOM_DU_MODULE = "recherche"

# ── Le sort d'une fiche ─────────────────────────────────────────────────────────────────────────────
TROUVEE = "trouvee"                  # bas / central / haut, chacun avec sa pièce
ESTIMEE = "estimee"                  # trois valeurs produites par une méthode du catalogue, ingrédients avec pièce
INTROUVABLE = "introuvable"          # recherches faites, nommées ; une méthode de rechange proposée si possible
DEJA_AU_DOSSIER = "deja_au_dossier"  # la pièce existait avant la recherche : défaut de rangement renvoyé à M3
SORTS = (TROUVEE, ESTIMEE, INTROUVABLE, DEJA_AU_DOSSIER)
SORTS_AVEC_VALEUR = (TROUVEE, ESTIMEE)

# ── Où l'on a cherché ───────────────────────────────────────────────────────────────────────────────
DOSSIER = "dossier"      # les documents déjà rangés (M3)
DEHORS = "dehors"        # une recherche ciblée par la collecte (M2)
LIEUX = (DOSSIER, DEHORS)

# ── Le rang d'une source (arbitrage n° 4 du 2026-12-22) ─────────────────────────────────────────────
SOCIETE = "societe"              # ce que la société affirme sous sa responsabilité (dépôts, présentations, appels)
TIERS_PUBLIE = "tiers_publie"    # concurrents et clients, sous leur responsabilité
CABINET_CITE = "cabinet_cite"    # presse ou dépôt citant un cabinet d'études : cabinet et date obligatoires
RANGS_DE_SOURCE = (SOCIETE, TIERS_PUBLIE, CABINET_CITE)

# ── Ce que la synthèse fait d'une fiche (arbitrage n° 2 du 2026-12-22, pilotage senior) ─────────────
ENTREE_SEULE = "entree_seule"    # pièce vérifiée, aucun signal : entre au classeur, marquée, annulable
EXCEPTION = "exception"          # un signal : attend votre regard sur la page de synthèse
HORS_PERIMETRE = "hors_perimetre"   # au-delà de 90 % du CA : tendance passée publiée, marquée comme telle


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
class Valeur:
    """Les trois valeurs d'une colonne (colonne vide : une hypothèse sans période)."""
    colonne: str
    bas: float
    central: float
    haut: float


@dataclass(frozen=True)
class RechercheFaite:
    """Une recherche, nommée : où, avec quels mots, et ce qu'elle a rendu (« rien » est une réponse)."""
    lieu: str
    requete: str
    rendu: str


@dataclass(frozen=True)
class Fiche:
    """La réponse de la recherche à UNE hypothèse commandée (ligne × variable de la commande de M7).
    `methode` : pour une fiche estimée, la méthode de fourchette (classe de référence, dispersion observée, récit
    chiffré) ; `methode_proposee` : pour une introuvable, la méthode de rechange de la ligne (référentiel de M7)."""
    ligne: tuple[str, str]
    variable: str
    sort: str
    valeurs: tuple[Valeur, ...] = ()
    pieces: tuple[Piece, ...] = ()
    recherches: tuple[RechercheFaite, ...] = ()
    methode: str = ""
    methode_proposee: str = ""
    motif: str = ""
    autres_methodes: tuple[tuple[str, float], ...] = ()   # triangulation : (méthode, central de l'année 1)
    sujet_au_dehors: str = ""   # lot 3 : les mots de recherche au dehors proposés par la lecture du dossier (non vérifiés)
    modelisation: Any = None    # lot 4 : la `Modelisation` qui a produit (ou tenté) la valeur, avec ses ingrédients

    def valeur(self, colonne: str) -> Valeur | None:
        for v in self.valeurs:
            if v.colonne == colonne:
                return v
        return None


@dataclass(frozen=True)
class Perimetre:
    """Le périmètre d'un passage (arbitrage n° 1) : les hypothèses à chercher, dans l'ordre ; celles laissées à la
    tendance passée ; la passe légère des lignes sans poids (et leurs autres hypothèses, en attente de leur poids
    provisoire) ; la part du chiffre d'affaires de base couverte par les lignes retenues."""
    dans: tuple[m7.Commande, ...]
    hors: tuple[m7.Commande, ...]
    passe_legere: tuple[m7.Commande, ...]
    en_attente: tuple[m7.Commande, ...]
    couverture: float
    motifs: Mapping[tuple[tuple[str, str], str], str]   # (ligne, variable) → pourquoi dans le périmètre


@dataclass(frozen=True)
class Repere:
    """L'année 1 issue des hypothèses face au consensus et à la prévision de la direction (I9). `couverture` : la part
    du chiffre d'affaires de base des lignes que le code sait calculer ; sous le seuil, la comparaison est dite
    partielle, jamais tranchée."""
    colonne: str
    bas: float | None
    central: float | None
    haut: float | None
    couverture: float
    lignes_non_calculees: tuple[str, ...]
    consensus: tuple[float, float, float] | None
    prevision: tuple[float, float, float] | None
    statut: str
    detail: str


DANS_LA_FOURCHETTE = "dans_la_fourchette"
HORS_FOURCHETTE = "hors_fourchette"
PARTIEL = "partiel"
SANS_REPERE = "sans_repere"
STATUTS_DU_REPERE = (DANS_LA_FOURCHETTE, HORS_FOURCHETTE, PARTIEL, SANS_REPERE)


@dataclass(frozen=True)
class Traitement:
    """Ce que la synthèse fait d'une fiche : entrée seule, ou exception avec ses signaux."""
    fiche: Fiche
    issue: str
    signaux: tuple[str, ...]
    poids: float | None


@dataclass(frozen=True)
class Synthese:
    """La page de synthèse d'une société (I13) : l'année 1 face au consensus, les moteurs les plus lourds, les
    exceptions seulement, le sondage ; ce qui entre seul ; ce que le passage laisse à la tendance passée."""
    emetteur: str
    repere: Repere
    moteurs: tuple[Traitement, ...]
    exceptions: tuple[Traitement, ...]
    sondage: tuple[Traitement, ...]
    entrees_seules: tuple[Traitement, ...]
    hors_perimetre: tuple[m7.Commande, ...]
    en_attente: tuple[m7.Commande, ...]
    sans_reponse: tuple[m7.Commande, ...]
    refusees: tuple[tuple[Fiche, str], ...]
    version_referentiel: str
    version_contrat: str = VERSION_CONTRAT


class ReferentielInvalide(Exception):
    pass


# ── Lot 2 : la lecture du dossier ───────────────────────────────────────────────────────────────────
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


@dataclass(frozen=True)
class Appel:
    """Une lecture du dossier : le groupe d'hypothèses (une ligne du classeur), ce qu'elle a coûté, son issue."""
    groupe: str
    hypotheses: int
    depense_usd: float
    issue: str


@dataclass(frozen=True)
class LectureDuDossier:
    """Ce que la lecture du dossier rend pour un passage : une fiche par hypothèse lue (trouvée, ou introuvable AU
    DOSSIER avec ses recherches nommées), les propositions refusées par le code (nommées), les hypothèses non lues
    (plafond atteint, lecture en échec), la chemise, la dépense."""
    emetteur: str
    chemise: Chemise
    fiches: tuple[Fiche, ...]
    refus: tuple[str, ...]
    non_lues: tuple[tuple[m7.Commande, str], ...]
    appels: tuple[Appel, ...]
    depense_usd: float
    version_referentiel: str
    version_contrat: str = VERSION_CONTRAT


def referentiel() -> dict[str, Any]:
    from app.modules.recherche import coeur
    return coeur.referentiel()


def perimetre(classeur: m7.Classeur, *, pics: Mapping[tuple[str, str], float] | None = None,
              referentiel_: Mapping[str, Any] | None = None) -> Perimetre:
    """Le périmètre d'un passage sur la commande du classeur. `pics` : les ventes au pic (centrales) relevées par la
    passe légère, qui donnent leur rang aux lignes sans poids."""
    from app.modules.recherche import coeur
    return coeur.perimetre(classeur, pics=pics, ref=referentiel_)


def verifier(fiche: Fiche, classeur: m7.Classeur, *, referentiel_: Mapping[str, Any] | None = None) -> tuple[str, ...]:
    """Les signaux du code sur une fiche (vide : rien à redire). Le code vérifie, il ne corrige jamais."""
    from app.modules.recherche import coeur
    return coeur.verifier(fiche, classeur, ref=referentiel_)


def synthese(classeur: m7.Classeur, fiches: Sequence[Fiche], *, graine: str,
             pics: Mapping[tuple[str, str], float] | None = None,
             referentiel_: Mapping[str, Any] | None = None) -> Synthese:
    """LA fonction de lecture du module : la synthèse d'une société pour un passage. `graine` : ce qui rend le
    sondage reproductible (l'empreinte du passage) ; le tirage ne dépend jamais de l'ordre des fiches."""
    from app.modules.recherche import coeur
    return coeur.synthese(classeur, fiches, graine=graine, pics=pics, ref=referentiel_)


async def chemise(depot_connaissance: Any, *, emetteur: str, fiche_emetteur: Any = None,
                  referentiel_: Mapping[str, Any] | None = None) -> Chemise:
    """La chemise d'un passage (gratuite) : les documents lus par M3, d'une source admise par la fiche de l'émetteur,
    en entier, sous le plafond du référentiel."""
    from app.modules.recherche import dossier
    return await dossier.chemise(depot_connaissance, emetteur=emetteur, fiche_emetteur=fiche_emetteur,
                                 ref=referentiel_)


async def lire_le_dossier(depot_connaissance: Any, classeur: m7.Classeur, commandes: Sequence[m7.Commande], *,
                          modele: Any, le: str, auteur: str, chemise_: Chemise | None = None,
                          fiche_emetteur: Any = None, plafond_usd: float | None = None,
                          referentiel_: Mapping[str, Any] | None = None) -> LectureDuDossier:
    """Lot 2 : lit le dossier pour les hypothèses données (dans l'ordre : la plus lourde d'abord), une lecture par
    ligne du classeur, sous le plafond de dépense (celui du référentiel par défaut). Chaque chiffre est cité par M3
    (mot pour mot), écrit dans la phrase citée, mis à l'échelle par le code. `modele` : même forme que le modèle
    réel de M2 (`completer`)."""
    from app.modules.recherche import dossier
    return await dossier.lire(depot_connaissance, classeur, commandes, modele=modele, le=le, auteur=auteur,
                              chemise_=chemise_, fiche_emetteur=fiche_emetteur, plafond_usd=plafond_usd,
                              ref=referentiel_)


# ── Lot 3 : la recherche au dehors ──────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class DemandeAuDehors:
    """Une recherche au dehors, portée à la collecte (M2) : le genre et les mots, la date au-delà de laquelle une
    publication est trop ancienne, les hypothèses qu'elle sert (ligne, variable), d'où viennent ses mots (proposés par
    la lecture du dossier, ou formés par le code) et, si la proposition a été écartée, pourquoi."""
    genre: str
    sujet: str
    depuis: str
    hypotheses: tuple[tuple[tuple[str, str], str], ...]
    origine: str
    ecartee: str = ""

    def demande(self, emetteur: str) -> m2.Demande:
        return m2.Demande(genre=self.genre, emetteur=emetteur, depuis=self.depuis, sujet=self.sujet)


@dataclass(frozen=True)
class LectureDuDehors:
    """Ce que la lecture du dehors rend : une fiche par hypothèse partie au dehors (trouvée, avec le rang de chaque
    source décidé par le code ; ou introuvable, avec les recherches du dossier ET du dehors), les refus nommés, les
    hypothèses non lues, la chemise des documents trouvés, la dépense des lectures (la collecte est déclarée par M2)."""
    emetteur: str
    demandes: tuple[DemandeAuDehors, ...]
    chemise: Chemise
    fiches: tuple[Fiche, ...]
    refus: tuple[str, ...]
    non_lues: tuple[tuple[m7.Commande, str], ...]
    appels: tuple[Appel, ...]
    depense_usd: float
    version_referentiel: str
    version_contrat: str = VERSION_CONTRAT


ORIGINE_LECTURE = "proposés par la lecture du dossier"
ORIGINE_CODE = "nom de la ligne et termes du référentiel"


def demandes_au_dehors(classeur: m7.Classeur, lecture: LectureDuDossier, *, le: str,
                       referentiel_: Mapping[str, Any] | None = None) -> tuple[DemandeAuDehors, ...]:
    """Lot 3 (gratuit) : les recherches à porter au dehors — seulement pour les hypothèses que la lecture du dossier
    a rendues « pas au dossier » (I6) et dont la grandeur se publie au dehors ; une même recherche une seule fois,
    dans l'ordre de la commande."""
    from app.modules.recherche import dehors
    return dehors.demandes(classeur, lecture, le=le, ref=referentiel_)


async def lire_le_dehors(depot_connaissance: Any, classeur: m7.Classeur, lecture: LectureDuDossier,
                         demandes: Sequence[DemandeAuDehors], recueil: m2.Recueil, *, modele: Any, le: str,
                         auteur: str, raison_sociale: str, fiche_emetteur: Any = None,
                         plafond_usd: float | None = None,
                         referentiel_: Mapping[str, Any] | None = None) -> LectureDuDehors:
    """Lot 3 : lit les documents que la collecte a rapportés pour ces demandes (réponses du `recueil`, lus par M3,
    d'une source admise), une lecture par ligne du classeur, documents en tête et consigne ensuite (arbitrage du
    2026-12-22 sur le cache). Le rang de chaque source est décidé par le code : un lieu de la fiche est la société ; la
    page de relations investisseurs d'une autre société, un tiers publié ; tout autre document ne compte que par le
    cabinet qu'il cite, nommé dans la phrase même."""
    from app.modules.recherche import dehors
    return await dehors.lire(depot_connaissance, classeur, lecture, demandes, recueil, modele=modele, le=le,
                             auteur=auteur, raison_sociale=raison_sociale, fiche_emetteur=fiche_emetteur,
                             plafond_usd=plafond_usd, ref=referentiel_)


def fiches_du_passage(lecture: LectureDuDossier, dehors_: LectureDuDehors | None) -> tuple[Fiche, ...]:
    """Les fiches d'un passage : celles du dossier, remplacées par celles du dehors pour les hypothèses parties au
    dehors (une fiche du dehors porte aussi les recherches faites au dossier)."""
    if dehors_ is None:
        return lecture.fiches
    remplacees = {(f.ligne, f.variable): f for f in dehors_.fiches}
    return tuple(remplacees.get((f.ligne, f.variable), f) for f in lecture.fiches)


# ── Lot 4 : approcher ce qu'on ne trouve pas (arbitrages du 2026-12-22 après le lot 3) ────────────────
# *Ce que ferait un vrai fonds* : une grandeur introuvable se reconstruit à partir de grandeurs que quelqu'un publie
# (un produit d'ingrédients dont les unités se composent) ; chaque ingrédient introuvable peut à son tour être
# reconstruit, jusqu'à une profondeur bornée ; au-delà, il est estimé sur une classe de cas comparables. Un chiffre
# publié pour plusieurs lignes réunies se découpe par une clé sourcée. Sans consensus publié, le fonds reconstitue le
# sien à partir des prévisions de courtiers nommés. Une ligne dont la méthode demande ce que personne ne publie prend
# une autre méthode du catalogue. Le modèle propose ; le code vérifie et calcule ; rien n'est générique à une société.
MODELISEE = "modelisee"          # sort d'un ingrédient : sa valeur vient de sa propre modélisation
A_CHERCHER = "a_chercher"        # lot 4b : proposé (nom, unité, définition, mots), pas encore cherché — un manque
SORTS_D_INGREDIENT = (TROUVEE, ESTIMEE, INTROUVABLE, MODELISEE, A_CHERCHER)

# Lot 4b-2 (étape 0) : la suite d'une hypothèse restée introuvable, par la carte de publiabilité du référentiel.
HISTORIQUE = "historique"          # étape 2 : les douze derniers mois publiés, la pente
COMPARABLES = "comparables"        # étape 4 : une classe de référence
DECOMPOSER = "decomposer"          # étape 3 : la proposition par le modèle
REPERE = "repere"                  # ce qu'un tiers publie : se lit, ne se reconstruit jamais
HORS_RECHERCHE = "hors_recherche"  # les comptes (M4) ou un calcul
SORTS_A_DEFAUT = (HISTORIQUE, COMPARABLES, DECOMPOSER, REPERE, HORS_RECHERCHE)
METHODE_MODELISATION = "modelisation"
METHODE_CLASSE = "classe_de_reference"
METHODE_CLE = "cle_de_repartition"
METHODE_CONSENSUS = "consensus_reconstitue"


@dataclass(frozen=True)
class Ingredient:
    """Une grandeur observable d'une modélisation : son nom (ce qu'on irait chercher), son unité (liste fermée du
    référentiel, `modelisation.unites`), son sort, ses valeurs par colonne (colonne vide : la même pour toutes) et
    ses pièces ; estimée, la méthode ; modélisée, sa propre `Modelisation` ; introuvable, les recherches nommées."""
    nom: str
    unite: str
    sort: str
    valeurs: tuple[Valeur, ...] = ()
    pieces: tuple[Piece, ...] = ()
    methode: str = ""
    recherches: tuple[RechercheFaite, ...] = ()
    modelisation: "Modelisation | None" = None
    motif: str = ""
    perimetre: str = ""      # lot 4b-3 : ce que la grandeur couvre (zone, clientèle, produit, période), dit par la proposition
    publieur: str = ""       # lot 4b-3 : qui la publie probablement, nommé (non vérifié avant la recherche)
    genre_du_publieur: str = ""   # lot 4b-3 : genre du publieur, liste fermée `approche.publieurs`
    correspond_a: str = ""   # lot 4b-3 : la variable du classeur que la grandeur mesure (liste fermée de M7) ou « aucune »
    au_dehors: str = ""      # lot 4b : les mots d'une recherche qui trouverait sa publication (non vérifiés)
    complete_par_le_code: bool = False   # lot 4b-3bis : la durée ajoutée par le code (stock = flux × durée), ses mots à formuler par la recherche (4b-4)

    def valeur(self, colonne: str) -> Valeur | None:
        exacte = next((v for v in self.valeurs if v.colonne == colonne), None)
        return exacte or next((v for v in self.valeurs if v.colonne == ""), None)


@dataclass(frozen=True)
class Modelisation:
    """Une grandeur approchée par le produit de ses ingrédients (les facteurs d'unité appliqués par le code). `cible` :
    ce qu'elle approche, nommé ; `motif` : pourquoi (ce qui manquait)."""
    cible: str
    ingredients: tuple[Ingredient, ...]
    motif: str


@dataclass(frozen=True)
class Evaluation:
    """Ce que le code tire d'une modélisation : les valeurs par colonne (bas = produit des bas, haut = produit des
    hauts), les pièces de toutes les feuilles, les signaux (dimension, profondeur, pièce…) et les manques (une colonne
    qu'un ingrédient ne couvre pas, un ingrédient introuvable) ; une modélisation avec un manque ne rend aucune
    valeur."""
    valeurs: tuple[Valeur, ...]
    pieces: tuple[Piece, ...]
    recherches: tuple[RechercheFaite, ...]
    signaux: tuple[str, ...]
    manques: tuple[str, ...]
    profondeur: int
    trous: tuple[str, ...] = ()   # lot 4b-4 (Q9) : les colonnes qu'un ingrédient ne couvre pas, vides et nommées


@dataclass(frozen=True)
class Observation:
    """Un cas comparable d'une classe de référence : qui il est, sa valeur, sa pièce."""
    nom: str
    valeur: float
    piece: Piece


@dataclass(frozen=True)
class ChiffreReuni:
    """Un chiffre publié pour plusieurs lignes réunies (même variable) : les lignes qu'il couvre, ses valeurs, ses
    pièces."""
    variable: str
    lignes: tuple[tuple[str, str], ...]
    valeurs: tuple[Valeur, ...]
    pieces: tuple[Piece, ...]


@dataclass(frozen=True)
class PartDeCle:
    """Les facteurs de la clé pour une ligne, par rôle (`modelisation.repartition.roles` : l'assiette — combien
    d'unités, de patients, de clients — puis l'intensité — combien chacun consomme, durée d'usage)."""
    ligne: tuple[str, str]
    facteurs: tuple[tuple[str, Ingredient], ...]

    def facteur(self, role: str) -> Ingredient | None:
        return next((i for r, i in self.facteurs if r == role), None)


@dataclass(frozen=True)
class Repartition:
    """Le découpage d'un chiffre réuni : la part de chaque ligne (somme 1), les rôles retenus, une fiche estimée par
    ligne ; incomplète, aucune fiche et le chiffre réuni reste un repère sur la somme des lignes (`repere`), nommé."""
    reuni: ChiffreReuni
    roles: tuple[str, ...]
    cle: tuple[tuple[tuple[str, str], float], ...]
    fiches: tuple[Fiche, ...]
    signaux: tuple[str, ...]
    repere: bool


@dataclass(frozen=True)
class PrevisionNommee:
    """La prévision d'un courtier nommé pour une colonne (un exercice), datée, avec sa pièce."""
    courtier: str
    colonne: str
    valeur: float
    date: str
    piece: Piece


@dataclass(frozen=True)
class ConsensusReconstitue:
    """Le consensus que le fonds reconstitue : par colonne, bas / moyenne / haut des prévisions retenues (au moins
    `courtiers_min` courtiers distincts, la plus récente de chacun, de moins de `mois_max` mois) ; les colonnes sous
    le minimum gardent leurs prévisions comme repères nommés ; chaque prévision écartée dit pourquoi."""
    fiche: Fiche | None
    effectifs: tuple[tuple[str, int], ...]
    reperes_seuls: tuple[PrevisionNommee, ...]
    ecartees: tuple[tuple[PrevisionNommee, str], ...]


@dataclass(frozen=True)
class Rechange:
    """Une autre méthode proposée pour une ligne dont la méthode demande ce que personne ne publie : le geste de M7
    (« changer de méthode », à confirmer par vous dans l'aperçu), les hypothèses nouvelles qu'il commande, les
    signaux ; refusée, le motif."""
    ligne: tuple[str, str]
    methode: str
    motif: str
    geste: m7.Geste | None
    nouvelles: tuple[m7.Commande, ...]
    signaux: tuple[str, ...]
    refus: str = ""


def evaluer(modelisation: Modelisation, *, variable: str, colonnes: Sequence[str],
            referentiel_: Mapping[str, Any] | None = None) -> Evaluation:
    """Le code vérifie une modélisation de `variable` (dimensions composées, profondeur, pièces, fourchettes) et en
    calcule les valeurs pour les colonnes demandées (vide : une hypothèse sans période)."""
    from app.modules.recherche import modelisation as M
    return M.evaluer(modelisation, variable=variable, colonnes=colonnes, ref=referentiel_)


def modeliser(fiche: Fiche, modelisation: Modelisation, classeur: m7.Classeur, *,
              referentiel_: Mapping[str, Any] | None = None) -> Fiche:
    """Une fiche introuvable approchée par une modélisation : estimée (méthode « modelisation ») si rien ne manque,
    sinon toujours introuvable, la modélisation et ses manques portés."""
    from app.modules.recherche import modelisation as M
    return M.modeliser(fiche, modelisation, classeur, ref=referentiel_)


def classe_de_reference(nom: str, unite: str, observations: Sequence[Observation], *,
                        referentiel_: Mapping[str, Any] | None = None) -> Ingredient:
    """Un ingrédient estimé sur des cas comparables (quantiles du référentiel) ; trop peu de cas : introuvable, nommé."""
    from app.modules.recherche import modelisation as M
    return M.classe_de_reference(nom, unite, observations, ref=referentiel_)


def repartir(reuni: ChiffreReuni, parts: Sequence[PartDeCle], classeur: m7.Classeur, *,
             referentiel_: Mapping[str, Any] | None = None) -> Repartition:
    """Découpe un chiffre réuni entre ses lignes par une clé dont chaque rôle vient d'une seule source."""
    from app.modules.recherche import modelisation as M
    return M.repartir(reuni, parts, classeur, ref=referentiel_)


def consensus_reconstitue(previsions: Sequence[PrevisionNommee], *, le: str,
                          referentiel_: Mapping[str, Any] | None = None) -> ConsensusReconstitue:
    """Reconstitue le consensus à partir de prévisions de courtiers nommés (arbitrage du 2026-12-22)."""
    from app.modules.recherche import modelisation as M
    return M.consensus_reconstitue(previsions, le=le, ref=referentiel_)


def rechange(classeur: m7.Classeur, ligne: tuple[str, str], methode: str, motif: str, fiches: Sequence[Fiche], *,
             referentiel_: Mapping[str, Any] | None = None) -> Rechange:
    """Vérifie une autre méthode proposée pour une ligne (motivée par ses introuvables) par le rejeu de M7."""
    from app.modules.recherche import modelisation as M
    return M.rechange(classeur, ligne, methode, motif, fiches, ref=referentiel_)


# ── Lot 4b-1 : la proposition par le modèle ───────────────────────────────────────────────────────────
# *Ce que ferait un vrai fonds* : devant une case que ni le dossier ni le dehors ne remplissent, l'analyste se demande
# comment quelqu'un d'autre l'aurait chiffrée : un produit de grandeurs publiées (population × part × prix). Il propose ;
# le modélisateur vérifie que les unités se composent ; les chiffres viennent ensuite, cherchés comme les autres.
# Lot 4b-2 : seules partent les hypothèses que la carte de publiabilité envoie à la décomposition ; la méthode de la
# ligne est fixée par le code (le changement de méthode revient au lot 4b-5, ligne vendue seulement).
@dataclass(frozen=True)
class LigneAApprocher:
    """Une ligne du classeur dont des hypothèses restées introuvables se décomposent (étape 3 : suite `decomposer` à
    la carte de publiabilité, et une dimension). Sa méthode est fixée par le code (lot 4b-2) : la proposition ne la
    change pas."""
    ligne: tuple[str, str]
    modelisables: tuple[m7.Commande, ...]


@dataclass(frozen=True)
class Suite:
    """Lot 4b-2 (étape 0) : une hypothèse restée introuvable qui ne part pas chez le modèle, et pourquoi — sa suite à
    la carte de publiabilité (`SORTS_A_DEFAUT`, sauf `decomposer`)."""
    ligne: tuple[str, str]
    variable: str
    sort: str
    motif: str


@dataclass(frozen=True)
class Approche:
    """Ce que la proposition rend pour un passage : les fiches introuvables portant leur modélisation proposée
    (ingrédients « à chercher »), les suites des introuvables qui ne se décomposent pas (étape 0), les hypothèses sans
    voie (le modèle dit « aucune », motif), les refus du code, les lignes non proposées (plafond, échec), les appels
    et la dépense."""
    emetteur: str
    fiches: tuple[Fiche, ...]
    suites: tuple[Suite, ...]
    sans_voie: tuple[tuple[tuple[str, str], str, str], ...]
    refus: tuple[str, ...]
    non_lues: tuple[tuple[tuple[str, str], str], ...]
    appels: tuple[Appel, ...]
    depense_usd: float
    version_referentiel: str
    version_contrat: str = VERSION_CONTRAT


MEME_FORME, AUTRE_FORME, UNE_FOIS, SANS_VOIE_DEUX_FOIS = (
    "même forme", "autre forme", "gardée une seule fois", "sans voie deux fois")
ISSUES_DE_CONCORDANCE = (MEME_FORME, AUTRE_FORME, UNE_FOIS, SANS_VOIE_DEUX_FOIS)
# Lot 4b-3bis (arbitrage du 2026-12-22, Q1) : la stabilité se mesure par « gardée aux deux passages », quelle que soit
# la forme — deux chemins justes se triangulent (M7), la forme n'est qu'un repère de lecture.
GARDEE_AUX_DEUX = (MEME_FORME, AUTRE_FORME)


@dataclass(frozen=True)
class Concordance:
    """Lot 4b-3 : une hypothèse proposée à deux passages. La FORME d'une décomposition = ses unités, triées (ce que
    le code vérifie ; les noms, libres, sont montrés pour la lecture, jamais comparés). `issue` parmi
    `ISSUES_DE_CONCORDANCE` ; une hypothèse refusée aux deux passages n'y figure pas (ses refus sont nommés dans
    chaque `Approche`)."""
    ligne: tuple[str, str]
    variable: str
    issue: str
    forme_1: tuple[str, ...]
    forme_2: tuple[str, ...]
    noms_1: tuple[str, ...]
    noms_2: tuple[str, ...]


def concordance(premier: "Approche", second: "Approche") -> tuple[Concordance, ...]:
    """Lot 4b-3 (gratuit) : deux passages de la proposition comparés hypothèse par hypothèse."""
    from app.modules.recherche import approche
    return approche.concordance(premier, second)


def suites(classeur: m7.Classeur, fiches: Sequence[Fiche], *,
           referentiel_: Mapping[str, Any] | None = None) -> tuple[Suite, ...]:
    """Lot 4b-2 (gratuit) : la suite de chaque hypothèse commandée restée introuvable qui ne se décompose pas."""
    from app.modules.recherche import approche
    return approche.suites(classeur, fiches, ref=referentiel_)


def a_approcher(classeur: m7.Classeur, fiches: Sequence[Fiche]) -> tuple[LigneAApprocher, ...]:
    """Lot 4b-1 (gratuit) : les lignes dont des hypothèses commandées restent introuvables au bout du passage et se
    décomposent (lot 4b-2 : suite `decomposer` à la carte), dans l'ordre de la commande."""
    from app.modules.recherche import approche
    return approche.a_approcher(classeur, fiches)


async def approcher(classeur: m7.Classeur, fiches: Sequence[Fiche], *, modele: Any, chemise_: Chemise,
                    plafond_usd: float | None = None,
                    referentiel_: Mapping[str, Any] | None = None) -> Approche:
    """Lot 4b-1 : une proposition par ligne à approcher (même début de message que la lecture du dossier : la chemise,
    servie depuis le cache) ; le code vérifie chaque modélisation par ses unités (liste fermée, composées jusqu'à la
    grandeur) et ne garde que ce qui passe. La méthode de la ligne est fixée par le code (lot 4b-2)."""
    from app.modules.recherche import approche
    return await approche.approcher(classeur, fiches, modele=modele, chemise_=chemise_, plafond_usd=plafond_usd,
                                    ref=referentiel_)


# ── Lot 4b-4 : chercher les grandeurs d'une décomposition gardée (arbitrages Q7-Q10 du 2026-12-23) ─────
ORIGINE_PROPOSITION = "proposés avec la décomposition"
ORIGINE_DUREE = "durée ajoutée par le code : nom de la ligne et termes du référentiel"


@dataclass(frozen=True)
class Course:
    """Une recherche d'une ou plusieurs grandeurs (une par phrase distincte) : où, le genre et les mots, la date
    au-delà de laquelle une publication est trop ancienne, d'où viennent les mots, les grandeurs servies (ligne,
    variable, rang de la grandeur dans la décomposition) ; `ecartee` : le motif si la collecte la refuserait (alors
    jamais envoyée)."""
    lieu: str
    genre: str
    sujet: str
    depuis: str
    origine: str
    grandeurs: tuple[tuple[tuple[str, str], str, int], ...]
    ecartee: str = ""

    def demande(self, emetteur: str) -> m2.Demande:
        return m2.Demande(genre=self.genre, emetteur=emetteur, depuis=self.depuis, sujet=self.sujet)


@dataclass(frozen=True)
class GrandeurLue:
    """Le sort d'une grandeur au bout du passage (la mesure de « ce qui se publie ») : trouvée (valeurs, pièces), ou
    introuvable (recherches nommées) ; les documents montrés pour sa course."""
    ligne: tuple[str, str]
    variable: str
    nom: str
    unite: str
    complete_par_le_code: bool
    sort: str
    sujet: str
    documents: int
    recherches: tuple[RechercheFaite, ...] = ()
    valeurs: tuple[Valeur, ...] = ()
    pieces: tuple[Piece, ...] = ()
    methode: str = ""


@dataclass(frozen=True)
class ControleDOrdre:
    """Le verdict du module `ordres` pour une colonne d'une hypothèse estimée par décomposition."""
    ligne: tuple[str, str]
    variable: str
    colonne: str
    refus: tuple[str, ...]
    signaux: tuple[str, ...]
    rapports: tuple[tuple[str, float], ...]


@dataclass(frozen=True)
class LectureDesGrandeurs:
    """Ce que rend la recherche des grandeurs : les courses, une chemise du dehors par décomposition, les fiches recalculées (estimées,
    colonnes non couvertes nommées ; ou introuvables), le sort de chaque grandeur, les contrôles des ordres de grandeur,
    les refus nommés, les non lues, les appels et la dépense des lectures (la collecte est déclarée par M2)."""
    emetteur: str
    courses: tuple[Course, ...]
    chemises: tuple[tuple[tuple[str, str], str, Chemise], ...]   # (ligne, variable) → SES documents (Q13)
    fiches: tuple[Fiche, ...]
    grandeurs: tuple[GrandeurLue, ...]
    controles: tuple[ControleDOrdre, ...]
    refus: tuple[str, ...]
    non_lues: tuple[tuple[tuple[tuple[str, str], str, int], str], ...]
    appels: tuple[Appel, ...]
    depense_usd: float
    version_referentiel: str
    version_contrat: str = VERSION_CONTRAT


def courses_des_grandeurs(classeur: m7.Classeur, fiches: Sequence[Fiche], *, le: str,
                          referentiel_: Mapping[str, Any] | None = None) -> tuple[Course, ...]:
    """Lot 4b-4 (gratuit) : une course au dehors par phrase distincte, pour chaque grandeur « à chercher » des
    décompositions gardées (toute grandeur se cherche : Q7) ; la durée ajoutée par le code reçoit les mots du code."""
    from app.modules.recherche import grandeurs
    return grandeurs.courses_au_dehors(classeur, fiches, le=le, ref=referentiel_)


@dataclass(frozen=True)
class GrandeursAuDossier:
    """Ce que la lecture du dossier rend pour les grandeurs : la proposition, ses grandeurs trouvées portant leurs
    valeurs, les autres toujours « à chercher » avec la recherche faite ; les refus, les non lues, la dépense."""
    approche: "Approche"
    refus: tuple[str, ...]
    non_lues: tuple[tuple[tuple[tuple[str, str], str, int], str], ...]
    appels: tuple[Appel, ...]
    depense_usd: float


async def lire_les_grandeurs_au_dossier(depot_connaissance: Any, classeur: m7.Classeur, approche_: "Approche",
                                        chemise_: Chemise, *, modele: Any, le: str, auteur: str, raison_sociale: str,
                                        plafond_usd: float | None = None,
                                        referentiel_: Mapping[str, Any] | None = None) -> GrandeursAuDossier:
    """Lot 4b-4 : toute grandeur « à chercher » se lit d'abord au dossier de la société (I6) ; seules celles qu'il ne
    donne pas auront une course au dehors (`courses_des_grandeurs` sur la proposition rendue)."""
    from app.modules.recherche import grandeurs
    return await grandeurs.lire_au_dossier(depot_connaissance, classeur, approche_, chemise_, modele=modele, le=le,
                                           auteur=auteur, raison_sociale=raison_sociale, plafond_usd=plafond_usd,
                                           ref=referentiel_)


async def lire_les_grandeurs(depot_connaissance: Any, classeur: m7.Classeur, approche_: "Approche",
                             recueil: m2.Recueil, courses: Sequence[Course], *, modele: Any, le: str, auteur: str,
                             raison_sociale: str, fiche_emetteur: Any = None, plafond_usd: float | None = None,
                             referentiel_: Mapping[str, Any] | None = None) -> LectureDesGrandeurs:
    """Lot 4b-4 : chaque grandeur encore à chercher lue dans les documents rapportés pour les courses de SA
    décomposition (Q13) ; chaque chiffre vérifié par le code ; plusieurs sources combinées (Q9) ;
    le produit recalculé par le code, colonne par colonne ; puis le contrôle des ordres de grandeur (module `ordres`,
    Q10)."""
    from app.modules.recherche import grandeurs
    return await grandeurs.lire(depot_connaissance, classeur, approche_, recueil, courses, modele=modele, le=le,
                                auteur=auteur, raison_sociale=raison_sociale, fiche_emetteur=fiche_emetteur,
                                plafond_usd=plafond_usd, ref=referentiel_)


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
def depots_de_la_page(connexion: Any) -> Any:
    from app.modules.carnet import contrat as CN
    from app.modules.recherche import page
    return page.Depots(depot_des_estimations(connexion), depot_des_hypotheses(connexion), CN.depot_base(connexion), m7.depot_base(connexion))


async def page_de_synthese(depots: Any, vue: m7.VueClasseur, *, le: str, cle: str = "", corrections: Sequence[Any] = ()) -> dict[str, Any]:
    """Ce que vous relisez avant votre accord (année à venir, cinq jugements, exceptions, sondage) ; avec des corrections, l'aperçu. Rien d'écrit."""
    from app.modules.recherche import page
    return await page.montrer(depots, vue, le=le, cle_=cle, corrections=corrections)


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
