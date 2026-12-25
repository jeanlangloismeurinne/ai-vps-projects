"""Cœur du classeur (M7) : pur, sans base, sans réseau, sans modèle. Seul `contrat.py` est lu du dehors.

Ce que le fonds décide (horizon, méthodes de départ par statut, kits, lignes de coûts) est au référentiel
(`referentiel.json`) ; le code ne nomme ni ligne des comptes, ni secteur, ni société.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

from app.modules.carte import contrat as m6
from app.modules.comptes import contrat as m4

from . import contrat as C

_REF = Path(__file__).with_name("referentiel.json")
_CUMUL = re.compile(r"^cumul du (\d{4}-\d{2}-\d{2}) au (\d{4}-\d{2}-\d{2})$")
_EXERCICE = re.compile(r"^FY(\d{4}-\d{2}-\d{2})$")
_TOTAL = ("", "")


# ── Référentiel ─────────────────────────────────────────────────────────────────────────────────────

def valider(r: Mapping[str, Any]) -> None:
    def refus(m: str) -> None:
        raise C.ReferentielInvalide(m)
    for k in ("version", "horizon", "colonnes_publiees", "variable_de_base", "variables", "methodes",
              "methode_de_depart", "statuts_qui_vendent", "couts"):
        if k not in r:
            refus(f"clé absente : {k}")
    h = r["horizon"]
    if int(h["annees_detaillees"]) < 1 or int(h["annees_de_convergence"]) < 0:
        refus("horizon : au moins une année détaillée, aucune convergence négative")
    bas, haut = r["colonnes_publiees"]["jours_d_un_trimestre"]
    if not 0 < int(bas) < int(haut):
        refus("jours d'un trimestre : bornes inversées")
    variables = r["variables"]
    if r["variable_de_base"] not in variables:
        refus("variable de base absente du catalogue")
    for mid, m in r["methodes"].items():
        if mid.startswith("_"):
            continue
        for v in list(m["moteurs"]) + list(m.get("convergence", [])):
            if v not in variables:
                refus(f"méthode {mid} : variable inconnue {v}")
    statuts = set(m6.STATUTS) | set(m6.STATUTS_METIER)
    gen = r["methode_de_depart"]["generique"]
    for s in statuts:
        if s not in gen:
            refus(f"méthode de départ générique absente pour le statut {s}")
    for kit, table in [("generique", gen)] + list(r["methode_de_depart"]["kits"].items()):
        for s, mid in table.items():
            if s not in statuts:
                refus(f"{kit} : statut inconnu {s}")
            if mid not in r["methodes"] or mid.startswith("_"):
                refus(f"{kit} : méthode inconnue {mid} (statut {s})")
    if "somme_des_sous_lignes" not in r["methodes"]:
        refus("méthode « somme des sous-lignes » absente")
    for v in ("part_du_chiffre_affaires", "part_normative"):
        if v not in variables:
            refus(f"variable des coûts absente : {v}")
    for s in r["statuts_qui_vendent"]:
        if s not in statuts:
            refus(f"statut qui vend inconnu : {s}")
    # Lot 3 : vos gestes sur le classeur.
    if "gestes" not in r or int(r["gestes"].get("motif_min", 0)) < 1:
        refus("gestes : motif_min absent ou inférieur à 1")
    # Lot 5 : approximations (produits dont les dimensions se composent), lignes de la société, repères, calage.
    for k in ("situation_financiere", "reperes", "calage", "triangulation"):
        if k not in r:
            refus(f"clé absente : {k}")
    from . import approximation
    for d in approximation.defauts_des_produits(r):
        refus(d)
    a = r["methode_de_depart"].get("approximation_de_depart")
    if a is not None and not (a in r["methodes"] and r["methodes"][a].get("approximation")):
        refus(f"approximation de départ : {a} n'est pas une méthode d'approximation du référentiel")
    for spec in r["couts"]["lignes"]:
        if spec.get("methode", "part_du_chiffre_affaires") not in r["methodes_des_couts"]:
            refus(f"ligne de la société {spec['id']} : méthode inconnue")
        if spec.get("genre", C.COUT) not in (C.COUT, C.SOCIETE):
            refus(f"ligne de la société {spec['id']} : genre inconnu")
    for mid, m in r["methodes_des_couts"].items():
        for v in list(m["moteurs"]) + list(m.get("convergence", [])):
            if v not in variables:
                refus(f"méthode des coûts {mid} : variable inconnue {v}")
    c = r["calage"]
    if int(c["points_min"]) < 3 or not 0 < float(c["dispersion_max"]) or not 0 < float(c["ecart_hors_echantillon_max"]):
        refus("calage : au moins 3 points, seuils positifs")
    if not 0 < float(r["triangulation"]["poids_min"]) <= 1:
        refus("triangulation : poids_min entre 0 et 1")


@lru_cache(maxsize=1)
def _charge() -> dict[str, Any]:
    r = json.loads(_REF.read_text(encoding="utf-8"))
    valider(r)
    return r


def referentiel() -> dict[str, Any]:
    return copy.deepcopy(_charge())


# ── Petites fonctions ───────────────────────────────────────────────────────────────────────────────

def _jour(t: str) -> date:
    return date.fromisoformat(t)


def _hache(objet: Any) -> str:
    return hashlib.sha256(repr(objet).encode("utf-8")).hexdigest()[:16]


def _cle_metier(nom: str) -> tuple[str, str]:
    return m6.Metier(nom=nom, statut=m6.METIER_VENDU, origine="").cle()


def methode(ref: Mapping[str, Any], mid: str, origine: str = "gabarit", motif: str = "") -> C.Methode:
    m = ref["methodes"][mid]
    return C.Methode(id=mid, libelle=str(m["libelle"]), moteurs=tuple(m["moteurs"]), formule=str(m["formule"]),
                     convergence=tuple(m.get("convergence", ())), origine=origine, motif=motif)


def methode_de_depart(ref: Mapping[str, Any], statut: str, specialite: str) -> C.Methode:
    kit = ref["methode_de_depart"]["kits"].get(specialite or "", {})
    if statut in kit:
        return methode(ref, kit[statut], origine=f"kit:{specialite}")
    return methode(ref, ref["methode_de_depart"]["generique"][statut])


# ── Les colonnes publiées ───────────────────────────────────────────────────────────────────────────

def _totaux(comptes: m4.Comptes) -> dict[str, tuple[float, tuple[Mapping[str, Any], ...]]]:
    """Le chiffre d'affaires publié par période des comptes : exercices (cases) et cumuls (raccords de la
    ventilation, niveau total)."""
    out: dict[str, tuple[float, tuple[Mapping[str, Any], ...]]] = {}
    for c in comptes.cases:
        if c.ligne == "chiffre_affaires" and c.valeur is not None and _EXERCICE.match(c.periode):
            out[c.periode] = (float(c.valeur), tuple(dict(o) for o in c.origines))
    v = comptes.ventilation
    for r in (v.raccords if v else ()):
        if r.ligne == "chiffre_affaires" and r.niveau == "total" and r.total is not None and _CUMUL.match(r.periode):
            out.setdefault(r.periode, (float(r.total), ({"periode": r.periode, "axe": r.axe,
                                                          "raccord": "total des comptes"},)))
    return out


def colonnes_publiees(comptes: m4.Comptes | None, ref: Mapping[str, Any]) -> tuple[list[C.Colonne], list[str]]:
    """Le dernier exercice déclaré, puis chaque trimestre publié depuis : un cumul de trois mois depuis l'ouverture
    de l'exercice est un trimestre ; deux cumuls successifs donnent le trimestre qui les sépare (différence) ; un
    cumul qui ne se décompose pas reste une colonne telle que publiée."""
    signaux: list[str] = []
    if comptes is None:
        return [], ["aucun compte reconstitué"]
    totaux = _totaux(comptes)
    exercices = sorted(p for p in totaux if _EXERCICE.match(p))
    if not exercices:
        return [], ["aucun exercice publié avec un chiffre d'affaires dans les comptes"]
    dernier = exercices[-1]
    fin_ex = _jour(_EXERCICE.match(dernier).group(1))
    debut_ex = (_jour(_EXERCICE.match(exercices[-2]).group(1)) + timedelta(days=1)) if len(exercices) > 1 \
        else fin_ex - timedelta(days=364)
    cols = [C.Colonne(id=dernier, genre=C.EXERCICE, debut=debut_ex.isoformat(), fin=fin_ex.isoformat(),
                      libelle=f"exercice clos le {fin_ex.isoformat()}", periode_m4=dernier)]
    bas, haut = (int(x) for x in ref["colonnes_publiees"]["jours_d_un_trimestre"])
    cumuls = sorted(((m.group(1), m.group(2), p) for p in totaux if (m := _CUMUL.match(p))
                     and _jour(m.group(1)) > fin_ex), key=lambda x: (x[0], x[1]))
    precedent: dict[str, tuple[str, str]] = {}
    for deb, fin, p in cumuls:
        avant = precedent.get(deb)
        if avant is None:
            jours = (_jour(fin) - _jour(deb)).days + 1
            genre = C.TRIMESTRE if bas <= jours <= haut else C.PERIODE
            cols.append(C.Colonne(id=f"{deb}→{fin}", genre=genre, debut=deb, fin=fin,
                                  libelle=("trimestre" if genre == C.TRIMESTRE else "période publiée")
                                  + f" du {deb} au {fin}", periode_m4=p))
        else:
            d = (_jour(avant[0]) + timedelta(days=1)).isoformat()
            jours = (_jour(fin) - _jour(d)).days + 1
            genre = C.TRIMESTRE if bas <= jours <= haut else C.PERIODE
            cols.append(C.Colonne(id=f"{d}→{fin}", genre=genre, debut=d, fin=fin,
                                  libelle=("trimestre" if genre == C.TRIMESTRE else "période")
                                  + f" du {d} au {fin} (différence de deux cumuls publiés)",
                                  periode_m4=f"{p} − {avant[1]}"))
        precedent[deb] = (fin, p)
    return cols, signaux


def colonnes_projetees(base: C.Colonne, ref: Mapping[str, Any]) -> list[C.Colonne]:
    h = ref["horizon"]
    n_det, n_conv = int(h["annees_detaillees"]), int(h["annees_de_convergence"])
    fin = _jour(base.fin)
    out = []
    for k in range(1, n_det + n_conv + 1):
        f = fin.replace(year=fin.year + k) if not (fin.month == 2 and fin.day == 29) else date(fin.year + k, 2, 28)
        out.append(C.Colonne(id=f"A{k}", genre=C.PROJECTION, debut="", fin=f.isoformat(),
                             libelle=f"année {k} (exercice clos vers le {f.isoformat()})",
                             etage=C.DETAILLE if k <= n_det else C.CONVERGENCE))
    return out


# ── Les lignes ──────────────────────────────────────────────────────────────────────────────────────

def _lignes(carte: m6.Carte, gestes: Sequence[m6.Geste], ref: Mapping[str, Any], specialite: str
            ) -> tuple[list[C.Ligne], list[tuple[str, str]], list[str]]:
    signaux: list[str] = []
    rangs, sorts = carte.rejouer(tuple(gestes))
    for s in sorts:
        if s.sort == m6.CONFLIT:
            signaux.append(f"correction {s.rang} de la carte en conflit, non appliquée : {s.motif}")
    metiers = {m.cle(): m for m in carte.metiers}
    sous = {k: (m, sm) for m in carte.metiers for k, sm in zip(m.cles_sous_marches(), m.sous_marches)}
    elements = {e.cle(): e for e in carte.elements}

    def statut_de(cle: tuple[str, str], parent: C.Ligne | None) -> str:
        base = (cle[0], cle[1].split("#")[0]) if "#" in cle[1] else cle
        if base in metiers:
            return metiers[base].statut
        if base in sous:
            return sous[base][0].statut
        if base in elements:
            return elements[base].statut
        if parent is not None:
            signaux.append(f"ligne « {cle} » : inconnue de la carte (créée par une correction), statut de sa "
                           f"ligne parente « {parent.nom} »")
            return parent.statut
        signaux.append(f"ligne « {cle} » : inconnue de la carte, au premier niveau — statut « vendu » par défaut")
        return m6.VENDU

    lignes: list[C.Ligne] = []
    pile: list[C.Ligne] = []
    for r in rangs:
        while pile and pile[-1].niveau >= r.niveau:
            pile.pop()
        parent = pile[-1] if pile else None
        statut = statut_de(r.cle, parent)
        membre = ""
        if r.cle in metiers and len(metiers[r.cle].segments) == 1:
            membre = metiers[r.cle].segments[0]
        elif r.cle in metiers and len(metiers[r.cle].segments) > 1:
            membre = "+".join(metiers[r.cle].segments)
        rappels: tuple[str, ...] = ()
        if r.cle in metiers:
            rappels = tuple(e.nom for e in carte.elements if e.traitement == m6.DANS_SON_METIER
                            and _cle_metier(e.metier) == r.cle)
        ligne = C.Ligne(cle=r.cle, nom=r.nom, niveau=r.niveau, parent=parent.cle if parent else None,
                        genre=C.REVENU, statut=statut, methodes=(methode_de_depart(ref, statut, specialite),),
                        membre=membre, rappels=rappels)
        lignes.append(ligne)
        pile.append(ligne)
    # Les plateformes : une ligne par métier qui en a (sans chiffre d'affaires, elles portent une dépense).
    out: list[C.Ligne] = []
    for i, x in enumerate(lignes):
        out.append(x)
        fin_bloc = i + 1 == len(lignes) or lignes[i + 1].niveau == 0
        if not fin_bloc:
            continue
        tete = next(y for y in reversed(lignes[:i + 1]) if y.niveau == 0)
        plateformes = tuple(e.nom + (f" × {e.marche}" if e.marche else "") for e in carte.elements
                            if e.traitement == m6.EN_PLATEFORME and _cle_metier(e.metier) == tete.cle)
        if plateformes:
            out.append(C.Ligne(cle=(tete.cle[0], "#plateformes"), nom=f"programmes précoces et plateforme de "
                               f"« {tete.nom} »", niveau=1, parent=tete.cle, genre=C.REVENU, statut=m6.PLATEFORME,
                               methodes=(methode_de_depart(ref, m6.PLATEFORME, specialite),), rappels=plateformes))
    # Une ligne qui a des sous-lignes est leur somme.
    parents = {x.parent for x in out if x.parent is not None}
    out = [C.Ligne(**{**x.__dict__, "methodes": (methode(ref, "somme_des_sous_lignes"),)}) if x.cle in parents
           else x for x in out]
    ecartes = [(e.nom + (f" × {e.marche}" if e.marche else ""), e.motif or e.traitement or "sans métier")
               for e in carte.elements if e.traitement not in m6.TRAITEMENTS or e.traitement == m6.FONDU]
    return out, ecartes, signaux


# ── Les cases de base ───────────────────────────────────────────────────────────────────────────────

class _Publie:
    """Les montants publiés du chiffre d'affaires par (membre, période), et les enfants publiés d'un membre."""

    def __init__(self, comptes: m4.Comptes | None):
        self.val: dict[tuple[str, str], tuple[float, Mapping[str, Any]]] = {}
        # publié dans l'ANCIEN découpage (réouverture du 2026-12-20) : lu seulement pour le même membre que la ligne,
        # quand le découpage retenu n'a rien à cette période (jamais réparti, jamais sommé sur des noms)
        self.ant: dict[tuple[str, str], tuple[float, Mapping[str, Any]]] = {}
        self.enfants: dict[str, list[tuple[str, str]]] = {}
        self.axes: dict[str, str] = {}
        v = comptes.ventilation if comptes is not None else None
        for c in (v.cellules if v else ()):
            if c.ligne == "chiffre_affaires" and c.origine == "anterieur":
                self.ant.setdefault((c.membre, c.periode), (float(c.valeur), {
                    "document": c.document, "depot": c.depot, "concept": c.concept, "periode": c.periode,
                    "membre": c.membre, "libelle": c.libelle, "origine": c.origine}))
            if c.ligne != "chiffre_affaires" or c.origine not in ("publie", "passage", "refait"):
                continue
            self.val.setdefault((c.membre, c.periode), (float(c.valeur), {
                "document": c.document, "depot": c.depot, "concept": c.concept, "periode": c.periode,
                "membre": c.membre, "libelle": c.libelle, "origine": c.origine}))
            self.axes.setdefault(c.membre, c.axe)
            if c.parent and (c.membre, c.libelle) not in self.enfants.setdefault(c.parent, []):
                self.enfants[c.parent].append((c.membre, c.libelle))

    def montant(self, membre: str, col: C.Colonne) -> tuple[float, tuple[Mapping[str, Any], ...], str] | None:
        """Le montant d'un membre (ou d'une somme de membres « a+b ») dans une colonne publiée."""
        total, pieces = 0.0, []
        origine = C.PUBLIE
        for mb in membre.split("+"):
            if " − " in col.periode_m4:
                a, b = col.periode_m4.split(" − ")
                x, y = self.val.get((mb, a)), self.val.get((mb, b))
                if x is None or y is None:
                    return None
                total += x[0] - y[0]
                pieces += [x[1], y[1]]
                origine = C.DIFFERENCE_DE_CUMULS
            else:
                x = self.val.get((mb, col.periode_m4))
                if x is None and "+" not in membre:
                    x = self.ant.get((mb, col.periode_m4))
                if x is None:
                    return None
                total += x[0]
                pieces.append(x[1])
        return total, tuple(pieces), origine

    def pont(self, col: C.Colonne, axe_retenu: str) -> list[C.Pont]:
        """Les autres découpages publiés dans la colonne (premier niveau), quand le retenu ne l'est pas."""
        par_axe: dict[str, list[tuple[str, str, float]]] = {}
        for (mb, per), (val, piece) in self.val.items():
            if per != col.periode_m4 or self.axes.get(mb) == axe_retenu:
                continue
            if any(mb in [e for e, _ in xs] for p, xs in self.enfants.items() if p in self.axes):
                continue
            par_axe.setdefault(self.axes.get(mb, ""), []).append((mb, str(piece.get("libelle", mb)), val))
        return [C.Pont(colonne=col.id, axe=a, montants=tuple(sorted(xs))) for a, xs in sorted(par_axe.items())]


