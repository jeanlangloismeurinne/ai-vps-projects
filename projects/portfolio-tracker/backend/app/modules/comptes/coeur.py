"""Cœur du module des comptes (M4) — pur : ni base, ni réseau, ni modèle.

Trois temps, comme chez l'analyste qui reçoit un dossier :
  1. la FAMILLE de comptes : lue dans les comptes publiés (indices du référentiel), recoupée par le code
     d'activité du registre ; votre correction l'emporte ;
  2. les COMPTES au gabarit de la famille : la reconstitution reprise de l'ancien système
     (`socle_comptes.reconstituer`, au registre `reprises`), avec le gabarit et les exceptions de CE
     module ; une famille sans gabarit ne reçoit aucune case ;
  3. ce qui MANQUE, nommé, avec le genre de document de la collecte qui le comblerait.

Les ratios maison se recalculent à la lecture (`ratios`), par la fonction reprise (`ratios_maison`).
Aucun concept comptable, formulaire ni société n'est écrit ici : ils sont dans `referentiel.json` et
`gabarit_*.yaml` (garde : `checks/check_comptes.py` [C1]).
"""
from __future__ import annotations

import json
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

from app.knowledge import ratios_maison as RM
from app.knowledge import socle_comptes as SC

from .contrat import (
    AUTEUR_SYSTEME, FAMILLE_SANS_GABARIT, RECONSTITUES, SANS_DONNEES, VERSION_CONTRAT, Bouclage, Case,
    Classement, Comptes, Famille, Manque, Periode, ReferentielInvalide,
)

ICI = Path(__file__).resolve().parent
ORIGINE_EXCEPTION = "exception"

# Les lignes du gabarit dont la reconstitution reprise a besoin pour ancrer ses périodes (vocabulaire
# MAISON du gabarit, pas des concepts) : le résultat net ancre les exercices, le total de l'actif le bilan.
LIGNE_ANCRE_EXERCICES = "resultat_net"
LIGNE_ANCRE_BILAN = "total_actif"


@lru_cache(maxsize=1)
def referentiel() -> dict[str, Any]:
    with (ICI / "referentiel.json").open(encoding="utf-8") as f:
        return json.load(f)


def _familles() -> dict[str, dict[str, Any]]:
    ref = referentiel()["familles"]
    familles = {f["id"]: f for f in ref["liste"]}
    if ref["par_defaut"] not in familles or familles[ref["par_defaut"]].get("gabarit") is None:
        raise ReferentielInvalide("la famille par défaut doit exister et avoir un gabarit")
    return familles


@lru_cache(maxsize=4)
def _gabarit(nom: str) -> SC.Gabarit:
    return SC.charger_gabarit(ICI / nom)


# ── 1. La famille de comptes ──────────────────────────────────────────────────────────────────────

def _dernier_instant(points: list[Mapping[str, Any]]) -> tuple[str, float] | None:
    """Le dernier instant déposé d'un concept de bilan (le plus récent dépôt à date égale)."""
    instants = [p for p in points or () if not p.get("start") and p.get("end") and p.get("val") is not None]
    if not instants:
        return None
    p = max(instants, key=lambda p: (str(p["end"]), str(p.get("filed") or "")))
    return str(p["end"]), float(p["val"])


def _valeur_a(points: list[Mapping[str, Any]], fin: str) -> float | None:
    a_date = [p for p in points or () if not p.get("start") and str(p.get("end")) == fin
              and p.get("val") is not None]
    if not a_date:
        return None
    return float(max(a_date, key=lambda p: str(p.get("filed") or ""))["val"])


def _indice(faits: Mapping[str, Any], indice: Mapping[str, Any]) -> tuple[float | None, str]:
    """La valeur d'un indice au dernier bilan : Σ concepts ÷ dénominateur. `None` sans dénominateur."""
    base = _dernier_instant(faits.get(indice["rapporte_a"]) or [])
    if base is None or base[1] <= 0:
        return None, "dénominateur non déposé"
    fin, denominateur = base
    vals = [_valeur_a(faits.get(c) or [], fin) for c in indice["concepts"]]
    return sum(v for v in vals if v is not None) / denominateur, fin


def _recoupement(famille: str, code_activite: int | None, familles: dict[str, dict[str, Any]]) -> str:
    if code_activite is None:
        return "pas de code d'activité du registre : aucun recoupement"
    designee = [f["id"] for f in familles.values()
                if any(a <= code_activite <= b for a, b in f.get("codes_activite") or ())]
    if not designee and familles[famille].get("indice") is None:
        return f"code d'activité {code_activite} : concordant (aucune famille particulière)"
    if famille in designee:
        return f"code d'activité {code_activite} : concordant"
    attendue = designee[0] if designee else referentiel()["familles"]["par_defaut"]
    return (f"code d'activité {code_activite} : DÉSACCORD — il désigne la famille « {attendue} » ; "
            "la famille reste celle des comptes, à vérifier")


