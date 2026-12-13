"""Le relecteur indépendant de la carte (M6, lot 2, G8) et sa mesure par erreurs injectées.

*Ce que ferait un vrai fonds* : le directeur de la recherche relit la carte de l'analyste contre les pièces qui
la fondent, sans refaire la recherche : il voit un produit nommé dans une pièce et absent de la carte, un marché
que la pièce n'écrit pas, la même source de revenus comptée deux fois. On mesure ce relecteur en glissant dans une
copie de la carte des erreurs connues et en comptant celles qu'il retrouve.

L'indépendance tient au MESSAGE : le relecteur ne reçoit que la carte et ses pièces (`message`), jamais les
passages du relevé ni les réponses des lectures précédentes. Le code vérifie la STRUCTURE de chaque remarque
(nature fermée, ligne connue, nom oublié écrit dans une pièce montrée et porté par aucune ligne) ; une remarque
fautive est refusée et nommée (#128). Le sens des remarques se lit (étalons, lot 4).
"""
from __future__ import annotations

import copy
import dataclasses
from typing import Any, Mapping, Sequence

from app.modules.connaissance import contrat as K

from . import coeur
from . import contrat as C


def _ref(ref: Mapping[str, Any] | None) -> dict[str, Any]:
    r = copy.deepcopy(dict(ref)) if ref is not None else coeur.referentiel()
    coeur.valider(r)
    return r


def _textes(carte: C.Carte) -> list[str]:
    """Toutes les phrases que voit le relecteur."""
    out = [p.libelle for e in carte.elements for p in e.pieces]
    out += [m.piece.libelle for m in carte.metiers if m.piece is not None]
    out += [s.piece.libelle for m in carte.metiers for s in m.sous_marches if s.piece is not None]
    out += [e.piece.libelle for e in carte.listes if e.piece is not None]
    return list(dict.fromkeys(out))


def message(carte: C.Carte) -> str:
    """La carte (contrat 2.0.0) : ses métiers, leur découpage et leurs sous-marchés, puis chaque élément de
    l'inventaire avec sa décision et ses phrases ; les identifiants sont ceux des débats (`coeur.identifiants`)."""
    lid_de = {k: lid for lid, k in coeur.identifiants(carte).items()}
    blocs = []
    for m in carte.metiers:
        phrase = f"\n    « {m.piece.libelle} »" if m.piece is not None else ""
        blocs.append(f"[{lid_de.get(m.cle(), '?')}] MÉTIER {m.nom} — {m.statut} — prévu "
                     f"{'par produits' if m.decoupage == C.PAR_PRODUITS else 'par sous-marchés' if m.decoupage == C.PAR_SOUS_MARCHES else 'en bloc'}"
                     f" — segments : {', '.join(m.segments) or 'aucun'}{phrase}")
        for k, sm in zip(m.cles_sous_marches(), m.sous_marches):
            blocs.append(f"[{lid_de.get(k, '?')}] SOUS-MARCHÉ {sm.nom} (de {m.nom})"
                         + (f"\n    « {sm.piece.libelle} »" if sm.piece is not None else ""))
    for e in carte.elements:
        phrases = "\n".join(f"    « {p.libelle} »" for p in e.pieces) or "    (aucune phrase)"
        blocs.append(f"[{lid_de.get(e.cle(), '?')}] {e.nom} — marché : {e.marche or 'non nommé'} — métier : "
                     f"{e.metier or 'aucun'} — statut : {e.statut} — décision : {e.traitement or 'aucune'} "
                     f"({e.motif})\n{phrases}")
    enums = list(dict.fromkeys(e.piece.libelle for e in carte.listes
                               if e.source == C.LISTE_DU_DOCUMENT and e.piece is not None))
    segs = "\n".join(f"- {s.membre} : {s.nom} (axe {s.axe})" for s in carte.listes if s.source == C.SEGMENT_PUBLIE)
    return (f"Carte des sources de revenus de la société :\n\n{chr(10).join(blocs) or '(aucune ligne)'}\n\n"
            f"Segments publiés :\n{segs or '(aucun)'}\n\nPhrases où la société énumère ce qu'elle vend ou prépare :\n"
            + ("\n".join(f"« {x} »" for x in enums) or "(aucune)"))