def relier(lignes: Sequence[C.Ligne], carte: m6.Carte, comptes: m4.Comptes | None) -> list[C.Ligne]:
    """Inscrit sur chaque sous-marché le membre publié qui le porte : un enfant publié du membre de son métier, que
    le nom du sous-marché désigne (règle de noms de la carte : même forme ou sigle) ; sinon rien."""
    P = _Publie(comptes)
    sous = {k: sm for m in carte.metiers for k, sm in zip(m.cles_sous_marches(), m.sous_marches)}
    par_cle = {x.cle: x for x in lignes}
    out = []
    for x in lignes:
        parent = par_cle.get(x.parent) if x.parent else None
        if not x.membre and parent is not None and parent.membre and "+" not in parent.membre and x.cle in sous:
            mb = m6.membre_du_nom(sous[x.cle].nom, P.enfants.get(parent.membre, []))
            if mb:
                x = C.Ligne(**{**x.__dict__, "membre": mb})
        par_cle[x.cle] = x
        out.append(x)
    return out


def _cases_de_base(lignes: Sequence[C.Ligne], carte: m6.Carte, cols: Sequence[C.Colonne], comptes: m4.Comptes,
                   ref: Mapping[str, Any]) -> tuple[list[C.Case], list[C.Raccord], list[C.Contrainte],
                                                    list[C.Pont], list[str]]:
    var = str(ref["variable_de_base"])
    vendent = set(ref["statuts_qui_vendent"])
    P = _Publie(comptes)
    totaux = _totaux(comptes)
    enfants_de: dict[tuple[str, str] | None, list[C.Ligne]] = {}
    for x in lignes:
        enfants_de.setdefault(x.parent, []).append(x)
    cases: list[C.Case] = []
    raccords: list[C.Raccord] = []
    contraintes: list[C.Contrainte] = []
    ponts: list[C.Pont] = []
    signaux: list[str] = []
    axe_retenu = next((P.axes.get(x.membre.split("+")[0], "") for x in lignes if x.membre and x.niveau == 0), "")
    membres = {x.cle: x.membre for x in lignes}

    def poser(col: C.Colonne, parent: C.Ligne | None, valeur_parent: float | None) -> None:
        enfants = enfants_de.get(parent.cle if parent else None, [])
        connus: dict[tuple[str, str], float] = {}
        inconnus: list[C.Ligne] = []
        for x in enfants:
            lu = P.montant(membres[x.cle], col) if membres[x.cle] else None
            if lu is not None:
                v, pieces, origine = lu
                formule = "cumul publié − cumul publié précédent" if origine == C.DIFFERENCE_DE_CUMULS else ""
                if any(p.get("origine") == "anterieur" for p in pieces):
                    formule = "publié dans l'ancien découpage, même membre : le découpage retenu n'existe pas à cette période"
                if any(p.get("origine") == "refait" for p in pieces):
                    formule = "; ".join(x for x in (formule, "période refaite par la société : cumul − trimestre "
                                                    "seul du même rapport, qui remplace la version antérieure") if x)
                cases.append(C.Case(x.cle, var, col.id, origine, v, v, v, pieces, formule))
                connus[x.cle] = v
            elif x.statut not in vendent:
                cases.append(C.Case(x.cle, var, col.id, C.PAS_ENCORE_VENDU, 0.0, 0.0, 0.0,
                                    formule=f"zéro : statut « {x.statut} »"))
                connus[x.cle] = 0.0
            else:
                inconnus.append(x)
        somme = sum(connus.values())
        reste = None if valeur_parent is None else valeur_parent - somme
        if len(inconnus) == 1 and reste is not None:
            x = inconnus[0]
            cases.append(C.Case(x.cle, var, col.id, C.PAR_DIFFERENCE, reste, reste, reste,
                                formule=("total publié" if parent is None else f"« {parent.nom} »")
                                + " − lignes publiées ou à zéro : seule ligne qui vend"))
            connus[x.cle] = reste
            inconnus = []
            reste = 0.0
        for x in inconnus:
            cases.append(C.Case(x.cle, var, col.id, C.PART_A_ESTIMER,
                                formule="part non publiée : à estimer, sous la contrainte de la somme"))
        if inconnus:
            contraintes.append(C.Contrainte(colonne=col.id, parent=parent.cle if parent else None,
                                            parts=tuple(x.cle for x in inconnus), montant=reste))
        if parent is None:
            total = valeur_parent
            if total is None:
                raccords.append(C.Raccord(col.id, None, somme, 0.0, C.PAS_DE_TOTAL))
            elif inconnus:
                raccords.append(C.Raccord(col.id, total, somme, total - somme, C.RESTE_A_REPARTIR,
                                          f"{len(inconnus)} part(s) à estimer portent le reste"))
            else:
                ecart = total - sum(connus.values())
                raccords.append(C.Raccord(col.id, total, sum(connus.values()), ecart,
                                          C.BOUCLE if abs(ecart) < 0.5 else C.ECART,
                                          "" if abs(ecart) < 0.5 else f"écart de {ecart:,.0f} entre la somme des "
                                          "lignes publiées et le total publié"))
        for x in enfants:
            if x.cle in {y.parent for y in lignes}:
                poser(col, x, connus.get(x.cle))

    for col in cols:
        if col.genre == C.EXERCICE or " − " not in col.periode_m4:
            t = totaux.get(col.periode_m4)
            total = t[0] if t else None
        else:
            a, b = col.periode_m4.split(" − ")
            total = totaux[a][0] - totaux[b][0] if a in totaux and b in totaux else None
        poser(col, None, total)
        if axe_retenu and any(P.montant(membres[x.cle], col) is None for x in lignes
                              if x.niveau == 0 and membres[x.cle]):
            ponts += P.pont(col, axe_retenu)
    return cases, raccords, contraintes, ponts, signaux


