"""Le relevé de la carte (M6, lot 1) — repris de l'inventaire d'octobre (`modele_entreprise/inventaire.py`, B4g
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
from typing import Any, Mapping, Sequence

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.connaissance import contrat as K

from . import classement, coeur
from . import contrat as C


def _ref(ref: Mapping[str, Any] | None) -> dict[str, Any]:
    r = copy.deepcopy(dict(ref)) if ref is not None else coeur.referentiel()
    coeur.valider(r)
    return r


def _somme(a: Depense, b: Depense) -> Depense:
    return Depense(modeles_usd=a.modeles_usd + b.modeles_usd, web_usd=a.web_usd + b.web_usd)


def _dans(aiguille: str, botte: str) -> bool:
    return bool(aiguille.strip()) and K.normaliser(aiguille) in K.normaliser(botte)


def message(passages: Sequence[Mapping[str, Any]], segments: Sequence[C.EntreeDeListe]) -> str:
    segs = "\n".join(f"- {s.membre} : {s.nom} (axe {s.axe})" for s in segments) or "(aucun segment publié)"
    corps = "\n\n".join(f"[{p['id']}] ({p['genre']}, publié le {p['publie_le'] or 'date inconnue'}"
                        + (", document entier" if "coupe" in p and not p["coupe"] else
                           ", document sans ses lignes courtes" if p.get("coupe") else "") + f")\n{p['texte']}"
                        for p in passages)
    return f"Segments publiés par la société :\n{segs}\n\nPassages :\n\n{corps}"


async def _citer(depot: Any, *, emetteur: str, p: Mapping[str, Any], phrase: str, auteur: str, le: str) -> C.Piece:
    piece = await K.citer(depot, emetteur=emetteur, empreinte=p["empreinte"], extrait=phrase, auteur=auteur, le=le)
    return C.Piece(libelle=piece.extrait, origines={
        "piece": piece.identifiant, "document": piece.empreinte, "lecteur": piece.lecteur,
        "lignes": f"{piece.ligne_debut}-{piece.ligne_fin}", "genre": piece.genre, "adresse": piece.adresse,
        "publie_le": piece.publie_le})


def _jalon(v: Any) -> C.Jalon | None:
    if not isinstance(v, Mapping) or not str(v.get("libelle") or "").strip():
        return None
    return C.Jalon(libelle=str(v["libelle"]).strip(), date=str(v.get("date") or "").strip())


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


# ── Les éléments × marchés ───────────────────────────────────────────────────────────────────────────

async def _elements(depot: Any, *, emetteur: str, objet: Any, par_id: Mapping[str, Mapping[str, Any]],
                    segments: Sequence[C.EntreeDeListe], lecture: Mapping[str, Any], le: str, refus: list[str],
                    signaux: list[str], groupes: Mapping[str, str] | None = None
                    ) -> tuple[list[C.Element], C.NonNommes | None]:
    liste = objet.get("elements") if isinstance(objet, Mapping) else None
    if not isinstance(liste, list):
        refus.append("éléments : la réponse ne porte pas de liste « elements »")
        return [], None
    fusion: dict[tuple[str, str], C.Element] = {}
    for i, e in enumerate(liste, start=1):
        if not isinstance(e, Mapping):
            refus.append(f"élément {i} : pas un objet")
            continue
        p = par_id.get(str(e.get("passage", "")))
        phrase, nom = str(e.get("phrase") or ""), str(e.get("nom") or "").strip()
        marche = str(e.get("marche") or "").strip()
        statut, origine = str(e.get("statut") or ""), str(e.get("origine") or "non_dit")
        if p is None:
            refus.append(f"élément {i} : passage inconnu {e.get('passage')!r}")
            continue
        if not _dans(phrase, p["texte"]):  # la phrase de l'élément
            refus.append(f"élément {i} ({nom}) : la phrase n'est pas dans le passage {p['id']} montré")
            continue
        if not _dans(nom, p["texte"]):
            refus.append(f"élément {i} : le nom {nom!r} n'est pas écrit dans le passage {p['id']}")
            continue
        if statut not in C.STATUTS:
            refus.append(f"élément {i} ({nom}) : statut hors de la liste {statut!r}")
            continue
        if origine not in C.ORIGINES:
            refus.append(f"élément {i} ({nom}) : origine hors de la liste {origine!r}")
            continue
        if marche and not _dans(marche, p["texte"]):
            signaux.append(f"« {nom} » : marché « {marche} » non recopié du passage {p['id']} — retiré")
            marche = ""
        rattaches: list[str] = []
        axes: set[str] = set()
        double = ""
        for s in e.get("segments") or ():
            seg = coeur.membre_de(str(s or ""), segments)
            if seg is None:
                signaux.append(f"« {nom} » : segment {s!r} non publié par la société — retiré")
            elif seg.axe in axes:
                double = seg.axe
            else:
                axes.add(seg.axe)
                rattaches.append(seg.membre)
        if double:
            refus.append(f"élément {i} ({nom}) : deux segments du même axe {double!r} — il serait compté deux fois")
            continue
        try:
            piece = await _citer(depot, emetteur=emetteur, p=p, phrase=phrase, auteur=str(lecture["auteur"]), le=le)
        except K.PieceRefusee as exc:
            refus.append(f"élément {i} ({nom}) : citation refusée par la base de connaissance — {exc}")
            continue
        nouveau = C.Element(nom=nom, marche=marche, statut=statut, origine=origine, segments=tuple(rattaches),
                            stade=str(e.get("stade") or "").strip(), dernier_jalon=_jalon(e.get("dernier_jalon")),
                            prochain_jalon=_jalon(e.get("prochain_jalon")), pieces=(piece,))
        cle = (coeur.canon(nom, groupes), coeur.forme(marche))   # un même élément sous ses différents noms
        deja = fusion.get(cle)
        if deja is None:
            fusion[cle] = nouveau
            continue
        # le même élément × marché relevé deux fois : une seule ligne, ses pièces réunies
        pieces = deja.pieces + tuple(x for x in nouveau.pieces if x.origines["piece"] not in
                                     {y.origines["piece"] for y in deja.pieces})
        fusion[cle] = C.Element(nom=deja.nom, marche=deja.marche, statut=deja.statut, origine=deja.origine,
                                segments=deja.segments or nouveau.segments, stade=deja.stade or nouveau.stade,
                                dernier_jalon=deja.dernier_jalon or nouveau.dernier_jalon,
                                prochain_jalon=deja.prochain_jalon or nouveau.prochain_jalon, pieces=pieces)
    elements = _fondre_sans_marche(list(fusion.values()), groupes, signaux)
    for el in elements:
        if segments and not el.segments:
            signaux.append(f"« {el.nom} » : rattaché à aucun segment publié")
    non_nommes = None
    nn = objet.get("non_nommes")
    if isinstance(nn, Mapping):
        p, phrase = par_id.get(str(nn.get("passage", ""))), str(nn.get("phrase") or "")
        try:
            nombre = int(nn.get("nombre") or 0)
        except (TypeError, ValueError):
            nombre = 0
        if p is None or nombre < 1 or not _dans(phrase, p["texte"]):
            refus.append("non nommés : passage inconnu, nombre absent ou phrase hors du passage")
        else:
            try:
                non_nommes = C.NonNommes(nombre=nombre, piece=await _citer(
                    depot, emetteur=emetteur, p=p, phrase=phrase, auteur=str(lecture["auteur"]), le=le))
            except K.PieceRefusee as exc:
                refus.append(f"non nommés : citation refusée par la base de connaissance — {exc}")
    return elements, non_nommes


def _fondre_sans_marche(elements: list[C.Element], groupes: Mapping[str, str] | None,
                        signaux: list[str]) -> list[C.Element]:
    """Un élément relevé sans marché ET avec un ou plusieurs marchés (sous l'un de ses noms) ferait compter deux
    fois la même source : la ligne sans marché est fondue dans la première ligne à marché, ses pièces réunies, et
    la carte le signale."""
    avec: dict[str, int] = {}
    for i, el in enumerate(elements):
        if el.marche:
            avec.setdefault(coeur.canon(el.nom, groupes), i)
    garde = list(elements)
    retires = set()
    for i, el in enumerate(elements):
        j = avec.get(coeur.canon(el.nom, groupes))
        if el.marche or j is None:
            continue
        cible = garde[j]
        vues = {y.origines["piece"] for y in cible.pieces}
        garde[j] = C.Element(**{**{f: getattr(cible, f) for f in cible.__dataclass_fields__},
                                "pieces": cible.pieces + tuple(x for x in el.pieces if x.origines["piece"] not in vues)})
        retires.add(i)
        signaux.append(f"« {el.nom} » sans marché : fondu dans « {cible.nom} » × « {cible.marche} » "
                       "(le même élément, relevé aussi avec son marché)")
    return [el for i, el in enumerate(garde) if i not in retires]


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


async def relever(depot: Any, *, emetteur: str, comptes: Any, modele: C.Modele, le: str,
                  ref: Mapping[str, Any] | None = None, fiche: Any = None,
                  documents_demandes: frozenset[str] | None = None) -> C.Carte:
    r = _ref(ref)
    lecture = r["lecture"]
    segments = coeur.segments_publies(comptes)
    passages, documents, signaux_montres = await montres(depot, emetteur=emetteur, comptes=comptes, fiche=fiche, r=r,
                                                         documents_demandes=documents_demandes)
    base = dict(emetteur=emetteur, comptes_document=getattr(comptes, "document", "") or "",
                version_referentiel=str(r["version"]), modele=str(lecture["modele"]), le=le, documents=documents,
                passages=len(passages))
    if not passages:
        return C.Carte(elements=(), listes=coeur.couvrir((), segments, r), non_nommes=None, refus=(),
                       signaux=tuple(signaux_montres),
                       statut_lecture=C.SANS_PASSAGE, raison=(
                           f"aucun passage sur ce que la société vend ou prépare dans les {documents} document(s) lu(s)"
                           if documents else "aucun document lu pour cet émetteur"), **base)
    par_id = {p["id"]: p for p in passages}
    msg = message(passages, segments)
    total = Depense()
    refus: list[str] = []
    signaux: list[str] = list(signaux_montres)
    reponses: dict[str, Any] = {}
    for quoi, consigne in (("listes", "consigne_listes"), ("elements", "consigne_elements")):
        try:
            objet, depense = await modele.completer(
                modele=str(lecture["modele"]),
                consigne=coeur.consigne_elements(lecture) if quoi == "elements" else str(lecture[consigne]), message=msg,
                temperature=float(lecture["temperature"]), max_jetons=int(lecture["max_jetons"]))
        except Exception as exc:  # noqa: BLE001 — un échec du modèle est nommé, jamais tu ; sa dépense comptée
            d = getattr(exc, "depense", None)
            if isinstance(d, Depense):
                total = _somme(total, d)
            return C.Carte(elements=(), listes=coeur.couvrir((), segments, r), non_nommes=None, refus=tuple(refus),
                           signaux=tuple(signaux), statut_lecture=C.EN_ECHEC,
                           raison=f"lecture des {quoi} en échec : {exc}",
                           depense=total, **base)
        total = _somme(total, depense)
        reponses[quoi] = objet
    listes_doc = await _listes(depot, emetteur=emetteur, objet=reponses["listes"], par_id=par_id, lecture=lecture,
                               le=le, refus=refus)
    brut = reponses["elements"].get("elements") if isinstance(reponses["elements"], Mapping) else None
    if isinstance(brut, list) and len(brut) > int(lecture["fiches_max"]):
        signaux.append(f"{len(brut)} fiches rendues pour {int(lecture['fiches_max'])} au plus : le grain demandé n'a "
                       f"pas été suivi (toutes gardées)")
    groupes = coeur.alias([str(e.get("nom") or "") for e in (brut if isinstance(brut, list) else ())
                           if isinstance(e, Mapping)] + [x.nom for x in listes_doc],
                          [p["texte"] for p in passages], int(r["couverture"]["alias_mots_max"]))
    elements, non_nommes = await _elements(depot, emetteur=emetteur, objet=reponses["elements"], par_id=par_id,
                                           segments=segments, lecture=lecture, le=le, refus=refus, signaux=signaux,
                                           groupes=groupes)
    base["modele_classement"] = str(r["classement"]["modele"])

    async def citer(p: Mapping[str, Any], phrase: str) -> C.Piece:
        return await _citer(depot, emetteur=emetteur, p=p, phrase=phrase, auteur=str(lecture["auteur"]), le=le)

    try:
        elements, debats, depense_cl = await classement.classer(
            depot, emetteur=emetteur, elements=elements, segments=segments, passages=passages, modele=modele,
            ref=r, citer=citer, refus=refus, signaux=signaux)
    except Exception as exc:  # noqa: BLE001 — le relevé payé est gardé, non classé ; l'échec nommé, sa dépense comptée
        d = getattr(exc, "depense", None)
        if isinstance(d, Depense):
            total = _somme(total, d)
        listes = coeur.couvrir(elements, tuple(segments) + tuple(listes_doc), r, groupes)
        return C.Carte(elements=tuple(elements), listes=listes, non_nommes=non_nommes, refus=tuple(refus),
                       signaux=tuple(signaux), statut_lecture=C.EN_ECHEC, raison=f"lecture du classement en échec : {exc}",
                       depense=total, **base)
    total = _somme(total, depense_cl)
    listes = coeur.couvrir(elements, tuple(segments) + tuple(listes_doc), r, groupes)
    return C.Carte(elements=tuple(elements), listes=listes, non_nommes=non_nommes, refus=tuple(refus),
                   signaux=tuple(signaux), statut_lecture=C.LUE, raison="", depense=total, debats=debats, **base)
