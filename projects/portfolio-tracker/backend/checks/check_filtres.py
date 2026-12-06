"""Contrôle du module « Filtres » (M5), lot 1 — société fictive et fixtures réelles, sans base, sans réseau,
sans dépense. Acceptation : `roadmap/V3/M5-filtres.md` §3. Rougi par `negatif_filtres.sh`.

  [T0]  ni réseau, ni base, ni modèle dans le module ; il ne lit M4 que par son contrat
  [F1]  le cœur ne nomme aucune ligne des comptes ni aucun seuil : les paramètres du fonds décident
        (changer un seuil, une exclusion ou une ligne change le résultat ; la version entre dans l'empreinte) ;
        des paramètres incohérents sont refusés
  [F2]  autonomie, société fictive : génère du cash, alerte sous 12 mois, à surveiller sous 24, rien au-delà,
        hausse de la consommation, bascule de la génération à la consommation, prévision plus prudente,
        placements non relevés (minorée, dite), trésorerie non relevée, pas de douze mois (non examiné),
        banque (sans objet) ; réel : NVDA génère, RVMD à surveiller (+58 %), SpaceX non examiné
  [F3]  RVMD réel : l'autonomie est signalée avec ses pièces (cases du 10-Q avec document et période ;
        le flux calculé renvoie à ses composantes déposées)
  [F4]  dette : échéances au-delà des liquidités (alerte), endettée et consomme (à surveiller), dette nette
        au-delà de 3 ans de flux, dette nette non établie (#104), aucune dette ; réel : NVDA et RVMD en
        trésorerie nette (le financement contre redevances RVMD compté)
  [F5]  clauses et qui décide, non lus : « non examiné » avec la raison, jamais « rien à signaler »
  [F6]  hors compétence : famille sans grille (fictive, JPM réel) et spécialité exclue → alerte ; NVDA,
        RVMD, SpaceX → rien

La société, ses comptes et ses documents sont fictifs.
"""
from __future__ import annotations

import ast
import copy
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.comptes import contrat as CC  # noqa: E402
from app.modules.comptes import serialisation as CS  # noqa: E402
from app.modules.filtres import contrat as F  # noqa: E402

MODULE = BACKEND / "app" / "modules" / "filtres"
FIXTURES = BACKEND / "checks" / "fixtures"
GABARIT = BACKEND / "app" / "modules" / "comptes" / "gabarit_generaliste.yaml"
M = 1e6
INTERDITS_T0 = ("asyncpg", "urllib", "httpx", "requests", "socket", "openai", "aiohttp")

b = Bilan()


def check(cond, label, detail=""):
    return b.check(bool(cond), label + (f" — {detail}" if detail and not cond else ""))


def essai(fn, *a, **k):
    try:
        return fn(*a, **k), None
    except Exception as exc:  # noqa: BLE001 — l'assert attendu rougit, le contrôle atteint son bilan
        return None, exc


def ref():
    return json.loads((MODULE / "referentiel.json").read_text(encoding="utf-8"))


def reel(nom):
    d = json.loads((FIXTURES / "filtres" / f"{nom}_comptes.json").read_text(encoding="utf-8"))
    return CS.depuis_dict(d["comptes"])


# ── La société fictive ───────────────────────────────────────────────────────────────────────────────

GENERALISTE = CC.Famille(id="generaliste", libelle="Généraliste", a_un_gabarit=True, auteur="systeme",
                         motif="aucun indice de famille particulière")
BANQUE = CC.Famille(id="bancaire", libelle="Banque", a_un_gabarit=False, auteur="systeme",
                    motif="dépôts de la clientèle = 60 % du total de l'actif")


def _case(ligne, periode, valeur, etat="depose", equation=""):
    origines = () if etat in ("calcule", "compte_zero", "non_depose") else (
        {"document": "doc-fictif", "concept": "Fictif", "form": "rapport", "end": periode[-10:],
         "accn": "0000000000-26-000001"},)
    return CC.Case(ligne=ligne, periode=periode, etat=etat, valeur=valeur, origines=origines, equation=equation)