def approximer(lignes: Sequence[C.Ligne], cases: Sequence[C.Case], cols: Sequence[C.Colonne],
               ref: Mapping[str, Any]) -> tuple[list[C.Ligne], list[str]]:
    """Arbitrage du 2026-12-21 : une ligne qui vend sans aucun chiffre publié à sa maille (toutes ses cases de base
    sont des parts à estimer — son marché est réputé introuvable) prend la méthode d'approximation de départ du
    référentiel, sauf si un kit lui en donne une. Une ligne somme de ses sous-lignes n'est jamais concernée."""
    a = ref["methode_de_depart"].get("approximation_de_depart")
    if not a or not cols:
        return list(lignes), []
    var = str(ref["variable_de_base"])
    ids = {c.id for c in cols}
    origines: dict[tuple[str, str], set[str]] = {}
    for c in cases:
        if c.variable == var and c.colonne in ids:
            origines.setdefault(c.ligne, set()).add(c.origine)
    out, signaux = [], []
    for x in lignes:
        if (x.genre == C.REVENU and x.methode.origine == "gabarit" and x.methode.id != "somme_des_sous_lignes"
                and origines.get(x.cle) == {C.PART_A_ESTIMER}):
            m = methode(ref, a, motif="aucun chiffre publié à la maille de la ligne : son marché est reconstruit "
                                      "depuis des grandeurs observables")
            x = C.Ligne(**{**x.__dict__, "methodes": (m,)})
        out.append(x)
    return out, signaux


