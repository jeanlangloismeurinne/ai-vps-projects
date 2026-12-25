"""Cœur pur de l'enquête (M8) : son référentiel, le périmètre d'un passage, les coûts qui suivent une pente.

Aucune base, aucun réseau, aucun modèle.
"""
from __future__ import annotations

import json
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
    for k in ("version", "perimetre", "repere", "publies_en_texte", "synthese", "pente", "dossier", "dehors", "enquete", "fond", "societe"):
        exige(k in r, f"section absente : {k}")
    p = r["perimetre"]
    exige(0 < float(p["couverture"]) <= 1, "perimetre.couverture hors de ]0, 1]")
    exige(set(p["genres_toujours"]) <= set(m7.GENRES_DE_LIGNE), "perimetre.genres_toujours : genre inconnu")
    exige(float(p["plafond_dollars_par_passage"]) > 0, "perimetre.plafond_dollars_par_passage ≤ 0")
    exige(0 < float(r["repere"]["couverture_min"]) <= 1, "repere.couverture_min hors de ]0, 1]")
    exige(int(r["synthese"]["moteurs"]) >= 1 and int(r["synthese"]["sondage"]) >= 0, "synthese : effectifs")
    variables, mc = m7.referentiel()["variables"], m7.referentiel()["methodes_des_couts"]
    exige(float(r["pente"]["cassure"]) > 1, "pente.cassure ≤ 1")
    for mid, lt in r["pente"]["methodes"].items():
        exige(mid in mc and lt in (mc[mid].get("convergence") or []), f"pente.methodes : {mid} → {lt} n'est pas une méthode de coût et sa variable de long terme")
    d = r["dossier"]
    exige(len(d["genres"]) > 0 and len(set(d["genres"])) == len(d["genres"]), "dossier.genres : vide ou en double")
    exige("pourcent" in d["echelles"] and "unite" in d["echelles"] and all(float(x) > 0 for x in d["echelles"].values()), "dossier.echelles : unite, pourcent, > 0")
    exige(set(d["mots_d_echelle"]) == set(d["echelles"]) - {"unite", "pourcent"} and all(d["mots_d_echelle"].values()), "dossier.mots_d_echelle : chaque échelle sauf unite et pourcent, au moins un mot")
    exige(int(d["caracteres_max"]) > 0 and int(r["dehors"]["caracteres_max"]) > 0, "caracteres_max ≤ 0")
    exige(set(r["dehors"]["rang_par_critere"].values()) <= {C.TIERS_PUBLIE, C.CABINET_CITE}, "dehors.rang_par_critere : critère d'admission de M1 → tiers_publie ou cabinet_cite")
    exige(set(r["societe"]["bornes"]) <= set(variables), "societe.bornes : variable inconnue du classeur")
    t = r["publies_en_texte"]
    exige(0 < float(t["tolerance"]) < 0.01 and 0.5 < float(t["poids_min"]) < 1 < float(t["poids_max"]), "publies_en_texte : une tolérance d'arrondi, un poids autour de 1")
    f = r["fond"]
    exige(int(f["jours"]) > 0 and int(f["interruptions_max"]) >= 1 and 0 < float(f["plafond_d_un_travail"]) <= float(p["plafond_dollars_par_passage"]), "fond : durées ou plafond")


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


def _poids_des_lignes(classeur: m7.Classeur) -> dict[Cle, tuple[float | None, bool]]:
    out: dict[Cle, tuple[float | None, bool]] = {}
    for c in classeur.commande:
        out.setdefault(_cle(c.ligne), (c.poids, c.au_plus))
    return out


# ── Périmètre (arbitrages n° 1 et 3) ────────────────────────────────────────────────────────────────
def perimetre(classeur: m7.Classeur, *, ref: Mapping[str, Any] | None = None) -> C.Perimetre:
    r = _ref(ref)
    seuil = float(r["perimetre"]["couverture"])
    toujours = set(r["perimetre"]["genres_toujours"])
    statuts_toujours = set(r["perimetre"].get("statuts_toujours", []))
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

    dans, hors, attente = [], [], []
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
        elif c.poids is None and lg is not None and lg.genre == m7.REVENU:
            attente.append(c)                      # pas encore vendue : `developpement` s'en charge
        else:
            hors.append(c)

    dans.sort(key=lambda c: -(c.poids or 0.0))
    return C.Perimetre(dans=tuple(dans), hors=tuple(hors), en_attente=tuple(attente), couverture=couverture, motifs=motifs)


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


