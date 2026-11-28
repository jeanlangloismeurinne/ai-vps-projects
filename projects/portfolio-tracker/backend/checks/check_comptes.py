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
  [P]   (lot 2, C9 bis) la règle générale des titres de participation, lue dans les données détaillées
        d'un rapport : NVDA réel (12 886 courants, 22 251 + 4 840 non courants au 25/01/2026, 3 387 au
        26/01/2025, 381 non rapprochés nommés) ; MSFT réel (tout est déjà dans les placements ou la
        trésorerie : rien séparé, aucun double comptage) ; formes fictives : ligne propre, emplacement
        standard, ligne de placements déclinée par instrument, emplacement inconnu, plus que le solde,
        ligne lue par une autre ligne du gabarit, total non rapproché, rapport illisible, instant sans
        rapport ; aucune exception par société vers ces lignes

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


# ── Les données détaillées d'un rapport fictif (instance + arbre de calcul) ───────────────────────

_NS = ('xmlns="http://www.xbrl.org/2003/instance" xmlns:us-gaap="http://fasb.org/us-gaap/2025" '
       'xmlns:xbrldi="http://xbrl.org/2006/xbrldi" xmlns:fic="http://fictive.example/2025"')


def _qn(nom):
    return nom if ":" in nom else f"us-gaap:{nom}"


def rapport_fictif(instants, arbre, valeurs, declines=(), *, document="doc-rapport-fictif",
                   depot="0000000000-26-000001", publie_le="2026-02-20", instance=True):
    """`arbre` : parent → enfants (le bilan) ; `valeurs` : concept → montant (M) à chaque instant, ou
    {instant: montant} ; `declines` : (concept, montant, [(axe, membre)…]) à chaque instant."""
    ctx, faits, n = [], [], 0
    for inst in instants:
        ctx.append(f'<context id="c-{inst}"><entity><identifier scheme="x">0</identifier></entity>'
                   f'<period><instant>{inst}</instant></period></context>')
        for concept, v in valeurs.items():
            v = v.get(inst) if isinstance(v, dict) else v
            if v is not None:
                faits.append(f'<{_qn(concept)} contextRef="c-{inst}" unitRef="usd" decimals="-6">'
                             f'{int(v * M)}</{_qn(concept)}>')
        for concept, v, axes in declines:
            n += 1
            seg = "".join(f'<xbrldi:explicitMember dimension="{_qn(a)}">{_qn(m)}</xbrldi:explicitMember>'
                          for a, m in axes)
            ctx.append(f'<context id="d-{n}"><entity><identifier scheme="x">0</identifier><segment>{seg}'
                       f'</segment></entity><period><instant>{inst}</instant></period></context>')
            faits.append(f'<{_qn(concept)} contextRef="d-{n}" unitRef="usd" decimals="-6">{int(v * M)}'
                         f'</{_qn(concept)}>')
    ins = (f'<?xml version="1.0"?><xbrl {_NS}>' + "".join(ctx) +
           '<unit id="usd"><measure>iso4217:USD</measure></unit>' + "".join(faits) + "</xbrl>")
    locs, arcs = set(), []
    for parent, enfants in arbre.items():
        for e in enfants:
            locs |= {parent, e}
            arcs.append(f'<link:calculationArc xlink:type="arc" xlink:from="l_{parent}" xlink:to="l_{e}" '
                        f'weight="1"/>')
    cal = ('<?xml version="1.0"?><link:linkbase xmlns:link="http://www.xbrl.org/2003/linkbase" '
           'xmlns:xlink="http://www.w3.org/1999/xlink"><link:calculationLink xlink:type="extended" '
           'xlink:role="http://fictive.example/role/BilanFictif">' +
           "".join(f'<link:loc xlink:type="locator" xlink:label="l_{c}" xlink:href="f.xsd#'
                   f'{_qn(c).replace(":", "_")}"/>' for c in sorted(locs)) + "".join(arcs) +
           "</link:calculationLink></link:linkbase>")
    fichiers = {"fictif_cal.xml": cal.encode()}
    if instance:
        fichiers["fictif_htm.xml"] = ins.encode()
    return {"document": document, "depot": depot, "publie_le": publie_le, "fichiers": fichiers}


INSTANTS_FICTIFS = [f"{a}-12-31" for a in range(2020, 2026)] + ["2026-06-30"]