# ── Les hypothèses à remplir ────────────────────────────────────────────────────────────────────────

def cases_de_methode(cle: tuple[str, str], m: C.Methode, proj: Sequence[C.Colonne], ref: Mapping[str, Any]
                     ) -> list[C.Case]:
    """Les hypothèses vides d'une méthode pour une ligne : un moteur annuel a une case par année détaillée ; une
    variable de convergence (ou sans période) une case sans colonne. Détenteur unique (lignes, coûts, gestes)."""
    detail = [c.id for c in proj if c.etage == C.DETAILLE]
    out: list[C.Case] = []
    for v in list(m.moteurs) + list(m.convergence):
        per = ref["variables"][v]["periode"]
        for col in (detail if per == "exercice" and v not in m.convergence else [""]):
            out.append(C.Case(cle, v, col, C.VIDE))
    return out


def _hypotheses(lignes: Sequence[C.Ligne], proj: Sequence[C.Colonne], ref: Mapping[str, Any]) -> list[C.Case]:
    out: list[C.Case] = []
    for x in lignes:
        out += cases_de_methode(x.cle, x.methode, proj, ref)
    return out


def valeur_des_comptes(comptes: m4.Comptes, ligne: str, periode: str) -> tuple[float, tuple[Mapping[str, Any], ...]] | None:
    """Une ligne des comptes de M4 à une période : sa valeur et ses pièces ; « compté zéro » par M4 vaut zéro (une
    valeur mesurée, #47) ; absente ou non relevée : None."""
    c = comptes.case(ligne, periode)
    if c is None:
        return None
    if c.valeur is not None:
        return float(c.valeur), tuple(dict(o) for o in c.origines)
    if c.etat == "compte_zero":
        return 0.0, ({"ligne": ligne, "periode": periode, "etat": "compte_zero"},)
    return None


def _instant(exercice: str) -> str:
    return "B" + exercice[2:]


def _ratio_de(comptes: m4.Comptes, spec: Mapping[str, Any], e: str, den_id: str
              ) -> tuple[float | None, float | None, tuple[Mapping[str, Any], ...], list[str]]:
    """(numérateur, dénominateur, pièces, termes absents) d'une ligne de la société à l'exercice `e`. Un seul terme :
    sa valeur absolue (les comptes publient les charges avec des signes variables) ; plusieurs : « -x » se soustrait."""
    termes = list(spec.get("numerateur", [spec["id"]]))
    per = _instant(e) if spec.get("instant") else e
    num, pieces, absents = 0.0, [], []
    for t in termes:
        signe, nom = (-1.0, t[1:]) if t.startswith("-") else (1.0, t)
        lu = valeur_des_comptes(comptes, nom, per)
        if lu is None:
            absents.append(nom)
            continue
        num += signe * (abs(lu[0]) if len(termes) == 1 else lu[0])
        pieces += list(lu[1])
    d = valeur_des_comptes(comptes, den_id, e)
    if d is not None:
        pieces += list(d[1])
    return (None if absents else num), (None if d is None else d[0]), tuple(pieces), absents


def _jamais_depose(comptes: m4.Comptes, spec: Mapping[str, Any]) -> bool:
    """Une charge que la société n'a JAMAIS déposée sous un nom reconnu. « Compté zéro » ne vaut que dans les équations des comptes, où le reste la porte ; ailleurs, elle est inconnue
    (constaté le 2026-12-25 : les amortissements d'un groupe industriel lus à 0 %, donc prévus à 0 %). Un coût qui naît avec les ventes est vraiment nul avant elles."""
    if len(spec.get("numerateur", [spec["id"]])) != 1 or spec.get("suit_les_ventes"):
        return False
    etats = {c.etat for c in comptes.cases if c.ligne == spec.get("numerateur", [spec["id"]])[0] and _EXERCICE.match(c.periode)}
    return etats == {"compte_zero"}


