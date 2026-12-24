"""Contrat du module « Carte des sources de profit » (M6) — l'objet de sortie versionné et sa fonction de lecture.

*Ce que ferait un vrai fonds* : avant de construire le modèle, l'analyste dresse la liste de ce qui rapporte ou
rapportera de l'argent — métiers qui vendent, produits en développement, accords signés non conclus — et pour
chacun le marché qu'il vise. Il part des listes que la société publie elle-même (segments, tableau de
programmes, gamme), vérifie qu'il n'en oublie aucune, et ne compte rien deux fois.

Dossier d'ouverture, arbitrages et acceptation (G1-G14) : `roadmap/V3/M6-carte-sources-profit.md`.
Seul fichier du module qu'un autre module, l'ancien code ou l'API a le droit d'importer.

Lot 1 (2026-12-12) : RELEVER — les éléments × marchés, cités mot pour mot par M3 ; les listes de l'émetteur
(segments publiés par les comptes de M4, listes écrites dans ses documents) ; le contrôle d'exhaustivité.
Lot 2 (2026-12-12, contrat 1.1.0) : CLASSER (ligne propre, rattachée, hors modèle — troisième lecture distincte,
règles de la question 1 au référentiel), les débats de la thèse proposés ; RELIRE (relecteur indépendant, qui ne
voit que la carte et ses pièces) et mesurer le relecteur sur des erreurs injectées ; COMPARER deux passages
(question 2 → a).
Lot 3 (2026-12-12, contrat 1.2.0) : la carte DANS LE DOSSIER — relevée une fois le tri des filtres fait, relue par le
relecteur dans la même étape, rangée avec sa dépense (tables `profits_*`, migration 068) et déclarée une fois au
chef de dossier ; votre VALIDATION de la carte et des débats en un lot (question 3 → a ; l'arrêt pour relecture
est l'interrupteur `carte` de l'étude).
Lot 4b (2026-12-13, contrat 2.0.0 — LA FORME CHANGE) : le parcours v6 arbitré par l'utilisateur remplace le relevé et
le classement d'une seule lecture. La carte porte ses MÉTIERS (d'après les documents de synthèse, le plus récent
faisant foi ; segments des comptes en plancher ; un métier trouvé dans les pages produits reste un CANDIDAT à votre
relecture), le découpage de chacun (par produits, par sous-marchés publiés, en bloc), l'inventaire des produits ×
marchés classé en champs fixes et groupé par le code, et la DÉCISION de chaque élément, prise par la structure
(`parcours.py`). Le modèle ne propose plus que les débats.
Lot 5a (2026-12-19, contrat 2.2.0) : vos CORRECTIONS enregistrées — les gestes du tableau des lignes (deux genres de
plus : `retirer`, `rattacher`), chacun qualifié « propre au dossier » ou « cause de méthode », rangés dans la
validation ; la carte RETENUE = la carte relevée + ces gestes ; sur une carte relevée de nouveau, les gestes de la
validation précédente sont REJOUÉS un par un (appliqué, déjà acquis, ou conflit nommé que vous tranchez).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Protocol, Sequence

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.comptes import contrat as m4

VERSION_CONTRAT = "2.8.0"   # 2.8.0 : le conseil de découpage, le geste `decouper` ; 2.7.0 (lot C quater) : `Carte.retrouver` — une ligne garde son identité d'une relève à l'autre ; 2.3.0 (lot 5b-1) : le chat de la relecture, sa dépense rangée ; 2.4.0 (lot 5b-2) :
#                              « il manque X » — la recherche ciblée que vous demandez, relevé de nouveau à l'arrivée ;
#                              2.5.0 (M4 rouvert, lot C bis) : « relever la carte avec ces documents » du courrier ;
#                              2.6.0 (lot C ter) : une relève part de la carte validée — vos axes et débats reconduits,
#                              la lecture ne propose que des ajouts, marqués « document nouveau » ou « déjà lu »
NOM_DU_MODULE = "carte"

# Le statut d'un élément (fermé ; arbitrage du 2026-12-12, question 1 → a).
VENDU = "vendu"                              # vendu aujourd'hui
EN_DEVELOPPEMENT = "en_developpement"        # produit ou molécule pas encore vendu
ACCORD_NON_CONCLU = "accord_non_conclu"      # acquisition ou accord signé, pas encore conclu
PLATEFORME = "plateforme"                    # recherche amont : des éléments non nommés un à un
STATUTS = (VENDU, EN_DEVELOPPEMENT, ACCORD_NON_CONCLU, PLATEFORME)

ORIGINES = ("interne", "acquisition", "licence", "partenariat", "non_dit")

# D'où vient une entrée des listes de l'émetteur.
SEGMENT_PUBLIE = "segment_publie"            # un membre d'un découpage publié (comptes de M4), relevé par le code
LISTE_DU_DOCUMENT = "liste_du_document"      # un nom d'une énumération écrite par la société, recopié et vérifié


# Le métier (contrat 2.0.0) : son statut, d'où il vient, comment il se prévoit.
METIER_VENDU = "vendu"                       # présenté par la société comme une activité qui vend
EN_CONSTRUCTION = "en_construction"          # acquisition ou accord signé non conclu, activité nouvelle annoncée
CANDIDAT = "candidat"                        # trouvé dans les pages produits, absent des documents de synthèse :
                                             # cartographié jusqu'au bout, à votre relecture
STATUTS_METIER = (METIER_VENDU, EN_CONSTRUCTION, CANDIDAT)
DE_LA_SYNTHESE = "synthese"                  # nommé par les documents de synthèse, le plus récent faisant foi
DU_PLANCHER = "plancher"                     # segment des derniers comptes qu'aucun métier ne reprend : ajouté par le code
DES_PAGES_PRODUITS = "pages_produits"        # candidat
ORIGINES_METIER = (DE_LA_SYNTHESE, DU_PLANCHER, DES_PAGES_PRODUITS)
PAR_PRODUITS = "produits"                    # ses produits ont chacun leur demande : une ligne par produit × marché
PAR_SOUS_MARCHES = "sous_marches"            # la société publie ses sous-marchés : ils sont ses lignes
EN_BLOC = "bloc"                             # générations ou variantes sur la même demande : prévu en bloc
DECOUPAGES = (PAR_PRODUITS, PAR_SOUS_MARCHES, EN_BLOC)

# La décision sur un élément de l'inventaire, prise par la STRUCTURE (code), jamais par le modèle (contrat 2.0.0).
LIGNE_PROPRE = "ligne_propre"                # métier par produits : vendu, phase 2 ou au-delà, dépôt, accord vérifié
EN_PLATEFORME = "plateforme"                 # métier par produits : le reste (recherche amont, stade précoce)
DANS_SON_METIER = "dans_son_metier"          # métier prévu en bloc ou par sous-marchés : aucune ligne de produit
FONDU = "fondu"                              # produit sans marché déjà porté par ses lignes par marché
SANS_METIER = "sans_metier"                  # rattaché à aucun métier de la carte : signalé, jamais deviné
TRAITEMENTS = (LIGNE_PROPRE, EN_PLATEFORME, DANS_SON_METIER, FONDU)

# Ce que le relecteur peut relever (fermé).
OUBLI = "oubli"                              # un élément que les pièces nomment et que la carte n'a pas
MARCHE_NON_SOUTENU = "marche_non_soutenu"    # un marché que la pièce de la ligne n'écrit pas
DOUBLE_COMPTE = "double_compte"              # la même source de revenus comptée dans deux lignes propres
CLASSEMENT = "classement"                    # une décision contraire à la structure du métier
NATURES = (OUBLI, MARCHE_NON_SOUTENU, DOUBLE_COMPTE, CLASSEMENT)

# Les gestes d'un point d'arrivée (contrat 2.1.0) : le vocabulaire du tableau des lignes. Un débat dit ce qu'il
# changerait ; le code l'applique à une copie des lignes et montre l'avant et l'après (`Carte.arrivee`).
FONDRE = "fondre"          # la ligne disparaît dans `vers` (ses sous-lignes passent sous `vers`)
SCINDER = "scinder"        # la ligne est remplacée, à son niveau, par les lignes `noms` (ses sous-lignes
                           # suivent la première)
CREER = "creer"            # un élément de l'inventaire devient une ligne sous `vers`
DEPLACER = "deplacer"      # la ligne (et ses sous-lignes) passe sous `vers` (vide : au premier niveau)
RENOMMER = "renommer"      # la ligne prend le nom `noms[0]`
SUIVRE = "suivre"          # les lignes ne changent pas : on suit `noms[0]` en axe de suivi, qui informe `ligne`
GESTES_DES_DEBATS = (FONDRE, SCINDER, CREER, DEPLACER, RENOMMER, SUIVRE)   # ce qu'un débat proposé peut dire
# Contrat 2.2.0 (lot 5a) : vos corrections au tableau.
RETIRER = "retirer"        # la ligne sort du tableau (sans sous-lignes) ; son élément reste à l'inventaire
RATTACHER = "rattacher"    # un élément non classé (`ligne`, clé de l'inventaire) reçoit le métier `vers` ; les
                           # lignes ne changent pas
# Contrat 2.8.0 : refaire les sous-lignes d'une ligne sans toucher à la ligne, qui garde son lien aux ventes publiées.
DECOUPER = "decouper"      # les sous-lignes de `ligne` sont remplacées par `noms` ; `noms` vide : elle se tient en bloc
GESTES = (FONDRE, SCINDER, CREER, DEPLACER, RENOMMER, SUIVRE, RETIRER, RATTACHER, DECOUPER)
GESTES_DU_CHAT = tuple(g for g in GESTES if g != DECOUPER)   # sa consigne nomme chaque geste qu'il peut proposer ; celui-ci vient du conseil
GESTES_SANS_EFFET_SUR_LES_LIGNES = (SUIVRE, RATTACHER)

# La qualification d'une correction (arbitrage du 2026-12-19) : le décompte du directeur de la recherche.
PROPRE_AU_DOSSIER = "propre_au_dossier"     # un cas particulier de cette société
CAUSE_DE_METHODE = "cause_de_methode"       # un défaut de méthode, à corriger pour tout le portefeuille
QUALIFICATIONS = (PROPRE_AU_DOSSIER, CAUSE_DE_METHODE)

# Le sort d'un geste rejoué sur une carte (lot 5a).
APPLIQUE = "applique"
DEJA_ACQUIS = "deja_acquis"     # la carte fait déjà ce que le geste faisait : rien à rejouer
CONFLIT = "conflit"             # le geste ne s'applique plus : à trancher par vous, jamais avalé
SORTS = (APPLIQUE, DEJA_ACQUIS, CONFLIT)


class ReferentielInvalide(Exception):
    """Les paramètres de la carte sont incohérents (statut inconnu, lecture incomplète) : lève à la lecture."""


class Modele(Protocol):
    """Le modèle qui lit : un objet JSON et ce qu'il a coûté (même forme que le modèle réel de M2). Une
    exception est un échec de lecture, nommé ; si elle porte `depense`, celle-ci est comptée."""

    async def completer(self, *, modele: str, consigne: str, message: str, temperature: float,
                        max_jetons: int) -> tuple[dict[str, Any], Depense]: ...


@dataclass(frozen=True)
class Piece:
    """Une phrase d'un document, citée mot pour mot par M3 : son texte, et ce que M3 en dit (identifiant de la
    pièce, document, lecture, lignes, genre, adresse, date de publication)."""
    libelle: str
    origines: Mapping[str, Any]


@dataclass(frozen=True)
class Element:
    """Un produit (ou une gamme, un accord, une plateforme) × un marché, regroupé par le code depuis l'inventaire.
    `nom` : le nom retenu (écrit dans l'inventaire) ; `autres_noms` : marque, nom générique, code. Le marché est
    classé en champs fixes (`quoi`, `precisions`, `moment`, `ou`) ; `marche` est son libellé lisible, composé par
    le code (vide : aucun marché). `metier` : le métier de la carte qui le porte ; `segments` : ceux du métier.
    `traitement` : la décision prise par la structure ; `motif` : le critère vérifié qui la fonde. `ou` (contrat
    2.1.0) : la ou les zones que l'inventaire distingue (« / ») — un PARAMÈTRE, jamais l'identité de la ligne : la
    géographie s'exprime dans les métiers et sous-marchés publiés, ou dans un axe de suivi."""
    nom: str
    marche: str
    statut: str
    origine: str
    segments: tuple[str, ...] = ()
    stade: str = ""
    pieces: tuple[Piece, ...] = ()
    metier: str = ""
    autres_noms: tuple[str, ...] = ()
    quoi: str = ""
    precisions: tuple[str, ...] = ()
    moment: str = ""
    ou: str = ""
    traitement: str = ""
    motif: str = ""

    def cle(self) -> tuple[str, str]:
        """Produit × marché visé × ligne de traitement : l'identité de la ligne. La précision (sous-population
        entre crochets dans `marche`) en est un paramètre, pas l'identité — deux relevés qui la recopient
        différemment (« KRAS G12D » / « RAS G12D », mesuré sur RVMD au lot 4b) portent la même ligne. La zone aussi
        (contrat 2.1.0, relecture G7) : « PDAC 2L+ EU » et « PDAC 2L+ » sont une ligne ; la géographie se suit
        dans un axe. Sans ces champs (élément sans marché classé, carte 1.x) : le marché tel qu'écrit."""
        from . import coeur
        champs = " ".join(x for x in (self.quoi, self.moment) if x)
        return coeur.forme(self.nom), coeur.forme(champs or self.marche)


@dataclass(frozen=True)
class SousMarche:
    """Un sous-marché que la société publie pour un métier (type de client, région) : une ligne du métier."""
    nom: str
    piece: Piece | None = None


@dataclass(frozen=True)
class Metier:
    """Un métier de la société (contrat 2.0.0) : son nom recopié, sa phrase, son statut, d'où il vient, les anciens
    noms qu'il reprend, les segments publiés qu'il recouvre, son découpage et, découpé par sous-marchés, ceux-ci.
    Un candidat porte les produits qui l'ont fait proposer et ceux qu'un document financier cite aussi."""
    nom: str
    statut: str
    origine: str
    decoupage: str = EN_BLOC
    anciens_noms: tuple[str, ...] = ()
    segments: tuple[str, ...] = ()
    sous_marches: tuple[SousMarche, ...] = ()
    motif: str = ""
    piece: Piece | None = None
    produits: tuple[str, ...] = ()
    cites_ailleurs: tuple[str, ...] = ()

    def cle(self) -> tuple[str, str]:
        """La ligne du métier (tout ce que ses éléments et ses sous-marchés ne portent pas)."""
        from . import coeur
        return coeur.forme(self.nom), ""

    def cles_sous_marches(self) -> tuple[tuple[str, str], ...]:
        from . import coeur
        return tuple((coeur.forme(self.nom), coeur.forme(s.nom)) for s in self.sous_marches)


@dataclass(frozen=True)
class EntreeDeListe:
    """Un élément d'une liste de l'émetteur et ce qui le couvre dans la carte. `source` : `SEGMENT_PUBLIE`
    (axe, membre, libellé, relevés par le code) ou `LISTE_DU_DOCUMENT` (nom recopié, sa pièce). `couvert_par` :
    les clés des éléments qui le couvrent ; vide : NON COUVERT (G3)."""
    source: str
    nom: str
    axe: str = ""
    membre: str = ""
    piece: Piece | None = None
    couvert_par: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Geste:
    """Un geste sur les lignes (contrat 2.1.0) : son genre (`GESTES`), la ligne qu'il touche (sa clé), la ligne
    d'arrivée (`vers`, une clé ; vide : sans objet ou premier niveau) et les noms qu'il donne (scinder, renommer)."""
    genre: str
    ligne: tuple[str, str]
    vers: tuple[str, str] | None = None
    noms: tuple[str, ...] = ()


@dataclass(frozen=True)
class Rangee:
    """Une rangée du tableau des lignes : sa clé, son nom lisible, son niveau (0 : métier)."""
    cle: tuple[str, str]
    nom: str
    niveau: int


class GesteImpossible(ValueError):
    """Un geste qui ne s'applique pas aux lignes telles qu'elles sont à ce moment (ligne absente, déjà fondue…)."""


@dataclass(frozen=True)
class Debat:
    """Un débat dont dépend la thèse : la question, les lignes qu'il déplace (leurs clés), sa pièce, et (contrat
    2.1.0) son point d'arrivée : les gestes qu'il propose, que le code applique pour montrer l'après."""
    question: str
    lignes: tuple[tuple[str, str], ...]
    piece: Piece
    arrivee: tuple[Geste, ...] = ()
    # Contrat 2.6.0 (lot C ter) : sur une carte relevée après votre validation, sa pièce vient-elle d'un document que
    # la carte validée n'avait pas lu ? (marque posée par le code ; None : aucune validation, sans objet)
    nouveau: bool | None = None


@dataclass(frozen=True)
class AxeDeSuivi:
    """Un axe de suivi (contrat 2.1.0, relecture G7) : un angle transverse au découpage (géographie, type de client,
    partenaire… — libre), qu'on suit sans en faire une ligne ni l'additionner au total. `nom` : ce qu'on suit
    (« Chine ») ; `parametre` : ce qu'on mesure ; `lignes` : les lignes dont il informe les hypothèses ; `effet` :
    comment il entre dans leur prévision ; `piece` : le dernier point publié, cité mot pour mot. Sans plafond : vous
    les arbitrez à la validation."""
    angle: str
    nom: str
    parametre: str
    lignes: tuple[tuple[str, str], ...]
    effet: str
    piece: Piece
    nouveau: bool | None = None     # contrat 2.6.0 (lot C ter) : comme `Debat.nouveau`


@dataclass(frozen=True)
class Carte:
    """La carte d'un émetteur (contrat 2.0.0). `metiers` puis `elements` (l'inventaire regroupé, chaque élément avec
    sa décision) ; `refus` : ce que le modèle a proposé et que le code a écarté après le tour de correction, motif
    nommé (#128) ; `signaux` : ce qui est gardé mais mérite l'œil ; `ecarts` : les produits × marchés qu'une seule
    des deux lectures de l'inventaire a vus ; `journal` : par étape, les refus avant et après correction."""
    emetteur: str
    elements: tuple[Element, ...]
    listes: tuple[EntreeDeListe, ...]
    refus: tuple[str, ...]
    signaux: tuple[str, ...]
    statut_lecture: str              # lue | sans_passage | en_echec
    raison: str
    passages: int
    documents: int
    comptes_document: str
    version_referentiel: str
    modele: str
    le: str
    depense: Depense = Depense()
    debats: tuple[Debat, ...] = ()
    metiers: tuple[Metier, ...] = ()
    ecarts: tuple[str, ...] = ()
    journal: tuple[str, ...] = ()
    axes: tuple[AxeDeSuivi, ...] = ()
    # Contrat 2.6.0 (lot C ter) : les documents (empreintes) que la lecture avait sous les yeux — ce qui dira, sur la
    # carte relevée après votre validation, si une proposition vient d'un document nouveau.
    documents_lus: tuple[str, ...] = ()
    version_contrat: str = VERSION_CONTRAT

    def non_classes(self) -> tuple[Element, ...]:
        """Les éléments sans décision (rattachés à aucun métier) : signalés, jamais devinés."""
        return tuple(e for e in self.elements if e.traitement not in TRAITEMENTS)

    def lignes_propres(self) -> tuple[Element, ...]:
        return tuple(e for e in self.elements if e.traitement == LIGNE_PROPRE)

    def lignes(self) -> tuple[tuple[tuple[str, str], str], ...]:
        """Les lignes du futur modèle, dans l'ordre de la carte : (clé, description). Par métier : sa ligne, ses
        sous-marchés, ses lignes propres ; puis les éléments sans métier."""
        from . import coeur
        out: list[tuple[tuple[str, str], str]] = []
        for m in self.metiers:
            out.append((m.cle(), f"métier « {m.nom} »" + (" (candidat)" if m.statut == CANDIDAT else "")))
            out += [(k, f"sous-marché « {s.nom} » de « {m.nom} »") for k, s in zip(m.cles_sous_marches(), m.sous_marches)]
            out += [(e.cle(), f"« {e.nom} »" + (f" × « {e.marche} »" if e.marche else "")) for e in self.elements
                    if e.traitement == LIGNE_PROPRE and coeur.forme(e.metier) == m.cle()[0]]
        return tuple(dict.fromkeys(out))

    def arbre(self) -> tuple[Rangee, ...]:
        """Les lignes en tableau : le métier au niveau 0, ses sous-marchés et ses lignes propres au niveau 1 (même
        ordre que `lignes`)."""
        from . import coeur
        out: list[Rangee] = []
        for m in self.metiers:
            out.append(Rangee(m.cle(), m.nom, 0))
            out += [Rangee(k, s.nom, 1) for k, s in zip(m.cles_sous_marches(), m.sous_marches)]
            out += [Rangee(e.cle(), e.nom + (f" × {e.marche}" if e.marche else ""), 1) for e in self.elements
                    if e.traitement == LIGNE_PROPRE and coeur.forme(e.metier) == m.cle()[0]]
        vus: set[tuple[str, str]] = set()
        return tuple(r for r in out if not (r.cle in vus or vus.add(r.cle)))

    def arrivee(self, gestes: tuple[Geste, ...]) -> tuple[Rangee, ...]:
        """Le tableau des lignes après les gestes, appliqués dans l'ordre à une copie. Pure. `GesteImpossible`
        (motif nommé) si un geste ne s'applique pas, ou si l'ensemble ne change rien aux lignes (sauf un geste
        sans effet sur les lignes : suivre, rattacher)."""
        rangs = self.arbre()
        for n, g in enumerate(gestes, 1):
            if g.genre not in GESTES_DES_DEBATS:   # retirer, rattacher : vos corrections, jamais un débat proposé
                raise GesteImpossible(f"geste {n} ({g.genre}) : genre inconnu d'un débat (permis : "
                                      f"{', '.join(GESTES_DES_DEBATS)})")
            rangs = appliquer(self, rangs, g, f"geste {n} ({g.genre})")
        if _forme_du_tableau(rangs) == _forme_du_tableau(self.arbre()) and not any(
                g.genre in GESTES_SANS_EFFET_SUR_LES_LIGNES for g in gestes):
            raise GesteImpossible("les gestes ne changent rien aux lignes (même nom, même niveau, même parente) : "
                                  "décrivez le changement que le débat propose")
        return rangs

    def retrouver(self, cle: tuple[str, str], depuis: "Carte | None",
                  parmi: frozenset[tuple[str, str]] | set[tuple[str, str]] | None = None
                  ) -> tuple[tuple[str, str] | None, str]:
        """Lot C quater : une clé d'une carte précédente (`depuis`) sur cette carte — telle quelle si elle y est ; sinon,
        si c'est un PRODUIT de l'inventaire de `depuis` (les lignes de métier et de sous-marché sont tenues par le
        découpage reconduit, lot C ter), le même produit : d'abord le même nom, à défaut un de ses autres noms. Si
        l'un ou l'autre est une ligne propre, les libellés de marché doivent être compatibles (les mots de l'un dans
        l'autre) ; sinon le libellé n'est qu'une description. Un seul candidat : retrouvée ; plusieurs : ambiguë,
        jamais choisie ; aucun : absente. `parmi` : les clés admises (défaut : `cles()`). Rend (clé ou None, motif)."""
        from . import coeur
        admises = self.cles() if parmi is None else parmi
        if cle in admises:
            return cle, ""
        ancien = None if depuis is None else next((e for e in depuis.elements if e.cle() == cle), None)
        if ancien is None:
            return None, f"ligne {list(cle)} absente de la carte relevée"

        def noms(e: Element) -> set[str]:
            return {coeur.forme(e.nom)} | {coeur.forme(a) for a in e.autres_noms}
        candidats = [e for e in self.elements if coeur.forme(e.nom) == cle[0]] or \
            [e for e in self.elements if noms(e) & noms(ancien)]
        trouves = sorted({e.cle() for e in candidats if e.cle() in admises and (
            (ancien.traitement != LIGNE_PROPRE and e.traitement != LIGNE_PROPRE) or _compatibles(cle[1], e.cle()[1]))})
        if len(trouves) == 1:
            return trouves[0], f"ligne retrouvée : {list(cle)} → {list(trouves[0])}"
        if trouves:
            return None, f"ligne {list(cle)} ambiguë sur la carte relevée : {[list(k) for k in trouves]}"
        return None, f"ligne {list(cle)} absente de la carte relevée"

    def reancrer(self, g: Geste, depuis: "Carte | None") -> tuple[Geste, str]:
        """Lot C quater : un geste d'une validation précédente, ses clés (ligne, arrivée) retrouvées sur cette carte ;
        une clé non retrouvée reste telle quelle (le geste tombera en conflit, le motif dit pourquoi)."""
        from dataclasses import replace
        notes, champs = [], {}
        for nom in ("ligne", "vers"):
            k = getattr(g, nom)
            if not k:
                continue
            nouvelle, note = self.retrouver(k, depuis, frozenset(self.cles()) | {r.cle for r in self.arbre()})
            if note:
                notes.append(note)
            if nouvelle is not None and nouvelle != k:
                champs[nom] = nouvelle
        return (replace(g, **champs) if champs else g), " ; ".join(notes)

    def rejouer(self, gestes: Sequence[Geste], depuis: "Carte | None" = None
                ) -> tuple[tuple[Rangee, ...], tuple["Sort", ...]]:
        """Rejoue des gestes (ceux d'une validation) sur cette carte, un par un (lot 5a) : chacun est appliqué, déjà
        acquis (il ne changerait rien : la carte le fait déjà) ou en conflit (il ne s'applique plus, motif nommé) —
        un conflit n'arrête pas les suivants. Pure. Rend le tableau obtenu et le sort de chaque geste. `depuis` (lot
        C quater) : la carte où les gestes ont été faits — leurs lignes y sont retrouvées d'abord (`reancrer`)."""
        rangs = self.arbre()
        sorts = []
        for n, g in enumerate(gestes, 1):
            note = ""
            if depuis is not None and depuis is not self:
                g, note = self.reancrer(g, depuis)
            try:
                apres = appliquer(self, rangs, g, f"correction {n} ({g.genre})")
            except GesteImpossible as exc:
                sorts.append(Sort(n, CONFLIT, str(exc) + (f" — {note}" if note else "")))
                continue
            if g.genre == RATTACHER:
                fait = not any(e.cle() == g.ligne and e.traitement not in TRAITEMENTS for e in self.elements)
                sorts.append(Sort(n, DEJA_ACQUIS if fait else APPLIQUE,
                                  "l'élément a déjà un métier sur cette carte" if fait else ""))
            elif g.genre == SUIVRE:
                sorts.append(Sort(n, APPLIQUE))
            elif _forme_du_tableau(apres) == _forme_du_tableau(rangs):
                sorts.append(Sort(n, DEJA_ACQUIS, "la carte fait déjà ce que ce geste faisait"))
            else:
                sorts.append(Sort(n, APPLIQUE))
            if note:
                sorts[-1] = Sort(n, sorts[-1].sort, " ; ".join(x for x in (sorts[-1].motif, note) if x))
            rangs = apres
        return rangs, tuple(sorts)

    def cles(self) -> frozenset[tuple[str, str]]:
        """Ce qu'un débat ou une remarque peut désigner : les lignes et les éléments de l'inventaire."""
        return frozenset([k for k, _ in self.lignes()] + [e.cle() for e in self.elements])

    def non_couverts(self) -> tuple[EntreeDeListe, ...]:
        """Les éléments des listes de l'émetteur qu'aucune ligne ne couvre (G3 : doit être vide)."""
        return tuple(e for e in self.listes if not e.couvert_par)


@dataclass(frozen=True)
class Sort:
    """Ce qu'il advient d'un geste rejoué (lot 5a) : son rang (à partir de 1), son sort (`SORTS`), le motif."""
    rang: int
    sort: str
    motif: str = ""


def _compatibles(a: str, b: str) -> bool:
    """Deux libellés de marché d'un même produit (lot C quater) : l'un vide, ou les mots de l'un dans l'autre."""
    import re as _re
    ma, mb = set(_re.findall(r"[a-z0-9]+", a)), set(_re.findall(r"[a-z0-9]+", b))
    return not ma or not mb or ma <= mb or mb <= ma


def _forme_du_tableau(t: Sequence[Rangee]) -> list[tuple[str, int, str]]:
    """Chaque ligne, son niveau, sa parente (par leurs noms) : deux tableaux de même forme ne diffèrent en rien
    pour le lecteur."""
    pile: list[Rangee] = []
    out = []
    for r in t:
        pile = [x for x in pile if x.niveau < r.niveau]
        out.append((r.nom, r.niveau, pile[-1].nom if pile else ""))
        pile.append(r)
    return sorted(out)


def appliquer(carte: "Carte", rangs: Sequence[Rangee], g: Geste, quoi: str) -> tuple[Rangee, ...]:
    """Un geste appliqué au tableau `rangs` d'une carte (son inventaire : `creer`, `rattacher`). Pure.
    `GesteImpossible` (motif nommé, préfixé de `quoi`) s'il ne s'applique pas à ce tableau."""
    from . import coeur
    rangs = list(rangs)
    noms_inv = {e.cle(): e.nom + (f" × {e.marche}" if e.marche else "") for e in carte.elements}
    niveaux_max = int(coeur.referentiel()["dossier"]["tableau_niveaux"])

    def ou(cle: tuple[str, str] | None) -> int:
        i = next((i for i, r in enumerate(rangs) if r.cle == cle), None)
        if i is None:
            raise GesteImpossible(f"{quoi} : ligne absente du tableau à ce moment ({cle})")
        return i

    def fin(i: int) -> int:    # l'indice qui suit la ligne i et ses sous-lignes
        j = i + 1
        while j < len(rangs) and rangs[j].niveau > rangs[i].niveau:
            j += 1
        return j

    def borne(bloc: Sequence[Rangee]) -> None:
        if any(x.niveau >= niveaux_max for x in bloc):
            raise GesteImpossible(f"{quoi} : le tableau a au plus {niveaux_max} niveaux")

    if g.genre not in GESTES:
        raise GesteImpossible(f"{quoi} : genre inconnu (permis : {', '.join(GESTES)})")
    if g.genre == CREER:
        if any(r.cle == g.ligne for r in rangs):
            raise GesteImpossible(f"{quoi} : c'est déjà une ligne")
        if g.ligne not in noms_inv:
            raise GesteImpossible(f"{quoi} : élément absent de l'inventaire ({g.ligne})")
        p = ou(g.vers)
        neuve = Rangee(g.ligne, noms_inv[g.ligne], rangs[p].niveau + 1)
        borne([neuve])
        rangs.insert(fin(p), neuve)
        return tuple(rangs)
    if g.genre == RATTACHER:
        if g.ligne not in noms_inv:
            raise GesteImpossible(f"{quoi} : élément absent de l'inventaire ({g.ligne})")
        p = ou(g.vers)
        if rangs[p].niveau != 0:
            raise GesteImpossible(f"{quoi} : on rattache un élément à un métier (une ligne du premier niveau)")
        return tuple(rangs)
    i = ou(g.ligne)
    j = fin(i)
    if g.genre == SUIVRE:
        if len(g.noms) != 1 or not g.noms[0].strip():
            raise GesteImpossible(f"{quoi} : le nom de ce qu'on suit, et un seul")
    elif g.genre == RETIRER:
        if j > i + 1:
            raise GesteImpossible(f"{quoi} : la ligne a des sous-lignes — déplacez-les ou retirez-les d'abord")
        del rangs[i]
    elif g.genre == DECOUPER:
        noms = [x.strip() for x in g.noms if x.strip()]
        if len(noms) == 1 or len({coeur.forme(x) for x in noms}) < len(noms):
            raise GesteImpossible(f"{quoi} : au moins deux sous-lignes de noms différents, ou aucune (en bloc)")
        r = rangs[i]
        neuves = [Rangee((r.cle[0], coeur.forme(x)) if not r.cle[1] else (r.cle[0], f"{r.cle[1]}#{k}"), x, r.niveau + 1) for k, x in enumerate(noms, 1)]
        borne(neuves)
        prises = {x.cle for x in rangs[:i + 1] + rangs[j:]}
        if any(x.cle in prises for x in neuves):
            raise GesteImpossible(f"{quoi} : un de ces noms est déjà une ligne ailleurs")
        rangs[i + 1:j] = neuves
    elif g.genre == RENOMMER:
        if len(g.noms) != 1 or not g.noms[0].strip():
            raise GesteImpossible(f"{quoi} : un nom, et un seul")
        rangs[i] = Rangee(rangs[i].cle, g.noms[0].strip(), rangs[i].niveau)
    elif g.genre == SCINDER:
        noms = [x.strip() for x in g.noms if x.strip()]
        if len(noms) < 2:
            raise GesteImpossible(f"{quoi} : au moins deux lignes d'arrivée")
        r = rangs[i]
        neuves = [Rangee((r.cle[0], f"{r.cle[1]}#{k}"), x, r.niveau) for k, x in enumerate(noms, 1)]
        rangs[i:j] = neuves[:1] + rangs[i + 1:j] + neuves[1:]   # les sous-lignes suivent la première
    elif g.genre == FONDRE:
        p = ou(g.vers)
        if i <= p < j:
            raise GesteImpossible(f"{quoi} : une ligne ne se fond pas dans une de ses sous-lignes")
        r, sous = rangs[i], rangs[i + 1:j]
        cible = rangs[p]
        d = cible.niveau + 1 - (r.niveau + 1)
        sous = [Rangee(x.cle, x.nom, x.niveau + d) for x in sous]
        borne(sous)
        del rangs[i:j]
        p = ou(cible.cle)
        rangs[p] = Rangee(cible.cle, f"{cible.nom} (avec {r.nom})", cible.niveau)
        rangs[fin(p):fin(p)] = sous
    else:   # DEPLACER
        bloc = rangs[i:j]
        if g.vers is None or g.vers == ("", ""):
            del rangs[i:j]
            d = -bloc[0].niveau
            rangs += [Rangee(x.cle, x.nom, x.niveau + d) for x in bloc]
            return tuple(rangs)
        p = ou(g.vers)
        if i <= p < j:
            raise GesteImpossible(f"{quoi} : une ligne ne se déplace pas sous une de ses sous-lignes")
        cible = rangs[p]
        d = cible.niveau + 1 - bloc[0].niveau
        bloc = [Rangee(x.cle, x.nom, x.niveau + d) for x in bloc]
        borne(bloc)
        del rangs[i:j]
        p = ou(cible.cle)
        rangs[fin(p):fin(p)] = bloc
    return tuple(rangs)


LUE = "lue"
SANS_PASSAGE = "sans_passage"
EN_ECHEC = "en_echec"


def referentiel() -> dict[str, Any]:
    """Les paramètres de la carte (une copie)."""
    from . import coeur
    return coeur.referentiel()


def membre_du_nom(nom: str, candidats: Sequence[tuple[str, str]]) -> str | None:
    """Le membre publié (comptes de M4) qu'un nom de la carte désigne parmi `candidats` (membre, libellé) : même
    forme, ou sigle du libellé pour un nom d'un seul mot ; None s'il n'en désigne aucun ou plusieurs. Pure. Lu par le
    classeur (M7) pour relier un sous-marché au montant publié qui le porte ; les règles de noms restent ici."""
    from . import coeur
    return coeur.membre_du_nom(nom, candidats)


def segments_publies(comptes: m4.Comptes | None) -> tuple[EntreeDeListe, ...]:
    """Les membres des découpages publiés par la société (comptes de M4), un par (axe, membre), non couverts.
    Pure. Sans comptes ou sans ventilation : vide (le manque est celui de M4)."""
    from . import coeur
    return coeur.segments_publies(comptes)


async def relever(connaissance: Any, *, emetteur: str, comptes: m4.Comptes | None, modele: Modele, le: str,
                  referentiel_: Mapping[str, Any] | None = None, fiche: Any = None,
                  documents_demandes: frozenset[str] | None = None, retenus: "Retenus | None" = None) -> Carte:
    """Relève la carte d'un émetteur par le parcours v6 (contrat 2.0.0, `parcours.py`) : métiers, métier manquant
    d'après les pages produits (candidat), découpage de chaque métier, inventaire en deux lectures, classement en
    champs fixes groupé par le code, stade relevé par le code, décisions prises par la structure, débats, puis le
    contrôle contre les énumérations de la société. Chaque étape : vérification mot pour mot par le code, un tour de
    correction ; chaque phrase gardée est citée par M3. `le` : la date du jour (aucune horloge).
    Montré au modèle (contrat 1.5.0) : les documents que la carte a demandés, EN ENTIER, puis les passages trouvés
    par expressions ; `fiche` (M1) : un document dont la source n'est pas admise n'est montré nulle part (sans
    fiche, rien n'est écarté et la carte le signale). `documents_demandes` (lot 4) : seuls ces documents (les
    réponses aux demandes en cours de la carte, `documents_des_demandes`) sont montrés en entier. `retenus` (contrat
    2.6.0, lot C ter) : ce que vous avez retenu à la validation en vigueur (`retenus_de`) — montré aux étapes des
    débats et des axes, qui ne proposent que des ajouts ; une proposition qui répète un retenu est retirée, nommée ;
    chacune est marquée « document nouveau » ou « déjà lu »."""
    from . import parcours
    return await parcours.relever(connaissance, emetteur=emetteur, comptes=comptes, modele=modele, le=le,
                                ref=referentiel_, fiche=fiche, documents_demandes=documents_demandes,
                                retenus=retenus)


async def retenus_de(depot: "Depot", emetteur: str, *, recueil_depot: Any = None) -> "Retenus | None":
    """Lot C ter : ce que vous avez retenu à la validation en vigueur, pour la lecture d'une carte relevée depuis
    (None : aucune validation)."""
    from . import rangement
    return await rangement.retenus_de(depot, emetteur, recueil_depot=recueil_depot)


async def documents_des_demandes(recueil_depot: Any, emetteur: str, demandes: Sequence[DemandeDeLaCarte]
                                 ) -> frozenset[str]:
    """Les documents (empreintes) de la dernière réponse de la collecte à chacune de ces demandes de la carte."""
    from . import dossier
    return await dossier.documents_des_demandes(recueil_depot, emetteur, demandes)


def empreinte(carte: Carte) -> tuple:
    """Ce qui dit sous quelle méthode la carte a été relevée : contrat, paramètres, comptes, modèles, date."""
    return (carte.version_contrat, carte.version_referentiel, carte.comptes_document, carte.modele, carte.le)


# ── Le relecteur (G8) ────────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Remarque:
    """Ce que le relecteur relève : sa nature (`NATURES`), la ligne visée (clé ; None pour un oubli), le nom
    oublié (écrit dans une pièce de la carte), le motif en une phrase."""
    nature: str
    ligne: tuple[str, str] | None
    nom: str
    motif: str


@dataclass(frozen=True)
class Relecture:
    """La relecture indépendante d'une carte : le relecteur ne voit que la carte et ses pièces."""
    emetteur: str
    remarques: tuple[Remarque, ...]
    refus: tuple[str, ...]
    statut: str                      # lue | en_echec
    raison: str
    modele: str
    carte: tuple                     # l'empreinte de la carte relue
    depense: Depense = Depense()


@dataclass(frozen=True)
class Injection:
    """Une erreur injectée dans une carte pour mesurer le relecteur, et s'il l'a retrouvée."""
    nature: str
    ligne: tuple[str, str] | None
    nom: str
    detail: str
    trouvee: bool = False


@dataclass(frozen=True)
class MesureRelecteur:
    """Les erreurs injectées (élément oublié, marché inventé, double compte), celles retrouvées, les natures
    qu'on n'a pas pu injecter sur cette carte (nommées), le rappel et le seuil du référentiel."""
    injections: tuple[Injection, ...]
    impossibles: tuple[str, ...]
    rappel: float
    seuil: float
    relecture: Relecture

    def suffit(self) -> bool:
        return bool(self.injections) and not self.impossibles and self.rappel >= self.seuil


def message_relecture(carte: Carte) -> str:
    """Ce que voit le relecteur : la carte et ses pièces, rien d'autre (son indépendance tient à ce message)."""
    from . import relecture
    return relecture.message(carte)


async def relire(carte: Carte, *, modele: Modele, referentiel_: Mapping[str, Any] | None = None) -> Relecture:
    """Le relecteur indépendant lit la carte et ses pièces ; chaque remarque est vérifiée par le code (ligne
    connue, nature fermée, nom oublié écrit dans une pièce) ; une remarque fautive est refusée et nommée."""
    from . import relecture
    return await relecture.relire(carte, modele=modele, ref=referentiel_)


async def mesurer_relecteur(carte: Carte, *, modele: Modele,
                            referentiel_: Mapping[str, Any] | None = None) -> MesureRelecteur:
    """Injecte dans une copie de la carte un élément oublié, un marché inventé, un double compte ; fait relire
    la copie ; dit lesquels le relecteur retrouve. Une nature qu'on ne peut injecter sur cette carte est nommée
    (la mesure ne suffit pas alors)."""
    from . import relecture
    return await relecture.mesurer(carte, modele=modele, ref=referentiel_)


# ── Deux passages comparés (G4, question 2 → a) ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class Comparaison:
    """Deux cartes du même émetteur : les lignes propres (clé et segments) doivent être identiques ; le reste
    peut varier, chaque variation listée."""
    identique: bool
    propres_seulement_a: tuple[tuple[str, str], ...]
    propres_seulement_b: tuple[tuple[str, str], ...]
    variations: tuple[str, ...]


def comparer(a: Carte, b: Carte) -> Comparaison:
    from . import coeur
    return coeur.comparer(a, b)


# ── Le dossier (lot 3, 2026-12-12) : la carte relevée une fois, rangée, déclarée ; votre validation ─────────

AUTEUR_SYSTEME = "systeme"
DEBAT_PROPOSE = "propose"          # proposé par le classement, avec sa pièce
DEBAT_DU_GERANT = "gerant"         # écrit par vous à la validation (sans pièce : c'est votre question)
DEBAT_RECONDUIT = "reconduit"      # lot C ter : retenu à une validation précédente, reconduit tel quel (sa pièce suit)
ORIGINES_DEBAT = (DEBAT_PROPOSE, DEBAT_DU_GERANT, DEBAT_RECONDUIT)


class ValidationRefusee(ValueError):
    """Une validation mal formée (sans auteur, signée du système, sans motif, débats hors des bornes ou nommant
    une ligne inconnue) ou qui ne porte pas sur la carte en vigueur."""


class RechercheRefusee(ValidationRefusee):
    """Lot 5b-2 : une recherche ciblée que vous demandez est refusée AVANT d'être rangée (motif nommé)."""


class ReleveRefuse(ValidationRefusee):
    """M4 rouvert, lot C bis : votre demande de relever la carte avec les documents du courrier est refusée AVANT
    d'être rangée (motif nommé)."""


class QuestionRefusee(ValidationRefusee):
    """Une question au chat refusée AVANT tout appel au modèle (lot 5b-1) : carte refaite depuis, question vide ou
    trop longue, ligne absente du tableau, modèle non branché, plafond de dépense atteint — motif nommé."""


@dataclass(frozen=True)
class CarteRangee:
    """Une carte relevée et sa relecture indépendante, rangées avec leur dépense (réussies ou non : une dépense
    ne se perd pas). `cle` : les documents lus par M3, les comptes lus et la méthode (référentiel) — une carte ne
    se relève que si l'un d'eux change. `empreinte` : le JSON canonique de la carte et de sa relecture, ce que
    votre validation désigne."""
    rang: int
    emetteur: str
    cle: str
    le: str
    empreinte: str
    carte: Carte
    relecture: Relecture | None = None

    def depense(self) -> Depense:
        r = self.relecture.depense if self.relecture is not None else Depense()
        return Depense(modeles_usd=self.carte.depense.modeles_usd + r.modeles_usd,
                       web_usd=self.carte.depense.web_usd + r.web_usd)

    def en_echec(self) -> tuple[str, ...]:
        rendus = []
        if self.carte.statut_lecture == EN_ECHEC:
            rendus.append(f"carte : {self.carte.raison}")
        if self.relecture is not None and self.relecture.statut == EN_ECHEC:
            rendus.append(f"relecteur : {self.relecture.raison}")
        return tuple(rendus)


@dataclass(frozen=True)
class DebatValide:
    """Un débat que vous retenez : la question, les lignes qu'il déplace (clés de la carte), son origine
    (proposé ou le vôtre) et, proposé, sa pièce."""
    question: str
    lignes: tuple[tuple[str, str], ...]
    origine: str
    piece: Piece | None = None
    # Contrat 2.6.0 (lot C ter) : son point d'arrivée (proposé : celui de la carte ; reconduit : repris) — ce qui
    # reconnaît, sur une carte relevée, une proposition qui le répète ; `retenu_le` : la date où vous l'avez
    # retenu la première fois (reconduit : celle d'origine).
    arrivee: tuple[Geste, ...] = ()
    retenu_le: str = ""


@dataclass(frozen=True)
class AxeValide:
    """Un axe de suivi que vous retenez (contrat 2.1.0) : proposé (avec sa pièce) ou le vôtre. Sans plafond :
    c'est vous qui limitez leur nombre."""
    nom: str
    parametre: str
    lignes: tuple[tuple[str, str], ...]
    origine: str
    angle: str = ""
    effet: str = ""
    piece: Piece | None = None
    retenu_le: str = ""     # contrat 2.6.0 (lot C ter) : comme `DebatValide.retenu_le`


@dataclass(frozen=True)
class GesteValide:
    """Une de vos corrections (lot 5a) : le geste et sa qualification (`QUALIFICATIONS`), dans l'ordre joué."""
    geste: Geste
    qualification: str


@dataclass(frozen=True)
class Validation:
    """Votre validation de la carte et des débats, en un lot (G7) : signée, motivée, datée, sur la carte que vous
    avez vue (son empreinte). Jamais prise par le système. La plus récente est en vigueur."""
    emetteur: str
    auteur: str
    motif: str
    le: str
    carte: str
    debats: tuple[DebatValide, ...]
    axes: tuple[AxeValide, ...] = ()
    # Contrat 2.2.0 (lot 5a) : vos corrections, rejouées sur la carte vue avant d'être rangées ; `abandons` : les
    # rangs (à partir de 1) des corrections de la validation précédente que vous abandonnez — toute correction
    # précédente est reprise, déjà acquise, ou abandonnée par vous (jamais perdue en silence).
    gestes: tuple[GesteValide, ...] = ()
    abandons: tuple[int, ...] = ()
    # Contrat 2.6.0 (lot C ter) : sur une carte relevée depuis la validation précédente, chacun de ses axes et débats
    # est reconduit (origine `reconduit`) ou abandonné par vous (son rang, à partir de 1) — jamais perdu en silence.
    abandons_axes: tuple[int, ...] = ()
    abandons_debats: tuple[int, ...] = ()


@dataclass(frozen=True)
class Retenus:
    """Lot C ter : ce que vous avez retenu à la validation en vigueur, montré à la lecture d'une carte relevée depuis
    (« déjà retenus par le gérant : ne pas les reproposer »). `documents_lus` : ceux de la carte validée (None : carte
    antérieure au contrat 2.6.0, qui ne les gardait pas) ; `documents_nouveaux` : à défaut, ceux arrivés par le
    courrier depuis elle — ce qui marque une proposition « document nouveau » ou « déjà lu ». `metiers` : ceux de
    la carte validée ; un métier relevé qui recouvre les mêmes segments publiés (sans segment : le même nom) garde leur
    découpage et leurs sous-marchés, sans le redemander au modèle — la société n'a pas changé sa présentation."""
    le: str
    axes: tuple[AxeValide, ...]
    debats: tuple[DebatValide, ...]
    documents_lus: frozenset[str] | None = None
    documents_nouveaux: frozenset[str] = frozenset()
    metiers: tuple["Metier", ...] = ()    # ceux de la carte validée : leur découpage est reconduit (option A)

    def nouveau(self, piece: Piece | None) -> bool:
        doc = "" if piece is None else str(piece.origines.get("document") or "")
        if self.documents_lus is not None:
            return bool(doc) and doc not in self.documents_lus
        return doc in self.documents_nouveaux


@dataclass(frozen=True)
class DemandeDeLaCarte:
    """Ce que la carte demande à la collecte (genre de M2), au fil de son pas : `depuis` vide pour un genre
    « dernier », la clôture des derniers comptes de M4 sinon ; `motif` : pourquoi (lot 3b, contrat 1.3.0)."""
    genre: str
    depuis: str
    motif: str
    sujet: str = ""    # contrat 1.6.0 (lot 4) : la recherche ciblée — un métier publié, ou un nom non couvert


@dataclass(frozen=True)
class VueCarte:
    """Ce que le pas de la carte sait à ce passage (calculé par l'appelant, avant le pas) : la carte en vigueur,
    si elle est à jour, ce qui l'attend ou l'a fait échouer, la dépense que le chef ne connaît pas encore."""
    emetteur: str
    rangee: CarteRangee | None = None
    a_jour: bool = False
    attente: str = ""
    sans_modele: bool = False
    echec: str = ""
    a_declarer: tuple[tuple[int, Depense], ...] = ()
    erreur: str = ""
    demandes: tuple[DemandeDeLaCarte, ...] = ()
    # Lot 4 : la carte est à refaire et des documents sont à demander — que seul son pas lance ; l'étude rouvre le
    # pas s'il est déjà fait (sinon la carte attendrait des documents que personne ne demande).
    a_demander: bool = False


@dataclass
class EnvoiCarte:
    """Ce que le pas a déclaré au chef de dossier, rangé avec l'état du dossier (même transaction) ; un rejeu du
    pas dans le même passage ne déclare rien deux fois, et l'échec n'est rendu qu'une fois."""
    emetteur: str
    declarees: list[int] = field(default_factory=list)
    echec_signale: bool = False


class Depot(Protocol):
    """Le rangement de la carte (tables `profits_*`, migration 068) : tout en ajout seul."""

    async def ranger_carte(self, ligne: Mapping[str, Any]) -> int: ...

    async def cartes(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    async def carte(self, emetteur: str, rang: int) -> Mapping[str, Any] | None: ...

    async def declarer(self, emetteur: str, rangs: Sequence[int]) -> None: ...

    async def declarees(self, emetteur: str) -> set[int]: ...

    async def ajouter_validation(self, ligne: Mapping[str, Any]) -> None: ...

    async def validations(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    # contrat 2.3.0 (lot 5b-1, migration 069) : la dépense de chaque question au chat — jamais son texte
    async def ajouter_question(self, ligne: Mapping[str, Any]) -> None: ...

    async def questions(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    # contrat 2.4.0 (lot 5b-2, migration 070) : les recherches ciblées que vous demandez (« il manque X »)
    async def ajouter_recherche(self, ligne: Mapping[str, Any]) -> None: ...

    async def recherches(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    # contrat 2.5.0 (M4 rouvert, lot C bis, migration 073) : vos demandes de relever la carte avec le courrier
    async def ajouter_releve(self, ligne: Mapping[str, Any]) -> None: ...

    async def releves(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    # contrat 2.8.0 (migration 083) : les découpages que la société publie, relevés à votre demande
    async def ajouter_decoupages(self, ligne: Mapping[str, Any]) -> None: ...

    async def decoupages(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...


class DepotMemoire:
    """Le même rangement en mémoire (contrôles ; passage sans base). Ajout seul, ordre d'arrivée."""

    def __init__(self) -> None:
        self.lignes: dict[str, list[dict[str, Any]]] = {"cartes": [], "declarations": [], "validations": [],
                                                        "questions": [], "recherches": [], "releves": [], "decoupages": []}

    def _ajouter(self, table: str, ligne: Mapping[str, Any]) -> int:
        import json
        rang = sum(len(v) for v in self.lignes.values()) + 1
        self.lignes[table].append({"rang": rang, **json.loads(json.dumps(dict(ligne)))})
        return rang

    def _de(self, table: str, emetteur: str) -> list[dict[str, Any]]:
        return [l for l in self.lignes[table] if l["emetteur"] == emetteur]

    async def ranger_carte(self, ligne: Mapping[str, Any]) -> int:
        return self._ajouter("cartes", ligne)

    async def cartes(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{"rang": l["rang"], "cle": l["cle"], "le": l["le"], "empreinte": l["empreinte"]}
                for l in self._de("cartes", emetteur)]

    async def carte(self, emetteur: str, rang: int) -> Mapping[str, Any] | None:
        for l in self._de("cartes", emetteur):
            if l["rang"] == rang:
                return {k: v for k, v in l.items() if k != "rang"}
        return None

    async def declarer(self, emetteur: str, rangs: Sequence[int]) -> None:
        for r in rangs:
            if int(r) in await self.declarees(emetteur):
                raise ValueError(f"carte {r} déjà déclarée")   # la base refuse aussi (unicité)
            self._ajouter("declarations", {"emetteur": emetteur, "carte": int(r)})

    async def declarees(self, emetteur: str) -> set[int]:
        return {l["carte"] for l in self._de("declarations", emetteur)}

    async def ajouter_validation(self, ligne: Mapping[str, Any]) -> None:
        self._ajouter("validations", ligne)

    async def validations(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{k: v for k, v in l.items() if k != "rang"} for l in self._de("validations", emetteur)]

    async def ajouter_question(self, ligne: Mapping[str, Any]) -> None:
        self._ajouter("questions", ligne)

    async def questions(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{k: v for k, v in l.items() if k != "rang"} for l in self._de("questions", emetteur)]

    async def ajouter_recherche(self, ligne: Mapping[str, Any]) -> None:
        self._ajouter("recherches", ligne)

    async def recherches(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{k: v for k, v in l.items() if k != "rang"} for l in self._de("recherches", emetteur)]

    async def ajouter_decoupages(self, ligne: Mapping[str, Any]) -> None:
        self._ajouter("decoupages", ligne)

    async def decoupages(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return self._de("decoupages", emetteur)

    async def ajouter_decoupages(self, ligne: Mapping[str, Any]) -> None:
        self._ajouter("decoupages", ligne)

    async def decoupages(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{k: v for k, v in l.items() if k != "rang"} for l in self._de("decoupages", emetteur)]

    async def ajouter_releve(self, ligne: Mapping[str, Any]) -> None:
        self._ajouter("releves", ligne)

    async def releves(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{k: v for k, v in l.items() if k != "rang"} for l in self._de("releves", emetteur)]


def depot_base(connexion: Any) -> Depot:
    """Le rangement en base sur une connexion que l'appelant possède (migration 068)."""
    from .depot_base import DepotBase
    return DepotBase(connexion)


async def etablir_au_dossier(depot: Depot, *, comptes: m4.Comptes | None, connaissance: Any, emetteur: str,
                             modele: Modele | None, le: str, releve_permis: bool, echecs: int,
                             vue_recueil: Any, vue_lecture: Any, fiche: Any = None,
                             releve_si_perimee: bool = False, recueil_depot: Any = None,
                             recherches_permises: bool = False) -> VueCarte:
    """La carte d'un émetteur à ce passage : relevée (payante : trois lectures, puis le relecteur) seulement si
    c'est permis (tri des filtres fait, pas de la carte pas encore fait, dossier hors pause), une fois ses demandes
    à la collecte réglées et chaque document collecté mis en lecture (`vue_recueil`, `vue_lecture` : lus par
    l'appelant), et si les documents lus, les comptes ou la méthode ont changé depuis la dernière ; après un échec,
    relevée de nouveau tant que le pas n'a pas échoué deux fois. Rangée avec sa dépense, réussie ou non. Sans
    modèle : elle attend. `releve_si_perimee` (lot 4) : hors de ce qui est permis, relevée quand même si sa clé a
    changé (une carte que vous n'avez pas encore relue suit la méthode et les documents en vigueur) — jamais pour
    réessayer un échec. `recherches_permises` (lot 5b-2 : hors pause, tri des filtres fait) : une recherche ciblée
    que vous avez demandée est lancée (le pas se rouvre, même carte validée), et la carte est relevée UNE fois
    à l'arrivée de ses documents (sa clé a changé), même validée. Sous la même permission (contrat 2.5.0) : les
    documents du courrier que vous avez demandé de lire (`demander_releve_courrier`) entrent dans la clé, et la
    carte sur laquelle vous l'avez demandé est relevée UNE fois avec eux, même validée."""
    from . import dossier
    return await dossier.etablir_au_dossier(depot, comptes=comptes, connaissance=connaissance, emetteur=emetteur,
                                            modele=modele, le=le, releve_permis=releve_permis, echecs=echecs,
                                            vue_recueil=vue_recueil, vue_lecture=vue_lecture, fiche=fiche,
                                            releve_si_perimee=releve_si_perimee, recueil_depot=recueil_depot,
                                            recherches_permises=recherches_permises)


def demandes_du_dossier(comptes: m4.Comptes, ref: Mapping[str, Any] | None = None) -> tuple[DemandeDeLaCarte, ...]:
    """Ce que la carte demande à la collecte pour ces comptes (référentiel, section `dossier.demandes`)."""
    from . import dossier
    return dossier.demandes_du_dossier(comptes, ref)


def pas_carte(nom: str, vue: VueCarte | None, envoi: EnvoiCarte, *, apres: tuple[str, ...] = (),
              vue_recueil: Any = None, envoi_recueil: Any = None) -> Any:
    """Le pas de la carte déclaré au chef de dossier : il demande ses documents à la collecte (dans `envoi_recueil`,
    rangé par l'appelant) et les suit, attend la carte, déclare sa dépense une fois (et celle de ses demandes), et
    rend « fait » (ou « indisponible » quand une liste de l'émetteur reste non couverte, une ligne non classée,
    aucun passage, ou qu'un document demandé n'existe pas). Votre relecture, si l'interrupteur la demande, suit
    (acte « lecture:<pas> »)."""
    from . import dossier
    return dossier.pas_carte(nom, vue, envoi, apres=apres, vue_recueil=vue_recueil, envoi_recueil=envoi_recueil)


async def ranger_envoi(depot: Depot, envoi: EnvoiCarte) -> None:
    """Range ce que le pas a déclaré (à appeler dans la transaction qui range l'état du dossier)."""
    if envoi.declarees:
        await depot.declarer(envoi.emetteur, sorted(set(envoi.declarees)))


async def carte_en_vigueur(depot: Depot, emetteur: str) -> CarteRangee | None:
    """La dernière carte rangée, relue à l'identique."""
    from . import rangement
    return await rangement.derniere(depot, emetteur)


async def valider(depot: Depot, emetteur: str, *, carte: str, auteur: str, motif: str, le: str,
                  debats: Sequence[Mapping[str, Any]], axes: Sequence[Mapping[str, Any]] = (),
                  gestes: Sequence[Mapping[str, Any]] = (), abandons: Sequence[Any] = (),
                  abandons_axes: Sequence[Any] = (), abandons_debats: Sequence[Any] = ()) -> Validation:
    """Votre validation de la carte `carte` (son empreinte, celle que vous avez vue) et des débats retenus.
    `debats` : chacun `{"question", "lignes": [[nom, marche], …]}` et, pour un débat proposé, `"propose": i`
    (son rang dans les débats de la carte : sa pièce suit). `axes` (contrat 2.1.0) : les axes de suivi retenus,
    chacun `{"nom", "parametre", "lignes", "angle", "effet"}` et, proposé, `"propose": i` — sans plafond.
    `gestes` (contrat 2.2.0, lot 5a) : vos corrections au tableau, dans l'ordre joué, chacune `{"genre", "ligne":
    [clé], "vers": [clé] | None, "noms": [...], "qualification"}` — rejouées sur la carte avant d'être rangées.
    `abandons` : les rangs des corrections de la validation précédente que vous abandonnez (toute correction
    précédente est reprise, déjà acquise ou abandonnée).
    Contrat 2.6.0 (lot C ter) : un axe ou un débat de la validation précédente se reconduit par `{"reconduit": i}`
    (son rang dans la validation précédente, à partir de 1 : repris tel quel, sa pièce et sa date suivent ; ses
    lignes doivent exister sur cette carte) ; sur une carte relevée depuis la validation précédente, chacun de ses
    axes et débats est reconduit ou abandonné (`abandons_axes`, `abandons_debats` : leurs rangs).
    Refusée si la carte n'est plus celle en vigueur."""
    from . import rangement
    return await rangement.valider(depot, emetteur, carte=carte, auteur=auteur, motif=motif, le=le, debats=debats,
                                   axes=axes, gestes=gestes, abandons=abandons, abandons_axes=abandons_axes,
                                   abandons_debats=abandons_debats)


async def apercu(depot: Depot, emetteur: str, *, carte: str, gestes: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Le tableau des lignes après vos corrections en cours (lot 5a), sur la carte `carte` (son empreinte) : chacune
    rejouée par le code, avec son sort (appliqué, déjà acquis, conflit nommé). Rien d'écrit."""
    from . import rangement
    return await rangement.apercu(depot, emetteur, carte=carte, gestes=gestes)


async def demander_au_chat(depot: Depot, emetteur: str, *, carte: str, gestes: Sequence[Mapping[str, Any]],
                           ligne: Sequence[str] | None, question: str, pieces: Mapping[str, Any], modele: Any,
                           le: str) -> dict[str, Any]:
    """Une question du gérant au chat de la relecture (lot 5b-1), sur la carte `carte` (son empreinte) et vos
    corrections en cours `gestes` (forme de `apercu`) ; `ligne` : la clé de la ligne interrogée, ou rien ;
    `pieces` : les pièces de la vue de l'écran (M3). Payant (le modèle reçu) : refusée AVANT l'appel
    (`QuestionRefusee`) si la carte a été refaite, si la question est vide ou trop longue, si la ligne n'est pas
    au tableau, sans modèle, ou si le plafond de dépense entre deux validations est atteint. Rend la réponse vérifiée
    par le code (citations retrouvées ou non, corrections proposées rejouées) et la dépense ; seule la dépense est
    rangée, jamais la conversation."""
    from . import rangement
    return await rangement.demander_au_chat(depot, emetteur, carte=carte, gestes=gestes, ligne=ligne,
                                            question=question, pieces=pieces, modele=modele, le=le)


async def demander_une_recherche(depot: Depot, emetteur: str, *, carte: str, sujet: str, connaissance: Any,
                                 vue_recueil: Any, le: str) -> dict[str, Any]:
    """« Il manque X » (lot 5b-2) : votre demande d'une recherche ciblée sur `sujet`, depuis la carte `carte` (son
    empreinte). Gratuite ici (rien n'est cherché : la tâche de fond la lance au passage suivant, la dépense web est
    déclarée par le dossier). Refusée AVANT d'être rangée (`RechercheRefusee`) si la carte a été refaite, si le
    sujet n'en est pas un pour la collecte, si la carte le couvre déjà, si les documents du dossier le nomment DÉJÀ
    (`connaissance` : M3 — alors un document ne manque pas : le relevé l'a manqué, une cause de méthode), si la
    même recherche a déjà été faite (`vue_recueil` : M2) ou demandée, ou au-delà de `chat.recherches_max` entre deux
    validations. Rend l'état des recherches que l'écran montre."""
    from . import rangement
    return await rangement.demander_une_recherche(depot, emetteur, carte=carte, sujet=sujet,
                                                  connaissance=connaissance, vue_recueil=vue_recueil, le=le)


async def demander_releve_courrier(depot: Depot, emetteur: str, *, carte: str, recueil_depot: Any,
                                   le: str) -> dict[str, Any]:
    """« Relever la carte avec ces documents » (M4 rouvert, lot C bis) : votre demande que la carte `carte` (son
    empreinte) soit relevée avec les documents arrivés par le relevé du courrier depuis elle. Gratuite ici (rien
    n'est relevé : la tâche de fond relève la carte au passage suivant, hors pause, ≈ 0,02 $, puis redemande votre
    validation ; vos corrections sont rejouées). La demande nomme les documents : un courrier arrivé APRÈS elle
    reste hors de la clé. Refusée AVANT d'être rangée (`ReleveRefuse`) si la carte a été refaite, ou s'il n'y a
    aucun document du courrier non lu et pas encore demandé. Rend l'état de vos demandes que l'écran montre."""
    from . import rangement
    return await rangement.demander_releve_courrier(depot, emetteur, carte=carte, recueil_depot=recueil_depot,
                                                    le=le)


async def validation_en_vigueur(depot: Depot, emetteur: str) -> Validation | None:
    from . import rangement
    return await rangement.validation_en_vigueur(depot, emetteur)


async def gestes_retenus(depot: Depot, emetteur: str, carte: Carte) -> tuple[Geste, ...]:
    """Lot C quater : les corrections de la validation en vigueur, prêtes à rejouer sur `carte` — leurs lignes
    retrouvées depuis la carte validée (`Carte.reancrer`) ; sur la carte validée elle-même, telles quelles."""
    from . import rangement
    v = await rangement.validation_en_vigueur(depot, emetteur)
    if v is None:
        return ()
    depuis = await rangement.carte_validee(depot, emetteur, v)
    return tuple(carte.reancrer(g.geste, depuis)[0] if depuis is not None and depuis != carte else g.geste
                 for g in v.gestes)


async def vue_ecran(depot: Depot, emetteur: str, *, connaissance: Any = None,
                    connaissance_depot: Any = None, vue_recueil: Any = None,
                    recueil_depot: Any = None) -> dict[str, Any]:
    """Ce que l'écran montre (lot 3c) : la carte en vigueur et sa relecture, l'historique, les validations et,
    avec la connaissance de M3 (`lire_connaissance`) et son dépôt, `pieces` : pour chaque pièce citée, ses lignes
    surlignées dans le document, sa page et ce que vaut sa source aujourd'hui (G10). Les deux ou aucun.
    `vue_recueil` (M2, lot 5b-2) : l'état de la collecte de chacune de vos recherches ciblées. `recueil_depot`
    (M4 rouvert, lot C) : `non_lus`, les documents arrivés par le relevé du courrier depuis la carte en vigueur."""
    from . import rangement
    return await rangement.vue_ecran(depot, emetteur, connaissance=connaissance,
                                     connaissance_depot=connaissance_depot, vue_recueil=vue_recueil,
                                     recueil_depot=recueil_depot)


async def demander_les_decoupages(depot: Depot, emetteur: str, *, connaissance: Any, fiche: Any, modele: Modele, carte: str, le: str) -> None:
    """Relever, dans les documents d'un an, comment la société découpe elle-même ses ventes (≈ 0,002 $), et le ranger. `ValidationRefusee` si rien n'est à lire."""
    from . import decoupages
    await decoupages.demander(depot, emetteur, connaissance=connaissance, fiche=fiche, modele=modele, carte=carte, le=le)


async def conseil_de_decoupage(depot: Depot, emetteur: str, comptes: m4.Comptes | None) -> dict[str, Any] | None:
    """Faut-il chiffrer cette ligne à part ? Par activité : l'axe à retenir, le conseil pour chaque partie, et les gestes proposés. Gratuit ; rien n'est appliqué."""
    from . import decoupages
    return await decoupages.conseil(depot, emetteur, comptes)


__all__ = [
    "demander_les_decoupages", "conseil_de_decoupage",
    "VERSION_CONTRAT", "NOM_DU_MODULE", "DemandeDeLaCarte", "demandes_du_dossier", "VENDU", "EN_DEVELOPPEMENT", "ACCORD_NON_CONCLU", "PLATEFORME", "STATUTS",
    "ORIGINES", "LIGNE_PROPRE", "EN_PLATEFORME", "DANS_SON_METIER", "FONDU", "SANS_METIER", "TRAITEMENTS",
    "METIER_VENDU", "EN_CONSTRUCTION", "CANDIDAT", "STATUTS_METIER", "DE_LA_SYNTHESE", "DU_PLANCHER",
    "DES_PAGES_PRODUITS", "ORIGINES_METIER", "PAR_PRODUITS", "PAR_SOUS_MARCHES", "EN_BLOC", "DECOUPAGES", "Metier",
    "SousMarche", "OUBLI",
    "MARCHE_NON_SOUTENU", "DOUBLE_COMPTE", "CLASSEMENT", "NATURES", "Debat", "Remarque", "Relecture", "Injection",
    "MesureRelecteur", "Comparaison", "message_relecture", "relire", "mesurer_relecteur", "comparer",
    "SEGMENT_PUBLIE", "LISTE_DU_DOCUMENT", "ReferentielInvalide", "Modele", "Piece", "Element",
    "EntreeDeListe", "Carte", "LUE", "SANS_PASSAGE", "EN_ECHEC", "referentiel", "segments_publies",
    "relever", "empreinte", "AUTEUR_SYSTEME", "DEBAT_PROPOSE", "DEBAT_DU_GERANT", "ORIGINES_DEBAT",
    "ValidationRefusee", "CarteRangee", "DebatValide", "Validation", "VueCarte", "EnvoiCarte", "Depot",
    "DepotMemoire", "depot_base", "etablir_au_dossier", "pas_carte", "ranger_envoi", "carte_en_vigueur", "valider",
    "validation_en_vigueur", "vue_ecran", "documents_des_demandes",
    "Geste", "Rangee", "GesteImpossible", "GESTES", "RETIRER", "RATTACHER", "DECOUPER", "QUALIFICATIONS", "PROPRE_AU_DOSSIER",
    "CAUSE_DE_METHODE", "GESTES_DES_DEBATS", "apercu", "demander_au_chat", "QuestionRefusee",
    "demander_une_recherche", "RechercheRefusee", "demander_releve_courrier", "ReleveRefuse", "GesteValide", "Sort", "SORTS", "APPLIQUE", "DEJA_ACQUIS", "CONFLIT", "appliquer",
    "DEBAT_RECONDUIT", "Retenus", "retenus_de", "AxeValide", "AxeDeSuivi", "gestes_retenus",
]
