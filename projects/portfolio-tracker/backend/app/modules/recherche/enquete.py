"""L'enquête sur une ligne : ce qu'on sait d'elle (comptes, base, carnet) mis en forme pour le calcul (pur).

*Ce que ferait un vrai fonds* : avant d'écrire une formule, l'analyste pose sur la table les ventes publiées de la ligne,
leur croissance, puis ses notes. Les comptes viennent du classeur (M7), les notes du carnet ; le calcul est au module `calcul`.
"""
from __future__ import annotations

import re
import statistics
from dataclasses import replace
from datetime import date, timedelta
from typing import Any, Sequence

from app.modules.calcul import contrat as CA
from app.modules.carnet import contrat as CN
from app.modules.classeur import contrat as m7
from app.modules.ordres import contrat as O

from .coeur import referentiel
from .dossier import _nom

VENTES = "chiffre_affaires_de_la_ligne"
FLUX = (("$", 1), ("an", -1))


def signe(k: m7.Classeur) -> str:
    """Le signe de la monnaie dans laquelle la société tient ses comptes."""
    return CN.signe(k.monnaie)


def acquis(k: m7.Classeur, ligne: tuple[str, str], fin: str) -> tuple[float, str] | None:
    """Ce que la ligne a DÉJÀ vendu dans les douze mois clos `fin`, et jusqu'à quand : les périodes publiées bout à bout depuis le
    début de la fenêtre. None si rien n'y est publié."""
    pub = {c.id: c for c in k.colonnes_publiees() if c.debut and c.fin}
    xs = [(pub[x.colonne], x.central) for x in k.cases if x.ligne == tuple(ligne) and x.variable == VENTES and x.colonne in pub and x.central is not None]
    return bout_a_bout(xs, fin)


def bout_a_bout(xs: Sequence[tuple[Any, float]], fin: str) -> tuple[float, str] | None:
    """Les périodes publiées qui se suivent depuis le début des douze mois clos `fin` : leur somme, et jusqu'à quand."""
    debut = (date.fromisoformat(fin) - timedelta(days=364)).isoformat()
    total, ou = 0.0, date.fromisoformat(debut)
    while True:
        suite = [(c, v) for c, v in xs if abs((date.fromisoformat(c.debut) - ou).days) <= 7 and c.fin < fin]
        if not suite:
            break
        c, v = max(suite, key=lambda z: z[0].fin)
        total, ou = total + v, date.fromisoformat(c.fin) + timedelta(days=1)
    dernier = (ou - timedelta(days=1)).isoformat()
    return (total, dernier) if dernier > debut else None


def reste(q: CA.Question, deja: tuple[float, str]) -> CA.Question:
    """La question d'une année entamée : seulement les jours qui restent, au rythme annuel."""
    debut = (date.fromisoformat(deja[1]) + timedelta(days=1)).isoformat()
    return CA.Question(f"{q.texte} ATTENTION : l'année est entamée. Les ventes du {q.debut} au {deja[1]} sont publiées ({_md(deja[0])} {q.monnaie}) et déjà comptées. Estimez "
                       f"SEULEMENT la période qui reste, du {debut} au {q.fin}, exprimée au rythme annuel ; cette période est désormais la fenêtre.", q.dimension, debut, q.fin, monnaie=q.monnaie)


def total(trio: tuple[float, float, float], q: CA.Question, deja: tuple[float, str] | None) -> tuple[float, float, float]:
    """L'année entière : ce qui est publié, plus le reste au rythme estimé."""
    if deja is None:
        return trio
    j = _jours(q.debut, q.fin) / 365.25
    b, c, h = (deja[0] + v * j for v in trio)
    return b, c, h


def bornes_du_reste(bs: tuple[O.Borne, ...], q: CA.Question, deja: tuple[float, str] | None) -> tuple[O.Borne, ...]:
    """Les mêmes bornes, une fois ôté ce qui est publié, au rythme annuel du reste ; une borne déjà dépassée par le publié est périmée."""
    if deja is None:
        return bs
    j = _jours(q.debut, q.fin) / 365.25
    return tuple(replace(b, valeur=(b.valeur - deja[0]) / j) for b in bs if b.valeur > deja[0])