def _couts(comptes: m4.Comptes, base: C.Colonne, proj: Sequence[C.Colonne], ref: Mapping[str, Any]
           ) -> tuple[list[C.Ligne], list[C.Case], list[str]]:
    """Les lignes de la société (coûts, impôt, besoin en fonds de roulement…). Chacune est un ratio des comptes de
    M4 (référentiel, section `couts`) ; méthode de départ : la sienne (défaut : part du chiffre d'affaires), mais
    quand le dénominateur est nul ou négatif au dernier exercice, ou le ratio au-delà du seuil (une société qui vend
    peu ou rien), un ratio n'a pas de sens et la méthode de départ est le montant annuel, motivée. L'historique suit
    la méthode retenue. Une ligne qui n'existe que parce qu'on vend (`suit_les_ventes`) reste une part des ventes : son
    montant passé, nul faute de ventes, ne dit rien du premier exercice de vente et ne se montre pas (constaté le
    2026-12-24 : un coût des ventes « nul » lu dans l'historique d'une société à la veille de son lancement)."""
    k = ref["couts"]
    exercices = sorted({c.periode for c in comptes.cases if _EXERCICE.match(c.periode)})
    exercices = [e for e in exercices if e <= base.periode_m4][-int(k["exercices_d_historique"]):]
    lignes, cases, signaux = [], [], []
    for spec in k["lignes"]:
        cle = ("#couts", spec["id"])
        den_id = str(spec.get("denominateur", k["denominateur"]))
        mid_ratio = str(spec.get("methode", "part_du_chiffre_affaires"))
        genre = str(spec.get("genre", C.COUT))
        num, den, _, _ = _ratio_de(comptes, spec, base.periode_m4, den_id)
        inconnu = _jamais_depose(comptes, spec)
        if inconnu:
            num = None
        en_ratio = den is not None and den > 0 and (inconnu or num is not None and abs(num) / den <= float(k["part_au_plus"]))
        suit = bool(spec.get("suit_les_ventes")) and not en_ratio
        if inconnu:
            signaux.append(f"« {spec['libelle']} » : aucun exercice ne le porte sous un nom que la reconstitution reconnaît ; inconnu, pas nul : à estimer sans historique")
        mid = mid_ratio if en_ratio or suit else "montant_annuel"
        motif = "" if en_ratio else (f"dernier exercice : {den_id} nul, négatif ou non relevé, ou ratio au-delà de "
                                     f"{float(k['part_au_plus']):.0%}"
                                     + (" ; ce coût naît avec les ventes : il reste une part, sans historique qui vaille"
                                        if suit else ""))
        lignes.append(C.Ligne(cle=cle, nom=str(spec["libelle"]), niveau=0, parent=None, genre=genre, statut="",
                              methodes=(methode_de_cout(ref, mid, str(spec["libelle"]), motif=motif),),
                              montant_de_base=None if num is None else abs(num)))
        methode_ = lignes[-1].methode
        var = ref["methodes_des_couts"][mid]["moteurs"][0]
        for e in exercices:
            if suit or inconnu:
                continue        # une case vide serait commandée : un exercice clos ne s'estime pas
            n, d, pieces, absents = _ratio_de(comptes, spec, e, den_id)
            if n is None or (en_ratio and (d is None or not d > 0)):
                manque = ", ".join(absents) or den_id
                cases.append(C.Case(cle, var, e, C.VIDE, formule=f"non calculable : {manque} non relevé dans les "
                                                                  "comptes, ou dénominateur nul ou négatif"))
                signaux.append(f"« {spec['libelle']} » {e} : non calculable ({manque})")
                continue
            r = n / d if en_ratio else n
            termes = " ".join(spec.get("numerateur", [spec["id"]]))
            cases.append(C.Case(cle, var, e, C.CALCULE, r, r, r, pieces,
                                formule=(f"({termes}) / {den_id} (comptes)" if en_ratio else f"{termes} (comptes)")
                                + (" — postes de bilan à la clôture" if spec.get("instant") else "")))
        cases += cases_de_methode(cle, methode_, proj, ref)
    return lignes, cases, signaux


def _methode_fixe(id_: str, libelle: str, moteurs: Sequence[str], formule: str) -> C.Methode:
    """Une méthode propre aux lignes de la situation financière : aucune autre ne la remplace par un geste."""
    return C.Methode(id=id_, libelle=libelle, moteurs=tuple(moteurs), formule=formule)


def _situation(comptes: m4.Comptes, cols: Sequence[C.Colonne], proj: Sequence[C.Colonne], ref: Mapping[str, Any],
               consensus: C.ConsensusLu | None = None) -> tuple[list[C.Ligne], list[C.Case], list[str]]:
    """La situation financière (arbitrage du 2026-12-21) : trésorerie nette au dernier bilan et, si la société
    consomme sa trésorerie, ses mois de survie ; les actions (émissions nettes passées, nombre d'actions, dilution à
    venir) ; le flux de trésorerie disponible ; les repères de l'année 1 (prévision de la direction, consensus)."""
    sf = ref["situation_financiere"]
    detail = [c.id for c in proj if c.etage == C.DETAILLE]
    lignes, cases, signaux = [], [], []
    exercices = sorted({c.periode for c in comptes.cases if _EXERCICE.match(c.periode)})
    exercices = [e for e in exercices if e <= cols[0].periode_m4][-int(ref["couts"]["exercices_d_historique"]):]
    # Trésorerie nette au dernier bilan publié (colonne dont la fin est la date du bilan, sinon sans colonne).
    bilans = sorted({c.periode for c in comptes.cases if c.periode.startswith("B")})
    cle_t = ("#societe", "tresorerie")
    lignes.append(C.Ligne(cle=cle_t, nom="trésorerie et financement", niveau=0, parent=None, genre=C.SOCIETE,
                          statut="", methodes=(_methode_fixe(
                              "situation_de_tresorerie", "trésorerie nette et mois de survie", (),
                              "liquidités − dettes financières au dernier bilan ; mois de survie = liquidités ÷ "
                              "consommation mensuelle du dernier exercice"),)))
    if bilans:
        b = bilans[-1]
        col = next((c.id for c in cols if c.fin == b[1:]), "")
        liq, det, pieces, absents = 0.0, 0.0, [], []
        for nom in sf["liquidites"] + sf["dettes"]:
            lu = valeur_des_comptes(comptes, nom, b)
            if lu is None:
                absents.append(nom)
                continue
            if nom in sf["liquidites"]:
                liq += abs(lu[0])
            else:
                det += abs(lu[0])
            pieces += list(lu[1])
        if valeur_des_comptes(comptes, sf["liquidites"][0], b) is None:
            cases.append(C.Case(cle_t, "tresorerie_nette", col, C.VIDE,
                                formule=f"trésorerie non relevée au bilan du {b[1:]}"))
            signaux.append(f"trésorerie non relevée au bilan du {b[1:]}")
        else:
            tn = liq - det
            cases.append(C.Case(cle_t, "tresorerie_nette", col, C.CALCULE, tn, tn, tn, tuple(pieces),
                                formule=f"({' + '.join(sf['liquidites'])}) − ({' + '.join(sf['dettes'])}) au bilan "
                                        f"du {b[1:]}" + (f" ; non relevé, compté absent : {', '.join(absents)}"
                                                         if absents else "")))
            fl = valeur_des_comptes(comptes, sf["flux_disponible"], exercices[-1]) if exercices else None
            if fl is not None and fl[0] < 0:
                mois = liq / (-fl[0] / 12)
                cases.append(C.Case(cle_t, "mois_de_survie", col, C.CALCULE, mois, mois, mois,
                                    tuple(pieces) + fl[1], formule=f"liquidités au {b[1:]} ÷ (flux de trésorerie "
                                                                   f"disponible de {exercices[-1]} ÷ 12)"))
    else:
        cases.append(C.Case(cle_t, "tresorerie_nette", "", C.VIDE, formule="aucun bilan dans les comptes"))
        signaux.append("aucun bilan dans les comptes : trésorerie nette non calculable")
    # Les actions.
    cle_a = ("#societe", "actions")
    lignes.append(C.Ligne(cle=cle_a, nom="actions et dilution", niveau=0, parent=None, genre=C.SOCIETE, statut="",
                          methodes=(_methode_fixe("actions_et_dilution", "nombre d'actions et dilution nette",
                                                  ("nombre_d_actions", "dilution_nette"),
                                                  "actions à venir = actions diluées × (1 + dilution nette), année "
                                                  "par année"),)))
    for e in exercices:
        em = valeur_des_comptes(comptes, sf["emissions"], e)
        ra = valeur_des_comptes(comptes, sf["rachats"], e)
        if em is None and ra is None:
            cases.append(C.Case(cle_a, "emissions_nettes_d_actions", e, C.VIDE,
                                formule="émissions et rachats d'actions non relevés dans les comptes"))
            continue
        n = abs(em[0] if em else 0.0) - abs(ra[0] if ra else 0.0)
        cases.append(C.Case(cle_a, "emissions_nettes_d_actions", e, C.CALCULE, n, n, n,
                            (em[1] if em else ()) + (ra[1] if ra else ()),
                            formule=f"{sf['emissions']} − {sf['rachats']} (comptes)"
                                    + ("" if em and ra else " ; un des deux non relevé, compté absent")))
    cases += _nombre_d_actions(comptes, exercices, sf, cle_a)
    cases += [C.Case(cle_a, "dilution_nette", col, C.VIDE) for col in detail]
    # Le flux de trésorerie disponible : l'historique des comptes, projeté par la formule (rien à remplir ici).
    cle_f = ("#societe", "flux_disponible")
    lignes.append(C.Ligne(cle=cle_f, nom="flux de trésorerie disponible", niveau=0, parent=None, genre=C.SOCIETE,
                          statut="", methodes=(_methode_fixe(
                              "flux_disponible", "flux de trésorerie disponible", (),
                              "résultat d'exploitation × (1 − taux d'impôt) + amortissements − investissements "
                              "corporels − variation du besoin en fonds de roulement"),)))
    for e in exercices:
        fl = valeur_des_comptes(comptes, sf["flux_disponible"], e)
        if fl is None:
            cases.append(C.Case(cle_f, "flux_de_tresorerie_disponible", e, C.VIDE,
                                formule="non relevé dans les comptes"))
        else:
            cases.append(C.Case(cle_f, "flux_de_tresorerie_disponible", e, C.CALCULE, fl[0], fl[0], fl[0], fl[1],
                                formule=f"{sf['flux_disponible']} (comptes)"))
    # Les repères de l'année 1.
    cle_r = ("#societe", "reperes")
    lignes.append(C.Ligne(cle=cle_r, nom="repères de l'année 1", niveau=0, parent=None, genre=C.SOCIETE, statut="",
                          methodes=(_methode_fixe("reperes", "prévision de la direction et consensus des analystes",
                                                  ("prevision_de_la_direction", "consensus_des_analystes"),
                                                  "repères : la projection de l'année 1 se confronte à la prévision "
                                                  "publiée et au consensus ; l'écart se justifie"),)))
    cases.append(C.Case(cle_r, "prevision_de_la_direction", "", C.VIDE))
    cases += cases_du_consensus(cle_r, proj[:int(ref["reperes"]["annees_du_consensus"])], consensus, ref)
    return lignes, cases, signaux


