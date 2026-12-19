"""Valeur du temps passé : plancher indexé sur l'inflation et décomposition de la hausse du cours.

Détenteur unique des formules (les écrans ne font que dessiner) :
  état à t      = bénéfice dilué par action des 12 derniers mois CONNU à t (date de dépôt SEC), ramené
                  au nombre d'actions d'aujourd'hui (divisions postérieures au dépôt) et en dollars ;
  plancher à t  = moyenne de l'état à t, t-12, t-24 mois × multiple des pires jours du titre (`own_floor`) ;
                  le prix est brut, non ajusté des dividendes (un cours ajusté abaisse le passé et fabrique des percées) ;
  fantôme       = meilleur état réel (moyenne 3 ans ÷ inflation) des 120 derniers mois × inflation × le même multiple ;
  caduc         = moyenne 3 ans ≤ 0, ou état réel < 90 % du meilleur des 10 ans ;
  décomposition = cours₁/cours₀ = inflation × bénéfices réels × multiple (état des 12 derniers mois),
                  et rendement total = cours × dividendes réinvestis ; S&P 500 dividendes réinvestis en regard.
  croissance    = `growth_gap` : croissance réelle annuelle que le cours suppose sur 10 ans (rendement réel exigé 5 %, revente au multiple
                  médian passé du titre borné 12-30) face à celle déjà livrée (premier mois exploitable → t, ≥ 5 ans) ;
                  mesure 2026-12-12 : un repère, jamais un verdict ; seul ratio > 2,5 a un suivi défavorable, −9 % à 3 ans.
Mesures qui ont fixé ces choix : mémoire `project_nasdaq_valeur_temps_passe` (test de percée 2009-2026).
"""
from __future__ import annotations

import asyncio
import io
import json
import logging
import math
import time
import urllib.request
from datetime import date, datetime, timezone

import numpy as np
import pandas as pd

from app.db.database import get_db_session

logger = logging.getLogger(__name__)

SEC_UA = {"User-Agent": "LM Associes nasdaq-research plm@lm-associes.com"}
DEGRADED_BELOW = 0.9
BEST_WINDOW = 120
START = "2007-01"
PERIODS = {"3y": 36, "5y": 60, "10y": 120, "2010": None}
EPS_CHECK = (0.7, 1.4)  # écart toléré avec le bénéfice des 12 derniers mois de Yahoo (ADR, devise, tag)

# Ce qui distingue un marché : où lire l'inflation et la référence, la devise, les libellés, les périodes qui ont un
# sens. Les formules ne changent pas. CAC 40 : comptes ESEF depuis 2020-2021, donc ni 10 ans ni « depuis 2010 ».
MARKETS = {
    "nasdaq": {"macro": "valeur", "currency": "USD", "symbol": "$", "ref": "S&P 500", "infl": "inflation américaine",
               "source": "comptes SEC", "periods": ("3y", "5y", "10y", "2010"),
               "floor_note": "Multiple des pires jours : le prix le plus bas que le marché ait payé pour ce titre sur les "
                             "10 dernières années (5ᵉ centile de ses multiples cours ÷ bénéfice moyen 3 ans), moins 20 %. "
                             "Sous le plancher, le titre est payé aussi peu que ses pires jours de la décennie."},
    "cac40": {"macro": "valeur_cac40", "currency": "EUR", "symbol": "€", "ref": "S&P 500 en euros",
              "home": "CAC 40", "home_note": "lu sur le fonds indiciel Amundi CAC 40, frais de gestion déduits",
              "infl": "inflation française", "source": "comptes ESEF, Yahoo en repli",
              "periods": ("3y", "5y", "10y"), "no_history": "historique insuffisant : bénéfices relevés depuis 2010 seulement",
              "floor_note": "Multiple des pires jours : le prix le plus bas que le marché ait payé pour ce titre sur les "
                            "10 dernières années (5ᵉ centile de ses multiples cours ÷ bénéfice moyen 3 ans), moins 20 %. "
                            "Sous le plancher, le titre est payé aussi peu que ses pires jours de la décennie. Bénéfices "
                            "d'avant 2020 : relevés dans les rapports annuels de l'époque."},
}

state: dict = {"running": False, "error": None, "done": 0, "total": 0, "finished_at": None}


# ───────────────────────────── fonctions pures ─────────────────────────────

def _month(ts) -> str:
    return pd.Timestamp(ts).strftime("%Y-%m")


