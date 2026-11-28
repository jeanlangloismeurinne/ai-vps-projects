"""La règle générale des TITRES DE PARTICIPATION (M4, lot 2 ; arbitrage du 2026-11-28, question 2). Pure.

Ce que ferait un vrai fonds : la convention maison dit qu'un actif dont le revenu est SOUS le résultat
d'exploitation sort du capital employé ; les actions d'autres sociétés que la société détient en sont.
L'analyste ne les cherche pas par leur nom dans les données agrégées : il ouvre le bilan, suit chaque
ligne jusqu'à l'annexe, et note OÙ la société les a rangées. Déjà dans une ligne de placements que la
grille sort du capital ? Rien à faire. Fondues dans une ligne « autres actifs » ou une ligne propre ?
Il les en sort. Introuvables ? Il le dit, et ne sépare rien (le côté prudent : capital plus grand,
rendement plus bas).

Pour chaque instant de bilan couvert par les données détaillées d'un rapport (`rapport_detaille`) :

  1. les LIGNES DU BILAN : les feuilles de l'arbre de calcul sous le total de l'actif (les sous-totaux
     se descendent), chacune avec sa valeur déposée et son côté (courant ou non) ;
  2. les titres détenus DANS chaque ligne, par trois lectures dans l'ordre :
       a. la ligne EST un concept de titres de participation (une ligne propre au bilan) ;
       b. des faits de titres portent l'axe « emplacement au bilan » avec un membre qui désigne la
          ligne (la ligne déclare ce membre pour toute sa valeur, ou la table des membres standard
          du référentiel l'y renvoie) ;
       c. la ligne elle-même, déclinée sur un axe d'instrument au membre « titres de participation » ;
  3. la DÉCISION, selon la ligne du gabarit qui lit cette ligne du bilan au premier passage :
       une ligne que la grille sort déjà du capital → `deja_hors` (affiché, rien ne bouge) ;
       aucune (la ligne tombe dans un solde « autres … ») → `separe`, vers la ligne de participations
       du côté de la ligne ; une autre ligne du gabarit → `range_ailleurs` (rien ne bouge, dit) ;
  4. les faits de titres dont le membre d'emplacement ne désigne aucune ligne → `non_localise` ;
  5. le RAPPROCHEMENT, informatif (il ne change aucun chiffre) : chaque total de titres déclaré sans
     emplacement doit s'expliquer par les relevés — égal à ceux de son concept, à l'un d'eux, à leur
     somme, ou contenu dans une ligne de placements déjà hors du capital ; sinon `non_rapproche`, nommé
     « à vérifier ». Coût d'erreur : des titres de même montant qu'un relevé sans en être passeraient ;
  6. la GARDE contre le double comptage : ce qui est séparé vers une ligne ne dépasse jamais le solde
     « autres … » qui l'absorbait au premier passage ; sinon rien n'est séparé vers elle (`refuse`).

Aucun concept, axe ni membre n'est écrit ici : `referentiel.json`, section `titres_de_participation`.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping

from .contrat import Participation as Releve
from .rapport_detaille import Fait, Rapport

DEJA_HORS = "deja_hors"
SEPARE = "separe"
RANGE_AILLEURS = "range_ailleurs"
NON_LOCALISE = "non_localise"
NON_RAPPROCHE = "non_rapproche"
REFUSE = "refuse"


def _m(x: float) -> str:
    return f"{x / 1e6:,.0f} M".replace(",", " ")


def _tol(*montants: float) -> float:
    return max(1.0, 0.0005 * max(abs(m) for m in montants))


def _lignes_du_bilan(r: Rapport, instant: str, actif: str, actif_courant: str
                     ) -> list[tuple[str, float, bool]]:
    """Les feuilles sous le total de l'actif, dans le rôle où il est décomposé : (concept, valeur,
    courant). Un sous-total qui se décompose dans ce rôle se descend ; une feuille sans valeur non
    déclinée à cet instant est ignorée."""
    out: list[tuple[str, float, bool]] = []
    for role in sorted(r.roles_de(actif)):
        vus: set[str] = set()

        def descendre(concept: str, courant: bool) -> None:
            if concept in vus:
                return
            vus.add(concept)
            enfants = r.enfants(concept, role)
            if enfants:
                for e in enfants:
                    descendre(e, courant or concept == actif_courant)
                return
            f = r.valeur(concept, instant)
            if f is not None:
                out.append((concept, f.valeur, courant or concept == actif_courant))

        for e in r.enfants(actif, role):
            descendre(e, e == actif_courant)
        if out:
            return out          # le premier rôle qui décompose l'actif avec des valeurs : le bilan
    return out


def _plus_precis(faits: Iterable[Fait]) -> list[Fait]:
    """Un fait par jeu d'axes (le plus précis), puis seulement les jeux d'axes les plus courts : ce
    sont les totaux ; les plus longs les détaillent."""
    par_axes: dict[tuple, Fait] = {}
    for f in faits:
        if f.axes not in par_axes or f.precision > par_axes[f.axes].precision:
            par_axes[f.axes] = f
    if not par_axes:
        return []
    court = min(len(a) for a in par_axes)
    return [f for a, f in par_axes.items() if len(a) == court]


def _lecture(f: Fait) -> dict[str, Any]:
    return {"concept": f.concept, "val": f.valeur, "end": f.instant, "axes": [list(a) for a in f.axes]}


def _membres_qui_designent(r: Rapport, instant: str, ligne: str, valeur: float, axe: str,
                           table: Mapping[str, list[str]], membres: set[str]) -> set[str]:
    out = set()
    for m in membres:
        declare = r.valeur(ligne, instant, ((axe, m),))
        if declare is not None and abs(declare.valeur - valeur) <= _tol(valeur):
            out.add(m)
        elif ligne in (table.get(m) or ()):
            out.add(m)
    return out


def releves(r: Rapport, instant: str, ref: Mapping[str, Any], *, concepts_actif: tuple[str, ...],
            concepts_actif_courant: tuple[str, ...], lu_par: Mapping[str, str]) -> list[Releve]:
    """Les relevés de titres de participation d'UN rapport à UN instant. `lu_par` : concept de la
    société → ligne du gabarit qui l'a lu à cet instant (premier passage). Sans total de l'actif dans
    l'arbre : aucun relevé (le rapport ne dit pas où sont les lignes)."""
    titres = set(ref["concepts"])
    axe = ref["axe_emplacement"]
    axes_instr = set(ref["axes_instrument"])
    membres_titres = set(ref["membres_titres"])
    table = ref.get("membres_emplacement") or {}
    hors = set(ref["lignes_hors_capital"])
    actif = next((c for c in concepts_actif if r.valeur(c, instant) is not None and r.enfants(c)), None)
    if actif is None:
        return []
    actif_courant = next((c for c in concepts_actif_courant if r.enfants(c)), "")
    lignes = _lignes_du_bilan(r, instant, actif, actif_courant)

    faits_emplaces = [f for f in r.faits if f.instant == instant and f.concept in titres
                      and any(a == axe for a, _ in f.axes)]
    membres = {m for f in faits_emplaces for a, m in f.axes if a == axe}
    designe: dict[str, str] = {}
    out: list[Releve] = []

    def releve(ligne: str, montant: float, courant: bool, faits: list[Fait], comment: str) -> None:
        if abs(montant) < 0.5:
            return              # aucun titre dans cette ligne : rien à dire
        lecteur = lu_par.get(ligne, "")
        if lecteur in hors:
            decision, vers = DEJA_HORS, ""
            motif = f"{comment} ; la ligne est lue par « {lecteur} », que la grille sort déjà du capital employé"
        elif lecteur:
            decision, vers = RANGE_AILLEURS, ""
            motif = (f"{comment} ; la ligne est lue par « {lecteur} », qui n'est pas un solde : rien n'est "
                     "séparé (à revoir dans le gabarit)")
        else:
            decision = SEPARE
            vers = ref["vers"]["courant" if courant else "non_courant"]
            motif = f"{comment} ; la ligne tombe dans un solde « autres … » : séparés vers « {vers} »"
        out.append(Releve(instant, ligne, montant, decision, vers, motif,
                          tuple(_lecture(f) for f in faits), r.document, r.depot))

    for ligne, valeur, courant in lignes:
        if ligne in titres:
            f = r.valeur(ligne, instant)
            releve(ligne, valeur, courant, [f], "ligne propre au bilan")
            continue
        pour_ligne = _membres_qui_designent(r, instant, ligne, valeur, axe, table, membres)
        for m in pour_ligne:
            designe[m] = ligne
        if pour_ligne:
            par_concept = []
            for c in sorted(titres):
                faits = _plus_precis(f for f in faits_emplaces if f.concept == c
                                     and any(a == axe and mm in pour_ligne for a, mm in f.axes))
                if faits:
                    par_concept.append((sum(f.valeur for f in faits), faits))
            if par_concept:
                # Plusieurs concepts de titres pour le même emplacement peuvent désigner les mêmes
                # titres : on retient le plus grand, jamais leur somme (pas de double comptage).
                montant, faits = max(par_concept, key=lambda x: x[0])
                releve(ligne, montant, courant, faits,
                       f"titres déclarés à l'emplacement {', '.join(sorted(pour_ligne))}")
                continue
        instr = _plus_precis(f for f in r.faits if f.concept == ligne and f.instant == instant and f.axes
                             and all(a in axes_instr and m in membres_titres for a, m in f.axes))
        if instr:
            releve(ligne, sum(f.valeur for f in instr), courant, instr,
                   "la ligne déclinée par instrument : titres de participation")

    for m in sorted(membres - set(designe)):
        faits = _plus_precis(f for f in faits_emplaces if (axe, m) in f.axes)
        if faits:
            montant = max(f.valeur for f in faits)
            out.append(Releve(instant, "", montant, NON_LOCALISE, "",
                              f"titres déclarés à l'emplacement {m}, qui ne désigne aucune ligne du bilan "
                              "lue : rien n'est séparé (le côté prudent)",
                              tuple(_lecture(f) for f in faits), r.document, r.depot))
    out += _non_rapproches(r, instant, titres, axe, out)
    return out