def cases_du_consensus(cle_r: tuple[str, str], annees: Sequence[C.Colonne], consensus: C.ConsensusLu | None,
                       ref: Mapping[str, Any]) -> list[C.Case]:
    """Le consensus des analystes (lot 7, arbitrage du 2026-12-21), lu par le code dans le document de M2 selon les
    champs de son adaptateur au référentiel. *Ce que ferait un vrai fonds* : il confronte son année 1 au consensus
    d'un fournisseur, daté, avec le nombre d'analystes et la fourchette. Une année reçoit l'exercice du consensus dont
    la clôture tombe à moins de `ecart_de_cloture_jours` de la sienne (jamais un exercice voisin pris pour elle) ;
    bas / central / haut = plus basse / moyenne / plus haute. Sans document, document d'un adaptateur que le référentiel
    ne sait pas lire, ou exercice absent : la case reste vide et DIT pourquoi."""
    rp = ref["reperes"]
    vide = lambda col, pourquoi: C.Case(cle_r, "consensus_des_analystes", col.id, C.VIDE, formule=pourquoi)
    if consensus is None or not consensus.empreinte:
        pourquoi = (consensus.manque if consensus is not None and consensus.manque else "consensus pas encore collecté")
        return [vide(c, f"aucun consensus : {pourquoi}") for c in annees]
    champs = rp["lecture_du_consensus"].get(consensus.adaptateur)
    if champs is None:
        return [vide(c, f"consensus rangé ({consensus.adresse}), chiffre à relever : ce document ne se lit pas par le "
                        "code") for c in annees]
    try:
        donnees = json.loads(consensus.contenu)
    except ValueError as exc:
        return [vide(c, f"consensus illisible ({exc})") for c in annees]
    exercices = []
    for e in donnees if isinstance(donnees, list) else ():
        try:
            fin = _jour(str(e[champs["exercice"]]))
            valeurs = tuple(float(e[champs[k]]) for k in ("bas", "central", "haut"))
            n = int(e.get(champs["analystes"]) or 0)
        except (KeyError, TypeError, ValueError):
            continue
        if all(math.isfinite(v) for v in valeurs) and valeurs[0] <= valeurs[1] <= valeurs[2]:
            exercices.append((fin, valeurs, n))
    ecart = int(rp["ecart_de_cloture_jours"])
    out = []
    for col in annees:
        fin_col = _jour(col.fin)
        proches = sorted((abs((fin - fin_col).days), fin, v, n) for fin, v, n in exercices
                         if abs((fin - fin_col).days) <= ecart)
        if not proches:
            out.append(vide(col, "le consensus ne porte pas d'exercice clos vers le " + col.fin))
            continue
        _, fin, (bas, central, haut), n = proches[0]
        piece = {"document": consensus.empreinte, "adresse": consensus.adresse, "releve_le": consensus.collecte_le,
                 "exercice_clos_le": fin.isoformat(), "analystes": n, "mention": consensus.mention}
        out.append(C.Case(cle_r, "consensus_des_analystes", col.id, C.PREVU_PAR_UN_TIERS, bas, central, haut, (piece,),
                          formule=f"moyenne de {n} analyste(s) pour l'exercice clos le {fin.isoformat()} ; bas = la "
                                  f"prévision la plus basse, haut = la plus haute ; relevé le {consensus.collecte_le}"))
    return out


