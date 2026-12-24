"""Les coûts, la société et le long terme : ce que l'analyste juge en regardant l'historique et la direction, toutes lignes ensemble.

*Ce que ferait un vrai fonds* : l'analyste ne cherche pas au dehors ce que coûtera la R&D ; il regarde trois ans d'historique, l'exercice en
cours, ce que la direction annonce, et ses propres ventes prévues ; il en tire l'année qui vient et le niveau vers lequel la société tend.
Il juge les coûts ENSEMBLE : ils se paient sur les mêmes ventes. Là où l'historique est cassé (un lancement), il juge chaque année.

Le code montre l'historique, borne les réponses, prend la médiane et trace la pente ; le modèle ne calcule rien.
"""
from __future__ import annotations

import asyncio
import math
import statistics
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from app.modules.calcul import contrat as CA
from app.modules.carnet import contrat as CN
from app.modules.classeur import contrat as m7

from . import coeur

CONSIGNE = """Vous êtes analyste dans un fonds. Vous remplissez les coûts et les hypothèses de société d'un modèle de prévision. On vous donne, pour chaque hypothèse, son HISTORIQUE PUBLIÉ ; les VENTES PRÉVUES par votre modèle ; et des FAITS vérifiés du dossier (exercice en cours, prévisions de la direction). Pour chaque hypothèse demandée et chaque période demandée, donnez bas < central < haut : le central est votre meilleure estimation, bas et haut les valeurs que vous seriez surpris de voir dépassées.
Règles :
1. Partez du plus récent : l'exercice en cours et la prévision de la direction priment sur un historique que la société a dépassé. Un trimestre se ramène à l'année ; dites-le dans "appui".
2. Un pourcentage s'écrit en fraction (0.25 = 25 %), un montant en dollars entiers. "normal" : le niveau vers lequel la société tend dans dix ans, une fois sa croissance ralentie — ni l'année record, ni la pire. "long_terme" : le taux de croissance annuel de la ligne dans dix ans ; aucune activité ne croît durablement plus vite que l'économie mondiale.
3. Les coûts se paient sur les mêmes ventes : jugez-les ensemble, et regardez la marge qu'ils laissent.
4. "appui" : les faits ou l'historique sur lesquels vous vous fondez, en une phrase.
Répondez par un objet JSON : {"hypotheses": [{"id": "H1", "periodes": {"A1": {"bas": 0.1, "central": 0.12, "haut": 0.14}, "normal": {"bas": 0.1, "central": 0.13, "haut": 0.16}}, "appui": "…"}]}"""

# Ce que ce jugement remplit : variable du classeur → la période qu'elle prend quand elle n'est pas annuelle.
ANNUELLES = ("part_du_chiffre_affaires", "taux_d_impot", "montant_annuel", "dilution_nette", "depense_de_developpement")
HORIZON = {"part_normative": "normal", "croissance_de_long_terme": "long_terme"}


@dataclass(frozen=True)
class Demande:
    """Une ligne à juger : ses périodes (colonnes du classeur, puis « normal » ou « long_terme »), ce qu'elle a publié."""
    id: str
    ligne: tuple[str, str]
    nom: str
    moteur: str
    horizon: str                # la variable du niveau d'arrivée, vide si la ligne n'en a pas
    periodes: tuple[str, ...]
    historique: tuple[tuple[str, float], ...]
    pente: bool                 # les années entre la première et l'arrivée se calculent


def demandes(k: m7.Classeur) -> tuple[Demande, ...]:
    """Les lignes de coût et de société commandées, et la croissance de long terme de chaque ligne vendue du périmètre."""
    r = coeur.referentiel()
    dans = {(tuple(c.ligne), c.variable): c for c in coeur.perimetre(k).dans}
    proj = {c.id for c in k.colonnes if c.genre == m7.PROJECTION} | {""}
    out: list[Demande] = []
    for lg in k.lignes:
        cs = {v: c for (li, v), c in dans.items() if li == lg.cle}
        moteur = next((v for v in cs if v in ANNUELLES), "")
        horizon = next((v for v in cs if v in HORIZON), "")
        if not moteur and not horizon:
            continue
        cols = [c for c in cs[moteur].colonnes if c] if moteur else []
        pente = bool(moteur) and horizon == str((r["pente"].get("methodes") or {}).get(lg.methode.id, "-")) and not coeur.calendrier_propre(k, lg.cle, moteur, r)
        histo = tuple((x.colonne, float(x.central)) for x in k.cases if x.ligne == lg.cle and x.variable == (moteur or "chiffre_affaires_de_la_ligne") and x.colonne not in proj
                      and x.central is not None)
        out.append(Demande(f"H{len(out) + 1}", lg.cle, lg.nom, moteur, horizon, tuple(cols[:1] if pente else cols) + ((HORIZON[horizon],) if horizon else ()), histo, pente))
    return tuple(out)