def question(k: m7.Classeur, ligne: tuple[str, str], fin: str, *, raison_sociale: str, le: str, suppose_approuve: bool = False) -> CA.Question:
    """Le chiffre d'affaires d'une ligne sur les douze mois clos `fin`."""
    lg = k.ligne(ligne)
    if lg is None:
        raise ValueError(f"ligne absente du classeur : {ligne}")
    f = date.fromisoformat(fin)
    debut = (f - timedelta(days=364)).isoformat()
    ou = f" (dans {_nom(k, lg.parent)})" if lg.parent else ""
    milieu = f - timedelta(days=183)
    texte = (f"Chiffre d'affaires de {raison_sociale} sur la ligne « {lg.nom} »{ou}, pour les douze mois clos le {fin}, en {signe(k)} par an. Nous sommes le {le}. "
             f"La fenêtre va du {debut} au {fin} ; son milieu est le {milieu}. L'année civile {milieu.year} convient pour cette fenêtre, l'année civile "
             f"{milieu.year - 1} pour « l'année en cours ».")
    if suppose_approuve:
        texte += (" Ce produit n'est PAS encore vendu pour cet usage : SUPPOSEZ-le approuvé et au plus haut de ses ventes. Sa probabilité d'arriver est comptée ailleurs : n'en tenez "
                  "aucun compte ici. Les ventes déjà faites pour un autre usage ne sont pas les siennes ; le prix et la durée de traitement connus pour cet autre usage peuvent servir, avec leur écart.")
    pubs = sorted((x for x in k.colonnes_publiees() if x.genre == "trimestre"), key=lambda x: x.fin)
    if pubs:
        a, b = date.fromisoformat(pubs[-1].debut), date.fromisoformat(pubs[-1].fin)
        texte += (f" Le dernier trimestre publié va du {a} au {b} : son milieu précède celui de la fenêtre de {(milieu - (a + (b - a) / 2)).days / 91.3:.1f} "
                  "trimestres. Une évolution se juge sur cette distance.")
    else:
        texte += f" Son milieu est à {(milieu - date.fromisoformat(le)).days / 30.4:.0f} mois d'aujourd'hui."
    return CA.Question(texte, FLUX, debut, fin, CA.AU_PIC if suppose_approuve else "", monnaie=signe(k), segment="".join(re.findall(r"\[([^\]]+)\]", lg.nom)[-1:]))


def _ventes(k: m7.Classeur, ligne: tuple[str, str]) -> tuple[list[tuple[m7.Colonne, float]], bool]:
    """Les ventes publiées de la ligne, période par période ; vrai si elle vient de naître (la première période de vente ne dit
    pas son rythme : sa durée réelle n'est pas aux comptes)."""
    pub = {c.id: c for c in k.colonnes_publiees() if c.debut and c.fin}
    xs = sorted(((pub[x.colonne], x.central) for x in k.cases if x.ligne == ligne and x.variable == VENTES and x.colonne in pub
                 and x.central is not None), key=lambda z: (z[0].fin, z[0].debut))
    out, naissance = [], False
    for c, v in xs:
        avant = [w for d, w in xs if d.fin < c.debut]
        if v and avant and not any(avant):
            naissance = True
        elif v:
            out.append((c, v))
    return out, naissance


def sans_ventes_publiees(k: m7.Classeur, ligne: tuple[str, str]) -> bool:
    """Ni ventes publiées, ni naissance récente : la ligne vend, mais la société ne la chiffre pas — sa base s'établit."""
    ventes, naissance = _ventes(k, ligne)
    return not ventes and not naissance


def dit_un_prix(f: CN.Fait) -> bool:
    """Le prix par client d'un produit, ou la remise qui en est retirée."""
    d = dict(f.dimension)
    return d.get("$") == 1 and d.get("unite") == -1 or f.genre_d_unite == "part" and bool(re.search(r"\bremise|\brabais|\bristourne|gross.to.net|brut.{0,6}net", f.quoi, re.I))


