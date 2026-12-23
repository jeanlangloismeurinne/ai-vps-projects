"""PROTOTYPE (M8, prise de recul du 2026-12-23, validée) — l'enquête d'un analyste, de bout en bout, sur UNE ligne.
Hors de tout module : il sert à juger la méthode, pas à alimenter le classeur. Transaction ANNULÉE.

    bash tools/prototype_enquete.sh NVDA "data center|hyperscale" A2 [--passages=2] [--tours=3] [--plafond=0.6]
    python3 tools/prototype_enquete.py --test          (hors ligne : le calculateur et ses gardes)

1 carnet : le modèle relève les faits du dossier utiles à la question ; le code vérifie phrase, chiffre, échelle, unité.
2 chemin : le modèle écrit une ou deux formules sur les faits (F…) et ses jugements déclarés (H…) ; le code tient les
  unités, les durées, les plafonds, et calcule la fourchette. 3 manques : le code classe ce qui fait bouger le résultat ;
  le modèle donne les mots de recherche ; le carnet s'enrichit (3 tours au plus). 4 recoupement : deux chemins, bornes connues.
"""
from __future__ import annotations

import ast
import asyncio
import json
import math
import os
import re
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Mapping

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

MODELE = "deepseek-ai/DeepSeek-V4.1-Flash-1017"
# unité → (dimension, facteur vers l'unité canonique : $, unité, an)
UNITES: dict[str, tuple[dict[str, int], float]] = {
    "$": ({"$": 1}, 1), "unités": ({"u": 1}, 1), "$/unité": ({"$": 1, "u": -1}, 1),
    "$/unité/mois": ({"$": 1, "u": -1, "an": -1}, 12), "$/unité/an": ({"$": 1, "u": -1, "an": -1}, 1),
    "$/an": ({"$": 1, "an": -1}, 1), "unités/an": ({"u": 1, "an": -1}, 1), "part": ({}, 1), "croissance": ({}, 1),
    "ratio": ({}, 1), "an": ({"an": 1}, 1), "mois": ({"an": 1}, 1 / 12), "semaine": ({"an": 1}, 7 / 365.25),
    "jour": ({"an": 1}, 1 / 365.25)}
CANONIQUE = {(): "sans unité", (("$", 1),): "$", (("u", 1),): "unités", (("an", 1),): "an",
             (("$", 1), ("an", -1)): "$/an", (("an", -1), ("u", 1)): "unités/an", (("$", 1), ("u", -1)): "$/unité",
             (("$", 1), ("an", -1), ("u", -1)): "$/unité/an"}


LOGIQUES = ("activite_deja_realisee", "demande_servie", "depense_des_clients", "offre_et_capacite")


def nom_dim(d: Mapping[str, int]) -> str:
    return CANONIQUE.get(tuple(sorted(d.items())), str(dict(d)))


@dataclass(frozen=True)
class Terme:
    id: str
    quoi: str
    bas: float
    central: float
    haut: float
    dim: dict[str, int]
    origine: str = ""
    role: str = "ingredient"      # ingredient | meme_grandeur (recoupement seulement) | contexte
    jugement: bool = False
    cherchable: bool = False


class Refus(ValueError):
    pass


# ── Le calculateur : une formule, ses unités, sa fourchette ─────────────────────────────────────────
def evaluer(formule: str, t: Mapping[str, Terme], val: Mapping[str, float]) -> tuple[float, dict[str, int]]:
    def ev(n: ast.AST) -> tuple[float, dict[str, int]]:
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            if n.value not in (1, 2, 3, 4):
                raise Refus(f"le nombre {n.value} est écrit en dur : un fait du carnet ou un jugement déclaré, jamais un "
                            "nombre (les durées et les périodes sont déjà ramenées à l'année ; une évolution sur la distance indiquée est UN jugement H)")
            return float(n.value), {}
        if isinstance(n, ast.Name):
            if n.id not in t:
                raise Refus(f"« {n.id} » n'est ni un fait du carnet ni un jugement déclaré")
            return val[n.id], dict(t[n.id].dim)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            v, d = ev(n.operand)
            return -v, d
        if isinstance(n, ast.BinOp):
            (a, da), (b, db) = ev(n.left), ev(n.right)
            if isinstance(n.op, (ast.Add, ast.Sub)):
                if da != db:
                    raise Refus(f"addition de « {nom_dim(da)} » et de « {nom_dim(db)} »")
                return (a + b if isinstance(n.op, ast.Add) else a - b), da
            if isinstance(n.op, (ast.Mult, ast.Div)):
                s = 1 if isinstance(n.op, ast.Mult) else -1
                if s < 0 and b == 0:
                    raise Refus("division par zéro")
                d = {k: da.get(k, 0) + s * db.get(k, 0) for k in {*da, *db}}
                return (a * b if s > 0 else a / b), {k: v for k, v in d.items() if v}
        raise Refus("seuls + − × ÷ et les parenthèses sont permis (une croissance sur deux ans s'écrit "
                    "(1 + H1) * (1 + H2), un jugement par an)")
    try:
        return ev(ast.parse(formule, mode="eval"))
    except SyntaxError as exc:
        raise Refus(f"formule illisible : {exc.msg}") from None


@dataclass
class Resultat:
    nom: str
    formule: str
    bas: float
    central: float
    haut: float
    poids: list[tuple[str, float]] = field(default_factory=list)   # (terme, part de la dispersion)


