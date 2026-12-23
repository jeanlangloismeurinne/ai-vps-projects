"""Cœur pur de la recherche ciblée (M8, lot 1) : périmètre, vérifications, repère extérieur, synthèse.

Aucune base, aucun réseau, aucun modèle. Le code vérifie, il ne corrige jamais : une valeur fautive est signalée et
attend votre regard ; elle n'est ni bornée, ni redressée, ni répartie.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

from app.modules.classeur import contrat as m7
from app.modules.recherche import contrat as C

_FICHIER = Path(__file__).resolve().parent / "referentiel.json"
Cle = tuple[str, str]


# ── Référentiel ─────────────────────────────────────────────────────────────────────────────────────
def valider(r: Mapping[str, Any]) -> None:
    def exige(cond: bool, quoi: str) -> None:
        if not cond:
            raise C.ReferentielInvalide(quoi)
    for k in ("version", "perimetre", "passe_legere", "bornes", "rupture", "triangulation", "repere", "synthese"):
        exige(k in r, f"section absente : {k}")
    p = r["perimetre"]
    exige(0 < float(p["couverture"]) <= 1, "perimetre.couverture hors de ]0, 1]")
    exige(set(p["genres_toujours"]) <= set(m7.GENRES_DE_LIGNE), "perimetre.genres_toujours : genre inconnu")
    exige(float(p["plafond_dollars_par_passage"]) > 0, "perimetre.plafond_dollars_par_passage ≤ 0")
    exige(0 < float(r["passe_legere"]["part_min"]) <= 1, "passe_legere.part_min hors de ]0, 1]")
    exige(len(r["passe_legere"]["par_methode"]) > 0, "passe_legere.par_methode vide")
    methodes = m7.referentiel()["methodes"]
    for mid, vs in r["passe_legere"]["par_methode"].items():
        exige(mid in methodes, f"passe_legere : méthode inconnue du classeur : {mid}")
        exige(len(vs) > 0 and set(vs) <= set(methodes[mid].get("moteurs", [])),
              f"passe_legere : {mid} — variables hors de ses moteurs")
    for nom, b in list(r["bornes"]["par_unite"].items()) + list(r["bornes"]["par_variable"].items()):
        exige(isinstance(b, list) and len(b) == 2, f"bornes {nom} : deux bornes attendues")
        exige(b[0] is None or b[1] is None or b[0] <= b[1], f"bornes {nom} : inversées")
    exige(float(r["rupture"]["facteur"]) > 1, "rupture.facteur ≤ 1")
    exige(float(r["triangulation"]["ecart_max"]) > 0, "triangulation.ecart_max ≤ 0")
    exige(0 < float(r["repere"]["couverture_min"]) <= 1, "repere.couverture_min hors de ]0, 1]")
    exige(int(r["synthese"]["moteurs"]) >= 1 and int(r["synthese"]["sondage"]) >= 0, "synthese : effectifs")
    variables = m7.referentiel()["variables"]
    for v in list(r["bornes"]["par_variable"]) + [r["rupture"]["variable_de_base"]]:
        exige(v in variables, f"variable inconnue du classeur : {v}")
    for u in {str(x.get("unite", "")) for x in variables.values()}:
        exige(u in r["bornes"]["par_unite"], f"unité du classeur sans bornes : {u}")
    # Lot 2 : la lecture du dossier.
    exige("dossier" in r, "section absente : dossier")
    d = r["dossier"]
    exige(len(d.get("genres") or []) > 0 and len(set(d["genres"])) == len(d["genres"]), "dossier.genres : vide ou en double")
    exige(int(d["caracteres_max"]) > 0 and int(d["max_jetons"]) > 0, "dossier : plafonds ≤ 0")
    exige(str(d.get("modele", "")).strip() != "" and str(d.get("consigne", "")).strip() != "", "dossier : modèle ou consigne absents")
    ech = d.get("echelles") or {}
    exige("pourcent" in ech and "unite" in ech and all(float(x) > 0 for x in ech.values()), "dossier.echelles : unite, pourcent, > 0")
    exige(set(d.get("unites_en_pourcent") or ()) <= set(r["bornes"]["par_unite"]), "dossier.unites_en_pourcent : unité inconnue")
    pe = d.get("periode") or {}
    exige(int(pe.get("jours_d_ecart", -1)) >= 0 and set(pe.get("mois_par_genre") or {}) <= set(m7.GENRES_DE_COLONNE)
          and all(int(x) > 0 for x in (pe.get("mois_par_genre") or {}).values()) and pe.get("mois_par_genre"),
          "dossier.periode : jours_d_ecart ≥ 0, mois_par_genre par genre de colonne")
    e1 = d.get("ecart_d_un_chiffre_seul") or {}
    exige(set(e1) == set(C.RANGS_DE_SOURCE) and all(
        isinstance(x, Mapping) and set(x) == {"bas", "haut"} and all(0 < float(y) < 1 for y in x.values())
        for x in e1.values()), "dossier.ecart_d_un_chiffre_seul : un écart bas et haut dans ]0, 1[ par rang de source")
    ec = d.get("ecart_par_consensus") or {}
    exige(isinstance(ec.get("variables"), list) and set(ec["variables"]) <= set(variables),
          "dossier.ecart_par_consensus.variables : liste de variables du classeur")
    # Arbitrages du 2026-12-22 (après le lot 2) : la pente des coûts.
    exige("pente" in r, "section absente : pente")
    pt = r["pente"]
    exige(float(pt["cassure"]) > 1, "pente.cassure ≤ 1")
    mc = m7.referentiel()["methodes_des_couts"]
    for mid, lt in (pt.get("methodes") or {}).items():
        exige(mid in mc and lt in (mc[mid].get("convergence") or []),
              f"pente.methodes : {mid} → {lt} n'est pas une méthode de coût et sa variable de long terme")
        u_lt, u_m = (variables.get(x, {}).get("unite") for x in (lt, mc[mid]["moteurs"][0]))
        fractions = set(d.get("unites_en_pourcent") or ()) - {"%/an"}
        exige(u_lt == u_m or {u_lt, u_m} <= fractions,
              f"pente.methodes : {mid} — le long terme n'a pas l'unité du moteur")
    # Lot 3 : la recherche au dehors (genres de la collecte de M2, lus par son contrat).
    from app.modules.recueil import contrat as m2
    exige("dehors" in r, "section absente : dehors")
    dh = r["dehors"]
    genres_m2 = m2.genres()
    exige(len(dh.get("variables") or {}) > 0, "dehors.variables vide")
    for v, x in dh["variables"].items():
        exige(v in variables, f"dehors.variables : variable inconnue du classeur : {v}")
        g = genres_m2.get(str(x.get("genre")))
        exige(g is not None and bool(g.get("sujet_obligatoire")),
              f"dehors.variables : {v} — genre de la collecte inconnu ou sans sujet obligatoire : {x.get('genre')!r}")
        mots_max = m2.sujet_mots_max(str(x.get("genre"))) if g is not None else None
        exige(len(str(x.get("termes", "")).split()) > 0 and (mots_max is None
                                                             or len(str(x.get("termes")).split()) < mots_max),
              f"dehors.variables : {v} — termes vides ou trop longs (moins de {mots_max} mots, plafond du genre)")
    exige(isinstance(dh.get("sujet_propose"), bool), "dehors.sujet_propose : vrai ou faux")
    ga = genres_m2.get(str((r.get("approche") or {}).get("genre_au_dehors")))
    exige(ga is not None and bool(ga.get("sujet_obligatoire")),
          "approche.genre_au_dehors : genre de la collecte inconnu ou sans sujet obligatoire")
    exige(int(dh["anciennete_mois"]) > 0 and int(dh["caracteres_max"]) > 0, "dehors : ancienneté ou plafond ≤ 0")
    exige(str(dh.get("systeme", "")).strip() != "" and str(dh.get("consigne", "")).strip() != "",
          "dehors : message système ou consigne absents")
    # Lot 4 : la modélisation, la classe de référence, la clé, le consensus reconstitué.
    for k in ("modelisation", "consensus_reconstitue"):
        exige(k in r, f"section absente : {k}")
    mo = r["modelisation"]
    exige(int(mo["profondeur_max"]) >= 1, "modelisation.profondeur_max < 1")
    exige(int(mo["ingredients_min"]) >= 1, "modelisation.ingredients_min < 1")
    exige(int(mo.get("ingredients_max", 0)) >= int(mo["ingredients_min"]),
          "modelisation.ingredients_max absent ou inférieur à ingredients_min")
    exige(len(mo.get("unites") or {}) > 0, "modelisation.unites vide")
    for u, x in mo["unites"].items():
        exige(isinstance(x.get("dimension"), Mapping) and all(isinstance(e, int) for e in x["dimension"].values())
              and float(x.get("facteur", 0)) > 0, f"modelisation.unites : {u} — dimension entière et facteur > 0")
    # Lot 4b-3bis : les comptes (stock, flux) et la durée que le code complète.
    pops = mo.get("populations") or ()
    dims_connues = {k for x in mo["unites"].values() for k in x["dimension"]}
    exige(len(pops) > 0 and set(pops) <= dims_connues, "modelisation.populations vide ou hors des dimensions des unités")
    dc = mo.get("duree_completee") or {}
    exige(dict(mo["unites"].get(dc.get("unite"), {}).get("dimension") or {}) == {"an": 1},
          "modelisation.duree_completee.unite : une unité de durée (dimension an¹) attendue")
    exige("{flux}" in str(dc.get("nom", "")), "modelisation.duree_completee.nom : « {flux} » attendu")
    for v, dim in (mo.get("dimension_des_variables") or {}).items():
        exige(v in variables, f"modelisation.dimension_des_variables : variable inconnue du classeur : {v}")
        exige(variables[v].get("dimension") is None,
              f"modelisation.dimension_des_variables : {v} a déjà sa dimension chez M7 (détenteur unique)")
        exige(isinstance(dim, Mapping), f"modelisation.dimension_des_variables : {v} — dimension attendue")
    cr = mo["classe_de_reference"]
    q = [float(x) for x in cr["quantiles"]]
    exige(int(cr["cas_min"]) >= 2 and len(q) == 3 and 0 <= q[0] <= q[1] <= q[2] <= 1,
          "modelisation.classe_de_reference : cas_min ≥ 2, trois quantiles croissants dans [0, 1]")
    rp = mo["repartition"]
    exige(len(rp.get("roles") or []) >= 1 and len(set(rp["roles"])) == len(rp["roles"]),
          "modelisation.repartition.roles : vide ou en double")
    exige(isinstance(rp.get("raffinement"), bool), "modelisation.repartition.raffinement : vrai ou faux")
    cs = r["consensus_reconstitue"]
    exige(int(cs["courtiers_min"]) >= 2 and float(cs["mois_max"]) > 0,
          "consensus_reconstitue : courtiers_min ≥ 2 et mois_max > 0")
    # Lot 4b-1 : la proposition par le modèle.
    exige("publiabilite" in r, "section absente : publiabilite")
    pb = r["publiabilite"]
    exige(isinstance(pb.get("actif"), bool), "publiabilite.actif : vrai ou faux")
    exige(isinstance(pb.get("a_defaut"), Mapping) and set(pb["a_defaut"]) <= set(variables)
          and set(pb["a_defaut"].values()) <= set(C.SORTS_A_DEFAUT),
          f"publiabilite.a_defaut : variables de M7 → une suite parmi {C.SORTS_A_DEFAUT}")
    exige(isinstance(pb.get("concurrents_et_clients"), list) and set(pb["concurrents_et_clients"]) <= set(variables),
          "publiabilite.concurrents_et_clients : variables de M7")
    exige("approche" in r, "section absente : approche")
    ap = r["approche"]
    exige(str(ap.get("modele", "")).strip() != "" and str(ap.get("consigne", "")).strip() != "",
          "approche : modèle ou consigne absents")
    exige(int(ap.get("max_jetons", 0)) > 0 and 0 <= float(ap.get("temperature", -1)) <= 2,
          "approche : max_jetons > 0, température dans [0, 2]")
    exige(isinstance(ap.get("renvoi"), bool), "approche.renvoi : vrai ou faux")
    # Lot 4b-4 : la recherche des grandeurs (arbitrages Q7-Q10 du 2026-12-23).
    exige("grandeurs" in r, "section absente : grandeurs")
    gr = r["grandeurs"]
    du = gr.get("duree") or {}
    exige(isinstance(du.get("termes"), str) and any(ch.isalpha() for ch in du["termes"])
          and isinstance(gr.get("au_dossier_d_abord"), bool),
          "grandeurs : duree.termes (une lettre au moins) et au_dossier_d_abord (vrai ou faux)")
    exige(isinstance(dh.get("rang_par_critere"), Mapping)
          and set(dh["rang_par_critere"].values()) <= {C.TIERS_PUBLIE, C.CABINET_CITE},
          "dehors.rang_par_critere : critère d'admission de M1 → tiers_publie ou cabinet_cite")
    exige(isinstance((gr.get("sans_periode") or {}).get("parts_reconduites"), bool),
          "grandeurs.sans_periode.parts_reconduites : vrai ou faux")
    exige(sorted(gr.get("rang_prefere") or ()) == sorted(C.RANGS_DE_SOURCE),
          f"grandeurs.rang_prefere : un ordre des rangs {C.RANGS_DE_SOURCE}, chacun une fois")
    bo = gr.get("bornes")
    exige(isinstance(bo, Mapping) and all(
        v in variables and isinstance(xs, list) and all(
            isinstance(x, Mapping) and x.get("sens") in ("plancher", "plafond", "repere")
            and x.get("variable") in variables and x.get("variable") != v and isinstance(x.get("ferme"), bool)
            for x in xs) for v, xs in bo.items()),
          "grandeurs.bornes : variable de M7 → [{sens plancher|plafond|repere, variable de M7 (une autre), ferme}]")
    exige(set(gr.get("mots_de_duree") or {}) == {u for u, x in (r.get("modelisation") or {}).get("unites", {}).items()
                                                 if dict(x["dimension"]) == {"an": 1}},
          "grandeurs.mots_de_duree : toutes les unités de durée de la liste fermée, et elles seules")
    me = r["dossier"].get("mots_d_echelle") or {}
    exige(set(me) == set(r["dossier"]["echelles"]) - {"unite", "pourcent"} and all(me.values()),
          "dossier.mots_d_echelle : chaque échelle sauf unite et pourcent, au moins un mot")
    exige(isinstance(gr.get("unites_ecrites"), Mapping) and all(
        v in (r.get("modelisation") or {}).get("unites", {}) for v in gr["unites_ecrites"].values())
        and int(gr.get("max_jetons", 0)) > 0,
          "grandeurs.unites_ecrites : noms → unités de la liste fermée ; max_jetons > 0")
    exige(all(str(gr.get(k, "")).strip() for k in ("systeme", "consigne"))
          and all(str((gr.get("provenance") or {}).get(k, "")).strip() for k in (C.DOSSIER, C.DEHORS)),
          "grandeurs : système, consigne et provenance (dossier, dehors) requis")
    exige("{provenance}" in str(gr.get("consigne", "")) and "{jours_d_ecart}" in str(gr.get("consigne", "")),
          "grandeurs.consigne : {provenance} et {jours_d_ecart} attendus")
    # Lot 4b-3 : le genre du publieur (liste fermée ; vrai = circulaire).
    pu = ap.get("publieurs")
    exige(isinstance(pu, Mapping) and len(pu) > 0 and all(isinstance(v, bool) for v in pu.values())
          and any(not v for v in pu.values()),
          "approche.publieurs : genres → vrai (circulaire) ou faux, au moins un genre admis")


def _charge() -> dict[str, Any]:
    return json.loads(_FICHIER.read_text(encoding="utf-8"))


def referentiel() -> dict[str, Any]:
    r = _charge()
    valider(r)
    return r


def _ref(ref: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return ref if ref is not None else referentiel()


# ── Outils ──────────────────────────────────────────────────────────────────────────────────────────
def _cle(x: Sequence[str]) -> Cle:
    return (str(x[0]), str(x[1]))


def _md(v: float | None) -> str:
    return "—" if v is None else f"{v / 1e9:,.2f} Md$".replace(",", " ")


def _base(classeur: m7.Classeur, cle: Cle | None) -> list[float]:
    """Le passé publié annualisé d'une ligne (ou du total, `cle` None) : le dernier exercice, le dernier trimestre × 4."""
    var = m7.referentiel()["variable_de_base"]
    out: list[float] = []
    pub = classeur.colonnes_publiees()
    for genre, facteur in ((m7.EXERCICE, 1.0), (m7.TRIMESTRE, 4.0)):
        cols = [c for c in pub if c.genre == genre]
        if not cols:
            continue
        col = max(cols, key=lambda c: c.fin)
        if cle is None:
            r = next((r for r in classeur.raccords if r.colonne == col.id), None)
            v = r.total if r is not None else None
        else:
            cs = classeur.case(cle, var, col.id)
            v = cs.central if cs is not None else None
        if v is not None and math.isfinite(v):
            out.append(v * facteur)
    return out


