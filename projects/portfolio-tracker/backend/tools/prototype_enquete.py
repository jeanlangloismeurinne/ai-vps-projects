"""PROTOTYPE (M8, prise de recul du 2026-12-23, validée) — l'enquête d'un analyste, de bout en bout, sur UNE ligne.
Hors de tout module : il sert à juger la méthode, pas à alimenter le classeur. Transaction ANNULÉE ; seul le
carnet de faits (module `carnet`) est gardé d'un passage à l'autre, et en base avec --conserver.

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
from app.modules.carnet import contrat as CARNET  # noqa: E402

UNITES: dict[str, tuple[dict[str, int], float]] = {u: (dict(x["dimension"]), float(x["facteur"]))
                                                   for u, x in CARNET.referentiel()["unites"].items()}
CANONIQUE = {(): "sans unité", (("$", 1),): "$", (("unite", 1),): "unités", (("an", 1),): "an",
             (("$", 1), ("an", -1)): "$/an", (("an", -1), ("unite", 1)): "unités/an", (("$", 1), ("unite", -1)): "$/unité",
             (("$", 1), ("an", -1), ("unite", -1)): "$/unité/an"}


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
    debut: str = ""
    fin: str = ""
    comptes: bool = False         # établi par le code depuis les comptes de la société
    base: bool = False            # la base de la ligne (carnet) : son point de départ, établi une fois
    cle: str = ""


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
Chaque fait : "quoi" (la grandeur) ; "perimetre" (zone, population, produit, base du pourcentage, brut ou net) ; "periode" (ses mots) ; "debut" et "fin" : ses dates (AAAA-MM-JJ) si le document les donne ou si elles se déduisent sans doute du calendrier de la société, sinon "" ; "statut" : "realise" ou "prevu" ; "portee" : "societe" (ce qu'elle vend, encaisse, sert) ou "monde" (une population, un marché, le budget de ses clients) ; "lignes" : les lignes de la société que ce fait éclaire, parmi {lignes} — toutes celles concernées, vide s'il les éclaire toutes ; "unite" parmi {unites} ; "nature" : "sur_une_periode" (ventes, dépenses, investissements, clients servis pendant un temps — réalisés OU prévus) ou "a_une_date" (trésorerie, engagements, base installée, prix, taux) ; "jours_couverts" : si « sur_une_periode », le nombre de jours réellement couverts (une année, même à venir : 365 ; un trimestre : 91 ; depuis un lancement il y a cinq semaines : 35), sinon 0 ; "prevision_de_ventes_de_la_societe" : true si le fait PRÉVOIT des ventes de la société elle-même (par elle ou par un analyste), false sinon (la prévision du budget de ses clients : false) ; "role" : "meme_grandeur" si le fait est déjà une réponse à la question (une prévision de cette même ligne pour cette même année), "ingredient" sinon ; "publieur" : qui en répond, nommé comme dans la phrase, vide si c'est l'auteur du document ; "document" ; "phrase" recopiée mot pour mot, contenant le chiffre ; "ecrit" le chiffre tel qu'écrit (ou "ecrit_bas" et "ecrit_haut" pour une fourchette) ; "echelle" parmi unite (jamais « unité »), millier (thousand), million, milliard (billion), millier_de_milliards (trillion), pourcent.
Répondez par un objet JSON : {"faits": [{"quoi": "…", "perimetre": "…", "periode": "…", "debut": "2026-07-27", "fin": "2026-10-25", "statut": "realise", "portee": "societe", "lignes": ["L2"], "unite": "$", "nature": "sur_une_periode", "jours_couverts": 91, "prevision_de_ventes_de_la_societe": false, "role": "ingredient", "publieur": "", "document": "D3", "phrase": "…", "ecrit": "60.1", "echelle": "milliard"}]}"""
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
C_BASE = """Vous êtes analyste dans un fonds. Avant toute prévision, vous fixez le POINT DE DÉPART d'une ligne : ce qu'elle a vendu sur la dernière période publiée. La société ne le publie pas toujours sous ce nom ; vous l'encadrez avec des ventes qu'elle publie. On vous donne la LIGNE, les autres lignes de la société, et les VENTES PUBLIÉES de la période (V1, V2…).
1. « contient » : la ou les ventes dont la SOMME contient toute la ligne, au plus juste. Si un total égale la somme de ses parties, prenez le total, jamais les deux.
2. « retranche » : dans cette somme, ce qui n'est PAS la ligne et que la société publie ou borne. "tout": true si ce montant est étranger à la ligne en entier et compris en entier dans la somme ; false s'il ne fait que PLAFONNER la part étrangère (exemple : la ligne est un service vendu avec un appareil ; la société publie ses ventes d'appareils toutes activités confondues : la part à ôter est au plus ce montant).
3. Ne retranchez rien qui fasse partie de la ligne. Si rien n'est étranger, laissez vide.
Répondez par un objet JSON : {"raisonnement": "ce que la ligne comprend et ne comprend pas", "contient": ["V1"], "retranche": [{"id": "V4", "tout": false}], "motif": "une phrase"}"""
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
def contexte(lignes: list[str], phrase: str, autour: int = 2) -> str:
    """Le passage du document autour de la phrase citée (elle peut courir sur plusieurs lignes)."""
    def plat(x: str) -> str:
        return " ".join(x.casefold().split())
    cible = plat(phrase)
    for n in range(1, 7):
        for i in range(len(lignes) - n + 1):
            if cible in plat(" ".join(lignes[i:i + n])):
                return "\n".join(lignes[max(0, i - autour):i + n + autour])[:4000]
    return phrase