def calculer(nom: str, formule: str, t: Mapping[str, Terme], cible: Mapping[str, int]) -> Resultat:
    """Central = tous les centraux. Fourchette : chaque terme bougé seul, écarts composés en racine des carrés (des
    incertitudes indépendantes ne tombent pas toutes du mauvais côté)."""
    c = {k: x.central for k, x in t.items()}
    v, d = evaluer(formule, t, c)
    if d != dict(cible):
        raise Refus(f"la formule donne « {nom_dim(d)} », on attend « {nom_dim(cible)} »")
    if not (math.isfinite(v) and v > 0):
        raise Refus("résultat nul, négatif ou infini")
    util = {n.id for n in ast.walk(ast.parse(formule, mode="eval")) if isinstance(n, ast.Name)}
    moins = plus = 0.0
    poids = []
    for k in sorted(util):
        xs = [evaluer(formule, t, {**c, k: b})[0] for b in (t[k].bas, t[k].haut)]
        lo, hi = min(xs), max(xs)
        if lo <= 0:
            raise Refus(f"« {k} » à sa borne basse rend un résultat nul ou négatif")
        moins += math.log(v / min(lo, v)) ** 2
        plus += math.log(max(hi, v) / v) ** 2
        poids.append((k, math.log(max(hi, v) / min(lo, v)) ** 2))
    tot = sum(p for _, p in poids) or 1.0
    return Resultat(nom, formule, v * math.exp(-math.sqrt(moins)), v, v * math.exp(math.sqrt(plus)),
                    sorted(((k, p / tot) for k, p in poids), key=lambda z: -z[1]))


def lire_chemins(objet: Any, faits: Mapping[str, Terme], cible: Mapping[str, int]
                 ) -> tuple[list[tuple[Resultat, dict[str, Terme], dict[str, Any]]], list[str]]:
    """Chaque chemin proposé : jugements valides, tous dans la formule, aucun fait qui EST la réponse, unités, calcul."""
    bons, refus = [], []
    for c in (objet.get("chemins") or [])[:2] if isinstance(objet, Mapping) else ():
        nom = str(c.get("nom") or "sans nom")
        try:
            f = str(c.get("formule") or "").replace("×", "*").replace("÷", "/")
            hs: dict[str, Terme] = {}
            for h in c.get("jugements") or ():
                u = str(h.get("unite") or "")
                if u not in UNITES:
                    raise Refus(f"{h.get('id')} : unité « {u} » hors de la liste")
                try:
                    b, m, a = (float(h[k]) for k in ("bas", "central", "haut"))
                except (KeyError, TypeError, ValueError):
                    raise Refus(f"{h.get('id')} : bas, central et haut chiffrés exigés") from None
                if not b < m < a:
                    raise Refus(f"{h.get('id')} : bas < central < haut exigés (un jugement a une fourchette)")
                if u == "part" and not (0 <= b and a <= 1):
                    raise Refus(f"{h.get('id')} : une part est entre 0 et 1")
                if len(str(h.get("appui") or "")) < 15:
                    raise Refus(f"{h.get('id')} : jugement sans appui")
                d, k = UNITES[u]
                hs[str(h["id"])] = Terme(str(h["id"]), str(h.get("quoi") or ""), b * k, m * k, a * k, dict(d),
                                         str(h["appui"]), jugement=True, cherchable=h.get("genre") == "fait_publiable")
            util = {n.id for n in ast.walk(ast.parse(f, mode="eval")) if isinstance(n, ast.Name)}
            if set(hs) - util:
                raise Refus(f"jugements déclarés mais absents de la formule : {', '.join(sorted(set(hs) - util))}")
            interdits = [k for k in util if k in faits and faits[k].role == "meme_grandeur"]
            if interdits:
                raise Refus(f"{', '.join(interdits)} est déjà la réponse d'un tiers : il recoupe, il n'entre pas dans un chemin")
            if not any(k in faits for k in util):
                raise Refus("aucun fait du carnet dans la formule")
            t = {**faits, **hs}
            bons.append((calculer(nom, f, t, cible), {k: t[k] for k in util}, dict(c)))
        except Refus as exc:
            refus.append(f"« {nom} » : {exc}")
        except SyntaxError:
            refus.append(f"« {nom} » : formule illisible")
    if len(bons) == 2:
        (_, t1, c1), (_, t2, c2) = bons
        communs = {k for k in set(t1) & set(t2) if k in faits}
        if c1.get("logique") == c2.get("logique") or communs:
            refus.append(f"« {c2.get('nom')} » n'est pas indépendant du premier chemin ("
                         + (f"mêmes faits : {', '.join(sorted(communs))}" if communs else f"même logique : {c1.get('logique')}")
                         + ") : un second chemin part d'autres faits et d'une autre logique ; à défaut, rendez un seul chemin et "
                           "demandez dans « faits_a_chercher » ce qui permettrait le second")
            bons.pop()
    for c in (x for _, _, x in bons):
        if c.get("logique") not in LOGIQUES:
            refus.append(f"« {c.get('nom')} » : logique hors de la liste {LOGIQUES}")
    if not bons and not refus:
        refus.append("aucun chemin rendu")
    return bons, refus


