"""La page de synthèse d'une société : ce que vous relisez avant de donner votre accord.

*Ce que ferait un vrai fonds* : le directeur de la recherche ne relit pas cent hypothèses. Il regarde l'année qui vient face au consensus et à la
direction, les cinq jugements qui portent la valeur, ce qui sort de l'ordinaire, et il en sonde trois autres au hasard. Puis il corrige ou il signe.

Lecture seule, sans modèle. Tout effet est dit dans la même unité : les dollars par an que la fourchette d'un jugement déplace dans le résultat.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import statistics
from dataclasses import dataclass
from datetime import date
from typing import Any, Mapping, Sequence

from app.modules.carnet import contrat as CN
from app.modules.classeur import contrat as m7

from . import coeur, correction as CO, enquete as Q, partage as PA, publies as PU, rangement as R
from .developpement import PIC, lignes as en_developpement

Trio = tuple[float, float, float]
CHAMPS = ("bas", "central", "haut")


@dataclass(frozen=True)
class Dossier:
    """Ce qui est rangé pour une société, et le classeur auquel cela se rapporte."""
    k: m7.Classeur                                   # tel qu'établi
    retenu: m7.Classeur                              # vos gestes rejoués
    ventes: tuple[R.EstimationRangee, ...]
    societe: R.HypothesesRangees | None
    developpement: R.HypothesesRangees | None
    carnet: CN.CarnetLu


def cle(d: Dossier, classeur: str) -> str:
    """Ce que vous avez sous les yeux : votre accord ne vaut que pour cela."""
    return hashlib.sha256(json.dumps([classeur, [[e.rang, e.etat] for e in d.ventes], [[h.rang, h.etat] if h else None for h in (d.societe, d.developpement)]]).encode()).hexdigest()[:24]


def _t(x: Mapping[str, Any]) -> Trio:
    return (float(x["bas"]), float(x["central"]), float(x["haut"]))


def _annees(k: m7.Classeur) -> list[m7.Colonne]:
    return [c for c in k.colonnes if c.genre == m7.PROJECTION][:int(m7.referentiel()["horizon"]["annees_detaillees"])]


def _valeurs(h: R.HypothesesRangees | None) -> dict[tuple[tuple[str, str], str], dict[str, Trio]]:
    return {((x["ligne"][0], x["ligne"][1]), x["variable"]): {v["colonne"]: _t(v) for v in x["valeurs"]} for x in (h.contenu["hypotheses"] if h else ())}


# ── L'année qui vient, face aux autres ──────────────────────────────────────────────────────────────
def _total_publie(k: m7.Classeur, fin: str) -> tuple[float, str] | None:
    """Ce que toute la société a déjà vendu dans l'année close `fin`."""
    pub = {c.id: c for c in k.colonnes_publiees() if c.debut and c.fin}
    return Q.bout_a_bout([(pub[r.colonne], r.total) for r in k.raccords if r.colonne in pub and r.total is not None], fin)


def previsions(d: Dossier, col: m7.Colonne, ligne: tuple[str, str] | None) -> list[dict[str, Any]]:
    """Ce que d'autres attendent de cette année : une prévision d'année entière, ou celle du reste de l'année ajoutée au publié. Une prévision
    faite avant les dernières ventes publiées ne vaut plus. `ligne` None : ce que la DIRECTION prévoit pour toute la société."""
    deja = _total_publie(d.k, col.fin) if ligne is None else Q.acquis(d.k, ligne, col.fin)
    out = []
    for x in d.carnet.faits:
        f = x.fait
        dim = dict(f.dimension)
        if not f.prevoit_ses_ventes or dim != {"$": 1, "an": -1} or not f.debut or not f.fin or (f.preuve.rang == "societe") != (ligne is None) or (set(f.lignes) != ({ligne} if ligne else set())):
            continue
        j = (date.fromisoformat(f.fin) - date.fromisoformat(f.debut)).days + 1
        if abs((date.fromisoformat(f.fin) - date.fromisoformat(col.fin)).days) > 45:
            continue
        if deja and f.preuve.publie_le and f.preuve.publie_le <= deja[1]:
            continue
        if 330 <= j <= 400:
            t = (f.bas, f.central, f.haut)
        elif deja and abs((date.fromisoformat(f.debut) - date.fromisoformat(deja[1])).days) <= 7:
            t = tuple(deja[0] + v * j / 365.25 for v in (f.bas, f.central, f.haut))  # type: ignore[assignment]
        else:
            continue
        out.append({"qui": "la direction" if ligne is None else f.preuve.publieur or "un tiers", "bas": t[0], "central": t[1], "haut": t[2], "publie_le": f.preuve.publie_le,
                    "quoi": f.quoi + ("" if 330 <= j <= 400 else ", ajoutée à ce qui est déjà vendu"), "fait": x.rang})
    return out


_VENTES_DITES = re.compile(r"\brevenues?\b|\bsales\b|\bturnover\b|chiffre d.affaires|\bventes\b", re.I)
_RESULTAT_DIT = re.compile(r"\bebit\w*|\bearnings\b|\bincome\b|\bprofit\w*|\bmargin\w*|\br[ée]sultat|\bb[ée]n[ée]fice|\bmarge|\beps\b|\bcash|\border|\bcommande|\bbacklog", re.I)


