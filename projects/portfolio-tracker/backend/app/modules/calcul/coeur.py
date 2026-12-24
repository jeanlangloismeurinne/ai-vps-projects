"""Le calculateur (pur) : une formule, ses briques, ses unités, sa fourchette. Voir `contrat.py`."""
from __future__ import annotations

import ast
import json
import math
import re
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

from . import contrat as C

Dim = dict[str, int]
_NOMS = {(): "sans unité", (("$", 1),): "$", (("unite", 1),): "unités", (("an", 1),): "an", (("$", 1), ("an", -1)): "$/an",
         (("an", -1), ("unite", 1)): "unités/an", (("$", 1), ("unite", -1)): "$/unité", (("$", 1), ("an", -1), ("unite", -1)): "$/unité/an"}
BRIQUES = {"prolonger": "prolonger(F, J) : le rythme F, observé sur une période datée, amené au milieu de la fenêtre avec la croissance J PAR TRIMESTRE",
           "suivre": "suivre(BUDGET_FENETRE, BUDGET_RECENT, VENTES, J) : le budget des clients pour la fenêtre × la part que la ligne en reçoit (VENTES ÷ BUDGET_RECENT, "
                     "sur la MÊME période) × J, l'évolution de cette part (unité « ratio »)",
           "moyenne": "moyenne(A, B) : la moyenne de deux grandeurs de même unité (parc du début et de la fin de l'année)",
           "net": "net(PRIX, J) : un prix affiché, moins la remise J (unité « remise ») : ce qui est encaissé"}


@lru_cache(maxsize=1)
def _charge() -> str:
    return (Path(__file__).parent / "referentiel.json").read_text(encoding="utf-8")


def referentiel() -> dict[str, Any]:
    r = json.loads(_charge())
    valider(r)
    return r


def valider(r: Mapping[str, Any]) -> None:
    if any(int(r[k]) < 1 for k in ("jours_min_d_un_rythme", "jours_d_ecart_de_periode", "tours_max", "preuve_min")) or float(r["jours_par_trimestre"]) <= 0:
        raise ValueError("calcul : seuils > 0")
    if any(int(r[k]) < 1 or int(r[k]) % 2 == 0 for k in ("avis", "jugements")):
        raise ValueError("calcul : avis et jugements en nombre impair (majorité, médiane)")
    if any(not x.get("definition") for x in r["unites_propres"].values()):
        raise ValueError("calcul : chaque unité propre a sa définition")
    if not float(r["ecart_a_trancher"]) > 1 or not r["fiche_de_methode"]:
        raise ValueError("calcul : écart à trancher > 1 et fiche de méthode non vide")


def nom_dim(d: Mapping[str, int]) -> str:
    reste = {k: v for k, v in d.items() if k != "marche"}
    nom = _NOMS.get(tuple(sorted(reste.items())), " × ".join(f"{k}^{v}" for k, v in sorted(reste.items())))
    m = d.get("marche", 0)
    return nom + ("" if not m else " du marché" if m == 1 else " servie par la société" if m == -1 else f" × marché^{m}")


def jours(g: C.Grandeur) -> int:
    return (date.fromisoformat(g.fin) - date.fromisoformat(g.debut)).days + 1 if g.debut and g.fin else 0


def debut_d_activite(g: C.Grandeur) -> bool:
    """Un flux (jamais un prix) observé sur trop peu de jours pour être le rythme d'une année."""
    d = dict(g.dimension)
    return g.genre == C.FAIT and d.get("an") == -1 and d.get("unite", 0) >= 0 and 0 < jours(g) < int(referentiel()["jours_min_d_un_rythme"])


_REPRESENTE = re.compile(r"\brepresent\w*|\baccount\w*\s+for|\breprésent\w*|\bsoit\b", re.I)


def deja_compris(volume: C.Grandeur, part: C.Grandeur) -> bool:
    """« 56,000 patients, representing more than 90% of diagnoses » : la part décrit CE volume, elle ne le réduit pas. Les multiplier
    compterait la restriction deux fois (constaté le 2026-12-23 sur trois lignes de RVMD)."""
    dv, dp = dict(volume.dimension), dict(part.dimension)
    if dv.get("unite", 0) <= 0 or dp or not 0 < part.central < 1:
        return False
    a, b = (re.search(r"«\s*(.*?)\s*»", g.origine, re.S) for g in (volume, part))
    if not a or not b:
        return False
    x, y = (" ".join(m[1].casefold().split()) for m in (a, b))
    return bool(_REPRESENTE.search(x if len(x) >= len(y) else y)) and (x in y or y in x)