# ── Consignes ───────────────────────────────────────────────────────────────────────────────────────
C_CARNET = """CONSIGNE. Vous êtes analyste dans un fonds et vous tenez un CARNET DE FAITS sur la société nommée en tête, à partir des documents ci-dessus (D1, D2…). Il servira à répondre à la QUESTION donnée plus bas. Relevez les faits chiffrés qui aideraient un analyste à y répondre, du plus utile au moins utile, {max} au plus :
- d'abord ce que l'activité montre déjà : ventes réalisées et leur période exacte, clients ou patients servis, volumes, prix, carnet de commandes ;
- puis ce qui dimensionne la demande : populations, dépenses des clients, parts, taux, durées d'usage ;
- puis ce que d'autres prévoient ou pensent (prévisions de la direction, d'analystes nommés, concurrents).
Notez le fait TEL QU'IL EST PUBLIÉ, avec son périmètre exact, même s'il n'est pas exactement ce qu'on cherche ; ne calculez rien, ne transposez rien. Brut et net, liste et encaissé, essai et pratique, au diagnostic et au total sont des périmètres différents : dites-le dans « perimetre », avec les restrictions dites par les phrases voisines ou le titre du tableau (« porteurs de telle mutation », « hors tel pays »). Si la base d'un pourcentage n'est pas dite, écrivez « base non dite ». Une fourchette publiée se rend par « bas » et « haut ».
Chaque fait : "quoi" (la grandeur) ; "perimetre" (zone, population, produit, base du pourcentage, brut ou net) ; "periode" (ses mots) ; "unite" parmi {unites} ; "nature" : "sur_une_periode" (ventes, dépenses, investissements, clients servis pendant un temps — réalisés OU prévus) ou "a_une_date" (trésorerie, engagements, base installée, prix, taux) ; "jours_couverts" : si « sur_une_periode », le nombre de jours réellement couverts (une année, même à venir : 365 ; un trimestre : 91 ; depuis un lancement il y a cinq semaines : 35), sinon 0 ; "prevision_de_ventes_de_la_societe" : true si le fait PRÉVOIT des ventes de la société elle-même (par elle ou par un analyste), false sinon (la prévision du budget de ses clients : false) ; "role" : "meme_grandeur" si le fait est déjà une réponse à la question (une prévision de cette même ligne pour cette même année), "ingredient" sinon ; "publieur" : qui en répond, nommé comme dans la phrase, vide si c'est l'auteur du document ; "document" ; "phrase" recopiée mot pour mot, contenant le chiffre ; "ecrit" le chiffre tel qu'écrit (ou "ecrit_bas" et "ecrit_haut" pour une fourchette) ; "echelle" parmi unite, millier (thousand), million, milliard (billion), millier_de_milliards (trillion), pourcent.
Répondez par un objet JSON : {"faits": [{"quoi": "…", "perimetre": "…", "periode": "…", "unite": "$", "nature": "sur_une_periode", "jours_couverts": 91, "prevision_de_ventes_de_la_societe": false, "role": "ingredient", "publieur": "", "document": "D3", "phrase": "…", "ecrit": "60.1", "echelle": "milliard"}]}"""
C_CHEMIN = """Vous êtes analyste dans un fonds. On vous donne une QUESTION du modèle de prévision et un CARNET de faits vérifiés (F1, F2…), chacun avec son périmètre exact et sa valeur DÉJÀ RAMENÉE à des unités communes par le code : les durées en années, les prix et les ventes par an. Écrivez l'estimation comme un analyste la défendrait en comité : le chemin le plus court et le mieux sourcé, puis un second chemin INDÉPENDANT : aucun fait commun, une autre « logique » parmi activite_deja_realisee (prolonger ce qui se vend), demande_servie (combien de clients ou de patients × part × prix × durée), depense_des_clients (leur budget × la part qui revient à la société), offre_et_capacite (ce qui peut être produit). Si le carnet ne permet pas le second, rendez un seul chemin et demandez les faits qui le permettraient dans « faits_a_chercher ». Vous ne calculez pas : vous écrivez des formules, le code calcule.
Règles :
1. Formule : seulement F…, H…, + - * / et parenthèses. Aucun nombre écrit en dur (sauf 1, et 2 à 4 pour une moyenne). Un rythme annuel est déjà annuel : ne le multipliez pas par des mois.
2. Ne forcez pas un fait dans un périmètre qui n'est pas le sien : ajoutez un jugement de passage (de brut à net, d'une population à une autre), ou écartez-le.
3. Un JUGEMENT H est un nombre que le carnet ne donne pas : une part, une évolution, un facteur de passage. Il a toujours une fourchette bas < central < haut honnête, un appui (les faits ou le raisonnement), une unité parmi {unites}, et un genre : "fait_publiable" si quelqu'un le publie sans doute (on ira le chercher), "jugement_sur_l_avenir" sinon. Tout H déclaré est dans la formule. Regardez la question : son année est à venir, l'évolution d'ici là est un jugement explicite.
4. Un fait « même grandeur » (déjà une prévision de la réponse) ne sert qu'au recoupement, jamais dans un chemin.
5. « faits_a_chercher » : au plus deux faits, publiés par quelqu'un, qui changeraient le plus votre estimation ou ouvriraient le second chemin. Le plus utile d'abord.
6. « plafond » : une formule que la réponse ne peut pas dépasser (toute la dépense des clients, tous les patients traités au prix net), ou vide ; mêmes règles.
Répondez par un objet JSON : {"chemins": [{"nom": "…", "logique": "demande_servie", "raisonnement": "deux phrases", "formule": "F2 * H1", "jugements": [{"id": "H1", "quoi": "…", "unite": "part", "bas": 0.2, "central": 0.3, "haut": 0.4, "genre": "fait_publiable", "appui": "…"}]}], "faits_a_chercher": [{"quoi": "…", "pourquoi": "…"}], "plafond": {"quoi": "…", "formule": "…"}, "retenu": {"nom": "le chemin que vous défendriez", "pourquoi": "…"}, "recoupement": "ce que les faits non utilisés disent du résultat", "faits_ecartes": [{"id": "F9", "pourquoi": "…"}]}"""
C_RELECTURE = """Vous êtes directeur de la recherche dans un fonds. Un analyste vous remet l'estimation ci-dessous, déjà calculée. Vous ne la refaites pas : vous cherchez ce qui ne tient pas, à partir des FAITS du carnet. Vérifiez dans l'ordre : (a) le résultat face à ce que l'activité montre DÉJÀ (rythme de ventes, clients ou patients déjà servis, et en combien de temps) ; (b) chaque jugement, en convertissant ce qu'il implique (nombre de clients par an, part de la dépense) et en le comparant aux faits ; (c) la formule face au raisonnement écrit (le résultat dit-il la même chose que la phrase ?) ; (d) si deux chemins s'écartent de plus de moitié, lequel a tort et pourquoi ; (e) un fait du carnet plus direct que le jugement employé. Quatre objections au plus, les plus graves d'abord ; aucune si l'estimation tient. Répondez par un objet JSON : {"objections": [{"sur": "H3", "faits": ["F4"], "objection": "…", "ce_qu_il_faudrait": "…"}]}"""
C_MOTS = """Vous êtes documentaliste dans un fonds. On vous donne la QUESTION d'un modèle de prévision, ce qu'on SAIT déjà de l'activité, et des MANQUES écrits en termes généraux (« client », « combien de temps il paie », « budget des clients »). Pour chaque manque : 1. « traduction » : dites en une phrase ce que c'est DANS CE MÉTIER, pour ce produit et cette clientèle (exemples de traduction : pour un logiciel, la durée moyenne d'abonnement ; pour un avion, le nombre d'appareils livrés par an) ; 2. « mots » : la recherche web, en anglais, qui trouverait ce chiffre publié, avec le terme que les publications de ce métier emploient et le nom du produit, du marché ou des clients concernés. Jamais un terme comptable quand le manque porte sur l'usage. Répondez par un objet JSON : {"recherches": [{"id": "M1", "traduction": "…", "mots": "…"}]}"""


