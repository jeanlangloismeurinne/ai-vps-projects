"""Vos corrections sur une estimation rangée : un jugement changé, l'année recalculée. Rien n'est écrit ici.

*Ce que ferait un vrai fonds* : le gérant relit la note, change une hypothèse, voit le total bouger, puis signe. La note de l'analyste reste au
dossier telle qu'il l'a écrite ; ce que le gérant a changé, et pourquoi, est dit à côté.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Any, Mapping, Sequence

from app.modules.calcul import contrat as CA
from app.modules.classeur import contrat as m7

from . import coeur, enquete as Q, societe
from .rangement import EstimationRangee, EstimationRefusee, HypothesesRangees

CHAMPS = {"rang", "genre", "ligne", "jugement", "annees", "bas", "central", "haut", "motif"}
VENTES, SOCIETE, DEVELOPPEMENT = "ventes", "societe", "developpement"
ENTIER = "chiffre"                       # corriger le chiffre lui-même, sans passer par un jugement


@dataclass(frozen=True)
class Correction:
    """`genre` et `rang` : ce que vous corrigez ; `jugement` : « <calcul>.<terme> » dans un calcul, le nom de la variable pour une hypothèse, ou
    « chiffre » ; `annees` : celles que vous changez, vide pour toutes."""
    genre: str
    rang: int
    ligne: tuple[str, str]
    jugement: str
    annees: tuple[str, ...]
    trio: tuple[float, float, float]
    motif: str


def lire(d: Any) -> Correction:
    if not isinstance(d, Mapping) or set(d) - CHAMPS:
        raise EstimationRefusee("correction : forme inattendue")
    li, an = d.get("ligne"), d.get("annees") or []
    if d.get("genre") not in (VENTES, SOCIETE, DEVELOPPEMENT) or not isinstance(li, (list, tuple)) or len(li) != 2 or not isinstance(an, (list, tuple)) or not d.get("jugement"):
        raise EstimationRefusee("correction : dites ce que vous corrigez (la ligne, le jugement, les années)")
    ts = [d.get(k) for k in ("bas", "central", "haut")]
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in ts) or not ts[0] <= ts[1] <= ts[2]:  # type: ignore[operator]
        raise EstimationRefusee("correction : bas ≤ central ≤ haut, trois nombres")
    motif = " ".join(str(d.get("motif") or "").split())
    if len(motif) < int(m7.referentiel()["gestes"]["motif_min"]):
        raise EstimationRefusee("correction : dites pourquoi, en une phrase")
    return Correction(str(d["genre"]), int(d.get("rang") or 0), (str(li[0]), str(li[1])), str(d["jugement"]), tuple(str(x) for x in an), tuple(float(x) for x in ts), motif)  # type: ignore[arg-type]


def total(a: Mapping[str, Any]) -> tuple[float, float, float]:
    """Le chiffre d'une année depuis ses calculs : conciliés, puis ajoutés à ce que la ligne a déjà vendu."""
    t = CA.concilier([(c["bas"], c["central"], c["haut"]) for c in a["calculs"]])
    if not a.get("deja"):
        return t
    q = CA.Question("", Q.FLUX, (date.fromisoformat(a["deja"]["jusqu_au"]) + timedelta(days=1)).isoformat(), a["fin"])
    return Q.total(t, q, (a["deja"]["montant"], a["deja"]["jusqu_au"]))


def _dit(c: Correction, quoi: str) -> str:
    return f"{quoi} : {c.trio[0]:.4g} / {c.trio[1]:.4g} / {c.trio[2]:.4g} — {c.motif}"


def recalculer(x: Mapping[str, Any], c: Correction, *, avec_total: Any = total) -> dict[str, Any]:
    """`x` : une année, ou des ventes au pic (bas, central, haut, calculs). Le même, corrigé ; refusé si l'on n'en retrouve pas d'abord le chiffre."""
    x = json.loads(json.dumps(x))
    x.setdefault("corrections", [])
    if c.jugement == ENTIER:
        if c.trio[0] < 0:
            raise EstimationRefusee("des ventes ne sont pas négatives")
        x.update(zip(("bas", "central", "haut"), c.trio))
        x["corrections"].append(_dit(c, "chiffre repris"))
        return x
    calcul, _, terme = c.jugement.partition(".")
    if not x.get("calculs") or not any(z["nom"] == calcul for z in x["calculs"]):
        raise EstimationRefusee(f"« {calcul} » n'est pas un calcul de cette estimation" if x.get("calculs") else "le calcul n'est pas rangé avec ce chiffre : corrigez le chiffre lui-même")
    if any(abs(a - x[k]) > 1e-6 * abs(x[k]) for a, k in zip(avec_total(x), ("bas", "central", "haut"))):
        raise EstimationRefusee("les calculs rangés ne redonnent pas le chiffre rangé : corrigez le chiffre lui-même")
    try:
        x["calculs"] = [CA.recalculer(z, {terme: c.trio}) if z["nom"] == calcul else z for z in x["calculs"]]
    except CA.FormuleRefusee as exc:
        raise EstimationRefusee(str(exc)) from None
    x.update(zip(("bas", "central", "haut"), avec_total(x)))
    quoi = next(t["quoi"] for z in x["calculs"] if z["nom"] == calcul for t in z["termes"] if t["id"] == terme)
    x["corrections"].append(_dit(c, quoi.split(". La base")[0].split(" — indice")[0].split(" — différence")[0]))
    return x