def bilan_fictif(instant_actif=None, *, autres_nc=None, autres_c=None, en_plus=None, declines=(),
                 courant_en_plus=None, instants=None):
    """Le bilan de la société fictive à chaque instant : actif = actif courant + autres actifs non
    courants (+ lignes `en_plus`) ; actif courant = trésorerie + autres actifs courants (+
    `courant_en_plus`). Les montants suivent `societe_fictive`."""
    instants = instants or INSTANTS_FICTIFS
    an = {f"{2020 + i}-12-31": i for i in range(6)}
    actif = {i: 2000 + 200 * k for i, k in an.items()} | {"2026-06-30": 3050}
    ac = {i: 800 + 50 * k for i, k in an.items()} | {"2026-06-30": 900}
    tr = {i: 300 + 20 * k for i, k in an.items()} | {"2026-06-30": 380}
    en_plus, courant_en_plus = en_plus or {}, courant_en_plus or {}
    valeurs = {"Assets": actif, "AssetsCurrent": ac, "CashAndCashEquivalentsAtCarryingValue": tr,
               "OtherAssetsCurrent": {i: ac[i] - tr[i] - sum(courant_en_plus.values()) for i in actif},
               "OtherAssetsNoncurrent": {i: actif[i] - ac[i] - sum(en_plus.values()) for i in actif},
               **en_plus, **courant_en_plus}
    arbre = {"Assets": ["AssetsCurrent", "OtherAssetsNoncurrent", *en_plus],
             "AssetsCurrent": ["CashAndCashEquivalentsAtCarryingValue", "OtherAssetsCurrent", *courant_en_plus]}
    return rapport_fictif(instants, arbre, valeurs, declines)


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
    t = ref["titres_de_participation"]
    out |= set(t["concepts"]) | {t["axe_emplacement"]} | set(t["axes_instrument"]) | set(t["membres_titres"])
    out |= set(t["membres_emplacement"]) | {c for v in t["membres_emplacement"].values() for c in v}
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
    b.check([m.objet for m in c.manques] == ["titres_non_lus"] and
            c.manques[0].genre == "donnees_detaillees_du_rapport",
            "[P] sans données détaillées, les titres de participation non lus sont un manque nommé, avec le genre",
            str(c.manques))
    complet, exc = essai(C.etablir_comptes, societe_fictive(), emetteur=EMETTEUR, document=DOC,
                         rapports=[bilan_fictif()])
    b.check(complet is not None and not complet.manques,
            "[C2] rien ne manque à la société fictive complète", str(exc or complet.manques))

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
    b.check(q is not None and [m.objet for m in q.manques] == ["sans_exercice", "titres_non_lus"]
            and not q.manques[0].genre,
            "[C10] le manque est nommé : comptes annuels à ressaisir, aucune collecte ne le comble",
            str(q and q.manques))
    vide, exc = essai(C.etablir_comptes, {}, emetteur=EMETTEUR, document=DOC)
    b.check(vide is not None and vide.etat == C.SANS_DONNEES and
            [(m.objet, m.genre) for m in vide.manques] == [("sans_donnees_structurees",
                                                             "donnees_comptables_structurees")],
            "[C10] sans données structurées : le manque et le genre de document qui le comble",
            str(exc or (vide.etat, vide.manques)))
    deux, _ = essai(C.etablir_comptes, societe_fictive(annees=range(2024, 2027)), emetteur=EMETTEUR, document=DOC)
    b.check(deux is not None and [m.objet for m in deux.manques] == ["exercices_incomplets", "titres_non_lus"],
            "[C10] moins de cinq exercices : le manque est nommé", str(deux and deux.manques))

    verifier_titres(b)

    # Les besoins initiaux restent ceux de l'arbitrage du 2026-11-21.
    b.check([x["genre"] for x in C.besoins_initiaux()] == ["derniers_comptes_annuels",
                                                           "donnees_comptables_structurees"],
            "[K11] les besoins initiaux sont inchangés")
    return b.summary()


def _rel(c, instant):
    return sorted(((p.ligne_du_bilan, round(p.montant / M), p.decision, p.vers) for p in c.participations
                   if p.instant == instant), key=str) if c else None


def _v(c, ligne, periode):
    x = c.case(ligne, periode) if c else None
    return (x.etat, None if x.valeur is None else round(x.valeur / M)) if x else None