def _poids_des_lignes(classeur: m7.Classeur) -> dict[Cle, tuple[float | None, bool]]:
    out: dict[Cle, tuple[float | None, bool]] = {}
    for c in classeur.commande:
        out.setdefault(_cle(c.ligne), (c.poids, c.au_plus))
    return out


def _provisoires(classeur: m7.Classeur, pics: Mapping[Cle, float] | None) -> dict[Cle, float]:
    """Le poids provisoire d'une ligne sans poids : ses ventes au pic ÷ la plus grande de (chiffre d'affaires annuel
    de base, plus grosses ventes au pic). Arbitrage n° 3."""
    if not pics:
        return {}
    vals = {_cle(k): float(v) for k, v in pics.items() if v is not None and math.isfinite(float(v)) and v >= 0}
    ref_ = max([*_base(classeur, None), *vals.values(), 0.0])
    return {k: v / ref_ for k, v in vals.items()} if ref_ > 0 else {}


# ── Périmètre (arbitrages n° 1 et 3) ────────────────────────────────────────────────────────────────
def perimetre(classeur: m7.Classeur, *, pics: Mapping[Cle, float] | None = None,
              ref: Mapping[str, Any] | None = None) -> C.Perimetre:
    r = _ref(ref)
    seuil = float(r["perimetre"]["couverture"])
    toujours = set(r["perimetre"]["genres_toujours"])
    statuts_toujours = set(r["perimetre"].get("statuts_toujours", []))
    legeres = r["passe_legere"]["par_methode"]
    part_min = float(r["passe_legere"]["part_min"])
    prov = _provisoires(classeur, pics)
    poids = _poids_des_lignes(classeur)

    # Les lignes de revenu par poids décroissant (ordre de la commande à égalité) ; une part non publiée compte par
    # son parent, une seule fois.
    lignes_revenu = [cle for cle in poids
                     if (lg := classeur.ligne(cle)) is not None and lg.genre == m7.REVENU and poids[cle][0] is not None]
    lignes_revenu.sort(key=lambda k: -(poids[k][0] or 0.0))
    def groupe(cle: Cle) -> Cle:
        lg_ = classeur.ligne(cle)
        return lg_.parent if (poids[cle][1] and lg_ is not None and lg_.parent) else cle
    groupes: set[Cle] = set()     # un groupe retenu l'est en entier : une part non publiée vient avec ses sœurs
    couverture = 0.0
    for cle in lignes_revenu:
        if couverture >= seuil - 1e-12:
            break
        if groupe(cle) not in groupes:
            groupes.add(groupe(cle))
            couverture += float(poids[cle][0] or 0.0)
    retenues = {cle for cle in lignes_revenu if groupe(cle) in groupes}

    dans, hors, legere, attente = [], [], [], []
    motifs: dict[tuple[Cle, str], str] = {}
    for c in classeur.commande:
        cle = _cle(c.ligne)
        lg = classeur.ligne(cle)
        k = (cle, c.variable)
        if lg is not None and lg.genre in toujours:
            dans.append(c)
            motifs[k] = "coûts et société : toujours chiffrés (ce que la valorisation lira)"
        elif lg is not None and lg.statut in statuts_toujours:
            dans.append(c)
            motifs[k] = f"dépense ({lg.statut}) : toujours chiffrée"
        elif cle in retenues:
            dans.append(c)
            motifs[k] = f"poids {100 * (c.poids or 0):.1f} %" + (" (au plus, part non publiée)" if c.au_plus else "")
        elif c.debats:
            dans.append(c)
            motifs[k] = "touchée par un débat de la carte"
        elif c.poids is None and cle in prov:
            if prov[cle] >= part_min:
                dans.append(c)
                motifs[k] = f"poids provisoire {100 * prov[cle]:.1f} % (ventes au pic)"
            else:
                hors.append(c)
        elif c.poids is None and lg is not None and lg.genre == m7.REVENU:
            (legere if c.variable in legeres.get(lg.methode.id, ()) else attente).append(c)
        else:
            hors.append(c)

    def rang(c: m7.Commande) -> float:
        return -(c.poids if c.poids is not None else prov.get(_cle(c.ligne), 0.0))
    dans.sort(key=rang)
    return C.Perimetre(dans=tuple(dans), hors=tuple(hors), passe_legere=tuple(legere), en_attente=tuple(attente),
                       couverture=couverture, motifs=motifs)


