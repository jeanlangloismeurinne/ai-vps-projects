"""Contrat du module « Calcul d'une estimation » : UNE FORMULE JUSTE, DEPUIS DES FAITS DU CARNET, OU RIEN.

*Ce que ferait un vrai fonds* : l'analyste écrit la mécanique de son estimation avec les faits qu'il a ; le tableur
calcule ; le directeur de la recherche cherche la faute de construction et la montre du doigt dans le libellé ; tant
qu'elle n'est pas corrigée, le chiffre ne sort pas du bureau. Une fourchette accompagne toujours le chiffre.

- **Les calculs types d'abord** (`gabarits.py`) : quatre formules générales, réglées et mesurées ; le modèle choisit les faits et
  juge, il n'écrit pas la formule. La formule libre ci-dessous n'est qu'un SECOURS, pour une ligne où aucun ne s'applique.
- **Le modèle écrit la formule**, avec des faits (F…) et des jugements déclarés (J…) ; il n'écrit aucun nombre.
- **Le code calcule** : unités composées jusqu'à la grandeur demandée, fourchette, poids de chaque terme. Les fautes
  mécaniques n'ont pas de mots pour s'écrire : la distance d'une prolongation, la moyenne d'un parc, la remise sont des
  BRIQUES ; une croissance n'existe que dans `prolonger` ; un rythme de lancement n'entre pas.
- **L'évaluateur** cherche la faute de construction, fiche de méthode en main ; il doit citer les mots qui la prouvent,
  et le code vérifie que ces mots existent. Une formule non acceptée ne sort pas : `Estimation.retenus` est vide.

Ni base, ni réseau : le modèle est un appel reçu (`Appel`). Rien n'est propre à une société ni à un secteur.
"""
from __future__ import annotations

from dataclasses import dataclass, field, fields, is_dataclass, replace
from typing import Any, Awaitable, Callable, Mapping, Sequence

VERSION_CONTRAT = "1.7.0"   # 1.6.0 (2026-12-24) : `Question.monnaie`, une société qui compte en euros ; 1.5.0 (2026-12-24) : `derniere`, une estimation se révise ; 1.4.0 : `recalculer`, un jugement corrigé sans modèle ; `Question.jeu`, le calcul par filtres d'un produit pas encore vendu ; 1.3.0 : un terme garde la clé des faits du carnet dont il vient (`cles`) ; 1.2.0 (2026-12-23) : un seul modèle par ligne, déroulé d'année en année (`choix`, `precedent`) ; 1.1.0 (2026-12-23) : un manque porte un besoin stable, trié par ce qu'il changerait
NOM_DU_MODULE = "calcul"
DEJA = "deja_retenu"                                 # le terme d'un calcul rangé qui porte ce que les années d'avant ont cumulé

FAIT, PREVISION, JUGEMENT = "fait", "prevision", "jugement"
GENRES = (FAIT, PREVISION, JUGEMENT)
AU_PIC = "au_pic"
COMPTES, BASE, CALCULE = "comptes", "base", "calcule"   # d'où vient un fait établi hors du carnet

# (consigne, message, température) → l'objet JSON rendu ; l'appelant tient le modèle, la dépense et le plafond.
Appel = Callable[[str, str, float], Awaitable[Any]]


class FormuleRefusee(ValueError):
    """La formule ne se calcule pas ou écrit une faute mécanique ; le message dit quoi corriger."""


@dataclass(frozen=True)
class Grandeur:
    """Un terme possible. `dimension` : ((base, exposant), …) trié ; `debut`, `fin` : la période observée (vides : aucune) ;
    `genre` prevision : la réponse d'un tiers, jamais un ingrédient ; `depart` : LE point de départ des ventes de la ligne."""
    id: str
    quoi: str
    bas: float
    central: float
    haut: float
    dimension: tuple[tuple[str, int], ...]
    unite: str = ""
    debut: str = ""
    fin: str = ""
    origine: str = ""
    genre: str = FAIT
    depart: bool = False
    source: str = ""
    cles: tuple[str, ...] = ()
    propre: bool = False                  # une part qui décrit ce que la SOCIÉTÉ sert ou fait, jamais une restriction du marché


