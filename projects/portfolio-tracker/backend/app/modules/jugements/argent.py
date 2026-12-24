"""L'argent : le plan se finance-t-il, et la dilution retenue est-elle la sienne ? (pur). Voir `contrat.py`.

Le scénario « bas » garde les coûts prévus : une part des ventes suit les ventes, un montant reste ce qu'il est. C'est le côté prudent :
une société qui déçoit ne coupe pas ses dépenses le jour même.
"""
from __future__ import annotations

from . import contrat as C

_I = {C.BAS: 0, C.CENTRAL: 1}


def _montant(a: C.Annee, poste: str, ventes: float) -> float | None:
    x = a.couts.get(poste)
    if x is None:
        return None
    unite, trio = x
    return trio[1] * ventes if unite == "part" else trio[1]


def _flux(plan: C.Plan, scenario: str, r: dict) -> tuple[list[float], list[str]]:
    flux, manques, avant = [], [], plan.fonds_de_roulement
    for a in plan.annees:
        v = a.ventes[_I[scenario]]
        ch = {p: _montant(a, p, v) for p in (*r["charges"], r["investissements"], *r["sans_sortie_d_argent"])}
        absents = [p for p, m in ch.items() if m is None]
        if absents:
            return [], [f"{a.id} : pas de prévision pour {', '.join(p.replace('_', ' ') for p in absents)}"]
        resultat = v - sum(ch[p] for p in r["charges"])
        unite, taux = a.couts.get(r["impot"], ("montant", (0.0, 0.0, 0.0)))
        impot = max(resultat, 0.0) * taux[1] if unite == "part" else taux[1]
        f = resultat - impot - ch[r["investissements"]] + sum(ch[p] for p in r["sans_sortie_d_argent"])
        niveau = _montant(a, r["fonds_de_roulement"], v)
        if niveau is not None and avant is not None:
            f -= niveau - avant
        avant = niveau if niveau is not None else avant
        flux.append(f * a.part_a_courir)
    return flux, manques


def _chemin(plan: C.Plan, scenario: str, r: dict) -> tuple[C.Chemin | None, list[str]]:
    flux, manques = _flux(plan, scenario, r)
    if manques or plan.tresorerie is None:
        return None, manques
    solde, soldes, besoin, quand = plan.tresorerie, [], 0.0, ""
    for i, (a, f) in enumerate(zip(plan.annees, flux)):
        solde += f
        soldes.append(solde)
        suivant = flux[i + 1] if i + 1 < len(flux) else f / (a.part_a_courir or 1.0)
        manque = max(-suivant, 0.0) * r["mois_de_reserve"] / 12 - solde
        if manque > besoin:
            besoin, quand = manque, quand or a.id
    return C.Chemin(scenario, tuple(flux), tuple(soldes), besoin, quand), []


def _md(x: float, m: str) -> str:
    dit = f"{x / 1e9:,.{0 if abs(x) >= 1e11 else 2}f} Md{m}" if abs(x) >= 1e9 else f"{x / 1e6:,.0f} M{m}"
    return dit.replace(",", " ").replace(".", ",")


def _an(plan: C.Plan, i: str) -> str:
    return next((a.fin[:7] for a in plan.annees if a.id == i), i)


def argent(plan: C.Plan, cours: C.Cours | None) -> C.Argent:
    r = C.referentiel()["argent"]
    manques = [] if plan.tresorerie is not None else ["la trésorerie du dernier bilan n'est pas au classeur"]
    chemins = []
    for s in (C.CENTRAL, C.BAS):
        ch, m = _chemin(plan, s, r)
        manques += [x for x in m if x not in manques]
        if ch is not None:
            chemins.append(ch)
    if len(chemins) < 2:
        return C.Argent((), (), tuple(manques))
    central, bas = chemins
    js = []
    cles = tuple(a.id for a in plan.annees)
    vu = {a.id: a.dilution for a in plan.annees if a.dilution}
    if len(vu) < len(cles):
        manques.append("la dilution n'est pas jugée sur toutes les années")
    elif not cours or not plan.actions:
        manques.append("sans cours daté ni nombre d'actions, un besoin d'argent ne se traduit pas en actions nouvelles")
    else:
        js += _dilution(plan, cours, central, bas, vu, r) + _sans_emploi(plan, cours, central, vu, r)
    if bas.besoin and not central.besoin:
        js.append(C.Jugement("argent", C.CONSTAT, ("#societe", "actions"), "dilution_nette", cles, "plus de dilution",
                             f"au central le plan se finance seul ; si les ventes sont au bas, il manque {_md(bas.besoin, plan.monnaie)} dès {_an(plan, bas.annee_du_besoin)}",
                             vu=vu, condition="ventes au bas de la fourchette sur toutes les lignes",
                             changerait="des dépenses coupées dès la première déception, ou un financement déjà signé"))
    return C.Argent((central, bas), tuple(js), tuple(manques))