# ── Vérifications d'une fiche ───────────────────────────────────────────────────────────────────────
def _commande_de(classeur: m7.Classeur, fiche: C.Fiche) -> m7.Commande | None:
    return next((c for c in classeur.commande
                 if _cle(c.ligne) == fiche.ligne and c.variable == fiche.variable), None)


def _bornes(variable: str, r: Mapping[str, Any]) -> tuple[float | None, float | None]:
    b = r["bornes"]["par_variable"].get(variable)
    if b is None:
        unite = str(m7.referentiel()["variables"].get(variable, {}).get("unite", ""))
        b = r["bornes"]["par_unite"].get(unite, [None, None])
    return b[0], b[1]


def verifier(fiche: C.Fiche, classeur: m7.Classeur, *, ref: Mapping[str, Any] | None = None) -> tuple[str, ...]:
    r = _ref(ref)
    s: list[str] = []
    cmd = _commande_de(classeur, fiche)
    if cmd is None:
        return (f"hors commande : {fiche.ligne} × {fiche.variable} n'est pas demandée par le classeur",)
    if fiche.sort not in C.SORTS:
        return (f"sort inconnu : {fiche.sort}",)

    # Où l'on a cherché : nommé, et le dossier d'abord (I5, I6).
    if not fiche.recherches:
        s.append("aucune recherche nommée")
    for rf in fiche.recherches:
        if rf.lieu not in C.LIEUX:
            s.append(f"lieu de recherche inconnu : {rf.lieu}")
        if not rf.requete.strip() or not rf.rendu.strip():
            s.append("recherche sans requête ou sans ce qu'elle a rendu")
    lieux = [rf.lieu for rf in fiche.recherches]
    if C.DEHORS in lieux and (C.DOSSIER not in lieux or lieux.index(C.DOSSIER) > lieux.index(C.DEHORS)):
        s.append("cherché au dehors avant le dossier")

    if fiche.sort in C.SORTS_AVEC_VALEUR:
        attendues = set(cmd.colonnes)
        rendues = [v.colonne for v in fiche.valeurs]
        if set(rendues) != attendues or len(rendues) != len(set(rendues)):
            s.append(f"colonnes rendues {sorted(rendues)} ≠ commandées {sorted(attendues)}")
        lo, hi = _bornes(fiche.variable, r)
        for v in fiche.valeurs:
            trio = (v.bas, v.central, v.haut)
            if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in trio):
                s.append(f"{v.colonne or 'sans période'} : valeur non finie")
                continue
            if not v.bas <= v.central <= v.haut:
                s.append(f"{v.colonne or 'sans période'} : fourchette inversée")
            if (lo is not None and v.bas < lo) or (hi is not None and v.haut > hi):
                s.append(f"{v.colonne or 'sans période'} : hors bornes [{lo}, {hi}] de {fiche.variable}")
        if not fiche.pieces:
            s.append("valeur sans pièce" if fiche.sort == C.TROUVEE else "estimation sans ingrédient sourcé")
        if fiche.sort == C.ESTIMEE and not fiche.methode.strip():
            s.append("estimation sans méthode nommée")
        # Triangulation : deux méthodes qui divergent.
        v1 = fiche.valeurs[0].central if fiche.valeurs else None
        ecart_max = float(r["triangulation"]["ecart_max"])
        for nom, autre in fiche.autres_methodes:
            if v1 is not None and math.isfinite(autre) and min(abs(v1), abs(autre)) > 0:
                if max(abs(v1), abs(autre)) / min(abs(v1), abs(autre)) - 1 > ecart_max:
                    s.append(f"deux méthodes divergent : {fiche.methode or 'la fiche'} {v1:.4g} / {nom} {autre:.4g}")
        # Rupture d'une ligne avec son passé publié (I4).
        if fiche.variable == r["rupture"]["variable_de_base"]:
            v = fiche.valeur(str(r["repere"]["colonne"]))
            if v is not None:
                s += _rupture(classeur, fiche.ligne, v.central, r)
    elif fiche.valeurs:
        s.append(f"{fiche.sort} porte une valeur")

    for p in fiche.pieces:
        if not p.document.strip() or not p.extrait.strip():
            s.append("pièce sans document ou sans extrait cité")
        if p.rang not in C.RANGS_DE_SOURCE:
            s.append(f"rang de source inconnu : {p.rang}")
        if p.rang == C.CABINET_CITE and (not p.cabinet.strip() or not p.date.strip()):
            s.append("chiffre d'un cabinet sans le cabinet ou sans la date")
    if fiche.sort == C.DEJA_AU_DOSSIER and not fiche.pieces:
        s.append("déjà au dossier sans la pièce qui y était")
    # Lot 4 : une modélisation portée est rejouée par le code, jamais crue.
    if fiche.modelisation is not None:
        from app.modules.recherche import modelisation as M
        s += list(M.signaux_de_modelisation(fiche, classeur, r))
    return tuple(dict.fromkeys(s))