@dataclass(frozen=True)
class Question:
    """Ce qu'on cherche : la grandeur, sa dimension, et la fenêtre sur laquelle elle porte."""
    texte: str
    dimension: tuple[tuple[str, int], ...]
    debut: str
    fin: str
    jeu: str = ""                         # AU_PIC : un produit pas encore vendu, sa population filtrée restriction par restriction
    segment: str = ""                     # le profil de clients que la ligne vise, tel que la carte le nomme (« KRAS G12D »)
    monnaie: str = "$"                    # le signe de la monnaie des comptes de la société : ce que le modèle lit et écrit


@dataclass(frozen=True)
class Calcul:
    """Une formule calculée. `poids` : la part de chaque terme dans l'incertitude ; `lectures` : ce que les briques ont fait."""
    nom: str
    formule: str
    raisonnement: str
    bas: float
    central: float
    haut: float
    termes: tuple[Grandeur, ...]
    poids: tuple[tuple[str, float], ...]
    lectures: tuple[str, ...]


@dataclass(frozen=True)
class Avis:
    """L'évaluation d'un calcul : `fautes` retenues (majorité), chacune avec sa preuve citée ; `ecartees` : sans preuve."""
    accepte: bool
    fautes: tuple[str, ...]
    ecartees: tuple[str, ...]


@dataclass(frozen=True)
class Manque:
    """Ce qui manque au calcul. `besoin` : la case (« clients_prix_duree.duree »), stable d'un passage à l'autre, vide pour une
    formule libre ; `poids` : ce que le savoir changerait au résultat."""
    besoin: str
    quoi: str
    unite: str
    poids: float = 0.0


@dataclass(frozen=True)
class Derniere:
    """La dernière estimation d'une période : ses jugements (« calcul.terme » → trio), leurs appuis, et les faits qu'elle avait sous les yeux (leur clé, ou leur
    texte s'ils viennent des comptes) ; `vus` vide : on ne sait pas, rien n'est tenu pour neuf."""
    jugements: Mapping[str, tuple[float, float, float]]
    vus: frozenset[str] = frozenset()
    appuis: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Estimation:
    """`retenus` vide : aucune formule acceptée, `motifs` dit pourquoi ; `trio` alors None. `a_chercher` : les faits
    publiés qui changeraient le plus le résultat, du plus au moins lourd ; jamais les ventes de la ligne, que ses comptes disent."""
    retenus: tuple[Calcul, ...]
    trio: tuple[float, float, float] | None
    signaux: tuple[str, ...]
    motifs: tuple[str, ...]
    a_chercher: tuple[Manque, ...]
    tours: int
    version_referentiel: str = ""
    version_contrat: str = VERSION_CONTRAT
    choix: tuple[Mapping[str, Any], ...] = ()                          # quels faits remplissent quelles cases, repris pour une autre année
    juges: Mapping[str, tuple[float, float, float]] = field(default_factory=dict)   # besoin → jugement retenu


def referentiel() -> dict[str, Any]:
    from . import coeur
    return coeur.referentiel()