def _non_rapproches(r: Rapport, instant: str, titres: set[str], axe: str, rels: list[Releve]) -> list[Releve]:
    vus = [x for x in rels if x.decision != NON_LOCALISE]
    tous = sum(x.montant for x in vus)
    out: list[Releve] = []
    for c in sorted(titres):
        faits = _plus_precis(f for f in r.faits if f.concept == c and f.instant == instant
                             and not any(a == axe for a, _ in f.axes))
        if not faits:
            continue
        total = max(f.valeur for f in faits)
        du_concept = sum(x.montant for x in vus if any(f["concept"] == c for f in x.faits))
        explique = (any(abs(total - m) <= _tol(total, m) for m in [du_concept, tous] + [x.montant for x in vus])
                    or any(x.decision == DEJA_HORS and total <= x.montant + _tol(total) for x in vus))
        if total >= 0.5 and not explique:
            out.append(Releve(instant, "", total, NON_RAPPROCHE, "",
                              f"{c} : {_m(total)} déclarés sans emplacement au bilan, que les relevés "
                              "n'expliquent pas : à vérifier ; rien n'est séparé (le côté prudent)",
                              tuple(_lecture(f) for f in faits), r.document, r.depot))
    return out


def garder(rels: list[Releve], soldes: Mapping[str, float | None]) -> list[Releve]:
    """La garde contre le double comptage : vers chaque ligne, le total séparé ne dépasse pas le solde
    « autres … » qui l'absorbait au premier passage (`soldes` : ligne de participations → solde).
    Sinon, tout ce qui allait vers elle est refusé, avec les deux montants."""
    out = list(rels)
    for vers in {x.vers for x in rels if x.decision == SEPARE}:
        total = sum(x.montant for x in rels if x.decision == SEPARE and x.vers == vers)
        solde = soldes.get(vers)
        if solde is None or total > solde + _tol(total, solde):
            out = [x if not (x.decision == SEPARE and x.vers == vers) else Releve(
                x.instant, x.ligne_du_bilan, x.montant, REFUSE, "",
                f"{x.motif} — REFUSÉ : {_m(total)} à séparer vers « {vers} » dépasse le solde qui les "
                f"contiendrait ({'non lu' if solde is None else _m(solde)}) : double comptage "
                "probable, rien n'est séparé", x.faits, x.document, x.depot) for x in out]
    return out