def _rupture(classeur: m7.Classeur, cle: Cle, central: float | None, r: Mapping[str, Any]) -> list[str]:
    passe = _base(classeur, cle)
    f = float(r["rupture"]["facteur"])
    if central is None or not passe:
        return []
    if central > f * max(passe) or central < min(passe) / f:
        return [f"rupture avec le publié : année 1 {_md(central)} contre {_md(min(passe))} – {_md(max(passe))} "
                f"(dernier exercice, dernier trimestre × 4)"]
    return []


# ── Repère extérieur (I9) ───────────────────────────────────────────────────────────────────────────
def _annee1_des_lignes(classeur: m7.Classeur, fiches: Mapping[tuple[Cle, str], C.Fiche], r: Mapping[str, Any]
                       ) -> tuple[dict[Cle, tuple[float, float, float]], list[Cle]]:
    """Le chiffre d'affaires de l'année 1 de chaque ligne que le code sait calculer : la fiche du chiffre d'affaires
    de la ligne, sinon le produit des moteurs de sa méthode (bas × bas, central × central, haut × haut — bornes
    extrêmes, dites). Une ligne de somme est portée par ses sous-lignes."""
    col = str(r["repere"]["colonne"])
    var = str(r["rupture"]["variable_de_base"])
    methodes = m7.referentiel()["methodes"]
    calc: dict[Cle, tuple[float, float, float]] = {}
    non: list[Cle] = []
    for lg in classeur.lignes:
        if lg.genre != m7.REVENU or lg.methode.id == "somme_des_sous_lignes":
            continue
        f = fiches.get((lg.cle, var))
        v = f.valeur(col) if f is not None and f.sort in C.SORTS_AVEC_VALEUR else None
        if v is not None:
            calc[lg.cle] = (v.bas, v.central, v.haut)
            continue
        produit = (methodes.get(lg.methode.id) or {}).get("produit") or []
        trios = []
        for m in produit:
            fm = fiches.get((lg.cle, m))
            vm = fm.valeur(col) if fm is not None and fm.sort in C.SORTS_AVEC_VALEUR else None
            if vm is None:
                break
            trios.append(vm)
        if produit and len(trios) == len(produit):
            calc[lg.cle] = (math.prod(t.bas for t in trios), math.prod(t.central for t in trios),
                            math.prod(t.haut for t in trios))
        else:
            non.append(lg.cle)
    return calc, non


