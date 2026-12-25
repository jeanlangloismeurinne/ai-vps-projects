"""Contrat du module « Séance » (M11) : LE MÉMO, VOTRE DÉCISION, ET CE QU'ON SURVEILLE ENSUITE.

*Ce que ferait un vrai fonds* : le comité lit deux pages (la conclusion d'abord), décide, et le secrétaire inscrit au procès-verbal la décision, sa raison, le prix au-delà duquel elle ne tient
plus, la date de revue et trois à cinq indicateurs chiffrés. Ensuite l'analyste rend compte à chaque publication, contre les chiffres DU JOUR DE LA DÉCISION, pas contre ceux qu'il a refaits depuis.

- **Le mémo** est la projection, par le code, de ce que M8, M9 et M10 disent déjà : un second texte écrit par un modèle ferait une deuxième version, sans source. Le seul texte neuf est votre motif.
- **La décision** fige une photo entière du mémo que vous avez lu. Accepter des chiffres et décider sont deux signatures : on n'investit pas sur un brouillon.
- **La surveillance** compare ce qui arrive à cette photo, gratuitement, chaque jour de bourse. Elle demande une revue ; elle ne vend et ne rachète jamais rien.
- **La lecture** des documents neufs (demandée le 2026-12-25) : un modèle relève des phrases que le code retrouve mot pour mot, puis cinq avis disent ce qu'elles changent à vos signes et à vos débats. Elle
  vous est signalée, elle ne rouvre rien ; `lecture.actif` la débraye, la liste des documents à lire revient alors telle quelle.
- **L'alerte** : un message par société et par soir, seulement s'il y a du neuf, chaque constat une seule fois.

Dossier : `roadmap/V3/M11-memo-decision.md`. Seule la lecture appelle un modèle et dépense, sous un plafond par société et par soir.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Protocol, Sequence

VERSION_CONTRAT = "1.1.0"   # 1.1.0 (2026-12-25) : `lire_les_documents`, `prevenir`
NOM_DU_MODULE = "seance"

INVESTIR, ATTENDRE, ECARTER, SORTIR = "investir", "attendre", "ecarter", "sortir"
DECISIONS = {INVESTIR: "Investir", ATTENDRE: "Attendre", ECARTER: "Écarter", SORTIR: "Sortir"}
SUIVIES = (INVESTIR, ATTENDRE)                      # une société écartée ou quittée ne se surveille plus
CONVICTIONS = ("faible", "moyenne", "forte")
CHIFFRE, DOCUMENT, DEHORS = "chiffre", "document", "dehors"
SORTES = {CHIFFRE: "un chiffre publié, lu par l'outil", DOCUMENT: "un événement, lu par vous dans un document de la société", DEHORS: "un signe lu par vous chez un tiers"}
LECTURES = {"niveau": "le montant", "variation_sequentielle": "la variation sur la période d'avant", "sur_un_an": "la variation sur un an"}
SOUS, AU_DESSUS = "sous", "au_dessus"
# Le niveau d'un constat : dit (rien à faire), à lire, revue demandée (seule une nouvelle décision la solde).
DIT, A_LIRE, REVUE = "dit", "a_lire", "revue_demandee"


class DecisionRefusee(ValueError):
    """Une signature impossible, avec ses raisons en clair."""


class Depot(Protocol):
    async def decider(self, emetteur: str, remplace: int, contenu: Mapping[str, Any]) -> int: ...

    async def decisions(self, emetteur: str) -> Sequence[Mapping[str, Any]]: ...

    async def constater(self, decision: int, cle: str, contenu: Mapping[str, Any]) -> bool: ...

    async def constats(self, decision: int) -> Sequence[Mapping[str, Any]]: ...

    async def emetteurs(self) -> Sequence[str]: ...


class DepotMemoire:
    def __init__(self) -> None:
        self._d: list[dict[str, Any]] = []
        self._c: list[dict[str, Any]] = []

    async def decider(self, emetteur: str, remplace: int, contenu: Mapping[str, Any]) -> int:
        if any(d["emetteur"] == emetteur and d["remplace"] == remplace for d in self._d):
            raise DecisionRefusee("une autre décision est passée entre-temps : relisez la page")
        self._d.append({"rang": len(self._d) + 1, "emetteur": emetteur, "remplace": remplace, **json.loads(json.dumps(contenu))})
        return len(self._d)

    async def decisions(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [d for d in self._d if d["emetteur"] == emetteur]

    async def constater(self, decision: int, cle: str, contenu: Mapping[str, Any]) -> bool:
        if any(c["decision"] == decision and c["cle"] == cle for c in self._c):
            return False
        self._c.append({"rang": len(self._c) + 1, "decision": decision, "cle": cle, **json.loads(json.dumps(contenu))})
        return True

    async def constats(self, decision: int) -> Sequence[Mapping[str, Any]]:
        return [c for c in self._c if c["decision"] == decision]

    async def emetteurs(self) -> Sequence[str]:
        return sorted({d["emetteur"] for d in self._d})


class DepotBase:
    """Tables `seance_decisions` et `seance_constats` (migration 086), ajout seul."""

    def __init__(self, connexion: Any) -> None:
        self._c = connexion

    async def decider(self, emetteur: str, remplace: int, contenu: Mapping[str, Any]) -> int:
        rang = await self._c.fetchval("INSERT INTO seance_decisions (emetteur, remplace, contenu) VALUES ($1, $2, $3::text::jsonb) ON CONFLICT (emetteur, remplace) DO NOTHING RETURNING rang",
                                      emetteur, remplace, json.dumps(contenu, ensure_ascii=False))
        if rang is None:
            raise DecisionRefusee("une autre décision est passée entre-temps : relisez la page")
        return rang

    async def decisions(self, emetteur: str) -> Sequence[Mapping[str, Any]]:
        return [{"rang": l["rang"], "emetteur": emetteur, "remplace": l["remplace"], **json.loads(l["contenu"])}
                for l in await self._c.fetch("SELECT rang, remplace, contenu::text AS contenu FROM seance_decisions WHERE emetteur = $1 ORDER BY rang", emetteur)]

    async def constater(self, decision: int, cle: str, contenu: Mapping[str, Any]) -> bool:
        return await self._c.fetchval("INSERT INTO seance_constats (decision, cle, contenu) VALUES ($1, $2, $3::text::jsonb) ON CONFLICT (decision, cle) DO NOTHING RETURNING rang",
                                      decision, cle, json.dumps(contenu, ensure_ascii=False)) is not None

    async def constats(self, decision: int) -> Sequence[Mapping[str, Any]]:
        return [{"rang": l["rang"], "decision": decision, "cle": l["cle"], **json.loads(l["contenu"])}
                for l in await self._c.fetch("SELECT rang, cle, contenu::text AS contenu FROM seance_constats WHERE decision = $1 ORDER BY rang", decision)]

    async def emetteurs(self) -> Sequence[str]:
        return [l["emetteur"] for l in await self._c.fetch("SELECT DISTINCT emetteur FROM seance_decisions ORDER BY emetteur")]


def depot_base(connexion: Any) -> Depot:
    return DepotBase(connexion)


@lru_cache(maxsize=1)
def _texte() -> str:
    return (Path(__file__).parent / "referentiel.json").read_text(encoding="utf-8")


def referentiel() -> dict[str, Any]:
    return json.loads(_texte())


def publies(classeur: Any) -> list[dict[str, Any]]:
    """Ce que la société a publié, tel que le classeur (M7) le range : ligne, variable, période, valeur."""
    from . import suivi
    return suivi.publies(classeur)


def memo(page: Mapping[str, Any], *, raison_sociale: str, publies_: Sequence[Mapping[str, Any]] = (), filtres: Sequence[Mapping[str, Any]] = (), arret: str = "") -> dict[str, Any]:
    """Les deux pages, depuis la page de synthèse complète (M8, M9, M10) ; `empreinte` : ce que vous signez, au chiffre et au mot près."""
    from . import memo as M
    return M.memo(page, raison_sociale=raison_sociale, publies=publies_, filtres=filtres, arret=arret)


def points_proposes(memo_: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Un point de surveillance par débat, un par cause de rupture, au plus cinq ; un chiffre reçoit un seuil : celui sous lequel notre propre bas de fourchette ne tient plus."""
    from . import suivi
    return suivi.proposer(memo_)