def determiner_famille(faits: Mapping[str, Any], *, code_activite: int | None = None,
                       correction: Mapping[str, str] | None = None) -> Famille:
    familles = _familles()
    defaut = referentiel()["familles"]["par_defaut"]
    indices: list[tuple[str, float | None, float]] = []
    choisie, motif = defaut, ""
    for f in referentiel()["familles"]["liste"]:
        ind = f.get("indice")
        if ind is None:
            continue
        valeur, fin = _indice(faits, ind)
        indices.append((f["id"], valeur, float(ind["seuil"])))
        if choisie == defaut and valeur is not None and valeur >= float(ind["seuil"]):
            choisie = f["id"]
            motif = (f"{ind['libelle']} = {valeur:.0%} du total de l'actif au {fin} "
                     f"(seuil {float(ind['seuil']):.0%})")
    if choisie == defaut:
        lus = [i for i in indices if i[1] is not None]
        motif = ("aucun indice de famille particulière atteint au dernier bilan ("
                 + ", ".join(f"{i[0]} {i[1]:.0%} < {i[2]:.0%}" for i in lus) + ")") if lus else \
                "aucun indice de famille particulière lisible : famille par défaut"
    recoupement = _recoupement(choisie, code_activite, familles)
    auteur = AUTEUR_SYSTEME
    if correction:
        if correction.get("famille") not in familles:
            raise ReferentielInvalide(f"correction vers une famille inconnue : {correction.get('famille')!r}")
        if not str(correction.get("auteur") or "").strip() or len(str(correction.get("motif") or "").strip()) < 10:
            raise ReferentielInvalide("une correction de famille porte son auteur et son motif")
        motif = (f"corrigée par {correction['auteur']} : {correction['motif']} "
                 f"(le système proposait « {choisie} » : {motif})")
        choisie, auteur = correction["famille"], correction["auteur"]
    f = familles[choisie]
    return Famille(choisie, f["libelle"], f.get("gabarit") is not None, auteur, motif, tuple(indices),
                   recoupement)


# ── 2. Les comptes ────────────────────────────────────────────────────────────────────────────────

def exceptions_de(emetteur: str, gabarit: SC.Gabarit) -> tuple[Classement, ...]:
    """Les exceptions de CET émetteur, validées contre le gabarit : refusées sans motif ni pièce."""
    out: list[Classement] = []
    for e in referentiel().get("exceptions") or ():
        if e.get("emetteur") != emetteur:
            continue
        ligne = gabarit.lignes.get(e.get("ligne"))
        if ligne is None or not ligne.recettes_par_emetteur:
            raise ReferentielInvalide(f"exception de {emetteur} vers « {e.get('ligne')} » : pas une ligne à "
                                      "reclassement du gabarit")
        motif, piece = str(e.get("motif") or "").strip(), str(e.get("piece") or "").strip()
        if len(motif) < 40 or not piece.startswith("http"):
            raise ReferentielInvalide(f"exception de {emetteur} vers « {ligne.id} » sans motif écrit ni pièce")
        concepts = tuple(e.get("concepts") or ())
        if not concepts:
            raise ReferentielInvalide(f"exception de {emetteur} vers « {ligne.id} » sans concept")
        out.append(Classement(ligne.id, concepts, ORIGINE_EXCEPTION, motif, piece))
    if len({c.ligne for c in out}) != len(out):
        raise ReferentielInvalide(f"{emetteur} : deux exceptions vers la même ligne")
    return tuple(out)


def _periodes(faits: Mapping[str, Any], gabarit: SC.Gabarit) -> tuple[list[SC.Periode], list[str]]:
    """Les périodes de la reconstitution reprise ; sans aucun exercice, le dernier bilan déposé seul
    (une société récemment introduite reçoit ce qui existe, C10)."""
    periodes, refus = SC.periodes_du_socle(dict(faits), gabarit)
    if periodes:
        return periodes, refus
    dernier = None
    for recette in gabarit.lignes[LIGNE_ANCRE_BILAN].recettes:
        for concept in recette:
            d = _dernier_instant(faits.get(concept) or [])
            if d and (dernier is None or d[0] > dernier):
                dernier = d[0]
    if dernier is not None:
        periodes = [SC.Periode(f"B{dernier}", "dernier_bilan", "instant", dernier, f"Dernier bilan au {dernier}")]
    return periodes, refus


