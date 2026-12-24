"""Le chat de la relecture de la carte (M6, lot 5b-1 ; spécification : `roadmap/V3/M6-carte-sources-profit.md`
« Spécification du lot 5b »).

*Ce que ferait un vrai fonds* : en séance, le gérant demande à l'analyste « pourquoi cette ligne ? » ; l'analyste
répond la pièce sous les yeux, jamais de mémoire. Il peut proposer de déplacer une ligne : c'est le gérant qui
décide, et le procès-verbal garde la décision, pas la conversation.

- Le modèle (Flash, comme toute lecture V3) reçoit le tableau des lignes TEL QUE VOUS LE VOYEZ (vos corrections en
  cours rejouées), l'inventaire, et les pièces de la carte numérotées P1, P2… ; celles de la ligne interrogée avec
  les lignes du document autour (M3).
- Le code vérifie la réponse (#68 : la structure, jamais le sens) : chaque citation désigne une pièce montrée et
  son extrait s'y retrouve mot pour mot (#126, #141) ; une réponse fautive est renvoyée UNE fois avec ses refus
  (#101), puis rendue avec chaque citation marquée retrouvée ou non.
- Les corrections proposées sont du vocabulaire de 5a, désignées par identifiant ; le code les rejoue sur vos
  corrections en cours : seule une correction qui s'APPLIQUE et CHANGE quelque chose est montrée ; les autres sont
  écartées avec leur motif (jamais renvoyées : une proposition de moins n'est pas une faute de réponse).
- « Il manque X » (lot 5b-2) : le modèle peut nommer CE QUI MANQUE (`manque`, un nom court) quand aucune pièce
  montrée n'en parle ; le code ne propose la recherche ciblée que si c'est un sujet pour la collecte, que la carte
  ne le range nulle part et qu'aucune pièce montrée ne le nomme (sinon écartée, motif nommé, sans renvoi). Vous la
  lancez d'un clic (`rangement.demander_une_recherche`, qui interroge aussi tous les documents du dossier).
- Rien n'est écrit ici, et la conversation n'est gardée nulle part (arbitrage du 2026-12-19) : seule la dépense de
  chaque question est rangée, par `rangement.demander_au_chat`, pour tenir le plafond.

Aucun réseau ici : le modèle est reçu (`Modele`), jamais construit.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.connaissance import contrat as K

from . import contrat as C
from . import serialisation as S


def _nom_de(carte: C.Carte, rangs: Sequence[C.Rangee], cle: tuple[str, str]) -> str:
    for r in rangs:
        if r.cle == cle:
            return r.nom
    for e in carte.elements:
        if e.cle() == cle:
            return e.nom + (f" × {e.marche}" if e.marche else "")
    return " / ".join(x for x in cle if x)


def identifiants(carte: C.Carte, rangs: Sequence[C.Rangee]) -> dict[str, tuple[str, str]]:
    """L1, L2… : les lignes du tableau tel que vous le voyez (vos corrections en cours comprises), puis les autres
    éléments de l'inventaire."""
    cles = list(dict.fromkeys([r.cle for r in rangs] + [e.cle() for e in carte.elements]))
    return {f"L{i}": k for i, k in enumerate(cles, start=1)}


def _pieces_de_la_ligne(carte: C.Carte, cle: tuple[str, str] | None) -> list[C.Piece]:
    if cle is None:
        return []
    out: list[C.Piece] = []
    for m in carte.metiers:
        if m.cle() == cle and m.piece is not None:
            out.append(m.piece)
        for k, s in zip(m.cles_sous_marches(), m.sous_marches):
            if k == cle and s.piece is not None:
                out.append(s.piece)
    for e in carte.elements:
        if e.cle() == cle:
            out.extend(e.pieces)
    return out


def _toutes_les_pieces(carte: C.Carte) -> list[C.Piece]:
    out = [m.piece for m in carte.metiers if m.piece is not None]
    out += [s.piece for m in carte.metiers for s in m.sous_marches if s.piece is not None]
    out += [p for e in carte.elements for p in e.pieces]
    out += [d.piece for d in carte.debats if d.piece is not None]
    out += [a.piece for a in carte.axes if a.piece is not None]
    return out


def _ident(p: C.Piece) -> str:
    return str(p.origines.get("piece") or "")