def examiner(memo_: Mapping[str, Any], saisie: Mapping[str, Any], en_vigueur: Mapping[str, Any] | None, *, le: str) -> dict[str, Any]:
    """Ce que donnerait cette signature, sans rien écrire : {refus, reserves, valeur_retenue, prix_max}."""
    from . import decision
    return decision.examiner(memo_, saisie, en_vigueur, le=le)


async def decider(depot: Depot, emetteur: str, memo_: Mapping[str, Any], saisie: Mapping[str, Any], *, auteur: str, le: str) -> int:
    """Votre signature : la décision, et la photo du mémo lu. `DecisionRefusee` avec toutes ses raisons si elle ne peut pas l'être."""
    from . import decision
    return await decision.decider(depot, emetteur, memo_, saisie, auteur=auteur, le=le)


async def veiller(depot: Depot, emetteur: str, etat: Mapping[str, Any], *, le: str) -> list[dict[str, Any]]:
    """Le passage du jour sur une société décidée : ce qui est arrivé, contre la photo. `etat` : {cours, publies, valeur, rangs, rayes, depots}. Rend les constats neufs."""
    from . import suivi
    return await suivi.veiller(depot, emetteur, etat, le=le)


async def lire_les_documents(depot: Depot, emetteur: str, *, ouvrir: Any, avant: Any, appel: Any, raison_sociale: str, le: str) -> list[dict[str, Any]]:
    """Les documents listés depuis la décision et pas encore lus. `ouvrir` : dépôt → (parties, panne) ; `avant` : dépôt → les lignes du rapport périodique précédent ; `appel` : (consigne, message, température) → (objet, dollars). À appeler SANS transaction ouverte :
    chaque document prend des minutes et s'inscrit à mesure. Rend les constats neufs."""
    from . import lecture
    return await lecture.lire_les_documents(depot, emetteur, ouvrir=ouvrir, avant=avant, appel=appel, raison_sociale=raison_sociale, le=le)


