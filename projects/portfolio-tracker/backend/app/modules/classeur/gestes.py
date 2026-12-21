"""Vos gestes sur le classeur (M7, lot 3 : H9 seconde moitié, H10) — rejoués à la lecture, rangés en ajout seul.

*Ce que ferait un vrai fonds* : le classeur établi par l'analyste reste tel quel au classement ; le directeur de la
recherche y porte ses décisions (cette ligne se chiffre autrement, telle hypothèse vaut ceci, telle autre ne se
cherche pas), chacune motivée et datée. Quand le classeur est refait (carte revue, nouveaux comptes), ses décisions
sont reprises une par une ; celle qui ne s'applique plus (la ligne a disparu, le chiffre est désormais publié) est
signalée et lui revient — jamais oubliée en silence. Un chiffre publié par la société ne se corrige jamais à la main.

Le classeur RETENU = le classeur rangé + vos gestes en vigueur, rejoués (`retenir`, pure). Rien d'ici ne réécrit le
classeur rangé : supprimer ce module rend le classeur établi, intact (principe 3 : l'ordre 0 reste persisté).
"""
from __future__ import annotations

import math
from dataclasses import replace
from typing import Any, Mapping, Sequence

from . import coeur
from . import contrat as C
from . import serialisation as S

_HYPOTHESES = (C.VIDE, C.SAISI)
_SAISISSABLES = (C.VIDE, C.PART_A_ESTIMER, C.SAISI)


# ── Lire un geste reçu ──────────────────────────────────────────────────────────────────────────────

def _nombre(v: Any, quoi: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):
        raise C.GesteRefuse(f"{quoi} : un nombre fini est attendu")
    return float(v)


def lire_geste(d: Mapping[str, Any], ref: Mapping[str, Any] | None = None) -> C.Geste:
    """Un geste reçu (de l'écran ou, plus tard, du chat) : sa forme vérifiée, sinon `GesteRefuse` qui dit pourquoi."""
    ref = ref if ref is not None else coeur.referentiel()
    if not isinstance(d, Mapping):
        raise C.GesteRefuse("geste : un objet est attendu")
    inconnus = set(d) - {"genre", "ligne", "motif", "variable", "colonne", "methode", "bas", "central", "haut"}
    if inconnus:
        raise C.GesteRefuse(f"geste : champs inconnus {sorted(inconnus)}")
    genre = d.get("genre")
    if genre not in C.GESTES:
        raise C.GesteRefuse(f"geste inconnu « {genre} » (attendu : {', '.join(C.GESTES)})")
    ligne = d.get("ligne")
    if not (isinstance(ligne, (list, tuple)) and len(ligne) == 2 and all(isinstance(x, str) for x in ligne)):
        raise C.GesteRefuse("geste : la ligne se désigne par sa clé (deux textes)")
    motif = str(d.get("motif") or "").strip()
    n = int(ref["gestes"]["motif_min"])
    if len(motif) < n:
        raise C.GesteRefuse(f"geste : un motif d'au moins {n} caractères est attendu")
    variable, colonne, methode = (str(d.get(k) or "") for k in ("variable", "colonne", "methode"))
    bas = central = haut = None
    if genre == C.CHANGER_METHODE:
        if not methode:
            raise C.GesteRefuse("changer de méthode : la méthode visée manque")
    else:
        if not variable:
            raise C.GesteRefuse("geste : l'hypothèse visée (variable) manque")
    if genre == C.SAISIR:
        bas, central, haut = (_nombre(d.get(k), k) for k in ("bas", "central", "haut"))
        if not bas <= central <= haut:
            raise C.GesteRefuse("saisir : bas ≤ central ≤ haut est attendu")
    return C.Geste(genre=genre, ligne=(ligne[0], ligne[1]), motif=motif, variable=variable,
                   colonne=colonne if genre == C.SAISIR else "", methode=methode if genre == C.CHANGER_METHODE else "",
                   bas=bas, central=central, haut=haut)


# ── Le rejeu (pur) ──────────────────────────────────────────────────────────────────────────────────

def catalogue(ref: Mapping[str, Any], genre: str) -> dict[str, Mapping[str, Any]]:
    """Les méthodes qu'une ligne de ce genre peut prendre par un geste (la somme des sous-lignes n'en est pas une)."""
    if genre in (C.COUT, C.SOCIETE):
        return dict(ref["methodes_des_couts"])
    return {k: v for k, v in ref["methodes"].items() if not k.startswith("_") and k != "somme_des_sous_lignes"}


