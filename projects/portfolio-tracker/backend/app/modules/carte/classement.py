"""Le classement de la carte (M6, lot 2) — troisième lecture, distincte du relevé : le traitement de chaque ligne
dans le futur modèle (ligne propre, rattachée, hors modèle) et les débats de la thèse.

*Ce que ferait un vrai fonds* : l'analyste décide quelles lignes auront leur propre prévision de ventes et
lesquelles se prévoient avec une autre (une génération suivante avec le produit qu'elle remplace) ; il choisit
pour chaque segment un seul découpage (par produit OU par client) et note l'autre comme un débat.

Les règles (question 1 → a) sont dans la consigne du référentiel ; le code ne vérifie que la STRUCTURE :
- chaque ligne classée une fois, traitement et découpage dans les listes fermées, motif écrit ;
- une ligne rattachée l'est à UNE ligne propre existante, autre qu'elle-même (pas de chaîne) ;
- dans un segment publié, les lignes propres ont un seul découpage : sinon le classement de ces lignes est
  refusé (G6 : elles seraient comptées deux fois), nommé, jamais tranché par le code ;
- un débat nomme des lignes connues et une phrase recopiée d'un passage, citée par M3 ; au plus `debats_max`.
Une proposition fautive est refusée et nommée, les autres gardées (#128) ; une ligne non classée le reste.
"""
from __future__ import annotations

import dataclasses
from typing import Any, Mapping, Sequence

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.connaissance import contrat as K

from . import contrat as C


def ids(elements: Sequence[C.Element]) -> dict[str, C.Element]:
    """L1, L2… dans l'ordre de la carte : les identifiants montrés aux lectures qui suivent le relevé."""
    return {f"L{i}": e for i, e in enumerate(elements, start=1)}


def _ligne(lid: str, e: C.Element) -> str:
    phrase = e.pieces[0].libelle if e.pieces else ""
    return (f"[{lid}] {e.nom} — marché : {e.marche or 'non nommé'} — statut : {e.statut} — stade : "
            f"{e.stade or 'non dit'} — segments : {', '.join(e.segments) or 'aucun'}\n    phrase : « {phrase} »")


def message(elements: Sequence[C.Element], segments: Sequence[C.EntreeDeListe],
            passages: Sequence[Mapping[str, Any]]) -> str:
    lignes = "\n".join(_ligne(lid, e) for lid, e in ids(elements).items())
    segs = "\n".join(f"- {s.membre} : {s.nom} (axe {s.axe})" for s in segments) or "(aucun segment publié)"
    corps = "\n\n".join(f"[{p['id']}] ({p['genre']}, publié le {p['publie_le'] or 'date inconnue'})\n{p['texte']}"
                        for p in passages)
    return (f"Sources de revenus :\n{lignes or '(aucune)'}\n\nSegments publiés par la société :\n{segs}"
            f"\n\nPassages :\n\n{corps}")


def _appliquer(elements: Sequence[C.Element], objet: Any, refus: list[str],
               signaux: list[str]) -> list[C.Element]:
    par_id = ids(elements)
    proposes: dict[str, Mapping[str, Any]] = {}
    liste = objet.get("classement") if isinstance(objet, Mapping) else None
    if not isinstance(liste, list):
        refus.append("classement : la réponse ne porte pas de liste « classement »")
        liste = []
    for i, c in enumerate(liste, start=1):
        if not isinstance(c, Mapping):
            refus.append(f"classement {i} : pas un objet")
            continue
        lid = str(c.get("ligne") or "")
        if lid not in par_id:
            refus.append(f"classement {i} : ligne inconnue {c.get('ligne')!r}")
            continue
        if lid in proposes:
            refus.append(f"classement {i} : {lid} classée deux fois — la première réponse est gardée")
            continue
        proposes[lid] = c
    # 1. chaque proposition seule : listes fermées, motif
    retenus: dict[str, dict[str, Any]] = {}
    for lid, c in proposes.items():
        nom = par_id[lid].nom
        t, motif = str(c.get("traitement") or ""), str(c.get("motif") or "").strip()
        decoupe = str(c.get("decoupe") or "")
        if t not in C.TRAITEMENTS:
            refus.append(f"{lid} ({nom}) : traitement hors de la liste {t!r}")
            continue
        if not motif:
            refus.append(f"{lid} ({nom}) : traitement sans motif")
            continue
        if t == C.LIGNE_PROPRE and decoupe not in C.DECOUPES:
            refus.append(f"{lid} ({nom}) : ligne propre sans découpage (produit ou client) {decoupe!r}")
            continue
        retenus[lid] = {"traitement": t, "motif": motif, "decoupe": decoupe if t == C.LIGNE_PROPRE else "",
                        "vers": str(c.get("rattachee_a") or "")}
    # 2. un seul découpage par segment publié parmi les lignes propres (G6)
    par_segment: dict[str, dict[str, list[str]]] = {}
    for lid, v in retenus.items():
        if v["traitement"] == C.LIGNE_PROPRE:
            for seg in par_id[lid].segments:
                par_segment.setdefault(seg, {}).setdefault(v["decoupe"], []).append(lid)
    for seg, decoupes in par_segment.items():
        if len(decoupes) > 1:
            fautives = sorted({lid for lids in decoupes.values() for lid in lids}, key=lambda x: int(x[1:]))
            refus.append(f"segment {seg!r} découpé deux fois ({' et '.join(sorted(decoupes))}) — classement refusé "
                         f"pour {', '.join(fautives)} : elles seraient comptées deux fois")
            for lid in fautives:
                retenus.pop(lid, None)
    # 3. un rattachement unique, vers une ligne propre retenue, autre qu'elle-même
    for lid, v in list(retenus.items()):
        if v["traitement"] != C.RATTACHEE:
            continue
        nom, vers = par_id[lid].nom, v["vers"]
        cible = retenus.get(vers)
        if vers == lid:
            refus.append(f"{lid} ({nom}) : rattachée à elle-même")
        elif vers not in par_id:
            refus.append(f"{lid} ({nom}) : rattachée à une ligne inconnue {vers!r}")
        elif cible is None or cible["traitement"] != C.LIGNE_PROPRE:
            refus.append(f"{lid} ({nom}) : rattachée à {vers}, qui n'est pas une ligne propre retenue")
        else:
            continue
        retenus.pop(lid)
    out = []
    for lid, e in par_id.items():
        v = retenus.get(lid)
        if v is None:
            signaux.append(f"« {e.nom} »" + (f" × « {e.marche} »" if e.marche else "") + " : non classée")
            out.append(e)
            continue
        out.append(dataclasses.replace(
            e, traitement=v["traitement"], motif=v["motif"], decoupe=v["decoupe"],
            rattachee_a=par_id[v["vers"]].cle() if v["traitement"] == C.RATTACHEE else None))
    return out