def vendue(k: m7.Classeur, ligne: tuple[str, str]) -> bool:
    """La ligne a des ventes publiées, ne serait-ce que d'un lancement."""
    return any(x.ligne == tuple(ligne) and x.variable == VENTES and x.central for x in k.cases)


def _jours(debut: str, fin: str) -> int:
    return (date.fromisoformat(fin) - date.fromisoformat(debut)).days + 1


def _annuel(v: float, debut: str, fin: str) -> float:
    return v * 365.25 / _jours(debut, fin)


def _md(x: float) -> str:
    a = abs(x)
    return f"{x / 1e9:,.2f} Md" if a >= 1e9 else f"{x / 1e6:,.2f} M" if a >= 1e6 else f"{x:,.4g}"


def _publie(v: float, debut: str, fin: str, monnaie: str = "$") -> str:
    return f"publié : {_md(v)} {monnaie} sur {_jours(debut, fin)} jours, ramené à l'année par le code"


def _annee_en_cours(ventes: list[tuple[m7.Colonne, float]], annee: int) -> tuple[float, str] | None:
    """Les ventes d'une année civile par les trimestres publiés, chacun pour ses jours ; la fin d'année au dernier rythme. Rend
    le rythme annuel et le premier jour couvert (un exercice décalé commence rarement un 1er janvier)."""
    a, b = date(annee, 1, 1), date(annee, 12, 31)
    jours, somme, dernier, premier = 0, 0.0, None, b
    for c, v in ventes:
        if c.genre != "trimestre":
            continue
        d, f, r = date.fromisoformat(c.debut), date.fromisoformat(c.fin), _annuel(v, c.debut, c.fin)
        n = (min(f, b) - max(d, a)).days + 1
        if n > 0:
            jours, somme, premier = jours + n, somme + n * r, min(premier, max(d, a))
        dernier = (f, r)
    if dernier is None or not jours:
        return None
    reste = (b - max(dernier[0], a - timedelta(days=1))).days
    if reste > 0:
        jours, somme = jours + reste, somme + reste * dernier[1]
    return (somme / jours, premier.isoformat()) if jours >= int(referentiel()["enquete"]["jours_d_une_annee"]) else None


def _brut(publie: str, dollars: bool) -> str:
    """Ce qui a été publié, quand le code l'a ramené à l'année : le nombre et ses jours restent sous les yeux."""
    m = re.match(r"([-\d.e+]+)(?: à ([-\d.e+]+))? (\S+) sur ([\d.]+) jours(.*)", publie)
    if not m:
        return ""
    v = (float(m[1]) + float(m[2] or m[1])) / 2
    return f" ; publié : {_md(v)} {m[3].split('/')[0] if dollars else 'unités'} sur {float(m[4]):g} jours, ramené à l'année par le code{m[5]}"


def _a_montrer(faits: Sequence[Any], n: int) -> list[Any]:
    """Les faits montrés, les plus récents d'abord. Un carnet trop gros pour être montré garde d'abord ce sur quoi un calcul se pose — des clients par an, un prix
    par client, des ventes — puis le plus récent (constaté sur RVMD : 19 000 malades traités par an, coupés au profit de l'âge médian d'un essai)."""
    if len(faits) <= n:
        return list(faits)

    def pose(x: Any) -> bool:
        d = dict(x.fait.dimension)
        return d in ({"unite": 1, "an": -1}, {"$": 1, "an": -1}) or d.get("$") == 1 and d.get("unite") == -1
    gardes = [i for i, x in enumerate(faits) if pose(x)][:n]
    gardes += [i for i in range(len(faits)) if i not in set(gardes)][:n - len(gardes)]
    return [faits[i] for i in sorted(gardes)]


