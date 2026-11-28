"""Contrôle du module « Comptes et segments » (M4), lot 1 — société fictive et fixtures réelles, sans
base, sans réseau, sans dépense. Acceptation : `roadmap/V3/M4-comptes-segments.md` §3. Rougi par
`negatif_comptes.sh`.

  [T0]  ni réseau, ni base, ni modèle dans le module (l'ancien code repris est déclaré au registre)
  [C1]  le cœur ne nomme aucun concept comptable ; ajouter une famille ou une ligne au gabarit ne
        touche aucun fichier de code
  [C2]  société fictive : chaque case dit son état et son origine (document, concept, période) ; un
        total qui ne retombe pas publie son écart ; fixtures réelles NVDA et RVMD : cinq exercices,
        aucun écart de bouclage
  [C4]  les ratios ne sont pas dans l'objet : recalculés à la lecture ; changer une convention change
        l'empreinte
  [C9]  la famille est déterminée depuis les comptes publiés (banque fictive, JPM réel → bancaire ;
        NVDA, RVMD, MSFT → généraliste) ; recoupement par le code d'activité, un désaccord est dit sans
        changer la famille ; votre correction l'emporte, motivée ; famille sans gabarit → aucune case,
        manque nommé
  [X1]  les exceptions : appliquées à leur émetteur seul (RVMD), avec motif et pièce ; refusées sans
  [C10] une société sans exercice (un trimestre) reçoit son dernier bilan et le manque nommé ; sans
        données structurées : le manque et le genre de document qui le comble

La société, ses comptes et ses documents sont fictifs.
"""
from __future__ import annotations

import ast
import copy
import dataclasses
import json
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.knowledge import ratios_maison as RM  # noqa: E402
from app.modules.comptes import coeur as CC  # noqa: E402
from app.modules.comptes import contrat as C  # noqa: E402

MODULE = BACKEND / "app" / "modules" / "comptes"
FIXTURES = BACKEND / "checks" / "fixtures"
EMETTEUR = "FICTIVE-COMPTES"
DOC = "empreinte-fictive-0001"
M = 1e6

ETATS = {"depose", "par_difference", "par_somme", "calcule", "compte_zero", "non_depose"}
INTERDITS_T0 = ("asyncpg", "urllib", "httpx", "requests", "socket", "openai", "aiohttp")


class Bilan2(Bilan):
    def check(self, condition: bool, label: str, detail: str = "") -> bool:
        return super().check(bool(condition), label + (f" — {detail}" if detail and not condition else ""))


def essai(fn, *a, **k):
    try:
        return fn(*a, **k), None
    except Exception as exc:  # noqa: BLE001 — l'assert attendu rougit, le contrôle atteint son bilan
        return None, exc


# ── La société fictive : six exercices, un semestre en cours, comptes cohérents ────────────────────

def _flux(concept_vals, annees, *, accn_de=lambda a: f"0000000000-{a}-000001"):
    return [{"start": f"{a - 1}-01-01", "end": f"{a - 1}-12-31", "val": v * M, "accn": accn_de(a),
             "fy": a - 1, "fp": "FY", "form": "10-K", "filed": f"{a}-02-20", "unit": "USD"}
            for a, v in zip(annees, concept_vals)]


def _instants(vals, annees, *, en_cours=None):
    pts = [{"end": f"{a - 1}-12-31", "val": v * M, "accn": f"0000000000-{a}-000001", "fy": a - 1, "fp": "FY",
            "form": "10-K", "filed": f"{a}-02-20", "unit": "USD"} for a, v in zip(annees, vals)]
    if en_cours is not None:
        pts.append({"end": "2026-06-30", "val": en_cours * M, "accn": "0000000000-26-000002", "fy": 2026,
                    "fp": "Q2", "form": "10-Q", "filed": "2026-08-05", "unit": "USD"})
    return pts