def _milieu(debut: str, fin: str) -> float:
    return (date.fromisoformat(debut).toordinal() + date.fromisoformat(fin).toordinal()) / 2


def distance(g: C.Grandeur, q: C.Question) -> float:
    """Trimestres du milieu de la période observée au milieu de la fenêtre."""
    return (_milieu(q.debut, q.fin) - _milieu(g.debut, g.fin)) / float(referentiel()["jours_par_trimestre"])


def _mul(a: Dim, b: Dim, s: int) -> Dim:
    return {k: v for k in {*a, *b} if (v := a.get(k, 0) + s * b.get(k, 0))}


def noms(formule: str) -> set[str]:
    try:
        arbre = ast.parse(formule, mode="eval")
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise C.FormuleRefusee(f"formule illisible : {exc}") from None
    fonctions = {id(n.func) for n in ast.walk(arbre) if isinstance(n, ast.Call)}
    return {n.id for n in ast.walk(arbre) if isinstance(n, ast.Name) and id(n) not in fonctions}


def _valeur(formule: str, t: Mapping[str, C.Grandeur], val: Mapping[str, float], q: C.Question) -> tuple[float, Dim, list[str]]:
    lectures: list[str] = []
    dep = next((g for g in t.values() if g.depart), None)

    def terme(n: ast.AST, brique: str) -> C.Grandeur:
        if not isinstance(n, ast.Name) or n.id not in t:
            raise C.FormuleRefusee(f"{brique} prend des termes du carnet ou des jugements, pas une expression")
        return t[n.id]

    def appel(n: ast.Call) -> tuple[float, Dim]:
        nom = n.func.id if isinstance(n.func, ast.Name) else ""
        if nom not in BRIQUES or n.keywords or len(n.args) != (4 if nom == "suivre" else 2):
            raise C.FormuleRefusee(f"brique inconnue ou mal écrite ; les briques : {' ; '.join(BRIQUES.values())}")
        if nom == "prolonger":
            f, g = terme(n.args[0], nom), terme(n.args[1], nom)
            if not jours(f) or dict(f.dimension).get("an") != -1:
                raise C.FormuleRefusee(f"prolonger : « {f.id} » n'est pas un rythme observé sur une période datée")
            if g.genre != C.JUGEMENT or g.unite != "croissance":
                raise C.FormuleRefusee(f"prolonger : « {g.id} » doit être un jugement d'unité « croissance », par trimestre")
            if dep is not None and "$" in dict(f.dimension) and f.id != dep.id:
                raise C.FormuleRefusee(f"prolonger part du point de départ de la ligne, {dep.id}, pas de {f.id}")
            nq = distance(f, q)
            if nq <= 0:
                raise C.FormuleRefusee(f"prolonger : « {f.id} » n'est pas antérieur à la fenêtre")
            if nq > float(referentiel()["trimestres_max_de_prolongation"]):
                raise C.FormuleRefusee(f"prolonger : {nq:.0f} trimestres séparent « {f.id} » de la fenêtre ; un rythme trimestriel ne se prolonge pas si loin : comptez des "
                                       "clients ou un budget")
            if val[g.id] <= -1:
                raise C.FormuleRefusee(f"prolonger : « {g.id} » fait tomber l'activité à zéro")
            lectures.append(f"{f.id} × (1 + {g.id}) ^ {nq:.1f} : la croissance PAR TRIMESTRE composée sur {nq:.1f} trimestres, du milieu de la période observée "
                            "au milieu de la fenêtre")
            return val[f.id] * (1 + val[g.id]) ** nq, dict(f.dimension)
        if nom == "suivre":
            vise, recent, ventes, j = (terme(x, nom) for x in n.args)
            if any(dict(x.dimension).get("marche") != 1 or not jours(x) for x in (vise, recent)) or vise.dimension != recent.dimension:
                raise C.FormuleRefusee("suivre : deux budgets du marché, datés, de même unité")
            if dict(ventes.dimension) != {k: v for k, v in vise.dimension if k != "marche"} or not jours(ventes):
                raise C.FormuleRefusee(f"suivre : « {ventes.id} » n'est pas une vente de la société sur une période datée")
            if not vise.debut <= date.fromordinal(int(_milieu(q.debut, q.fin))).isoformat() <= vise.fin:
                raise C.FormuleRefusee(f"suivre : « {vise.id} » ne couvre pas le milieu de la fenêtre")
            tol = int(referentiel()["jours_d_ecart_de_periode"])

            def memes(x: C.Grandeur) -> bool:
                return all(abs((date.fromisoformat(a) - date.fromisoformat(b)).days) <= tol for a, b in ((recent.debut, x.debut), (recent.fin, x.fin)))
            if not memes(ventes):
                bons = [k for k, x in t.items() if x.genre == C.FAIT and x.dimension == ventes.dimension and jours(x) and memes(x)]
                raise C.FormuleRefusee(f"suivre : « {recent.id} » ({recent.debut} au {recent.fin}) et « {ventes.id} » ({ventes.debut} au {ventes.fin}) ne portent pas "
                                       "sur la même période" + (f" ; portent sur celle du budget : {', '.join(bons)}" if bons else ""))
            if j.genre != C.JUGEMENT or j.unite != "ratio":
                raise C.FormuleRefusee(f"suivre : « {j.id} » doit être un jugement d'unité « ratio »")
            part = val[ventes.id] / val[recent.id]
            lectures.append(f"la ligne reçoit {100 * part:.0f} % du budget de ses clients sur la même période ; ce budget est multiplié par "
                            f"{val[vise.id] / val[recent.id]:.2f} d'ici la fenêtre")
            return val[vise.id] * part * val[j.id], dict(ventes.dimension)
        if nom == "moyenne":
            (a, da), (b, db) = ev(n.args[0]), ev(n.args[1])
            if da != db:
                raise C.FormuleRefusee(f"moyenne de « {nom_dim(da)} » et de « {nom_dim(db)} »")
            return (a + b) / 2, da
        (p, dp), r = ev(n.args[0]), terme(n.args[1], nom)
        x = val[r.id]
        if dp.get("$") != 1 or r.unite != ("remise" if r.genre == C.JUGEMENT else "part") or not 0 <= x < 1:
            raise C.FormuleRefusee("net : un prix, puis une remise (un jugement d'unité « remise », ou un fait qui publie la remise)")
        return p * (1 - x), dp

    def ev(n: ast.AST) -> tuple[float, Dim]:
        if isinstance(n, ast.Constant):
            if n.value != 1 or isinstance(n.value, bool):
                raise C.FormuleRefusee(f"le nombre {n.value!r} est écrit en dur : un fait du carnet ou un jugement déclaré (durées et rythmes "
                                       "sont déjà ramenés à l'année)")
            return 1.0, {}
        if isinstance(n, ast.Name):
            if n.id not in t:
                raise C.FormuleRefusee(f"« {n.id} » n'est ni un fait du carnet ni un jugement déclaré")
            g = t[n.id]
            if g.unite == "croissance":
                raise C.FormuleRefusee(f"« {g.id} » est une croissance : elle ne s'emploie que dans prolonger ; pour une évolution d'une année sur "
                                       "l'autre, un jugement d'unité « ratio »")
            if g.unite == "remise":
                raise C.FormuleRefusee(f"« {g.id} » est une remise : elle ne s'emploie que dans net(PRIX, {g.id})")
            return val[n.id], dict(g.dimension)
        if isinstance(n, ast.Call):
            return appel(n)
        if isinstance(n, ast.BinOp):
            (a, da), (b, db) = ev(n.left), ev(n.right)
            if isinstance(n.op, (ast.Add, ast.Sub)):
                if da != db:
                    raise C.FormuleRefusee(f"addition de « {nom_dim(da)} » et de « {nom_dim(db)} »")
                return (a + b if isinstance(n.op, ast.Add) else a - b), da
            if isinstance(n.op, ast.Mult):
                return a * b, _mul(da, db, 1)
            if isinstance(n.op, ast.Div):
                if b == 0:
                    raise C.FormuleRefusee("division par zéro")
                if db.get("marche"):
                    raise C.FormuleRefusee("on ne divise pas par un volume du marché à la main : la brique suivre vérifie que les périodes sont les mêmes")
                return a / b, _mul(da, db, -1)
        raise C.FormuleRefusee("seuls + − × ÷, les parenthèses et les briques sont permis")
    v, d = ev(ast.parse(formule, mode="eval").body)
    return v, d, lectures