def en_terme(i: str, x: Any) -> Terme:
    """Un fait du carnet → un terme du calcul."""
    f = x.fait
    note = f" ; publié : {md(brut_publie(f)[0])} {'$' if '$' in dict(f.dimension) else 'unités'} sur {brut_publie(f)[1]:g} jours, ramené à l'année par le code" \
        if brut_publie(f) else ""
    p = f.preuve
    return Terme(i, f"{f.quoi} — {f.perimetre} — {f.periode or (f.debut + ' au ' + f.fin if f.fin else 'sans période')}"
                    f"{' (PRÉVU)' if f.statut == 'prevu' else ''}{note}", f.bas, f.central, f.haut, dict(f.dimension),
                 f"{p.rang}{' ' + p.publieur if p.publieur else ''} {p.publie_le} « {p.phrase[:240]} »"
                 + (f" ; confirmé par {len(x.confirmations)} autre(s) source(s)" if x.confirmations else ""),
                 role="contexte" if f.prevoit_ses_ventes else "ingredient", debut=f.debut, fin=f.fin, cle=f.cle)


def brut_publie(f: Any) -> tuple[float, float] | None:
    m = re.match(r"([-\d.e+]+)(?: à ([-\d.e+]+))? \S+ sur ([\d.]+) jours", f.publie)
    return None if not m else ((float(m[1]) + float(m[2] or m[1])) / 2, float(m[3]))


async def noter(objet: Any, *, carnet: Any, depot: Any, docs: Any, r: Any, emetteur: str, le: str, rangeur: Any,
                index: Mapping[str, tuple[str, str]]) -> tuple[int, list[str]]:
    """Les faits proposés, cités par M3, établis par le module carnet, rangés ; rend (nombre de nouveaux, refus)."""
    from app.modules.connaissance import contrat as M3
    from app.modules.recherche import dossier as D
    refus, neufs = [], 0
    for f in (objet.get("faits") or ()) if isinstance(objet, Mapping) else ():
        if not isinstance(f, Mapping):
            continue
        quoi = f"{f.get('quoi')} ({f.get('perimetre')})"
        ech = "unite" if str(f.get("echelle")) in ("unité", "unités") else str(f.get("echelle") or "")
        e0 = str(f.get("ecrit") or f.get("ecrit_bas") or "")
        c = await D._citation(depot, {"document": f.get("document"), "phrase": f.get("phrase"), "ecrit": e0.lstrip("-−+"), "echelle": ech},
                              unite="(0-1)" if ech == "pourcent" else "", docs=docs, r=r, emetteur=emetteur, auteur="prototype", le=le,
                              periode=str(f.get("periode") or ""), rang="", cabinet=str(f.get("publieur") or ""), date_du_cabinet="",
                              rangeur=rangeur)
        if isinstance(c, str):
            refus.append(f"{quoi} : {c}")
            continue
        doc, piece = docs[str(f.get("document"))], c[1]
        lignes = await M3.lire_lignes(depot, doc.empreinte, doc.lecteur)
        try:
            fait = CARNET.etablir({**f, "echelle": ech, "prevoit_ses_ventes": f.get("prevision_de_ventes_de_la_societe"),
                                   "lignes": [list(index[x]) for x in f.get("lignes") or () if x in index]},
                                  emetteur=emetteur, lignes_connues=tuple(index.values()), le=le,
                                  preuve=CARNET.Preuve(document=doc.empreinte, adresse=doc.adresse, publie_le=doc.publie_le, rang=piece.rang,
                                                       publieur=piece.cabinet, phrase=piece.extrait, passage=contexte(list(lignes), piece.extrait)))
        except CARNET.FaitRefuse as exc:
            refus.append(f"{quoi} : {exc}")
            continue
        neufs += await CARNET.noter(carnet, fait) is not None
    return neufs, refus