def eps_points(facts: dict) -> tuple[list[dict], str | None]:
    """Valeurs de BPA dilué déposées (première publication de chaque période) : trimestres, exercices, 9 mois."""
    rows = []
    unit_seen = None
    for ns, tag in (("us-gaap", "EarningsPerShareDiluted"), ("us-gaap", "EarningsPerShareBasicAndDiluted"),
                    ("ifrs-full", "DilutedEarningsLossPerShare")):
        for unit, xs in facts.get("facts", {}).get(ns, {}).get(tag, {}).get("units", {}).items():
            for x in xs:
                if "start" not in x or "end" not in x or "filed" not in x:
                    continue
                d = (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days
                k = "Q" if 80 <= d <= 100 else "Y" if 340 <= d <= 380 else "9" if 260 <= d <= 285 else None
                if k:
                    rows.append({"k": k, "start": x["start"], "end": x["end"], "filed": x["filed"],
                                 "v": float(x["val"]), "unit": unit})
                    unit_seen = unit
        if rows:
            break
    first: dict = {}
    for r in sorted(rows, key=lambda r: r["filed"]):
        first.setdefault((r["k"], r["end"]), r)
    return list(first.values()), unit_seen


def ttm_points(points: list[dict]) -> list[dict]:
    """Bénéfice des 12 derniers mois, daté du jour où il devient connu (dépôt le plus tardif des 4 trimestres).

    Le 4ᵉ trimestre se déduit : exercice − 9 mois (même date de début). Sans trimestres (émetteur
    étranger, 20-F), l'exercice tient lieu de 12 derniers mois à sa date de dépôt.
    """
    Q = {p["end"]: (p["filed"], p["v"]) for p in points if p["k"] == "Q"}
    nine = {p["start"]: p for p in points if p["k"] == "9"}
    years = [p for p in points if p["k"] == "Y"]
    for y in years:
        n = nine.get(y["start"])
        if n and y["end"] not in Q:
            Q[y["end"]] = (y["filed"], y["v"] - n["v"])
    ends = sorted(Q)
    out = []
    for i in range(3, len(ends)):
        e4 = ends[i - 3:i + 1]
        span = (pd.Timestamp(e4[-1]) - pd.Timestamp(e4[0])).days
        if not 250 <= span <= 300:
            continue
        out.append({"end": e4[-1], "avail": max(Q[e][0] for e in e4), "ttm": sum(Q[e][1] for e in e4)})
    if len(out) < 4:
        out = [{"end": y["end"], "avail": y["filed"], "ttm": y["v"]} for y in sorted(years, key=lambda y: y["end"])]
    return out


def adjust_splits(points: list[dict], splits: list[tuple[str, float]]) -> list[dict]:
    """Ramène chaque valeur DÉPOSÉE au nombre d'actions d'aujourd'hui : ÷ produit des divisions postérieures à
    SON dépôt. S'applique aux valeurs brutes, avant toute addition : quatre trimestres déposés de part et
    d'autre d'une division ne sont pas sur la même base."""
    out = []
    for p in points:
        k = 1.0
        for d, r in splits:
            if d > p["filed"] and r > 0:
                k *= r
        out.append({**p, "v": p["v"] / k})
    return out


def state_by_month(ttm: list[dict], months: list[str]) -> list[float | None]:
    """État connu à la fin de chaque mois (point-in-time : la dernière valeur DÉPOSÉE au plus tard ce mois-là)."""
    pts = sorted(ttm, key=lambda p: p["avail"])
    out, j, cur = [], 0, None
    for m in months:
        end = (pd.Period(m, "M").end_time).strftime("%Y-%m-%d")
        while j < len(pts) and pts[j]["avail"] <= end:
            cur = pts[j]["ttm"]
            j += 1
        out.append(cur)
    return out


def _a3(e: list, i: int):
    if i < 24 or e[i] is None or e[i - 12] is None or e[i - 24] is None:
        return None
    return (e[i] + e[i - 12] + e[i - 24]) / 3


GROWTH_R = 0.05            # rendement réel annuel exigé
GROWTH_YEARS = 10          # horizon de la croissance supposée
EXIT_BOUNDS = (12, 30)     # bornes du multiple de revente (médiane des multiples passés du titre)
GROWTH_MIN_MONTHS = 60     # moins de 5 ans depuis le premier mois exploitable : pas de croissance livrée
GROWTH_MIN_MULTS = 36      # moins de multiples passés (mois non dégradés) : pas de multiple de revente
GROWTH_ALERT = 2.5         # cours ÷ juste valeur au-delà duquel on signale (mesure 2026-12-12)

OWN_WINDOW = 120   # mois précédents où l'on mesure les multiples du titre
OWN_MIN = 36       # moins de multiples que cela : pas de plancher
OWN_PCT = 5        # centile des multiples (le plus bas que le titre ait connu, aux valeurs aberrantes près)
OWN_MARGIN = 0.8   # marge sous ce multiple
OWN_SENS = (0.7, 0.9)  # sensibilité affichée : la même règle avec ces marges

# Position dans le cycle (mesure 2026-12-12, 61 titres, 2019-2026 : `00-REPRISE-NASDAQ.md`). Seuils d'éclairage, jamais un verdict.
CYCLE_LOW = 0.6    # bénéfice 12 mois < 0,6 × moyenne 10 ans : creux (le bénéfice a rebondi ×2,7 en 3 ans, le cours n'a pas fait mieux)
CYCLE_HIGH = 3.0   # > 3 × : pic (−12 % à 3 ans contre la médiane du mois) ; 1,5-3 ne dit rien (c'est la moitié des mois)
# Branches Yahoo (`industry`) dont le bénéfice suit un cycle de matières ou de capacités. Liste fixée A PRIORI (avant de
# regarder la suite) ; au-dessus de 3, le bénéfice y a reculé d'au moins 25 % en 3 ans dans 72 % des cas (4 titres).
CYCLICAL_INDUSTRIES = frozenset({
    "Semiconductors", "Semiconductor Equipment & Materials", "Oil & Gas E&P", "Oil & Gas Integrated", "Steel",
    "Specialty Chemicals", "Auto Manufacturers", "Auto Parts", "Farm & Heavy Construction Machinery",
    "Building Products & Equipment", "Engineering & Construction"})


def own_floor(e: list, p: list, cpi: list) -> dict:
    """Plancher PROPRE AU TITRE (arbitré le 2026-11-23, remplace le multiple de 15) : à t, 5ᵉ centile de ses multiples
    cours ÷ moyenne 3 ans des 120 mois PRÉCÉDENTS (t exclu, rien de l'avenir ; mois à état dégradé ou à moyenne ≤ 0
    exclus) × 0,8, fois la moyenne 3 ans de t. Moins de `OWN_MIN` multiples : pas de plancher, et `why` dit pourquoi (titre trop récent, ou bénéfices en recul)."""
    n = len(p)
    a3 = [_a3(e, i) for i in range(n)]
    real = [a3[i] / cpi[i] if a3[i] is not None and a3[i] > 0 and cpi[i] else None for i in range(n)]
    mult: list[float | None] = []
    for i in range(n):
        win = [r for r in real[max(0, i - BEST_WINDOW + 1):i + 1] if r is not None]
        best = max(win) if win else None
        good = real[i] is not None and p[i] and best and real[i] >= DEGRADED_BELOW * best
        mult.append(p[i] / a3[i] if good else None)
    out: dict = {"mult": [], "floor": [], "ratio": [], "why": []}
    for i in range(n):
        ms = [x for x in mult[max(0, i - OWN_WINDOW):i] if x is not None]
        if a3[i] is None or a3[i] <= 0:
            out["mult"].append(None), out["floor"].append(None), out["ratio"].append(None)
            out["why"].append("bénéfice moyen sur 3 ans négatif, nul ou inconnu")
        elif len(ms) < OWN_MIN:
            out["mult"].append(None), out["floor"].append(None), out["ratio"].append(None)
            known = sum(1 for x in real[max(0, i - OWN_WINDOW):i] if x is not None)
            out["why"].append(
                f"titre trop récent (moins de {OWN_MIN // 12} ans de bénéfices exploitables sur les 10 dernières années)"
                if known < OWN_MIN else
                f"bénéfices en recul sur la plupart des 10 dernières années ({len(ms)} mois à état non dégradé)")
        else:
            k = float(np.percentile(ms, OWN_PCT)) * OWN_MARGIN
            out["mult"].append(k), out["floor"].append(k * a3[i])
            out["ratio"].append(p[i] / (k * a3[i]) if p[i] else None)
            out["why"].append(None)
    return out


def growth_gap(e: list, p: list, cpi: list, months: list | None = None) -> dict:
    """Croissance supposée par le prix face à la croissance livrée, au dernier mois n (mesure 2026-12-12, un repère).
    implied = croissance réelle annuelle qui, sur `GROWTH_YEARS` ans puis revente au multiple médian passé M (borné `EXIT_BOUNDS`),
    rend `GROWTH_R` réel ; delivered = croissance réelle annuelle de la moyenne 3 ans du premier mois exploitable à n ;
    ratio = ((1+implied)/(1+delivered))^GROWTH_YEARS ; alert si ratio > `GROWTH_ALERT`. `months` (facultatif) donne `since`."""
    n = len(p) - 1
    a3 = [_a3(e, i) for i in range(n + 1)]
    real = [a3[i] / cpi[i] if a3[i] is not None and a3[i] > 0 and cpi[i] else None for i in range(n + 1)]
    if real[n] is None:
        return {"ok": False, "reason": "bénéfices négatifs, nuls ou inconnus"}
    if not p[n]:
        return {"ok": False, "reason": "cours inconnu"}
    mult: list[float | None] = []
    for i in range(n + 1):
        win = [r for r in real[max(0, i - BEST_WINDOW + 1):i + 1] if r is not None]
        good = bool(real[i] and p[i] and real[i] >= DEGRADED_BELOW * max(win))
        mult.append(p[i] / a3[i] if good else None)
    if mult[n] is None:
        return {"ok": False, "reason": "bénéfices en recul : la croissance livrée n'a pas de sens ici"}
    first = next(i for i in range(n + 1) if real[i])
    if n - first < GROWTH_MIN_MONTHS:
        return {"ok": False, "reason": "historique de bénéfices trop court (moins de 5 ans)"}
    past = [x for x in mult[first:n] if x is not None]
    if len(past) < GROWTH_MIN_MULTS:
        return {"ok": False, "reason": "historique de bénéfices trop court ou trop souvent en recul pour juger le multiple"}
    yrs = (n - first) / 12
    delivered = (real[n] / real[first]) ** (1 / yrs) - 1
    m_exit = min(EXIT_BOUNDS[1], max(EXIT_BOUNDS[0], float(np.median(past))))
    implied = (mult[n] / m_exit * (1 + GROWTH_R) ** GROWTH_YEARS) ** (1 / GROWTH_YEARS) - 1
    ratio = ((1 + implied) / (1 + delivered)) ** GROWTH_YEARS
    return {"ok": True, "implied": implied, "delivered": delivered, "years": yrs, "since": months[first] if months else None,
            "exit_mult": m_exit, "ratio": ratio, "alert": ratio > GROWTH_ALERT}


def cycle_position(e: list, cpi: list, industry: str | None = None) -> dict:
    """Position dans le cycle (arbitré le 2026-11-23, seuils remesurés le 2026-12-12, éclairage seul) : bénéfice des
    12 derniers mois ÷ moyenne des 10 derniers exercices, chacun remis en monnaie d'aujourd'hui. `x` est None et `why`
    le dit s'il manque un exercice. `zone` : creux (< CYCLE_LOW), pic (> CYCLE_HIGH), sinon normal. `cyclical` : la
    branche Yahoo est dans CYCLICAL_INDUSTRIES (None si la branche est inconnue)."""
    base = {"industry": industry, "cyclical": (industry in CYCLICAL_INDUSTRIES) if industry else None}
    n = len(e) - 1
    if n < 108 or any(e[n - 12 * k] is None or not cpi[n - 12 * k] for k in range(10)):
        return {**base, "x": None, "zone": None, "why": "moins de 10 ans de bénéfices"}
    avg = sum(e[n - 12 * k] * cpi[n] / cpi[n - 12 * k] for k in range(10)) / 10
    if avg <= 0:
        return {**base, "x": None, "zone": None, "why": "pas de moyenne de cycle (pertes)"}
    x = e[n] / avg
    zone = "creux" if x < CYCLE_LOW else "pic" if x > CYCLE_HIGH else "normal"
    return {**base, "x": x, "avg": avg, "zone": zone, "why": None}


RECENT_BELOW = 0.9   # bénéfice 12 mois réel < 90 % de son plus haut des 12 derniers mois : recul récent (alerte, phase 3)
RECENT_WINDOW = 12   # mois lus, le mois courant compris


def _recent_on(r: list, i: int) -> tuple[bool | None, int | None]:
    """(recul au mois i ?, indice du plus haut de la fenêtre) ; None si moins de RECENT_WINDOW mois connus ou plus haut ≤ 0."""
    j0 = i - RECENT_WINDOW + 1
    if j0 < 0 or any(r[j] is None for j in range(j0, i + 1)):
        return None, None
    top = max(range(j0, i + 1), key=lambda j: r[j])
    if r[top] <= 0:
        return None, top
    return r[i] < RECENT_BELOW * r[top], top


def recent_drop(e: list, cpi: list, months: list | None = None) -> dict:
    """Recul récent des bénéfices (phase 3, arbitré le 2026-12-19) : bénéfice des 12 derniers mois, inflation retirée,
    sous RECENT_BELOW × son plus haut des RECENT_WINDOW derniers mois. Déclenche l'alerte « relire la thèse » (Slack pour
    la liste suivie, badge partout) ; ne touche ni le plancher ni « bénéfices en recul » de ① (moyenne 3 ans, plus lente).
    Mesure du 2026-12-19 (78 titres, 2012-2026) : arrive au recul médian de −19 % (−35 % pour l'état de ①), épisodes de
    2 mois ou moins 7 % (24 %), cours ensuite neutre (−1 % à 12 mois contre la médiane du mois) : pas un signal de vente.
    `since` = premier mois de l'épisode en cours (mois consécutifs en recul) ; `peak` = mois du plus haut de la fenêtre ;
    `loss` = bénéfice 12 mois ≤ 0 aujourd'hui (alors `drop` est None)."""
    n = len(e) - 1
    r = [e[i] / cpi[i] if e[i] is not None and cpi[i] else None for i in range(n + 1)]
    on, top = _recent_on(r, n) if n >= 0 else (None, None)
    if on is None:
        why = "moins d'un an de bénéfices" if top is None else "bénéfice négatif sur toute l'année"
        return {"on": False, "drop": None, "loss": False, "peak": None, "since": None, "why": why}
    i = n
    while on and i > 0 and _recent_on(r, i - 1)[0]:
        i -= 1
    m = months or [None] * (n + 1)
    loss = r[n] <= 0  # passé en perte : le pourcentage (< −100 %) ne veut plus rien dire, l'écran dit « passé en perte »
    return {"on": on, "drop": None if loss else r[n] / r[top] - 1, "loss": loss, "peak": m[top],
            "since": m[i] if on else None, "why": None}


# Scénario de repli (arbitré le 2026-12-12) : un plancher qui suit la dynamique du cycle, appris des retournements
# passés du titre. Mesure du même jour (78 titres, toutes branches, hors échantillon) : percé dans les 3 ans 17 % des mois.
BUST_MIN_DROP = 0.15   # recul du bénéfice 12 mois (inflation retirée) sous son pic compté comme un retournement
BUST_LAG = 6           # mois après le creux du bénéfice où l'on cherche encore le plus bas du cours


def bust_floor(e: list, p: list, cpi: list, months: list | None = None, industry: str | None = None) -> dict:
    """Scénario de repli, branches cycliques seulement (repère, jamais un verdict). Retournements passés TERMINÉS du
    titre : bénéfice 12 mois réel tombé d'au moins `BUST_MIN_DROP` sous son pic, puis revenu au pic, et creux suivi
    d'au moins `BUST_LAG` mois connus. Pour chacun : multiple de repli = plus bas du cours du pic au creux + `BUST_LAG`
    mois ÷ bénéfice 12 mois du pic. Plancher de repli = bénéfice 12 mois actuel × médiane des multiples (fourchette :
    le plus bas et le plus haut) ; socle = bénéfice actuel après la chute médiane. Rien de l'avenir n'entre."""
    base = {"industry": industry, "cyclical": (industry in CYCLICAL_INDUSTRIES) if industry else None}
    if not industry:
        return {**base, "ok": False, "why": "branche d'activité inconnue"}
    if not base["cyclical"]:
        return {**base, "ok": False, "why": "hors branche cyclique"}
    n = len(e) - 1
    if e[n] is None or e[n] <= 0 or not p[n]:
        return {**base, "ok": False, "why": "bénéfice des 12 derniers mois négatif, nul ou inconnu"}
    re = [e[k] / cpi[k] if e[k] is not None and cpi[k] else None for k in range(n + 1)]
    eps: list[dict] = []
    pk = pki = tr = tri = None
    for k in range(n + 1):
        v = re[k]
        if v is None:
            continue
        if pk is None or v >= pk:
            if pk is not None and pk > 0 and tr is not None and tr < pk * (1 - BUST_MIN_DROP) and tri + BUST_LAG <= n:
                lows = [p[j] for j in range(pki, tri + BUST_LAG + 1) if p[j]]
                if lows:
                    eps.append({"peak": months[pki] if months else pki, "trough": months[tri] if months else tri,
                                "drop": 1 - max(tr, 0) / pk, "mult": min(lows) / e[pki]})
            pk, pki, tr, tri = v, k, None, None
        elif tr is None or v < tr:
            tr, tri = v, k
    if not eps:
        return {**base, "ok": False, "why": "aucun retournement terminé dans l'historique du titre"}
    ms = [x["mult"] for x in eps]
    k_mid, k_lo, k_hi = float(np.median(ms)), min(ms), max(ms)
    drop = float(np.median([x["drop"] for x in eps]))
    floor = e[n] * k_mid
    return {**base, "ok": True, "why": None, "episodes": eps, "eps": e[n], "drop": drop, "socle": e[n] * (1 - drop),
            "mult": k_mid, "mult_lo": k_lo, "mult_hi": k_hi,
            "floor": floor, "floor_lo": e[n] * k_lo, "floor_hi": e[n] * k_hi, "ratio": p[n] / floor}


# Droite des creux (demande du 2026-12-13, éclairage de l'élan, JAMAIS un plancher) : l'exponentielle qui passe par le plus
# de creux mensuels du cours. Mesure du même jour (76 titres, 11 881 mois-titres 2012-2026, droite tracée sur le seul
# passé) : percée de plus de 8 % dans les 24 mois suivants dans 53 % des cas ; loin au-dessus (> 1,47×) +12 % à 36 mois
# contre la médiane du mois (élan) ; pente des creux > 1,10 × croissance du bénéfice : −10 %, < 0,97 × : +8 % (départs
# 2022-2023 seulement, même information que `growth_gap`, lue par les cours).
LOWS_WINDOW = 120   # mois de cours lus au plus
LOWS_MIN = 60       # moins de 5 ans de cours : pas de droite
LOWS_PIVOT = 3      # un creux = le plus bas des 3 mois de part et d'autre (il lui faut ce recul)
LOWS_TOL = 0.08     # un creux « touche » la droite à ± 8 %
LOWS_SPAN = 12      # deux creux qui portent la droite sont distants d'au moins 12 mois
LOWS_FAST, LOWS_SLOW = 1.10, 0.97  # (1 + pente) ÷ (1 + croissance du bénéfice) : bornes des quintiles extrêmes mesurés


def lows_trend(p: list, months: list | None = None, e: list | None = None) -> dict:
    """Droite des creux au dernier mois n : parmi les droites (en log) qui relient deux creux distants d'au moins
    `LOWS_SPAN` mois et montent, celle qui passe à ± `LOWS_TOL` du plus de creux ; à égalité, celle sous laquelle le cours
    est passé le moins souvent. Fenêtre = les `LOWS_WINDOW` derniers mois de cours connus et consécutifs. `pace` compare
    la pente à la croissance nominale de la moyenne 3 ans du bénéfice sur la même fenêtre (None, raison dite, sinon)."""
    n = len(p) - 1
    j = n
    while j > 0 and n - j + 1 < LOWS_WINDOW and p[j - 1] and p[j - 1] > 0:
        j -= 1
    if not p[n] or p[n] <= 0 or n - j + 1 < LOWS_MIN:
        return {"ok": False, "why": "moins de 5 ans de cours"}
    y = np.log(np.array(p[j:n + 1], float))
    L = len(y)
    piv = np.array([i for i in range(L - LOWS_PIVOT)
                    if y[i] == y[max(0, i - LOWS_PIVOT):i + LOWS_PIVOT + 1].min()], int)
    if len(piv) >= 2:
        tp, yp = piv.astype(float), y[piv]
        I, J = np.triu_indices(len(piv), 1)
        keep = (tp[J] - tp[I]) >= LOWS_SPAN
        I, J = I[keep], J[keep]
        b = (yp[J] - yp[I]) / (tp[J] - tp[I]) if len(I) else np.array([])
        up = b > 0
        I, J, b = I[up], J[up], b[up]
    else:
        b = np.array([])
    if len(b) == 0:
        return {"ok": False, "why": "aucune droite montante ne relie deux creux : le cours n'a pas de tendance haussière"}
    a = yp[I] - b * tp[I]
    lt = math.log(1 + LOWS_TOL)
    touch = (np.abs(yp[None, :] - (a[:, None] + b[:, None] * tp[None, :])) < lt).sum(1)
    t = np.arange(L, dtype=float)
    below = ((y[None, :] - (a[:, None] + b[:, None] * t[None, :])) < -lt).mean(1)
    k = int(np.lexsort((below, -touch))[0])
    a_k, b_k = float(a[k]), float(b[k])
    now = math.exp(a_k + b_k * (L - 1))
    out = {"ok": True, "why": None, "since": months[j] if months else j, "years": (L - 1) / 12,
           "slope": math.exp(12 * b_k) - 1, "start": math.exp(a_k), "line": now, "ratio": p[n] / now,
           "touched": int(touch[k]), "lows": int(len(piv)), "below": float(below[k]),
           "eps_growth": None, "pace": None, "pace_zone": None, "eps_why": None}
    # Bénéfice de départ : le premier mois de la fenêtre où la moyenne 3 ans est connue, à au moins `LOWS_MIN` mois de n.
    j0 = next((i for i in range(j, n - LOWS_MIN + 1) if e and _a3(e, i) is not None), None)
    a0 = _a3(e, j0) if j0 is not None else None
    a1 = _a3(e, n) if e else None
    if a0 is None or a1 is None:
        out["eps_why"] = "moins de 5 ans de bénéfices dans la fenêtre"
    elif a0 <= 0 or a1 <= 0:
        out["eps_why"] = "bénéfices négatifs ou nuls à un bout de la fenêtre"
    else:
        g = (a1 / a0) ** (12 / (n - j0)) - 1
        pace = (1 + out["slope"]) / (1 + g)
        out.update(eps_growth=g, eps_since=months[j0] if months else j0, pace=pace,
                   pace_zone="plus vite" if pace > LOWS_FAST else "moins vite" if pace < LOWS_SLOW else "au même pas")
    return out


def thresholds() -> dict:
    """Les seuils que la fiche applique, lus par le schéma du raisonnement : un seul détenteur, ce fichier."""
    return {"degraded_below": DEGRADED_BELOW, "own_years": OWN_WINDOW // 12, "own_min_years": OWN_MIN // 12,
            "own_pct": OWN_PCT, "own_margin": OWN_MARGIN, "own_sens": list(OWN_SENS),
            "cycle_low": CYCLE_LOW, "cycle_high": CYCLE_HIGH, "cyclical_industries": sorted(CYCLICAL_INDUSTRIES),
            "growth_r": GROWTH_R, "growth_years": GROWTH_YEARS, "exit_bounds": list(EXIT_BOUNDS),
            "growth_min_years": GROWTH_MIN_MONTHS // 12, "growth_alert": GROWTH_ALERT,
            "bust_min_drop": BUST_MIN_DROP, "bust_lag": BUST_LAG,
            "lows_window_years": LOWS_WINDOW // 12, "lows_min_years": LOWS_MIN // 12, "lows_tol": LOWS_TOL,
            "lows_fast": LOWS_FAST, "lows_slow": LOWS_SLOW,
            "recent_below": RECENT_BELOW, "recent_months": RECENT_WINDOW}


def floor_series(e: list, p: list, cpi: list) -> dict:
    """Plancher central = moyenne 3 ans × multiple des pires jours (`own_floor`). Bande = sensibilité de la marge (`OWN_SENS` au lieu de 0,8). Fantôme =
    meilleur état réel des 10 ans, indexé, × le même multiple. Caduc : inchangé (il juge les bénéfices, pas le prix)."""
    n = len(p)
    a3 = [_a3(e, i) for i in range(n)]
    real = [a3[i] / cpi[i] if a3[i] is not None and a3[i] > 0 and cpi[i] else None for i in range(n)]
    own = own_floor(e, p, cpi)
    lo_k, hi_k = OWN_SENS[0] / OWN_MARGIN, OWN_SENS[1] / OWN_MARGIN
    out = {m: [] for m in ("lo", "mid", "hi", "ghost", "ratio", "mult", "why")}
    out["degraded"] = []
    for i in range(n):
        win = [r for r in real[max(0, i - BEST_WINDOW + 1):i + 1] if r is not None]
        best = max(win) if win else None
        ok = a3[i] is not None and a3[i] > 0
        k = own["mult"][i]
        out["mult"].append(k)
        out["why"].append(None if k else ("bénéfice moyen sur 3 ans négatif, nul ou inconnu" if not ok else own["why"][i]))
        out["lo"].append(a3[i] * k * lo_k if k else None)
        out["mid"].append(a3[i] * k if k else None)
        out["hi"].append(a3[i] * k * hi_k if k else None)
        out["ghost"].append(best * cpi[i] * k if best and k else None)
        out["ratio"].append(p[i] / (a3[i] * k) if k and p[i] else None)
        out["degraded"].append(bool(a3[i] is not None and (not ok or (best and real[i] < DEGRADED_BELOW * best))))
    return out


def start_index(months: list[str], e: list, period: str) -> tuple[int, bool]:
    n = len(months) - 1
    span = PERIODS[period]
    i0 = max(0, n - span) if span else max(0, months.index("2010-01") if "2010-01" in months else 0)
    want = i0
    while i0 < n - 12 and not (e[i0] is not None and e[i0] > 0):
        i0 += 1
    return i0, i0 != want


def decompose(d: dict, period: str) -> dict:
    """Facteurs multiplicatifs de i0 à aujourd'hui, et leurs rendements annuels."""
    m, p, tr, e, cpi, sp = d["m"], d["p"], d["tr"], d["e"], d["cpi"], d["sp"]
    home = d.get("home") or [None] * len(m)
    i0, shifted = start_index(m, e, period)
    n = len(m) - 1
    yrs = (n - i0) / 12
    out = {"start": m[i0], "shifted": shifted, "years": round(yrs, 2), "ok": False}
    if yrs < 1 or not p[i0] or not p[n] or not tr[i0] or not tr[n]:
        out["reason"] = "historique insuffisant"
        return out
    f = {"infl": cpi[n] / cpi[i0], "sp": sp[n] / sp[i0] if sp[i0] and sp[n] else None,
         "home": home[n] / home[i0] if home[i0] and home[n] else None,
         "div": (tr[n] / tr[i0]) / (p[n] / p[i0]), "price": p[n] / p[i0]}
    f["total"] = f["price"] * f["div"]
    e0, e1 = e[i0], e[n]
    if e0 is None or e1 is None or e0 <= 0 or e1 <= 0:
        out["reason"] = "perte à l'une des deux dates"
    else:
        f["real"] = (e1 / e0) / f["infl"]
        f["mult"] = (p[n] / e1) / (p[i0] / e0)
        out["pe0"], out["pe1"] = p[i0] / e0, p[n] / e1
        out["ok"] = True
        lp = math.log(f["price"])
        out["borrowed"] = max(0.0, min(1.0, math.log(f["mult"]) / lp)) if f["price"] > 1.0001 else None
    out["factor"] = {k: v for k, v in f.items() if v is not None}
    out["annual"] = {k: v ** (1 / yrs) - 1 for k, v in out["factor"].items()}
    return out


def cumulative(d: dict, period: str) -> dict:
    """Pour l'aire empilée : log des facteurs cumulés mois par mois depuis le départ de la période."""
    m, p, tr, e, cpi, sp = d["m"], d["p"], d["tr"], d["e"], d["cpi"], d["sp"]
    home = d.get("home") or [None] * len(m)
    i0, _ = start_index(m, e, period)
    out = {k: [] for k in ("m", "infl", "real", "mult", "div", "total", "sp", "home")}
    e0 = e[i0] if e[i0] and e[i0] > 0 else None
    for i in range(i0, len(m)):
        out["m"].append(m[i])
        li = math.log(cpi[i] / cpi[i0])
        out["infl"].append(li)
        out["div"].append(math.log((tr[i] / tr[i0]) / (p[i] / p[i0])) if tr[i] and p[i] else None)
        out["total"].append(math.log(tr[i] / tr[i0]) if tr[i] else None)
        out["sp"].append(math.log(sp[i] / sp[i0]) if sp[i] and sp[i0] else None)
        out["home"].append(math.log(home[i] / home[i0]) if home[i] and home[i0] else None)
        if e0 and e[i] and e[i] > 0 and p[i]:
            out["real"].append(math.log(e[i] / e0) - li)
            out["mult"].append(math.log((p[i] / e[i]) / (p[i0] / e0)))
        else:
            out["real"].append(None)
            out["mult"].append(None)
    return out


def summary(d: dict, fwd: dict | None, market: str = "nasdaq") -> dict:
    mk = MARKETS[market]
    fl = floor_series(d["e"], d["p"], d["cpi"])
    n = len(d["m"]) - 1
    k = fl["mult"][n]
    s = {"ticker": d["ticker"], "as_of": d["m"][n], "price": d["p"][n],
         "ratio": fl["ratio"][n], "degraded": fl["degraded"][n], "floor": fl["mid"][n],
         "floor_lo": fl["lo"][n], "floor_hi": fl["hi"][n], "mult": k, "why": fl["why"][n],
         "cycle": cycle_position(d["e"], d["cpi"], d.get("industry")),
         "growth": growth_gap(d["e"], d["p"], d["cpi"], d["m"]),
         "bust": bust_floor(d["e"], d["p"], d["cpi"], d["m"], d.get("industry")),
         "lows": lows_trend(d["p"], d["m"], d["e"]),
         "recent": recent_drop(d["e"], d["cpi"], d["m"]),
         "eps_ttm": d["e"][n], "pe_ttm": d["p"][n] / d["e"][n] if d["e"][n] and d["e"][n] > 0 else None,
         "check": d.get("check"),
         "periods": {k: decompose(d, k) if k in mk["periods"] else {"ok": False, "reason": mk["no_history"]} for k in PERIODS}}
    if fwd and fwd.get("fwd_eps"):
        pe = d["p"][n] / fwd["fwd_eps"] if fwd["fwd_eps"] > 0 else None
        s["forward"] = {**fwd, "pe": pe,
                        "pe_lo": d["p"][n] / fwd["fwd_hi"] if fwd.get("fwd_hi") and fwd["fwd_hi"] > 0 else None,
                        "pe_hi": d["p"][n] / fwd["fwd_lo"] if fwd.get("fwd_lo") and fwd["fwd_lo"] > 0 else None,
                        "ratio": pe / k if pe and k else None}
    return s


def eps_check(ours: float | None, ref: float | None) -> bool:
    """Deux bénéfices du même titre concordent : rapport dans `EPS_CHECK`, ou deux pertes."""
    return bool(ours and ref and ref > 0 and ours > 0 and EPS_CHECK[0] <= ours / ref <= EPS_CHECK[1]) \
        or bool(ours is not None and ref is not None and ours <= 0 and ref <= 0)


def market_of(payload: dict | None) -> str:
    """Une ligne sans marché déclaré est une ligne du Nasdaq (antérieure au CAC 40)."""
    return (payload or {}).get("market", "nasdaq")


def select(series: dict, market: str) -> dict:
    """Les lignes d'UN marché : sans ce filtre, le CAC 40 entrerait dans la page Nasdaq et dans les badges de l'accueil."""
    return {t: p for t, p in series.items() if market_of(p) == market}


def usable(payload: dict | None) -> bool:
    """Un bénéfice que le contrôle croisé désavoue (certificat de dépôt ≠ une action, devise) ne s'affiche pas :
    un plancher faux d'un facteur 2 ou 5 se lirait comme une propriété du titre. Une ligne sans séries (échec de
    collecte qui ne porte que son marché) non plus."""
    return bool(payload) and "m" in payload and (payload.get("check") or {}).get("ok") is not False


def assemble(ticker: str, payload: dict, macro: dict) -> dict | None:
    """Aligne la série du titre (mois, cours brut, cours ajusté, état) sur l'inflation, le S&P 500 et, pour un marché
    qui en a une, la référence nationale (`home` : CAC 40 dividendes réinvestis)."""
    idx = {m: i for i, m in enumerate(macro["m"])}
    keep = [i for i, m in enumerate(payload["m"]) if m in idx and payload["p"][i] and payload["tr"][i]]
    if len(keep) < 36:
        return None
    pick = lambda a: [a[i] for i in keep]  # noqa: E731
    m = pick(payload["m"])
    cpi = [macro["cpi"][idx[x]] for x in m]
    sp = [macro["sp"][idx[x]] for x in m]
    home = [macro["home"][idx[x]] for x in m] if macro.get("home") else None
    if any(c is None for c in cpi):
        return None
    return {"ticker": ticker, "m": m, "p": pick(payload["p"]), "tr": pick(payload["tr"]), "e": pick(payload["e"]),
            "cpi": cpi, "sp": sp, "home": home, "check": payload.get("check"), "industry": payload.get("industry")}


# ───────────────────────────── collecte ─────────────────────────────

def _get_json(url: str):
    for k in range(3):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=SEC_UA), timeout=40).read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 + 3 * k)
        except Exception:  # noqa: BLE001 — réseau : on retente, puis on abandonne CE titre
            time.sleep(2 + 3 * k)
    return None