def md(x: float) -> str:
    a = abs(x)
    return f"{x / 1e9:,.2f} Md" if a >= 1e9 else f"{x / 1e6:,.2f} M" if a >= 1e6 else f"{x:,.4g}"


def val(x: Terme, v: float) -> str:
    return f"{v:.3g} (soit {'+' if v >= 0 else ''}{100 * v:.1f} %)" if not x.dim and not x.jugement else md(v)


def carnet_texte(faits: Mapping[str, Terme]) -> str:
    return "\n".join(f"{k} = {val(x, x.central)} {nom_dim(x.dim)}" + (f" (de {md(x.bas)} à {md(x.haut)})" if x.bas != x.haut else "")
                     + {"meme_grandeur": " [MÊME GRANDEUR : recoupement seulement]", "contexte": " [PRÉVISION DE VENTES DE LA SOCIÉTÉ : n'entre dans aucune case]"}.get(x.role, "") + f" — {x.quoi} — {x.origine}"
                     for k, x in faits.items())


# ── Le passage réel ─────────────────────────────────────────────────────────────────────────────────
async def noter(objet: Any, *, faits: dict[str, Terme], depot: Any, docs: Any, r: Any, emetteur: str, le: str,
                rangeur: Any) -> list[str]:
    """Les faits proposés, vérifiés un à un, rangés dans le carnet ; rend les refus."""
    from app.modules.recherche import dossier as D
    refus = []
    for f in (objet.get("faits") or ()) if isinstance(objet, Mapping) else ():
        quoi = f"{f.get('quoi')} ({f.get('perimetre')})"
        u = str(f.get("unite") or "")
        if u not in UNITES:
            refus.append(f"{quoi} : unité « {u} » hors de la liste")
            continue
        dim, k = dict(UNITES[u][0]), UNITES[u][1]
        ecrits = [f.get("ecrit")] if f.get("ecrit") else [f.get("ecrit_bas"), f.get("ecrit_haut")]
        vs, piece, faute = [], None, ""
        ech = str(f.get("echelle") or "")
        if (ech == "pourcent") != (u in ("part", "croissance", "ratio")) and u != "ratio":
            refus.append(f"{quoi} : échelle « {ech} » incompatible avec l'unité « {u} »")
            continue
        for e in ecrits:
            c = await D._citation(depot, {"document": f.get("document"), "phrase": f.get("phrase"), "ecrit": str(e or ""),
                                          "echelle": ech}, unite="(0-1)" if ech == "pourcent" else "", docs=docs, r=r,
                                  emetteur=emetteur, auteur="prototype", le=le, periode=str(f.get("periode") or ""), rang="",
                                  cabinet=str(f.get("publieur") or ""), date_du_cabinet="", rangeur=rangeur)
            if isinstance(c, str):
                faute = c
                break
            vs.append(c[0] * k)
            piece = c[1]
        if not faute and u in ("an", "mois", "semaine", "jour"):
            mots = {"an": "year|yr|an", "mois": "month|mois", "semaine": "week|semaine", "jour": "day|jour"}[u]
            if not re.search(rf"\b({mots})", piece.extrait, re.I):
                faute = f"la phrase ne dit pas « {u} »"
        if not faute and u == "part" and not all(0 <= v <= 1 for v in vs):
            faute = "part hors de [0, 1]"
        if faute:
            refus.append(f"{quoi} : {faute}")
            continue
        j = float(f.get("jours_couverts") or 0)
        if f.get("nature") == "sur_une_periode" and j <= 0 and "an" not in dim and dim:
            refus.append(f"{quoi} : un montant sur une période sans nombre de jours")
            continue
        if u == "an" and any(v > 100 for v in vs):
            refus.append(f"{quoi} : une année n'est pas une durée")
            continue
        note = ""
        if j > 0 and "an" not in dim and dim:      # un flux sur une période → un rythme annuel, dit
            note = f" ; publié : {md(sum(vs) / len(vs))} {nom_dim(dim)} sur {j:g} jours, ramené à l'année par le code"
            vs = [v * 365.25 / j for v in vs]
            dim["an"] = -1
        t = Terme("", f"{f.get('quoi')} — {f.get('perimetre')} — {f.get('periode')}{note}", min(vs), sum(vs) / len(vs), max(vs), dim,
                  f"{piece.rang}{' ' + piece.cabinet if piece.cabinet else ''} {piece.date} « {piece.extrait[:260]} »",
                  role="meme_grandeur" if f.get("role") == "meme_grandeur" else
                  "contexte" if f.get("prevision_de_ventes_de_la_societe") is True and "$" in dim else "ingredient")
        if any(abs(x.central - t.central) <= 3e-3 * abs(t.central) and x.dim == t.dim for x in faits.values()):
            continue                      # le même chiffre, déjà au carnet
        t = replace(t, id=f"F{len(faits) + 1}")
        faits[t.id] = t
    return refus


