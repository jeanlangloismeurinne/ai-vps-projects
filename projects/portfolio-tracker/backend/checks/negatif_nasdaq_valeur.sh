#!/usr/bin/env bash
# TEST NÉGATIF de `check_nasdaq_valeur.py` — une mutation par règle, et c'est l'assert VISÉ qui rougit.
#
#   bash checks/negatif_nasdaq_valeur.sh
#
# SATISFIABILITÉ mesurée avant toute mutation : 87 ok / 0 FAIL (2026-12-12, scénario de repli).
# ⚠️ LA MUTATION QUI COMPTE est la n°1 : elle remet le défaut du premier essai (divisions d'actions
# ajustées APRÈS l'addition des quatre trimestres), qui allumait « plancher caduc » chez Apple et Nvidia.
set -u
cd "$(dirname "$0")/.." || exit 1

VA="app/nasdaq/valeur.py"
CHECK="checks/check_nasdaq_valeur.py"
NET=none

mutations=(
  "$VA¦            if d > p[\"filed\"] and r > 0:¦            if d > \"2099\" and r > 0:¦exercice 2025 (4 trimestres de part et d'autre de la division du 2024-06-10) = 2,94 \$"
  "$VA¦        if n and y[\"end\"] not in Q:¦        if False:¦T4 de l'exercice 2025 déduit (2,94 − 2,04)"
  "$VA¦        out.append({\"end\": e4[-1], \"avail\": max(Q[e][0] for e in e4), \"ttm\": sum(Q[e][1] for e in e4)})¦        out.append({\"end\": e4[-1], \"avail\": e4[-1], \"ttm\": sum(Q[e][1] for e in e4)})¦disponible au dépôt du 10-K (2025-02-26), pas à la clôture"
  "$VA¦        while j < len(pts) and pts[j][\"avail\"] <= end:¦        while j < len(pts) and pts[j][\"end\"] <= end:¦janvier 2025 ne voit pas encore l'exercice clos le 26"
  "$VA¦        f[\"mult\"] = (p[n] / e1) / (p[i0] / e0)¦        f[\"mult\"] = (p[n] / e0) / (p[i0] / e1)¦cours₁/cours₀ = inflation × bénéfices réels × multiple"
  "$VA¦        f[\"real\"] = (e1 / e0) / f[\"infl\"]¦        f[\"real\"] = e1 / e0¦cours₁/cours₀ = inflation × bénéfices réels × multiple"
  "$VA¦    f[\"total\"] = f[\"price\"] * f[\"div\"]¦    f[\"total\"] = f[\"price\"]¦rendement total = cours × dividendes"
  "$VA¦            out[\"real\"].append(math.log(e[i] / e0) - li)¦            out[\"real\"].append(math.log(e[i] / e0))¦aire empilée : la somme des couches (logs) retombe sur le cours"
  "$VA¦    while i0 < n - 12 and not (e[i0] is not None and e[i0] > 0):¦    while False:¦perte au départ : départ décalé au premier bénéfice"
  "$VA¦    if e0 is None or e1 is None or e0 <= 0 or e1 <= 0:¦    if e0 is None or e1 is None or e0 <= 0:¦perte aujourd'hui : pas de décomposition, et on dit pourquoi"
  "$VA¦    return (e[i] + e[i - 12] + e[i - 24]) / 3¦    return e[i]¦plancher central = moyenne des états à t, t-12, t-24 × multiple des pires jours"
  "$VA¦        out[\"degraded\"].append(bool(a3[i] is not None and (not ok or (best and real[i] < DEGRADED_BELOW * best))))¦        out[\"degraded\"].append(bool(a3[i] is not None and not ok))¦bénéfices divisés par deux : plancher caduc"
  "$VA¦        out[\"degraded\"].append(bool(a3[i] is not None and (not ok or (best and real[i] < DEGRADED_BELOW * best))))¦        out[\"degraded\"].append(bool(a3[i] is not None and (not ok or (best and real[i] <= best)))) ¦état qui progresse : plancher valide"
  "$VA¦    if i < 24 or e[i] is None or e[i - 12] is None or e[i - 24] is None:¦    if e[i] is None or e[i - 12] is None or e[i - 24] is None:¦avant 24 mois d'historique : pas de plancher"
  "$VA¦                        \"pe_lo\": d[\"p\"][n] / fwd[\"fwd_hi\"] if fwd.get(\"fwd_hi\") and fwd[\"fwd_hi\"] > 0 else None,¦                        \"pe_lo\": d[\"p\"][n] / fwd[\"fwd_lo\"] if fwd.get(\"fwd_lo\") and fwd[\"fwd_lo\"] > 0 else None,¦fourchette : l'analyste le plus optimiste donne le PER le plus bas"
  "$VA¦    return bool(payload) and \"m\" in payload and (payload.get(\"check\") or {}).get(\"ok\") is not False¦    return bool(payload) and \"m\" in payload¦contrôle croisé en défaut : analyse masquée"
  "$VA¦OWN_PCT = 5 ¦OWN_PCT = 50 ¦multiple du titre = 5ᵉ centile de ses multiples des 120 mois précédents × 0,8"
  "$VA¦OWN_MARGIN = 0.8 ¦OWN_MARGIN = 1.0 ¦multiple du titre = 5ᵉ centile de ses multiples des 120 mois précédents × 0,8"
  "$VA¦mult[max(0, i - OWN_WINDOW):i] if¦mult[max(0, i - OWN_WINDOW):i + 1] if¦le cours du jour n'entre pas dans son propre plancher"
  "$VA¦mult[max(0, i - OWN_WINDOW):i] if¦mult[max(0, i - OWN_WINDOW):i + 30] if¦rien de l'avenir : changer les cours APRÈS t ne bouge pas le plancher de t"
  "$VA¦elif len(ms) < OWN_MIN:¦elif len(ms) < 1:¦avec 35 multiples précédents : pas de plancher"
  "$VA¦elif len(ms) < OWN_MIN:¦elif len(ms) <= OWN_MIN:¦avec 36 multiples précédents : plancher"
  "$VA¦real[i] >= DEGRADED_BELOW * best¦real[i] >= 0¦mois à état dégradé exclus des multiples : un cours délirant sur un état dégradé ne bouge pas le plancher"
  "$VA¦p[i] / (k * a3[i]) if p[i] else None¦p[i] / a3[i] if p[i] else None¦rapport au plancher = cours / plancher"
  "$VA¦if known < OWN_MIN else¦if known < 0 else¦titre récent (moins de 3 ans de bénéfices) : pas de plancher, raison « titre trop récent »"
  "$VA¦if known < OWN_MIN else¦if known < 10**6 else¦bénéfices en recul sur la plupart des 10 ans (historique long) : pas de plancher, raison « bénéfices en recul »"
  "$VA¦titre trop récent (moins de¦titre jeune (moins de¦titre récent (moins de 3 ans de bénéfices) : pas de plancher, raison « titre trop récent »"
  "$VA¦e[n - 12 * k] * cpi[n] / cpi[n - 12 * k] for k¦e[n - 12 * k] for k¦bénéfice qui ne suit que l'inflation : position = 1 (chaque exercice remis en monnaie d'aujourd'hui)"
  "$VA¦for k in range(10)) / 10¦for k in range(10)) / 9¦bénéfices constants et prix stables : position = 1"
  "$VA¦    if n < 108 or any(¦    if n < 50 or any(¦moins de 10 ans de bénéfices : non affiché, raison dite"
  "$VA¦    if avg <= 0:¦    if avg <= -1e9:¦moyenne de cycle négative : « pas de moyenne de cycle (pertes) »"
  "$VA¦    x = e[n] / avg¦    x = e[n] / avg * 1.1¦bénéfice 12 mois triplé sur le dernier mois seulement : x = 3 / moyenne des 10 exercices"
  "$VA¦OWN_SENS = (0.7, 0.9)¦OWN_SENS = (0.6, 1.0)¦bande = la même règle avec une marge de 0,7 et de 0,9 au lieu de 0,8"
  "$VA¦out[\"mid\"].append(a3[i] * k if k else None)¦out[\"mid\"].append(a3[i] * 15 if k else None)¦plancher central = moyenne des états à t, t-12, t-24 × multiple des pires jours"
  "$VA¦out[\"ghost\"].append(best * cpi[i] * k if best and k else None)¦out[\"ghost\"].append(best * cpi[i] * 0.1 if best and k else None)¦fantôme = meilleur état réel indexé × le même multiple (au-dessus du plancher quand l'état se dégrade)"
  "$VA¦\"ratio\": pe / k if pe and k else None}¦\"ratio\": pe / 15 if pe and k else None}¦rapport au plancher = PER à terme / multiple des pires jours"
  "$VA¦else own[\"why\"][i]))¦else None))¦sans multiple des pires jours : la raison est portée par la série"
  "$VA¦GROWTH_R = 0.05¦GROWTH_R = 0.07¦croissance supposée = 5 % quand le cours est au multiple de revente (20 ÷ 20)"
  "$VA¦EXIT_BOUNDS = (12, 30)¦EXIT_BOUNDS = (12, 1e9)¦multiple de revente borné à 30 (multiple passé 40)"
  "$VA¦EXIT_BOUNDS = (12, 30)¦EXIT_BOUNDS = (0, 30)¦multiple de revente borné à 12 (multiple passé 8)"
  "$VA¦\"alert\": ratio > GROWTH_ALERT}¦\"alert\": ratio < GROWTH_ALERT}¦alerte vraie juste au-dessus de 2,5"
  "$VA¦\"alert\": ratio > GROWTH_ALERT}¦\"alert\": ratio < GROWTH_ALERT}¦alerte fausse juste au-dessous de 2,5"
  "$VA¦** (1 / GROWTH_YEARS) - 1¦** (1 / 12) - 1¦croissance supposée = 5 % quand le cours est au multiple de revente (20 ÷ 20)"
  "$VA¦yrs = (n - first) / 12¦yrs = (n - first - 12) / 12¦croissance livrée = (1,002^12 − 1) par an, depuis le premier mois exploitable (24)"
  "$VA¦ratio = ((1 + implied) / (1 + delivered)) ** GROWTH_YEARS¦ratio = ((1 + implied) / (1 + delivered)) ** 5¦rapport cours / juste valeur = (pe ÷ M) × (1,05 ÷ (1 + livrée))^10"
  "$VA¦GROWTH_MIN_MONTHS = 60¦GROWTH_MIN_MONTHS = 36¦historique de 59 mois : refusé, raison « moins de 5 ans »"
  "$VA¦    if mult[n] is None:¦    if False:¦bénéfices en recul au dernier mois : refusé, raison dite"
  "$VA¦         \"growth\": growth_gap(d[\"e\"], d[\"p\"], d[\"cpi\"], d[\"m\"]),¦         \"growth_off\": growth_gap(d[\"e\"], d[\"p\"], d[\"cpi\"], d[\"m\"]),¦le résumé porte growth même si refusé"
  "$VA¦CYCLE_LOW = 0.6 ¦CYCLE_LOW = 0.8 ¦x = 0,61 : normal (le creux s'arrête à 0,6)"
  "$VA¦CYCLE_HIGH = 3.0 ¦CYCLE_HIGH = 1.5 ¦x = 2,99 : normal (1,5 n'est plus un seuil)"
  "$VA¦\"pic\" if x > CYCLE_HIGH¦\"pic\" if x >= 1¦x = 2,99 : normal (1,5 n'est plus un seuil)"
  "$VA¦zone = \"creux\" if x < CYCLE_LOW¦zone = \"creux\" if x <= 0¦x = 0,59 : creux"
  "$VA¦\"Semiconductors\", \"Semiconductor Equipment¦\"Semiconductor Equipment¦pic dans une branche cyclique (Semiconductors) : cyclical vrai, branche rendue"
  "$VA¦(industry in CYCLICAL_INDUSTRIES) if industry else None¦(industry in CYCLICAL_INDUSTRIES)¦branche inconnue : cyclical None (on ne tranche pas)"
  "$VA¦\"check\": payload.get(\"check\"), \"industry\": payload.get(\"industry\")}¦\"check\": payload.get(\"check\")}¦la branche de la série arrive jusqu'au calcul du cycle (assemble → summary)"
  "$VA¦cycle_position(d[\"e\"], d[\"cpi\"], d.get(\"industry\"))¦cycle_position(d[\"e\"], d[\"cpi\"])¦la branche de la série arrive jusqu'au calcul du cycle (assemble → summary)"
  "$VA¦\"cycle_low\": CYCLE_LOW, \"cycle_high\": CYCLE_HIGH¦\"cycle_low\": 0.8, \"cycle_high\": 1.5¦seuils exposés au schéma = constantes du calcul (0,6 / 3 / 0,9 / 2,5 / 5ᵉ centile × 0,8)"
  "$VA¦BUST_MIN_DROP = 0.15 ¦BUST_MIN_DROP = 0.10 ¦recul de 14 % ignoré"
  "$VA¦BUST_LAG = 6 ¦BUST_LAG = 7 ¦creux + 7 mois : ignoré"
  "$VA¦BUST_LAG = 6 ¦BUST_LAG = 5 ¦creux + 6 mois : retenu"
  "$VA¦ and tri + BUST_LAG <= n:¦:¦creux suivi de moins de 6 mois : pas encore compté"
  "$VA¦\"mult\": min(lows) / e[pki]¦\"mult\": min(lows) / e[tri]¦un retournement de −50 % détecté"
  "$VA¦    re = [e[k] / cpi[k] if¦    re = [e[k] if¦recul RÉEL compté"
  "$VA¦k_mid, k_lo, k_hi = float(np.median(ms)), min(ms), max(ms)¦k_mid, k_lo, k_hi = float(min(ms)), min(ms), max(ms)¦trois retournements, multiple médian 15"
  "$VA¦    if not base[\"cyclical\"]:¦    if False:¦hors branche cyclique, pas de scénario"
  "$VA¦\"socle\": e[n] * (1 - drop)¦\"socle\": e[n]¦plancher = bénéfice actuel × multiple"
  "$VA¦    if e[n] is None or e[n] <= 0 or not p[n]:¦    if e[n] is None or not p[n]:¦bénéfice actuel négatif : pas de scénario"
  "$VA¦\"bust\": bust_floor(¦\"bust_off\": bust_floor(¦le résumé porte bust"
  "$VA¦\"bust_min_drop\": BUST_MIN_DROP, \"bust_lag\": BUST_LAG}¦\"bust_min_drop\": 0.2, \"bust_lag\": BUST_LAG}¦seuils du repli exposés"
)

source "$(dirname "$0")/_negatif.sh"
run_mutations