def _monthly_last(s: pd.Series) -> pd.Series:
    s = s.dropna()
    s = s[~s.index.duplicated(keep="last")]
    out = s.groupby(s.index.to_period("M")).last()
    out.index = out.index.strftime("%Y-%m")
    return out


def _macro_sync() -> dict:
    import yfinance as yf
    raw = urllib.request.urlopen("https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL", timeout=30).read().decode()
    cpi = pd.read_csv(io.StringIO(raw))
    cpi.columns = ["d", "v"]
    # l'indice d'un mois n'est publié que le mois suivant
    cpi_m = pd.Series(cpi.v.astype(float).values, index=(pd.PeriodIndex(pd.to_datetime(cpi.d), freq="M") + 1).strftime("%Y-%m"))
    sp = yf.download("^SP500TR", start=START + "-01", auto_adjust=True, progress=False)["Close"].squeeze()
    spm = _monthly_last(sp)
    months = sorted(set(spm.index) | set(cpi_m.index))
    months = [x for x in months if x >= START]
    cpi_f = cpi_m.reindex(months).ffill()
    return {"m": months, "cpi": [None if v != v else float(v) for v in cpi_f.values],
            "sp": [None if v != v else float(v) for v in spm.reindex(months).values]}


def _fx_monthly(cur: str) -> pd.Series | None:
    import yfinance as yf
    try:
        s = yf.download(f"{cur}USD=X", start=START + "-01", auto_adjust=True, progress=False)["Close"].squeeze()
        return _monthly_last(s) if len(s) else None
    except Exception:  # noqa: BLE001
        return None