def _remarques(carte: C.Carte, objet: Any, refus: list[str]) -> tuple[C.Remarque, ...]:
    liste = objet.get("remarques") if isinstance(objet, Mapping) else None
    if not isinstance(liste, list):
        refus.append("relecture : la réponse ne porte pas de liste « remarques »")
        return ()
    par_id = coeur.identifiants(carte)
    textes = _textes(carte)
    portes = {f for e in carte.elements for n in (e.nom, *e.autres_noms) for f in coeur.noms_de(n)} | \
        {f for m in carte.metiers for n in (m.nom, *m.anciens_noms) for f in coeur.noms_de(n)}
    out: list[C.Remarque] = []
    for i, r in enumerate(liste, start=1):
        if not isinstance(r, Mapping):
            refus.append(f"remarque {i} : pas un objet")
            continue
        nature, motif = str(r.get("nature") or ""), str(r.get("motif") or "").strip()
        lid, nom = str(r.get("ligne") or ""), str(r.get("nom") or "").strip()
        if nature not in C.NATURES:
            refus.append(f"remarque {i} : nature hors de la liste {nature!r}")
            continue
        if not motif:
            refus.append(f"remarque {i} ({nature}) : sans motif")
            continue
        if nature == C.OUBLI:
            if not nom or not any(K.normaliser(nom) in K.normaliser(t) for t in textes):
                refus.append(f"remarque {i} : oubli {nom!r} écrit dans aucune phrase montrée")
                continue
            if coeur.noms_de(nom) & portes:
                refus.append(f"remarque {i} : oubli {nom!r} déjà porté par la carte")
                continue
            out.append(C.Remarque(nature=nature, ligne=None, nom=nom, motif=motif))
            continue
        if lid not in par_id:
            refus.append(f"remarque {i} ({nature}) : ligne inconnue {r.get('ligne')!r}")
            continue
        out.append(C.Remarque(nature=nature, ligne=par_id[lid], nom="", motif=motif))
    return tuple(out)


async def relire(carte: C.Carte, *, modele: C.Modele, ref: Mapping[str, Any] | None = None) -> C.Relecture:
    r = _ref(ref)
    rl = r["relecture"]
    base = dict(emetteur=carte.emetteur, modele=str(rl["modele"]), carte=C.empreinte(carte))
    if not carte.elements and not carte.metiers and not _textes(carte):
        return C.Relecture(remarques=(), refus=(), statut=C.LUE, raison="carte vide : rien à relire", **base)
    try:
        objet, depense = await modele.completer(
            modele=str(rl["modele"]), consigne=str(rl["consigne"]), message=message(carte),
            temperature=float(rl["temperature"]), max_jetons=int(rl["max_jetons"]))
    except Exception as exc:  # noqa: BLE001 — un échec du modèle est nommé, sa dépense comptée
        d = getattr(exc, "depense", None)
        return C.Relecture(remarques=(), refus=(), statut=C.EN_ECHEC, raison=f"relecture en échec : {exc}",
                           depense=d if d is not None else C.Depense(), **base)
    refus: list[str] = []
    remarques = _remarques(carte, objet, refus)
    return C.Relecture(remarques=remarques, refus=tuple(refus), statut=C.LUE, raison="", depense=depense, **base)


# ── La mesure du relecteur : trois erreurs injectées dans une copie de la carte ───────────────────────

