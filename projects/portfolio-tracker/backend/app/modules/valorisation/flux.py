"""Des chiffres de M8 à une valeur par action (pur). Voir `contrat.py`.

- La rémunération en actions est un coût : elle est dans les charges et ne revient jamais au flux ; on divise donc par les actions d'AUJOURD'HUI. Compter en plus la dilution la compterait deux fois.
- Les rachats sont neutres : le flux qui les paie est déjà compté.
- Une levée ne crée jamais de valeur : on n'imagine pas vendre des actions plus cher qu'elles ne valent.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any, Mapping

from . import contrat as C

Trio = tuple[float, float, float]
CHAMPS = ("bas", "central", "haut")
COUT = "#couts"


class Impossible(ValueError):
    """Aucune des deux méthodes ne s'applique, ou un chiffre manque : dit en clair."""


@dataclass(frozen=True)
class Ligne:
    cle: tuple[str, ...]
    nom: str
    ventes: tuple[Trio, ...]
    longue: Trio | None                     # croissance de long terme
    fin: Trio | None = None                 # fin de protection, héritée du même produit


@dataclass(frozen=True)
class Produit:
    cle: tuple[str, ...]
    nom: str
    lancement: Trio
    sommet: Trio
    fin: Trio
    chance: Trio
    ventes: Trio                            # au sommet, si approuvé


@dataclass(frozen=True)
class Matiere:
    methode: str
    annees: tuple[Mapping[str, Any], ...]
    lignes: tuple[Ligne, ...]
    produits: tuple[Produit, ...]
    normal: Mapping[str, Trio]
    longues: Mapping[str, Trio]             # croissance de long terme des coûts en montant
    tresorerie: float
    tresorerie_le: str
    fonds_de_roulement: float
    actions: float
    taux: float
    impot_legal: float
    etat_10_ans: float
    cours: float | None
    le: str
    marge_du_metier: float | None = None
    garde: float | None = None              # part de l'écart à la normale gardée chaque ANNÉE
    avant_recherche: Trio | None = None     # marge avant recherche du métier : médiane, quartile haut, symétrique
    manques: tuple[str, ...] = ()


@dataclass(frozen=True)
class Reglage:
    """Un écart au central. `choix` : (objet, variable) → 0 (bas) ou 2 (haut) ; `facteurs` : ligne → multiple de ses ventes dès la deuxième année ; `part` : multiple de tout ce que les
    ventes AJOUTENT à la première année ; `marge` : points de marge perdus dès la deuxième année ; `chances` : ligne → chance imposée ; `chute` : (rang de l'année d'avant, ventes imposées)."""
    choix: Mapping[tuple[Any, str], int] = field(default_factory=dict)
    facteurs: Mapping[tuple[str, ...], float] = field(default_factory=dict)
    part: float = 1.0
    marge: float = 0.0
    chances: Mapping[tuple[str, ...], float] = field(default_factory=dict)
    chute: tuple[int, tuple[float, ...]] | None = None
    recherche_continue: bool = False
    taux: float | None = None


@dataclass(frozen=True)
class Valeur:
    par_action: float
    annees: tuple[Mapping[str, float], ...]  # an, ventes, resultat, impot, flux, actuel
    caisse: float
    plan: float                             # années détaillées, actualisées
    suite: float                            # jusqu'à l'année 10
    apres: float                            # au-delà
    besoin: float
    croissance_finale: float
    par_ligne: Mapping[tuple[str, ...], tuple[float, ...]]


def _t(x: Mapping[str, Any]) -> Trio:
    return tuple(float(x[c]) for c in CHAMPS)  # type: ignore[return-value]