def croissance_prevue(d: Dossier, col: m7.Colonne) -> list[dict[str, Any]]:
    """La croissance que la DIRECTION prévoit pour toute la société, ramenée en ventes depuis le dernier exercice publié (constaté sur Schneider : « +12 % à +14 % organic », jamais un montant). La dernière
    annonce seule compte. Une croissance organique laisse dehors le change et le périmètre : c'est dit, pas corrigé."""
    exercices = sorted((c for c in d.k.colonnes_publiees() if c.genre == m7.EXERCICE), key=lambda c: c.fin)
    base = next((x.total for x in d.k.raccords if exercices and x.colonne == exercices[-1].id), None)
    if not base or not 330 <= (date.fromisoformat(col.fin) - date.fromisoformat(exercices[-1].fin)).days <= 400:
        return []
    xs = [x for x in d.carnet.faits if (f := x.fait).statut == CN.PREVU and f.portee == CN.SOCIETE and f.preuve.rang == "societe" and not f.lignes and f.genre_d_unite == "croissance" and f.debut and f.fin
          and 330 <= (date.fromisoformat(f.fin) - date.fromisoformat(f.debut)).days + 1 <= 400 and abs((date.fromisoformat(f.fin) - date.fromisoformat(col.fin)).days) <= 45
          and _VENTES_DITES.search(f.preuve.phrase) and not _RESULTAT_DIT.search(f"{f.quoi} {f.preuve.phrase}")]
    if not xs:
        return []
    x = max(xs, key=lambda z: (z.fait.preuve.publie_le, z.rang))
    f, organique = x.fait, re.search(r"\borgani(?:c|que)", f"{x.fait.quoi} {x.fait.preuve.phrase}", re.I)
    dit = f"+{100 * f.bas:g} %" if f.bas == f.haut else f"de {100 * f.bas:+g} % à {100 * f.haut:+g} %"
    return [{"qui": "la direction", "bas": base * (1 + f.bas), "central": base * (1 + f.central), "haut": base * (1 + f.haut), "publie_le": f.preuve.publie_le, "fait": x.rang,
             "quoi": f"croissance {'organique ' if organique else ''}des ventes {dit}, sur l'exercice clos le {exercices[-1].fin}" + (" ; change et périmètre non compris" if organique else "")}]


def _lignes_de_revenu(d: Dossier) -> list[m7.Ligne]:
    parents = {x.parent for x in d.k.lignes if x.parent}
    return [x for x in d.k.lignes if x.genre == m7.REVENU and x.cle not in parents]


def tendance(d: Dossier, ligne: tuple[str, str], cols: Sequence[m7.Colonne]) -> dict[str, Trio]:
    """Une petite ligne ne s'enquête pas : elle garde le rythme de son dernier trimestre publié ; en bas le plus faible des trimestres publiés, en haut
    le même écart au-dessus. Vide sans trimestre publié."""
    pub = {c.id: c for c in d.k.colonnes_publiees() if c.genre == m7.TRIMESTRE}
    xs = sorted((pub[x.colonne].fin, Q._annuel(x.central, pub[x.colonne].debut, pub[x.colonne].fin)) for x in d.k.cases if x.ligne == ligne and x.variable == Q.VENTES and x.colonne in pub and x.central)
    if not xs:
        return {}
    c, b = xs[-1][1], min(v for _, v in xs)
    out = {}
    for col in cols:
        deja = Q.acquis(d.k, ligne, col.fin)
        t = (b, c, c * c / b)
        out[col.id] = Q.total(t, Q.reste(Q.CA.Question("", Q.FLUX, "", col.fin), deja), deja) if deja else t
    return out


def ventes(d: Dossier) -> dict[str, Any]:
    """Chaque ligne, année par année, et le total ; ce qui manque est nommé, jamais compté pour zéro en silence."""
    cols, dev = _annees(d.k), {x.cle for x in en_developpement(d.k)}
    poids = coeur._poids_des_lignes(d.k)
    est = {e.ligne: e for e in d.ventes}
    dans = {tuple(c.ligne) for c in coeur.perimetre(d.k).dans}
    out, tot, manquent, petites, groupes = [], {c.id: [0.0, 0.0, 0.0] for c in cols}, [], {}, {}
    for lg in _lignes_de_revenu(d):
        if lg.cle in dev:
            continue
        e = est.get(lg.cle)
        par = {a["colonne"]: _t(a) for a in e.contenu["annees"]} if e and e.etat == R.EN_VIGUEUR else {}
        p = poids.get(lg.cle, (None, False))
        if not par and not Q.vendue(d.k, lg.cle) and not (p[0] or 0):
            continue                                   # une plateforme, une ligne qui ne vend rien et que rien ne commande
        if not par and lg.cle not in dans:             # hors du périmètre de l'enquête : par sa tendance, au niveau où la société la publie
            ou = lg.parent if p[1] and lg.parent else lg.cle
            petites.setdefault(ou, []).append((lg, p))
            continue
        for c in cols:
            if c.id in par:
                tot[c.id] = [a + b for a, b in zip(tot[c.id], par[c.id])]
        if not par:
            manquent.append({"ligne": list(lg.cle), "nom": lg.nom, "poids": p[0], "au_plus": p[1]})
        if par and (g := e.contenu.get("partage")):     # une part d'une activité publiée : c'est l'activité qui se compte, avec sa propre fourchette
            groupes.setdefault(tuple(g["parent"]), []).append(lg.cle)
        out.append({"ligne": list(lg.cle), "nom": lg.nom, "poids": p[0], "au_plus": p[1], "rang": e.rang if e else None, "etat": e.etat if e else "absente", "motif": e.motif if e else "pas encore estimée",
                    "annees": {i: dict(zip(CHAMPS, t)) for i, t in par.items()}, "tiers": {c.id: previsions(d, c, lg.cle) for c in cols}})
    for ou, ls in petites.items():
        par, poids_ = tendance(d, ou, cols), max((p[0] or 0 for _, p in ls), default=0)
        nom = next((x.nom for x in d.k.lignes if x.cle == ou), ls[0][0].nom)
        for c in cols:
            if c.id in par:
                tot[c.id] = [a + b for a, b in zip(tot[c.id], par[c.id])]
        if not par:
            manquent.append({"ligne": list(ou), "nom": nom, "poids": poids_, "au_plus": False})
        out.append({"ligne": list(ou), "nom": nom, "poids": poids_, "au_plus": False, "rang": None, "etat": "tendance" if par else "absente",
                    "motif": "petite ligne, gardée au rythme de son dernier trimestre publié" if par else "pas de ventes publiées à cette maille", "annees": {i: dict(zip(CHAMPS, t)) for i, t in par.items()}, "tiers": {}})
    parents_ = []
    for ou in groupes:
        an = {a["colonne"]: _t(a) for a in est[ou].contenu["annees"]}
        siens = [x for x in out if (lg := d.k.ligne(tuple(x["ligne"]))) is not None and lg.parent == ou and x["annees"]]
        for i, t in an.items():
            tot[i] = [a - sum(x["annees"][i][z] for x in siens if i in x["annees"]) + v for a, z, v in zip(tot[i], CHAMPS, t)]
        parents_.append({"ligne": list(ou), "nom": d.k.ligne(ou).nom, "lignes": [x["ligne"] for x in siens], "annees": {i: dict(zip(CHAMPS, t)) for i, t in an.items()}})
    couvert = sum(p or 0 for p in {**{tuple(x["ligne"]): x["poids"] for x in out if x["annees"] and not any(tuple(x["ligne"]) in g for g in groupes.values())},
                                   **{ou: max(x["poids"] or 0 for x in out if tuple(x["ligne"]) in g) for ou, g in groupes.items()}}.values())
    return {"colonnes": [{"id": c.id, "fin": c.fin} for c in cols], "lignes": out, "total": {i: dict(zip(CHAMPS, t)) for i, t in tot.items() if any(i in x["annees"] for x in out)}, "couverture": couvert if couvert else None,
            "manquent": manquent, "parents": parents_}