def calculer(nom: str, formule: str, grandeurs: Mapping[str, C.Grandeur], question: C.Question, *, raisonnement: str = "") -> C.Calcul:
    formule = formule.replace("×", "*").replace("÷", "/").replace("−", "-").strip()
    util = sorted(noms(formule))
    t = dict(grandeurs)
    for k in util:
        g = t.get(k)
        if g is None:
            continue                       # nommé par `_valeur`
        if g.genre == C.PREVISION:
            raise C.FormuleRefusee(f"« {k} » est déjà la réponse d'un tiers : il recoupe, il n'entre pas dans la formule")
        if debut_d_activite(g):
            raise C.FormuleRefusee(f"« {k} » est observé sur {jours(g)} jours : un lancement n'est pas le rythme d'une année")
    for a in util:
        for b in util:
            if a in t and b in t and t[a].genre == t[b].genre == C.FAIT and deja_compris(t[a], t[b]):
                raise C.FormuleRefusee(f"« {b} » décrit « {a} » (« {a} » EST cette part du total) : les multiplier compte la restriction deux fois")
    c = {k: g.central for k, g in t.items()}
    v, d, lectures = _valeur(formule, t, c, question)
    if not any(t[k].genre == C.FAIT for k in util):
        raise C.FormuleRefusee("aucun fait du carnet dans la formule")
    if not any(t[k].genre == C.JUGEMENT for k in util):
        raise C.FormuleRefusee("aucun jugement : la fenêtre est à venir, l'évolution d'ici là est un jugement explicite, avec sa fourchette")
    if d.get("marche") and {k: v for k, v in d.items() if k != "marche"} == dict(question.dimension):
        raise C.FormuleRefusee("la formule rend ce que fait TOUT le marché : il manque la part que la société sert (un jugement d'unité « part_servie »), ou "
                               "la brique suivre" if d["marche"] > 0 else
                               "la part servie s'applique à un volume du marché, pas à ce que la société vend déjà")
    if d != dict(question.dimension):
        # Le terme en trop se lit : chaque terme avec son unité, la durée et le « par an » compris.
        detail = " ; ".join(f"{k} [{nom_dim(dict(t[k].dimension))}]" for k in util)
        raise C.FormuleRefusee(f"la formule donne « {nom_dim(d)} », on attend « {nom_dim(dict(question.dimension))} » — vos termes : {detail}. Des arrivées par an "
                               "× UNE durée × un prix par an donnent des ventes par an ; un parc × un prix par an aussi, sans durée")
    if not math.isfinite(v) or v <= 0:
        raise C.FormuleRefusee("résultat nul, négatif ou infini")
    moins = plus = 0.0
    poids = []
    for k in util:
        xs = [_valeur(formule, t, {**c, k: b}, question)[0] for b in (t[k].bas, t[k].haut)]
        lo, hi = min(*xs, v), max(*xs, v)
        if lo <= 0:
            raise C.FormuleRefusee(f"« {k} » à l'une de ses bornes rend un résultat nul ou négatif")
        moins, plus = moins + math.log(v / lo) ** 2, plus + math.log(hi / v) ** 2
        poids.append((k, math.log(hi / lo) ** 2))
    tot = sum(p for _, p in poids) or 1.0
    return C.Calcul(nom, formule, raisonnement, v * math.exp(-math.sqrt(moins)), v, v * math.exp(math.sqrt(plus)), tuple(t[k] for k in util),
                    tuple(sorted(((k, p / tot) for k, p in poids), key=lambda z: (-z[1], z[0]))), tuple(lectures))