def lire(page: Mapping[str, Any], cours: Mapping[str, Any] | None, comparables: Mapping[str, Any] | None) -> Matiere:
    """La page de M8 en matière à valoriser ; `Impossible` avec la raison sinon."""
    from app.modules.comparables import contrat as Q
    r, plan = C.referentiel(), page.get("plan")
    if not plan:
        raise Impossible("les ventes ou les coûts ne sont pas encore tous estimés")
    tx = C.taux(page.get("monnaie") or "USD")
    if tx is None:
        raise Impossible(f"aucun taux d'actualisation n'est fixé pour la monnaie {page.get('monnaie')}")
    if plan["tresorerie"] is None or not plan["actions"]:
        raise Impossible("la trésorerie ou le nombre d'actions du dernier bilan manque au classeur")
    postes = (*r["charges"], r["impot"], r["investissements"], r["amortissements"])
    absents = [p for p in postes if any(p not in a["couts"] for a in plan["annees"])]
    if absents:
        raise Impossible(f"pas de prévision pour {', '.join(plan['noms'].get(p, p.replace('_', ' ')) for p in absents)}")
    longues = {tuple(j["ligne"]): _t(j["valeurs"][""]) for j in page["tous"] if j["jugement"] == "croissance_de_long_terme" and "" in j["valeurs"]}
    produits, tus = [], []
    for d in page.get("developpement") or ():
        if all(z in d for z in ("annee_de_lancement", "annee_du_pic", "fin_d_exclusivite", "probabilite_de_succes", "ventes_au_pic")):
            produits.append(Produit(tuple(d["ligne"]), d["nom"], _t(d["annee_de_lancement"]), _t(d["annee_du_pic"]), _t(d["fin_d_exclusivite"]), _t(d["probabilite_de_succes"]), _t(d["ventes_au_pic"])))
        else:
            tus.append(d["nom"])
    normal = {p: tuple(t) for p, t in plan["normal"].items()}
    durable = all(p in normal for p in r["charges"])
    if not durable and not produits:
        raise Impossible("les coûts sont prévus en montants, sans niveau normal, et aucun produit à venir n'est chiffré : rien ne dit ce que la société gagnera une fois installée")
    fins: dict[str, Trio] = {}
    for p in produits:
        fins[p.cle[0]] = max(fins.get(p.cle[0], p.fin), p.fin, key=lambda t: t[1])
    lignes = tuple(Ligne(tuple(l["ligne"]), l["nom"], tuple(_t(l["annees"][a["id"]]) if l["annees"].get(a["id"]) else (0.0, 0.0, 0.0) for a in plan["annees"]), longues.get(tuple(l["ligne"])),
                         fins.get(l["ligne"][0])) for l in page["ventes"]["lignes"])
    manques = [f"ventes au sommet non chiffrées, donc absentes de la valeur : {', '.join(tus)}"] if tus else []
    metier, usure, avant = (Q.metier(comparables), Q.usure(), Q.avant_recherche(comparables)) if comparables else (None, None, None)
    if durable:
        if metier is None:
            manques.append("aucune marge du métier (liste de comparables trop courte) : la marge de la dixième année est supposée durer toujours, l'hypothèse la plus généreuse")
        sans = [l.nom for l in lignes if l.longue is None]
        if sans:
            manques.append(f"croissance de long terme non jugée, supposée nulle : {', '.join(sans)}")
        if fins:
            manques.append("une protection qui finit après la dixième année n'est pas retirée : les coûts de recherche, eux, continuent de payer le renouvellement")
    else:
        if avant is None:
            raise Impossible("la marge du métier avant recherche manque (liste de comparables trop courte) : elle dit ce que coûte la vente d'un produit réussi")
        sans = [l.nom for l in lignes if l.fin is None]
        if sans:
            manques.append(f"fin de protection inconnue, arrêtée avec le dernier produit : {', '.join(sans)}")
        chiffres = {p.cle for p in produits}
        depenses = [j["nom"] for j in page["tous"] if j["jugement"] == "depense_de_developpement" and tuple(j["ligne"]) not in chiffres]
        if depenses:
            manques.append(f"une dépense sans vente chiffrée en face est supposée valoir ce qu'elle coûte après la cinquième année : {', '.join(dict.fromkeys(depenses))}")
    premier = date.fromisoformat(plan["annees"][0]["fin"])
    return Matiere(C.ETABLIE if durable else C.PRODUITS, tuple(plan["annees"]), lignes, tuple(produits), normal, {k[1]: t for k, t in longues.items() if k[0] == COUT}, float(plan["tresorerie"]),
                   plan["tresorerie_le"], float(plan["fonds_de_roulement"] or 0.0), float(plan["actions"]), tx["taux"], tx["impot_legal"], tx["etat_10_ans"], float(cours["valeur"]) if cours else None,
                   cours["le"] if cours else plan["tresorerie_le"] or premier.isoformat(), metier.marge if metier else None, usure.garde ** (1 / usure.annees) if usure else None, avant, tuple(manques))


def rampe(an: float, lancement: float, sommet: float, fin: float) -> float:
    """La part du sommet vendue une année donnée : montée régulière, plateau, puis la chute qui suit la fin de protection."""
    if an < lancement:
        return 0.0
    if an <= fin:
        return min(1.0, (an - lancement + 1) / (sommet - lancement + 1)) if sommet > lancement else 1.0
    apres = C.referentiel()["produits"]["apres_la_fin"]
    k = int(an - fin - 1)
    return apres[k] if 0 <= k < len(apres) else 0.0


def _an0(m: Matiere) -> int:
    return int(m.annees[0]["fin"][:4])


def horizon(m: Matiere) -> int:
    r, n = C.referentiel(), len(m.annees)
    if m.methode == C.ETABLIE:
        return n + int(r["au_dela"]["annees_de_convergence"])
    return max(10, int(max(p.fin[2] for p in m.produits)) - _an0(m) + 1 + len(r["produits"]["apres_la_fin"]))