def pieces_montrees(carte: C.Carte, ligne: tuple[str, str] | None,
                    pieces_ecran: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Les pièces montrées au modèle, P1, P2… : celles de la ligne interrogée d'abord, avec les lignes du document
    autour (`pieces_ecran` : la vue de l'écran, M3) ; puis les autres pièces de la carte, leur phrase seule.
    Chacune : `id`, `piece` (la pièce citée), `texte` (ce qui est montré, et donc ce qu'un extrait peut citer)."""
    focus = _pieces_de_la_ligne(carte, ligne)
    vues: set[tuple[str, str]] = set()
    out: list[dict[str, Any]] = []
    for p, avec_contexte in [(x, True) for x in focus] + [(x, False) for x in _toutes_les_pieces(carte)]:
        k = (_ident(p), p.libelle)
        if k in vues:
            continue
        vues.add(k)
        texte = p.libelle
        if avec_contexte:
            contexte = (pieces_ecran.get(_ident(p)) or {}).get("contexte") or []
            lignes = [str(x.get("texte") or "") for x in contexte if isinstance(x, Mapping)]
            if lignes:
                texte = "\n".join(lignes)
                if K.normaliser(p.libelle) not in K.normaliser(texte):
                    texte = p.libelle + "\n" + texte
        out.append({"id": f"P{len(out) + 1}", "piece": p, "texte": texte, "ligne_interrogee": avec_contexte})
    return out


def _decrire(carte: C.Carte, rangs: Sequence[C.Rangee], g: C.Geste) -> str:
    n = lambda k: f"« {_nom_de(carte, rangs, k)} »"  # noqa: E731
    if g.genre == C.FONDRE:
        return f"fondre {n(g.ligne)} dans {n(g.vers)}"
    if g.genre == C.SCINDER:
        return f"scinder {n(g.ligne)} en " + ", ".join(f"« {x} »" for x in g.noms)
    if g.genre == C.CREER:
        return f"faire de {n(g.ligne)} une ligne sous {n(g.vers)}"
    if g.genre == C.DEPLACER:
        return f"déplacer {n(g.ligne)} " + (f"sous {n(g.vers)}" if g.vers not in (None, ("", "")) else "au premier niveau")
    if g.genre == C.RENOMMER:
        return f"renommer {n(g.ligne)} en « {g.noms[0] if g.noms else ''} »"
    if g.genre == C.SUIVRE:
        return f"suivre « {g.noms[0] if g.noms else ''} » pour {n(g.ligne)}"
    if g.genre == C.DECOUPER:
        return (f"refaire les sous-lignes de {n(g.ligne)} : " + ", ".join(f"« {x} »" for x in g.noms)) if g.noms else f"tenir {n(g.ligne)} en bloc"
    if g.genre == C.RETIRER:
        return f"retirer {n(g.ligne)} du tableau"
    return f"rattacher {n(g.ligne)} au métier {n(g.vers)}"


def message(carte: C.Carte, rangs: Sequence[C.Rangee], en_cours: Sequence[C.Geste], ligne: tuple[str, str] | None,
            question: str, pieces: Sequence[Mapping[str, Any]]) -> str:
    ids = identifiants(carte, rangs)
    lid_de = {k: lid for lid, k in ids.items()}
    tableau = "\n".join(f"[{lid_de[r.cle]}] {'  ' * r.niveau}{r.nom}" + (" (métier)" if r.niveau == 0 else "")
                        for r in rangs) or "(aucune ligne)"
    dans = {r.cle for r in rangs}
    inventaire = "\n".join(
        f"[{lid_de[e.cle()]}] {e.nom}" + (f" × {e.marche}" if e.marche else "")
        + f" — métier : {e.metier or 'aucun'} — statut : {e.statut} — décision : {e.traitement or 'non classé'}"
        for e in carte.elements if e.cle() not in dans) or "(aucun)"
    corrections = "\n".join(f"- {_decrire(carte, carte.arbre(), g)}" for g in en_cours) or "(aucune)"
    blocs = "\n\n".join(
        f"[{p['id']}] ({p['piece'].origines.get('publie_le') or 'date inconnue'}, "
        f"{p['piece'].origines.get('genre') or 'genre inconnu'})"
        + (" — pièce de la ligne interrogée" if p["ligne_interrogee"] else "") + f"\n{p['texte']}"
        for p in pieces) or "(aucune pièce)"
    sujet = f"Ligne interrogée : [{lid_de[ligne]}] {_nom_de(carte, rangs, ligne)}\n" if ligne in lid_de else ""
    return (f"Tableau des lignes du modèle de prévision (tel que le gérant le voit) :\n{tableau}\n\n"
            f"Corrections déjà faites par le gérant pendant cette relecture :\n{corrections}\n\n"
            f"Autres éléments de l'inventaire (pas des lignes) :\n{inventaire}\n\n"
            f"Pièces du dossier :\n{blocs}\n\n{sujet}Question du gérant : {question}")


def _manque(carte: C.Carte, objet: Mapping[str, Any], pieces: Sequence[Mapping[str, Any]]
            ) -> tuple[dict | None, str]:
    """Lot 5b-2 : la recherche ciblée proposée (`{"sujet"}`), ou le motif qui l'écarte ("" : rien de proposé)."""
    from . import dossier, rangement
    brut = objet.get("manque")
    if brut in (None, "", []):
        return None, ""
    x = " ".join(str(brut).split()) if isinstance(brut, str) else ""
    if not dossier._sujet_valable(x):
        return None, f"« {brut} » n'est pas un sujet de recherche (un nom court)"
    ou = rangement.ou_est(carte, x)
    if ou["ou"] != "nulle_part":
        return None, f"la carte range déjà « {x} » (« {ou['nom']} »)"
    nommee = next((p["id"] for p in pieces if K.normaliser(x) in K.normaliser(p["texte"])), None)
    if nommee:
        return None, f"la pièce {nommee} nomme déjà « {x} » : ce n'est pas un document qui manque"
    return {"sujet": x}, ""


def _lire(carte: C.Carte, rangs: Sequence[C.Rangee], en_cours: Sequence[C.Geste], objet: Any,
          pieces: Sequence[Mapping[str, Any]], ref: Mapping[str, Any]) -> tuple[str, list[dict], list[dict],
                                                                             list[dict], list[str]]:
    """La réponse lue par le code : (texte, citations, propositions montrées, propositions écartées, refus). Un refus
    fait renvoyer la réponse une fois ; une proposition écartée, non."""
    refus: list[str] = []
    if not isinstance(objet, Mapping):
        return "", [], [], [], ["la réponse n'est pas un objet"]
    texte = str(objet.get("reponse") or "").strip()
    if not texte:
        refus.append("« reponse » vide : répondez à la question du gérant")
    par_id = {p["id"]: p for p in pieces}
    mots_min = int(ref["extrait_mots_min"])
    citations: list[dict] = []
    brutes = objet.get("citations")
    if brutes is None:
        brutes = []
    if not isinstance(brutes, list):
        refus.append("« citations » n'est pas une liste")
        brutes = []
    for i, c in enumerate(brutes, start=1):
        pid = str(c.get("piece") or "") if isinstance(c, Mapping) else ""
        extrait = str(c.get("extrait") or "").strip() if isinstance(c, Mapping) else ""
        p = par_id.get(pid)
        if p is None:
            refus.append(f"citation {i} : pièce inconnue {pid!r} (seules P1…P{len(pieces)} existent)")
            continue
        if len(extrait.split()) < mots_min:
            refus.append(f"citation {i} ({pid}) : extrait de moins de {mots_min} mots")
            retrouvee = False
        else:
            retrouvee = K.normaliser(extrait) in K.normaliser(p["texte"])
            if not retrouvee:
                refus.append(f"citation {i} ({pid}) : l'extrait ne se trouve pas mot pour mot dans la pièce : "
                             f"recopiez-le exactement")
        citations.append({"piece": pid, "extrait": extrait, "retrouvee": retrouvee,
                          "citee": S.vers_dict(p["piece"])})
    ids = identifiants(carte, rangs)
    montrees: list[dict] = []
    ecartees: list[dict] = []
    brutes = objet.get("corrections") or []
    for i, g in enumerate(brutes if isinstance(brutes, list) else [], start=1):
        try:
            if not isinstance(g, Mapping):
                raise C.GesteImpossible("pas un objet")
            genre = str(g.get("geste") or "")
            if genre not in C.GESTES_DU_CHAT:
                raise C.GesteImpossible(f"geste inconnu {genre!r}")
            if str(g.get("ligne")) not in ids:
                raise C.GesteImpossible(f"ligne inconnue {g.get('ligne')!r}")
            vers = g.get("vers")
            if vers not in (None, "") and str(vers) not in ids:
                raise C.GesteImpossible(f"ligne d'arrivée inconnue {vers!r}")
            noms = g.get("noms") or []
            geste = C.Geste(genre=genre, ligne=ids[str(g["ligne"])],
                            vers=ids[str(vers)] if vers not in (None, "") else None,
                            noms=tuple(str(v).strip() for v in (noms if isinstance(noms, list) else [noms])))
            apres, sorts = carte.rejouer(tuple(en_cours) + (geste,))
            if sorts[-1].sort != C.APPLIQUE:
                raise C.GesteImpossible(sorts[-1].motif or sorts[-1].sort)
            montrees.append({"geste": {"genre": geste.genre, "ligne": list(geste.ligne),
                                       "vers": None if geste.vers is None else list(geste.vers),
                                       "noms": list(geste.noms)},
                             "description": _decrire(carte, rangs, geste),
                             "motif": str(g.get("motif") or "").strip(),
                             "avant": [S.vers_dict(x) for x in rangs], "apres": [S.vers_dict(x) for x in apres]})
        except C.GesteImpossible as exc:
            ecartees.append({"rang": i, "motif": str(exc)})
    return texte, citations, montrees, ecartees, refus


def _plus(a: Depense, b: Depense) -> Depense:
    return Depense(modeles_usd=a.modeles_usd + b.modeles_usd, web_usd=a.web_usd + b.web_usd)


def consigne(ref: Mapping[str, Any]) -> str:
    rc = ref["chat"]
    return str(rc["consigne"]).replace("{extrait_mots_min}", str(int(rc["extrait_mots_min"])))


async def repondre(carte: C.Carte, *, en_cours: Sequence[C.Geste], ligne: tuple[str, str] | None, question: str,
                   pieces_ecran: Mapping[str, Any], modele: C.Modele, ref: Mapping[str, Any]) -> dict[str, Any]:
    """Une question du gérant : un appel, renvoyé une fois si la réponse est fautive. Rend la réponse lue par le
    code, sa dépense (`Depense`, sous la clé `depense`) et le statut (`lue` / `en_echec`)."""
    rc = ref["chat"]
    rangs, _ = carte.rejouer(tuple(en_cours))
    pieces = pieces_montrees(carte, ligne, pieces_ecran)
    msg = message(carte, rangs, en_cours, ligne, question, pieces)
    depense = Depense()
    rendu: dict[str, Any] = {"reponse": "", "citations": [], "propositions": [], "ecartees": [], "refus": [],
                             "renvoyee": False, "recherche": None, "recherche_ecartee": ""}
    for tour in (1, 2):
        try:
            objet, d = await modele.completer(modele=str(rc["modele"]), consigne=consigne(ref), message=msg,
                                              temperature=float(rc["temperature"]),
                                              max_jetons=int(rc["max_jetons"]))
        except Exception as exc:  # noqa: BLE001 — un échec du modèle est nommé, sa dépense comptée
            d = getattr(exc, "depense", None)
            if isinstance(d, Depense):
                depense = _plus(d, depense)
            return {**rendu, "statut": C.EN_ECHEC, "raison": f"le modèle n'a pas répondu : {exc}", "depense": depense}
        depense = _plus(depense, d)
        texte, citations, montrees, ecartees, refus = _lire(carte, rangs, en_cours, objet, pieces, rc)
        recherche, recherche_ecartee = (_manque(carte, objet, pieces) if isinstance(objet, Mapping)
                                        else (None, ""))
        rendu = {"reponse": texte, "citations": citations, "propositions": montrees, "ecartees": ecartees,
                 "refus": refus, "renvoyee": tour == 2, "recherche": recherche,
                 "recherche_ecartee": recherche_ecartee}
        if not refus:
            break
        msg = (msg + "\n\nVotre réponse précédente a été refusée par le contrôle :\n"
               + "\n".join(f"- {r}" for r in refus) + "\nRépondez de nouveau, en entier.")
    return {**rendu, "statut": C.LUE, "raison": "", "depense": depense}