async def relever(modele: Any, message: str, **kw: Any) -> tuple[int, list[str]]:
    """Lire, vérifier, renvoyer UNE fois les faits refusés avec leur motif ; rend les refus restants."""
    sys_ = "Vous êtes analyste financier. Vous répondez en JSON."
    o, _ = await modele.completer(modele=MODELE, consigne=sys_, message=message, temperature=0, max_jetons=16000)
    n1, refus = await noter(o, **kw)
    if not refus:
        return n1, []
    o, _ = await modele.completer(modele=MODELE, consigne=sys_, temperature=0, max_jetons=16000, message=message
                                  + "\n\nCES FAITS ONT ÉTÉ REFUSÉS PAR LA VÉRIFICATION :\n- " + "\n- ".join(refus)
                                  + "\n\nRendez SEULEMENT ces faits, corrigés : la phrase (ou la ligne de tableau) recopiée telle quelle, qui contient "
                                    "le chiffre exactement comme il y est écrit. Abandonnez ceux que vous ne pouvez pas citer.")
    n2, reste = await noter(o, **kw)
    print(f"   {n1} notés ; renvoi : {len(refus)} refusés, {n2} récupérés")
    return n1 + n2, reste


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
    faits: dict[str, Terme] = {}          # d'abord les comptes établis, puis le carnet
    carnet = partage["carnet"]
    index = {f"L{n}": tuple(x.cle) for n, x in enumerate((x for x in k.lignes if x.genre == "revenu"), 1)}
    noms = "; ".join(f"{i} = {D._nom(k, c_)}" for i, c_ in index.items())
    pub = {x.id: x for x in k.colonnes_publiees()}
    lancement = False                     # la ligne vient de naître : un trimestre entier ne dit pas son rythme
    for x in k.cases:                       # les comptes déjà établis : au carnet, sans modèle
        if x.ligne == ligne and x.variable == "chiffre_affaires_de_la_ligne" and x.colonne in pub and x.central:
            q = pub[x.colonne]
            avant = [z.central for z in k.cases if z.ligne == ligne and z.variable == x.variable and z.colonne in pub
                     and pub[z.colonne].fin < q.debut]
            if any(z is not None for z in avant) and not any(avant):
                lancement = True
                print(f"   (comptes : première période de vente, durée réelle inconnue — laissée au carnet : {md(x.central)} $)")
                continue
            from datetime import date
            j = (date.fromisoformat(q.fin) - date.fromisoformat(q.debut)).days + 1
            i = f"F{len(faits) + 1}"
            v = x.central * 365.25 / j
            faits[i] = Terme(i, f"ventes de la ligne du {q.debut} au {q.fin} — publié : {md(x.central)} $ sur {j} jours, ramené à "
                                "l'année par le code", v, v, v, {"$": 1, "an": -1}, "comptes de la société (classeur)",
                             debut=q.debut, fin=q.fin, comptes=True)
    tr = sorted((x for x in k.cases if x.ligne == ligne and x.variable == "chiffre_affaires_de_la_ligne" and x.colonne in pub
                 and pub[x.colonne].genre == "trimestre" and x.central), key=lambda x: pub[x.colonne].fin)
    for x0, x1 in zip(tr, tr[1:]):          # la croissance d'un trimestre sur l'autre se calcule, elle ne se cherche pas
        g_, i = x1.central / x0.central - 1, f"F{len(faits) + 1}"
        faits[i] = Terme(i, f"croissance des ventes de la ligne d'un trimestre sur l'autre, trimestre clos le {pub[x1.colonne].fin}, "
                            "calculée par le code", g_, g_, g_, {}, "comptes de la société (classeur)",
                         debut=pub[x1.colonne].debut, fin=pub[x1.colonne].fin, comptes=True)
    unites = ", ".join(UNITES)
    GB = __import__("prototype_gabarits")
    besoins = "\n".join(f"- {n} ({v['quand']}) : " + " ; ".join(x[1] for x in v["cases"].values()) for n, v in GB.GAB.items())

    def carnet_msg(texte: str) -> str:
        return (f"SOCIÉTÉ : {fiche.raison_sociale}\n\n{texte}\n\n" + C_CARNET.replace("{max}", "25").replace("{unites}", unites).replace("{lignes}", noms)
                + f"\n\nLE CALCUL AURA BESOIN, selon le chemin que les faits permettront, de :\n{besoins}\nTraduisez ces besoins dans les termes "
                  "du métier de cette société avant de chercher (un « client » peut être un patient, un abonné, un opérateur ; « combien de temps "
                  f"il paie » : une durée de traitement, d'abonnement, d'usage).\n\nQUESTION\n{question}")
    comptes = dict(faits)
    contestes: list[Any] = []
    contredits: list[str] = []
    socle: list[Any] = [None]             # la base de la ligne, si les comptes n'en ont pas

    async def relire() -> None:
        """Le carnet de la ligne, tel qu'il est maintenant : comptes d'abord, puis faits, les plus récents d'abord."""
        lu = await CARNET.lire(carnet, emetteur, le=le, ligne=ligne)
        faits.clear()
        faits.update(comptes)
        if socle[0] is not None:
            z = socle[0]
            jz = (date.fromisoformat(z.fin) - date.fromisoformat(z.debut)).days + 1
            faits["F1"] = Terme("F1", f"BASE DE LA LIGNE, du {z.debut} au {z.fin} : ce que la ligne exacte a vendu — publié : {md(z.central * jz / 365.25)} $ "
                                      f"sur {jz} jours, ramené à l'année par le code", z.bas, z.central, z.haut, {"$": 1, "an": -1},
                                f"établie une fois au carnet : {z.motif}", debut=z.debut, fin=z.fin, comptes=True, base=True)
        ids = {}
        for x in lu.faits[:90]:
            i = ids[x.rang] = f"F{len(faits) + 1}"
            faits[i] = en_terme(i, x)
        for z in lu.contradictions:         # le modèle voit le désaccord là où il lit le chiffre
            for a, b in ((z.a, z.b), (z.b, z.a)):
                if a in ids and b in ids:
                    t = faits[ids[a]]
                    faits[ids[a]] = replace(t, quoi=f"[CONTREDIT PAR {ids[b]}] {t.quoi}")
        contredits[:] = [z.motif for z in lu.contradictions]
        contestes[:] = [x for x in lu.faits if x.fait.prevoit_ses_ventes]

    def deja() -> str:
        return ("\n\nDÉJÀ AU CARNET (ne les relevez pas de nouveau ; cherchez ce qui manque)\n"
                + "\n".join(f"- {x.quoi[:170]}" for x in faits.values())) if faits else ""
    await relire()
    herites = len(faits) - len(comptes)
    ch = partage.setdefault("dossier", await M8.chemise(depot, emetteur=emetteur, fiche_emetteur=fiche))
    import hashlib
    signature = hashlib.sha256("|".join(sorted(x.empreinte for x in ch.documents)).encode()).hexdigest()[:12]
    lectures = [n for n in await carnet.notes(emetteur) if n["genre"] == "recherche" and n["contenu"]["cherchait"] == f"dossier {signature} {ligne}"]
    neufs, rf = 0, []
    if len(lectures) < 2:              # une première lecture, puis une seconde pour ce qui a échappé ; ensuite le dossier est noté
        neufs, rf = await relever(modele, carnet_msg(ch.texte) + deja(), carnet=carnet, depot=depot, docs={x.id: x for x in ch.documents}, r=r,
                                  emetteur=emetteur, le=le, rangeur=G._rangeur_du_dossier(), index=index)
        await CARNET.noter_recherche(carnet, emetteur, mots=f"dossier {signature} {ligne[0]} {ligne[1]} lecture {'un' if not lectures else 'deux'}",
                                     cherchait=f"dossier {signature} {ligne}", documents=len(ch.documents), faits=neufs, le=le)
    await relire()
    print(f"\n## 1. Carnet : {herites} faits hérités, {neufs} nouveaux du dossier{' (déjà lu deux fois)' if len(lectures) >= 2 else ''}, {len(rf)} refus")
    for x in rf:
        print("   refus :", x[:260])

    if not lancement and not any(x.comptes and x.dim == {"$": 1, "an": -1} for x in comptes.values()):
        socle[0] = await CARNET.base_de(carnet, emetteur, ligne)
        if socle[0] is None:
            n_, _ = await relever(modele, carnet_msg(ch.texte) + "\n\nNE RELEVEZ QUE les ventes publiées du dernier TRIMESTRE complet (avec ses dates) qui "
                                  f"contiennent, composent ou bornent la ligne « {lg.nom} » : le segment, ses sous-catégories, et la ventilation des ventes de "
                                  "TOUTE la société par nature telle qu'au compte de résultat (produits, services), qui borne ce que la ligne n'est pas. Dix au plus.", carnet=carnet, depot=depot,
                                  docs={x.id: x for x in ch.documents}, r=r, emetteur=emetteur, le=le, rangeur=G._rangeur_du_dossier(), index=index)
            tout = await CARNET.lire(carnet, emetteur, le=le)
            v_ = [x.fait for x in tout.faits if dict(x.fait.dimension) == {"$": 1, "an": -1} and x.fait.statut == "realise" and x.fait.debut
                  and x.fait.portee == "societe"]
            def jours_(f: Any) -> int:
                return (date.fromisoformat(f.fin) - date.fromisoformat(f.debut)).days + 1
            siens = [f for f in v_ if tuple(ligne) in f.lignes and jours_(f) >= 80]      # un trimestre au moins : ni un lancement, ni un rachat
            derniere = max((f.fin for f in siens), default="")
            debut_ = max((f.debut for f in siens if f.fin == derniere), default="")
            vus: dict[str, Any] = {}
            for f in v_:
                if (f.debut, f.fin) == (debut_, derniere) and not any(abs(z.central - f.central) <= 1e-3 * f.central for z in vus.values()):
                    vus[f"V{len(vus) + 1}"] = f
            print(f"   base de la ligne à établir : {n_} faits relevés, {len(vus)} ventes publiées du {debut_} au {derniere}")
            for i, f in vus.items():
                print(f"      {i} = {f.publie} — {f.quoi[:80]} — {f.perimetre[:80]}")
            msg_ = (f"LIGNE\n{lg.nom}\n\nAUTRES LIGNES DE LA SOCIÉTÉ\n{noms}\n\nVENTES PUBLIÉES DU {debut_} AU {derniere}\n"
                    + "\n".join(f"{i} = {f.publie} — {f.quoi} — {f.perimetre} — « {f.preuve.phrase[:160]} »" for i, f in vus.items()))
            bases: dict[Any, list[Any]] = {}
            for rep in await asyncio.gather(*(modele.completer(modele=MODELE, consigne=C_BASE, message=msg_, temperature=0.3, max_jetons=6000) for _ in range(5))):
                o_ = rep[0]
                try:
                    z = CARNET.etablir_base(tout, ligne=ligne, contient=[vus[i].cle for i in o_.get("contient") or ()],
                                            retranche=[(vus[x["id"]].cle, bool(x.get("tout"))) for x in o_.get("retranche") or ()],
                                            motif=str(o_.get("motif") or ""), auteur="systeme", le=le)
                    bases.setdefault((frozenset(o_["contient"]), frozenset((x["id"], bool(x.get("tout"))) for x in o_.get("retranche") or ())), []).append(z)
                except (CARNET.FaitRefuse, KeyError, TypeError) as exc:
                    print("      base refusée :", str(exc)[:160])
            for q_, zs in bases.items():
                print(f"      {len(zs)} sur 5 : contient {sorted(q_[0])}, retranche {sorted(q_[1])} → {md(zs[0].bas)} à {md(zs[0].haut)} $/an — {zs[0].motif[:200]}")
            mieux = max(bases.values(), key=len, default=[])
            if len(mieux) >= 3:
                await CARNET.noter_base(carnet, mieux[0])
                socle[0] = mieux[0]
            else:
                print("      AUCUNE MAJORITÉ : base à trancher par vous")
        if socle[0] is not None:
            print(f"   base de la ligne : {md(socle[0].bas)} / {md(socle[0].central)} / {md(socle[0].haut)} $/an, du {socle[0].debut} au {socle[0].fin} — {socle[0].motif[:200]}")
        await relire()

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
        retire = GB.exclure(poses)
        if retire:
            print(f"   {retire} retiré : un parc de clients est publié, ses seules arrivées ne font pas le chiffre d'affaires")
        for n, (x, g) in poses.items():
            GB.par_les_comptes(n, x, faits, milieu.year - 1)
        rendus = await asyncio.gather(*(GB.juger(appel, question, n, x, faits, sys.modules[__name__], milieu, 5)
                                        for n, (x, _) in poses.items()), return_exceptions=True)
        for (n, (x, g)), rendu_ in zip(poses.items(), rendus):
            if isinstance(rendu_, GB.Non):
                print("  ", rendu_)
                continue
            if isinstance(rendu_, BaseException):
                raise rendu_
            J, rp = rendu_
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
        mots_du_tour: list[tuple[str, str]] = []
        for n, t in enumerate(manques, 1):
            rc = next((x for x in mo.get("recherches") or () if x.get("id") == f"M{n}"), {})
            mots = str(rc.get("mots") or "")
            print(f"   manque : {t.quoi[:90]} = {str(rc.get('traduction'))[:170]} → « {mots} »")
            cherches.append(t.quoi)
            manques[n - 1] = replace(t, quoi=str(rc.get("traduction") or t.quoi))
            if DH.motif_sujet(mots, None):
                continue
            avant_ = await CARNET.deja_cherche(carnet, emetteur, mots, le=le)
            if avant_:
                print(f"      déjà cherché le {avant_['le']} ({avant_['documents']} documents, {avant_['faits']} faits) : pas repayé")
                continue
            mots_du_tour.append((mots, t.quoi))
            d = M8.DemandeAuDehors(genre="chiffres_de_marche", sujet=mots, depuis=DH.depuis(le, 18), hypotheses=(), origine="prototype")
            rep = await R.collecter(d.demande(emetteur), depot=rdep, emetteurs_depot=edep, outils=partage["outils"], le=le)
            partage["web"] += rep.depense.web_usd + rep.depense.modeles_usd
            demandes.append(d)
        await R.evaluer_les_sources_rencontrees(depot=rdep, emetteurs_depot=edep, evaluateur=partage["ev"], le=le, emetteur=emetteur)
        fiche = await E.lire_fiche(edep, emetteur)
        await M3.lire_documents(depot, recueil_depot=rdep, emetteur=emetteur, le=le)
        ch2, _ = await DH.chemise(depot, demandes, await R.lire_recueil(rdep, emetteur), emetteur=emetteur, fiche_emetteur=fiche)
        neufs = 0
        if ch2.documents:
            neufs, rf = await relever(modele, carnet_msg(ch2.texte) + deja() + "\n\nNE RELEVEZ QUE les faits qui répondent à ceci, dix au plus : "
                                      + " ; ".join(t.quoi for t in manques), carnet=carnet, depot=depot, docs={x.id: x for x in ch2.documents}, r=r,
                                      emetteur=emetteur, le=le, rangeur=DH.rangeur(fiche), index=index)
            for x in rf:
                print("   refus :", x[:220])
        for mots, quoi in mots_du_tour:
            await CARNET.noter_recherche(carnet, emetteur, mots=mots, cherchait=quoi, documents=len(ch2.documents), faits=neufs, le=le)
        await relire()
        print(f"   {len(ch2.documents)} documents lus, {len(ch2.omis)} écartés, {neufs} faits nouveaux")
        if not neufs:
            print("   (rien de neuf : arrêt)")
            break

    print("\n## 3. Carnet final\n" + carnet_texte(faits))
    print(f"\n   {len(contredits)} contradiction(s) au carnet, à trancher par vous" + "".join(f"\n      - {x}" for x in contredits))
    print("\n## 4. Estimation")
    reps = []
    cs = k.case(tuple(r["repere"]["ligne"]), str(r["repere"]["consensus"]), col)
    if cs is not None and cs.haut:
        reps.append(O.Borne(f"consensus des analystes pour TOUTE la société, {col}", cs.haut, O.PLAFOND, ferme=True))
        lu = k.case(ligne, "chiffre_affaires_de_la_ligne", pubs[-1].id) if pubs else None
        tot = next((x.total for x in k.raccords if x.colonne == pubs[-1].id), None) if pubs else None
        if lu is not None and lu.central and tot:
            reps.append(O.Borne(f"consensus × poids actuel de la ligne ({100 * lu.central / tot:.0f} %)", cs.central * lu.central / tot, O.REPERE))
    tiers = []
    for x in contestes:
        f = x.fait
        if dict(f.dimension) == cible and f.fin[:4] == str(milieu.year):
            if f.lignes == (tuple(ligne),):
                tiers.append((f.central, f.preuve.publieur or f.preuve.adresse[:40]))
            else:
                print(f"   prévision d'un périmètre plus large : {md(f.central)} $/an — {f.quoi[:80]} — {f.perimetre[:80]} ({f.preuve.publieur})")
    if tiers:                              # une seule borne : la médiane des prévisions de tiers pour cette ligne et cette année
        import statistics
        reps.append(O.Borne(f"médiane de {len(tiers)} prévision(s) de tiers pour cette ligne ({', '.join(sorted({q for _, q in tiers}))[:80]})",
                            statistics.median(v for v, _ in tiers), O.REPERE))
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