def _dilution(plan: C.Plan, cours: C.Cours, central: C.Chemin, bas: C.Chemin, vu: dict, r: dict) -> list[C.Jugement]:
    """Les actions que le plan demande d'émettre : celles des salariés, et la levée l'année où elle est nécessaire, au dernier cours. Une
    société qui rachète ses actions a choisi son emploi de l'argent : le plan ne dit pas combien, il n'objecte pas."""
    if sum(t[1] for t in vu.values()) <= 0:
        return []
    capital = cours.valeur * plan.actions
    demande, propose = {}, {}
    for a in plan.annees:
        salaries = (_montant(a, r["actions_aux_salaries"], a.ventes[1]) or 0.0) / capital
        leve = {ch.scenario: ch.besoin / capital if ch.annee_du_besoin == a.id else 0.0 for ch in (central, bas)}
        demande[a.id] = salaries + leve[C.CENTRAL]
        propose[a.id] = (min(salaries, demande[a.id]), demande[a.id], salaries + max(leve.values()))
    n = len(vu)
    ecart = sum(t[1] for t in vu.values()) / n - sum(demande.values()) / n
    if abs(ecart) < float(r["ecart_de_dilution"]):
        return []
    dit = (f"le plan se finance seul au central ({_md(central.tresorerie[-1], plan.monnaie)} en caisse la dernière année)" if not central.besoin
           else f"le plan demande {_md(central.besoin, plan.monnaie)} dès {_an(plan, central.annee_du_besoin)}")
    return [C.Jugement("argent", C.OBJECTION, ("#societe", "actions"), "dilution_nette", tuple(vu), "moins de dilution" if ecart > 0 else "plus de dilution",
                       f"{dit} ; avec les actions des salariés, il demande {100 * sum(demande.values()) / n:.1f} % d'actions nouvelles par an, l'enquête en retient "
                       f"{100 * sum(t[1] for t in vu.values()) / n:.1f} % (cours de {cours.valeur:g} {plan.monnaie} le {cours.le})", vu=vu, propose=propose,
                       changerait="une acquisition, une levée de précaution à un cours élevé, ou des dépenses au-dessus du plan"
                                  + (f" ; ces totaux ne comptent pas {', '.join(plan.hors_du_plan)}" if plan.hors_du_plan else ""))]


def _sans_emploi(plan: C.Plan, cours: C.Cours, central: C.Chemin, vu: dict, r: dict) -> list[C.Jugement]:
    """L'argent que le plan accumule et que rien n'emploie. Constaté le 2026-12-24 : la moitié de la valeur en bourse d'une société s'entassait en cinq ans, sans un mot. Le
    plan ne dit pas ce que la direction en fera : un constat, jamais une proposition. Les rachats retenus se comptent au dernier cours, bruts des actions des salariés."""
    capital = cours.valeur * plan.actions
    rachats = sum(max(0.0, (_montant(a, r["actions_aux_salaries"], a.ventes[1]) or 0.0) - vu[a.id][1] * capital) * a.part_a_courir for a in plan.annees if vu[a.id][1] < 0)
    gagne = sum(central.flux)                # la caisse d'aujourd'hui est déjà connue de tous : seul compte ce que le plan ajoute
    reste = gagne - rachats
    if central.besoin or reste < float(r["argent_sans_emploi"]) * capital:
        return []
    m = plan.monnaie
    return [C.Jugement("argent", C.CONSTAT, ("#societe", "actions"), "dilution_nette", tuple(vu), "de l'argent sans emploi",
                       f"au central, le plan fait entrer {_md(gagne, m)} d'ici {plan.annees[-1].fin[:7]} ; les rachats d'actions retenus en emploient {_md(rachats, m)} au dernier cours. Le reste, {_md(reste, m)}, "
                       f"fait {100 * reste / capital:.0f} % de la valeur en bourse d'aujourd'hui et n'a pas d'emploi : ou il revient aux actionnaires et il faut le compter, ou les ventes et les marges prévues sont trop hautes",
                       vu=vu, changerait="un programme de rachats, un dividende ou une acquisition annoncés à cette échelle")]