def verifier_titres(b):
    """[P] la règle générale des titres de participation (lot 2, C9 bis)."""
    def reel(nom):
        r = json.loads((FIXTURES / "comptes" / f"{nom}_rapport_detaille.json").read_text(encoding="utf-8"))
        r["fichiers"] = {k: v.encode() for k, v in r["fichiers"].items()}
        return r

    # NVDA réel : le rapport annuel clos le 25/01/2026
    nv, exc = essai(C.etablir_comptes, fixture("socle_comptes/NVDA.json"), emetteur="NVDA", document="doc-NVDA",
                    rapports=[reel("NVDA")])
    b.check(_rel(nv, "2026-01-25") == sorted([
        ("EquitySecuritiesFVNINoncurrent", 22251, "separe", "participations"),
        ("MarketableSecuritiesAndEquitySecuritiesFVNI", 12886, "separe", "participations_courantes"),
        ("OtherAssetsNoncurrent", 4840, "separe", "participations")], key=str),
        "[P] NVDA réel au 25/01/2026 : 12 886 courants (fondus aux placements), 22 251 (ligne propre) et "
        "4 840 (autres actifs non courants)", str(exc or _rel(nv, "2026-01-25")))
    b.check(_v(nv, "participations_courantes", "B2026-01-25") == ("depose", 12886) and
            _v(nv, "participations", "B2026-01-25") == ("par_somme", 27091) and
            _v(nv, "autres_actifs_courants", "B2026-01-25") == ("par_difference", 3180),
            "[P] NVDA réel : les cases reçoivent les titres, le solde courant retombe sur les charges payées "
            "d'avance (3 180)", str([_v(nv, l, "B2026-01-25") for l in
                                      ("participations_courantes", "participations", "autres_actifs_courants")]))
    case = nv.case("participations", "B2026-01-25") if nv else None
    b.check(case is not None and len(case.origines) == 2 and all(
        o["document"] == "doc-NVDA-rapport-detaille" and o["accn"] == "0001045810-26-000021" and o["concept"]
        and o["end"] == "2026-01-25" and "axes" in o for o in case.origines),
            "[P] NVDA réel : chaque titre séparé dit son origine (document du rapport, dépôt, concept, axes)",
            str(case and case.origines))
    b.check(_rel(nv, "2025-01-26") == sorted([("EquitySecuritiesFVNINoncurrent", 3387, "separe", "participations"),
                                              ("", 381, "non_rapproche", "")], key=str) and
            _v(nv, "participations", "B2025-01-26") == ("depose", 3387),
            "[P] NVDA réel au 26/01/2025 : 3 387 séparés ; 381 déclarés sans emplacement nommés, non séparés",
            str(_rel(nv, "2025-01-26")))
    b.check(nv is not None and not [x for x in nv.bouclages if x.statut == "ecart"] and
            {m.objet for m in nv.manques} == {"titres_non_lus", "titres_non_localises"} and
            "2026-07-26" in next(m.detail for m in nv.manques if m.objet == "titres_non_lus") and
            "381 M" in next(m.detail for m in nv.manques if m.objet == "titres_non_localises"),
            "[P] NVDA réel : aucun écart ; les bilans sans rapport et les 381 sont des manques nommés",
            str(nv and nv.manques))
    b.check(nv is not None and [(x.ligne, x.origine) for x in nv.classements] ==
            [("participations", "regle_generale"), ("participations_courantes", "regle_generale")],
            "[P] NVDA réel : les classements viennent de la règle générale, aucun de l'exception",
            str(nv and nv.classements))
    sans, _ = essai(C.etablir_comptes, fixture("socle_comptes/NVDA.json"), emetteur="NVDA", document="d")
    rs = lambda c: {x["id"]: x["valeur"] for x in C.ratios(c)["synthese"]} if c else {}
    b.check(sans is not None and nv is not None and
            _v(sans, "capital_employe", "B2026-01-25")[1] - _v(nv, "capital_employe", "B2026-01-25")[1] == 39977
            and rs(nv)["capital_par_point_de_croissance"] < rs(sans)["capital_par_point_de_croissance"],
            "[P] NVDA réel : le capital employé perd exactement les 39 977 séparés, les ratios suivent",
            str((_v(sans, "capital_employe", "B2026-01-25"), _v(nv, "capital_employe", "B2026-01-25"))))

    # MSFT réel : tout est déjà hors du capital (placements, trésorerie) — aucun double comptage
    ms, exc = essai(C.etablir_comptes, fixture("socle_comptes/MSFT.json"), emetteur="MSFT", document="doc-MSFT",
                    rapports=[reel("MSFT")])
    b.check(_rel(ms, "2026-06-30") == sorted([
        ("CashAndCashEquivalentsAtCarryingValue", 1616, "deja_hors", ""),
        ("LongTermInvestments", 27240, "deja_hors", "")], key=str) and
            _v(ms, "participations", "B2026-06-30") == ("compte_zero", None) and
            _v(ms, "participations_courantes", "B2026-06-30") == ("compte_zero", None),
            "[P] MSFT réel : 27 240 dans les placements, 1 616 dans la trésorerie, déjà hors du capital ; rien "
            "n'est séparé", str(exc or _rel(ms, "2026-06-30")))
    b.check(ms is not None and not ms.classements and
            "titres_non_localises" not in {m.objet for m in ms.manques},
            "[P] MSFT réel : aucun classement, aucun titre non rapproché (les 12 000 et 12 400 sont dans les "
            "placements)", str(ms and (ms.classements, ms.manques)))

    # Formes fictives (principe 4 : d'autres formes que NVDA et MSFT)
    def fic(rapport, faits=None):
        return essai(C.etablir_comptes, faits or societe_fictive(), emetteur=EMETTEUR, document=DOC,
                     rapports=[rapport])

    fin = "2025-12-31"
    c, exc = fic(bilan_fictif(en_plus={"EquityMethodInvestments": 300}))
    b.check(_rel(c, fin) == [("EquityMethodInvestments", 300, "separe", "participations")] and
            _v(c, "participations", "B" + fin) == ("depose", 300) and
            _v(c, "autres_actifs_non_courants", "B" + fin) == ("par_difference", 1650),
            "[P] une ligne propre au bilan (mises en équivalence) : séparée, le solde diminue d'autant",
            str(exc or (_rel(c, fin), _v(c, "participations", "B" + fin))))
    loc = ("BalanceSheetLocationAxis", "OtherCurrentAssetsMember")
    c, exc = fic(bilan_fictif(declines=[("EquitySecuritiesFvNi", 100, [loc])]))
    b.check(_rel(c, fin) == [("OtherAssetsCurrent", 100, "separe", "participations_courantes")] and
            _v(c, "autres_actifs_courants", "B" + fin) == ("par_difference", 550),
            "[P] un emplacement standard (autres actifs courants) : séparés vers les participations courantes",
            str(exc or _rel(c, fin)))
    c, exc = fic(bilan_fictif(declines=[("EquitySecuritiesFvNi", 100, [loc]),
                                        ("EquitySecuritiesFvNiCurrentAndNoncurrent", 100, [loc])]))
    b.check(_rel(c, fin) == [("OtherAssetsCurrent", 100, "separe", "participations_courantes")],
            "[P] deux concepts de titres au même emplacement : le plus grand, jamais leur somme",
            str(exc or _rel(c, fin)))
    propre = ("BalanceSheetLocationAxis", "fic:TitresEtPlacementsMember")
    r = bilan_fictif(courant_en_plus={"fic:TitresEtPlacements": 250},
                     declines=[("EquitySecuritiesFvNiCurrentAndNoncurrent", 90, [propre]),
                               ("fic:TitresEtPlacements", 250, [propre])])
    c, exc = fic(r)
    b.check(_rel(c, fin) == [("TitresEtPlacements", 90, "separe", "participations_courantes")],
            "[P] un emplacement propre à la société, déclaré par sa ligne pour toute sa valeur : reconnu",
            str(exc or _rel(c, fin)))
    faits = avec_concept(societe_fictive(), "ShortTermInvestments", 0.05)
    instr = ("FinancialInstrumentAxis", "EquitySecuritiesMember")
    r = bilan_fictif(courant_en_plus={"ShortTermInvestments": 150},
                     declines=[("ShortTermInvestments", 80, [instr])], instants=[fin])
    c, exc = fic(r, faits)
    b.check(_rel(c, fin) == [("ShortTermInvestments", 80, "deja_hors", "")] and
            _v(c, "participations_courantes", "B" + fin) == ("compte_zero", None),
            "[P] une ligne de placements déclinée par instrument : déjà hors du capital, rien n'est séparé",
            str(exc or _rel(c, fin)))
    inconnu = ("BalanceSheetLocationAxis", "fic:EmplacementInconnuMember")
    c, exc = fic(bilan_fictif(declines=[("EquitySecuritiesFvNi", 70, [inconnu])]))
    b.check(_rel(c, fin) == [("", 70, "non_localise", "")] and
            _v(c, "participations_courantes", "B" + fin) == ("compte_zero", None) and
            "titres_non_localises" in {m.objet for m in c.manques},
            "[P] un emplacement qui ne désigne aucune ligne : rien n'est séparé, le manque est nommé",
            str(exc or (_rel(c, fin), c and c.manques)))
    c, exc = fic(bilan_fictif(declines=[("EquitySecuritiesFvNi", 700, [loc])]))
    b.check(_rel(c, fin) == [("OtherAssetsCurrent", 700, "refuse", "")] and
            _v(c, "participations_courantes", "B" + fin) == ("compte_zero", None) and
            _v(c, "autres_actifs_courants", "B" + fin) == ("par_difference", 650),
            "[P] plus que le solde qui les contiendrait : refusé (double comptage), rien n'est séparé",
            str(exc or _rel(c, fin)))
    faits = avec_concept(societe_fictive(), "IntangibleAssetsNetExcludingGoodwill", 0.1)
    ailleurs = ("BalanceSheetLocationAxis", "fic:IncorporelsMember")
    r = bilan_fictif(en_plus={"IntangibleAssetsNetExcludingGoodwill": 300},
                     declines=[("EquitySecuritiesFvNi", 40, [ailleurs]),
                               ("IntangibleAssetsNetExcludingGoodwill", 300, [ailleurs])], instants=[fin])
    c, exc = fic(r, faits)
    b.check(_rel(c, fin) == [("IntangibleAssetsNetExcludingGoodwill", 40, "range_ailleurs", "")] and
            _v(c, "participations", "B" + fin) == ("compte_zero", None),
            "[P] dans une ligne lue par une autre ligne du gabarit : rien n'est séparé, c'est dit",
            str(exc or _rel(c, fin)))
    c, exc = fic(bilan_fictif(en_plus={"EquityMethodInvestments": 300},
                              declines=[("EquitySecuritiesWithoutReadilyDeterminableFairValueAmount", 300, []),
                                        ("EquitySecuritiesFvNi", 55, [("FinancialInstrumentAxis",
                                                                       "fic:CoteesMember")])]))
    b.check(_rel(c, fin) == sorted([("EquityMethodInvestments", 300, "separe", "participations"),
                                    ("", 55, "non_rapproche", "")], key=str),
            "[P] un total de titres sans emplacement : expliqué par un relevé (300) il se tait ; inexpliqué (55), "
            "il est nommé à vérifier", str(exc or _rel(c, fin)))
    c, exc = fic(bilan_fictif(en_plus={"EquityMethodInvestments": 300}, instants=["2025-12-31"]))
    b.check(c is not None and _v(c, "participations", "B2025-12-31") == ("depose", 300) and
            _v(c, "participations", "B2024-12-31") == ("compte_zero", None) and
            "2024-12-31" in next((m.detail for m in c.manques if m.objet == "titres_non_lus"), ""),
            "[P] un instant sans rapport n'est pas touché, et il est nommé (avec la non-homogénéité des ratios)",
            str(exc or (c and c.manques)))
    c, exc = fic(bilan_fictif(en_plus={"EquityMethodInvestments": 300}) | {"fichiers": {
        "fictif_cal.xml": bilan_fictif()["fichiers"]["fictif_cal.xml"]}})
    b.check(c is not None and not c.participations and "illisible" in next(
        (m.detail for m in c.manques if m.objet == "titres_non_lus"), ""),
            "[P] un rapport sans instance : illisible, nommé, rien n'est séparé", str(exc or (c and c.manques)))
    vieux = bilan_fictif(en_plus={"EquityMethodInvestments": 100}, instants=[fin]) | {"publie_le": "2025-02-20",
                                                                                     "depot": "ancien"}
    c, exc = essai(C.etablir_comptes, societe_fictive(), emetteur=EMETTEUR, document=DOC,
                   rapports=[vieux, bilan_fictif(en_plus={"EquityMethodInvestments": 300}, instants=[fin])])
    b.check(_v(c, "participations", "B" + fin) == ("depose", 300),
            "[P] deux rapports couvrent le même bilan : le plus récent fait foi", str(exc or _rel(c, fin)))

    # Aucune exception par société vers les lignes de la règle
    ref_exc = copy.deepcopy(CC.referentiel())
    ref_exc["exceptions"].append({"emetteur": EMETTEUR, "ligne": "participations", "concepts": ["FictiveX"],
                                  "motif": "une exception de titres de participation pour une seule société, interdite",
                                  "piece": "https://example.invalid/piece"})
    origine = CC.referentiel
    CC.referentiel = lambda: ref_exc
    try:
        _, exc = essai(C.etablir_comptes, societe_fictive(), emetteur=EMETTEUR, document=DOC)
        b.check(isinstance(exc, C.ReferentielInvalide),
                "[P] une exception par société vers une ligne de titres de participation est refusée", repr(exc))
    finally:
        CC.referentiel = origine


if __name__ == "__main__":
    sys.exit(main())