class _Etat:
    def __init__(self, k: C.Classeur, ref: Mapping[str, Any]) -> None:
        self.ref = ref
        self.ordre = [x.cle for x in k.lignes]
        self.lignes = {x.cle: x for x in k.lignes}
        self.parents = {x.parent for x in k.lignes if x.parent is not None}
        self.cases = list(k.cases)
        self.proj = [c for c in k.colonnes if c.genre == C.PROJECTION]
        self.cols_hyp = {c.id for c in self.proj} | {""}
        self.hors: set[tuple[tuple[str, str], str]] = set()

    def hypothese(self, c: C.Case, cle: tuple[str, str]) -> bool:
        return c.ligne == cle and c.colonne in self.cols_hyp and c.origine in _HYPOTHESES

    def changer_methode(self, g: C.Geste) -> tuple[str, str]:
        x = self.lignes.get(g.ligne)
        if x is None:
            return C.CONFLIT, "la ligne n'est plus dans le classeur (la carte a changé)"
        if x.cle in self.parents:
            return C.CONFLIT, f"« {x.nom} » est la somme de ses sous-lignes : sa méthode ne se change pas"
        if x.methode.id not in catalogue(self.ref, x.genre) and x.methode.id != "somme_des_sous_lignes":
            return C.CONFLIT, f"« {x.nom} » a une méthode fixe (« {x.methode.libelle} ») : elle ne se change pas"
        if g.methode not in catalogue(self.ref, x.genre):
            return C.CONFLIT, f"méthode « {g.methode} » inconnue du référentiel pour une ligne de ce genre"
        if x.methode.id == g.methode:
            return C.DEJA_ACQUIS, f"« {x.nom} » suit déjà la méthode « {x.methode.libelle} »"
        neuve = (coeur.methode_de_cout(self.ref, g.methode, x.nom, origine="geste", motif=g.motif)
                 if x.genre in (C.COUT, C.SOCIETE) else coeur.methode(self.ref, g.methode, origine="geste", motif=g.motif))
        saisies = {(c.variable, c.colonne): c for c in self.cases if self.hypothese(c, x.cle) and c.origine == C.SAISI}
        neuves = [saisies.get((c.variable, c.colonne), c) for c in coeur.cases_de_methode(x.cle, neuve, self.proj,
                                                                                            self.ref)]
        i = next((n for n, c in enumerate(self.cases) if self.hypothese(c, x.cle)), len(self.cases))
        self.cases = [c for c in self.cases if not self.hypothese(c, x.cle)]
        self.cases[i:i] = neuves
        variables = set(neuve.moteurs) | set(neuve.convergence)
        self.hors = {h for h in self.hors if h[0] != x.cle or h[1] in variables}
        self.lignes[x.cle] = replace(x, methodes=x.methodes + (neuve,))
        return C.APPLIQUE, ""

    def saisir(self, g: C.Geste) -> tuple[str, str]:
        i = next((n for n, c in enumerate(self.cases) if c.ligne == g.ligne and c.variable == g.variable
                  and c.colonne == g.colonne), None)
        if i is None:
            return C.CONFLIT, "l'hypothèse n'existe plus dans le classeur (ligne disparue ou méthode changée)"
        c = self.cases[i]
        if c.origine not in _SAISISSABLES:
            return C.CONFLIT, (f"la case porte un chiffre « {c.origine} » : un chiffre publié ou calculé depuis les "
                               "comptes ne se saisit pas à la main")
        if None in (g.bas, g.central, g.haut) or not g.bas <= g.central <= g.haut:
            return C.CONFLIT, "saisie sans ses trois valeurs ordonnées"
        if c.origine == C.SAISI and (c.bas, c.central, c.haut) == (g.bas, g.central, g.haut):
            return C.DEJA_ACQUIS, "la case porte déjà ces trois valeurs"
        self.cases[i] = C.Case(c.ligne, c.variable, c.colonne, C.SAISI, g.bas, g.central, g.haut, (),
                               formule=f"saisi : {g.motif}")
        return C.APPLIQUE, ""

    def hors_commande(self, g: C.Geste) -> tuple[str, str]:
        visees = [c for c in self.cases if c.ligne == g.ligne and c.variable == g.variable]
        if not visees:
            return C.CONFLIT, "l'hypothèse n'existe plus dans le classeur (ligne disparue ou méthode changée)"
        if (g.ligne, g.variable) in self.hors:
            return C.DEJA_ACQUIS, "l'hypothèse est déjà hors de la commande"
        if not any(c.origine in (C.VIDE, C.PART_A_ESTIMER) for c in visees):
            return C.DEJA_ACQUIS, "l'hypothèse n'a plus de case vide : rien à commander"
        self.hors.add((g.ligne, g.variable))
        return C.APPLIQUE, ""