def grandeurs(k: m7.Classeur, carnet: CN.CarnetLu, base: CN.Base | None, ligne: tuple[str, str], *, le: str) -> tuple[CA.Grandeur, ...]:
    """Ce qu'on sait de la ligne : ses ventes publiées (la plus récente est le point de départ), à défaut sa base ; leurs
    croissances ; l'année en cours ; puis les faits du carnet, les contredits marqués, les prévisions de ses ventes à part."""
    ventes, naissance = _ventes(k, ligne)
    trimestres = [(c, v) for c, v in ventes if c.genre == "trimestre"]
    out: list[CA.Grandeur] = []

    def ajoute(quoi: str, b: float, c: float, h: float, dim: Any, **kw: Any) -> None:
        out.append(CA.Grandeur(f"F{len(out) + 1}", quoi, b, c, h, tuple(dim), **kw))
    comptes = "comptes de la société (classeur)"
    depart = max(trimestres or ventes, key=lambda z: z[0].fin, default=None)
    for c, v in ventes:
        r = _annuel(v, c.debut, c.fin)
        ajoute(f"ventes de la ligne du {c.debut} au {c.fin} — {_publie(v, c.debut, c.fin, signe(k))}", r, r, r, FLUX, debut=c.debut, fin=c.fin, origine=comptes, source=CA.COMPTES,
               depart=depart is not None and c.id == depart[0].id)
    if depart is None and base is not None and not naissance:   # une ligne qui vient de naître n'a pas de rythme de départ
        v = base.central * _jours(base.debut, base.fin) / 365.25
        ajoute(f"BASE DE LA LIGNE, du {base.debut} au {base.fin} : ce que la ligne exacte a vendu — {_publie(v, base.debut, base.fin, signe(k))}", base.bas, base.central,
               base.haut, FLUX, debut=base.debut, fin=base.fin, origine=f"établie une fois au carnet : {base.motif}", depart=True, source=CA.BASE,
               cles=(*base.contient, *(c for c, _ in base.retranche)))
    for (c0, v0), (c1, v1) in zip(trimestres, trimestres[1:]):
        if 0 <= (date.fromisoformat(c1.debut) - date.fromisoformat(c0.fin)).days <= 7:
            g = _annuel(v1, c1.debut, c1.fin) / _annuel(v0, c0.debut, c0.fin) - 1
            ajoute(f"croissance des ventes de la ligne d'un trimestre sur l'autre, trimestre clos le {c1.fin}, calculée par le code", g, g, g, (),
                   unite="croissance", debut=c1.debut, fin=c1.fin, origine=comptes, source=CA.COMPTES)
    an = date.fromisoformat(le).year
    x = _annee_en_cours(ventes, an)
    if x is not None:
        ajoute(f"ventes de la ligne exacte sur l'année {an} (du {x[1]} au {an}-12-31), fin d'année au rythme du dernier trimestre publié", x[0], x[0], x[0],
               FLUX, debut=x[1], fin=f"{an}-12-31", origine="calculé par le code sur les comptes publiés",
               source=CA.CALCULE)
    contredits: dict[int, set[int]] = {}
    for z in carnet.contradictions:
        contredits.setdefault(z.a, set()).add(z.b)
        contredits.setdefault(z.b, set()).add(z.a)
    for y in _a_montrer(carnet.faits, int(referentiel()["enquete"]["faits_max"])):
        f = y.fait
        p = f.preuve
        dim = dict(f.dimension)
        if f.portee == CN.MONDE and (dim.get("unite", 0) > 0 or dim.get("$", 0) > 0 and "unite" not in dim):
            dim["marche"] = 1              # tout le marché : ce n'est pas ce que la société vend
        ajoute((f"[CONTREDIT par un autre fait du carnet] " if y.rang in contredits else "")
               + f"{f.quoi} — {f.perimetre} — {f.periode or (f.debut + ' au ' + f.fin if f.fin else 'sans période')}{' (PRÉVU)' if f.statut == CN.PREVU else ''}"
               + _brut(f.publie, "$" in dim), f.bas, f.central, f.haut, sorted(dim.items()),
               unite=f.genre_d_unite if f.genre_d_unite in ("part", "croissance", "ratio") else "", debut=f.debut, fin=f.fin,
               genre=CA.PREVISION if f.prevoit_ses_ventes else CA.FAIT, cles=(f.cle,), propre=f.portee == CN.SOCIETE and f.genre_d_unite == "part",
               origine=f"{p.rang}{' ' + p.publieur if p.publieur else ''} {p.publie_le} « {p.phrase[:240]} »"
                       + (f" ; confirmé par {len(y.confirmations)} autre(s) source(s)" if y.confirmations else ""))
    return tuple(out)