def ventes(m: Matiere, z: Reglage, h: int) -> dict[tuple[str, ...], list[float]]:
    """Les ventes de chaque ligne, vendue ou à venir (chances comprises), sur `h` années."""
    q, an0, garde = z.choix.get, _an0(m), float(C.referentiel()["au_dela"]["garde_de_la_croissance"])
    out: dict[tuple[str, ...], list[float]] = {}
    for l in m.lignes:
        v = [t[q((l.cle, "ventes"), 1)] for t in l.ventes]
        longue = (l.longue or (0.0, 0.0, 0.0))[q((l.cle, "longue"), 1)]
        g = v[-1] / v[-2] - 1 if len(v) > 1 and v[-2] > 0 else longue
        while len(v) < h:
            g = longue + (g - longue) * garde
            v.append(v[-1] * (1 + g))
        if m.methode == C.PRODUITS and l.fin is not None:
            v = [x * rampe(an0 + k, 0, 0, l.fin[q((l.cle, "fin"), 1)]) for k, x in enumerate(v)]
        f = z.facteurs.get(l.cle, 1.0)
        out[l.cle] = [v[0]] + [v[0] + z.part * (x * f - v[0]) for x in v[1:]]
    for p in m.produits:
        chance = z.chances.get(p.cle, p.chance[q((p.cle, "chance"), 1)])
        s = chance * p.ventes[q((p.cle, "ventes"), 1)] * z.facteurs.get(p.cle, 1.0) * z.part
        dates = [t[q((p.cle, nom), 1)] for t, nom in ((p.lancement, "calendrier"), (p.sommet, "calendrier"), (p.fin, "fin"))]
        out[p.cle] = [a + b for a, b in zip(out.get(p.cle, [0.0] * h), (s * rampe(an0 + k, *dates) for k in range(h)))]
    return out