def _manques_des_comptes(socle: SC.SocleComptes, refus: list[str]) -> list[Manque]:
    lib = referentiel()["manques"]

    def m(objet: str, detail: str) -> Manque:
        return Manque(objet, lib[objet]["libelle"], detail, lib[objet]["genre"] or "")

    manques: list[Manque] = []
    exercices = [p for p in socle.periodes if p.nature == "exercice" and p.cadrage == "flux"]
    if not exercices:
        manques.append(m("sans_exercice", "; ".join(r for r in refus if "exercice" in r)
                         or "aucun exercice annuel déposé"))
    elif len(exercices) < SC.NB_EXERCICES:
        manques.append(m("exercices_incomplets",
                         f"{len(exercices)} exercice(s) clos dans les données structurées, le gabarit en "
                         f"demande {SC.NB_EXERCICES}"))
    for p in socle.periodes:
        if p.nature == "douze_mois":
            c = socle.cellules.get((LIGNE_ANCRE_EXERCICES, p.id))
            if c is None or c.valeur is None:
                manques.append(m("douze_mois", f"{p.libelle} : l'identité exercice + cumul − cumul "
                                               "comparable n'a pas tous ses termes"))
    if not any(p.cadrage == "instant" for p in socle.periodes):
        manques.append(m("dernier_bilan", "; ".join(r for r in refus if "actif" in r) or "aucun bilan"))
    return manques


def etablir(faits: Mapping[str, Any], *, emetteur: str, document: str, code_activite: int | None = None,
            correction: Mapping[str, str] | None = None) -> Comptes:
    lib = referentiel()["manques"]
    version_ref = referentiel()["version"]
    if not faits:
        famille = determiner_famille({}, code_activite=code_activite, correction=correction)
        return Comptes(emetteur, SANS_DONNEES, famille, document,
                       manques=(Manque("sans_donnees_structurees", lib["sans_donnees_structurees"]["libelle"],
                                       "aucun concept lu", lib["sans_donnees_structurees"]["genre"] or ""),),
                       version_referentiel=version_ref)
    famille = determiner_famille(faits, code_activite=code_activite, correction=correction)
    if not famille.a_un_gabarit:
        return Comptes(emetteur, FAMILLE_SANS_GABARIT, famille, document,
                       manques=(Manque("famille_sans_gabarit", lib["famille_sans_gabarit"]["libelle"],
                                       f"famille « {famille.libelle} » : {famille.motif}"),),
                       version_referentiel=version_ref)
    gabarit = _gabarit(_familles()[famille.id]["gabarit"])
    classements = exceptions_de(emetteur, gabarit)
    reclassements = tuple(SC.Reclassement(c.ligne, c.concepts, c.motif, c.piece) for c in classements)
    periodes, refus = _periodes(faits, gabarit)
    socle = SC.reconstituer(dict(faits), gabarit, reclassements=reclassements, periodes=(periodes, refus))
    cases = tuple(
        Case(c.ligne, c.periode, c.etat, c.valeur,
             tuple({**l, "document": document} for l in c.lectures), c.equation or "")
        for c in socle.cellules.values())
    bouclages = tuple(Bouclage(c.equation, c.periode, c.statut, c.ecart) for c in socle.controles)
    manques = _manques_des_comptes(socle, list(socle.refus))
    etat = RECONSTITUES if socle.periodes else SANS_DONNEES
    return Comptes(
        emetteur, etat, famille, document,
        periodes=tuple(Periode(p.id, p.nature, p.cadrage, p.fin, p.libelle) for p in socle.periodes),
        cases=cases, bouclages=bouclages, classements=classements, manques=tuple(manques),
        version_gabarit=socle.version_gabarit, version_referentiel=version_ref)


# ── Les ratios maison, recalculés à la lecture ────────────────────────────────────────────────────

def _structure(comptes: Comptes) -> dict[str, Any]:
    """La forme que lisent les ratios repris : périodes et cellules {« ligne|période » : {v, e}}."""
    return {
        "periodes": [asdict(p) for p in comptes.periodes],
        "cellules": {f"{c.ligne}|{c.periode}": {"v": c.valeur, "e": c.etat} for c in comptes.cases},
    }


def _valeur(v: RM.Valeur) -> dict[str, Any]:
    return {"valeur": v.valeur, "motif": v.motif}


def ratios(comptes: Comptes) -> dict[str, Any]:
    structure = _structure(comptes)
    exercices = [{"fin": l.fin, **{k: _valeur(getattr(l, k)) for k in l.__dataclass_fields__ if k != "fin"}}
                 for l in RM.table_des_ratios(structure)]
    synthese = []
    for r in RM.RATIOS.values():
        valeur, periode_ou_motif = RM.ratio_du_socle(structure, r.id)
        synthese.append({"id": r.id, "libelle": r.libelle, "unite": r.unite, "definition": r.definition,
                         "valeur": valeur,
                         "periode" if valeur is not None else "motif": periode_ou_motif})
    return {"version_ratios": RM.VERSION_RATIOS, "exercices": exercices, "synthese": synthese}


def empreinte(comptes: Comptes) -> tuple:
    return (VERSION_CONTRAT, comptes.version_gabarit, comptes.version_referentiel, RM.VERSION_RATIOS,
            comptes.famille.id, comptes.famille.auteur, comptes.document, comptes.etat,
            tuple(sorted((c.ligne, c.periode, c.etat, c.valeur) for c in comptes.cases)),
            tuple(sorted((c.ligne, ",".join(c.concepts), c.origine) for c in comptes.classements)))