async def relever(modele: Any, message: str, **kw: Any) -> list[str]:
    """Lire, vérifier, renvoyer UNE fois les faits refusés avec leur motif ; rend les refus restants."""
    sys_ = "Vous êtes analyste financier. Vous répondez en JSON."
    o, _ = await modele.completer(modele=MODELE, consigne=sys_, message=message, temperature=0, max_jetons=16000)
    refus = await noter(o, **kw)
    if not refus:
        return []
    o, _ = await modele.completer(modele=MODELE, consigne=sys_, temperature=0, max_jetons=16000, message=message
                                  + "\n\nCES FAITS ONT ÉTÉ REFUSÉS PAR LA VÉRIFICATION :\n- " + "\n- ".join(refus)
                                  + "\n\nRendez SEULEMENT ces faits, corrigés : la phrase (ou la ligne de tableau) recopiée telle quelle, qui contient "
                                    "le chiffre exactement comme il y est écrit. Abandonnez ceux que vous ne pouvez pas citer.")
    n = len(kw["faits"])
    reste = await noter(o, **kw)
    print(f"   renvoi : {len(refus)} refusés, {len(kw['faits']) - n} récupérés")
    return reste


async def enquete(conn: Any, emetteur: str, ligne: tuple[str, str], col: str, tours: int, modele: Any, *, partage: dict[str, Any]
                  ) -> dict[str, Any]:
    import mesurer_recherche as T
    from app.modules.emetteurs import contrat as E
    from app.modules.connaissance import contrat as M3
    from app.modules.ordres import contrat as O
    from app.modules.recherche import contrat as M8
    from app.modules.recherche import dehors as DH
    from app.modules.recherche import dossier as D
    from app.modules.recherche import grandeurs as G
    from app.modules.recueil import contrat as R
    le, r = T._le(), M8.referentiel()
    r["dossier"]["echelles"]["millier_de_milliards"] = 1e12       # « 1.3 trillion » : la liste du module s'arrête au milliard
    r["dossier"]["mots_d_echelle"]["millier_de_milliards"] = ["trillion", "trillions", "tn", "t"]
    k, _ = await T._classeur(conn, emetteur)
    depot = M3.depot_base(conn)
    fiche = await E.lire_fiche(E.depot_base(conn), emetteur)
    lg = k.ligne(ligne)
    from types import SimpleNamespace   # une année civile donnée à la main (« 2027 ») si le classeur n'a pas de colonnes
    c = next((x for x in k.colonnes if x.id == col), None) or SimpleNamespace(id=col, fin=f"{int(col)}-12-31")
    question = (f"Chiffre d'affaires de {fiche.raison_sociale} sur la ligne « {lg.nom} »"
                f"{' (dans ' + D._nom(k, lg.parent) + ')' if lg.parent else ''}, pour les douze mois clos le {c.fin}, en $ par an. "
                f"Nous sommes le {le}.")
    from datetime import date, timedelta
    fin = date.fromisoformat(c.fin)
    milieu = fin - timedelta(days=183)
    pubs = sorted((x for x in k.colonnes_publiees() if x.genre == "trimestre"), key=lambda x: x.fin)
    question += f" La fenêtre va du {fin - timedelta(days=364)} au {fin} ; son milieu est le {milieu}. "\
                f"L'année civile {milieu.year} convient pour cette fenêtre, l'année civile {milieu.year - 1} pour « l'année en cours »."
    if pubs:
        a, b = date.fromisoformat(pubs[-1].debut), date.fromisoformat(pubs[-1].fin)
        question += (f" Le dernier trimestre publié va du {a} au {b} : son milieu précède celui de la fenêtre de "
                     f"{(milieu - (a + (b - a) / 2)).days / 91.3:.1f} trimestres. Une évolution se juge sur cette distance.")
    else:
        question += f" Son milieu est à {(milieu - date.fromisoformat(le)).days / 30.4:.0f} mois d'aujourd'hui."
    print(f"\nQUESTION : {question}")
    faits: dict[str, Terme] = {}
    pub = {x.id: x for x in k.colonnes_publiees()}
    for x in k.cases:                       # les comptes déjà établis : au carnet, sans modèle
        if x.ligne == ligne and x.variable == "chiffre_affaires_de_la_ligne" and x.colonne in pub and x.central:
            q = pub[x.colonne]
            avant = [z.central for z in k.cases if z.ligne == ligne and z.variable == x.variable and z.colonne in pub
                     and pub[z.colonne].fin < q.debut]
            if any(z is not None for z in avant) and not any(avant):
                print(f"   (comptes : première période de vente, durée réelle inconnue — laissée au carnet : {md(x.central)} $)")
                continue
            from datetime import date
            j = (date.fromisoformat(q.fin) - date.fromisoformat(q.debut)).days + 1
            i = f"F{len(faits) + 1}"
            v = x.central * 365.25 / j
            faits[i] = Terme(i, f"ventes de la ligne du {q.debut} au {q.fin} — publié : {md(x.central)} $ sur {j} jours, ramené à "
                                "l'année par le code", v, v, v, {"$": 1, "an": -1}, "comptes de la société (classeur)")
    tr = sorted((x for x in k.cases if x.ligne == ligne and x.variable == "chiffre_affaires_de_la_ligne" and x.colonne in pub
                 and pub[x.colonne].genre == "trimestre" and x.central), key=lambda x: pub[x.colonne].fin)
    for x0, x1 in zip(tr, tr[1:]):          # la croissance d'un trimestre sur l'autre se calcule, elle ne se cherche pas
        g_, i = x1.central / x0.central - 1, f"F{len(faits) + 1}"
        faits[i] = Terme(i, f"croissance des ventes de la ligne d'un trimestre sur l'autre, trimestre clos le {pub[x1.colonne].fin}, "
                            "calculée par le code", g_, g_, g_, {}, "comptes de la société (classeur)")
    unites = ", ".join(UNITES)
    GB = __import__("prototype_gabarits")
    besoins = "\n".join(f"- {n} ({v['quand']}) : " + " ; ".join(x[1] for x in v["cases"].values()) for n, v in GB.GAB.items())

    def carnet_msg(texte: str) -> str:
        return (f"SOCIÉTÉ : {fiche.raison_sociale}\n\n{texte}\n\n" + C_CARNET.replace("{max}", "25").replace("{unites}", unites)
                + f"\n\nLE CALCUL AURA BESOIN, selon le chemin que les faits permettront, de :\n{besoins}\nTraduisez ces besoins dans les termes "
                  "du métier de cette société avant de chercher (un « client » peut être un patient, un abonné, un opérateur ; « combien de temps "
                  f"il paie » : une durée de traitement, d'abonnement, d'usage).\n\nQUESTION\n{question}")
    ch = partage.setdefault("dossier", await M8.chemise(depot, emetteur=emetteur, fiche_emetteur=fiche))
    rf = await relever(modele, carnet_msg(ch.texte), faits=faits, depot=depot, docs={x.id: x for x in ch.documents}, r=r,
                       emetteur=emetteur, le=le, rangeur=G._rangeur_du_dossier())
    print(f"\n## 1. Carnet après le dossier : {len(faits)} faits, {len(rf)} refus")
    for x in rf:
        print("   refus :", x[:260])

    cible = {"$": 1, "an": -1}

    async def appel(consigne: str, message: str, temperature: float = 0.0) -> Any:
        rep, _ = await modele.completer(modele=MODELE, consigne=consigne, message=message, temperature=temperature, max_jetons=16000)
        return rep

    gab = json.dumps({n: {"quand": v["quand"], "cases": {q: {"unite": x[0], "quoi": x[1], "obligatoire": x[2]} for q, x in v["cases"].items()}}
                      for n, v in GB.GAB.items()}, ensure_ascii=False, indent=1)
    cherches: list[str] = []
    calculs: list[dict[str, Any]] = []
    for tour in range(1, tours + 1):
        msg = f"QUESTION\n{question}\n\nGABARITS\n{gab}\n\nCARNET\n{carnet_texte(faits)}"
        o = await appel(GB.C_CASES, msg)
        poses: dict[str, Any] = {}
        manque: list[tuple[float, str]] = []
        for essai in range(3):
            refus, poses, manque = [], {}, []
            for g in (o.get("gabarits") or ()) if isinstance(o, Mapping) else ():
                if g.get("utilisable") is False:
                    manque += [(0.5, f"{x.get('chercher')}") for x in g.get("manque") or () if x.get("chercher")
                               and GB.GAB.get(g.get("gabarit"), {"cases": {}})["cases"].get(x.get("case"), (0, 0, False))[2]][:1]
                    continue
                try:
                    n, x = GB.poser(g, faits, sys.modules[__name__])
                    poses[n] = (x, g)
                except GB.Non as exc:
                    refus.append(str(exc))
            if not refus and not poses:
                refus = ["aucun gabarit retenu : au moins un doit servir, avec les faits les plus proches et leur écart de périmètre"]
            if not refus:
                break
            print(f"   (tour {tour}, essai {essai + 1}) refus du code : " + " | ".join(refus)[:400])
            o = await appel(GB.C_CASES, msg + "\n\nVOTRE RÉPONSE\n" + json.dumps(o, ensure_ascii=False) + "\n\nREFUSÉ PAR LE CODE\n- "
                            + "\n- ".join(refus) + "\n\nCorrigez les cases, ou déclarez le gabarit non utilisable.")
        calculs = []
        for n, (x, g) in poses.items():
            try:
                J, rp = await GB.juger(appel, question, n, x, faits, sys.modules[__name__], milieu, 5)
            except GB.Non as exc:
                print("  ", exc)
                continue
            lo, m, hi, w, t = GB.calculer(n, x, J)
            im = GB.implique(n, x, J, faits)
            calculs.append({"nom": n, "trio": (lo, m, hi), "poids": w, "termes": t, "J": J, "cases": x, "implique": im, "reperes": rp})
            manque += [(p * (hi / lo - 1), GB.quoi_juger(n, q, x)[1]) for q, p in w if q in J and p >= 0.25
                       and q not in ("croissance_par_trimestre", "evolution_de_la_part")]
        print(f"\n## 2. Tour {tour} : {len(faits)} faits au carnet")
        for z in calculs:
            print(f"   {z['nom']} → " + " / ".join(md(v) for v in z["trio"]) + " $/an" + ("" if all(i[0] for i in z["implique"]) else " REFUSÉ"))
        manques = [Terme("", q, 0, 0, 0, {}) for _, q in sorted(manque, key=lambda z: -z[0]) if q not in cherches][:3]
        if tour == tours or not manques:
            break
        q = [{"id": f"M{n}", "manque": t.quoi} for n, t in enumerate(manques, 1)]
        mo = await appel(C_MOTS, f"QUESTION DU MODÈLE\n{question}\n\nCE QU'ON SAIT\n{carnet_texte(dict(list(faits.items())[:20]))}\n\nMANQUES\n{json.dumps(q, ensure_ascii=False)}")
        rdep, edep = R.depot_base(conn), E.depot_base(conn)
        demandes = []
        for n, t in enumerate(manques, 1):
            rc = next((x for x in mo.get("recherches") or () if x.get("id") == f"M{n}"), {})
            mots = str(rc.get("mots") or "")
            print(f"   manque : {t.quoi[:90]} = {str(rc.get('traduction'))[:170]} → « {mots} »")
            cherches.append(t.quoi)
            manques[n - 1] = replace(t, quoi=str(rc.get("traduction") or t.quoi))
            if DH.motif_sujet(mots, None):
                continue
            d = M8.DemandeAuDehors(genre="chiffres_de_marche", sujet=mots, depuis=DH.depuis(le, 18), hypotheses=(), origine="prototype")
            rep = await R.collecter(d.demande(emetteur), depot=rdep, emetteurs_depot=edep, outils=partage["outils"], le=le)
            partage["web"] += rep.depense.web_usd + rep.depense.modeles_usd
            demandes.append(d)
        await R.evaluer_les_sources_rencontrees(depot=rdep, emetteurs_depot=edep, evaluateur=partage["ev"], le=le, emetteur=emetteur)
        fiche = await E.lire_fiche(edep, emetteur)
        await M3.lire_documents(depot, recueil_depot=rdep, emetteur=emetteur, le=le)
        ch2, _ = await DH.chemise(depot, demandes, await R.lire_recueil(rdep, emetteur), emetteur=emetteur, fiche_emetteur=fiche)
        avant = len(faits)
        if ch2.documents:
            for x in await relever(modele, carnet_msg(ch2.texte) + "\nNE RELEVEZ QUE les faits qui répondent à ceci, dix au plus : "
                                   + " ; ".join(t.quoi for t in manques), faits=faits, depot=depot, docs={x.id: x for x in ch2.documents}, r=r,
                                   emetteur=emetteur, le=le, rangeur=DH.rangeur(fiche)):
                print("   refus :", x[:220])
        print(f"   {len(ch2.documents)} documents lus, {len(ch2.omis)} écartés, {len(faits) - avant} faits nouveaux")
        if len(faits) == avant:
            print("   (rien de neuf : arrêt)")
            break

    print("\n## 3. Carnet final\n" + carnet_texte(faits))
    print("\n## 4. Estimation")
    reps = []
    cs = k.case(tuple(r["repere"]["ligne"]), str(r["repere"]["consensus"]), col)
    if cs is not None and cs.haut:
        reps.append(O.Borne(f"consensus des analystes pour TOUTE la société, {col}", cs.haut, O.PLAFOND, ferme=True))
        lu = k.case(ligne, "chiffre_affaires_de_la_ligne", pubs[-1].id) if pubs else None
        tot = next((x.total for x in k.raccords if x.colonne == pubs[-1].id), None) if pubs else None
        if lu is not None and lu.central and tot:
            reps.append(O.Borne(f"consensus × poids actuel de la ligne ({100 * lu.central / tot:.0f} %)", cs.central * lu.central / tot, O.REPERE))
    reps += [O.Borne(f"{i} — {x.quoi[:90]}", x.central, O.REPERE) for i, x in faits.items() if x.role == "meme_grandeur" and x.dim == cible]
    tenus = []
    for z in calculs:
        lo, m, hi = z["trio"]
        vd = O.controler(z["nom"], lo, m, hi, reps)
        ok = vd.tient and all(i[0] for i in z["implique"])
        print(f"\n  ▶ {z['nom']} : {md(lo)} / {md(m)} / {md(hi)} $/an — {'TIENT' if ok else 'REFUSÉ ' + ' | '.join(vd.refus)}")
        for q, p in z["poids"]:
            v = z["termes"][q]
            d = (f"JUGEMENT {[round(y, 3) for y in z['J'][q][3]]} — {z['J'][q][4][0][:260]}" if q in z["J"] else
                 "faits " + ", ".join(z["cases"][q][4]) + f" ({z['cases'][q][5].get('ecart')})")
            print(f"      {q} : {md(v[0])} / {md(v[1])} / {md(v[2])} [{100 * p:.0f} % de l'incertitude] {d}")
        for i in z["implique"]:
            print("      implique :", i[1])
        print("      face aux repères :", ", ".join(f"{a} × {v:.2f}" for a, v in vd.rapports) or "aucun repère", "; signaux :", " | ".join(vd.signaux) or "aucun")
        if ok:
            tenus.append((z["trio"], bool(vd.signaux)))
    ecartes = sum(c for _, c in tenus)
    tenus = GB.trier(tenus)
    fin_ = GB.concilier(tenus) if tenus else None
    if ecartes:
        print(f"\n  {ecartes} chemin(s) contesté(s) par un repère : à regarder")
    if fin_:
        ec = max(t[1] for t in tenus) / min(t[1] for t in tenus)
        print(f"\n  ⇒ RETENU ({len(tenus)} chemin(s)) : " + " / ".join(md(v) for v in fin_) + " $/an"
              + (f" ; les chemins s'écartent d'un facteur {ec:.1f}{' : À TRANCHER PAR VOUS' if ec > 2 else ''}" if len(tenus) > 1 else ""))
    return {"faits": faits, "bons": [Resultat("retenu", "", *fin_)] if fin_ else []}