def _trio_du_repere(classeur: m7.Classeur, fiches: Mapping[tuple[Cle, str], C.Fiche], variable: str,
                    r: Mapping[str, Any]) -> tuple[float, float, float] | None:
    ligne = _cle(r["repere"]["ligne"])
    col = str(r["repere"]["colonne"])
    for c in (col, ""):
        cs = classeur.case(ligne, variable, c)
        if cs is not None and cs.central is not None and cs.bas is not None and cs.haut is not None:
            return (cs.bas, cs.central, cs.haut)
    f = fiches.get((ligne, variable))
    if f is not None and f.sort in C.SORTS_AVEC_VALEUR:
        v = f.valeur(col) or f.valeur("")
        if v is not None:
            return (v.bas, v.central, v.haut)
    return None


def repere(classeur: m7.Classeur, fiches: Mapping[tuple[Cle, str], C.Fiche], *,
           ref: Mapping[str, Any] | None = None) -> C.Repere:
    r = _ref(ref)
    col = str(r["repere"]["colonne"])
    calc, non = _annee1_des_lignes(classeur, fiches, r)
    poids = _poids_des_lignes(classeur)
    # Couverture : la part du chiffre d'affaires de base des lignes calculées (une part non publiée ne compte, par
    # son parent, que si toutes ses sœurs sont calculées).
    couverture = 0.0
    vus: set[Cle] = set()
    for cle in calc:
        w, au_plus = poids.get(cle, (None, False))
        if w is None:
            continue
        lg = classeur.ligne(cle)
        if au_plus and lg is not None and lg.parent:
            if lg.parent in vus:
                continue
            soeurs = [x.cle for x in classeur.lignes if x.parent == lg.parent and x.genre == m7.REVENU]
            if all(s in calc for s in soeurs):
                vus.add(lg.parent)
                couverture += w
        else:
            couverture += w
    total = tuple(sum(t[i] for t in calc.values()) for i in range(3)) if calc else (None, None, None)
    consensus = _trio_du_repere(classeur, fiches, str(r["repere"]["consensus"]), r)
    prevision = _trio_du_repere(classeur, fiches, str(r["repere"]["prevision"]), r)
    noms = tuple(" × ".join(x for x in k if x) for k in non)
    if consensus is None and prevision is None:
        statut, detail = C.SANS_REPERE, "ni consensus ni prévision de la direction pour l'année 1"
    elif not calc or couverture < float(r["repere"]["couverture_min"]) - 1e-12:
        statut = C.PARTIEL
        detail = (f"lignes calculées : {100 * couverture:.0f} % du chiffre d'affaires de base "
                  f"(seuil {100 * float(r['repere']['couverture_min']):.0f} %) ; comparaison non tranchée")
    else:
        lo, hi = (consensus or prevision)[0], (consensus or prevision)[2]
        qui = "consensus" if consensus is not None else "prévision de la direction"
        if lo <= total[1] <= hi:
            statut, detail = C.DANS_LA_FOURCHETTE, f"année 1 {_md(total[1])} dans la fourchette du {qui} {_md(lo)} – {_md(hi)}"
        else:
            statut = C.HORS_FOURCHETTE
            detail = f"année 1 {_md(total[1])} hors de la fourchette du {qui} {_md(lo)} – {_md(hi)} : écart à justifier"
    return C.Repere(colonne=col, bas=total[0], central=total[1], haut=total[2], couverture=couverture,
                    lignes_non_calculees=noms, consensus=consensus, prevision=prevision, statut=statut, detail=detail)