def societe_fictive(*, total_passif_capitaux=None, annees=range(2021, 2027)):
    """Une société généraliste fictive : six exercices (2020-2025), un bilan au 30/06/2026. Les totaux
    retombent exactement, sauf `total_passif_capitaux` (une liste) pour fabriquer un écart."""
    an = list(annees)
    n = len(an)
    ca = [1000 + 100 * i for i in range(n)]
    rn = [100 + 10 * i for i in range(n)]
    actif = [2000 + 200 * i for i in range(n)]
    passif = [1200 + 100 * i for i in range(n)]
    cp = [a - p for a, p in zip(actif, passif)]
    faits = {
        "RevenueFromContractWithCustomerExcludingAssessedTax": _flux(ca, an),
        "OperatingIncomeLoss": _flux([150 + 10 * i for i in range(n)], an),
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest":
            _flux([130 + 12.5 * i for i in range(n)], an),
        "IncomeTaxExpenseBenefit": _flux([30 + 2.5 * i for i in range(n)], an),
        "NetIncomeLoss": _flux(rn, an),
        "NetCashProvidedByUsedInOperatingActivities": _flux([120 + 10 * i for i in range(n)], an),
        "Assets": _instants(actif, an, en_cours=actif[-1] + 50),
        "AssetsCurrent": _instants([800 + 50 * i for i in range(n)], an, en_cours=900),
        "CashAndCashEquivalentsAtCarryingValue": _instants([300 + 20 * i for i in range(n)], an, en_cours=380),
        "AccountsPayableCurrent": _instants([150] * n, an, en_cours=160),
        "LiabilitiesCurrent": _instants([400] * n, an, en_cours=410),
        "Liabilities": _instants(passif, an, en_cours=passif[-1]),
        "StockholdersEquity": _instants(cp, an, en_cours=cp[-1] + 50),
        "LiabilitiesAndStockholdersEquity": _instants(total_passif_capitaux or actif, an,
                                                      en_cours=actif[-1] + 50),
    }
    return faits


def un_trimestre():
    """Une société récemment introduite : un seul rapport trimestriel, aucun exercice annuel."""
    q = lambda v, start=None: {**({"start": start} if start else {}), "end": "2026-06-30", "val": v * M,
                               "accn": "0000000000-26-000009", "fy": 2026, "fp": "Q2", "form": "10-Q",
                               "filed": "2026-08-10", "unit": "USD"}
    return {
        "NetIncomeLoss": [q(-40, "2026-04-01")],
        "Assets": [q(5000)], "Liabilities": [q(3000)], "StockholdersEquity": [q(2000)],
        "LiabilitiesAndStockholdersEquity": [q(5000)],
    }


def avec_concept(faits, concept, part):
    """La même société, avec `concept` = `part` × son total de l'actif à chaque instant."""
    f = copy.deepcopy(faits)
    f[concept] = [{**p, "val": p["val"] * part} for p in f["Assets"]]
    return f


def fixture(nom):
    return json.loads((FIXTURES / nom).read_text(encoding="utf-8"))["faits"]


# ── Les gardes ─────────────────────────────────────────────────────────────────────────────────────

def _concepts_du_vocabulaire() -> set[str]:
    ref = CC.referentiel()
    out: set[str] = set()
    for f in ref["familles"]["liste"]:
        ind = f.get("indice")
        if ind:
            out |= set(ind["concepts"]) | {ind["rapporte_a"]}
        if f.get("gabarit"):
            g = CC._gabarit(f["gabarit"])
            out |= {c for l in g.lignes.values() for r in l.recettes for c in r}
    for e in ref.get("exceptions") or ():
        out |= set(e["concepts"])
    return out


def _chaines_du_code(fichier: Path) -> list[str]:
    arbre = ast.parse(fichier.read_text(encoding="utf-8"))
    docstrings = set()
    for n in ast.walk(arbre):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body \
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant):
            docstrings.add(id(n.body[0].value))
    return [n.value for n in ast.walk(arbre) if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in docstrings]


