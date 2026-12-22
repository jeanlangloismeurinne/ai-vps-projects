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

VERSION_CONTRAT = "1.0.0"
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
