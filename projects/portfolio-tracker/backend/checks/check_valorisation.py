"""M10, la valeur : ce que valent nos chiffres, et ce que le cours suppose. Hors ligne ; `negatif_valorisation.sh`.

  [V1] le flux : la rémunération en actions reste un coût, l'impôt ne se paie que sur un bénéfice, l'année entamée compte pour ce qui reste
  [V2] une activité qui dure : valeur refaite à la main, croissance qui s'use de moitié, coûts qui rejoignent leur niveau normal
  [V3] après la dixième année : la marge du métier dure, l'excédent s'use ; sans métier connu, on le dit
  [V4] des produits qui ont une fin : montée, plateau, chute ; chances comprises ; rien après
  [V5] une levée ne crée jamais de valeur
  [V6] la fourchette : ni empilée ni élargie deux fois ; une objection non tranchée remplace les cases qu'elle vise
  [V7] ce que le cours suppose redonne le cours ; un débat seul aussi, ou il est dit insuffisant
  [V8] ce qui empêche de valoriser est nommé ; aucune valeur inventée
  [V9] le taux : un par monnaie, daté
  [V10] deux cas réels, contre un calcul indépendant (arbitrage du 2026-12-24)
"""
from __future__ import annotations

import copy
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.modules.comparables import contrat as Q  # noqa: E402
from app.modules.valorisation import contrat as V  # noqa: E402
from app.modules.valorisation import flux as F  # noqa: E402
from app.modules.valorisation import vue as W  # noqa: E402

B = Bilan()


def chk(f, nom):
    try:
        ok, dit = bool(f()), ""
    except Exception as exc:  # noqa: BLE001 — une exception est un rouge, avec son motif
        ok, dit = False, f" — {type(exc).__name__}: {exc}"
    B.check(ok, nom + dit)