def main() -> int:
    b = Bilan2()
    fichiers = sorted(MODULE.glob("*.py"))
    b.check(len(fichiers) >= 3, "[T0] les fichiers du module sont lus", str(fichiers))

    # [T0] ni réseau, ni base, ni modèle
    for f in fichiers:
        imports = set()
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Import):
                imports |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
                imports.add(n.module.split(".")[0])
        mauvais = sorted(imports & set(INTERDITS_T0))
        b.check(not mauvais, f"[T0] ni réseau, ni base, ni modèle : {f.name}", str(mauvais))

    # [C1] le cœur ne nomme aucun concept comptable
    vocabulaire = _concepts_du_vocabulaire()
    b.check(len(vocabulaire) > 50, "[C1] le vocabulaire des concepts est lu", str(len(vocabulaire)))
    camel = re.compile(r"^[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]*){1,}$")
    for f in fichiers:
        nommes = sorted({s for s in _chaines_du_code(f) if s in vocabulaire or camel.match(s)})
        b.check(not nommes, f"[C1] aucun concept comptable dans le code : {f.name}", str(nommes))

    # [C1] ajouter une famille au référentiel ne touche aucun code
    ref_neuf = copy.deepcopy(CC.referentiel())
    ref_neuf["familles"]["liste"].insert(0, {
        "id": "fonciere_fictive", "libelle": "Foncière (fictive)", "gabarit": "gabarit_generaliste.yaml",
        "indice": {"libelle": "immeubles de placement", "concepts": ["FictiveInvestmentProperty"],
                   "rapporte_a": "Assets", "seuil": 0.5}})
    origine = CC.referentiel
    CC.referentiel = lambda: ref_neuf
    try:
        c, exc = essai(C.etablir_comptes, avec_concept(societe_fictive(), "FictiveInvestmentProperty", 0.6),
                       emetteur=EMETTEUR, document=DOC)
        b.check(c is not None and c.famille.id == "fonciere_fictive" and c.etat == C.RECONSTITUES,
                "[C1] une famille ajoutée au référentiel est reconnue sans code",
                f"{exc or (c.famille.id, c.etat)}")
    finally:
        CC.referentiel = origine

    # [C1] ajouter une ligne au gabarit ne touche aucun code
    texte = (MODULE / "gabarit_generaliste.yaml").read_text(encoding="utf-8")
    texte = texte.replace("      - id: autres_actifs_courants\n",
                          "      - id: ligne_fictive\n        libelle: Ligne fictive\n        recettes:\n"
                          "          - [FictiveCurrentAsset]\n        absent_vaut_zero: true\n"
                          "      - id: autres_actifs_courants\n", 1)
    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8") as t:
        t.write(texte)
    ref_ligne = copy.deepcopy(CC.referentiel())
    for f in ref_ligne["familles"]["liste"]:
        if f["id"] == ref_ligne["familles"]["par_defaut"]:
            f["gabarit"] = t.name
    CC.referentiel = lambda: ref_ligne
    try:
        faits = avec_concept(societe_fictive(), "FictiveCurrentAsset", 0.01)
        c, exc = essai(C.etablir_comptes, faits, emetteur=EMETTEUR, document=DOC)
        case = c.case("ligne_fictive", "B2025-12-31") if c else None
        b.check(case is not None and case.etat == "depose" and abs(case.valeur - 30 * M) < 1,
                "[C1] une ligne ajoutée au gabarit est reconstituée sans code", f"{exc or case}")
    finally:
        CC.referentiel = origine
        os.unlink(t.name)

    # [C2] société fictive : états, origines, bouclages
    c, exc = essai(C.etablir_comptes, societe_fictive(), emetteur=EMETTEUR, document=DOC)
    b.check(c is not None and c.etat == C.RECONSTITUES, "[C2] la société fictive est reconstituée", str(exc))
    if c is None:
        return b.summary()
    exercices = [p for p in c.periodes if p.nature == "exercice" and p.cadrage == "flux"]
    b.require(exercices, 5, "[C2] cinq exercices")
    b.check(any(p.nature == "dernier_bilan" for p in c.periodes), "[C2] le dernier bilan (30/06/2026)")
    b.check(all(x.etat in ETATS for x in c.cases) and len(c.cases) > 100, "[C2] chaque case dit son état",
            str({x.etat for x in c.cases} - ETATS))
    deposees = [x for x in c.cases if x.etat == "depose"]
    b.check(len(deposees) > 40 and all(
        x.origines and all(o.get("document") == DOC and o.get("concept") and o.get("accn") and o.get("end")
                           for o in x.origines) for x in deposees),
            "[C2] chaque case déposée dit son origine (document, concept, période, dépôt)")
    rn = c.case("resultat_net", "FY2025-12-31")
    b.check(rn is not None and rn.valeur == 150 * M, "[C2] une case déposée porte la valeur déposée", str(rn))
    autres = c.case("autres_actifs_courants", "B2025-12-31")
    b.check(autres is not None and autres.etat == "par_difference" and autres.valeur == (1050 - 400) * M,
            "[C2] le solde d'une équation est calculé par différence, visible", str(autres))
    b.check(c.bouclages and all(x.statut == "ok" for x in c.bouclages), "[C2] des comptes cohérents bouclent",
            str([x for x in c.bouclages if x.statut != "ok"][:2]))
    b.check(not c.manques, "[C2] rien ne manque à la société fictive complète", str(c.manques))

    actif = [2000 + 200 * i for i in range(6)]
    faux = actif[:-1] + [actif[-1] + 10]
    c2, exc = essai(C.etablir_comptes, societe_fictive(total_passif_capitaux=faux), emetteur=EMETTEUR,
                    document=DOC)
    ecarts = [x for x in (c2.bouclages if c2 else ()) if x.statut == "ecart"]
    b.check(ecarts and all(abs(abs(x.ecart) - 10 * M) < 1 for x in ecarts) and
            all(x.periode == "B2025-12-31" for x in ecarts),
            "[C2] un total qui ne retombe pas publie son écart, avec son montant", f"{exc or ecarts}")

    # [C2] fixtures réelles : NVDA et RVMD
    for nom in ("NVDA", "RVMD"):
        cr, exc = essai(C.etablir_comptes, fixture(f"socle_comptes/{nom}.json"), emetteur=nom,
                        document=f"doc-{nom}")
        b.check(cr is not None and cr.etat == C.RECONSTITUES and cr.famille.id == "generaliste",
                f"[C2] {nom} réel : reconstitué au gabarit généraliste", str(exc or (cr.etat, cr.famille.id)))
        if cr is None:
            continue
        b.require([p for p in cr.periodes if p.nature == "exercice" and p.cadrage == "flux"], 5,
                  f"[C2] {nom} réel : cinq exercices")
        b.check(cr.bouclages and not [x for x in cr.bouclages if x.statut == "ecart"],
                f"[C2] {nom} réel : aucun écart de bouclage",
                str([x for x in cr.bouclages if x.statut == "ecart"][:2]))

    # [C4] les ratios se recalculent à la lecture ; une convention change l'empreinte
    champs = {f.name for f in dataclasses.fields(C.Comptes)}
    b.check(not any("ratio" in f for f in champs), "[C4] les ratios ne sont pas rangés dans l'objet", str(champs))
    r1 = C.ratios(c)
    rdt = {s["id"]: s for s in r1["synthese"]}["rendement_du_capital_employe_moyen"]
    b.check(rdt["valeur"] is not None and r1["version_ratios"] == RM.VERSION_RATIOS,
            "[C4] les ratios maison sont établis, avec la version de leurs conventions", str(rdt))
    plus = tuple(dataclasses.replace(x, valeur=x.valeur * 2) if x.ligne == "resultat_exploitation" and
                 x.valeur is not None else x for x in c.cases)
    r2 = C.ratios(dataclasses.replace(c, cases=plus))
    rdt2 = {s["id"]: s for s in r2["synthese"]}["rendement_du_capital_employe_moyen"]
    b.check(rdt2["valeur"] is not None and rdt["valeur"] is not None and rdt2["valeur"] > rdt["valeur"] * 1.5,
            "[C4] les ratios suivent les cases à la lecture", f"{rdt['valeur']} → {rdt2['valeur']}")
    e1 = C.empreinte(c)
    b.check(C.empreinte(C.etablir_comptes(societe_fictive(), emetteur=EMETTEUR, document=DOC)) == e1,
            "[C4] deux passages sur les mêmes données ont la même empreinte")
    version = RM.VERSION_RATIOS
    RM.VERSION_RATIOS = version + "-autre"
    try:
        b.check(C.empreinte(c) != e1, "[C4] changer les conventions des ratios change l'empreinte")
    finally:
        RM.VERSION_RATIOS = version
    b.check(C.empreinte(dataclasses.replace(c, version_gabarit="9.9.9")) != e1,
            "[C4] changer de gabarit change l'empreinte")

    # [C9] la famille de comptes
    banque, exc = essai(C.etablir_comptes, avec_concept(societe_fictive(), "Deposits", 0.5),
                        emetteur=EMETTEUR, document=DOC)
    b.check(banque is not None and banque.famille.id == "bancaire" and banque.etat == C.FAMILLE_SANS_GABARIT
            and not banque.cases and not banque.periodes,
            "[C9] une banque fictive : famille bancaire, aucune case (jamais des comptes industriels)",
            str(exc or (banque.famille, banque.etat, len(banque.cases))))
    b.check(banque is not None and [m.objet for m in banque.manques] == ["famille_sans_gabarit"]
            and "50%" in banque.famille.motif and banque.famille.auteur == C.AUTEUR_SYSTEME,
            "[C9] la famille sans gabarit est un manque nommé, la famille motivée et signée par le système",
            str(banque and (banque.manques, banque.famille.motif)))
    peu, _ = essai(C.etablir_comptes, avec_concept(societe_fictive(), "Deposits", 0.1),
                   emetteur=EMETTEUR, document=DOC)
    b.check(peu is not None and peu.famille.id == "generaliste",
            "[C9] sous le seuil, la famille par défaut", str(peu and peu.famille))
    for nom, fic, attendue in (("JPM", "comptes/JPM_famille.json", "bancaire"),
                               ("NVDA", "socle_comptes/NVDA.json", "generaliste"),
                               ("RVMD", "socle_comptes/RVMD.json", "generaliste"),
                               ("MSFT", "socle_comptes/MSFT.json", "generaliste")):
        cr, exc = essai(C.etablir_comptes, fixture(fic), emetteur=nom, document=f"doc-{nom}")
        b.check(cr is not None and cr.famille.id == attendue,
                f"[C9] {nom} réel : famille « {attendue} » lue dans ses comptes", str(exc or cr.famille))
    jpm = fixture("comptes/JPM_famille.json")
    cr, _ = essai(C.etablir_comptes, jpm, emetteur="JPM", document="doc-JPM", code_activite=6021)
    b.check(cr is not None and "concordant" in cr.famille.recoupement,
            "[C9] le code d'activité recoupe la famille", str(cr and cr.famille.recoupement))
    cr, _ = essai(C.etablir_comptes, societe_fictive(), emetteur=EMETTEUR, document=DOC, code_activite=6021)
    b.check(cr is not None and cr.famille.id == "generaliste" and "DÉSACCORD" in cr.famille.recoupement,
            "[C9] un désaccord du code d'activité est dit, sans changer la famille",
            str(cr and (cr.famille.id, cr.famille.recoupement)))
    corr = {"famille": "generaliste", "auteur": "utilisateur", "motif": "lire la holding comme un industriel"}
    cr, exc = essai(C.etablir_comptes, jpm, emetteur="JPM", document="doc-JPM", correction=corr)
    b.check(cr is not None and cr.famille.id == "generaliste" and cr.famille.auteur == "utilisateur"
            and cr.etat == C.RECONSTITUES and "bancaire" in cr.famille.motif,
            "[C9] votre correction l'emporte, et la proposition du système reste lisible",
            str(exc or (cr.famille, cr.etat)))
    _, exc = essai(C.etablir_comptes, jpm, emetteur="JPM", document="doc-JPM",
                   correction={"famille": "generaliste", "auteur": "utilisateur", "motif": ""})
    b.check(isinstance(exc, C.ReferentielInvalide), "[C9] une correction sans motif est refusée", repr(exc))
    _, exc = essai(C.etablir_comptes, jpm, emetteur="JPM", document="doc-JPM",
                   correction={"famille": "inconnue", "auteur": "utilisateur", "motif": "une famille inconnue"})
    b.check(isinstance(exc, C.ReferentielInvalide), "[C9] une correction vers une famille inconnue est refusée",
            repr(exc))

    # [X1] les exceptions
    rvmd, _ = essai(C.etablir_comptes, fixture("socle_comptes/RVMD.json"), emetteur="RVMD", document="doc-RVMD")
    cl = rvmd.classements if rvmd else ()
    b.require(cl, 1, "[X1] RVMD : une exception appliquée")
    if cl:
        e = cl[0]
        cases = [x for x in rvmd.cases if x.ligne == e.ligne and x.etat == "depose"]
        b.check(e.origine == "exception" and len(e.motif) >= 40 and e.piece.startswith("http") and cases and
                all(o["concept"] in e.concepts for x in cases for o in x.origines),
                "[X1] l'exception porte son motif et sa pièce, et alimente sa ligne", str((e, len(cases))))
    for nom in ("NVDA", "MSFT"):
        cr, _ = essai(C.etablir_comptes, fixture(f"socle_comptes/{nom}.json"), emetteur=nom, document="d")
        b.check(cr is not None and not cr.classements,
                f"[X1] {nom} : aucune exception (les reclassements par société ont disparu)",
                str(cr and cr.classements))
    cr, _ = essai(C.etablir_comptes, fixture("socle_comptes/RVMD.json"), emetteur=EMETTEUR, document="d")
    b.check(cr is not None and not cr.classements, "[X1] l'exception d'un émetteur ne s'applique pas à un autre")
    ref_sans = copy.deepcopy(CC.referentiel())
    ref_sans["exceptions"][0]["piece"] = ""
    CC.referentiel = lambda: ref_sans
    try:
        _, exc = essai(C.etablir_comptes, fixture("socle_comptes/RVMD.json"), emetteur="RVMD", document="d")
        b.check(isinstance(exc, C.ReferentielInvalide), "[X1] une exception sans pièce est refusée", repr(exc))
    finally:
        CC.referentiel = origine

    # [C10] une société sans exercice, une société sans données
    q, exc = essai(C.etablir_comptes, un_trimestre(), emetteur=EMETTEUR, document=DOC)
    b.check(q is not None and q.etat == C.RECONSTITUES and [p.nature for p in q.periodes] == ["dernier_bilan"],
            "[C10] un seul trimestre : le dernier bilan est reconstitué", str(exc or (q.etat, q.periodes)))
    ta = q.case("total_actif", "B2026-06-30") if q else None
    b.check(ta is not None and ta.valeur == 5000 * M, "[C10] ce qui existe est rendu", str(ta))
    b.check(q is not None and [m.objet for m in q.manques] == ["sans_exercice"] and not q.manques[0].genre,
            "[C10] le manque est nommé : comptes annuels à ressaisir, aucune collecte ne le comble",
            str(q and q.manques))
    vide, exc = essai(C.etablir_comptes, {}, emetteur=EMETTEUR, document=DOC)
    b.check(vide is not None and vide.etat == C.SANS_DONNEES and
            [(m.objet, m.genre) for m in vide.manques] == [("sans_donnees_structurees",
                                                             "donnees_comptables_structurees")],
            "[C10] sans données structurées : le manque et le genre de document qui le comble",
            str(exc or (vide.etat, vide.manques)))
    deux, _ = essai(C.etablir_comptes, societe_fictive(annees=range(2024, 2027)), emetteur=EMETTEUR, document=DOC)
    b.check(deux is not None and [m.objet for m in deux.manques] == ["exercices_incomplets"],
            "[C10] moins de cinq exercices : le manque est nommé", str(deux and deux.manques))

    # Les besoins initiaux restent ceux de l'arbitrage du 2026-11-21.
    b.check([x["genre"] for x in C.besoins_initiaux()] == ["derniers_comptes_annuels",
                                                           "donnees_comptables_structurees"],
            "[K11] les besoins initiaux sont inchangés")
    return b.summary()


if __name__ == "__main__":
    sys.exit(main())