def _fx_at(fx: pd.Series, month: str) -> float:
    return float(fx[fx.index <= month].iloc[-1])


def _prices_sync(symbols: list[str]) -> dict:
    """Cours bruts (divisions ajustées, dividendes NON réintégrés), cours ajustés et divisions, mois par mois."""
    import yfinance as yf
    df = yf.download(symbols, start=START + "-01", auto_adjust=False, actions=True, progress=False,
                     group_by="ticker", threads=True, timeout=30)
    out = {}
    for s in symbols:
        try:
            sub = df[s] if getattr(df.columns, "nlevels", 1) == 2 else df
        except KeyError:
            continue
        if sub is None or sub["Close"].dropna().empty:
            continue
        splits = sub["Stock Splits"].fillna(0)
        splits = [(d.strftime("%Y-%m-%d"), float(v)) for d, v in splits[splits > 0].items()]
        p, tr = _monthly_last(sub["Close"]), _monthly_last(sub["Adj Close"])
        out[s] = {"p": p, "tr": tr.reindex(p.index), "splits": splits}
    return out


def _yahoo_sync(symbol: str) -> dict:
    import yfinance as yf
    tk = yf.Ticker(symbol)
    res: dict = {}
    try:
        ee = tk.earnings_estimate
        if ee is not None and "+1y" in ee.index:
            r = ee.loc["+1y"]
            res = {"fwd_eps": float(r["avg"]), "fwd_lo": float(r["low"]), "fwd_hi": float(r["high"]),
                   "n_analysts": int(r["numberOfAnalysts"]), "growth": float(r["growth"]),
                   "currency": str(r.get("currency") or "USD")}
            if "0y" in ee.index:
                res["cur_eps"] = float(ee.loc["0y", "avg"])
    except Exception:  # noqa: BLE001
        pass
    try:
        inf = tk.info
        res["trailing_eps"], res["industry"] = inf.get("trailingEps"), inf.get("industry")
    except Exception:  # noqa: BLE001
        pass
    return {k: (None if isinstance(v, float) and not math.isfinite(v) else v) for k, v in res.items()}