async def main(emetteur: str, ligne: tuple[str, str], col: str, passages: int, tours: int, plafond: float) -> None:
    import pickle

    import mesurer_recherche as T
    from app.db.database import close_pool, get_db_session, init_pool
    from app.modules.chef_de_dossier.contrat import Depense
    from app.modules.emetteurs import contrat as E
    from app.modules.recueil import contrat as R
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    outils = R.outils_reels(clef_moteur=os.environ.get("EXA_API_KEY", ""))
    reel = R.evaluateur_reel(outils, clef_modele=os.environ["DEEPINFRA_API_KEY"])
    partage: dict[str, Any] = {"outils": outils, "web": 0.0, "eval": 0.0}

    async def ev(source: str, adresses: list[str]) -> Any:
        garde = Path("/cache") / f"{E.grille_d_evaluation()['version']}_{source}.pickle"
        if garde.exists():
            return pickle.loads(garde.read_bytes()), Depense()
        e, d = await reel(source, adresses)
        partage["eval"] += d.modeles_usd + d.web_usd
        garde.write_bytes(pickle.dumps(e))
        return e, d
    partage["ev"] = ev
    modele = T._Plafonne(R.modele_reel(R.outils_reels(clef_moteur=""), clef_modele=os.environ["DEEPINFRA_API_KEY"]), plafond)
    fins = []
    try:
        for p in range(1, passages + 1):
            print(f"\n\n################ {emetteur} {ligne} {col} — PASSAGE {p}")
            async with get_db_session() as conn:
                try:
                    async with conn.transaction():
                        fins.append(await enquete(conn, emetteur, ligne, col, tours, modele, partage=partage))
                        raise T._Annule
                except T._Annule:
                    pass
        print("\n\n## Bilan des passages")
        for n, f in enumerate(fins, 1):
            print(f"  passage {n} : {len(f['faits'])} faits ; " + (" ; ".join(f"{b.nom} {md(b.bas)} / {md(b.central)} / {md(b.haut)}" for b in f["bons"]) or "AUCUNE ESTIMATION"))
        print(f"  dépense : modèle {modele.total:.4f} $ ; web {partage['web']:.4f} $ ; évaluation de sources {partage['eval']:.4f} $")
    finally:
        await close_pool()