# ── Synthèse (arbitrage n° 2, pilotage senior) ──────────────────────────────────────────────────────
# ── La pente des coûts (arbitrages du 2026-12-22, après le lot 2) ───────────────────────────────────
def calendrier_propre(classeur: m7.Classeur, cle: Cle, moteur: str, r: Mapping[str, Any]) -> str:
    """Pourquoi une ligne de coût ne suit pas la pente (vide : elle la suit) : (b) une cassure dans son historique au
    classeur ; (c) un débat de la carte qui touche l'une de ses hypothèses."""
    debats = sorted({d for c in classeur.commande if _cle(c.ligne) == cle for d in c.debats})
    if debats:
        return f"touchée par un débat de la carte ({', '.join(debats)})"
    # Tout l'historique : les exercices antérieurs sont aux cases sans être des colonnes du classeur (constaté le 2026-12-23).
    a_venir = {c.id for c in classeur.colonnes if c.genre == m7.PROJECTION} | {""}
    passe = [x.central for x in classeur.cases if x.ligne == cle and x.variable == moteur and x.colonne not in a_venir
             and x.central is not None and x.central > 0]
    f = float(r["pente"]["cassure"])
    if len(passe) >= 2 and max(passe) >= f * min(passe):
        return f"cassure dans l'historique publié ({min(passe):.4g} à {max(passe):.4g}, au moins × {f:g})"
    return ""