async def save_forward(conn, ticker: str, price: float | None, yh: dict) -> None:
    """Photo hebdomadaire du consensus (la seule façon d'en avoir un historique)."""
    if yh.get("fwd_eps") is None:
        return
    last = await conn.fetchval("SELECT max(as_of) FROM nasdaq_forward WHERE ticker=$1", ticker)
    today = date.today()
    if last is None or (today - last).days >= 6:
        await conn.execute(
            """INSERT INTO nasdaq_forward (ticker, as_of, price, fwd_eps, fwd_lo, fwd_hi, n_analysts, cur_eps, growth, currency)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10) ON CONFLICT (ticker, as_of) DO NOTHING""",
            ticker, today, price, yh["fwd_eps"], yh.get("fwd_lo"), yh.get("fwd_hi"), yh.get("n_analysts"),
            yh.get("cur_eps"), yh.get("growth"), yh.get("currency"))


async def _published() -> list[str]:
    async with get_db_session() as conn:
        rd = await conn.fetchval("SELECT max(run_date) FROM nasdaq_indicators")
        return [r["ticker"] for r in await conn.fetch(
            "SELECT ticker FROM nasdaq_indicators WHERE run_date=$1 ORDER BY market_cap DESC NULLS LAST", rd)] if rd else []


async def refresh(tickers: list[str] | None = None) -> dict:
    """Recalcule tout pour les titres publiés : comptes SEC, cours bruts, PER à terme (photo du jour)."""
    if state["running"]:
        return {"status": "already_running"}
    state.update(running=True, error=None, done=0)
    loop = asyncio.get_running_loop()
    try:
        tickers = tickers or await _published()
        state["total"] = len(tickers)
        macro = await loop.run_in_executor(None, _macro_sync)
        async with get_db_session() as conn:
            await conn.execute(
                """INSERT INTO nasdaq_macro (series, payload, updated_at) VALUES ('valeur', $1, now())
                   ON CONFLICT (series) DO UPDATE SET payload=EXCLUDED.payload, updated_at=now()""", macro)
        ciks = await loop.run_in_executor(None, _get_json, "https://www.sec.gov/files/company_tickers.json")
        cik = {v["ticker"].upper(): v["cik_str"] for v in (ciks or {}).values()}
        from app.nasdaq.universe import yf_symbol
        fx_cache: dict = {}
        n_ok = 0
        for i in range(0, len(tickers), 20):
            chunk = tickers[i:i + 20]
            yfs = {t: yf_symbol(t) for t in chunk}
            prices = await loop.run_in_executor(None, _prices_sync, list(yfs.values()))
            for t in chunk:
                note = None
                payload = None
                try:
                    pr = prices.get(yfs[t])
                    c = cik.get(t.upper().replace(".", "-"))
                    facts = await loop.run_in_executor(None, _get_json, f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json") if c else None
                    await asyncio.sleep(0.12)
                    yh = await loop.run_in_executor(None, _yahoo_sync, yfs[t])
                    ycur = yh.get("currency") or "USD"
                    if yh.get("fwd_eps") is not None and ycur != "USD":
                        if ycur not in fx_cache:
                            fx_cache[ycur] = await loop.run_in_executor(None, _fx_monthly, ycur)
                        fxy = fx_cache[ycur]
                        if fxy is not None and len(fxy):
                            rate = float(fxy.iloc[-1])
                            for k in ("fwd_eps", "fwd_lo", "fwd_hi", "cur_eps"):
                                if yh.get(k) is not None:
                                    yh[k] = yh[k] * rate
                            yh["currency"] = "USD"
                    if not pr:
                        note = "cours bruts indisponibles"
                    elif not facts:
                        note = "pas de comptes à la SEC"
                    else:
                        pts, unit = eps_points(facts)
                        ttm = ttm_points(adjust_splits(pts, pr["splits"]))
                        cur = (unit or "USD/shares").split("/")[0]
                        if not ttm:
                            note = "pas de bénéfice par action dans les comptes SEC"
                        else:
                            if cur != "USD":
                                if cur not in fx_cache:
                                    fx_cache[cur] = await loop.run_in_executor(None, _fx_monthly, cur)
                                fx = fx_cache[cur]
                                if fx is None:
                                    note = f"bénéfices en {cur}, change indisponible"
                                    ttm = []
                                else:
                                    ttm = [{**q, "ttm": q["ttm"] * _fx_at(fx, _month(q["end"]))} for q in ttm
                                           if _month(q["end"]) >= fx.index[0]]
                            months = list(pr["p"].index)
                            e = state_by_month(ttm, months)
                            ours = e[-1]
                            ref = yh.get("trailing_eps")
                            ok = eps_check(ours, ref)
                            payload = {"m": months, "p": [float(x) for x in pr["p"].values],
                                       "tr": [None if x != x else float(x) for x in pr["tr"].values], "e": e,
                                       "check": {"ours": ours, "yahoo": ref, "ok": ok, "currency": cur},
                                       "industry": yh.get("industry")}
                            if not ok:
                                note = "bénéfice des 12 derniers mois incohérent avec Yahoo (certificat de dépôt, devise ou élément exceptionnel)"
                    async with get_db_session() as conn:
                        async with conn.transaction():
                            await conn.execute(
                                """INSERT INTO nasdaq_valeur_series (ticker, payload, note, updated_at) VALUES ($1,$2,$3, now())
                                   ON CONFLICT (ticker) DO UPDATE SET payload=EXCLUDED.payload, note=EXCLUDED.note, updated_at=now()""",
                                t, payload, note)
                            await save_forward(conn, t, float(pr["p"].iloc[-1]) if pr else None, yh)
                    n_ok += payload is not None
                except Exception as ex:  # noqa: BLE001 — un titre raté n'arrête pas les autres
                    logger.exception("valeur %s", t)
                    note = f"échec {type(ex).__name__}"
                state["done"] += 1
            del prices
        state["finished_at"] = datetime.now(timezone.utc).isoformat()
        return {"status": "ok", "tickers": len(tickers), "with_data": n_ok}
    except Exception as ex:  # noqa: BLE001
        state["error"] = f"{type(ex).__name__}: {ex}"
        logger.exception("valeur.refresh")
        return {"status": "failed", "error": state["error"]}
    finally:
        state["running"] = False


# ───────────────────────────── lecture ─────────────────────────────

def labels(market: str) -> dict:
    """Ce que les écrans écrivent : devise, référence, inflation, source, périodes possibles."""
    return {k: v for k, v in MARKETS[market].items() if k != "macro"}


async def load(tickers: list[str] | None = None) -> tuple[dict, dict, dict, dict]:
    """→ (inflation et référence PAR MARCHÉ, séries, notes, dernier consensus)."""
    async with get_db_session() as conn:
        mrows = await conn.fetch("SELECT series, payload FROM nasdaq_macro WHERE series = ANY($1::text[])",
                                 [m["macro"] for m in MARKETS.values()])
        rows = await conn.fetch(
            "SELECT ticker, payload, note FROM nasdaq_valeur_series" + (" WHERE ticker = ANY($1::text[])" if tickers else ""),
            *([tickers] if tickers else []))
        fw = await conn.fetch(
            """SELECT DISTINCT ON (ticker) ticker, as_of, fwd_eps, fwd_lo, fwd_hi, n_analysts, growth, currency
               FROM nasdaq_forward ORDER BY ticker, as_of DESC""")
    by_series = {r["series"]: (json.loads(r["payload"]) if isinstance(r["payload"], str) else r["payload"]) for r in mrows}
    macro = {k: by_series.get(m["macro"]) or {} for k, m in MARKETS.items()}
    series = {r["ticker"]: (json.loads(r["payload"]) if isinstance(r["payload"], str) else r["payload"]) for r in rows}
    notes = {r["ticker"]: r["note"] for r in rows}
    fwd = {r["ticker"]: {**dict(r), "as_of": r["as_of"].isoformat()} for r in fw}
    return macro, series, notes, fwd


def _fwd_in(f: dict | None, currency: str) -> dict | None:
    """Un consensus dans une autre devise que le cours donnerait un PER faux du taux de change."""
    if not f or (f.get("currency") or "USD") != currency:
        return None
    return f


async def read_summary(period: str = "10y", market: str = "nasdaq") -> list[dict]:
    macros, series, notes, fwd = await load()
    macro = macros.get(market)
    if not macro:
        return []
    out = []
    for t, payload in select(series, market).items():
        item = {"ticker": t, "note": notes.get(t), "name": (payload or {}).get("name")}
        d = assemble(t, payload, macro) if usable(payload) else None
        if d:
            s = summary(d, _fwd_in(fwd.get(t), MARKETS[market]["currency"]), market)
            s["period"] = s.pop("periods")[period]
            item.update(s)
        out.append(item)
    return out


async def read_one(ticker: str, period: str = "10y") -> dict | None:
    macros, series, notes, fwd = await load([ticker])
    payload = series.get(ticker)
    if payload is None and ticker not in notes:
        return None
    market = market_of(payload)
    macro = macros.get(market)
    item = {"ticker": ticker, "note": notes.get(ticker), "market": market, "name": (payload or {}).get("name"),
            "labels": labels(market), "thresholds": thresholds()}
    d = assemble(ticker, payload, macro) if usable(payload) and macro else None
    if not d:
        return item
    s = summary(d, _fwd_in(fwd.get(ticker), MARKETS[market]["currency"]), market)
    s["period"] = s.pop("periods")[period]
    fl = floor_series(d["e"], d["p"], d["cpi"])
    item.update(s)
    item["series"] = {"m": d["m"], "p": d["p"], **fl}
    item["cumul"] = cumulative(d, period)
    async with get_db_session() as conn:
        item["forward_history"] = [
            {"as_of": r["as_of"].isoformat(), "pe": (r["price"] / r["fwd_eps"]) if r["price"] and r["fwd_eps"] and r["fwd_eps"] > 0 else None,
             "n": r["n_analysts"]}
            for r in await conn.fetch("SELECT as_of, price, fwd_eps, n_analysts FROM nasdaq_forward WHERE ticker=$1 ORDER BY as_of", ticker)]
    return item