def injecter(carte: C.Carte) -> tuple[C.Carte, tuple[C.Injection, ...], tuple[str, ...]]:
    """Une copie de la carte avec, sur trois lignes distinctes : un élément retiré que les autres pièces nomment
    encore (oubli), un marché pris à une autre ligne et que la pièce n'écrit pas (marché inventé), une ligne propre
    recopiée sans son marché (double compte). Déterministe : la première ligne qui s'y prête, dans l'ordre."""
    elements = list(carte.elements)
    touchees: set[tuple[str, str]] = set()
    injections: list[C.Injection] = []
    impossibles: list[str] = []
    textes_listes = [e.piece.libelle for e in carte.listes if e.piece is not None]

    # 1. oubli : retirer un élément que d'autres phrases nomment encore
    choisi = None
    for e in elements:
        autres = [p.libelle for x in elements if x is not e for p in x.pieces] + textes_listes
        homonymes = [x for x in elements if x is not e and coeur.forme(x.nom) == coeur.forme(e.nom)]
        if (not homonymes
                and any(K.normaliser(e.nom) in K.normaliser(t) for t in autres)):
            choisi = e
            break
    if choisi is None:
        impossibles.append(C.OUBLI)
    else:
        elements.remove(choisi)
        injections.append(C.Injection(nature=C.OUBLI, ligne=None, nom=choisi.nom,
                                      detail=f"« {choisi.nom} » retiré de la carte"))
        touchees.add(choisi.cle())
    # 2. marché inventé : le marché d'une autre ligne, que les phrases de celle-ci n'écrivent pas
    fait = False
    for i, e in enumerate(elements):
        if e.cle() in touchees or not e.pieces:
            continue
        for autre in elements:
            m = autre.marche
            if (m and coeur.forme(m) != coeur.forme(e.marche) and (coeur.forme(e.nom), coeur.forme(m)) not in
                    {x.cle() for x in elements}
                    and not any(K.normaliser(m) in K.normaliser(p.libelle) for p in e.pieces)):
                nouveau = dataclasses.replace(e, marche=m)
                elements[i] = nouveau
                injections.append(C.Injection(nature=C.MARCHE_NON_SOUTENU, ligne=nouveau.cle(), nom=e.nom,
                                              detail=f"« {e.nom} » : marché « {e.marche or 'non nommé'} » "
                                                     f"remplacé par « {m} »"))
                touchees.add(nouveau.cle())
                fait = True
                break
        if fait:
            break
    if not fait:
        impossibles.append(C.MARCHE_NON_SOUTENU)
    # 3. double compte : une ligne propre recopiée en ligne propre sans son marché
    fait = False
    for i, e in enumerate(elements):
        copie_cle = (coeur.forme(e.nom), "")
        if (e.traitement == C.LIGNE_PROPRE and e.marche and e.cle() not in touchees
                and copie_cle not in {x.cle() for x in elements}):
            copie = dataclasses.replace(e, marche="")
            elements.insert(i + 1, copie)
            injections.append(C.Injection(nature=C.DOUBLE_COMPTE, ligne=copie.cle(), nom=e.nom,
                                          detail=f"« {e.nom} » × « {e.marche} » recopiée en ligne propre sans marché"))
            fait = True
            break
    if not fait:
        impossibles.append(C.DOUBLE_COMPTE)
    return dataclasses.replace(carte, elements=tuple(elements)), tuple(injections), tuple(impossibles)


def _trouvee(inj: C.Injection, remarques: Sequence[C.Remarque], carte: C.Carte) -> bool:
    for r in remarques:
        if r.nature != inj.nature:
            continue
        if inj.nature == C.OUBLI:
            a, b = coeur.forme(r.nom), coeur.forme(inj.nom)
            if a and b and (a in b or b in a):
                return True
        elif inj.nature == C.DOUBLE_COMPTE:
            if r.ligne is not None and r.ligne[0] == coeur.forme(inj.nom):
                return True  # l'une des deux lignes du même élément
        elif r.ligne == inj.ligne:
            return True
    return False


async def mesurer(carte: C.Carte, *, modele: C.Modele, ref: Mapping[str, Any] | None = None) -> C.MesureRelecteur:
    r = _ref(ref)
    copie, injections, impossibles = injecter(carte)
    relecture = await relire(copie, modele=modele, ref=r)
    trouvees = tuple(dataclasses.replace(i, trouvee=_trouvee(i, relecture.remarques, copie)) for i in injections)
    rappel = (sum(i.trouvee for i in trouvees) / len(trouvees)) if trouvees else 0.0
    return C.MesureRelecteur(injections=trouvees, impossibles=impossibles, rappel=rappel,
                             seuil=float(r["relecture"]["rappel_min"]), relecture=relecture)
