"""Garde de la valeur du temps passé (`app/nasdaq/valeur.py`) : hors ligne.

Fixture RÉELLE (`fixtures/nasdaq_valeur/nvda_eps.json`, comptes SEC de Nvidia 2022-2025, deux divisions
d'actions dont une au milieu d'un exercice) : c'est le cas qui a cassé le premier essai — l'ajustement des
divisions APRÈS l'addition des trimestres mélangeait deux bases et allumait « plancher caduc » chez Apple
et Nvidia. Le reste (décomposition, plancher, départ décalé) est de l'arithmétique, éprouvée sur séries construites.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.nasdaq import valeur as V  # noqa: E402

ko: list[str] = []
ok_n = 0


def check(name: str, cond: bool) -> None:
    global ok_n
    if cond:
        ok_n += 1
    else:
        ko.append(name)


def safe(fn, *a):
    """Une mutation peut faire lever le calcul : le check doit quand même atteindre son bilan."""
    try:
        return fn(*a)
    except Exception as ex:  # noqa: BLE001
        ko.append(f"{fn.__name__} lève {type(ex).__name__}")
        return {}


fx = json.loads((Path(__file__).parent / "fixtures/nasdaq_valeur/nvda_eps.json").read_text())
pts, splits = fx["points"], [tuple(s) for s in fx["splits"]]
ttm = V.ttm_points(V.adjust_splits(pts, splits))
by_end = {p["end"]: p for p in ttm}

# ── divisions d'actions : chaque valeur déposée est ajustée par SA date de dépôt ──
fy25 = by_end.get("2025-01-26")
check("exercice 2025 (4 trimestres de part et d'autre de la division du 2024-06-10) = 2,94 $",
      fy25 is not None and abs(fy25["ttm"] - 2.94) < 0.02)
fy24 = by_end.get("2024-01-28")
check("exercice 2024 (déposé avant la division) = 11,93 / 10", fy24 is not None and abs(fy24["ttm"] - 1.193) < 0.01)
check("aucun saut de plus de ×3 d'un trimestre à l'autre",
      all(b["ttm"] <= 3 * a["ttm"] for a, b in zip(ttm, ttm[1:]) if a["ttm"] > 0.3))

# ── 4ᵉ trimestre déduit : exercice − 9 mois ──
# Le repli « exercice annuel » donne aussi 2,94 au 26 janvier : seul un glissement à cheval sur le T4
# (mai 2024 → avril 2025) n'existe QUE si le T4 est déduit.
q1 = by_end.get("2025-04-27")
check("T4 de l'exercice 2025 déduit (2,94 − 2,04)", q1 is not None and abs(q1["ttm"] - (0.67 + 0.78 + 0.90 + 0.76)) < 0.01)

# ── point-in-time : connu au dépôt le plus tardif des quatre trimestres, jamais à la clôture ──
check("disponible au dépôt du 10-K (2025-02-26), pas à la clôture", fy25 is not None and fy25["avail"] == "2025-02-26")
st = V.state_by_month(ttm, ["2025-01", "2025-02"])
check("janvier 2025 ne voit pas encore l'exercice clos le 26", st[0] is not None and abs(st[0] - 2.54) < 0.02)
check("février 2025 le voit", st[1] is not None and abs(st[1] - 2.948) < 0.02)

# ── décomposition : cours = inflation × bénéfices réels × multiple ; total = cours × dividendes ──
n = 72
m = [f"{2010 + i // 12}-{i % 12 + 1:02d}" for i in range(n)]
cpi = [100 * 1.002 ** i for i in range(n)]
e = [1.0 * 1.01 ** i for i in range(n)]
p = [20 * 1.015 ** i for i in range(n)]
tr = [p[i] * 1.001 ** i for i in range(n)]
sp = [1000 * 1.008 ** i for i in range(n)]
d = {"ticker": "X", "m": m, "p": p, "tr": tr, "e": e, "cpi": cpi, "sp": sp}
dec = safe(V.decompose, d, "3y")
f = dec.get("factor", {})
check("décomposition calculable", dec.get("ok") is True)
check("cours₁/cours₀ = inflation × bénéfices réels × multiple",
      dec.get("ok") and abs(f["infl"] * f["real"] * f["mult"] - f["price"]) < 1e-9)
check("rendement total = cours × dividendes", dec.get("ok") and abs(f["price"] * f["div"] - f["total"]) < 1e-9)
check("multiple : PER d'arrivée / PER de départ",
      dec.get("ok") and abs(f["mult"] - (p[-1] / e[-1]) / (p[n - 1 - 36] / e[n - 1 - 36])) < 1e-9)
cu = safe(V.cumulative, d, "3y") or {"infl": [0], "real": [0], "mult": [0]}
check("aire empilée : la somme des couches (logs) retombe sur le cours",
      abs(cu["infl"][-1] + cu["real"][-1] + cu["mult"][-1] - math.log(f.get("price", 1))) < 1e-9)
check("aire empilée : départ à zéro", cu["infl"][0] == 0 and cu["real"][0] == 0 and cu["mult"][0] == 0)

# ── départ décalé quand l'entreprise est en perte au départ ──
e2 = [-1.0] * 30 + e[30:]
d2 = {**d, "e": e2}
dec2 = safe(V.decompose, d2, "5y")
check("perte au départ : départ décalé au premier bénéfice", dec2.get("shifted") is True and dec2.get("start") == m[30])
d3 = {**d, "e": e[:-1] + [-0.5]}
dec3 = safe(V.decompose, d3, "3y")
check("perte aujourd'hui : pas de décomposition, et on dit pourquoi",
      dec3.get("ok") is False and "perte" in dec3.get("reason", ""))

# ── plancher : moyenne 3 ans × multiple des pires jours (ou fixe), bande = sensibilité de la marge 0,7 à 0,9 ──
fl = V.floor_series(e, p, cpi)
own = V.own_floor(e, p, cpi)
a3 = (e[-1] + e[-13] + e[-25]) / 3
k_own = own["mult"][-1] or 0
check("plancher central = moyenne des états à t, t-12, t-24 × multiple des pires jours",
      k_own > 0 and fl["mid"][-1] is not None and abs(fl["mid"][-1] - k_own * a3) < 1e-9)
check("ratio = cours / plancher central", fl["ratio"][-1] is not None and abs(fl["ratio"][-1] - p[-1] / (k_own * a3)) < 1e-9)
check("bande = la même règle avec une marge de 0,7 et de 0,9 au lieu de 0,8",
      fl["lo"][-1] is not None and abs(fl["lo"][-1] - k_own * a3 * 0.7 / 0.8) < 1e-9
      and abs(fl["hi"][-1] - k_own * a3 * 0.9 / 0.8) < 1e-9)
check("sans multiple des pires jours : la raison est portée par la série", "moins de 3 ans" in (fl["why"][30] or ""))
check("état qui progresse : plancher valide", fl["degraded"][-1] is False)
# ── plancher propre au titre : 5ᵉ centile de ses multiples des 120 mois PRÉCÉDENTS × 0,8 (arbitré le 2026-11-23) ──
import numpy as np  # noqa: E402

N = 200
flat = [1.0] * N
eg = [1.0 * 1.01 ** i for i in range(N)]
a3g = [None] * 24 + [(eg[i] + eg[i - 12] + eg[i - 24]) / 3 for i in range(24, N)]
pg = [15 + 5 * math.sin(i / 7) if a3g[i] is None else a3g[i] * (15 + 5 * math.sin(i / 7)) for i in range(N)]
ow = safe(V.own_floor, eg, pg, flat) or {"floor": [None] * N, "ratio": [None] * N, "why": [""] * N, "mult": [None] * N}
i = 190
want = float(np.percentile([pg[j] / a3g[j] for j in range(i - 120, i)], 5)) * 0.8
check("multiple du titre = 5ᵉ centile de ses multiples des 120 mois précédents × 0,8",
      ow["mult"][i] is not None and abs(ow["mult"][i] - want) < 1e-9)
check("plancher = multiple du titre × moyenne 3 ans", ow["floor"][i] is not None and abs(ow["floor"][i] - want * a3g[i]) < 1e-9)
check("rapport au plancher = cours / plancher", ow["ratio"][i] is not None and abs(ow["ratio"][i] - pg[i] / (want * a3g[i])) < 1e-9)
pf = pg[:i + 1] + [pg[j] * 0.1 for j in range(i + 1, N)]
ow2 = safe(V.own_floor, eg, pf, flat) or {"floor": [None] * N}
check("rien de l'avenir : changer les cours APRÈS t ne bouge pas le plancher de t", ow2["floor"][i] == ow["floor"][i])
pc = pg[:i] + [pg[i] * 0.1] + pg[i + 1:]
ow3 = safe(V.own_floor, eg, pc, flat) or {"floor": [None] * N}
check("le cours du jour n'entre pas dans son propre plancher", ow3["floor"][i] == ow["floor"][i])
check("titre récent (moins de 3 ans de bénéfices) : pas de plancher, raison « titre trop récent »",
      ow["floor"][40] is None and "titre trop récent" in (ow["why"][40] or ""))
eg2 = [1.0 * 1.01 ** j for j in range(N)]
ed = [eg2[j] * (0.3 if j >= 30 else 1) for j in range(N)]
od = safe(V.own_floor, ed, pg, flat) or {"floor": [0] * N, "why": [""] * N}
check("bénéfices en recul sur la plupart des 10 ans (historique long) : pas de plancher, raison « bénéfices en recul »",
      od["floor"][150] is None and "bénéfices en recul" in (od["why"][150] or "") and "trop récent" not in (od["why"][150] or ""))
check("avec 36 multiples précédents : plancher", ow["floor"][24 + 36] is not None)
check("avec 35 multiples précédents : pas de plancher", ow["floor"][24 + 35] is None)
eb = eg[:100] + [eg[100] * 0.3] * 30 + eg[130:]
pb = [pg[j] * (0.02 if 100 <= j < 140 else 1) for j in range(N)]
ow4 = safe(V.own_floor, eb, pb, flat) or {"floor": [None] * N}
ow5 = safe(V.own_floor, eb, pg, flat) or {"floor": [None] * N}
check("mois à état dégradé exclus des multiples : un cours délirant sur un état dégradé ne bouge pas le plancher",
      ow4["floor"][170] is not None and abs(ow4["floor"][170] - ow5["floor"][170]) < 1e-9)
el = [-1.0] * N
check("bénéfice moyen négatif : pas de plancher, raison dite",
      (safe(V.own_floor, el, pg, flat) or {"floor": [0], "why": [""]})["floor"][-1] is None)

eh = eg[:150] + [eg[149] * 0.5] * 50
fl4 = safe(V.floor_series, eh, pg, flat) or {"degraded": [False], "ghost": [None], "mid": [None]}
check("bénéfices divisés par deux : plancher caduc", fl4["degraded"][-1] is True)
check("fantôme = meilleur état réel indexé × le même multiple (au-dessus du plancher quand l'état se dégrade)",
      fl4["ghost"][-1] is not None and fl4["mid"][-1] is not None and fl4["ghost"][-1] > fl4["mid"][-1])
check("avant 24 mois d'historique : pas de plancher", ow["floor"][10] is None and "inconnu" in (ow["why"][10] or ""))

# ── position dans le cycle : bénéfice 12 mois ÷ moyenne des 10 derniers exercices en monnaie d'aujourd'hui ──
cy = safe(V.cycle_position, [2.0] * 120, [100.0] * 120) or {"x": None}
check("bénéfices constants et prix stables : position = 1", cy["x"] is not None and abs(cy["x"] - 1) < 1e-9)
infl = [100 * 1.003 ** j for j in range(120)]
ei = [infl[j] / 100 for j in range(120)]
cy2 = safe(V.cycle_position, ei, infl) or {"x": None}
check("bénéfice qui ne suit que l'inflation : position = 1 (chaque exercice remis en monnaie d'aujourd'hui)",
      cy2["x"] is not None and abs(cy2["x"] - 1) < 1e-9)
ec = [1.0] * 108 + [3.0] * 12
cy3 = safe(V.cycle_position, ec, [100.0] * 120) or {"x": None}
check("bénéfice 12 mois triplé sur le dernier mois seulement : x = 3 / moyenne des 10 exercices",
      cy3["x"] is not None and abs(cy3["x"] - 3.0 / ((3.0 + 9 * 1.0) / 10)) < 1e-9)
cy4 = safe(V.cycle_position, [2.0] * 100, [100.0] * 100) or {"x": 1, "why": ""}
check("moins de 10 ans de bénéfices : non affiché, raison dite", cy4["x"] is None and "10 ans" in cy4["why"])
cy5 = safe(V.cycle_position, [-1.0] * 119 + [1.0], [100.0] * 120) or {"x": 1, "why": ""}
check("moyenne de cycle négative : « pas de moyenne de cycle (pertes) »", cy5["x"] is None and "pertes" in cy5["why"])

# zones du cycle (seuils remesurés le 2026-12-12) : creux < 0,6, pic > 3, bornes exclues ; branche cyclique a priori
def zone_a(x_cible: float, industry=None):
    """Neuf exercices à 1, le dernier à b : x = b / ((9 + b) / 10). On résout b pour viser x."""
    b = 9 * x_cible / (10 - x_cible)
    return safe(V.cycle_position, [1.0] * 108 + [b] * 12, [100.0] * 120, industry) or {"zone": "?", "x": None}
check("x = 0,59 : creux", zone_a(0.59)["zone"] == "creux")
check("x = 0,61 : normal (le creux s'arrête à 0,6)", zone_a(0.61)["zone"] == "normal")
check("x = 2,99 : normal (1,5 n'est plus un seuil)", zone_a(2.99)["zone"] == "normal")
check("x = 3,01 : pic", zone_a(3.01)["zone"] == "pic")
check("pic dans une branche cyclique (Semiconductors) : cyclical vrai, branche rendue",
      zone_a(3.5, "Semiconductors").get("cyclical") is True and zone_a(3.5, "Semiconductors").get("industry") == "Semiconductors")
check("pic hors branche cyclique (Software - Application) : cyclical faux", zone_a(3.5, "Software - Application").get("cyclical") is False)
check("branche inconnue : cyclical None (on ne tranche pas)", zone_a(3.5).get("cyclical") is None)
check("moins de 10 ans : zone None, branche quand même rendue",
      (safe(V.cycle_position, [2.0] * 100, [100.0] * 100, "Steel") or {}).get("zone", 1) is None
      and (safe(V.cycle_position, [2.0] * 100, [100.0] * 100, "Steel") or {}).get("cyclical") is True)
th = safe(V.thresholds) or {}
check("seuils exposés au schéma = constantes du calcul (0,6 / 3 / 0,9 / 2,5 / 5ᵉ centile × 0,8)",
      th.get("cycle_low") == 0.6 and th.get("cycle_high") == 3.0 and th.get("degraded_below") == 0.9
      and th.get("growth_alert") == 2.5 and th.get("own_pct") == 5 and th.get("own_margin") == 0.8
      and "Semiconductors" in th.get("cyclical_industries", []))
_pl = {"m": [f"{2000 + j // 12}-{j % 12 + 1:02d}" for j in range(40)], "p": [10.0] * 40, "tr": [10.0] * 40, "e": [1.0] * 40, "industry": "Steel"}
_mc = {"m": _pl["m"], "cpi": [100.0] * 40, "sp": [1.0] * 40}
check("la branche de la série arrive jusqu'au calcul du cycle (assemble → summary)",
      ((safe(V.assemble, "X", _pl, _mc) or {}).get("industry") == "Steel")
      and (((safe(V.summary, safe(V.assemble, "X", _pl, _mc), None) or {}).get("cycle") or {}).get("cyclical") is True))

# ── PER à terme ──
s = safe(V.summary, d, {"fwd_eps": 2.0, "fwd_lo": 1.0, "fwd_hi": 4.0, "n_analysts": 10}) or {"forward": {"pe": 0, "pe_lo": 0, "pe_hi": 0, "ratio": 0}}
check("PER à terme = cours / bénéfice attendu", abs(s["forward"]["pe"] - p[-1] / 2.0) < 1e-9)
check("fourchette : l'analyste le plus optimiste donne le PER le plus bas",
      abs(s["forward"]["pe_lo"] - p[-1] / 4.0) < 1e-9 and abs(s["forward"]["pe_hi"] - p[-1] / 1.0) < 1e-9)
check("rapport au plancher = PER à terme / multiple des pires jours",
      s["forward"].get("ratio") is not None and abs(s["forward"]["ratio"] - p[-1] / 2.0 / k_own) < 1e-9)
check("le résumé dit quel multiple il applique (propre au titre)", s.get("mult") == k_own and "mult_kind" not in s)

# ── croissance supposée par le prix face à celle livrée (`growth_gap`, mesure 2026-12-12) ──
# Série construite : bénéfice +0,2 % par mois, inflation nulle, multiple passé constant `c` ; valeurs attendues posées ICI à la main.
NG = 150
eg3 = [1.002 ** j for j in range(NG)]
a3h = [None] * 24 + [(eg3[j] + eg3[j - 12] + eg3[j - 24]) / 3 for j in range(24, NG)]
flat3 = [100.0] * NG


def prix_croissance(c: float, pe_n: float, n_mois: int = NG, e_last: float | None = None):
    """(e, p, cpi) : multiple passé `c` partout, multiple `pe_n` au dernier mois."""
    ee = eg3[:n_mois] if e_last is None else eg3[:n_mois - 1] + [e_last]
    aa = [None] * 24 + [(ee[j] + ee[j - 12] + ee[j - 24]) / 3 for j in range(24, n_mois)]
    pp = [20.0] * 24 + [aa[j] * c for j in range(24, n_mois - 1)] + [aa[-1] * pe_n]
    return ee, pp, flat3[:n_mois]


g_liv = 1.002 ** 12 - 1                      # croissance réelle annuelle livrée, connue par construction
k_gap = (1.05 / (1 + g_liv)) ** 10           # ratio = (pe / M) × k_gap quand le multiple passé est constant

g0 = safe(V.growth_gap, *prix_croissance(20, 20)) or {"ok": False}
check("croissance : calculable sur 12 ans d'historique", g0.get("ok") is True)
check("croissance livrée = (1,002^12 − 1) par an, depuis le premier mois exploitable (24)",
      g0.get("ok") and abs(g0["delivered"] - g_liv) < 1e-9 and abs(g0["years"] - 125 / 12) < 1e-9)
check("croissance supposée = 5 % quand le cours est au multiple de revente (20 ÷ 20)",
      g0.get("ok") and abs(g0["implied"] - 0.05) < 1e-9 and abs(g0["exit_mult"] - 20) < 1e-9)
check("rapport cours / juste valeur = (pe ÷ M) × (1,05 ÷ (1 + livrée))^10",
      g0.get("ok") and abs(g0["ratio"] - k_gap) < 1e-9)
check("croissance : sous 2,5 pas d'alerte (rapport ≈ 1,28)", g0.get("ok") and g0["alert"] is False)
g30 = safe(V.growth_gap, *prix_croissance(40, 40)) or {"ok": False}
want30 = ((40 / 30) * 1.05 ** 10) ** 0.1 - 1
check("multiple de revente borné à 30 (multiple passé 40)",
      g30.get("ok") and abs(g30["exit_mult"] - 30) < 1e-9 and abs(g30["implied"] - want30) < 1e-9)
g12 = safe(V.growth_gap, *prix_croissance(8, 8)) or {"ok": False}
want12 = ((8 / 12) * 1.05 ** 10) ** 0.1 - 1
check("multiple de revente borné à 12 (multiple passé 8)",
      g12.get("ok") and abs(g12["exit_mult"] - 12) < 1e-9 and abs(g12["implied"] - want12) < 1e-9)
pe_seuil = 20 * 2.5 / k_gap                  # pe où le rapport vaut exactement 2,5
ga = safe(V.growth_gap, *prix_croissance(20, pe_seuil * 1.02)) or {"ok": False}
gb = safe(V.growth_gap, *prix_croissance(20, pe_seuil * 0.98)) or {"ok": False}
check("alerte vraie juste au-dessus de 2,5", ga.get("ok") and ga["ratio"] > 2.5 and ga["alert"] is True)
check("alerte fausse juste au-dessous de 2,5", gb.get("ok") and gb["ratio"] < 2.5 and gb["alert"] is False)
check("historique de 60 mois depuis le premier mois exploitable : calculable",
      (safe(V.growth_gap, *prix_croissance(20, 20, 85)) or {}).get("ok") is True)
gs = safe(V.growth_gap, *prix_croissance(20, 20, 84)) or {"ok": True}
check("historique de 59 mois : refusé, raison « moins de 5 ans »", gs["ok"] is False and "moins de 5 ans" in gs.get("reason", ""))
gd = safe(V.growth_gap, *prix_croissance(20, 20, e_last=0.1)) or {"ok": True}
check("bénéfices en recul au dernier mois : refusé, raison dite", gd["ok"] is False and "en recul" in gd.get("reason", ""))
gn = safe(V.growth_gap, *prix_croissance(20, 20, e_last=-9.0)) or {"ok": True}
check("bénéfices négatifs : refusé, raison dite", gn["ok"] is False and "négatifs" in gn.get("reason", ""))
# fixture réelle Nvidia (2021-2025) : moins de 5 ans de bénéfices connus, donc refus
mn = [f"{2021 + j // 12}-{j % 12 + 1:02d}" for j in range(60)]
sn = V.state_by_month(ttm, mn)
gnv = safe(V.growth_gap, sn, [100.0] * 60, [100.0] * 60) or {"ok": True}
check("Nvidia (fixture réelle 2021-2025) : historique trop court, refusé, raison dite",
      gnv["ok"] is False and "moins de 5 ans" in gnv.get("reason", ""))
# le résumé porte growth, calculé sur les mêmes séries, avec le mois de départ
mg = [f"{2010 + j // 12}-{j % 12 + 1:02d}" for j in range(NG)]
eg_, pg_, cg_ = prix_croissance(20, 20)
sg = safe(V.summary, {"ticker": "X", "m": mg, "p": pg_, "tr": pg_, "e": eg_, "cpi": cg_, "sp": [1000.0] * NG}, None) or {}
check("le résumé porte growth, identique à growth_gap, avec le mois de départ (2012-01)",
      isinstance(sg.get("growth"), dict) and sg["growth"].get("ok") is True and abs(sg["growth"]["ratio"] - k_gap) < 1e-9
      and sg["growth"].get("since") == mg[24])
check("le résumé porte growth même si refusé", isinstance((s or {}).get("growth"), dict) and s["growth"].get("ok") is False)

# ── scénario de repli (`bust_floor`, arbitré le 2026-12-12) : plancher appris des retournements passés ──
def serie_repli(segs, cpis=None):
    """segs = [(mois, bénéfice, cours)] ; cpi constant sauf `cpis` (même longueur)."""
    e, p = [], []
    for k, ev, pv in segs:
        e += [ev] * k
        p += [pv] * k
    return e, p, cpis or [100.0] * len(e)

SEMI = "Semiconductors"
# pic à 2 (cours 40), chute à 1 (−50 %, cours 30, plus bas 16 au creux), retour à 2 puis 3 aujourd'hui (cours 90)
eR, pR, cR = serie_repli([(12, 2.0, 40.0), (6, 1.0, 30.0), (12, 2.0, 50.0), (12, 3.0, 90.0)])
pR[15] = 16.0
b1 = safe(V.bust_floor, eR, pR, cR, None, SEMI) or {"ok": False}
check("repli : un retournement de −50 % détecté, multiple = plus bas du cours ÷ bénéfice du pic (16 ÷ 2 = 8)",
      b1.get("ok") and len(b1["episodes"]) == 1 and abs(b1["drop"] - 0.5) < 1e-9 and abs(b1["mult"] - 8) < 1e-9)
check("repli : plancher = bénéfice actuel × multiple (3 × 8 = 24), rapport = cours ÷ plancher, socle = 3 × 0,5",
      b1.get("ok") and abs(b1["floor"] - 24) < 1e-9 and abs(b1["ratio"] - 90 / 24) < 1e-9 and abs(b1["socle"] - 1.5) < 1e-9)
check("repli : hors branche cyclique, pas de scénario, raison dite",
      (safe(V.bust_floor, eR, pR, cR, None, "Software—Application") or {}).get("why") == "hors branche cyclique")
bu = safe(V.bust_floor, eR, pR, cR, None, None) or {}
check("repli : branche inconnue, pas de scénario, raison dite", bu.get("ok") is False and "inconnue" in (bu.get("why") or ""))
# chute non terminée (bénéfice pas revenu au pic) : ne compte pas
eO, pO, cO = serie_repli([(12, 2.0, 40.0), (12, 1.0, 20.0), (12, 1.5, 30.0)])
bo = safe(V.bust_floor, eO, pO, cO, None, SEMI) or {}
check("repli : chute non terminée (bénéfice pas revenu au pic) : aucun retournement, raison dite",
      bo.get("ok") is False and "aucun retournement" in (bo.get("why") or ""))
# seuil de 15 % : −14 % ne compte pas, −16 % compte
for dr, want in ((0.14, False), (0.16, True)):
    eS, pS, cS = serie_repli([(12, 2.0, 40.0), (6, 2.0 * (1 - dr), 35.0), (24, 2.0, 40.0)])
    check(f"repli : recul de {int(dr * 100)} % {'compté' if want else 'ignoré'} (seuil 15 %)",
          (safe(V.bust_floor, eS, pS, cS, None, SEMI) or {}).get("ok") is want)
# le plus bas du cours se cherche jusqu'au creux + 6 mois, pas au-delà
eL, pL, cL = serie_repli([(12, 2.0, 40.0), (6, 1.0, 30.0), (24, 2.0, 50.0)])
creux = 12  # premier mois au plus bas
pL[creux + 6] = 10.0
check("repli : plus bas du cours au creux + 6 mois : retenu (10 ÷ 2 = 5)",
      abs((safe(V.bust_floor, eL, pL, cL, None, SEMI) or {}).get("mult", 0) - 5) < 1e-9)
pL[creux + 6], pL[creux + 7] = 50.0, 10.0
check("repli : plus bas du cours au creux + 7 mois : ignoré (30 ÷ 2 = 15)",
      abs((safe(V.bust_floor, eL, pL, cL, None, SEMI) or {}).get("mult", 0) - 15) < 1e-9)
# un creux trop récent (moins de 6 mois connus après) ne compte pas encore
eT, pT, cT = serie_repli([(12, 2.0, 40.0), (1, 1.0, 30.0), (4, 2.0, 50.0)])
check("repli : creux suivi de moins de 6 mois : pas encore compté",
      (safe(V.bust_floor, eT, pT, cT, None, SEMI) or {}).get("ok") is False)
# inflation retirée : bénéfice nominal stable mais inflation +25 % = recul réel de 20 %, compté
eI, pI, _ = serie_repli([(12, 1.0, 20.0), (12, 1.0, 15.0), (24, 1.3, 26.0)])
cI = [100.0] * 12 + [125.0] * 36
check("repli : recul RÉEL compté (bénéfice nominal stable, inflation +25 %)",
      (safe(V.bust_floor, eI, pI, cI, None, SEMI) or {}).get("ok") is True)
check("repli : le même recul sans inflation n'existe pas",
      (safe(V.bust_floor, eI, pI, [100.0] * 48, None, SEMI) or {}).get("ok") is False)
# plusieurs retournements : médiane des multiples, fourchette = plus bas et plus haut
eM, pM, cM = serie_repli([(12, 2.0, 40.0), (6, 1.0, 20.0), (12, 2.0, 40.0), (6, 1.0, 30.0), (12, 2.0, 40.0),
                          (6, 1.0, 50.0), (12, 2.0, 60.0)])
bm = safe(V.bust_floor, eM, pM, cM, None, SEMI) or {}
check("repli : trois retournements, multiple médian 15, fourchette 10 à 20 (le cours du mois du pic entre dans la fenêtre)",
      bm.get("ok") and len(bm["episodes"]) == 3 and abs(bm["mult"] - 15) < 1e-9
      and abs(bm["mult_lo"] - 10) < 1e-9 and abs(bm["mult_hi"] - 20) < 1e-9)
eN = list(eR)
eN[-1] = -0.5
check("repli : bénéfice actuel négatif : pas de scénario, raison dite",
      "négatif" in ((safe(V.bust_floor, eN, pR, cR, None, SEMI) or {}).get("why") or ""))
mR = [f"{2020 + j // 12}-{j % 12 + 1:02d}" for j in range(len(eR))]
sR = safe(V.summary, {"ticker": "X", "m": mR, "p": pR, "tr": pR, "e": eR, "cpi": cR, "sp": [1000.0] * len(eR),
                      "industry": SEMI}, None) or {}
check("le résumé porte bust, identique à bust_floor, épisodes datés par leurs mois",
      (sR.get("bust") or {}).get("ok") is True and abs(sR["bust"]["floor"] - 24) < 1e-9
      and sR["bust"]["episodes"][0]["peak"] == mR[11] and sR["bust"]["episodes"][0]["trough"] == mR[12])
check("seuils du repli exposés au schéma = constantes du calcul (15 %, 6 mois)",
      V.thresholds().get("bust_min_drop") == 0.15 and V.thresholds().get("bust_lag") == 6)

# ── droite des creux (`lows_trend`, demande du 2026-12-13) : éclairage de l'élan, jamais un plancher ──
def serie_creux(n=150, g=0.01, haut=1.3, creux_tous=12, e_g=None, e_from=0):
    """Cours = base × 1,3 sauf un mois sur 12 (creux posé exactement sur la base 100 × 1,01^i) ; bénéfice 1 × (1+e_g)^i."""
    base = [100 * (1 + g) ** i for i in range(n)]
    p = [b if i % creux_tous == 6 else b * haut for i, b in enumerate(base)]
    e = [((1 + e_g) ** i if i >= e_from else None) for i in range(n)] if e_g is not None else [None] * n
    return p, e, base, [f"{2010 + i // 12}-{i % 12 + 1:02d}" for i in range(n)]
pL, eL, bL, mL = serie_creux(e_g=0.01)
lw = safe(V.lows_trend, pL, mL, eL) or {}
check("creux : pente = 1,01^12 − 1, droite d'aujourd'hui = la base, cours à 1,3× la droite",
      lw.get("ok") is True and abs(lw["slope"] - (1.01 ** 12 - 1)) < 1e-9 and abs(lw["line"] / bL[-1] - 1) < 1e-9
      and abs(lw["ratio"] - 1.3) < 1e-9)
check("creux : fenêtre = les 120 derniers mois (départ 2012-07 sur 150 mois)", lw.get("since") == mL[30])
check("creux : 10 creux dans la fenêtre, tous sur la droite", lw.get("lows") == 10 and lw.get("touched") == 10)
check("creux : bénéfice au même rythme que les creux : pace = 1, « au même pas »",
      lw.get("pace") is not None and abs(lw["pace"] - 1) < 1e-9 and lw.get("pace_zone") == "au même pas"
      and lw.get("eps_since") == mL[30])
check("creux : 59 mois de cours : pas de droite, raison dite",
      (safe(V.lows_trend, pL[:59], mL[:59], None) or {}).get("why") == "moins de 5 ans de cours")
check("creux : 60 mois de cours : une droite", (safe(V.lows_trend, pL[:60], mL[:60], None) or {}).get("ok") is True)
pT = list(pL); pT[69] = None
check("creux : un trou dans les cours coupe la fenêtre (départ au mois suivant le trou)",
      (safe(V.lows_trend, pT, mL, None) or {}).get("since") == mL[70])
pR = list(pL); pR[-2] = pR[-2] / 1.3 * 0.5
lr = safe(V.lows_trend, pR, mL, None) or {}
check("creux : un plus bas de l'avant-dernier mois n'est pas un creux (il lui faut 3 mois de recul)",
      lr.get("lows") == 10 and abs(lr.get("slope", 0) - (1.01 ** 12 - 1)) < 1e-9)
pP = list(pL); pP[60] = bL[60] * 1.07
pQ = list(pL); pQ[60] = bL[60] * 1.09
check("creux : un creux à +7 % de la droite la touche, à +9 % non",
      (safe(V.lows_trend, pP, mL, None) or {}).get("touched") == 11 and (safe(V.lows_trend, pQ, mL, None) or {}).get("touched") == 10)
pD = [v * 0.97 ** i for i, v in enumerate(pL)]
check("creux : cours en baisse : pas de droite, raison dite",
      "tendance haussière" in ((safe(V.lows_trend, pD, mL, None) or {}).get("why") or ""))
lf = safe(V.lows_trend, pL, mL, serie_creux(e_g=0.001)[1]) or {}
check("creux : bénéfice plus lent (0,1 %/mois) : le cours monte « plus vite »",
      lf.get("pace_zone") == "plus vite" and abs(lf["pace"] - (1.01 / 1.001) ** 12) < 1e-9)
ls = safe(V.lows_trend, pL, mL, serie_creux(e_g=0.02)[1]) or {}
check("creux : bénéfice plus rapide (2 %/mois) : le cours monte « moins vite »", ls.get("pace_zone") == "moins vite")
e_at = lambda r: [(1.01 ** 12 / r) ** (i / 12) for i in range(150)]  # noqa: E731
check("creux : pace juste au-dessus de 1,10 → « plus vite », juste au-dessous → « au même pas »",
      (safe(V.lows_trend, pL, mL, e_at(1.101)) or {}).get("pace_zone") == "plus vite"
      and (safe(V.lows_trend, pL, mL, e_at(1.099)) or {}).get("pace_zone") == "au même pas")
check("creux : pace juste au-dessous de 0,97 → « moins vite », juste au-dessus → « au même pas »",
      (safe(V.lows_trend, pL, mL, e_at(0.969)) or {}).get("pace_zone") == "moins vite"
      and (safe(V.lows_trend, pL, mL, e_at(0.971)) or {}).get("pace_zone") == "au même pas")
lj = safe(V.lows_trend, pL, mL, serie_creux(e_g=0.01, e_from=40)[1]) or {}
check("creux : bénéfices connus seulement en cours de fenêtre : départ au premier mois à moyenne 3 ans (2015-05)",
      lj.get("eps_since") == mL[64] and abs(lj.get("pace", 0) - 1) < 1e-9)
lk = safe(V.lows_trend, pL, mL, serie_creux(e_g=0.01, e_from=70)[1]) or {}
check("creux : moins de 5 ans de bénéfices dans la fenêtre : pas de comparaison, raison dite",
      lk.get("pace") is None and lk.get("eps_why") == "moins de 5 ans de bénéfices dans la fenêtre")
eNg = [-1.0] * 150
check("creux : bénéfices négatifs : pas de comparaison, raison dite",
      "négatifs" in ((safe(V.lows_trend, pL, mL, eNg) or {}).get("eps_why") or ""))
sL = safe(V.summary, {"ticker": "X", "m": mL, "p": pL, "tr": pL, "e": eL, "cpi": [100.0] * 150, "sp": [1000.0] * 150}, None) or {}
check("le résumé porte lows, identique à lows_trend", (sL.get("lows") or {}).get("since") == mL[30]
      and abs(sL["lows"]["slope"] - lw.get("slope", 0)) < 1e-12)
check("seuils de la droite des creux exposés = constantes du calcul (± 8 %, 1,10 / 0,97)",
      V.thresholds().get("lows_tol") == 0.08 and V.thresholds().get("lows_fast") == 1.10 and V.thresholds().get("lows_slow") == 0.97)

# ── recul récent (phase 3, 2026-12-19) : bénéfice 12 mois réel < 0,9 × son plus haut des 12 derniers mois ──
mR = [f"2020-{k:02d}" if k <= 12 else f"2021-{k - 12:02d}" for k in range(1, 25)] + [f"2022-{k:02d}" for k in range(1, 13)]
def rd(e, cpi=None):
    return safe(V.recent_drop, e, cpi or [100.0] * len(e), mR[:len(e)]) or {"on": None, "drop": None, "since": None, "why": ""}
r1 = rd([1.0] * 20 + [0.89] * 4)
check("recul : 0,89 × le plus haut des 12 mois → en recul, −11 %, épisode depuis le 1er mois bas",
      r1["on"] is True and abs((r1["drop"] or 0) + 0.11) < 1e-9 and r1["since"] == mR[20] and r1.get("peak") == mR[12])
r2 = rd([1.0] * 20 + [0.9] * 4)
check("recul : exactement 0,9 × le plus haut → pas en recul (borne exclue)", r2["on"] is False and r2["since"] is None)
r3 = rd([1.0] * 24, [100.0 * 1.01 ** k for k in range(24)])
check("recul : bénéfice nominal plat, inflation 1 %/mois → recul réel (−10,4 %)",
      r3["on"] is True and abs((r3["drop"] or 0) - (1 / 1.01 ** 11 - 1)) < 1e-9)
r4 = rd([1.0] * 20 + [0.8] * 2 + [1.0] * 2 + [0.8] * 3)
check("recul : l'épisode en cours commence après le dernier mois sain", r4["on"] is True and r4["since"] == mR[24])
r5 = rd([1.0] * 11)
check("recul : moins de 12 mois → refusé, et dit", r5["on"] is False and "moins d'un an" in (r5["why"] or ""))
r6 = rd([1.0] * 5 + [None] + [1.0] * 10 + [0.5])
check("recul : un mois inconnu dans la fenêtre → refusé", r6["on"] is False and "moins d'un an" in (r6["why"] or ""))
r7 = rd([1.0] * 20 + [-0.5] * 2)
check("recul : passé en perte → en recul, loss, pas de pourcentage", r7["on"] is True and r7.get("loss") is True and r7["drop"] is None)
r8 = rd([-1.0] * 20)
check("recul : perte toute l'année → pas de recul, et dit", r8["on"] is False and "négatif" in (r8["why"] or ""))
sR = safe(V.summary, {"ticker": "X", "m": mR, "p": [10.0] * 36, "tr": [10.0] * 36, "e": [1.0] * 30 + [0.8] * 6,
                      "cpi": [100.0] * 36, "sp": [1000.0] * 36}, None) or {}
check("le résumé porte recent, identique à recent_drop", (sR.get("recent") or {}).get("since") == mR[30]
      and (sR.get("recent") or {}).get("on") is True)
check("seuils du recul récent exposés = constantes du calcul (0,9 sur 12 mois)",
      V.thresholds().get("recent_below") == 0.9 and V.thresholds().get("recent_months") == 12)

# ── alertes (phase 3) : Slack pour la liste suivie, une alerte par épisode, un message raté ne compte pas ──
import asyncio  # noqa: E402
from app.nasdaq import alertes as A  # noqa: E402
on_, off_ = {"on": True, "drop": -0.19, "loss": False, "peak": "2026-03"}, {"on": False}
send, close = A.decide({"A": on_, "B": on_, "C": off_, "D": off_}, {"B", "D", "E"})
check("alerte : seul un titre en recul sans alerte ouverte est prévenu", send == ["A"])
check("alerte : retour au sain → fermée ; titre sans données ce jour → reste ouverte", close == ["D"])
msg = A.message("NVDA", "Nvidia", on_)
check("message : nom, recul en %, plus haut, « relire la thèse », lien vers la fiche",
      "Nvidia (NVDA)" in msg and "19 %" in msg and "2026-03" in msg and "relire la thèse" in msg and "?t=NVDA" in msg)
check("message : passé en perte dit en mots", "passé en perte" in A.message("X", None, {"on": True, "loss": True, "drop": None}))


class _Conn:
    def __init__(self, db): self.db = db
    async def fetch(self, sql, *a):
        if "nasdaq_watchlist" in sql:
            return [{"ticker": t} for t in self.db["watch"]]
        return [{"ticker": t} for t in sorted(self.db["open"])]
    async def execute(self, sql, *a):
        if sql.lstrip().startswith("INSERT"):
            self.db["open"].add(a[0])
        elif sql.lstrip().startswith("UPDATE"):
            self.db["open"] -= set(a[1])


class _Sess:
    def __init__(self, db): self.db = db
    async def __aenter__(self): return _Conn(self.db)
    async def __aexit__(self, *x): return False


def _run_alerts(db, ok=True):
    sent_msgs = []
    async def post(text):
        sent_msgs.append(text)
        return ok
    pay = lambda e: {"m": mR, "p": [10.0] * 36, "e": e, "name": "Nom"}  # noqa: E731
    series = {"DOWN": pay([1.0] * 30 + [0.8] * 6), "FLAT": pay([1.0] * 36), "BACK": pay([1.0] * 36)}
    async def load(tickers=None):
        return {"nasdaq": {"m": mR}}, {t: series[t] for t in tickers if t in series}, {}, {}
    def assemble(t, payload, macro):
        return {"ticker": t, "m": payload["m"], "p": payload["p"], "e": payload["e"], "cpi": [100.0] * 36}
    saved = (A.get_db_session, A.valeur.load, A.valeur.assemble)
    A.get_db_session, A.valeur.load, A.valeur.assemble = (lambda: _Sess(db)), load, assemble
    try:
        return asyncio.run(A.run(post)), sent_msgs
    except Exception as ex:  # noqa: BLE001
        ko.append(f"alertes.run lève {type(ex).__name__}: {ex}")
        return {"sent": [], "closed": []}, sent_msgs
    finally:
        A.get_db_session, A.valeur.load, A.valeur.assemble = saved


db = {"watch": ["DOWN", "FLAT", "BACK"], "open": {"BACK"}}
res, msgs = _run_alerts(db)
check("alertes.run : le titre suivi en recul est prévenu une fois, l'alerte du titre revenu au sain est fermée",
      res["sent"] == ["DOWN"] and len(msgs) == 1 and res["closed"] == ["BACK"] and db["open"] == {"DOWN"})
res2, msgs2 = _run_alerts(db)
check("alertes.run : le lendemain, même épisode → aucun nouveau message", res2["sent"] == [] and msgs2 == [])
db3 = {"watch": ["DOWN"], "open": set()}
res3, msgs3 = _run_alerts(db3, ok=False)
check("alertes.run : Slack en échec → aucune alerte ouverte, le message repartira", len(msgs3) == 1 and db3["open"] == set())

# ── contrôle croisé : un bénéfice désavoué par Yahoo ne s'affiche pas ──
check("contrôle croisé en défaut : analyse masquée", V.usable({"m": [], "check": {"ok": False}}) is False)
check("contrôle croisé réussi ou absent : analyse affichée",
      V.usable({"m": [], "check": {"ok": True}}) is True and V.usable({"m": []}) is True)

for k in ko:
    print("FAIL", k)
print(f"check_nasdaq_valeur : {ok_n} ok / {len(ko)} FAIL")
sys.exit(1 if ko else 0)