def test() -> None:
    F = {"F1": Terme("F1", "patients", 100, 100, 100, {"u": 1, "an": -1}), "F2": Terme("F2", "prix", 9, 10, 11, {"$": 1, "u": -1, "an": -1}),
         "F3": Terme("F3", "durée", .5, .5, .5, {"an": 1}), "F4": Terme("F4", "prévision", 5, 5, 5, {"$": 1, "an": -1}, role="meme_grandeur")}
    cible = {"$": 1, "an": -1}

    def essai(formule: str, *hs: dict[str, Any]) -> str:
        b, rf = lire_chemins({"chemins": [{"nom": "x", "logique": "demande_servie", "formule": formule, "jugements": list(hs)}]}, F, cible)
        return f"{b[0][0].central:g}" if b else rf[0]
    h = {"id": "H1", "quoi": "part", "unite": "part", "bas": .4, "central": .5, "haut": .6, "appui": "raisonnement assez long", "genre": "x"}
    cas = [(essai("F1*F2*F3*H1", h), "250"), (essai("F1*F2*F3", h), "absents de la formule"), (essai("F1*F2*H1", h), "on attend"),
           (essai("F1*F2*F3*H1*12", h), "écrit en dur"), (essai("F4*H1", h), "déjà la réponse"), (essai("F1*F2*F3*(1+H1)**2", h), "seuls"),
           (essai("F1*F2*F3*H1", {**h, "bas": .5}), "bas < central"), (essai("F1*F2*F3*H1", {**h, "haut": 1.2}), "entre 0 et 1"),
           (essai("F1+F2*H1", h), "addition"), (essai("F1*F2*F3*H9"), "ni un fait"), (essai("F1*F2*F3*H1", {**h, "appui": ""}), "sans appui")]
    deux = [{"nom": n, "logique": g, "formule": "F1*F2*F3*" + i, "jugements": [{**h, "id": i}]} for n, g, i in
            (("a", "demande_servie", "H1"), ("b", "depense_des_clients", "H2"))]
    b2, r2 = lire_chemins({"chemins": deux}, F, cible)
    cas.append((r2[0] if r2 and len(b2) == 1 else "accepté", "mêmes faits"))
    ko = [(a, b) for a, b in cas if b not in a]
    r = calculer("x", "F1*F2*F3*H1", {**F, "H1": Terme("H1", "", .4, .5, .6, {}, jugement=True)}, cible)
    ok = not ko and r.bas < 250 < r.haut and r.poids[0][0] == "H1" and r.bas > 100 * 9 * .5 * .4
    print("OK" if ok else f"ÉCHEC {ko} {r}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    if "--test" in sys.argv:
        test()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    if len(args) != 3:
        print(__doc__)
        sys.exit(2)
    a, _, b = args[1].partition("|")
    asyncio.run(main(args[0], (a, b), args[2], int(opts.get("passages", 2)), int(opts.get("tours", 3)), float(opts.get("plafond", 0.6))))