def bornes(k: m7.Classeur, carnet: CN.CarnetLu, ligne: tuple[str, str], colonne: str, fin: str, *, au_pic: bool = False) -> tuple[O.Borne, ...]:
    """Ce qu'on sait déjà du résultat : le consensus de toute la société (plafond), et la médiane des prévisions de tiers
    pour cette ligne exacte et cette année (repère)."""
    out = []
    if au_pic:                             # ce qu'un tiers attend au pic de TOUT le produit ou de toute la société : une seule ligne ne le dépasse pas
        pics = [x.fait for x in carnet.faits if x.fait.prevoit_ses_ventes and dict(x.fait.dimension).get("$") == 1 and "unite" not in dict(x.fait.dimension)
                and re.search(r"\bpic\b|\bpeak\b", f"{x.fait.quoi} {x.fait.perimetre} {x.fait.preuve.phrase}", re.I)]
        if pics:
            h = max(pics, key=lambda f: f.haut)
            out.append(O.Borne(f"ventes au pic, toutes indications, prévues par {h.preuve.publieur or 'un tiers'}", h.haut, O.PLAFOND, ferme=True))
    r = referentiel()["repere"]
    c = k.case(tuple(r["ligne"]), str(r["consensus"]), colonne)
    if c is not None and c.haut:
        out.append(O.Borne(f"consensus des analystes pour toute la société, {colonne}", c.haut, O.PLAFOND, ferme=True))
        pubs = sorted((x for x in k.colonnes_publiees() if x.genre == "trimestre"), key=lambda x: x.fin)
        lu = k.case(ligne, VENTES, pubs[-1].id) if pubs else None
        tot = next((x.total for x in k.raccords if x.colonne == pubs[-1].id), None) if pubs else None
        if lu is not None and lu.central and tot and c.central:
            out.append(O.Borne(f"consensus × poids actuel de la ligne ({100 * lu.central / tot:.0f} %)", c.central * lu.central / tot, O.REPERE))
    milieu = (date.fromisoformat(fin) - timedelta(days=183)).isoformat()
    # Une ligne ne vend pas plus que ses clients ne dépensent : le plus gros budget publié pour cette ligne exacte et cette date (constaté : ACIE à 757 Md$, le capex de ses clients prévu à 189).
    budgets = [x.fait for x in carnet.faits if x.fait.portee == CN.MONDE and x.fait.dimension == FLUX and x.fait.lignes == (tuple(ligne),) and x.fait.debut <= milieu <= x.fait.fin and x.fait.debut]
    vend = max((_annuel(v, c.debut, c.fin) for c, v in _ventes(k, tuple(ligne))[0][-1:]), default=max((x.central for x in k.cases if x.ligne == tuple(ligne) and x.variable == VENTES and x.central), default=0.0))
    budgets = [f for f in budgets if f.haut > vend / 10]      # le plafond de dépense d'UN malade n'est pas le budget des clients
    if budgets and not au_pic:
        g = max(budgets, key=lambda f: f.haut)
        out.append(O.Borne(f"plus gros budget de ses clients connu pour cette date ({g.quoi[:110]})", g.haut, O.PLAFOND))
    annee = milieu[:4]
    tiers = [x.fait for x in carnet.faits if x.fait.prevoit_ses_ventes and x.fait.dimension == FLUX and x.fait.lignes == (tuple(ligne),)
             and x.fait.fin[:4] == annee]
    if tiers:
        noms = ", ".join(sorted({f.preuve.publieur or f.preuve.adresse[:40] for f in tiers}))
        out.append(O.Borne(f"médiane de {len(tiers)} prévision(s) de tiers pour cette ligne ({noms[:100]})", statistics.median(f.central for f in tiers), O.REPERE))
    return tuple(out)