def corriger_ventes(e: EstimationRangee, cs: Sequence[Correction]) -> EstimationRangee:
    if (e.contenu.get("partage") or {}).get("solde"):
        raise EstimationRefusee("cette ligne se déduit de l'activité publiée et de ses autres lignes : corrigez l'une d'elles, elle suivra")
    an = {a["colonne"]: a for a in e.contenu["annees"]}
    for c in cs:
        visees = c.annees or tuple(i for i, a in an.items() if c.jugement == ENTIER or any(z["nom"] == c.jugement.partition(".")[0] for z in a["calculs"]))
        if not visees or set(visees) - set(an):
            raise EstimationRefusee("cette année, ou ce calcul, n'est pas dans l'estimation")
        if c.jugement == ENTIER and len(visees) > 1:
            raise EstimationRefusee("un chiffre se reprend une année à la fois")
        for i in visees:
            an[i] = recalculer(an[i], c)
    # Une année prolongée depuis la précédente suit sa correction.
    ordre = [a["colonne"] for a in e.contenu["annees"]]
    for x, y in zip(ordre, ordre[1:]):
        if any(z["nom"] == "suite_de_l_annee" for z in an[y]["calculs"]) and not any(c.jugement == ENTIER and y in c.annees for c in cs):
            t = (an[x]["bas"], an[x]["central"], an[x]["haut"])
            an[y] = {**an[y], "calculs": [CA.recalculer(z, {"ventes_annee_avant": t}) if z["nom"] == "suite_de_l_annee" else z for z in an[y]["calculs"]]}
            an[y].update(zip(("bas", "central", "haut"), total(an[y])))
        an[y] = _suivre(an[x], an[y], repris=any(c.jugement == ENTIER and y in c.annees for c in cs))
    return replace(e, contenu={**e.contenu, "annees": [an[a["colonne"]] for a in e.contenu["annees"]]})


def _suivre(x: Mapping[str, Any], y: dict[str, Any], *, repris: bool) -> dict[str, Any]:
    """Un facteur cumulé d'année en année (le budget des clients, le nombre d'abonnés) suit la correction de l'année d'avant."""
    if repris:
        return y
    laisse = {z["nom"]: CA.cumul(z) for z in x["calculs"]}
    neufs = []
    for z in y["calculs"]:
        t = next((t for t in z["termes"] if t["id"] == CA.DEJA), None)
        v = laisse.get(z["nom"])
        bouge = t is not None and v is not None and any(abs(a / t[k] - 1) > 1e-9 for a, k in zip(v, ("bas", "central", "haut")))
        neufs.append(CA.recalculer(z, {CA.DEJA: v}) if bouge else z)
    if neufs == y["calculs"]:
        return y
    y = {**y, "calculs": neufs}
    y.update(zip(("bas", "central", "haut"), total(y)))
    return y


def corriger_hypotheses(h: HypothesesRangees, k: m7.Classeur, cs: Sequence[Correction]) -> HypothesesRangees:
    hs = json.loads(json.dumps(h.contenu["hypotheses"]))
    pentes = coeur.referentiel()["pente"]["methodes"].values()
    proj = [c.id for c in k.colonnes if c.genre == m7.PROJECTION]
    for c in cs:
        variable = "ventes_au_pic" if "." in c.jugement or c.jugement == ENTIER else c.jugement
        i = next((n for n, x in enumerate(hs) if tuple(x["ligne"]) == c.ligne and x["variable"] == variable), None)
        if i is None:
            raise EstimationRefusee("cette hypothèse n'est pas dans ce jugement")
        x = hs[i]
        if variable == "ventes_au_pic":
            v = recalculer({**x["valeurs"][0], "calculs": x.get("calculs"), "corrections": x.get("corrections") or []}, c)
            x.update(valeurs=[{"colonne": "", **{z: v[z] for z in ("bas", "central", "haut")}}], calculs=v["calculs"], corrections=v["corrections"])
            continue
        if m := societe.borne(variable, *c.trio) or (variable == "probabilite_de_succes" and not (0 <= c.trio[0] and c.trio[2] <= 1) and "une probabilité va de 0 à 1"):
            raise EstimationRefusee(f"{variable.replace('_', ' ')} : {m}")
        cols = {v["colonne"]: v for v in x["valeurs"]}
        if set(c.annees) - set(cols):
            raise EstimationRefusee("cette année n'est pas dans ce jugement")
        for col in c.annees or cols:
            cols[col].update(zip(("bas", "central", "haut"), c.trio))
        x.setdefault("corrections", []).append(_dit(c, variable.replace("_", " ")))
        # Les années tenues par la pente suivent leurs deux bouts, sauf celles que vous venez d'écrire.
        moteur = x if x.get("calculees") else next((y for y in hs if y["ligne"] == x["ligne"] and y.get("calculees")), None) if variable in pentes else None
        arrivee = next((y for y in hs if y["ligne"] == x["ligne"] and y["variable"] in pentes), None)
        if moteur is not None and arrivee is not None and (moteur is not x or c.annees):
            moteur["calculees"] = [z for z in moteur["calculees"] if moteur is not x or z not in c.annees]
            v = {y["colonne"]: y for y in moteur["valeurs"]}
            depart = next(y for y in proj if y in v)
            for col in moteur["calculees"]:
                t = (proj.index(col) - proj.index(depart)) / (len(proj) - 1 - proj.index(depart))
                v[col].update(zip(("bas", "central", "haut"), sorted(v[depart][z] + (arrivee["valeurs"][0][z] - v[depart][z]) * t for z in ("bas", "central", "haut"))))
            if moteur is not x:
                moteur.setdefault("corrections", []).append(_dit(c, "pente refaite vers le niveau normal"))
    return replace(h, contenu={**h.contenu, "hypotheses": hs})