def fictive(*, tresorerie=500, placements=1500, placements_lt=None, fcf=-600, fcf_avant=-550,
            fin_recente="2026-06-30", nature_recente="douze_mois", fin_avant="2025-06-30",
            dette_un_an=0, dette_lt=0, autres_fin=0, famille=GENERALISTE, sans_flux=False,
            etat_placements="depose", etat_tresorerie="depose"):
    """Un émetteur fictif : un dernier bilan, une période de douze mois récente et une un an avant. Les
    montants sont en millions."""
    B = f"B{fin_recente}"
    R = ("TTM" if nature_recente == "douze_mois" else "FY") + fin_recente
    A = f"FY{fin_avant}"
    periodes = [CC.Periode(B, "dernier_bilan", "instant", fin_recente, f"Dernier bilan au {fin_recente}")]
    if not sans_flux:
        periodes += [CC.Periode(R, nature_recente, "flux", fin_recente,
                                ("Douze mois au " if nature_recente == "douze_mois" else "Exercice clos le ") + fin_recente),
                     CC.Periode(A, "exercice", "flux", fin_avant, f"Exercice clos le {fin_avant}")]
    cases = [
        _case("tresorerie", B, None if etat_tresorerie == "non_depose" else tresorerie * M, etat_tresorerie),
        _case("placements_court_terme", B, None if etat_placements == "non_depose" else placements * M, etat_placements),
        _case("placements_long_terme", B, None if placements_lt is None else placements_lt * M,
              "compte_zero" if placements_lt is None else "depose"),
        _case("dette_financiere_courante", B, dette_un_an * M if dette_un_an else None,
              "depose" if dette_un_an else "compte_zero"),
        _case("dette_financiere_non_courante", B, dette_lt * M if dette_lt else None,
              "depose" if dette_lt else "compte_zero"),
        _case("autres_financements_portant_interet", B, autres_fin * M if autres_fin else None,
              "depose" if autres_fin else "compte_zero"),
        _case("obligations_locatives_courantes", B, 10 * M),
        _case("obligations_locatives_non_courantes", B, 90 * M),
    ]
    if not sans_flux:
        for per, v in ((R, fcf), (A, fcf_avant)):
            cases += [_case("flux_exploitation", per, (v + 100) * M), _case("investissements_corporels", per, 100 * M),
                      _case("flux_de_tresorerie_disponible", per, v * M, "calcule",
                            "flux_de_tresorerie_disponible = flux_exploitation − investissements_corporels"),
                      _case("emissions_d_actions", per, 0.0)]
    return CC.Comptes(emetteur="FICTIVE-FILTRES", etat="reconstitues", famille=famille, document="doc-fictif",
                      periodes=tuple(periodes), cases=tuple(cases),
                      manques=(CC.Manque("fictif", "manque fictif", ""),) if sans_flux else ())


def etab(comptes, **k):
    r, exc = essai(F.etablir_filtres, comptes, **k)
    if exc is not None:
        print(f"  (exception : {exc!r})")
    return r


def niveau(r, fid):
    return r.filtre(fid).niveau if r is not None and r.filtre(fid) is not None else None


# ── [T0] ─────────────────────────────────────────────────────────────────────────────────────────────

fichiers = sorted(p for p in MODULE.rglob("*.py") if "__pycache__" not in p.parts)
b.require(fichiers, 3, "[T0] le module a ses trois fichiers Python (__init__, contrat, coeur)")
for p in fichiers:
    mods = set()
    for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            mods |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods |= {f"{n.module}.{a.name}" for a in n.names}
    bad = [m for m in mods if m.split(".")[0] in INTERDITS_T0]
    check(not bad, f"[T0] ni réseau, ni base, ni modèle : {p.name}", str(bad))
    autres = [m for m in mods if m.startswith("app.") and not m.startswith("app.modules.comptes.contrat")
              and not m.startswith("app.modules.filtres")]
    check(not autres, f"[T0] il ne lit M4 que par son contrat : {p.name}", str(autres))

