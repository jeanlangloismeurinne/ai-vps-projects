"""Contrôle du module « Comptes et segments » (M4), lot 1 — société fictive et fixtures réelles, sans
base, sans réseau, sans dépense. Acceptation : `roadmap/archive/V3-M4-comptes-segments.md` §3. Rougi par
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
  [V]   (lot 3, C5) la ventilation : NVDA réel (secteurs, activités, zones raccordés au chiffre d'affaires
        publié, douze mois compris ; chaque cellule dit son rapport ; faits non rattachés listés ; le
        résultat sectoriel qui dépasse le total est dit, sans être un manque) ; RVMD réel (secteur
        unique) ; formes fictives : aucun rapport, rapport illisible, chiffre d'affaires non raccordé
  [D]   (lot 3, C6) deux découpages superposés sur un même axe, reconnus par les montants, raccordés à
        part, jamais additionnés ; un membre transversal hors découpage ; un ensemble qui ne retombe
        qu'à une période n'est pas retenu ; trop de membres : non résolu, nommé ; NVDA réel sans fichier
        de hiérarchie : les montants rebâtissent les deux découpages publiés
  [R]   (lot 3, C7) le périmètre : NVDA réel (activités : addition vérifiée, découpage antérieur à part ;
        zones : rupture, série comparable depuis le 28/01/2024, ce qu'elle exclut dit) ; formes fictives :
        regroupement de deux membres, rupture, acquisition significative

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
    v = ref["ventilation"]
    noms = {a["axe"] for a in v["axes"]} | {c for a in v["axes"] for c in a.get("concepts") or ()} | \
        {q for a in v["axes"] for q in a.get("qualificateurs") or ()} | set(v["membres_secteur_unique"]) | \
        {q["axe"] for q in v["qualificateurs_neutres"]} | {q["membre"] for q in v["qualificateurs_neutres"]}
    out |= noms | {n.split(":", 1)[1] for n in noms}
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
    fichiers = sorted(MODULE.rglob("*.py"))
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
    b.check([m.objet for m in c.manques] == ["titres_non_lus", "ventilation_non_lue"] and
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
    b.check(q is not None and [m.objet for m in q.manques] == ["sans_exercice", "titres_non_lus", "ventilation_non_lue"]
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
    b.check(deux is not None and [m.objet for m in deux.manques] == ["exercices_incomplets", "titres_non_lus",
                                                                      "ventilation_non_lue"],
            "[C10] moins de cinq exercices : le manque est nommé", str(deux and deux.manques))

    verifier_titres(b)
    verifier_ventilation(b)
    verifier_refaits(b)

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
    # Deux rapports qui clôturent le même bilan et situent autant (un rapport refait) : le plus récent.
    vieux = bilan_fictif(declines=[("EquitySecuritiesFvNi", 300,
                                    [("BalanceSheetLocationAxis", "OtherNoncurrentAssetsMember")])],
                         instants=[fin]) | {"publie_le": "2025-02-20", "depot": "ancien"}
    c, exc = essai(C.etablir_comptes, societe_fictive(), emetteur=EMETTEUR, document=DOC,
                   rapports=[vieux, bilan_fictif(en_plus={"EquityMethodInvestments": 300}, instants=[fin])])
    b.check(_v(c, "participations", "B" + fin) == ("depose", 300) and
            _rel(c, fin) == [("EquityMethodInvestments", 300, "separe", "participations")],
            "[P] deux rapports couvrent le même bilan : le plus récent fait foi", str(exc or _rel(c, fin)))
    # NVDA réel (2026-12-05) : parmi les rapports qui couvrent un bilan, celui qui situe le mieux ses titres.
    def deux(premier, second):
        return essai(C.etablir_comptes, societe_fictive(), emetteur=EMETTEUR, document=DOC, rapports=[premier, second])
    plus_tard = {"publie_le": "2026-08-01", "depot": "posterieur"}
    situe_clos = bilan_fictif(en_plus={"EquityMethodInvestments": 300}, instants=[fin])
    vague_clos = bilan_fictif(declines=[("EquitySecuritiesWithoutReadilyDeterminableFairValueAmount", 300, [])],
                              instants=[fin])
    c, exc = deux(situe_clos, bilan_fictif(
        declines=[("EquitySecuritiesWithoutReadilyDeterminableFairValueAmount", 300, [])],
        instants=[fin, "2026-06-30"]) | plus_tard)
    b.check(_rel(c, fin) == [("EquityMethodInvestments", 300, "separe", "participations")],
            "[P] le rapport qui situe les titres l'emporte sur un rapport plus récent qui les laisse inexpliqués",
            str(exc or _rel(c, fin)))
    c, exc = deux(vague_clos, bilan_fictif(en_plus={"EquityMethodInvestments": 300},
                                           instants=[fin, "2026-06-30"]) | plus_tard)
    b.check(_rel(c, fin) == [("EquityMethodInvestments", 300, "separe", "participations")],
            "[P] le rapport qui situe les titres l'emporte sur le rapport que le bilan clôt",
            str(exc or _rel(c, fin)))
    c, exc = deux(situe_clos, bilan_fictif(
        declines=[("EquitySecuritiesFvNi", 300, [("BalanceSheetLocationAxis", "OtherNoncurrentAssetsMember")])],
        instants=[fin, "2026-06-30"]) | plus_tard)
    b.check(_rel(c, fin) == [("EquityMethodInvestments", 300, "separe", "participations")],
            "[P] à information égale, un bilan se lit dans le rapport qu'il clôt", str(exc or _rel(c, fin)))
    c, exc = deux(bilan_fictif(instants=[fin]), bilan_fictif(
        declines=[("EquitySecuritiesWithoutReadilyDeterminableFairValueAmount", 300, [])],
        instants=[fin, "2026-06-30"]) | plus_tard)
    b.check(_rel(c, fin) == [("", 300, "non_rapproche", "")],
            "[P] un rapport muet sur les titres ne fait pas taire celui qui les nomme sans les situer",
            str(exc or _rel(c, fin)))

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


# ── Lot 3 : ventilation, découpages superposés, périmètre ────────────────────────────────────────

_NS_V = ('xmlns="http://www.xbrl.org/2003/instance" xmlns:us-gaap="http://fasb.org/us-gaap/2025" '
         'xmlns:srt="http://fasb.org/srt/2025" xmlns:xbrldi="http://xbrl.org/2006/xbrldi" '
         'xmlns:fic="http://fictive.example/2025"')
CA = "RevenueFromContractWithCustomerExcludingAssessedTax"
AXE_PRODUITS = "srt:ProductOrServiceAxis"


def rapport_ventile(par_exercice, *, axe=AXE_PRODUITS, depot="0000000000-26-000001", publie_le="2026-02-20",
                    formulaire="annuel", document=None, en_plus=""):
    """Un rapport fictif qui ventile le chiffre d'affaires de la société fictive : `par_exercice` =
    {année : {membre : montant (M)}} ; chaque membre est publié sur `axe`, sans hiérarchie déclarée."""
    ctx, faits, n = [], [], 0
    for an, membres in par_exercice.items():
        for membre, v in membres.items():
            n += 1
            ctx.append(f'<context id="v{n}"><entity><identifier scheme="x">0</identifier><segment>'
                       f'<xbrldi:explicitMember dimension="{axe}">fic:{membre}Member</xbrldi:explicitMember>'
                       f'</segment></entity><period><startDate>{an}-01-01</startDate><endDate>{an}-12-31'
                       f'</endDate></period></context>')
            faits.append(f'<us-gaap:{CA} contextRef="v{n}" unitRef="usd" decimals="-6">{int(v * M)}</us-gaap:{CA}>')
    xml = (f'<?xml version="1.0"?><xbrl {_NS_V}>' + "".join(ctx) +
           '<unit id="usd"><measure>iso4217:USD</measure></unit>' + "".join(faits) + en_plus + "</xbrl>")
    return {"document": document or f"doc-{depot}", "depot": depot, "publie_le": publie_le,
            "formulaire": formulaire, "fichiers": {"fictif_htm.xml": xml.encode()}}


def _ventile(rapports, faits=None):
    c, exc = essai(C.etablir_comptes, faits or societe_fictive(), emetteur=EMETTEUR, document=DOC, rapports=rapports)
    return c, exc


def _rac(v, axe, periode, dec="d1", ligne="chiffre_affaires"):
    r = v.raccord(axe, ligne, periode, dec) if v else None
    return (r.statut, round(r.somme / M), None if r.total is None else round(r.total / M)) if r else None


def _manque(c, objet):
    return next((m for m in c.manques if m.objet == objet), None) if c else None


def _rapport_reel(ticker, accn, parties=("inst", "lab", "def")):
    import gzip
    d = FIXTURES / "ventilation"
    meta = json.loads((d / f"{ticker}_{accn}.json").read_text(encoding="utf-8"))
    return {"document": f"doc-{accn}", "depot": accn, "publie_le": meta["filed"], "formulaire": meta["form"],
            "fichiers": {f"{ticker}_{s}.xml": gzip.decompress((d / f"{ticker}_{accn}_{s}.xml.gz").read_bytes())
                         for s in parties}}


NVDA_RAPPORTS = ("0001045810-26-000021", "0001045810-26-000075", "0001045810-25-000209")
APPLE_FICTIVE = {   # Produits = A + B + C ; total = Produits + Services = A + B + C + Services
    2023: {"Produits": 900, "Services": 400, "A": 520, "B": 280, "C": 100},
    2024: {"Produits": 950, "Services": 450, "A": 560, "B": 290, "C": 100},
    2025: {"Produits": 1000, "Services": 500, "A": 610, "B": 270, "C": 120},
}


def rapport_periodes(faits, *, depot, publie_le, formulaire="trimestriel"):
    """Un rapport fictif à périodes libres : `faits` = [(membre ou None pour le total, début, fin, montant (M))],
    chaque membre sur l'axe des produits (sans hiérarchie). Sert aux périodes refaites (réouverture de M4)."""
    ctx, xs = [], []
    for n, (membre, debut, fin, v) in enumerate(faits, 1):
        seg = ("" if membre is None else
               f'<segment><xbrldi:explicitMember dimension="{AXE_PRODUITS}">fic:{membre}Member'
               f'</xbrldi:explicitMember></segment>')
        ctx.append(f'<context id="p{n}"><entity><identifier scheme="x">0</identifier>{seg}</entity><period>'
                   f'<startDate>{debut}</startDate><endDate>{fin}</endDate></period></context>')
        xs.append(f'<us-gaap:{CA} contextRef="p{n}" unitRef="usd" decimals="-6">{int(v * M)}</us-gaap:{CA}>')
    xml = (f'<?xml version="1.0"?><xbrl {_NS_V}>' + "".join(ctx) +
           '<unit id="usd"><measure>iso4217:USD</measure></unit>' + "".join(xs) + "</xbrl>")
    return {"document": f"doc-{depot}", "depot": depot, "publie_le": publie_le, "formulaire": formulaire,
            "fichiers": {"fictif_htm.xml": xml.encode()}}