async def prevenir(depot: Depot, emetteur: str, poster: Any, *, raison_sociale: str, adresse: str, le: str) -> int:
    """Envoie ce qui vous revient et ne vous a pas encore été dit. `poster` : texte → vrai si c'est parti."""
    from . import alerte
    return await alerte.prevenir(depot, emetteur, poster, raison_sociale=raison_sociale, adresse=adresse, le=le)


async def repondre(depot: Depot, emetteur: str, *, point: int = 0, constat: int = 0, reponse: str, motif: str, auteur: str, le: str) -> None:
    """Votre lecture : un point « constaté » ou « pas constaté » à ce jour, ou un constat « lu »."""
    from . import suivi
    await suivi.repondre(depot, emetteur, point=point, constat=constat, reponse=reponse, motif=motif, auteur=auteur, le=le)


async def lire(depot: Depot, emetteur: str, *, le: str) -> dict[str, Any]:
    """La décision en vigueur et son suivi, les précédentes. `etat` : `aucune`, `en_vigueur`, `a_revoir`, `close` (écartée ou quittée)."""
    from . import suivi
    return await suivi.lire(depot, emetteur, le=le)


__all__: Sequence[str] = ("VERSION_CONTRAT", "NOM_DU_MODULE", "INVESTIR", "ATTENDRE", "ECARTER", "SORTIR", "DECISIONS", "SUIVIES", "CONVICTIONS", "CHIFFRE", "DOCUMENT", "DEHORS", "SORTES", "LECTURES",
                          "SOUS", "AU_DESSUS", "DIT", "A_LIRE", "REVUE", "DecisionRefusee", "Depot", "DepotMemoire", "DepotBase", "depot_base", "referentiel", "publies", "memo", "points_proposes", "examiner",
                          "decider", "veiller", "lire_les_documents", "prevenir", "repondre", "lire")