def _nombre_d_actions(comptes: m4.Comptes, exercices: Sequence[str], sf: Mapping[str, Any],
                      cle_a: tuple[str, str]) -> list[C.Case]:
    """Le nombre d'actions (arbitrage du 2026-12-21, M7 lot 6) : le plus grand du dilué moyen du dernier trimestre et des
    actions en circulation au dernier bilan, si ce bilan est à la même date ou plus récent — une société en perte ne
    compte pas ses options dans le dilué (RVMD : 214,9 M moyens, 216,3 M en circulation) ; l'autre chiffre est nommé
    dans la formule, avec la date (grandeur sans période : hors colonne). Puis la dilution PASSÉE, exercice sur exercice, sur le dilué moyen (les divisions d'actions déjà
    ramenées à la base d'aujourd'hui par M4) : le repère de l'hypothèse « dilution nette » à venir, qui reste à remplir."""
    out: list[C.Case] = []
    douze = sorted((p for p in comptes.periodes if p.nature == "douze_mois"), key=lambda p: p.fin)
    flux = [p.id for p in douze[-1:]] or list(exercices[-1:])
    dil = next(((per, v) for per in flux if (v := valeur_des_comptes(comptes, sf["actions_diluees"], per))), None)
    bilans = sorted((p for p in comptes.periodes if p.cadrage == "instant"), key=lambda p: p.fin, reverse=True)
    circ = next(((p, v) for p in bilans if (v := valeur_des_comptes(comptes, sf["actions_en_circulation"], p.id))), None)
    fin_de = {p.id: p.fin for p in comptes.periodes}
    fin_dil = fin_de.get(dil[0], "") if dil else ""
    candidats = []
    if dil:
        candidats.append((dil[1][0], f"nombre moyen d'actions diluées au {fin_dil} ({sf['actions_diluees']})", dil[1][1]))
    if circ and (not dil or circ[0].fin >= fin_dil):
        candidats.append((circ[1][0], f"actions en circulation au {circ[0].fin} ({sf['actions_en_circulation']})",
                          circ[1][1]))
    if not candidats:
        out.append(C.Case(cle_a, "nombre_d_actions", "", C.VIDE,
                          formule="ni nombre moyen d'actions diluées ni actions en circulation dans les comptes"))
    else:
        v, lib, pieces = max(candidats, key=lambda x: x[0])
        autres = [f"{x[1]} : {x[0] / 1e6:,.1f} M".replace(",", " ") for x in candidats if x[1] != lib]
        ecarte = (f" ; actions en circulation au {circ[0].fin} écartées (bilan antérieur au {fin_dil})"
                  if circ and dil and circ[0].fin < fin_dil else "")
        out.append(C.Case(cle_a, "nombre_d_actions", "", C.CALCULE, v, v, v, tuple(pieces),
                          formule=f"le plus grand : {lib}" + (f" ; l'autre : {'; '.join(autres)}" if autres else "")
                                  + ecarte))
    for prec, e in zip(exercices, exercices[1:]):
        a, b = valeur_des_comptes(comptes, sf["actions_diluees"], prec), valeur_des_comptes(comptes, sf["actions_diluees"], e)
        if a and b and a[0] > 0:
            d = b[0] / a[0] - 1.0
            out.append(C.Case(cle_a, "dilution_nette", e, C.CALCULE, d, d, d, a[1] + b[1],
                              formule=f"{sf['actions_diluees']} {e} ÷ {prec} − 1 (comptes ; dilution passée)"))
    return out


def methode_de_cout(ref: Mapping[str, Any], mid: str, libelle_ligne: str, origine: str = "gabarit", motif: str = ""
                    ) -> C.Methode:
    m = ref["methodes_des_couts"][mid]
    return C.Methode(id=mid, libelle=str(m["libelle"]), moteurs=tuple(m["moteurs"]),
                     formule=f"{libelle_ligne} : {m['formule']}", convergence=tuple(m["convergence"]),
                     origine=origine, motif=motif)


def _commande(lignes: Sequence[C.Ligne], cases: Sequence[C.Case], cols: Sequence[C.Colonne], carte: m6.Carte,
              ref: Mapping[str, Any], raccords: Sequence[C.Raccord]) -> list[C.Commande]:
    debats: dict[tuple[str, str], list[str]] = {}
    for d in carte.debats:
        for k in d.lignes:
            debats.setdefault(k, []).append(d.question)
    return commande(lignes, cases, cols, {k: tuple(v) for k, v in debats.items()}, ref, raccords)


def commande(lignes: Sequence[C.Ligne], cases: Sequence[C.Case], cols: Sequence[C.Colonne],
             debats: Mapping[tuple[str, str], Sequence[str]], ref: Mapping[str, Any], raccords: Sequence[C.Raccord],
             hors: frozenset = frozenset()) -> list[C.Commande]:
    """Les hypothèses à remplir par M8, triées par poids. Une ligne de revenu pèse sa part du chiffre d'affaires de la
    dernière colonne publiée (une part à estimer : celle de son parent, « au plus ») ; une ligne qui ne vend pas
    encore n'a pas de poids tant que ses ventes au pic sont vides. Une ligne de coûts pèse son montant du dernier
    exercice rapporté au plus grand du chiffre d'affaires et du total des coûts."""
    var_base = str(ref["variable_de_base"])
    derniere = cols[-1].id if cols else ""
    par_cle = {x.cle: x for x in lignes}
    base = {c.ligne: c for c in cases if c.colonne == derniere and c.variable == var_base}
    total = next((r.total for r in raccords if r.colonne == derniere and r.total), 0.0)
    ca_ex = next((r.total for r in raccords if cols and r.colonne == cols[0].id and r.total is not None), 0.0)
    montants = {x.cle: x.montant_de_base for x in lignes if x.montant_de_base is not None}
    echelle = max(ca_ex, sum(m for k, m in montants.items() if par_cle[k].genre == C.COUT))
    seuil = float(ref["triangulation"]["poids_min"])

    def poids(cle: tuple[str, str]) -> tuple[float | None, bool]:
        x = par_cle.get(cle)
        if x is None:
            return None, False
        if cle == ("#societe", "reperes"):
            return 1.0, False     # les repères portent sur tout le chiffre d'affaires
        if x.genre in (C.COUT, C.SOCIETE):
            return (montants[cle] / echelle, False) if cle in montants and echelle else (None, False)
        c = base.get(cle)
        if c is not None and c.origine == C.PAS_ENCORE_VENDU:
            return None, False
        if c is not None and c.central is not None and total:
            return c.central / total, False
        if c is not None and c.origine == C.PART_A_ESTIMER and x.parent is not None:
            p, _ = poids(x.parent)
            return p, True
        return None, False

    groupes: dict[tuple[tuple[str, str], str], list[str]] = {}
    for c in cases:
        if c.origine in (C.VIDE, C.PART_A_ESTIMER) and (c.ligne, c.variable) not in hors:
            groupes.setdefault((c.ligne, c.variable), []).append(c.colonne)
    out = []
    for (cle, var), colonnes in groupes.items():
        p, au_plus = poids(cle)
        out.append(C.Commande(ligne=cle, variable=var, colonnes=tuple(colonnes), poids=p, au_plus=au_plus,
                              debats=tuple(debats.get(cle, ())),
                              trianguler=p is not None and p >= seuil and cle != ("#societe", "reperes")))
    out.sort(key=lambda c: (-(c.poids if c.poids is not None else -1.0), -len(c.debats), c.ligne, c.variable))
    return out


# ── Le classeur ─────────────────────────────────────────────────────────────────────────────────────

