"""Les briques du relevé de la carte (M6) — ce qui montre les documents au modèle, cite une phrase par M3 et lit les
énumérations de la société. Depuis le lot 4b (contrat 2.0.0), le relevé lui-même est le parcours (`parcours.py`) ;
le relevé d'une seule lecture et son classement (lots 1 et 2) sont retirés. Historique du fichier — repris de l'inventaire d'octobre (`modele_entreprise/inventaire.py`, B4g
maillon 1) derrière le contrat : même unité (élément × marché), mêmes vérifications littérales ; l'entrée change —
les documents de M3 (recherche en contexte, citation par la ligne) au lieu des anciennes notes.

*Ce que ferait un vrai fonds* : l'analyste relève la liste des métiers et des produits dans le rapport et les
communiqués, phrase à l'appui ; le directeur de la recherche la compare aux listes que la société publie.

1. passages : la recherche en contexte de M3 (gratuite) sur les expressions du référentiel et les libellés des
   segments publiés ;
2. deux lectures DISTINCTES par le modèle — les énumérations que la société écrit (les listes), puis les
   éléments × marchés (la carte) — pour que l'exhaustivité ne se vérifie pas contre la même réponse ;
3. le code vérifie chaque proposition (passage montré, phrase dans le passage, nom et marché dans la phrase ou
   le passage, statut et origine dans les listes fermées, segments publiés au plus un par axe), la fait citer par
   M3, fusionne les doublons ; une proposition fautive est refusée et nommée, les autres gardées (#128) ;
4. le contrôle d'exhaustivité (coeur.couvrir) ;
5. (lot 2) le classement et les débats : troisième lecture, distincte (`classement.py`).
"""
from __future__ import annotations

import copy
from typing import Any, Mapping

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.connaissance import contrat as K

from . import coeur
from . import contrat as C


def _ref(ref: Mapping[str, Any] | None) -> dict[str, Any]:
    r = copy.deepcopy(dict(ref)) if ref is not None else coeur.referentiel()
    coeur.valider(r)
    return r


def _somme(a: Depense, b: Depense) -> Depense:
    return Depense(modeles_usd=a.modeles_usd + b.modeles_usd, web_usd=a.web_usd + b.web_usd)


def _dans(aiguille: str, botte: str) -> bool:
    return bool(aiguille.strip()) and K.normaliser(aiguille) in K.normaliser(botte)


async def _citer(depot: Any, *, emetteur: str, p: Mapping[str, Any], phrase: str, auteur: str, le: str) -> C.Piece:
    piece = await K.citer(depot, emetteur=emetteur, empreinte=p["empreinte"], extrait=phrase, auteur=auteur, le=le)
    return C.Piece(libelle=piece.extrait, origines={
        "piece": piece.identifiant, "document": piece.empreinte, "lecteur": piece.lecteur,
        "lignes": f"{piece.ligne_debut}-{piece.ligne_fin}", "genre": piece.genre, "adresse": piece.adresse,
        "publie_le": piece.publie_le})


# ── Les listes que la société écrit ──────────────────────────────────────────────────────────────────

async def _listes(depot: Any, *, emetteur: str, objet: Any, par_id: Mapping[str, Mapping[str, Any]],
                  lecture: Mapping[str, Any], le: str, refus: list[str]) -> list[C.EntreeDeListe]:
    out: list[C.EntreeDeListe] = []
    liste = objet.get("listes") if isinstance(objet, Mapping) else None
    if not isinstance(liste, list):
        refus.append("listes : la réponse ne porte pas de liste « listes »")
        return out
    vus: set[str] = set()
    for i, l in enumerate(liste, start=1):
        if not isinstance(l, Mapping):
            refus.append(f"liste {i} : pas un objet")
            continue
        p, phrase = par_id.get(str(l.get("passage", ""))), str(l.get("phrase") or "")
        if p is None:
            refus.append(f"liste {i} : passage inconnu {l.get('passage')!r}")
            continue
        if not _dans(phrase, p["texte"]):
            refus.append(f"liste {i} : la phrase n'est pas dans le passage {p['id']} montré")
            continue
        try:
            piece = await _citer(depot, emetteur=emetteur, p=p, phrase=phrase, auteur=str(lecture["auteur"]), le=le)
        except K.PieceRefusee as exc:
            refus.append(f"liste {i} : citation refusée par la base de connaissance — {exc}")
            continue
        for nom in l.get("noms") or ():
            nom = str(nom or "").strip()
            if not _dans(nom, phrase):
                refus.append(f"liste {i} : le nom {nom!r} n'est pas écrit dans la phrase citée")
                continue
            if coeur.forme(nom) in vus:
                continue
            vus.add(coeur.forme(nom))
            out.append(C.EntreeDeListe(source=C.LISTE_DU_DOCUMENT, nom=nom, piece=piece))
    return out


# ── Le relevé ────────────────────────────────────────────────────────────────────────────────────────

async def montres(depot: Any, *, emetteur: str, comptes: Any, fiche: Any, r: Mapping[str, Any],
                  documents_demandes: frozenset[str] | None = None) -> tuple[list[dict[str, Any]], int, list[str]]:
    """Ce que la carte montre au modèle (gratuit) : d'abord les documents qu'elle a demandés, EN ENTIER (M3) ;
    puis les passages trouvés par expressions dans les autres. Un document d'une source non admise par la fiche
    n'est montré nulle part. `documents_demandes` (lot 4) : les documents qui répondent aux demandes EN COURS de la
    carte — seuls ceux-là sont montrés en entier ; un document d'une demande abandonnée ne passe plus que par les
    expressions. None : tous les documents des genres demandés (appel hors dossier). Rend (passages renumérotés P1…, documents lus, signaux : chaque document écarté,
    omis ou coupé, nommé)."""
    lecture = r["lecture"]
    signaux: list[str] = []
    exclues: frozenset[str] = frozenset()
    if fiche is None:
        signaux.append("aucune fiche donnée : la source des documents n'a pas été vérifiée")
    else:
        non_admis = await K.documents_non_admis(depot, emetteur=emetteur, fiche=fiche)
        exclues = frozenset(e for e, _, _ in non_admis)
        signaux += [f"document non montré, source non admise : {a} ({m})" for _, a, m in non_admis]
    modes = coeur.genres_entiers(r)
    entiers, omis = await K.documents_en_entier(depot, emetteur=emetteur, genres=tuple(modes), lecture=lecture,
                                                exclues=exclues, seulement=documents_demandes,
                                                lignes_longues=tuple(g for g, m in modes.items() if m == "lignes_longues"))
    signaux += [f"document demandé non montré : {a} ({m})" for _, a, m in omis]
    signaux += [f"document montré sans ses lignes courtes : {p['adresse']}" for p in entiers if p["coupe"]]
    expressions = list(lecture["expressions"]) + [s.nom for s in coeur.segments_publies(comptes)]
    trouves, documents = await K.passages_en_contexte(
        depot, emetteur=emetteur, expressions=expressions, lecture=lecture,
        exclues=exclues | frozenset(p["empreinte"] for p in entiers) | frozenset(e for e, _, _ in omis))
    passages = [{**p, "id": f"P{i}"} for i, p in enumerate(list(entiers) + list(trouves), 1)]
    return passages, documents, signaux