def borne(variable: str, b: float, c: float, h: float) -> str:
    """Pourquoi un trio est refusé ; vide s'il passe."""
    if not all(math.isfinite(x) for x in (b, c, h)) or not b <= c <= h:
        return "bas ≤ central ≤ haut"
    lim = coeur.referentiel()["societe"]["bornes"].get(variable)
    if lim and not (lim[0] <= b and h <= lim[1]):
        return f"hors de [{lim[0]:g}, {lim[1]:g}]"
    return ""


def _n(x: float, variable: str, s: str = "$") -> str:
    return f"{x / 1e9:,.2f} Md{s}" if variable in ("montant_annuel", "depense_de_developpement") and abs(x) >= 1e9 else f"{x / 1e6:,.1f} M{s}" if variable in ("montant_annuel", "depense_de_developpement") else f"{100 * x:.2f} %"


def message(ds: Sequence[Demande], *, raison: str, le: str, colonnes: Mapping[str, str], ventes: str, faits: str, monnaie: str = "$") -> str:
    ref = m7.referentiel()["variables"]
    blocs = []
    for d in ds:
        v = d.moteur or "croissance_de_long_terme"
        h = " ; ".join(f"{c} : {_n(x, d.moteur, monnaie) if d.moteur else f'{x / 1e9:,.2f} Md{monnaie}'}" for c, x in d.historique) or "rien de publié"
        lim = coeur.referentiel()["societe"]["bornes"].get(d.horizon) if d.horizon else None
        blocs.append(f"{d.id} — {d.nom} : {ref[v]['libelle']} ({ref[v]['unite'].replace('$', monnaie)}). {ref[v]['definition']}"
                     + (" Cette dépense fait PARTIE de la recherche et développement de la société, jamais en plus." if v == "depense_de_developpement" else "")
                     + f"\n   Historique : {h}\n   À donner : {', '.join(d.periodes)}" + (f" ({HORIZON[d.horizon]} : entre {lim[0]:g} et {lim[1]:g})" if lim else ""))
    return (f"SOCIÉTÉ : {raison}. Nous sommes le {le}.\nEXERCICES : " + " ; ".join(f"{c} = exercice clos le {f}" for c, f in colonnes.items())
            + f"\n\nVENTES PRÉVUES\n{ventes}\n\nFAITS DU DOSSIER\n{faits or 'aucun'}\n\nHYPOTHÈSES À DONNER\n" + "\n".join(blocs))


@dataclass(frozen=True)
class Jugee:
    """Une hypothèse jugée : par variable du classeur, colonne → (bas, central, haut) ; `calculees` : les années tenues par la pente."""
    demande: Demande
    valeurs: Mapping[str, Mapping[str, tuple[float, float, float]]]
    calculees: tuple[str, ...]
    appui: str
    voix: int