# ── [F1] ─────────────────────────────────────────────────────────────────────────────────────────────

lignes_gabarit = set(re.findall(r"^\s*- id: ([a-z0-9_]+)\s*$", GABARIT.read_text(encoding="utf-8"), re.M))
check(len(lignes_gabarit) > 30, "[F1] les lignes du gabarit sont lues", str(len(lignes_gabarit)))
for p in (MODULE / "coeur.py", MODULE / "contrat.py"):
    arbre = ast.parse(p.read_text(encoding="utf-8"))
    docstrings = {id(n.body[0].value) for n in ast.walk(arbre)
                  if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body
                  and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    chaines = {n.value for n in ast.walk(arbre) if isinstance(n, ast.Constant) and isinstance(n.value, str)
               and id(n) not in docstrings}
    nommees = sorted(chaines & lignes_gabarit)
    check(not nommees, f"[F1] aucune ligne des comptes dans le code : {p.name}", str(nommees))
    nombres = sorted({n.value for n in ast.walk(arbre) if isinstance(n, ast.Constant)
                      and isinstance(n.value, (int, float)) and not isinstance(n.value, bool)
                      and n.value not in (0, 1, 2, 12, 1e6, 365.25)})
    check(not nombres, f"[F1] aucun seuil dans le code : {p.name}", str(nombres))

base = fictive(tresorerie=500, placements=1500, fcf=-1000, fcf_avant=-950)       # 24 mois, hausse 5 %
r0 = etab(base)
check(niveau(r0, "autonomie") == F.RIEN_A_SIGNALER, "[F1] témoin : 24 mois, rien à signaler", niveau(r0, "autonomie"))
r_ = copy.deepcopy(ref()); r_["autonomie"]["a_surveiller_sous_mois"] = 36
check(niveau(etab(base, referentiel_=r_), "autonomie") == F.A_SURVEILLER,
      "[F1] le seuil « à surveiller » vient des paramètres du fonds")
r_ = copy.deepcopy(ref()); r_["autonomie"]["alerte_sous_mois"] = 30; r_["autonomie"]["a_surveiller_sous_mois"] = 36
check(niveau(etab(base, referentiel_=r_), "autonomie") == F.ALERTE, "[F1] le seuil d'alerte vient des paramètres du fonds")
r_ = copy.deepcopy(ref()); r_["autonomie"]["hausse_de_la_consommation"] = 0.01
check(niveau(etab(base, referentiel_=r_), "autonomie") == F.A_SURVEILLER,
      "[F1] le seuil de hausse de la consommation vient des paramètres du fonds")
r_ = copy.deepcopy(ref()); r_["lignes"]["liquidites"] = ["tresorerie"]; r_["lignes"]["liquidites_indispensables"] = ["tresorerie"]
ra = etab(base, referentiel_=r_)
check(ra is not None and ra.filtre("autonomie").mesure["liquidites"] == 500 * M,
      "[F1] les lignes lues viennent des paramètres du fonds")
r_ = copy.deepcopy(ref()); r_["competence"]["specialites_exclues"] = ["fictive_exclue"]
check(niveau(etab(base, specialite="fictive_exclue", referentiel_=r_), "competence") == F.ALERTE,
      "[F1] les exclusions viennent des paramètres du fonds")
r_ = copy.deepcopy(ref()); r_["version"] = "9.9.9"
rv = etab(base, referentiel_=r_)
check(rv is not None and r0 is not None and F.empreinte(rv) != F.empreinte(r0),
      "[F1] changer les paramètres du fonds change l'empreinte")
for nom, mut in (("seuils inversés", lambda r: r["autonomie"].update(alerte_sous_mois=30)),
                 ("filtre inconnu", lambda r: r["filtres"].append({"id": "autre", "libelle": "x"})),
                 ("ligne manquante", lambda r: r["lignes"].pop("flux_disponible")),
                 ("hausse nulle", lambda r: r["autonomie"].update(hausse_de_la_consommation=0))):
    r_ = copy.deepcopy(ref()); mut(r_)
    _, exc = essai(F.etablir_filtres, base, referentiel_=r_)
    check(isinstance(exc, F.ReferentielInvalide), f"[F1] paramètres incohérents refusés : {nom}", repr(exc))

# ── [F2] autonomie, société fictive ──────────────────────────────────────────────────────────────────

cas = {
    "génère": (fictive(fcf=300, fcf_avant=250), F.RIEN_A_SIGNALER, "génère"),
    "sous 12 mois": (fictive(tresorerie=200, placements=300, fcf=-600, fcf_avant=-580), F.ALERTE, "imminente"),
    "sous 24 mois": (fictive(tresorerie=500, placements=500, fcf=-600, fcf_avant=-580), F.A_SURVEILLER, "probable"),
    "au-delà": (fictive(tresorerie=1000, placements=2000, fcf=-600, fcf_avant=-580), F.RIEN_A_SIGNALER, "60 mois"),
    "hausse": (fictive(tresorerie=1000, placements=2000, fcf=-600, fcf_avant=-400), F.A_SURVEILLER, "+50%"),
    "bascule": (fictive(tresorerie=1000, placements=2000, fcf=-100, fcf_avant=200), F.A_SURVEILLER, "passée de la génération"),
    "exercice récent": (fictive(tresorerie=1000, placements=2000, fcf=-600, fcf_avant=-400, nature_recente="exercice",
                                fin_recente="2025-12-31", fin_avant="2024-12-31"), F.A_SURVEILLER, "+50%"),
}
for nom, (c, attendu, mot) in cas.items():
    r = etab(c)
    f = r.filtre("autonomie") if r else None
    check(f is not None and f.niveau == attendu and any(mot in m for m in f.motifs),
          f"[F2] fictif : {nom}", f"{f.niveau if f else None} {f.motifs if f else ''}")
# Une période trop éloignée n'est pas « un an avant ».
r = etab(fictive(tresorerie=1000, placements=2000, fcf=-600, fcf_avant=-100, fin_avant="2024-06-30"))
check(r is not None and r.filtre("autonomie").niveau == F.RIEN_A_SIGNALER
      and "consommation_un_an_avant" not in r.filtre("autonomie").mesure,
      "[F2] fictif : une période à deux ans n'est pas comparée")
# La prévision de la direction, plus forte, l'emporte ; plus faible, elle est notée sans l'emporter.
pv_forte = F.Prevision(valeur=1200 * M, libelle="dépenses annoncées", piece=F.Piece("citation", "ligne fictive"))
pv_faible = F.Prevision(valeur=100 * M, libelle="dépenses annoncées", piece=F.Piece("citation", "ligne fictive"))
c = fictive(tresorerie=1000, placements=1000, fcf=-600, fcf_avant=-580)        # 40 mois constatés
rf, rl = etab(c, prevision=pv_forte), etab(c, prevision=pv_faible)
check(rf is not None and rf.filtre("autonomie").niveau == F.A_SURVEILLER
      and rf.filtre("autonomie").mesure["source_retenue"] == "prévue par la direction"
      and any(p.genre == "citation" for p in rf.filtre("autonomie").pieces),
      "[F2] fictif : la prévision la plus prudente l'emporte, avec sa pièce (#105)")
check(rl is not None and rl.filtre("autonomie").niveau == F.RIEN_A_SIGNALER
      and rl.filtre("autonomie").mesure["source_retenue"] == "constatée",
      "[F2] fictif : une prévision plus faible ne l'emporte pas")
r = etab(fictive(tresorerie=500, placements=0, etat_placements="non_depose", fcf=-600, fcf_avant=-580))
f = r.filtre("autonomie") if r else None
check(f is not None and f.niveau == F.ALERTE and f.mesure["placements_non_releves"] and any("minorée" in m for m in f.motifs),
      "[F2] fictif : placements non relevés — comptés pour zéro, l'autonomie minorée le dit")
r = etab(fictive(etat_tresorerie="non_depose"))
check(niveau(r, "autonomie") == F.NON_EXAMINE and "trésorerie non relevée" in r.filtre("autonomie").raison,
      "[F2] fictif : trésorerie non relevée — non examiné, jamais un chiffre")
r = etab(fictive(sans_flux=True))
check(niveau(r, "autonomie") == F.NON_EXAMINE and "manque fictif" in r.filtre("autonomie").raison
      and r.filtre("autonomie").mesure is None,
      "[F2] fictif : pas de douze mois — non examiné, avec le manque des comptes")
r = etab(fictive(famille=BANQUE))
check(niveau(r, "autonomie") == F.SANS_OBJET and r.filtre("autonomie").raison, "[F2] fictif : banque — sans objet, motivé")

# Réel.
R = {n: etab(reel(n), specialite=s) for n, s in (("NVDA", ""), ("RVMD", "biotech_clinique"), ("SpaceX", ""))}
f = R["NVDA"].filtre("autonomie") if R["NVDA"] else None
check(f is not None and f.niveau == F.RIEN_A_SIGNALER and round(f.mesure["liquidites"] / M) == 56586
      and any("génère" in m for m in f.motifs), "[F2] NVDA réel : génère de la trésorerie, 56 586 M$ de liquidités")
f = R["RVMD"].filtre("autonomie") if R["RVMD"] else None
check(f is not None and f.niveau == F.A_SURVEILLER and round(f.mesure["mois"]) == 30
      and round(f.mesure["hausse_de_la_consommation"] * 100) == 58,
      "[F2] RVMD réel : 30 mois sur le constaté, à surveiller pour la hausse de +58 %",
      f"{f.niveau if f else None} {f.mesure if f else ''}")
f = R["SpaceX"].filtre("autonomie") if R["SpaceX"] else None
check(f is not None and f.niveau == F.NON_EXAMINE and "aucune donnée structurée" in f.raison,
      "[F2] SpaceX réel : non examiné, le manque des comptes dit")

# ── [F3] RVMD : signalée avec sa pièce ───────────────────────────────────────────────────────────────

f = R["RVMD"].filtre("autonomie") if R["RVMD"] else None
pieces = f.pieces if f else ()
deposees = [p for p in pieces if p.genre == "case" and p.origines]
check(f is not None and f.niveau in (F.A_SURVEILLER, F.ALERTE), "[F3] RVMD réel : l'autonomie est signalée")
check(any(p.libelle.startswith("tresorerie") and p.periode == "B2026-09-30"
          and all(o.get("document") for o in p.origines) for p in deposees),
      "[F3] RVMD réel : la trésorerie au 30/09/2026, avec son document")
check(sum(1 for p in deposees if "composante" in p.libelle and p.periode == "TTM2026-09-30") == 2,
      "[F3] RVMD réel : le flux calculé renvoie à ses deux composantes déposées")
check(all(p.valeur is None or isinstance(p.valeur, float) for p in pieces) and len(pieces) >= 6,
      "[F3] RVMD réel : les pièces portent leur valeur", str(len(pieces)))

# ── [F4] dette ───────────────────────────────────────────────────────────────────────────────────────

d = {
    "échéances au-delà des liquidités": (fictive(tresorerie=100, placements=100, dette_un_an=300, fcf=200, fcf_avant=150), F.ALERTE, "tombe dans l'année"),
    "endettée et consomme": (fictive(tresorerie=100, placements=100, dette_lt=500, fcf=-50, fcf_avant=-48), F.A_SURVEILLER, "consomme"),
    "au-delà de 3 ans de flux": (fictive(tresorerie=100, placements=100, dette_lt=1000, fcf=200, fcf_avant=190), F.A_SURVEILLER, "4.0 années"),
    "sous 3 ans de flux": (fictive(tresorerie=100, placements=100, dette_lt=500, fcf=200, fcf_avant=190), F.RIEN_A_SIGNALER, "1.5 années"),
    "aucune dette": (fictive(), F.RIEN_A_SIGNALER, "aucune dette financière"),
    "trésorerie nette": (fictive(tresorerie=500, placements=500, dette_lt=300, autres_fin=100), F.RIEN_A_SIGNALER, "trésorerie nette de 600"),
    "dette nette non établie": (fictive(placements=0, etat_placements="non_depose", dette_lt=300), F.A_SURVEILLER, "non établie"),
}
for nom, (c, attendu, mot) in d.items():
    r = etab(c)
    f = r.filtre("dette") if r else None
    check(f is not None and f.niveau == attendu and any(mot in m for m in f.motifs),
          f"[F4] fictif : {nom}", f"{f.niveau if f else None} {f.motifs if f else ''}")
r = etab(fictive(tresorerie=500, placements=500, dette_lt=300, autres_fin=100))
check(r is not None and r.filtre("dette").mesure["dette_brute"] == 400 * M
      and r.filtre("dette").mesure["obligations_locatives_non_comptees"] == 100 * M,
      "[F4] fictif : autres financements comptés, obligations locatives montrées non comptées (#104)")
check(niveau(etab(fictive(famille=BANQUE)), "dette") == F.SANS_OBJET, "[F4] fictif : banque — sans objet")
f = R["NVDA"].filtre("dette") if R["NVDA"] else None
check(f is not None and f.niveau == F.RIEN_A_SIGNALER and round(f.mesure["dette_nette"] / M) == -23220
      and round(f.mesure["dette_brute"] / M) == 33366, "[F4] NVDA réel : trésorerie nette de 23 220 M$ (dette brute 33 366)")
f = R["RVMD"].filtre("dette") if R["RVMD"] else None
check(f is not None and f.niveau == F.RIEN_A_SIGNALER and round(f.mesure["dette_brute"] / M) == 1060
      and round(f.mesure["dette_nette"] / M) == -2591,
      "[F4] RVMD réel : dette brute 1 060 M$ dont le financement contre redevances, trésorerie nette 2 591 M$")

# ── [F5] clauses, qui décide ─────────────────────────────────────────────────────────────────────────

for n, r in [("fictif", r0)] + list(R.items()):
    for fid in ("clauses", "qui_decide"):
        f = r.filtre(fid) if r else None
        check(f is not None and f.niveau == F.NON_EXAMINE and "lecture non faite" in f.raison and not f.motifs,
              f"[F5] {n} : {fid} non lu — non examiné, avec sa raison")

# ── [F6] hors compétence ─────────────────────────────────────────────────────────────────────────────

r = etab(fictive(famille=BANQUE))
check(niveau(r, "competence") == F.ALERTE and any("pas de grille" in m for m in r.filtre("competence").motifs)
      and r.filtre("competence").pieces[0].genre == "famille", "[F6] fictif : famille sans grille — alerte, avec la famille en pièce")
jpm = json.loads((FIXTURES / "comptes" / "JPM_famille.json").read_text(encoding="utf-8"))["faits"]
cj, exc = essai(CC.etablir_comptes, jpm, emetteur="JPM", document="doc-JPM")
rj = etab(cj) if cj is not None else None
check(rj is not None and cj.famille.id == "bancaire" and niveau(rj, "competence") == F.ALERTE
      and niveau(rj, "autonomie") == F.SANS_OBJET, "[F6] JPM réel : banque — hors compétence, autonomie sans objet", repr(exc))
check(niveau(etab(base, specialite="fictive_exclue"), "competence") == F.RIEN_A_SIGNALER,
      "[F6] fictif : une spécialité non exclue n'est pas signalée")
for n, r in R.items():
    check(niveau(r, "competence") == F.RIEN_A_SIGNALER, f"[F6] {n} réel : rien à signaler")

# ── Ce qui remonte au gérant ─────────────────────────────────────────────────────────────────────────

check(R["RVMD"] is not None and [f.id for f in R["RVMD"].signales()] == ["autonomie"],
      "[F2] RVMD réel : un seul filtre remonte au gérant, l'autonomie")
check(R["NVDA"] is not None and not R["NVDA"].signales(), "[F2] NVDA réel : rien ne remonte au gérant")

sys.exit(b.summary())