def valoriser(m: Matiere, z: Reglage = Reglage()) -> Valeur:
    r, n, h, an0 = C.referentiel(), len(m.annees), horizon(m), _an0(m)
    tx = m.taux if z.taux is None else z.taux
    durable = m.methode == C.ETABLIE
    par = ventes(m, z, h)
    a_venir = {p.cle for p in m.produits}
    V = [sum(x[k] for x in par.values()) for k in range(h)]
    VD = [sum(x[k] for c, x in par.items() if c in a_venir) for k in range(h)]
    longue = min(r["au_dela"]["croissance_finale_max"], m.etat_10_ans, sum((l.longue or (0.0, 0.0, 0.0))[z.choix.get((l.cle, "longue"), 1)] * par[l.cle][-1] for l in m.lignes) / V[-1] if V[-1] > 0 else 0.0)
    if z.chute:
        i, suite = z.chute
        V = [*V[:i + 1], *suite][:n]
        while len(V) < h:
            V.append(V[-1] * (1 + longue))

    def part(p: str, k: int) -> tuple[str, float]:
        """Le plan, puis en ligne droite vers le niveau normal ; un montant sans niveau normal suit sa croissance de long terme."""
        unite, t = m.annees[min(k, n - 1)]["couts"][p]
        x = t[z.choix.get((COUT, p), 1)]
        if k < n:
            return unite, x
        if p in m.normal and unite == "part":
            return unite, x + (m.normal[p][z.choix.get((COUT, p), 1)] - x) * min(k - n + 1, h - n) / (h - n)
        return unite, x * (1 + m.longues.get(p, (0.0, 0.0, 0.0))[z.choix.get((COUT, f"{p}|longue"), 1)]) ** (k - n + 1) if unite != "part" else x

    def montant(p: str, k: int, v: float) -> float:
        if z.chute and z.chute[0] < k < n and p not in (r["impot"], r["fonds_de_roulement"]):      # une société qui déçoit ne coupe pas ses dépenses le jour même
            k, v = z.chute[0], V[z.chute[0]]
        unite, x = part(p, k)
        return x * v if unite == "part" else x

    bfr_connu = all(r["fonds_de_roulement"] in a["couts"] for a in m.annees)
    dernier_sommet = max((p.sommet[1] for p in m.produits), default=0.0)
    # Ce que coûte la vente d'un produit réussi : le reste de la marge avant recherche du métier.
    cout_de_vente = 1 - m.avant_recherche[z.choix.get(("#metier", "avant_recherche"), 1)] if m.avant_recherche and not durable else 0.0
    bfr, pertes, annees = m.fonds_de_roulement, 0.0, []
    jour, mois = date.fromisoformat(m.le), m.annees[0]["fin"][5:]
    fin_de = lambda an: date(an, int(mois[:2]), int(mois[3:]) if mois != "02-29" else 28)  # noqa: E731
    for k in range(h):
        entame = float(m.annees[0]["part_a_courir"]) if k == 0 else 1.0
        net = 0.0
        if durable:
            charges = sum(montant(p, k, V[k]) for p in r["charges"])
            net = montant(r["investissements"], k, V[k]) - montant(r["amortissements"], k, V[k])
        elif k < n:
            charges = (montant(r["cout_des_ventes"], k, V[k] - VD[k]) + montant(r["frais"], k, V[k]) + montant(r["recherche"], k, V[k]) + cout_de_vente * VD[k])
            net = montant(r["investissements"], k, V[k]) - montant(r["amortissements"], k, V[k])
        else:
            structure = montant(r["cout_des_ventes"], k, V[k]) + montant(r["frais"], k, V[k])
            charges = max(structure, cout_de_vente * V[k]) if an0 + k <= dernier_sommet else cout_de_vente * V[k]
            charges += montant(r["recherche"], k, V[k]) if z.recherche_continue and V[k] > 0 else 0.0
        resultat = V[k] - charges - (z.marge * V[k] if k else 0.0)
        unite, t = part(r["impot"], k)
        if unite == "part":
            impot = max(resultat, 0.0) * t
        else:
            pertes += max(-resultat * entame, 0.0)
            employe = min(max(resultat, 0.0), pertes)
            pertes -= employe
            impot = max(t if k < n else 0.0, (max(resultat, 0.0) - employe) * m.impot_legal)
        niveau = montant(r["fonds_de_roulement"], k, V[k]) if bfr_connu and (durable or k < n) else bfr
        flux = (resultat - impot - net - (niveau - bfr)) * entame
        bfr = niveau
        debut = date.fromisoformat(m.tresorerie_le) if k == 0 and m.tresorerie_le else fin_de(an0 + k - 1)
        quand = max(0.0, ((debut - jour).days + (fin_de(an0 + k) - jour).days) / 2 / 365)
        annees.append({"an": an0 + k, "ventes": V[k], "resultat": resultat, "impot": impot, "flux": flux, "quand": quand, "actuel": flux / (1 + tx) ** quand})
    finale = _au_dela(m, annees[-1], V[-1], part, longue, tx, r) if durable else 0.0
    besoin, quand_, solde = 0.0, 0.0, m.tresorerie
    for k, a in enumerate(annees[:10]):
        solde += a["flux"]
        manque = max(-(annees[k + 1]["flux"] if k + 1 < len(annees) else 0.0), 0.0) - solde
        if manque > besoin:
            quand_ = quand_ or a["quand"]
            besoin = manque
    total = m.tresorerie + sum(a["actuel"] for a in annees) + finale
    par_action = total / m.actions
    if besoin and m.cours and par_action > m.cours:                                # lever sous la valeur coûte ; au-dessus, on ne le compte pas comme un gain
        leve = besoin / (1 + tx) ** quand_
        par_action = (total + leve) / (m.actions + leve / m.cours)
    return Valeur(par_action, tuple(annees), m.tresorerie, sum(a["actuel"] for a in annees[:n]), sum(a["actuel"] for a in annees[n:10]), sum(a["actuel"] for a in annees[10:]) + finale, besoin,
                  longue if durable else 0.0, {c: tuple(x) for c, x in par.items()})


def _au_dela(m: Matiere, a: Mapping[str, float], v: float, part: Any, g: float, tx: float, r: Mapping[str, Any]) -> float:
    """Après la dernière année : la marge du métier dure ; ce qui la dépasse s'use au rythme mesuré par « Comparables ». Un investissement ne tombe jamais sous le remplacement."""
    k = len(m.annees) + int(r["au_dela"]["annees_de_convergence"]) - 1
    if v <= 0:
        return 0.0
    en_part = lambda p: (lambda u, x: x if u == "part" else x / v)(*part(p, k))  # noqa: E731
    marge = a["resultat"] / v
    unite, t = part(r["impot"], k)
    impot = t if unite == "part" else m.impot_legal
    s_use = m.marge_du_metier is not None and m.garde is not None and en_part(r["recherche"]) >= float(r["au_dela"]["recherche_min"])
    normale = min(marge, m.marge_du_metier) if s_use else marge  # type: ignore[type-var]
    net = max(en_part(r["investissements"]) - en_part(r["amortissements"]), 0.0)
    bfr = en_part(r["fonds_de_roulement"]) if all(r["fonds_de_roulement"] in x["couts"] for x in m.annees) else 0.0
    dure = ((v * normale * (1 - (impot if normale > 0 else 0.0)) - v * net) * (1 + g) - bfr * v * g) / (tx - g)
    exces = 0.0
    if s_use and marge > normale:
        ge = (1 + g) * m.garde - 1  # type: ignore[operator]
        exces = v * (marge - normale) * (1 - impot) * (1 + ge) / (tx - ge)
    return (dure + exces) / (1 + tx) ** a["quand"]


def avec(m: Matiere, **k: Any) -> Matiere:
    return replace(m, **k)