def pente(classeur: m7.Classeur, fiches: Sequence[C.Fiche], *, ref: Mapping[str, Any] | None = None
          ) -> tuple[tuple[C.Fiche, ...], dict[tuple[Cle, str], str]]:
    """Les années détaillées qu'une ligne de coût n'a pas reçues de sa source, calculées en pente régulière de son
    année 1 jusqu'à son niveau de long terme, atteint à la dernière année de convergence (bas, central, haut chacun
    sur sa pente, méthode nommée, pièces des deux bouts). Une année rendue par la source n'est jamais remplacée. Rend
    les fiches (complétées) et, par hypothèse laissée à son calendrier propre, la raison."""
    r = _ref(ref)
    h = m7.referentiel()["horizon"]
    n = int(h["annees_detaillees"]) + int(h["annees_de_convergence"])
    rang = {c.id: i for i, c in enumerate((c for c in classeur.colonnes if c.genre == m7.PROJECTION), 1)}
    mc = m7.referentiel()["methodes_des_couts"]
    par_cle = {(f.ligne, f.variable): f for f in fiches}
    complete: dict[tuple[Cle, str], C.Fiche] = {}
    propres: dict[tuple[Cle, str], str] = {}
    for lg in classeur.lignes:
        lt_var = (r["pente"].get("methodes") or {}).get(lg.methode.id)
        if lt_var is None:
            continue
        moteur = str(mc[lg.methode.id]["moteurs"][0])
        cmd = next((c for c in classeur.commande if _cle(c.ligne) == lg.cle and c.variable == moteur), None)
        f, g = par_cle.get((lg.cle, moteur)), par_cle.get((lg.cle, lt_var))
        if cmd is None or f is None or f.sort not in C.SORTS_AVEC_VALEUR:
            continue
        manquantes = [col for col in cmd.colonnes if f.valeur(col) is None and col in rang]
        if not manquantes:
            continue
        raison = calendrier_propre(classeur, lg.cle, moteur, r)
        if raison:
            propres[(lg.cle, moteur)] = raison
            continue
        premiere = min((col for col in cmd.colonnes if col in rang), key=lambda c: rang[c])
        v1 = f.valeur(premiere)
        lt = None if g is None or g.sort not in C.SORTS_AVEC_VALEUR else (g.valeur("") or
                                                                          (g.valeurs[0] if g.valeurs else None))
        if v1 is None or lt is None:
            continue
        nouvelles = []
        for col in manquantes:
            t = (rang[col] - rang[premiere]) / (n - rang[premiere])
            b, c_, hh = sorted(a + (z - a) * t for a, z in ((v1.bas, lt.bas), (v1.central, lt.central),
                                                             (v1.haut, lt.haut)))
            nouvelles.append(C.Valeur(colonne=col, bas=b, central=c_, haut=hh))
        ordre = {col: i for i, col in enumerate(cmd.colonnes)}
        valeurs = tuple(sorted(list(f.valeurs) + nouvelles, key=lambda v: ordre.get(v.colonne, len(ordre))))
        pieces = tuple(dict.fromkeys(list(f.pieces) + list(g.pieces)))  # type: ignore[union-attr]
        motif = (f"{', '.join(manquantes)} : pente de {premiere} ({v1.central:.4g}) jusqu'au long terme "
                 f"({lt.central:.4g}, {lt_var}) atteint en année {n}")
        complete[(lg.cle, moteur)] = C.Fiche(
            ligne=f.ligne, variable=f.variable, sort=f.sort, valeurs=valeurs, pieces=pieces, recherches=f.recherches,
            methode=f.methode, methode_proposee=f.methode_proposee,
            motif=f"{f.motif} ; {motif}" if f.motif else motif, autres_methodes=f.autres_methodes)
    return tuple(complete.get((f.ligne, f.variable), f) for f in fiches), propres