def dire(x: Any, monnaie: str) -> Any:
    """Les textes de ce module écrivent « ¤ » pour la monnaie des comptes : la voici dite, dans tout l'objet. Un texte venu
    d'un document garde ses propres signes."""
    if isinstance(x, str):
        return x.replace("¤", monnaie)
    if is_dataclass(x) and not isinstance(x, type):
        return replace(x, **{f.name: dire(getattr(x, f.name), monnaie) for f in fields(x) if f.init})
    if isinstance(x, Mapping):
        return {dire(k, monnaie): dire(v, monnaie) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return type(x)(dire(v, monnaie) for v in x)
    return x


def _unites_lues(x: Any, monnaie: str) -> Any:
    """La réponse du modèle, ses unités ramenées à celles du module (« €/an » → « ¤/an »)."""
    if isinstance(x, Mapping):
        return {k: v.replace(monnaie, "¤") if k == "unite" and isinstance(v, str) else _unites_lues(v, monnaie) for k, v in x.items()}
    return [_unites_lues(v, monnaie) for v in x] if isinstance(x, list) else x


def _dans(appel: Appel, monnaie: str) -> Appel:
    async def parler(consigne: str, message: str, *a: Any, **kw: Any) -> Any:
        return _unites_lues(await appel(dire(consigne, monnaie), dire(message, monnaie), *a, **kw), monnaie)
    return parler


def cases_a_remplir() -> str:
    """Ce dont les calculs types ont besoin, pour qui lit des documents."""
    from . import gabarits
    return "\n".join(f"- {n} ({v['quand']}) : " + " ; ".join(x[1] for x in v["cases"].values()) for n, v in gabarits.GAB.items())


def texte(faits: Sequence[Grandeur], monnaie: str = "$") -> str:
    """Le carnet tel que le modèle le lit."""
    from . import gabarits
    return dire(gabarits.carnet_texte({g.id: gabarits._vers(g) for g in faits}), monnaie)


def calculer(nom: str, formule: str, grandeurs: Mapping[str, Grandeur], question: Question, *, raisonnement: str = "") -> Calcul:
    """La formule calculée, ou `FormuleRefusee`. Fourchette : chaque terme bougé seul, écarts composés en racine des carrés."""
    from . import coeur
    try:
        return dire(coeur.calculer(nom, formule, grandeurs, question, raisonnement=raisonnement), question.monnaie)
    except FormuleRefusee as exc:
        raise FormuleRefusee(dire(str(exc), question.monnaie)) from None


async def evaluer(appel: Appel, question: Question, calcul: Calcul) -> Avis:
    """Le directeur de la recherche : la construction est-elle juste ? Une faute sans preuve retrouvée ne compte pas."""
    from . import atelier
    return dire(await atelier.evaluer(_dans(appel, question.monnaie), question, calcul), question.monnaie)


async def estimer(appel: Appel, question: Question, faits: Sequence[Grandeur], unites: Mapping[str, Mapping[str, Any]],
                  *, bornes: Sequence[Any] = (), choix: Sequence[Mapping[str, Any]] = (),
                  precedent: Mapping[str, tuple[float, float, float]] | None = None, avant: Sequence[tuple[float, float, float]] = (),
                  derniere: Derniere | None = None) -> Estimation:
    """Les calculs types ; si aucun ne tient, la formule libre : écrire, vérifier par le code, évaluer, corriger ; puis juger à la médiane et poser contre les `bornes` (module
    `ordres`). `choix` : le modèle de la ligne déjà monté pour une autre année, repris tel quel (les faits et leurs cases ne se
    rediscutent pas chaque année) ; `precedent` : les jugements de l'année d'avant, montrés à ceux qui jugent. `avant` : nos
    estimations des années précédentes, dont la dernière porte une année que rien de publié ne chiffre. `derniere` : ce
    qu'on avait retenu pour cette même période ; un jugement qu'aucun fait neuf ne touche est gardé tel quel, sans modèle ; les autres se rejugent à neuf. `unites` : celles du carnet (unité → dimension, facteur)."""
    from . import atelier
    e = await atelier.estimer(_dans(appel, question.monnaie), question, faits, {u.replace("$", "¤"): x for u, x in unites.items()}, bornes=bornes, choix=choix, precedent=precedent, avant=avant, derniere=derniere)
    return dire(e, question.monnaie)


def calculer_type(nom: str, termes: Mapping[str, tuple[float, float, float]]) -> tuple[float, float, float, dict[str, float]]:
    """Un calcul type posé par le code, sans modèle : (bas, central, haut, poids de chaque terme dans l'incertitude)."""
    from . import gabarits
    b, c, h, poids, _ = gabarits.calculer(nom, dict(termes), {})
    return b, c, h, dict(poids)


def recalculer(calcul: Mapping[str, Any], jugements: Mapping[str, tuple[float, float, float]]) -> dict[str, Any]:
    """Un calcul rangé (nom, bas, central, haut, termes) dont un gérant change des jugements : le même, recalculé, ou `FormuleRefusee`."""
    from . import recalcul
    return recalcul.recalculer(calcul, jugements)


def cumul(calcul: Mapping[str, Any]) -> tuple[float, float, float] | None:
    """Ce que cette année d'un calcul rangé laisse à la suivante (le budget des clients, le nombre d'abonnés, depuis le chiffre publié) ; None : rien. À poser sous `DEJA`."""
    from . import recalcul
    return recalcul.cumul(calcul)


def concilier(trios: Sequence[tuple[float, float, float]]) -> tuple[float, float, float]:
    """Plusieurs chemins, un chiffre (le même calcul que celui d'`estimer`)."""
    from . import coeur
    return coeur.concilier(list(trios))


async def touches(appel: Appel, question: str, elements: Mapping[str, str], neufs: Mapping[str, str],
                  monnaie: str = "$") -> dict[str, list[str]]:
    """Quels éléments d'une estimation des faits neufs obligent à rouvrir (élément → faits) : le modèle dit ce qui est touché, jamais de combien."""
    from . import gabarits
    return await gabarits.touches(_dans(appel, monnaie), question, elements, neufs)