def annee_qui_vient(d: Dossier, v: Mapping[str, Any]) -> dict[str, Any]:
    r = coeur.referentiel()["repere"]
    col = next((c for c in _annees(d.k) if c.id == r["colonne"]), None)
    if col is None:
        return {}
    t = v["total"].get(col.id)
    c = d.k.case(tuple(r["ligne"]), r["consensus"], col.id)
    cons = {**dict(zip(CHAMPS, (c.bas, c.central, c.haut))), "dit": c.formule} if c is not None and c.central is not None else None
    # Sans consensus publié, les prévisions de courtiers relevées au carnet, si une seule ligne se vend.
    tiers = [x for z in v["lignes"] for x in z["tiers"].get(col.id, ())] if cons is None and len(v["lignes"]) == 1 else []
    if tiers:
        ts = [x["central"] for x in tiers]
        cons = {"bas": min(ts), "central": statistics.median(ts), "haut": max(ts), "dit": f"médiane de {len(ts)} prévision(s) de courtiers : {', '.join(sorted({x['qui'] for x in tiers}))}"}
    direction = previsions(d, col, None) or croissance_prevue(d, col)
    if cons is None and direction:                      # personne d'autre ne prévoit : la direction est le seul repère
        x = max(direction, key=lambda z: z["publie_le"])
        cons = {**{z: x[z] for z in CHAMPS}, "dit": f"aucun consensus publié ; ce que la direction prévoit : {x['quoi']}"}
    complet = not v["manquent"] or (v["couverture"] or 0) >= float(r["couverture_min"])
    verdict = ("aucune estimation" if t is None else "partiel : des lignes ne sont pas encore estimées" if not complet else "aucun repère publié" if cons is None else
               "dans la fourchette" if cons["bas"] <= t["central"] <= cons["haut"] else "au-dessus de toutes les prévisions" if t["central"] > cons["haut"] else "au-dessous de toutes les prévisions")
    if verdict.startswith("au-") and "change et périmètre non compris" in cons["dit"]:      # on ne se dit pas hors d'une prévision qui ne compte pas la même chose
        verdict = "hors de la prévision de la direction, qui laisse dehors le change et le périmètre : à rapprocher à la main"
    return {"colonne": col.id, "fin": col.fin, "estime": t, "couverture": v["couverture"], "consensus": cons, "direction": direction, "verdict": verdict, "hors": verdict.startswith("au-")}