def _tirage(graine: str, f: C.Fiche) -> str:
    return hashlib.sha256(f"{graine}|{f.ligne[0]}|{f.ligne[1]}|{f.variable}".encode()).hexdigest()


def synthese(classeur: m7.Classeur, fiches: Sequence[C.Fiche], *, graine: str,
             pics: Mapping[Cle, float] | None = None, ref: Mapping[str, Any] | None = None) -> C.Synthese:
    r = _ref(ref)
    per = perimetre(classeur, pics=pics, ref=r)
    autorisees = {(_cle(c.ligne), c.variable): c for c in (*per.dans, *per.passe_legere)}
    prov = _provisoires(classeur, pics)
    fiches, propres = pente(classeur, fiches, ref=r)
    refusees: list[tuple[C.Fiche, str]] = []
    retenues: dict[tuple[Cle, str], C.Fiche] = {}
    signaux: dict[tuple[Cle, str], list[str]] = {}
    for f in fiches:
        k = (f.ligne, f.variable)
        sig = list(verifier(f, classeur, ref=r))
        if sig and sig[0].startswith(("hors commande", "sort inconnu")):
            refusees.append((f, sig[0]))
        elif k in retenues:
            refusees.append((f, "en double : une seule fiche par hypothèse"))
        elif k not in autorisees:
            refusees.append((f, "hors du périmètre du passage (au-delà de 90 % du CA, ou en attente de son poids)"))
        else:
            retenues[k] = f
            signaux[k] = sig

    # Rupture d'une ligne calculée par le produit de ses moteurs : signalée sur chacun de ses moteurs.
    calc, _ = _annee1_des_lignes(classeur, retenues, r)
    methodes = m7.referentiel()["methodes"]
    for cle, (_, central, _) in calc.items():
        lg = classeur.ligne(cle)
        if lg is None:
            continue
        rup = _rupture(classeur, cle, central, r)
        for m in (methodes.get(lg.methode.id) or {}).get("produit") or []:
            if rup and (cle, m) in signaux:
                signaux[(cle, m)] += [x for x in rup if x not in signaux[(cle, m)]]

    traitements: list[C.Traitement] = []
    for k, f in retenues.items():
        sig = list(signaux[k])
        if k in propres:
            sig.append(f"calendrier propre : {propres[k]} — les années manquantes restent à chercher, pas de pente")
        if f.sort == C.ESTIMEE:
            sig.append(f"estimation par la méthode « {f.methode} », sans source directe")
        elif f.sort == C.INTROUVABLE:
            sig.append("introuvable" + (f" : méthode de rechange proposée « {f.methode_proposee} »"
                                        if f.methode_proposee else " : aucune méthode de rechange proposée"))
        elif f.sort == C.DEJA_AU_DOSSIER:
            sig.append("la pièce était déjà au dossier : défaut de rangement renvoyé à M3")
        c = autorisees[k]
        w = c.poids if c.poids is not None else prov.get(k[0])
        traitements.append(C.Traitement(fiche=f, issue=C.EXCEPTION if sig else C.ENTREE_SEULE,
                                        signaux=tuple(sig), poids=w))

    ordre = {(_cle(c.ligne), c.variable): i for i, c in enumerate(classeur.commande)}
    repere_ligne = _cle(r["repere"]["ligne"])
    candidats = [t for t in traitements if t.fiche.ligne != repere_ligne]
    candidats.sort(key=lambda t: (-(t.poids or 0.0), ordre.get((t.fiche.ligne, t.fiche.variable), 0)))
    moteurs = candidats[:int(r["synthese"]["moteurs"])]
    ids_moteurs = {(t.fiche.ligne, t.fiche.variable) for t in moteurs}
    entrees = [t for t in traitements if t.issue == C.ENTREE_SEULE]
    pool = sorted((t for t in entrees if (t.fiche.ligne, t.fiche.variable) not in ids_moteurs),
                  key=lambda t: _tirage(graine, t.fiche))
    sondage = pool[:int(r["synthese"]["sondage"])]
    repondues = set(retenues)
    sans = tuple(c for c in (*per.dans, *per.passe_legere) if (_cle(c.ligne), c.variable) not in repondues)
    return C.Synthese(
        emetteur=classeur.emetteur, repere=repere(classeur, retenues, ref=r), moteurs=tuple(moteurs),
        exceptions=tuple(t for t in traitements if t.issue == C.EXCEPTION), sondage=tuple(sondage),
        entrees_seules=tuple(entrees), hors_perimetre=per.hors, en_attente=per.en_attente, sans_reponse=sans,
        refusees=tuple(refusees), version_referentiel=str(r["version"]))
