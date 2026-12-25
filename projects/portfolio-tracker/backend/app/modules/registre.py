"""Registre des modules — DÉTENTEUR UNIQUE de leur déclaration.

Ce qu'un module rend, les tables qu'il possède, les contrats qu'il lit et l'ancien code qu'il
reprend sont écrits ICI et nulle part ailleurs. `checks/check_charte_modules.py` confronte ce
registre au disque et aux imports réels : une déclaration fausse rougit, un accès non déclaré aussi.

Bibliothèque standard seulement : la garde charge ce fichier par son chemin, sans importer `app`.
Rien de propre à une société, à un pays ou à une place de cotation n'a sa place ici.

Ajouter un module : `ARCHITECTURE.md` (même dossier), § « Ajouter un module ».
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Module:
    """Déclaration d'un module. `nom` est le nom de son sous-dossier dans `app/modules/`."""

    nom: str
    # Une phrase : l'objet de sortie, celui que `contrat.py` versionne et donne à lire.
    rend: str
    # Préfixe de TOUTES ses tables (se termine par « _ ») ; `None` s'il n'en possède aucune.
    prefixe_tables: str | None = None
    # Noms des modules dont il lit le contrat de sortie.
    lit: tuple[str, ...] = ()
    # Chemins d'import de l'ANCIEN code repris derrière le contrat (ex. `app.knowledge.perimetre`).
    # Dette visible : chaque entrée est un accès que la reconstruction n'a pas encore remplacé.
    reprises: tuple[str, ...] = ()
    # Réservé au chef de dossier : lit tous les contrats, n'en écrit aucun.
    lit_tous_les_contrats: bool = False