async def main(emetteur: str, ligne: tuple[str, str], col: str, passages: int, tours: int, plafond: float, conserver: bool) -> None:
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
    carnet = CARNET.DepotMemoire()
    async with get_db_session() as conn:
        for n in await CARNET.depot_base(conn).notes(emetteur):
            await carnet.ranger({x: n[x] for x in ("emetteur", "genre", "cle", "le", "contenu")})
    partage["carnet"], conserves = carnet, len(await carnet.notes(emetteur))
    print(f"carnet de {emetteur} : {conserves} notes en base")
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
            notes = await carnet.notes(emetteur)
            if conserver:
                async with get_db_session() as conn, conn.transaction():
                    for n in notes[conserves:]:
                        await CARNET.depot_base(conn).ranger(n)
            print(f"\n  carnet : {len(notes)} notes ({len(notes) - conserves} de ce passage{', conservées en base' if conserver else ', NON conservées'})")
            conserves = len(notes)
        print("\n\n## Bilan des passages")
        for n, f in enumerate(fins, 1):
            print(f"  passage {n} : {len(f['faits'])} faits ; " + (" ; ".join(f"{b.nom} {md(b.bas)} / {md(b.central)} / {md(b.haut)}" for b in f["bons"]) or "AUCUNE ESTIMATION"))
        print(f"  dépense : modèle {modele.total:.4f} $ ; web {partage['web']:.4f} $ ; évaluation de sources {partage['eval']:.4f} $")
    finally:
        await close_pool()


def test() -> None:
    F = {"F1": Terme("F1", "patients", 100, 100, 100, {"unite": 1, "an": -1}), "F2": Terme("F2", "prix", 9, 10, 11, {"$": 1, "unite": -1, "an": -1}),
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
    asyncio.run(main(args[0], (a, b), args[2], int(opts.get("passages", 2)), int(opts.get("tours", 3)), float(opts.get("plafond", 0.6)),
                     "--conserver" in sys.argv))