def proche(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


POSTES = ("cout_des_ventes", "recherche_developpement", "frais_commerciaux_administratifs", "investissements_corporels", "amortissements", "remuneration_en_actions", "impot", "besoin_en_fonds_de_roulement")
PARTS = dict(zip(POSTES, (.3, .1, .1, .05, .05, .2, .2, 0.)))


def trio(x, d=0.0):
    return [x - d, x, x + d]


def page(ventes=(100.,) * 5, parts=PARTS, longue=(0., 0., 0.), normal=True, dev=(), courir=1.0, le="2026-12-31", caisse=0., actions=10., ecart=0.0, unites=None, **kw):
    dit = lambda t: dict(zip(F.CHAMPS, t))  # noqa: E731
    an = [{"id": f"A{i + 1}", "fin": f"{2027 + i}-12-31", "ventes": trio(v), "couts": {p: [(unites or {}).get(p, "part"), trio(x)] for p, x in parts.items()}, "dilution": [.05, .05, .05], "part_a_courir": courir if i == 0 else 1.0}
          for i, v in enumerate(ventes)]
    return {"monnaie": "USD", "plan": {"annees": an, "tresorerie": caisse, "tresorerie_le": le, "fonds_de_roulement": 0., "actions": actions, "normal": {p: trio(x) for p, x in parts.items()} if normal else {}, "noms": {}},
            "ventes": {"lignes": [{"ligne": ["m", "l"], "nom": "La ligne", "annees": {f"A{i + 1}": dit(trio(v, v * ecart)) for i, v in enumerate(ventes)}}]},
            "tous": [{"genre": "societe", "ligne": ["m", "l"], "nom": "La ligne", "jugement": "croissance_de_long_terme", "valeurs": {"": dit(longue)}}] if longue else [], "developpement": list(dev), **kw}


COURS = {"valeur": 20., "le": "2026-12-31"}
T = V.taux("USD")["taux"]
val = lambda p, c=COURS, comp=None: F.valoriser(F.lire(p, c, comp))  # noqa: E731

# ── [V1] ────────────────────────────────────────────────────────────────────────
# 100 de ventes, 50 de charges, 20 % d'impôt : 40 par an. Les 20 de rémunération en actions sont DANS les charges.
v = val(page())
chk(lambda: all(proche(a["flux"], 40.) for a in v.annees) and len(v.annees) == 10, "[V1] la rémunération en actions n'est jamais rajoutée au flux")
perte = val(page(parts={**PARTS, "cout_des_ventes": .9}))
chk(lambda: perte.annees[0]["impot"] == 0 and proche(perte.annees[0]["flux"], -10.), "[V1] aucun impôt sur une perte")
chk(lambda: proche(val(page(courir=.25)).annees[0]["flux"], 10.) and proche(val(page(courir=.25)).annees[1]["flux"], 40.), "[V1] l'année entamée ne compte que pour ce qui reste")
bfr = val(page(parts={**PARTS, "besoin_en_fonds_de_roulement": .1}, ventes=(100., 200., 200., 200., 200.)))
chk(lambda: proche(bfr.annees[1]["flux"], 70.) and proche(bfr.annees[2]["flux"], 80.), "[V1] le fonds de roulement ne prend que sa hausse")
en_montant = page(parts={**PARTS, "impot": 5., "cout_des_ventes": 1.0}, unites={"impot": "montant"})
for i in (2, 3, 4):
    en_montant["plan"]["annees"][i]["couts"]["cout_des_ventes"][1] = trio(.3)
en_montant["plan"]["normal"]["cout_des_ventes"] = trio(.3)
x = val(en_montant)
# pertes de 20 deux ans (40), puis 50 de bénéfice : 10 imposables au taux légal (2,1), en dessous du montant prévu (5) ; l'année d'après, 50 × 21 %
chk(lambda: proche(x.annees[2]["impot"], 5.) and proche(x.annees[3]["impot"], 10.5) and proche(x.annees[9]["impot"], 10.5), "[V1] un impôt prévu en montant devient le taux légal, pertes du plan déduites")

# ── [V2] ────────────────────────────────────────────────────────────────────────
main = sum(40 / (1 + T) ** (k + .5) for k in range(10)) + 40 / T / (1 + T) ** 9.5
chk(lambda: abs(v.par_action - main / 10) < .03, "[V2] valeur d'une activité stable, refaite à la main")
chk(lambda: proche(val(page(caisse=50.)).par_action - v.par_action, 5.), "[V2] la trésorerie nette s'ajoute, par action d'aujourd'hui")
g = val(page(ventes=(100., 100., 100., 100., 120.), longue=(0., .02, .04)))
chk(lambda: proche(g.annees[5]["ventes"], 120 * 1.11) and proche(g.annees[6]["ventes"], 120 * 1.11 * 1.065), "[V2] la croissance garde la moitié de son écart à celle de long terme")
cible = page()
cible["plan"]["normal"]["cout_des_ventes"] = trio(.4)
c = val(cible)
chk(lambda: proche(c.annees[5]["resultat"], 48.) and proche(c.annees[9]["resultat"], 40.) and proche(c.annees[4]["resultat"], 50.), "[V2] les coûts rejoignent leur niveau normal en cinq ans, pas avant")
chk(lambda: val(page(longue=(0., .06, .06))).croissance_finale == .03, "[V2] aucune société ne croît pour toujours plus vite que 3 %")

# ── [V3] ────────────────────────────────────────────────────────────────────────
base = F.lire(page(), COURS, None)
use = F.valoriser(F.avec(base, marge_du_metier=.2, garde=.95))
fin = (20 * .8 / T + 30 * .8 * .95 / (T + .05)) / (1 + T) ** 9.5
chk(lambda: abs(use.apres - fin) < .1, "[V3] la marge du métier dure, l'excédent s'use, refait à la main")
chk(lambda: use.par_action < v.par_action and proche(F.valoriser(F.avec(base, marge_du_metier=.7, garde=.95)).par_action, v.par_action), "[V3] une marge sous celle du métier n'est pas relevée")
sans_r = F.lire(page(parts={**PARTS, "recherche_developpement": .01, "cout_des_ventes": .39}), COURS, None)
chk(lambda: proche(F.valoriser(F.avec(sans_r, marge_du_metier=.2, garde=.95)).par_action, v.par_action), "[V3] l'usure ne vaut que pour une société de recherche")


def _avec_comparables(metier, avant=(.3, .4, .5), p=None):
    """`lire` avec des comparables imposés : la table change une fois l'an, pas cette garde."""
    garde = Q.metier, Q.usure, Q.avant_recherche
    Q.metier, Q.usure, Q.avant_recherche = (lambda e: metier), (lambda: Q.Usure(.6, 100, 10, (-.1, .1), 50, .3)), (lambda e: avant)
    try:
        return F.lire(p or page(), COURS, {"x": 1})
    finally:
        Q.metier, Q.usure, Q.avant_recherche = garde


chk(lambda: any("la plus généreuse" in x for x in _avec_comparables(None).manques) and proche(_avec_comparables(Q.Metier(.2, 9, 9, False, "", ("", 0, 0.))).garde, .6 ** .1), "[V3] ce que le métier garde se lit par année")

# ── [V4] ────────────────────────────────────────────────────────────────────────
chk(lambda: [F.rampe(a, 2029, 2032, 2035) for a in (2028, 2029, 2030, 2032, 2035, 2036, 2037, 2038)] == [0., .25, .5, 1., 1., .3, .1, 0.], "[V4] montée régulière, plateau, puis la chute après la fin de protection")
D = lambda n, p=.5, s=100., **k: {"ligne": [n, "u"], "nom": n, **{z: dict(zip(F.CHAMPS, t)) for z, t in {"annee_de_lancement": (2028, 2029, 2030), "annee_du_pic": (2030, 2031, 2032), "fin_d_exclusivite": (2038, 2040, 2041),  # noqa: E731
                                                                                                    "probabilite_de_succes": (p - .1, p, p + .1), "ventes_au_pic": (s / 2, s, s * 2), **k}.items()}}
MONTANTS = {**PARTS, "recherche_developpement": 60., "frais_commerciaux_administratifs": 10., "investissements_corporels": 0., "amortissements": 0., "impot": 0.}
U = {p: "montant" for p in ("recherche_developpement", "frais_commerciaux_administratifs", "investissements_corporels", "amortissements", "impot")}
bio = lambda **k: _avec_comparables(None, p=page(parts=MONTANTS, unites=U, normal=False, longue=(0., 0., 0.), caisse=100., **k))  # noqa: E731
m = bio(dev=[D("p")])
w = F.valoriser(m)
par = {a["an"]: a for a in w.annees}
chk(lambda: proche(par[2029]["ventes"], 100 + 50 / 3) and proche(par[2035]["ventes"], 150.) and proche(par[2041]["ventes"], 115.) and par[2043]["ventes"] == 100., "[V4] ventes du produit, chances comprises, jusqu'à la fin de sa protection")
chk(lambda: proche(par[2031]["resultat"], 150 - 30 - 10 - 60 - .6 * 50) and proche(par[2032]["resultat"], 60.), "[V4] un produit réussi laisse la marge du métier avant recherche")
herite = _avec_comparables(None, p=page(parts=MONTANTS, unites=U, normal=False, dev=[{**D("m"), "ligne": ["m", "autre"], "nom": "un autre usage"}]))
chk(lambda: herite.lignes[0].fin == (2038., 2040., 2041.) and {a["an"]: a["ventes"] for a in F.valoriser(herite).annees}[2043] == 0, "[V4] une ligne déjà vendue hérite de la fin de protection du même produit, et rien ne reste après")
chk(lambda: w.croissance_finale == 0. and proche(w.par_action * 10, 100 + sum(a["actuel"] for a in w.annees)), "[V4] aucune valeur finale pour des produits qui ont une fin")
chk(lambda: F.valoriser(m, F.Reglage(recherche_continue=True)).par_action < w.par_action, "[V4] la recherche sans rien trouver de plus se chiffre à part")

# ── [V5] ────────────────────────────────────────────────────────────────────────
pauvre = page(ventes=(10., 10., 400., 400., 400.), parts={**PARTS, "recherche_developpement": 60.}, unites={"recherche_developpement": "montant"}, normal=True, actions=10.)
lm = F.lire(pauvre, {"valeur": 5., "le": "2026-12-31"}, None)
bas_, haut_ = F.valoriser(lm), F.valoriser(F.avec(lm, cours=1e9))
chk(lambda: bas_.besoin > 0 and bas_.par_action < haut_.par_action and proche(haut_.par_action, F.valoriser(F.avec(lm, cours=None)).par_action), "[V5] lever sous la valeur coûte ; lever au-dessus n'est jamais compté comme un gain")

# ── [V6] ────────────────────────────────────────────────────────────────────────
L = [{"cle": ("a", "x"), "nom": "ax", "moins": -30., "plus": 30.}, {"cle": ("b", "x"), "nom": "bx", "moins": -40., "plus": 40.}]
chk(lambda: W.fourchette(100., L, []) == (50., 150.), "[V6] les écarts se combinent en racine de la somme des carrés")
chk(lambda: W.fourchette(40., L, [])[0] == 0., "[V6] une action ne vaut jamais moins que rien")
O = lambda e: [{"dit": "o", "cases": [("a", "x")], "valeur": 100. + e, "ecart": e}]  # noqa: E731
chk(lambda: proche(W.fourchette(100., L, O(-75.))[0], 100 - 85.) and W.fourchette(100., L, O(-75.))[1] == 150. and W.fourchette(100., L, O(-20.)) == (50., 150.), "[V6] une objection remplace les cases qu'elle vise si elle coûte davantage, et ne s'y ajoute pas")
deux = F.lire(page(ecart=.1), COURS, None)
ls = W.leviers(deux, {}, F.valoriser(deux).par_action)
chk(lambda: ls[0]["cle"] == ("m", "ventes") and proche(ls[0]["plus"], F.valoriser(deux).par_action * .1, 1e-3), "[V6] chaque famille est poussée seule, la plus lourde d'abord")
fam = W._familles(bio(dev=[D("p"), {**D("p"), "ligne": ["p", "autre"]}, D("q")]), {})
chk(lambda: len(fam[("p", "chance")][1]) == 2 and len(fam[("q", "chance")][1]) == 1, "[V6] les usages d'un même produit se trompent ensemble, deux produits séparément")

# ── [V7] ────────────────────────────────────────────────────────────────────────
grandit = page(ventes=(100., 150., 200., 250., 300.), ecart=.1, debats={"debats": [{"nom": "La ligne", "genre": "ventes", "ligne": ["m", "l"]}, {"nom": "coûts", "genre": "societe", "ligne": ["#couts", "cout_des_ventes"]}]})
r = V.valoriser(grandit, COURS, None)
gm = F.lire(grandit, COURS, None)
chk(lambda: r["possible"] and r["central"] > 20 and r["suppose"]["nous"] == 300. and r["suppose"]["ventes"] < 300., "[V7] sous notre valeur, le cours paie moins de ventes que nous n'en prévoyons")
z = (r["suppose"]["ventes"] - 100) / 200
chk(lambda: proche(F.valoriser(gm, F.Reglage(part=z)).par_action, 20., 1e-4), "[V7] ces ventes-là redonnent le cours")
chk(lambda: proche(F.valoriser(gm, F.Reglage(facteurs={("m", "l"): r["debats"][0]["il_faudrait"] / 300})).par_action, 20., 1e-4), "[V7] un débat de ventes tranché seul redonne le cours")
chk(lambda: r["debats"][1]["genre"] == "marge" and proche(F.valoriser(gm, F.Reglage(marge=r["debats"][1]["nous"] - r["debats"][1]["il_faudrait"])).par_action, 20., 1e-4), "[V7] un débat de coûts se dit en marge et redonne le cours")
petit = copy.deepcopy(grandit)
petit["ventes"]["lignes"].append({"ligne": ["n", "p"], "nom": "Petite", "annees": {f"A{i}": {"bas": 1., "central": 1., "haut": 1.} for i in range(1, 6)}})
petit["debats"]["debats"] = [{"nom": "Petite", "genre": "ventes", "ligne": ["n", "p"]}]
chk(lambda: V.valoriser(petit, COURS, None)["debats"][0]["il_faudrait"] is None, "[V7] un débat trop léger pour expliquer le cours est dit insuffisant")
chk(lambda: proche(F.valoriser(gm, F.Reglage(taux=r["rendement_au_cours"])).par_action, 20., 1e-4), "[V7] le rendement au cours égalise valeur et cours")
sans = V.valoriser(grandit, None, None)
chk(lambda: sans["possible"] and sans["suppose"] is None and sans["debats"] == [] and sans["marge_de_securite"] is None and any("aucun cours" in x for x in sans["manques"]), "[V7] sans cours, la valeur seule, et ce qui manque")

# ── [V8] ────────────────────────────────────────────────────────────────────────
pourquoi = lambda p: V.valoriser(p, COURS, None).get("pourquoi", "")  # noqa: E731
chk(lambda: "pas encore" in pourquoi({**page(), "plan": None}), "[V8] pas de plan, pas de valeur")
chk(lambda: "monnaie GBP" in pourquoi({**page(), "monnaie": "GBP"}), "[V8] une monnaie sans taux est nommée")
sans_amort = page(parts={k: x for k, x in PARTS.items() if k != "amortissements"})
chk(lambda: "amortissements" in pourquoi(sans_amort), "[V8] un poste jamais prévu est nommé, pas compté nul")
chk(lambda: "niveau normal" in pourquoi(page(normal=False)), "[V8] ni niveau normal, ni produit à venir : aucune valeur")
sans_caisse = page()
sans_caisse["plan"]["tresorerie"] = None
chk(lambda: "trésorerie" in pourquoi(sans_caisse), "[V8] sans trésorerie publiée, aucune valeur")
incomplet = D("r")
del incomplet["ventes_au_pic"]
chk(lambda: any("absentes de la valeur : r" in x for x in bio(dev=[D("p"), incomplet]).manques), "[V8] un produit sans ventes chiffrées est nommé")
inutile = [({"genre": "objection", "dit": "o", "cases": []}, page()), ({"genre": "scenario", "dit": "s"}, page(ventes=(50.,) * 5)), ({"genre": "scenario", "dit": "t"}, None)]
vs = V.valoriser(page(), COURS, None, variantes=inutile)
chk(lambda: vs["objections"] == [] and [x["dit"] for x in vs["scenarios"]] == ["s"] and vs["scenarios"][0]["valeur"] < vs["central"], "[V8] une variante sans effet ou qui ne s'applique plus ne se montre pas")

# ── [V9] ────────────────────────────────────────────────────────────────────────
chk(lambda: V.taux("USD")["taux"] == .095 and V.taux("EUR")["taux"] == .08 and V.taux("GBP") is None and V.taux("EUR")["le"] and V.taux("EUR")["source"], "[V9] emprunt d'État à dix ans plus la prime, au demi-point, daté et sourcé")

# ── [V10] ───────────────────────────────────────────────────────────────────────
reel = lambda t: json.loads((Path(__file__).parent / "fixtures" / f"valorisation_{t}.json").read_text(encoding="utf-8"))  # noqa: E731
nv = _avec_comparables(Q.Metier(.208, 10, 10, False, "", ("", 0, 0.)), p=reel("nvda"))
nv = F.avec(nv, garde=.5926719676745253 ** .1, cours=140.81, le="2026-12-23")
n = F.valoriser(nv)
chk(lambda: abs(n.par_action - 251.5) < .1 and abs(n.annees[4]["flux"] / 1e9 - 517.54) < .1 and abs(n.annees[9]["ventes"] / 1e9 - 1318.9) < .5, "[V10] NVIDIA : la valeur, un flux et des ventes du calcul indépendant")
rv = F.avec(_avec_comparables(None, avant=(.367, .461, .555), p=reel("rvmd")), cours=183.29, le="2026-12-23")
q = F.valoriser(rv)
chk(lambda: abs(q.par_action - 68.5) < .1 and abs(F.valoriser(rv, F.Reglage(recherche_continue=True)).par_action - 22.1) < .5, "[V10] Revolution Medicines : la valeur du calcul indépendant, avec et sans recherche après la cinquième année")
noir = W._issues(nv, reel("nvda"))
chk(lambda: len(noir) == 1 and abs(noir[0]["valeur"] - 73.4) < 1.5, "[V10] une vraie chute des ventes, dépenses figées, se valorise à part")
iss = {x["dit"]: x["valeur"] for x in W._issues(rv, reel("rvmd"))}
chk(lambda: len(iss) == 4 and abs(iss["daraxonrasib échoue dans tous ses usages à venir"] - 20.7) < .3 and abs(iss["tous les produits à venir réussissent"] - 106.5) < 1, "[V10] l'échec de la molécule et le succès de tout")

sys.exit(B.summary())