def resultat(d: Dossier, v: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Ventes, charges d'exploitation, résultat : la marge que les coûts jugés laissent. Vide sans coûts, ou si une ligne vendue manque."""
    s, r, out = _valeurs(d.societe), coeur.referentiel()["synthese"], []
    if not s or v["manquent"]:
        return []
    noms = {x.cle: x.nom for x in d.k.lignes}
    for c in v["colonnes"]:
        t = v["total"].get(c["id"])
        if t is None:
            continue
        postes = []
        for p in r["charges"]:
            li = ("#couts", p)
            x = next((val[c["id"]][1] * (t["central"] if var == "part_du_chiffre_affaires" else 1.0) for (z, var), val in s.items() if z == li and c["id"] in val and var in ("part_du_chiffre_affaires", "montant_annuel")), None)
            postes.append({"nom": noms.get(li, p), "montant": x})
        if any(x["montant"] is None for x in postes):
            return []
        op = t["central"] - sum(x["montant"] for x in postes)
        out.append({"colonne": c["id"], "ventes": t["central"], "postes": postes, "resultat": op, "marge": op / t["central"] if t["central"] else None})
    return out


def _au_dela(d: Dossier, s: Mapping[tuple[Any, str], Mapping[str, Trio]]) -> dict[str, Any]:
    """Ce que l'enquête suppose après les années détaillées : le niveau normal des coûts, les mêmes parts aux exercices publiés, et les produits vendus dont une autre ligne
    dit la fin de protection."""
    exercices = {c.id: c.fin for c in d.k.colonnes if c.genre != m7.PROJECTION} | {x.colonne: x.colonne[2:] for x in d.k.cases if x.colonne.startswith("FY")}
    passe: dict[str, dict[str, float]] = {}
    for x in d.k.cases:
        if x.ligne[0] == "#couts" and x.variable == "part_du_chiffre_affaires" and x.central is not None and x.colonne.startswith("FY"):
            passe.setdefault(x.colonne, {})[x.ligne[1]] = x.central
    fins: dict[str, float] = {}
    for (li, var), val in (_valeurs(d.developpement).items() if d.developpement is not None and d.developpement.etat == R.EN_VIGUEUR else ()):
        if var == "fin_d_exclusivite":
            fins[li[0]] = max(fins.get(li[0], 0.0), val[""][1])
    noms = {x.cle: x.nom for x in d.k.lignes}
    grosse = max((e for e in PA.feuilles(d.k, d.ventes) if e.etat == R.EN_VIGUEUR and e.contenu.get("annees")), key=lambda e: e.contenu["annees"][-1]["central"], default=None)
    return {"ligne_principale": list(grosse.ligne) if grosse else [], "noms": {x.cle[1]: x.nom for x in d.k.lignes if x.cle[0] == "#couts"}, "normal": {li[1]: list(val[""]) for (li, var), val in s.items() if li[0] == "#couts" and var == "part_normative" and "" in val},
            "passe": [{"fin": exercices[c], "parts": p} for c, p in sorted(passe.items())],
            "sans_fin": [{"ligne": list(e.ligne), "nom": noms.get(e.ligne, " × ".join(e.ligne)), "croissance": g[""][1], "fin": fins[e.ligne[0]]} for e in d.ventes
                         if e.etat == R.EN_VIGUEUR and e.ligne[0] in fins and (g := s.get((e.ligne, "croissance_de_long_terme"))) and g[""][1] >= 0]}


def plan(d: Dossier) -> dict[str, Any] | None:
    """Le plan chiffré de la société, pour qui l'éprouve d'ensemble (M9) : ventes et coûts de chaque année (bas, central, haut), trésorerie, fonds de
    roulement et actions publiés. None tant que les ventes ou les coûts manquent."""
    v, s = ventes(d), _valeurs(d.societe)
    if v["manquent"] or not s:
        return None
    pub = lambda ligne, var: max(((c, x) for x in d.k.cases if x.ligne == ligne and x.variable == var and x.central is not None and (c := next((z for z in d.k.colonnes_publiees() if z.id == x.colonne), None))),  # noqa: E731
                                 key=lambda z: z[0].fin, default=None)
    caisse = pub(("#societe", "tresorerie"), "tresorerie_nette")
    exercices = [c for c in d.k.colonnes_publiees() if c.id.startswith("FY")]
    fr = next((x.central * (t if x.variable == "part_du_chiffre_affaires" else 1.0) for c in sorted(exercices, key=lambda z: z.fin, reverse=True) for x in d.k.cases
               if x.ligne == ("#couts", "besoin_en_fonds_de_roulement") and x.colonne == c.id and x.central is not None
               and (t := next((r.total for r in d.k.raccords if r.colonne == c.id), None)) is not None), None)
    actions = next((x.central for x in d.k.cases if x.ligne == ("#societe", "actions") and x.variable == "nombre_d_actions" and x.central), None)
    annees = []
    for c in v["colonnes"]:
        t = v["total"].get(c["id"])
        if t is None:
            return None
        couts = {z[1]: ("part" if var in ("part_du_chiffre_affaires", "taux_d_impot") else "montant", list(val[c["id"]])) for (z, var), val in s.items()
                 if z[0] == "#couts" and c["id"] in val and var in ("part_du_chiffre_affaires", "taux_d_impot", "montant_annuel")}
        jours = (date.fromisoformat(c["fin"]) - date.fromisoformat(caisse[0].fin)).days if caisse else 365
        annees.append({"id": c["id"], "fin": c["fin"], "ventes": list(_t(t)), "couts": couts, "dilution": list(s.get((("#societe", "actions"), "dilution_nette"), {}).get(c["id"], ())),
                       "part_a_courir": min(1.0, max(0.0, jours / 365))})
    return {"monnaie": CN.signe(d.k.monnaie), "rang": d.societe.rang, "annees": annees, "tresorerie": caisse[1].central if caisse else None, "tresorerie_le": caisse[0].fin if caisse else "", "fonds_de_roulement": fr,
            "actions": actions, "hors_du_plan": [x.nom for x in en_developpement(d.k)], **_au_dela(d, s)}


def matiere(d: Dossier) -> dict[str, Any]:
    """Pour qui éprouve l'enquête (M9) : les cases qu'elle a estimées, réunies par passage (un passage voit les mêmes faits pour toutes ses cases), les faits en
    vigueur du carnet, et ceux que chaque passage avait sous les yeux. Les produits à venir n'y sont pas : leur passage ne garde que les faits EMPLOYÉS."""
    noms = {x.cle: x.nom for x in d.k.lignes}
    cases, vus = [], {}
    for e in d.ventes:
        if e.etat == R.EN_VIGUEUR and e.contenu.get("vus"):
            groupe = "ventes:" + "|".join(e.ligne)
            cases.append({"groupe": groupe, "ligne": list(e.ligne), "variable": Q.VENTES, "nom": f"ventes de « {noms.get(tuple(e.ligne), ' × '.join(e.ligne))} », cinq prochaines années"})
            vus[groupe] = sorted(e.contenu["vus"])
    if d.societe is not None:
        vus["societe"] = sorted(d.societe.contenu["faits"])
        ref, lignes = m7.referentiel()["variables"], {}
        for h in d.societe.contenu["hypotheses"]:
            if h["ligne"][0].startswith("#"):
                lignes.setdefault(tuple(h["ligne"]), (h["variable"], h["nom"]))
        cases += [{"groupe": "societe", "ligne": list(li), "variable": v, "nom": f"{n} ({ref[v]['libelle']}), cinq prochaines années et niveau normal"} for li, (v, n) in lignes.items()]
    faits = [{"cle": x.fait.cle, "rang": x.rang, "quoi": x.fait.quoi, "perimetre": x.fait.perimetre, "publie": x.fait.publie, "periode": x.fait.periode or x.fait.fin, "prevu": x.fait.statut == CN.PREVU, "valeur": x.fait.central,
              "aux_comptes": x.fait.statut == CN.REALISE and x.fait.portee == CN.SOCIETE and x.fait.genre_d_unite == "$" and bool(x.fait.debut), "debut": x.fait.debut, "fin": x.fait.fin, "mesure": [list(z) for z in x.fait.dimension] + [x.fait.genre_d_unite],
              "phrase": x.fait.preuve.phrase[:300], "publie_le": x.fait.preuve.publie_le, "adresse": x.fait.preuve.adresse} for x in d.carnet.faits]
    return {"monnaie": CN.signe(d.k.monnaie), "cases": cases, "vus": vus, "faits": faits}


# ── Les jugements et ce qu'ils pèsent ───────────────────────────────────────────────────────────────
def _jugement(genre: str, rang: int, ligne: Any, nom: str, jug: str, quoi: str, unite: str, valeurs: Mapping[str, Trio], effet: float, appui: str, **kw: Any) -> dict[str, Any]:
    return {"genre": genre, "rang": rang, "ligne": list(ligne), "nom": nom, "jugement": jug, "quoi": quoi, "unite": unite, "valeurs": {i: dict(zip(CHAMPS, t)) for i, t in valeurs.items()},
            "effet": abs(effet), "appui": appui, **kw}


def _dans_un_calcul(x: Mapping[str, Any], calcul: str, terme: Mapping[str, Any]) -> float:
    """Ce que la fourchette d'un jugement déplace dans le chiffre de l'année, les autres chemins compris."""
    try:
        def fait(v: float) -> float:
            return CO.recalculer(x, CO.Correction(CO.VENTES, 0, ("", ""), f"{calcul}.{terme['id']}", (), (v, v, v), ""))["central"]
        return fait(terme["haut"]) - fait(terme["bas"])
    except (R.EstimationRefusee, ValueError, ZeroDivisionError):
        return float(terme.get("poids") or 0) * (x["haut"] - x["bas"])


def jugements(d: Dossier, v: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Tous les jugements rangés, du plus au moins lourd."""
    ref, var = coeur.referentiel()["synthese"], m7.referentiel()["variables"]
    noms = {x.cle: x.nom for x in d.k.lignes}
    s = _valeurs(d.societe if d.societe and d.societe.etat == R.EN_VIGUEUR else None)
    cols = [c["id"] for c in v["colonnes"]]
    ca = {i: t["central"] for i, t in v["total"].items()}
    n = max(1, len(cols))
    # Un dollar de ventes de plus ne laisse au résultat que ce que les coûts proportionnels ne prennent pas.
    marge = {c: max(0.0, 1 - sum(val.get(c, (0, 0, 0))[1] for (li, w), val in s.items() if li[0] == "#couts" and li[1] in ref["charges"] and w == "part_du_chiffre_affaires")) for c in cols}
    m_fin = marge[cols[-1]] if cols else 1.0
    fixes = {c: sum(val.get(c, (0, 0, 0))[1] for (li, w), val in s.items() if li[0] == "#couts" and li[1] in ref["charges"] and w == "montant_annuel") for c in cols}
    op = {c: ca.get(c, 0.0) * marge[c] - fixes[c] for c in cols}
    taux = next((val for (li, w), val in s.items() if w == "taux_d_impot"), {})
    out: list[dict[str, Any]] = []
    for e in d.ventes:
        if e.etat != R.EN_VIGUEUR:
            continue
        par: dict[tuple[str, str], dict[str, Any]] = {}
        for a in e.contenu["annees"]:
            for c in a["calculs"]:
                for t in c["termes"]:
                    if t["genre"] == "jugement":
                        z = par.setdefault((c["nom"], t["id"]), {"quoi": t["quoi"], "unite": t["unite"], "valeurs": {}, "effet": 0.0, "appui": t["appui"]})
                        z["valeurs"][a["colonne"]] = _t(t)
                        # Une part qui grandit prend sur sa ligne sœur : le total de la société, celui du parent, ne bouge pas.
                        z["effet"] += 0.0 if e.contenu.get("partage") else _dans_un_calcul(a, c["nom"], t) * marge.get(a["colonne"], 1.0) / n
        out += [_jugement(CO.VENTES, e.rang, e.ligne, noms.get(e.ligne, " × ".join(e.ligne)), f"{c}.{t}", z["quoi"], z["unite"], z["valeurs"], z["effet"], z["appui"],
                          corrigeable=c != "" and not c[0].isupper() and " " not in c) for (c, t), z in par.items()]
    if d.societe and d.societe.etat == R.EN_VIGUEUR:
        normal = {tuple(x["ligne"]): x for x in d.societe.contenu["hypotheses"] if x["variable"] == "part_normative"}
        for x in d.societe.contenu["hypotheses"]:
            li, w, val = (x["ligne"][0], x["ligne"][1]), x["variable"], {z["colonne"]: _t(z) for z in x["valeurs"]}
            if w == "part_normative" and any(tuple(z["ligne"]) == li and z["variable"] != w for z in d.societe.contenu["hypotheses"]):
                continue                                # le niveau normal se lit avec les années de la même ligne : un seul jugement
            large = {c: t[2] - t[0] for c, t in val.items()}
            traite = ref["effet_des_couts"].get(li[1], "")
            if w == "part_du_chiffre_affaires":
                f = 0.0
                for i, c in enumerate(cols):
                    base = ca.get(c, 0.0)
                    if traite == "variation":          # un besoin en fonds de roulement ne coûte que ce dont il grandit
                        base -= ca.get(cols[i - 1], 0.0) if i else 0.0
                    elif traite == "economie_d_impot":  # un amortissement ne sort pas de caisse : il réduit l'impôt
                        base *= taux.get(c, (0, 0, 0))[1]
                    f += abs(large.get(c, 0.0) * base) / n
            elif w == "part_normative":
                f = large[""] * (max(0.0, op.get(cols[-1], 0.0)) if li[1] == "impot" else ca.get(cols[-1], 0.0) * (0.0 if traite else 1.0)) if cols else 0.0
            elif w == "taux_d_impot":
                f = sum(large.get(c, 0.0) * max(0.0, op[c]) for c in cols) / n
            elif w == "dilution_nette":                 # ce que les actions nouvelles prennent au résultat de chaque ancienne
                f = sum(sum(large.get(z, 0.0) for z in cols[:i + 1]) * ca.get(c, 0.0) * marge[c] for i, c in enumerate(cols)) / n
            elif w == "croissance_de_long_terme":        # les cinq années qui suivent, depuis la dernière année détaillée
                e = next((z["annees"].get(cols[-1]) for z in v["lignes"] if tuple(z["ligne"]) == li), None) if cols else None
                montant = _valeurs(d.societe).get((li, "montant_annuel"), {}).get(cols[-1] if cols else "", (0, 0, 0))[1]
                base = e["central"] * m_fin if e else montant
                f = base * statistics.fmean((1 + val[""][2]) ** t - (1 + val[""][0]) ** t for t in range(1, 6))
            else:
                f = sum(large.values()) / n
            out.append(_jugement(CO.SOCIETE, d.societe.rang, li, x["nom"], w, var.get(w, {}).get("libelle", w), var.get(w, {}).get("unite", ""), val, f, x["appui"], corrigeable=True, calculees=x.get("calculees") or [],
                                 normal=dict(zip(CHAMPS, _t(normal[li]["valeurs"][0]))) if li in normal and w != "part_normative" else None))
    if d.developpement and d.developpement.etat == R.EN_VIGUEUR:
        h = _valeurs(d.developpement)
        vie = float(ref["annees_de_vie_d_un_produit"])
        for x in d.developpement.contenu["hypotheses"]:
            li, w, t = (x["ligne"][0], x["ligne"][1]), x["variable"], _t(x["valeurs"][0])
            pic, p = h.get((li, PIC), {}).get("", (0, 0, 0))[1], h.get((li, "probabilite_de_succes"), {}).get("", (0, 0, 0))[1]
            if w == PIC and x.get("calculs"):
                for c in x["calculs"]:
                    for z in c["termes"]:
                        if z["genre"] == "jugement":
                            f = _dans_un_calcul({**x["valeurs"][0], "calculs": x["calculs"]}, c["nom"], z) * p * m_fin
                            out.append(_jugement(CO.DEVELOPPEMENT, d.developpement.rang, li, x["nom"], f"{c['nom']}.{z['id']}", z["quoi"], z["unite"], {"": _t(z)}, f, z["appui"], corrigeable=True))
                continue
            f = {"probabilite_de_succes": (t[2] - t[0]) * pic, PIC: (t[2] - t[0]) * p}.get(w, (t[2] - t[0]) / vie * pic * p) * m_fin       # une année de vente gagnée ou perdue
            out.append(_jugement(CO.DEVELOPPEMENT, d.developpement.rang, li, x["nom"], w if w != PIC else CO.ENTIER, var.get(w, {}).get("libelle", w), var.get(w, {}).get("unite", ""), {"": t}, f, x["appui"],
                                 corrigeable=True, preuve=list(x.get("preuve") or ())))
    for x in out:
        q, _, ecart = x["quoi"].partition(" — différence relevée : ")
        x["quoi"] = f"ajustement du chiffre publié à ce que la ligne demande : {ecart}" if ecart else q.split(" — indice d'un")[0].split(". La base, vos 100 %")[0]
    return sorted((x for x in out if math.isfinite(x["effet"])), key=lambda x: (-x["effet"], x["genre"], x["nom"], x["jugement"]))


def developpement(d: Dossier) -> list[dict[str, Any]]:
    """Les produits à venir : ventes au pic si approuvé, chance d'arriver, et ce que cela fait en espérance."""
    if d.developpement is None:
        return []
    par: dict[tuple[str, str], dict[str, Any]] = {}
    for x in d.developpement.contenu["hypotheses"]:
        z = par.setdefault((x["ligne"][0], x["ligne"][1]), {"ligne": x["ligne"], "nom": x["nom"]})
        z[x["variable"]] = dict(zip(CHAMPS, _t(x["valeurs"][0])))
        if x["variable"] == PIC:
            z |= {"signaux": x.get("signaux") or [], "calculs": x.get("calculs") or []}
    for z in par.values():
        if PIC in z and "probabilite_de_succes" in z:
            z["espere"] = z[PIC]["central"] * z["probabilite_de_succes"]["central"]
    return sorted(par.values(), key=lambda z: -z.get("espere", 0.0))


def exceptions(d: Dossier, v: Mapping[str, Any], a: Mapping[str, Any]) -> list[dict[str, str]]:
    """Ce qui sort de l'ordinaire, et rien d'autre."""
    out = [{"ou": x["nom"], "quoi": f"à refaire : {x['motif']}" if x["etat"] == R.PERIMEE else x["motif"]} for x in v["lignes"] if x["etat"] not in (R.EN_VIGUEUR, "tendance")]
    if a.get("hors"):
        out.append({"ou": "L'année qui vient", "quoi": f"{a['verdict']} ({a['consensus']['dit']})"})
    r = coeur.referentiel()["repere"]
    for c in v["colonnes"]:                            # le consensus porte souvent deux années : la suivante se confronte aussi
        t, k_ = v["total"].get(c["id"]), d.k.case(tuple(r["ligne"]), r["consensus"], c["id"])
        if c["id"] != a.get("colonne") and t and k_ is not None and k_.central is not None and not v["manquent"] and not k_.bas <= t["central"] <= k_.haut:
            out.append({"ou": f"Exercice clos le {c['fin']}", "quoi": f"notre total ({t['central'] / 1e9:,.1f} Md{CN.signe(d.k.monnaie)}) sort de la fourchette du consensus ({k_.bas / 1e9:,.1f} à {k_.haut / 1e9:,.1f} Md{CN.signe(d.k.monnaie)})"})
    for e in d.ventes:
        if e.etat == R.EN_VIGUEUR:
            nom = next((x["nom"] for x in v["lignes"] if tuple(x["ligne"]) == e.ligne), PA._nom(d.k, e.ligne))
            out += [{"ou": nom, "quoi": s} for s in e.contenu["signaux"]]
            out += [{"ou": f"{nom}, {z['colonne']}", "quoi": s} for z in e.contenu["annees"] for s in z["signaux"]]
            out += [{"ou": f"{nom}, {z['colonne']}", "quoi": "aucune estimation : " + " ; ".join(z["motifs"])[:300]} for z in e.contenu["manquent"]]
            out += [{"ou": f"{nom}, {z['colonne']}", "quoi": "le chiffre sort d'une formule libre, hors des calculs éprouvés : à relire"} for z in e.contenu["annees"] if any(" " in c["nom"] for c in z["calculs"])]
    for h, quoi in ((d.societe, "Coûts et société"), (d.developpement, "Produits à venir")):
        if h is None:
            if quoi == "Coûts et société" or en_developpement(d.k):
                out.append({"ou": quoi, "quoi": "pas encore jugés"})
            continue
        if h.etat != R.EN_VIGUEUR:
            out.append({"ou": quoi, "quoi": f"à refaire : {h.motif}"})
            continue
        out += [{"ou": quoi, "quoi": s} for s in (*h.contenu.get("manques", ()), *h.contenu.get("signaux", ()))]
        out += [{"ou": x["nom"], "quoi": s} for x in h.contenu["hypotheses"] for s in x.get("signaux") or ()]
    vus = {tuple(x["ligne"]) for x in developpement(d) if PIC in x}
    if d.developpement and d.developpement.etat == R.EN_VIGUEUR:
        out += [{"ou": x.nom, "quoi": "ventes au pic non chiffrées"} for x in en_developpement(d.k) if x.cle not in vus]
    out += [{"ou": "Carnet de faits", "quoi": z.motif} for z in d.carnet.contradictions if _employes(d) & {f.fait.cle for f in d.carnet.faits if f.rang in (z.a, z.b)}]
    out = [{z: en_clair(t, d.k) for z, t in x.items()} for x in out]
    return [dict(x) for x in dict.fromkeys(tuple(sorted(x.items())) for x in out)]


NOMS_DES_CALCULS = {"prolonger_les_ventes": "prolongation des ventes récentes", "abonnes_prix": "abonnés × prix", "clients_prix_duree": "clients × part × durée × prix",
                    "depense_des_clients": "budget des clients × part", "suite_de_l_annee": "prolongation depuis l'année d'avant", "part_du_parent": "part de l'activité publiée", "solde_du_parent": "ce qui reste de l'activité publiée", "clients_par_filtres": "clients filtrés × part × durée × prix"}


def en_clair(texte: str, k: m7.Classeur) -> str:
    """Un signal dit avec les mots du gérant : le nom du calcul, l'exercice."""
    for c, n in NOMS_DES_CALCULS.items():
        texte = texte.replace(c, n)
    fins = {c.id: f"exercice {c.fin[:7]}" for c in k.colonnes if c.genre == m7.PROJECTION}
    return re.sub(r"\b[AC]\d{1,2}\b", lambda m: fins.get(m[0], m[0]), texte)


def _employes(d: Dossier) -> set[str]:
    return {f for h in (*d.ventes, d.societe, d.developpement) if h is not None and h.etat == R.EN_VIGUEUR for f in h.contenu["faits"]}


def _au_classeur(d: Dossier, gs: Sequence[Mapping[str, Any]]) -> int:
    """Combien de ces chiffres sont déjà au classeur, à l'identique."""
    par = {(c.ligne, c.variable, c.colonne): (c.bas, c.central, c.haut) for c in d.retenu.cases}
    return sum(par.get((tuple(g["ligne"]), g["variable"], g["colonne"])) == (g["bas"], g["central"], g["haut"]) for g in gs)


def en_vigueur(d: Dossier) -> list[tuple[str, Any]]:
    """Ce que votre accord porterait au classeur : genre et objet, dans l'ordre."""
    return [*((CO.VENTES, e) for e in PA.feuilles(d.k, d.ventes) if e.etat == R.EN_VIGUEUR), *((g, h) for g, h in ((CO.SOCIETE, d.societe), (CO.DEVELOPPEMENT, d.developpement)) if h is not None and h.etat == R.EN_VIGUEUR)]


def corriger(d: Dossier, corrections: Sequence[Any]) -> Dossier:
    """Le même dossier, vos corrections appliquées ; refusé si l'une d'elles ne vise rien de rangé en vigueur."""
    from dataclasses import replace
    cs = [CO.lire(c) for c in corrections]
    restent = list(cs)
    ventes_ = []
    for e in d.ventes:
        siens = [c for c in cs if c.genre == CO.VENTES and c.ligne == e.ligne and c.rang == e.rang and e.etat == R.EN_VIGUEUR]
        restent = [c for c in restent if c not in siens]
        ventes_.append(CO.corriger_ventes(e, siens) if siens else e)
    hs = {}
    for g, h in ((CO.SOCIETE, d.societe), (CO.DEVELOPPEMENT, d.developpement)):
        siens = [c for c in cs if h is not None and c.genre == g and c.rang == h.rang and h.etat == R.EN_VIGUEUR]
        restent = [c for c in restent if c not in siens]
        hs[g] = CO.corriger_hypotheses(h, d.k, siens) if siens else h
    if restent:
        raise R.EstimationRefusee(f"« {restent[0].jugement} » : l'estimation que vous corrigez n'est plus celle-là, rechargez la page")
    return replace(d, ventes=tuple(PA.suivre(ventes_, d.k)), societe=hs[CO.SOCIETE], developpement=hs[CO.DEVELOPPEMENT])


def vue(d: Dossier, classeur: str) -> dict[str, Any]:
    """La page entière, prête à montrer."""
    r = coeur.referentiel()["synthese"]
    v = ventes(d)
    a = annee_qui_vient(d, v)
    js = jugements(d, v)
    tete, reste = js[:int(r["moteurs"])], js[int(r["moteurs"]):]
    k_ = cle(d, classeur)
    sondage = sorted(reste, key=lambda x: hashlib.sha256(f"{k_}|{x['nom']}|{x['jugement']}".encode()).hexdigest())[:int(r["sondage"])]
    portes = []
    for g, h in en_vigueur(d):
        gs = R.gestes(h)
        portes.append({"genre": g, "rang": h.rang, "le": h.le, "nom": " × ".join(h.ligne) if g == CO.VENTES else "coûts et société" if g == CO.SOCIETE else "produits à venir", "chiffres": len(gs), "au_classeur": _au_classeur(d, gs)})
    return {"cle": k_, "signe": CN.signe(d.k.monnaie), "monnaie": d.k.monnaie or "USD", "plan": plan(d), "ventes": v, "annee": a, "resultat": resultat(d, v), "jugements": tete, "sondage": sondage, "autres": len(reste) - len(sondage), "tous": js, "developpement": developpement(d),
            "exceptions": exceptions(d, v, a), "accord": portes, "a_accepter": sum(x["chiffres"] - x["au_classeur"] for x in portes)}


# ── Lire, apercevoir, signer ────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Depots:
    """Les rangements de la page, sur la connexion de l'appelant."""
    estimations: Any
    hypotheses: Any
    carnet: Any
    classeurs: Any


async def ouvrir(ds: Depots, vue_classeur: m7.VueClasseur, *, le: str) -> Dossier | None:
    """Le dossier rangé, contre le classeur en vigueur ; None sans classeur."""
    if vue_classeur.rangee is None:
        return None
    k, em = vue_classeur.rangee.classeur, vue_classeur.emetteur
    lu = await CN.lire(ds.carnet, em, le=le)
    retenu, _ = m7.retenir(k, [i.geste for i in m7.gestes_en_vigueur(await m7.journal(ds.classeurs, em))])
    k = PU.completer(k, lu)                       # les trimestres publiés en texte ; vos gestes, eux, portent sur le classeur rangé
    es = await R.lire(ds.estimations, ds.carnet, k, em)
    return Dossier(k, retenu, es, await R.lire_hypotheses(ds.hypotheses, ds.carnet, k, em, es), await R.lire_hypotheses(ds.hypotheses, ds.carnet, k, em, es, R.DEVELOPPEMENT), lu)


async def montrer(ds: Depots, vue_classeur: m7.VueClasseur, *, le: str, cle_: str = "", corrections: Sequence[Any] = ()) -> dict[str, Any]:
    """La page ; avec des `corrections`, ce qu'elle deviendrait (`avant` : la page sans elles). Rien d'écrit."""
    d = await ouvrir(ds, vue_classeur, le=le)
    tete = {"emetteur": vue_classeur.emetteur, "attente": vue_classeur.attente, "erreur": vue_classeur.erreur, "motif_min": int(m7.referentiel()["gestes"]["motif_min"])}
    if d is None or vue_classeur.rangee is None:
        return {**tete, "page": None}
    c = vue_classeur.rangee.cle
    if not corrections:
        return {**tete, "page": vue(d, c)}
    if cle_ != cle(d, c):
        raise R.EstimationRefusee("la page a changé depuis que vous l'avez ouverte : rechargez-la")
    return {**tete, "page": {**vue(corriger(d, corrections), c), "cle": cle_}, "avant": vue(d, c)}


async def refaire(ds: Depots, vue_classeur: m7.VueClasseur, jeux: Sequence[Sequence[Any]], *, le: str) -> list[dict[str, Any] | None]:
    """La page, une fois par jeu de corrections, depuis une seule lecture du dossier ; None pour un jeu qui ne s'applique plus. Rien d'écrit."""
    d = await ouvrir(ds, vue_classeur, le=le)
    out: list[dict[str, Any] | None] = []
    for cs in jeux:
        try:
            out.append(vue(corriger(d, cs), vue_classeur.rangee.cle) if d is not None and vue_classeur.rangee is not None else None)
        except (R.EstimationRefusee, Q.CA.FormuleRefusee):
            out.append(None)
    return out


async def signer(ds: Depots, vue_classeur: m7.VueClasseur, *, cle_: str, corrections: Sequence[Any], auteur: str, le: str) -> int:
    """VOTRE accord, en un geste pour la société : vos corrections se rangent comme une estimation de plus, à votre nom, puis tout ce qui est en
    vigueur entre au classeur par les gestes de M7. Rend le nombre de chiffres entrés. À appeler dans une transaction : un refus annule tout."""
    if not str(auteur or "").strip() or str(auteur).startswith("systeme"):
        raise R.EstimationRefusee("accepter une estimation est votre geste : un auteur humain est exigé")
    d = await ouvrir(ds, vue_classeur, le=le)
    if d is None or vue_classeur.rangee is None:
        raise R.EstimationRefusee("aucun classeur en vigueur pour cette société")
    k = vue_classeur.rangee.cle
    if cle_ != cle(d, k):
        raise R.EstimationRefusee("la page a changé depuis que vous l'avez ouverte : relisez-la avant de donner votre accord")
    if corrections:
        c = corriger(d, corrections)
        neufs = {a.rang: await R.reprendre(ds.estimations, b, auteur=auteur, le=le) for a, b in zip(d.ventes, c.ventes) if a is not b}
        for a, b in ((d.societe, c.societe), (d.developpement, c.developpement)):
            # Les coûts restent jugés sur les ventes que vous venez de corriger : le jugement suit leur nouveau numéro, il n'est pas périmé.
            suit = b is not None and b.etat == R.EN_VIGUEUR and bool(set(b.contenu["estimations"]) & set(neufs))
            if b is not None and (a is not b or suit):
                await R.reprendre(ds.hypotheses, b, auteur=auteur, le=le, estimations=sorted(neufs.get(x, x) for x in b.contenu["estimations"]))
        d = await ouvrir(ds, vue_classeur, le=le)
        assert d is not None
    n = 0
    for _, h in en_vigueur(d):
        gs = R.gestes(h)
        if _au_classeur(d, gs) < len(gs):
            n += len(await R.accepter(h, classeurs=ds.classeurs, vue=vue_classeur, classeur=k, auteur=auteur, le=le))
    if not n:
        raise R.EstimationRefusee("rien à porter au classeur : tout y est déjà, ou rien n'est en vigueur")
    return n