def etablir(carte: m6.Carte, gestes: Sequence[m6.Geste], comptes: m4.Comptes | None, *, specialite: str = "",
            ref: Mapping[str, Any] | None = None, consensus: C.ConsensusLu | None = None) -> C.Classeur:
    if ref is None:
        ref = referentiel()
    else:
        valider(ref)
    lignes, ecartes, signaux = _lignes(carte, gestes, ref, specialite)
    lignes = relier(lignes, carte, comptes)
    cols, s2 = colonnes_publiees(comptes, ref)
    signaux += s2
    cases: list[C.Case] = []
    raccords, contraintes, ponts = [], [], []
    etat, raison = C.ETABLI, ""
    proj: list[C.Colonne] = []
    if not cols:
        etat = C.PAS_DE_BASE
        manques = [m.libelle for m in (comptes.manques if comptes else ())]
        raison = "aucune colonne publiée : " + "; ".join(s2 + manques)
    else:
        proj = colonnes_projetees(cols[0], ref)
        c2, raccords, contraintes, ponts, s3 = _cases_de_base(lignes, carte, cols, comptes, ref)
        cases += c2
        signaux += s3
        lignes, s5 = approximer(lignes, cases, cols, ref)
        signaux += s5
    cases += _hypotheses(lignes, proj, ref)
    if cols:
        lc, cc, s4 = _couts(comptes, cols[0], proj, ref)
        lignes += lc
        cases += cc
        signaux += s4
        ls, cs, s6 = _situation(comptes, cols, proj, ref, consensus)
        lignes += ls
        cases += cs
        signaux += s6
    suivis = [C.Suivi(nom=a.nom, angle=a.angle, parametre=a.parametre, lignes=tuple(a.lignes),
                      piece={"libelle": a.piece.libelle, **dict(a.piece.origines)}) for a in carte.axes]
    return C.Classeur(
        emetteur=carte.emetteur, etat=etat, colonnes=tuple(cols + proj), lignes=tuple(lignes), cases=tuple(cases),
        raccords=tuple(raccords), contraintes=tuple(contraintes), ponts=tuple(ponts), suivis=tuple(suivis),
        commande=tuple(_commande(lignes, cases, cols, carte, ref, raccords)), ecartes=tuple(ecartes), signaux=tuple(signaux),
        raison=raison, carte=empreinte_de_la_carte(carte, gestes), comptes=empreinte_des_comptes(comptes),
        specialite=specialite, version_referentiel=str(ref["version"]), consensus=empreinte_du_consensus(consensus),
        monnaie=comptes.monnaie if comptes is not None else "")


# ── Ce qui fait qu'un classeur est le même (lot 2 : la clé de son rangement) ───────────────────────

def empreinte_de_la_carte(carte: m6.Carte, gestes: Sequence[m6.Geste]) -> str:
    """La carte RETENUE : la carte relevée et vos corrections (ordre compris), par l'empreinte du contrat de M6."""
    return _hache((m6.empreinte(carte), tuple(gestes)))


def empreinte_des_comptes(comptes: m4.Comptes | None) -> str:
    """Les comptes lus, par l'empreinte du contrat de M4 (vide : aucun compte)."""
    return _hache(m4.empreinte(comptes)) if comptes is not None else ""


def empreinte_du_consensus(consensus: C.ConsensusLu | None) -> str:
    """Ce que le classeur a lu du consensus (lot 7) : l'empreinte du document chez M2 ; sans document, la RAISON du
    manque nommée par la collecte (« manque:hors_offre ») — sinon un classeur établi avant la réponse dirait « pas
    encore collecté » pour toujours ; vide tant que rien n'a répondu (la clé d'avant le lot 7)."""
    if consensus is None:
        return ""
    if consensus.empreinte:
        return consensus.empreinte
    raison = consensus.manque.split(" — ")[0].strip()
    return "" if not raison or raison == "pas encore collecté" else f"manque:{raison}"


def cle(carte_: str, comptes_: str, specialite: str, version_referentiel: str, version_contrat: str,
        consensus_: str = "") -> str:
    """La clé de rangement d'un classeur (64 hexadécimaux) : l'empreinte de la carte retenue, celle des comptes, la
    spécialité (son kit de méthodes), les versions du contrat et du référentiel, et le document du consensus lu (lot
    7 : un consensus relevé de nouveau fait un autre classeur). Une seule d'entre elles change : c'est un autre
    classeur ; aucune : c'est le même, il ne se refait pas."""
    entrees = [version_contrat, version_referentiel, carte_, comptes_, specialite] + ([consensus_] if consensus_ else [])
    texte = json.dumps(entrees, ensure_ascii=False)   # sans consensus : la clé d'avant le lot 7, inchangée
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()


def cle_a_venir(carte: m6.Carte, gestes: Sequence[m6.Geste], comptes: m4.Comptes | None, *, specialite: str = "",
                ref: Mapping[str, Any] | None = None, consensus: C.ConsensusLu | None = None) -> str:
    """La clé que le classeur de ces entrées aura, SANS l'établir (savoir s'il est à refaire ne coûte pas un
    établissement)."""
    version = str((ref if ref is not None else referentiel())["version"])
    return cle(empreinte_de_la_carte(carte, gestes), empreinte_des_comptes(comptes), specialite, version,
               C.VERSION_CONTRAT, empreinte_du_consensus(consensus))


def cle_du(classeur: C.Classeur) -> str:
    return cle(classeur.carte, classeur.comptes, classeur.specialite, classeur.version_referentiel,
               classeur.version_contrat, classeur.consensus)


def defauts(classeur: C.Classeur) -> list[str]:
    """Ce que le contrat refuse (H6, états) — le rangement refuse un classeur qui en a, et les CHECK de la migration
    071 refusent la même chose : une origine inconnue ; une case avec valeur sans ses trois valeurs égales, un publié
    sans pièce, un calcul sans formule ni pièce ; une case vide avec une valeur ; un raccord, une colonne, un genre
    de ligne inconnus ; une ligne sans méthode ; un état inconnu ; « pas de base » avec un raccord ou sans raison ;
    « établi » sans colonne publiée."""
    out = []
    for c in classeur.cases:
        if c.origine not in C.ORIGINES:
            out.append(f"origine inconnue {c.ligne} {c.variable}")
        elif c.origine == C.SAISI:   # lot 3 : votre saisie — trois valeurs ordonnées et son motif
            if None in (c.bas, c.central, c.haut) or not (c.bas <= c.central <= c.haut):
                out.append(f"saisie sans ses trois valeurs ordonnées {c.ligne} {c.variable}")
            if not c.formule.strip():
                out.append(f"saisie sans motif {c.ligne} {c.variable}")
        elif c.origine == C.PREVU_PAR_UN_TIERS:   # lot 7 : trois valeurs ordonnées, la pièce du tiers
            if None in (c.bas, c.central, c.haut) or not (c.bas <= c.central <= c.haut):
                out.append(f"prévision d'un tiers sans ses trois valeurs ordonnées {c.ligne} {c.variable}")
            if not c.pieces:
                out.append(f"prévision d'un tiers sans pièce {c.ligne} {c.variable}")
        elif c.origine in C.ORIGINES_AVEC_VALEUR:
            if c.central is None or not (c.bas == c.central == c.haut):
                out.append(f"valeur manquante ou trois valeurs inégales {c.ligne} {c.variable}")
            if c.origine == C.PUBLIE and not c.pieces:
                out.append(f"publié sans pièce {c.ligne} {c.variable}")
            if c.origine != C.PUBLIE and not (c.formule or c.pieces):
                out.append(f"calcul sans formule {c.ligne} {c.variable}")
        elif any(x is not None for x in (c.bas, c.central, c.haut)):
            out.append(f"case vide avec une valeur {c.ligne} {c.variable}")
    out += [f"raccord de statut inconnu {r.colonne}" for r in classeur.raccords
            if r.statut not in (C.BOUCLE, C.ECART, C.RESTE_A_REPARTIR, C.PAS_DE_TOTAL)]
    out += [f"colonne de genre inconnu {x.id}" for x in classeur.colonnes if x.genre not in C.GENRES_DE_COLONNE]
    out += [f"ligne de genre inconnu {x.nom}" for x in classeur.lignes if x.genre not in C.GENRES_DE_LIGNE]
    out += [f"ligne sans méthode {x.nom}" for x in classeur.lignes if not x.methodes]
    if classeur.etat == C.PAS_DE_BASE:
        if classeur.raccords or not classeur.raison.strip():
            out.append("pas de base : sans raccord, avec sa raison")
    elif classeur.etat == C.ETABLI:
        if not classeur.colonnes_publiees():
            out.append("établi sans colonne publiée")
    else:
        out.append(f"état inconnu {classeur.etat}")
    return out