MODULES: tuple[Module, ...] = (
    Module(
        nom="chef_de_dossier",
        rend="L'état d'un dossier et son pas suivant, avec la dépense engagée.",
        prefixe_tables="chef_",
        lit_tous_les_contrats=True,
    ),
    Module(
        nom="emetteurs",
        rend="La fiche d'un émetteur : qui il est, où il publie, sa spécialité, et les sources "
             "admises ou révoquées qui valent pour lui.",
        prefixe_tables="emetteurs_",
        lit=("chef_de_dossier",),  # pour déclarer son pas (charte, point 8)
    ),
    Module(
        nom="recueil",
        rend="Le recueil d'un émetteur : à chaque demande (un genre de document, depuis une date), "
             "des documents bruts avec leur origine et leur qualification, ou une indisponibilité "
             "nommée ; la dépense de collecte.",
        prefixe_tables="recueil_",
        # M1 : qui est l'émetteur, où il publie, ce que vaut une adresse ; chef : son pas.
        lit=("chef_de_dossier", "emetteurs"),
    ),
    Module(
        nom="connaissance",
        rend="La base de connaissance d'un émetteur : chaque document collecté mis en lecture "
             "(lignes numérotées), et les pièces — extraits vérifiés mot pour mot, rattachés à leur "
             "document et à leurs lignes, jamais modifiés — avec ce que vaut leur source au jour de "
             "la lecture.",
        prefixe_tables="connaissance_",
        # M2 : les documents à lire ; M1 : ce que vaut la source d'une pièce ; chef : son pas.
        lit=("chef_de_dossier", "emetteurs", "recueil"),
    ),
    Module(
        nom="comptes",
        rend="Les comptes d'un émetteur au gabarit de sa famille de comptes (déterminée par le "
             "système, corrigeable) : chaque case avec son état et son origine, les bouclages, les "
             "reclassements appliqués, ce qui manque nommé ; les ratios maison recalculés à la "
             "lecture ; ses besoins initiaux de documents, et ce qu'il demande au fil du dossier.",
        prefixe_tables="comptes_",
        # Lot 4 (C8) : il déclare son pas au chef de dossier et demande à la collecte ce qui lui
        # manque, par le vocabulaire de son contrat (charte, point 8 ; M3 §2, 1 bis).
        lit=("chef_de_dossier", "recueil"),
        # Reprises derrière le contrat (tri de M4, 2026-11-28) : la reconstitution au gabarit et les
        # ratios maison (lot 1), le relevé de la ventilation, ses lecteurs purs, son contrat de
        # référentiel et le périmètre (lot 3) ; purs ; ils partent dans le module quand l'ancien
        # enchaînement ne les appelle plus.
        reprises=("app.knowledge.socle_comptes", "app.knowledge.ratios_maison", "app.knowledge.ventilation",
                  "app.knowledge.ventilation_xbrl", "app.knowledge.perimetre",
                  "app.contracts.ventilation_schema"),
    ),
    Module(
        nom="filtres",
        rend="Les filtres d'un émetteur, remontés au gérant avant la dépense : autonomie, dette, clauses "
             "des prêteurs, qui décide, hors compétence — chacun avec son niveau, sa mesure, ses motifs et "
             "ses pièces ; jamais un arrêt.",
        prefixe_tables="filtres_",
        # M4 : les comptes reconstitués (cases et leur origine, famille de comptes) ; M3 : la recherche par
        # les mots et la citation vérifiée (lecture des textes, lot 2) ; le chef de dossier : la dépense et
        # le pas ; M2 : le vocabulaire des genres et les demandes au fil du dossier (lot 3).
        lit=("comptes", "connaissance", "chef_de_dossier", "recueil"),
    ),
    Module(
        nom="etude",
        rend="Les sociétés que vous avez mises à l'étude, et le passage de leurs dossiers : ce que la "
             "tâche de fond a relevé, lu et fait avancer, et les gestes qui lèvent un arrêt.",
        prefixe_tables="etude_",
        # Le parcours qu'il conduit : la fiche, la collecte, la lecture, l'état du dossier ; et les
        # besoins initiaux des modules consommateurs ; les filtres (M5) et le geste « arrêter » du gérant ; la carte
        # (M6) : son pas, et votre validation de la carte et des débats ; le classeur (M7) : son pas ;
        # l'enquête (M8), menée à côté du passage.
        lit=("chef_de_dossier", "emetteurs", "recueil", "connaissance", "comptes", "filtres", "carte", "classeur", "recherche", "jugements", "comparables"),
    ),
    Module(
        nom="carte",
        rend="La carte des sources de profit d'un émetteur : chaque élément (métier, produit, molécule, "
             "accord) × le marché qu'il vise, cité mot pour mot, rattaché aux segments publiés, et le "
             "contrôle qu'aucun élément des listes de la société n'est oublié.",
        # `carte_` écarté (2026-12-12) : il percute la « carte » de l'ancienne collecte.
        prefixe_tables="profits_",
        # M3 : la recherche en contexte et la citation vérifiée ; M4 : les segments publiés ; le chef de
        # dossier : la dépense et le pas (lot 3) ; M2 : ses demandes de documents au fil du dossier (lot 3b).
        lit=("connaissance", "comptes", "chef_de_dossier", "recueil"),
    ),
    Module(
        nom="classeur",
        rend="Le classeur d'un émetteur : une ligne par source de profit de la carte retenue, la méthode de chaque "
             "ligne, les colonnes publiées (dernier exercice puis chaque trimestre) raccordées au chiffre d'affaires "
             "publié, les parts à estimer sous contrainte, les coûts de la société, et la liste des hypothèses à "
             "remplir avec leur poids.",
        # `classeur_` écarté (2026-12-19) : il percute une fonction de l'ancienne migration 061.
        prefixe_tables="chiffrage_",
        # M6 : la carte retenue (et sa règle de noms pour relier un sous-marché à son montant publié) ; M4 : les
        # comptes (cases, ventilation, raccords, manques).
        # Chef de dossier (lot 2) : son pas, après la validation de la carte.
        # M2 (lot 7) : le consensus des analystes rangé par la collecte, et la demande de son pas.
        lit=("carte", "comptes", "chef_de_dossier", "recueil"),
    ),
    Module(
        nom="comparables",
        rend="À qui un émetteur se compare : les sociétés qu'il nomme lui-même, citées, rattachées à un déposant et relues par l'utilisateur ; "
             "la marge du métier, l'usure d'une marge exceptionnelle, une vraie chute des ventes.",
        prefixe_tables="comparables_",
        lit=("connaissance",),
    ),
    Module(
        nom="jugements",
        rend="Les jugements d'ensemble sur une société (M9) : chacun nomme une case du classeur, ce que l'enquête y a mis et ce "
             "que le plan implique. Lot 1 : l'argent ; lot 2 : les faits oubliés, et leur journal.",
        prefixe_tables="jugements_",
        lit=("recueil", "comparables"),          # M2 : le cours daté, relevé et rangé par la collecte ; le métier et ses chutes
    ),
    Module(
        nom="valorisation",
        rend="La valeur d'une action d'après les chiffres de l'enquête (M10) : centrale, fourchette, ce que le cours suppose ligne par ligne, "
             "ce qui pèse le plus ; pur, sans modèle, rien d'écrit.",
        prefixe_tables=None,
        lit=("comparables",),                    # la marge du métier, son usure, la marge d'un produit réussi
    ),
    Module(
        nom="seance",
        rend="Le mémo d'une société (projection de M8, M9 et M10 par le code), votre décision au procès-verbal avec la photo de ce que vous avez lu, et ce que la "
             "surveillance a constaté depuis, documents neufs lus compris (M11).",
        prefixe_tables="seance_",    # `memo_`, `decision_` et `comite_` percutent l'ancien code
        lit=("connaissance",),       # la vérification d'une phrase citée ; la page, le classeur, les documents et le modèle lui sont donnés par l'appelant
    ),
    Module(
        nom="chronique",
        rend="Jour après jour, le cours d'un émetteur, notre valeur avec les chiffres qui l'ont donnée, et le consensus des analystes ; ajout seul, sans modèle.",
        prefixe_tables="chronique_",   # 0 occurrence dans `app/` et `tools/` au 2026-12-25
        lit=(),                      # la page, les comparables et le consensus lui sont donnés par l'appelant
    ),
    Module(
        nom="recherche",
        rend="La recherche ciblée d'un émetteur (M8) : pour chaque hypothèse commandée par le classeur, trois valeurs "
             "avec leur pièce, ou la méthode qui les a produites, ou les recherches faites et une méthode de rechange ; "
             "les vérifications du code, l'année 1 face au consensus, et la synthèse d'une société (moteurs, "
             "exceptions, sondage).",
        # `recherche_` écarté (2026-12-22) : 15 chaînes de l'ancien code le portent ; `enquete_` : 0.
        prefixe_tables="enquete_",
        # M7 (lot 1) : la commande, les lignes, les cases publiées et le consensus du classeur. M3 (lot 2) : les
        # documents lus (en entier) et la citation vérifiée mot pour mot. Lot 3 : M2 (les genres de la collecte, la
        # demande et le recueil de la recherche au dehors) ; M1 (la fiche : lieux de la société, pages de relations
        # investisseurs d'une autre société — le rang d'une source).
        # Lot 4b-4 (2026-12-23) : le contrôle des ordres de grandeur d'une estimation reconstruite.
        # Enquête (2026-12-23) : le carnet de faits de la société, et le calcul d'une estimation depuis ces faits.
        # Travail de fond (2026-12-24) : son pas au chef de dossier, qui en lit l'avancement et la dépense.
        lit=("classeur", "connaissance", "recueil", "emetteurs", "ordres", "carnet", "calcul", "chef_de_dossier"),
    ),
    Module(
        nom="carnet",
        rend="Le carnet de faits d'une société, lu par ligne : chaque chiffre relevé avec son périmètre, sa période, sa "
             "source et sa phrase, ramené à l'année par le code ; ses confirmations ; les faits périmés ou rayés à part ; "
             "les recherches déjà payées.",
        prefixe_tables="carnet_",   # 0 occurrence dans `app/` et `tools/` au 2026-12-23
        lit=(),
    ),
    Module(
        nom="ordres",
        rend="Le verdict d'une estimation posée contre ce qu'on sait déjà (planchers, plafonds, repères de même "
             "périmètre) : refus, signaux et rapport à chaque borne ; pur, sans grandeur propre.",
        prefixe_tables=None,
        lit=(),
    ),
    Module(
        nom="calcul",
        rend="Une estimation calculée depuis des faits : formule écrite par le modèle, briques et unités tenues par le code, "
             "construction acceptée par un évaluateur à preuve citée, fourchette ; ou rien, avec les motifs ; pur.",
        prefixe_tables=None,
        lit=("ordres",),   # l'estimation posée contre les bornes que l'appelant nomme
    ),
)