def clientele(c: C.Calcul) -> tuple[float, float] | None:
    """(clients possibles, clients servis) par an qu'implique un calcul « clients possibles × part servie × … » ; None si la formule
    n'est pas un simple produit."""
    arbre = ast.parse(c.formule, mode="eval").body
    if any(isinstance(n, ast.BinOp) and not isinstance(n.op, ast.Mult) or isinstance(n, ast.Call) and getattr(n.func, "id", "") != "net" for n in ast.walk(arbre)):
        return None
    sert = [g for g in c.termes if g.unite == "part_servie"]
    vol = [g for g in c.termes if dict(g.dimension).get("marche") == 1 and dict(g.dimension).get("unite") == 1]
    if len(sert) != 1 or len(vol) != 1:
        return None
    x = vol[0].central
    for g in c.termes:
        if not g.dimension and g.unite != "remise":
            x *= g.central
    return x, x * sert[0].central


def concilier(trios: list[tuple[float, float, float]]) -> tuple[float, float, float]:
    """Plusieurs chemins, un chiffre : moyenne des logarithmes pondérée par la précision, fourchette au moins égale à leur écart."""
    if len(trios) == 1:
        return trios[0]
    w = [1 / max(math.log(h / b) / 2, 0.05) ** 2 for b, _, h in trios]
    m = math.exp(sum(x * math.log(c) for x, (_, c, _) in zip(w, trios)) / sum(w))
    e = max(math.sqrt(1 / sum(w)), *(abs(math.log(c / m)) for _, c, _ in trios))
    return m * math.exp(-e), m, m * math.exp(e)