T1 = ("2026-01-01", "2026-03-31")
S1 = ("2026-01-01", "2026-06-30")
T2 = ("2026-04-01", "2026-06-30")
Q1_ID = "cumul du 2026-01-01 au 2026-03-31"


def _rapports_refaits(*, a_h1=1400, b_h1=900, a_t2=750, b_t2=550, a_t1=600, b_t1=400):
    """Le 10-Q de T1 (A 600, B 400), puis celui de T2 : semestre et trimestre seul. Par défaut la société a
    reclassé un client de B vers A : T1 vu par le rapport de T2 = A 650, B 350 (total inchangé, 1 000)."""
    r1 = rapport_periodes([("A", *T1, a_t1), ("B", *T1, b_t1), (None, *T1, a_t1 + b_t1)],
                          depot="0000000000-26-000011", publie_le="2026-05-01")
    r2 = rapport_periodes([("A", *S1, a_h1), ("B", *S1, b_h1), (None, *S1, a_h1 + b_h1),
                           ("A", *T2, a_t2), ("B", *T2, b_t2), (None, *T2, a_t2 + b_t2)],
                          depot="0000000000-26-000012", publie_le="2026-08-01")
    return [rapport_ventile({2025: {"A": 1000, "B": 500}}), r1, r2]


def verifier_refaits(b):
    """[RF] réouverture de M4 (2026-12-20) — les périodes refaites par la société : la dernière version publiée
    d'une période, déduite à l'intérieur d'un même rapport (cumul − trimestre seul), jamais un mélange."""
    c, exc = _ventile(_rapports_refaits())
    v = c.ventilation if c else None
    refs = sorted((r.membre, r.periode, round(r.ancien / M), round(r.nouveau / M), r.depot_ancien, r.depot)
                  for r in v.refaits) if v else None
    b.check(refs == [("fic:AMember", Q1_ID, 600, 650, "0000000000-26-000011", "0000000000-26-000012"),
                     ("fic:BMember", Q1_ID, 400, 350, "0000000000-26-000011", "0000000000-26-000012")],
            "[RF] R3 un reclassement entre membres : le T1 refait est nommé, membre par membre (ancien, nouveau, "
            "rapports)", str(exc or refs))
    a = v.cellule("activites", "chiffre_affaires", "fic:AMember", Q1_ID) if v else None
    b.check(a is not None and round(a.valeur / M) == 650 and a.origine == "refait" and a.depot == "0000000000-26-000012"
            and a.document == "doc-0000000000-26-000012",
            "[RF] R2 la période sert la version du rapport récent : semestre − trimestre seul du MÊME rapport (650)",
            str(a))
    b.check(v is not None and _rac(v, "activites", Q1_ID) == ("boucle", 1000, 1000) and
            not _manque(c, "ventilation_non_raccordee"),
            "[RF] le T1 refait retombe sur son total (1 000), sans manque", str(v and _rac(v, "activites", Q1_ID)))
    b.check(v is not None and not any(c_.periode.startswith("cumul du 2026-04-01") for c_ in v.cellules),
            "[RF] R1 le trimestre seul ne devient jamais une période de la série : il prouve, il ne s'ajoute pas",
            str(v and sorted({c_.periode for c_ in v.cellules})))
    # Un troisième rapport (T3 : neuf mois et trimestre seul), cohérent avec le rapport de T2 et sans période commune
    # avec celui de T1 : le refait reste la référence — le rapport récent continue la version la plus récente
    # (lot C, constaté sur NVDA réel le 2026-12-20 : le 10-Q de T3 ramenait le T1 d'avant le refait).
    r3 = rapport_periodes([("A", "2026-01-01", "2026-09-30", 2150), ("B", "2026-01-01", "2026-09-30", 1450),
                           (None, "2026-01-01", "2026-09-30", 3600),
                           ("A", "2026-07-01", "2026-09-30", 750), ("B", "2026-07-01", "2026-09-30", 550),
                           (None, "2026-07-01", "2026-09-30", 1300)],
                          depot="0000000000-26-000013", publie_le="2026-11-01")
    c, exc = _ventile(_rapports_refaits() + [r3])
    v = c.ventilation if c else None
    a = v.cellule("activites", "chiffre_affaires", "fic:AMember", Q1_ID) if v else None
    b.check(a is not None and round(a.valeur / M) == 650 and a.origine == "refait"
            and _rac(v, "activites", Q1_ID) == ("boucle", 1000, 1000),
            "[RF] un rapport plus récent, cohérent avec le refait, le garde : T1 = 650 (jamais la version d'avant)",
            str(exc or a))
    # Sans reclassement : rien n'est refait, le T1 reste celui du rapport de T1.
    c, exc = _ventile(_rapports_refaits(a_h1=1350, b_h1=950))
    v = c.ventilation if c else None
    a = v.cellule("activites", "chiffre_affaires", "fic:AMember", Q1_ID) if v else None
    b.check(v is not None and not v.refaits and a is not None and a.origine == "publie" and round(a.valeur / M) == 600
            and a.depot == "0000000000-26-000011",
            "[RF] R3 aucun écart : aucun refait, la période garde le chiffre de son rapport", str(exc or (v and v.refaits, a)))
    # Un écart d'arrondi (un million sur des faits publiés au million) n'est pas un refait.
    c, exc = _ventile(_rapports_refaits(a_h1=1351, b_h1=949))
    v = c.ventilation if c else None
    a = v.cellule("activites", "chiffre_affaires", "fic:AMember", Q1_ID) if v else None
    b.check(v is not None and not v.refaits and a is not None and round(a.valeur / M) == 600,
            "[RF] un écart d'un million sur des faits arrondis au million est un arrondi, pas un refait",
            str(exc or (v and v.refaits, a)))
    # Le même écart sur des faits publiés au dollar près EST un refait (l'unité se lit sur les montants).
    c, exc = _ventile(_rapports_refaits(a_h1=1351.000001, b_h1=948.999999))
    v = c.ventilation if c else None
    b.check(v is not None and len(v.refaits) == 2,
            "[RF] au dollar près, un million d'écart est un refait", str(exc or (v and v.refaits)))

    # NVDA réel : le 10-Q de T1 puis celui de T2 (reclassement d'ACIE vers Hyperscale au T2 FY2027).
    nv, exc = essai(C.etablir_comptes, fixture("socle_comptes/NVDA.json"), emetteur="NVDA", document=DOC,
                    rapports=[_rapport_reel("NVDA", a) for a in NVDA_RAPPORTS + ("0001045810-26-000052",)])
    v = nv.ventilation if nv else None
    q1 = "cumul du 2026-01-26 au 2026-04-26"
    val = (lambda m, p: (lambda x: x and (round(x.valeur / M), x.origine))(
        v.cellule("activites", "chiffre_affaires", f"nvda:{m}Member", p))) if v else (lambda m, p: None)
    got = (val("Hyperscale", q1), val("AICloudsIndustrialEnterprise", q1), val("DataCenter", q1),
           val("Hyperscale", "cumul du 2025-01-27 au 2025-04-27"))
    b.check(got == ((43051, "refait"), (32195, "refait"), (75246, "publie"), (22260, "refait")),
            "[RF] R3 NVDA réel : T1 FY2027 Hyperscale 43 051 et ACIE 32 195 refaits (10-Q de T1 : 37 869 / 37 377), "
            "Data Center inchangé (75 246) ; T1 FY2026 Hyperscale 22 260 (tableau de raccord de la société)",
            str(exc or got))
    b.check(v is not None and _rac(v, "activites", q1) == ("boucle", 81615, 81615) and
            {r.membre for r in v.refaits if r.ligne == "chiffre_affaires"} ==
            {"nvda:HyperscaleMember", "nvda:AICloudsIndustrialEnterpriseMember"},
            "[RF] NVDA réel : le T1 refait retombe sur 81 615 ; seuls Hyperscale et ACIE sont refaits au chiffre "
            "d'affaires (les arrondis d'un million ne le sont pas)",
            str(v and (_rac(v, "activites", q1), [(r.libelle, r.periode) for r in v.refaits])))

    # NVDA réel, le 10-Q de T3 en plus (lot C, le courrier) : le T1 refait reste la référence.
    nv, exc = essai(C.etablir_comptes, fixture("socle_comptes/NVDA.json"), emetteur="NVDA", document=DOC,
                    rapports=[_rapport_reel("NVDA", a) for a in NVDA_RAPPORTS + ("0001045810-26-000052",
                                                                                "0001045810-26-000101")])
    v = nv.ventilation if nv else None
    val = (lambda m, p: (lambda x: x and (round(x.valeur / M), x.origine))(
        v.cellule("activites", "chiffre_affaires", f"nvda:{m}Member", p))) if v else (lambda m, p: None)
    got = (val("Hyperscale", q1), val("AICloudsIndustrialEnterprise", q1),
           val("Hyperscale", "cumul du 2026-01-26 au 2026-07-26"), val("Hyperscale", "cumul du 2026-01-26 au 2026-10-25"))
    b.check(got == ((43051, "refait"), (32195, "refait"), (91761, "publie"), (151897, "publie")),
            "[RF] NVDA réel avec le 10-Q de T3 : T1 refait gardé (43 051 / 32 195), semestre 91 761, neuf mois 151 897",
            str(exc or got))