def noms() -> tuple[str, ...]:
    """Les noms des modules déclarés, dans l'ordre du registre."""
    return tuple(m.nom for m in MODULES)


def par_nom(nom: str) -> Module:
    """Le module déclaré sous ce nom. `KeyError` s'il ne l'est pas : pas de module implicite."""
    for m in MODULES:
        if m.nom == nom:
            return m
    raise KeyError(f"module non déclaré au registre : {nom!r}")


def incoherences() -> list[str]:
    """Les défauts du registre LUI-MÊME (sans regarder le disque) ; liste vide s'il est cohérent.

    Deux préfixes de tables égaux, ou dont l'un commence par l'autre, rendraient la propriété d'une
    table indécidable : ils sont refusés ici plutôt que découverts à la première collision.
    """
    defauts: list[str] = []
    vus: set[str] = set()
    for m in MODULES:
        if m.nom in vus:
            defauts.append(f"nom déclaré deux fois : {m.nom}")
        vus.add(m.nom)
        if not m.nom.isidentifier() or m.nom != m.nom.lower():
            defauts.append(f"{m.nom} : le nom doit être un identifiant en minuscules")
        if not m.rend.strip():
            defauts.append(f"{m.nom} : `rend` est vide")
        p = m.prefixe_tables
        if p is not None and not (len(p) > 1 and p.endswith("_") and p.islower() and p[0].isalpha()):
            defauts.append(f"{m.nom} : préfixe de tables mal formé ({p!r})")
    connus = set(noms())
    for m in MODULES:
        for cible in m.lit:
            if cible == m.nom:
                defauts.append(f"{m.nom} : se déclare lecteur de lui-même")
            elif cible not in connus:
                defauts.append(f"{m.nom} : lit un module non déclaré ({cible})")
        for chemin in m.reprises:
            if not chemin.startswith("app.") or chemin.startswith("app.modules"):
                defauts.append(f"{m.nom} : reprise hors de l'ancien code ({chemin})")
    avec = [m for m in MODULES if m.prefixe_tables]
    for i, a in enumerate(avec):
        for c in avec[i + 1:]:
            if a.prefixe_tables.startswith(c.prefixe_tables) or c.prefixe_tables.startswith(a.prefixe_tables):
                defauts.append(
                    f"préfixes de tables en collision : {a.nom} ({a.prefixe_tables}) "
                    f"et {c.nom} ({c.prefixe_tables})")
    return defauts