def _signaux_des_saisies(k: C.Classeur, cases: Sequence[C.Case], ref: Mapping[str, Any]) -> list[str]:
    """Une part à estimer saisie à la main ne se répartit pas en silence : sous un parent publié, la somme des parts
    saisies ne dépasse pas le montant, et toutes saisies, elle l'égale — sinon c'est dit."""
    out = []
    par = {(c.ligne, c.colonne): c for c in cases if c.variable == str(ref["variable_de_base"])}
    noms = {x.cle: x.nom for x in k.lignes}
    for ct in k.contraintes:
        if ct.montant is None:
            continue
        parts = [par.get((p, ct.colonne)) for p in ct.parts]
        saisies = [c.central for c in parts if c is not None and c.origine == C.SAISI]
        if not saisies:
            continue
        somme, sous = sum(saisies), (noms.get(ct.parent, "le total") if ct.parent else "le total")
        tol = 1e-6 * max(1.0, abs(ct.montant))
        if len(saisies) == len(parts) and abs(somme - ct.montant) > tol:
            out.append(f"colonne {ct.colonne} : vos parts saisies sous « {sous} » font {somme:,.0f}, le montant "
                       f"publié est {ct.montant:,.0f}")
        elif somme > ct.montant + tol:
            out.append(f"colonne {ct.colonne} : vos parts saisies sous « {sous} » ({somme:,.0f}) dépassent déjà le "
                       f"montant publié ({ct.montant:,.0f})")
    return out


def retenir(k: C.Classeur, gestes: Sequence[C.Geste], *, ref: Mapping[str, Any] | None = None
            ) -> tuple[C.Classeur, tuple[C.Sort, ...]]:
    """Voir `contrat.retenir`."""
    ref = ref if ref is not None else coeur.referentiel()
    e = _Etat(k, ref)
    sorts, signaux = [], list(k.signaux)
    for i, g in enumerate(gestes, start=1):
        sort, motif = {C.CHANGER_METHODE: e.changer_methode, C.SAISIR: e.saisir,
                       C.HORS_COMMANDE: e.hors_commande}[g.genre](g)
        sorts.append(C.Sort(rang=i, sort=sort, motif=motif))
        if sort == C.CONFLIT:
            signaux.append(f"votre geste {i} sur le classeur en conflit, non appliqué : {motif}")
    if not gestes:
        return k, ()
    lignes = [e.lignes[c] for c in e.ordre]
    debats = {c.ligne: c.debats for c in k.commande}
    commande = coeur.commande(lignes, e.cases, k.colonnes_publiees(), debats, ref, k.raccords, frozenset(e.hors))
    signaux += _signaux_des_saisies(k, e.cases, ref)
    return replace(k, lignes=tuple(lignes), cases=tuple(e.cases), commande=tuple(commande),
                   signaux=tuple(signaux)), tuple(sorts)


# ── Le journal (ajout seul) ─────────────────────────────────────────────────────────────────────────

def _inscription(l: Mapping[str, Any]) -> C.GesteRange:
    return S.depuis_dict(C.GesteRange, dict(l))


async def journal(depot: Any, emetteur: str) -> list[C.GesteRange]:
    return [_inscription(l) for l in await depot.gestes(emetteur)]


def en_vigueur(inscriptions: Sequence[C.GesteRange]) -> tuple[C.GesteRange, ...]:
    annules = {i.annule for i in inscriptions if i.annule}
    return tuple(i for i in inscriptions if i.geste is not None and i.rang not in annules)


def _classeur_vu(vue: C.VueClasseur, classeur: str) -> C.Classeur:
    if vue.rangee is None:
        raise C.GesteRefuse(vue.attente or vue.erreur or "aucun classeur en vigueur pour cette société")
    if classeur != vue.rangee.cle:
        raise C.GesteRefuse("le classeur a été refait depuis celui que vous avez vu : rechargez la page")
    return vue.rangee.classeur


async def apercu(depot: Any, vue: C.VueClasseur, *, classeur: str, gestes: Sequence[Mapping[str, Any]]
                 ) -> dict[str, Any]:
    k = _classeur_vu(vue, classeur)
    ref = coeur.referentiel()
    rangs = en_vigueur(await journal(depot, vue.emetteur))
    en_cours = [lire_geste(g, ref) for g in gestes]
    retenu, sorts = retenir(k, [i.geste for i in rangs] + en_cours, ref=ref)
    n = len(rangs)
    return {"classeur": S.vers_dict(retenu),
            "sorts_en_vigueur": [{"rang_journal": i.rang, **S.vers_dict(s)} for i, s in zip(rangs, sorts[:n])],
            "sorts_en_cours": [S.vers_dict(replace(s, rang=s.rang - n)) for s in sorts[n:]]}