def retenir(k: m7.Classeur, ds: Sequence[Demande], reponses: Sequence[Any]) -> tuple[tuple[Jugee, ...], tuple[str, ...]]:
    """La médiane des réponses valides (la majorité exigée), puis la pente ; rend aussi ce qui n'a pas de majorité."""
    n, out, manque = len(reponses), [], []
    projections = [c.id for c in k.colonnes if c.genre == m7.PROJECTION]
    for d in ds:
        trios: dict[str, list[tuple[float, float, float]]] = {p: [] for p in d.periodes}
        appuis: list[str] = []
        for r in reponses:
            hs = r.get("hypotheses") if isinstance(r, Mapping) else None
            x = next((h for h in hs if isinstance(h, Mapping) and h.get("id") == d.id), None) if isinstance(hs, list) else None
            for p in d.periodes if x is not None else ():
                try:
                    t = tuple(float(x["periodes"][p][z]) for z in ("bas", "central", "haut"))
                except (KeyError, TypeError, ValueError):
                    continue
                if not borne(d.horizon if p in HORIZON.values() else d.moteur, *t):
                    trios[p].append(t)
            if x is not None and x.get("appui"):
                appuis.append(str(x["appui"])[:300])
        faibles = [p for p, v in trios.items() if len(v) <= n // 2]
        if faibles:
            manque.append(f"{d.nom} : pas de majorité de réponses valides pour {', '.join(faibles)}")
            continue
        med = {p: tuple(statistics.median(t[i] for t in v) for i in range(3)) for p, v in trios.items()}
        vals: dict[str, dict[str, tuple[float, float, float]]] = {}
        calculees: list[str] = []
        if d.moteur:
            vals[d.moteur] = {p: med[p] for p in d.periodes if p not in HORIZON.values()}
        if d.horizon:
            vals[d.horizon] = {"": med[HORIZON[d.horizon]]}
        if d.pente:
            a, z, i0 = med[d.periodes[0]], med[HORIZON[d.horizon]], projections.index(d.periodes[0])
            cmd = next(c for c in k.commande if tuple(c.ligne) == d.ligne and c.variable == d.moteur)
            for col in cmd.colonnes:
                if col not in vals[d.moteur]:
                    t = (projections.index(col) - i0) / (len(projections) - 1 - i0)
                    vals[d.moteur][col] = tuple(sorted(x + (y - x) * t for x, y in zip(a, z)))  # type: ignore[assignment]
                    calculees.append(col)
        out.append(Jugee(d, vals, tuple(calculees), appuis[0] if appuis else "", min(len(v) for v in trios.values())))
    return tuple(out), tuple(manque)


def _gardee(d: Demande, avant: Mapping[tuple[tuple[str, str], str], Mapping[str, Any]]) -> Jugee | None:
    """La dernière réponse à cette demande, telle quelle ; None si elle ne la couvre pas en entier."""
    vals = {}
    for v in (x for x in (d.moteur, d.horizon) if x):
        h = avant.get((d.ligne, v))
        if h is None or v == d.moteur and not set(d.periodes) - set(HORIZON.values()) <= {x["colonne"] for x in h["valeurs"]}:
            return None
        vals[v] = {x["colonne"]: (float(x["bas"]), float(x["central"]), float(x["haut"])) for x in h["valeurs"]}
    h = avant[(d.ligne, d.moteur or d.horizon)]
    return Jugee(d, vals, tuple(h.get("calculees") or ()), h["appui"], int(h.get("voix") or 0))


async def juger(appel: Any, k: m7.Classeur, *, raison: str, le: str, ventes: str, faits: Mapping[str, str], derniere: Mapping[str, Any] | None = None,
                ventes_changees: bool = False, rouvrir: Sequence[tuple[str, str]] = ()) -> tuple[tuple[Jugee, ...], tuple[str, ...]]:
    """`faits` : clé → texte. Avec une `derniere` estimation : une demande qu'aucun fait neuf ne touche garde sa réponse, sans modèle ; des ventes prévues qui
    ont nettement bougé rouvrent tout. `rouvrir` : des lignes à rejuger de toute façon (un fait qu'elles n'avaient jamais vu leur a été rattaché)."""
    ds = demandes(k)
    if not ds:
        return (), ()
    gardees: dict[str, Jugee] = {}
    exercices = {c.id: c.fin for c in k.colonnes if c.genre == m7.PROJECTION}
    if derniere and not ventes_changees and derniere.get("exercices", exercices) == exercices:       # l'an prochain, l'année 1 en sera une autre
        avant = {(tuple(h["ligne"]), h["variable"]): h for h in derniere["hypotheses"]}
        gardees = {d.id: j for d in ds if d.ligne not in set(rouvrir) and (j := _gardee(d, avant)) is not None}
        neufs = {f"F{i}": t for i, (c, t) in enumerate(faits.items(), 1) if c not in set(derniere["faits"])}
        if neufs and gardees:
            ref = m7.referentiel()["variables"]
            touchees = await CA.touches(appel, f"Coûts, impôt, dilution et long terme de {raison}", {i: f"{j.demande.nom} : {ref[j.demande.moteur or j.demande.horizon]['libelle']}" for i, j in gardees.items()}, neufs)
            gardees = {i: j for i, j in gardees.items() if i not in touchees}
    reste = [d for d in ds if d.id not in gardees]
    if not reste:
        return tuple(gardees[d.id] for d in ds), ()
    cols = {c.id: c.fin for c in k.colonnes if c.genre == m7.PROJECTION and any(c.id in d.periodes for d in ds)}
    msg = message(reste, raison=raison, le=le, colonnes=cols, ventes=ventes, faits="\n".join(faits.values()), monnaie=CN.signe(k.monnaie))
    consigne = CONSIGNE if (k.monnaie or "USD") == "USD" else CONSIGNE.replace("un montant en dollars entiers", f"un montant en {CN.mot(k.monnaie)} entiers")
    n = int(coeur.referentiel()["societe"]["reponses"])
    neuves, manques = retenir(k, reste, await asyncio.gather(*(appel(consigne, msg, 0.3) for _ in range(n))))
    par = {**gardees, **{j.demande.id: j for j in neuves}}
    return tuple(par[d.id] for d in ds if d.id in par), manques