def verifier_ventilation(b):
    """[V] C5, [D] C6, [R] C7 — la ventilation, ses découpages et le périmètre (lot 3)."""
    # ── [V] C5 : NVDA réel ─────────────────────────────────────────────────────────────────────────
    nv, exc = essai(C.etablir_comptes, fixture("socle_comptes/NVDA.json"), emetteur="NVDA", document=DOC,
                    rapports=[_rapport_reel("NVDA", a) for a in NVDA_RAPPORTS])
    v = nv.ventilation if nv else None
    b.check(v is not None and v.statut == C.VENTILEE and set(v.axes) == {"activites", "clients", "geographie", "secteurs"},
            "[V] NVDA réel : la ventilation est relevée sur quatre axes", str(exc or (v and (v.statut, v.axes))))
    if v is None:
        return
    fy = "FY2026-01-25"
    cn = v.cellule("secteurs", "chiffre_affaires", "nvda:ComputeAndNetworkingSegmentMember", fy)
    gr = v.cellule("secteurs", "chiffre_affaires", "nvda:GraphicsSegmentMember", fy)
    b.check(cn and gr and round(cn.valeur / M) == 193479 and round(gr.valeur / M) == 22459,
            "[V] NVDA réel : Compute & Networking 193 479, Graphics 22 459 au 25/01/2026", f"{cn}, {gr}")
    b.check(_rac(v, "secteurs", fy) == ("boucle", 215938, 215938) and
            _rac(v, "geographie", fy) == ("boucle", 215938, 215938) and
            _rac(v, "activites", fy) == ("boucle", 215938, 215938),
            "[V] NVDA réel : chaque axe retombe sur le chiffre d'affaires publié (215 938)",
            f"{_rac(v, 'secteurs', fy)} {_rac(v, 'geographie', fy)} {_rac(v, 'activites', fy)}")
    b.check(_rac(v, "activites", "TTM2026-07-26") == ("boucle", 302970, 302970),
            "[V] NVDA réel : les douze derniers mois par activité retombent sur 302 970",
            str(_rac(v, "activites", "TTM2026-07-26")))
    b.check(all(c.document == f"doc-{c.depot}" for c in v.cellules if c.origine == "publie") and
            {c.depot for c in v.cellules} >= set(NVDA_RAPPORTS) and
            [r[0] for r in v.rapports] == list(NVDA_RAPPORTS),
            "[V] chaque cellule publiée dit le rapport de la collecte qui la porte")
    b.check(len(v.non_rattaches) > 0 and v.sous_details > 0 and all(n.concept and n.depot for n in v.non_rattaches),
            "[V] les faits sans ligne du gabarit sont listés (et les sous-détails comptés), jamais perdus",
            f"{len(v.non_rattaches)} / {v.sous_details}")
    ro = v.raccord("secteurs", "resultat_exploitation", fy)
    b.check(ro is not None and ro.statut == "non_ventile" and round(ro.reste / M) == -8910 and
            not _manque(nv, "ventilation_non_raccordee") and not _manque(nv, "ventilation_non_lue") and
            not v.refus,
            "[V] le résultat sectoriel qui dépasse le résultat publié est dit (−8 910), sans être un manque : "
            "seul le chiffre d'affaires doit retomber", f"{ro} {nv.manques} {v.refus}")
    b.check([d.id for d in v.decoupages if d.axe == "activites"] == ["d1"],
            "[D] NVDA réel avec sa hiérarchie : un seul découpage par axe (rien de superposé)",
            str([(d.axe, d.id) for d in v.decoupages]))

    # RVMD réel : un seul secteur, rien à ventiler, ce n'est pas un manque.
    rv, exc = essai(C.etablir_comptes, fixture("socle_comptes/RVMD.json"), emetteur="RVMD", document=DOC,
                    rapports=[_rapport_reel("RVMD", "0001193125-26-071563")])
    b.check(rv is not None and rv.ventilation is not None and rv.ventilation.statut == C.SECTEUR_UNIQUE and
            not [c for c in rv.ventilation.cellules if c.ligne == "chiffre_affaires"] and
            not [m for m in rv.manques if m.objet.startswith("ventilation")],
            "[V] RVMD réel : un seul secteur, rien à ventiler, aucun manque", str(exc or (rv and rv.ventilation.statut)))

    # Formes fictives : aucun rapport, rapport illisible, chiffre d'affaires non raccordé.
    c, _ = _ventile([])
    m = _manque(c, "ventilation_non_lue")
    b.check(c is not None and c.ventilation is None and m is not None and m.genre == "donnees_detaillees_du_rapport",
            "[V] aucun rapport : la ventilation manque, avec le genre qui la comble", str(c and c.manques))
    illisible = {"document": "doc-x", "depot": "0000000000-26-000009", "publie_le": "2026-02-20",
                 "fichiers": {"x.xml": b"<?xml version='1.0'?><linkbase/>"}}
    c, _ = _ventile([illisible])
    m = _manque(c, "ventilation_non_lue")
    b.check(m is not None and "0000000000-26-000009" in m.detail and "illisible" in m.detail,
            "[V] un rapport illisible : nommé dans le manque, rien de partiel", str(c and c.manques))
    c, _ = _ventile([rapport_ventile({2025: {"A": 900, "B": 300}, 2024: {"A": 900, "B": 500}})])
    m = _manque(c, "ventilation_non_raccordee")
    b.check(m is not None and "activites (d1) au FY2025-12-31 : reste" in m.detail and "2024-12-31" not in m.detail,
            "[V] un chiffre d'affaires ventilé qui ne retombe pas sur le total : le reste est dit, à sa période",
            str(c and c.manques))

    # ── [D] C6 : deux découpages superposés ───────────────────────────────────────────────────────
    c, exc = _ventile([rapport_ventile(APPLE_FICTIVE)])
    v = c.ventilation if c else None
    decs = sorted((d.membres, d.hors_decoupage) for d in v.decoupages if d.axe == "activites") if v else None
    p, s = "fic:ProduitsMember", "fic:ServicesMember"
    b.check(decs == [(("fic:AMember", "fic:BMember", "fic:CMember", s), ()), ((p, s), ())],
            "[D] deux découpages superposés reconnus par les montants (Produits / Services, et le détail)",
            str(exc or decs))
    if v is not None:
        d1 = next((d for d in v.decoupages if d.axe == "activites" and p in d.membres), None)
        b.check(d1 is not None and "« ProduitsMember » = « AMember » + « BMember » + « CMember »" in d1.motif,
                "[D] le découpage dit ce qui le relie à l'autre, par les montants", str(d1 and d1.motif))
        racc = [r for r in v.raccords if r.axe == "activites" and r.niveau == "total"]
        b.check(len(racc) == 6 and all(r.statut == "boucle" for r in racc) and
                {round(r.total / M) for r in racc} == {1300, 1400, 1500},
                "[D] chaque découpage est raccordé à part au chiffre d'affaires, à chaque exercice",
                str([(r.decoupage, r.periode, r.statut) for r in racc]))
        b.check(not any(abs(r.somme - 2 * r.total) < 600 * M for r in racc if r.total) and not v.refus and
                not _manque(c, "ventilation_non_raccordee"),
                "[D] jamais additionnés : aucune somme ne porte les deux découpages, aucun refus, aucun manque",
                f"{v.refus} {c.manques}")
    # Un membre transversal ; un ensemble qui ne retombe qu'à une période.
    transv = {a: {**ms, "Cloud": {2023: 330, 2024: 400, 2025: 500}[a]} for a, ms in APPLE_FICTIVE.items()}
    c, exc = _ventile([rapport_ventile(transv)])
    v = c.ventilation if c else None
    decs = [d for d in v.decoupages if d.axe == "activites"] if v else []
    b.check(len(decs) == 2 and all(d.hors_decoupage == ("fic:CloudMember",) for d in decs) and
            all("fic:CloudMember" not in d.membres for d in decs),
            "[D] un membre d'aucun découpage est dit hors découpage, jamais sommé ; « Cloud + Produits », qui ne "
            "retombe qu'en 2025, n'est pas retenu", str(exc or [(d.membres, d.hors_decoupage) for d in decs]))
    # Trop de membres pour chercher : non résolu, nommé.
    larges = {a: {**{f"M{i}": 10 for i in range(15)}, "Gros": 1000 + 100 * (a - 2020)}   # Σ = total + 150
              for a in (2024, 2025)}
    c, exc = _ventile([rapport_ventile(larges)])
    m = _manque(c, "ventilation_non_raccordee")
    b.check(m is not None and "au-delà de 14" in m.detail,
            "[D] trop de membres au premier niveau : les découpages ne sont pas cherchés, c'est nommé",
            str(exc or (c and c.manques)))
    # NVDA réel SANS le fichier de hiérarchie : les montants rebâtissent les deux découpages publiés.
    nv2, exc = essai(C.etablir_comptes, fixture("socle_comptes/NVDA.json"), emetteur="NVDA", document=DOC,
                     rapports=[_rapport_reel("NVDA", "0001045810-26-000021", ("inst", "lab"))])
    v = nv2.ventilation if nv2 else None
    decs = {d.membres: d for d in v.decoupages if d.axe == "activites"} if v else {}
    dc = next((d for d in decs.values() if "nvda:DataCenterMember" in d.membres), None)
    detail = next((d for d in decs.values() if "nvda:ComputeMember" in d.membres), None)
    b.check(len(decs) == 2 and dc is not None and detail is not None and "nvda:DataCenterMember" not in detail.membres
            and "« Data Center » = « Compute » + « Networking »" in dc.motif and
            all(_rac(v, "activites", fy, d.id) == ("boucle", 215938, 215938) for d in decs.values()) and not v.refus,
            "[D] NVDA réel sans hiérarchie déclarée : « Data Center » et « Compute + Networking » sont deux "
            "découpages, chacun raccordé à 215 938, rien d'additionné", str(exc or [d.motif for d in decs.values()]))

    # ── [R] C7 : le périmètre ─────────────────────────────────────────────────────────────────────
    v = nv.ventilation
    pa = next((x for x in v.perimetres if (x.axe, x.ligne) == ("activites", "chiffre_affaires")), None)
    edge = v.cellule("activites", "chiffre_affaires", "nvda:EdgeComputingMember", "FY2024-01-28")
    b.check(pa is not None and pa.decoupages_successifs == 2 and
            {t.type for t in pa.transitions} == {"regroupement", "detail_ajoute"} and
            edge is not None and edge.origine == "passage" and round(edge.valeur / M) == 13397 and
            any("découpage antérieur" in e and "« Gaming »" in e for e in pa.exclut),
            "[R] NVDA réel, activités : changement de découpage typé, Edge Computing 2024 = addition vérifiée "
            "(13 397), l'ancien découpage rendu à part et dit", str(pa and (pa.transitions, pa.exclut)))
    pg = next((x for x in v.perimetres if (x.axe, x.ligne) == ("geographie", "chiffre_affaires")), None)
    b.check(pg is not None and "rupture" in {t.type for t in pg.transitions} and
            pg.comparable_depuis == "FY2024-01-28" and
            any(e.startswith("périodes d'avant FY2024-01-28") for e in pg.exclut),
            "[R] NVDA réel, zones : rupture typée, série comparable depuis le 28/01/2024, et ce qu'elle exclut dit",
            str(pg and (pg.comparable_depuis, pg.exclut)))
    # Fictif : deux membres regroupés en un ; puis une rupture.
    ancien = rapport_ventile({2023: {"X": 700, "Y": 300, "S": 300}, 2024: {"X": 750, "Y": 300, "S": 350}},
                             depot="0000000000-25-000001", publie_le="2025-02-20")
    regroupe = rapport_ventile({2024: {"Z": 1050, "S": 350}, 2025: {"Z": 1100, "S": 400}})
    c, exc = _ventile([ancien, regroupe])
    v = c.ventilation if c else None
    pz = next((x for x in v.perimetres if (x.axe, x.ligne) == ("activites", "chiffre_affaires")), None) if v else None
    z23 = v.cellule("activites", "chiffre_affaires", "fic:ZMember", "FY2023-12-31") if v else None
    b.check(pz is not None and [(t.type, t.anciens, t.nouveaux) for t in pz.transitions
                                if t.type == "regroupement"] == [("regroupement", ("fic:XMember", "fic:YMember"), ("fic:ZMember",))]
            and z23 is not None and z23.origine == "passage" and round(z23.valeur / M) == 1000 and not pz.comparable_depuis,
            "[R] fictif : deux membres regroupés, typé « regroupement » ; 2023 rebâti par addition vérifiée, la "
            "série est comparable de bout en bout", str(exc or (pz and pz.transitions, z23)))
    rompu = rapport_ventile({2024: {"P": 600, "Q": 800}, 2025: {"P": 700, "Q": 800}})
    c, exc = _ventile([ancien, rompu])
    v = c.ventilation if c else None
    pr = next((x for x in v.perimetres if (x.axe, x.ligne) == ("activites", "chiffre_affaires")), None) if v else None
    b.check(pr is not None and "rupture" in {t.type for t in pr.transitions} and pr.comparable_depuis == "FY2024-12-31"
            and any(e.startswith("périodes d'avant FY2024-12-31") for e in pr.exclut) and
            v.cellule("activites", "chiffre_affaires", "fic:PMember", "FY2023-12-31") is None,
            "[R] fictif : une rupture n'est jamais comblée ; la série commence à la rupture et le dit",
            str(exc or (pr and (pr.transitions, pr.comparable_depuis, pr.exclut))))
    # Fictif : une acquisition significative (chiffre d'affaires acquis ≥ 5 % de l'exercice).
    acq = ('<context id="a1"><entity><identifier scheme="x">0</identifier><segment><xbrldi:explicitMember '
           'dimension="us-gaap:BusinessAcquisitionAxis">fic:CibleMember</xbrldi:explicitMember></segment></entity>'
           '<period><startDate>2025-01-01</startDate><endDate>2025-12-31</endDate></period></context>'
           f'<us-gaap:BusinessCombinationConsiderationTransferred1 contextRef="a1" unitRef="usd" decimals="-6">{400 * 10**6}'
           '</us-gaap:BusinessCombinationConsiderationTransferred1>'
           '<us-gaap:BusinessCombinationsRecognizedIdentifiableAssetsAcquiredAndLiabilitiesAssumedRevenueOfAcquiree1 '
           f'contextRef="a1" unitRef="usd" decimals="-6">{120 * 10**6}</us-gaap:'
           'BusinessCombinationsRecognizedIdentifiableAssetsAcquiredAndLiabilitiesAssumedRevenueOfAcquiree1>')
    c, exc = _ventile([rapport_ventile({2025: {"A": 1000, "B": 500}}, en_plus=acq)])
    v = c.ventilation if c else None
    pc = next((x for x in v.perimetres if (x.axe, x.ligne) == ("activites", "chiffre_affaires")), None) if v else None
    b.check(pc is not None and len(pc.acquisitions) == 1 and round(pc.acquisitions[0].part_estimee, 2) == 0.08 and
            pc.acquisitions[0].base == "chiffre_affaires_acquis" and round(pc.acquisitions[0].montant / M) == 400,
            "[R] fictif : une acquisition significative (8 % du chiffre d'affaires) est typée sur la série",
            str(exc or (pc and pc.acquisitions)))
    c, exc = _ventile([rapport_ventile({2025: {"A": 1000, "B": 500}}, en_plus=acq.replace(f"{120 * 10**6}", f"{30 * 10**6}"))])
    pc = next((x for x in c.ventilation.perimetres if (x.axe, x.ligne) == ("activites", "chiffre_affaires")), None) \
        if c and c.ventilation else None
    b.check(pc is not None and pc.acquisitions == (),
            "[R] fictif : sous le seuil du référentiel (2 %), rien n'est signalé", str(exc or (pc and pc.acquisitions)))


if __name__ == "__main__":
    sys.exit(main())