async def _debats(depot: Any, *, emetteur: str, objet: Any, elements: Sequence[C.Element],
                  par_passage: Mapping[str, Mapping[str, Any]], citer: Any, maximum: int,
                  refus: list[str]) -> tuple[C.Debat, ...]:
    liste = objet.get("debats") if isinstance(objet, Mapping) else None
    if liste is None:
        return ()
    if not isinstance(liste, list):
        refus.append("débats : « debats » n'est pas une liste")
        return ()
    par_id = ids(elements)
    out: list[C.Debat] = []
    for i, d in enumerate(liste, start=1):
        if not isinstance(d, Mapping):
            refus.append(f"débat {i} : pas un objet")
            continue
        if len(out) >= maximum:
            refus.append(f"débat {i} : au-delà des {maximum} débats permis")
            continue
        question = str(d.get("question") or "").strip()
        lids = [str(x) for x in (d.get("lignes") or ())]
        p, phrase = par_passage.get(str(d.get("passage", ""))), str(d.get("phrase") or "")
        if not question:
            refus.append(f"débat {i} : sans question")
            continue
        inconnues = [x for x in lids if x not in par_id]
        if not lids or inconnues:
            refus.append(f"débat {i} : lignes absentes ou inconnues {inconnues or lids!r}")
            continue
        if p is None or not (phrase.strip() and K.normaliser(phrase) in K.normaliser(p["texte"])):
            refus.append(f"débat {i} : la phrase n'est pas dans un passage montré")
            continue
        try:
            piece = await citer(p, phrase)
        except K.PieceRefusee as exc:
            refus.append(f"débat {i} : citation refusée par la base de connaissance — {exc}")
            continue
        out.append(C.Debat(question=question, lignes=tuple(dict.fromkeys(par_id[x].cle() for x in lids)),
                           piece=piece))
    return tuple(out)


async def classer(depot: Any, *, emetteur: str, elements: Sequence[C.Element], segments: Sequence[C.EntreeDeListe],
                  passages: Sequence[Mapping[str, Any]], modele: C.Modele, ref: Mapping[str, Any], citer: Any,
                  refus: list[str], signaux: list[str]) -> tuple[list[C.Element], tuple[C.Debat, ...], Depense]:
    """Classe les lignes et propose les débats. Lève l'exception du modèle (l'appelant la nomme et compte sa
    dépense). Sans ligne : aucun appel."""
    if not elements:
        return list(elements), (), Depense()
    cl = ref["classement"]
    consigne = str(cl["consigne"]).replace("{debats_max}", str(int(cl["debats_max"])))
    objet, depense = await modele.completer(
        modele=str(cl["modele"]), consigne=consigne, message=message(elements, segments, passages),
        temperature=float(cl["temperature"]), max_jetons=int(cl["max_jetons"]))
    classes = _appliquer(elements, objet, refus, signaux)
    debats = await _debats(depot, emetteur=emetteur, objet=objet, elements=classes,
                           par_passage={p["id"]: p for p in passages}, citer=citer,
                           maximum=int(cl["debats_max"]), refus=refus)
    return classes, debats, depense