async def ranger(depot: Any, vue: C.VueClasseur, *, classeur: str, geste: Mapping[str, Any], qualification: str,
                 auteur: str, le: str) -> C.GesteRange:
    k = _classeur_vu(vue, classeur)
    ref = coeur.referentiel()
    if qualification not in C.QUALIFICATIONS:
        raise C.GesteRefuse(f"qualification attendue : {' ou '.join(C.QUALIFICATIONS)}")
    g = lire_geste(geste, ref)
    rangs = en_vigueur(await journal(depot, vue.emetteur))
    _, sorts = retenir(k, [i.geste for i in rangs] + [g], ref=ref)
    dernier = sorts[-1]
    if dernier.sort == C.CONFLIT:
        raise C.GesteRefuse(f"geste refusé : {dernier.motif}")
    if dernier.sort == C.DEJA_ACQUIS:
        raise C.GesteRefuse(f"geste sans effet : {dernier.motif}")
    ligne = {"emetteur": vue.emetteur, "le": le, "auteur": auteur, "geste": S.vers_dict(g),
             "qualification": qualification, "annule": 0, "motif_annulation": ""}
    rang = await depot.ranger_geste(ligne)
    return C.GesteRange(rang=rang, emetteur=vue.emetteur, le=le, auteur=auteur, geste=g, qualification=qualification)


async def annuler(depot: Any, emetteur: str, *, rang: int, motif: str, auteur: str, le: str) -> C.GesteRange:
    n = int(coeur.referentiel()["gestes"]["motif_min"])
    motif = str(motif or "").strip()
    if len(motif) < n:
        raise C.GesteRefuse(f"annulation : un motif d'au moins {n} caractères est attendu")
    if not any(i.rang == rang for i in en_vigueur(await journal(depot, emetteur))):
        raise C.GesteRefuse(f"le rang {rang} ne désigne aucun de vos gestes en vigueur sur ce classeur")
    ligne = {"emetteur": emetteur, "le": le, "auteur": auteur, "geste": None, "qualification": "",
             "annule": int(rang), "motif_annulation": motif}
    r = await depot.ranger_geste(ligne)
    return C.GesteRange(rang=r, emetteur=emetteur, le=le, auteur=auteur, annule=int(rang), motif_annulation=motif)


# ── L'écran ─────────────────────────────────────────────────────────────────────────────────────────

def _referentiel_ecran(ref: Mapping[str, Any]) -> dict[str, Any]:
    def m(cat: Mapping[str, Any]) -> list[dict[str, Any]]:
        return [{"id": k, "libelle": v["libelle"], "moteurs": list(v["moteurs"]), "formule": v["formule"],
                 "convergence": list(v.get("convergence", ()))} for k, v in cat.items()]
    return {"methodes": {C.REVENU: m(catalogue(ref, C.REVENU)), C.COUT: m(catalogue(ref, C.COUT)),
                         C.SOCIETE: m(catalogue(ref, C.SOCIETE))},
            "variables": {k: {"libelle": v["libelle"], "unite": v["unite"], "definition": v.get("definition", "")}
                          for k, v in ref["variables"].items()},
            "variable_de_base": ref["variable_de_base"], "motif_min": int(ref["gestes"]["motif_min"]),
            "qualifications": list(C.QUALIFICATIONS), "version": ref["version"]}


async def vue_ecran(depot: Any, vue: C.VueClasseur) -> dict[str, Any]:
    ref = coeur.referentiel()
    inscriptions = await journal(depot, vue.emetteur)
    base = {"emetteur": vue.emetteur, "attente": vue.attente, "erreur": vue.erreur, "referentiel": _referentiel_ecran(ref),
            "classeur": None, "cle": None}
    rangs = en_vigueur(inscriptions)
    sort_de: dict[int, dict[str, Any]] = {}
    if vue.rangee is not None:
        retenu, sorts = retenir(vue.rangee.classeur, [i.geste for i in rangs], ref=ref)
        sort_de = {i.rang: {"sort": s.sort, "motif": s.motif} for i, s in zip(rangs, sorts)}
        r = vue.rangee
        base.update({"classeur": S.vers_dict(retenu), "cle": r.cle, "rang": r.rang, "le": r.le,
                     "carte_rang": r.carte_rang, "corrections_de_la_carte": r.corrections})
    annulees = {i.annule: i for i in inscriptions if i.annule}
    base["journal"] = [{**S.vers_dict(i), "en_vigueur": i in rangs, "sort": sort_de.get(i.rang),
                        "annule_par": annulees[i.rang].rang if i.rang in annulees else None} for i in inscriptions]
    return base
