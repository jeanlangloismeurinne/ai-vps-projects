"""Faut-il chiffrer cette ligne à part ? Le conseil de découpage, activité par activité.

*Ce que ferait un vrai fonds* : on sépare une ligne quand la société dit combien elle pèse, quand elle ne croît pas comme le reste, et quand cela change le total ; on
suit sans la chiffrer celle dont on ne connaît que l'humeur ; on fond les autres. Un seul axe par activité : l'autre sert de contrôle. Constaté le 2026-12-24 : une carte
découpait une activité par modèle économique et en gardait douze gammes sans une vente publiée, alors que le rapport annuel donnait le poids de chaque marché final.

Le modèle relève les découpages QUE LA SOCIÉTÉ PUBLIE, phrase à l'appui ; il ne donne ni avis ni estimation. Le code vérifie chaque citation, puis conseille : le conseil se
recalcule à chaque lecture, sur la carte et les comptes d'aujourd'hui. Rien n'est appliqué : ce sont des gestes proposés, à votre main.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

from app.modules.connaissance import contrat as K

from . import coeur
from . import contrat as C

A_PART, SUIVRE, FONDRE = "a_part", "suivre", "fondre"
VENTES, COMMANDES, DEMANDE = "ventes", "commandes", "demande"

_PART = re.compile(r"\d+(?:[.,]\d+)?\s?%")
_BASE = re.compile(r"\bof\s+(?:[\w’'&.]+\s+){0,4}(?:revenues?|sales|orders|bookings)\b|\b(?:des|du|de nos)\s+(?:commandes|ventes|chiffre d.affaires)\b"
                   r"|(?:revenues?|sales|orders)\s+(?:mix|split|by|exposure|breakdown)|split of", re.I)


@lru_cache(maxsize=1)
def _r() -> Mapping[str, Any]:
    """À part du référentiel de la carte, dont la version entre dans sa clé : régler le conseil ne fait relever aucune carte."""
    return json.loads((Path(__file__).parent / "decoupages.json").read_text(encoding="utf-8"))


# ── Ce qui est montré ───────────────────────────────────────────────────────────────────────────────
def fenetres(lignes: Sequence[str]) -> list[tuple[int, int]]:
    """Où un document dit quelle part de quoi : un pourcentage et sa base à deux lignes près, avec les lignes d'avant, qui nomment la partie."""
    avant, apres = int(_r()["lignes_avant"]), int(_r()["lignes_apres"])
    out: list[tuple[int, int]] = []
    for i, x in enumerate(lignes):
        pres = " ".join(lignes[max(0, i - 1):i + 3])
        if _PART.search(x) and _BASE.search(pres) or _BASE.search(x) and _PART.search(pres):
            a, b = max(0, i - avant), min(len(lignes), i + apres + 1)
            if out and a <= out[-1][1]:
                out[-1] = (out[-1][0], b)
            else:
                out.append((a, b))
    return out


async def passages(depot: Any, *, emetteur: str, fiche: Any, le: str) -> list[dict[str, Any]]:
    """Les passages chiffrés des documents d'un an, du plus récent au plus ancien ; les deux plus récents avec leur ouverture (la croissance de l'ensemble s'y lit). Gratuit."""
    r = _r()
    lues = await K.lectures_lues(depot, emetteur)
    exclues = frozenset(e for e, _, _ in await K.documents_non_admis(depot, emetteur=emetteur, fiche=fiche)) if fiche is not None else frozenset()
    docs = {}
    for (e, lecteur), m in lues.items():
        if e in exclues or m.get("genre") in r["genres_exclus"]:
            continue
        lignes = await K.lire_lignes(depot, e, lecteur)
        docs[e] = (m.get("publie_le") or K.date_ecrite(lignes, au_plus=le), m, lignes)
    seuil = f"{int(le[:4]) - 1}{le[4:]}"
    out: list[dict[str, Any]] = []
    vues: set[str] = set()
    total = ouverts = 0
    for e, (date, m, lignes) in sorted(docs.items(), key=lambda z: (z[1][0], z[0]), reverse=True):
        if date < seuil:                       # une part d'il y a plus d'un an, ou sans date, ne pèse plus rien d'aujourd'hui
            continue
        ws = fenetres(lignes)
        if ouverts < int(r["ouvertures"]):
            tete = int(r["lignes_d_ouverture"])
            ws, ouverts = [(0, min(len(lignes), tete))] + [(max(a, tete), b) for a, b in ws if b > tete], ouverts + 1
        ici = 0
        for a, b in ws:
            forme = lambda x: " ".join(x.lower().split())  # noqa: E731
            # La même phrase dans deux documents se lit dans le plus récent ; une ligne très courte (« 30% ») n'est jamais une répétition.
            texte = "\n".join(x for x in lignes[a:b] if len(x.split()) < 4 or forme(x) not in vues)
            if len(texte) < 40 or ici + len(texte) > int(r["caracteres_par_document"]) or total + len(texte) > int(r["caracteres_max"]):
                continue
            vues |= {forme(x) for x in lignes[a:b]}
            ici, total = ici + len(texte), total + len(texte)
            out.append({"id": f"P{len(out) + 1}", "le": date, "genre": m.get("genre"), "adresse": m.get("adresse"), "texte": texte})
    return out


def message(raison: str, ps: Sequence[Mapping[str, Any]]) -> str:
    return f"SOCIÉTÉ : {raison}\n\n" + "\n\n".join(f"[{p['id']}] ({p['le']}, {p['genre']})\n{p['texte']}" for p in ps)


# ── Ce que la société publie, vérifié ───────────────────────────────────────────────────────────────
def _norme(x: Any) -> str:
    return " ".join(str(x or "").split())


def _nombre(x: Any) -> float | None:
    m = re.search(r"([+\-−–]?)\s?(\d+(?:[.,]\d+)?)\s?%", str(x or ""))
    if m is None:
        return None
    v = float(m[2].replace(",", ".")) / 100
    return -v if m[1] in ("-", "−", "–") or re.search(r"\b(down|decline\w*|decrease\w*|fell|baisse|recul)\b", str(x), re.I) else v


# Une croissance dite en mots donne un intervalle, jamais un nombre.
_MOTS = ((r"triple[- ]digit|trois chiffres", 1.0, 10.0), (r"double[- ]digit|deux chiffres", .10, .99), (r"high[- ]single", .07, .09), (r"mid[- ]single", .04, .06), (r"low[- ]single", .01, .03),
         (r"\bflat\b|\bstable\b", -.005, .005))


def croissance(dite: str) -> tuple[float, float] | None:
    """(au moins, au plus) d'une croissance telle qu'écrite ; None si elle ne dit pas combien."""
    v = _nombre(dite)
    if v is not None:
        return v, v
    for motif, bas, haut in _MOTS:
        if re.search(motif, dite, re.I):
            return (-haut, -bas) if re.search(r"\b(down|decline\w*|fell|baisse|recul)\b", dite, re.I) else (bas, haut)
    return None


def _citee(par: Mapping[str, Mapping[str, Any]], passage: Any, phrase: Any, dit: Any) -> Mapping[str, Any] | None:
    """Le passage où cette phrase est écrite mot pour mot, chiffre compris ; None sinon."""
    p, ph = par.get(str(passage)), _norme(phrase)
    return p if p is not None and len(ph) >= 3 and ph in _norme(p["texte"]) and _norme(dit) and _norme(dit).lstrip("+ ") in ph else None


def _meme(a: str, b: str) -> bool:
    x, y = (set(re.findall(r"[\w&]+", z.lower().replace("centers", "center").replace("centres", "center"))) - {"&", "and", "et", "the"} for z in (a, b))
    return bool(x and y) and (x <= y or y <= x)


def lire(objet: Any, ps: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Les découpages dits, chaque chiffre retrouvé mot pour mot dans son passage ; un chiffre qui ne s'y trouve pas est retiré, une partie introuvable aussi. Deux morceaux
    du même axe et du même périmètre n'en font qu'un."""
    par = {p["id"]: p for p in ps}
    tout = _norme(" ".join(p["texte"] for p in ps)).lower()
    out: list[dict[str, Any]] = []
    ls = objet.get("decoupages") if isinstance(objet, Mapping) else None
    for x in ls if isinstance(ls, list) else ():
        if not isinstance(x, Mapping) or not isinstance(x.get("parties"), list) or not _norme(x.get("axe")):
            continue
        parties: list[dict[str, Any]] = []
        for y in x["parties"]:
            nom = _norme(y.get("nom")) if isinstance(y, Mapping) else ""
            if not nom or nom.lower() not in tout:
                continue
            z: dict[str, Any] = {"nom": nom, "part": None, "base": "", "periode": "", "croissance": "", "croissance_de": "", "pieces": []}
            p = _citee(par, y.get("passage"), y.get("phrase"), y.get("part"))
            v = _nombre(y.get("part"))
            if p is not None and v is not None and 0 < v <= 1 and y.get("base") in (VENTES, COMMANDES):
                z |= {"part": v, "base": y["base"], "periode": _norme(y.get("periode"))[:40]}
                z["pieces"].append({"phrase": _norme(y["phrase"])[:300], "adresse": p["adresse"], "le": p["le"]})
            p = _citee(par, y.get("passage_croissance"), y.get("phrase_croissance"), y.get("croissance"))
            if p is not None and croissance(str(y["croissance"])) is not None:
                z |= {"croissance": _norme(y["croissance"])[:60], "croissance_de": y.get("croissance_de") if y.get("croissance_de") in (VENTES, COMMANDES, DEMANDE) else ""}
                z["pieces"].append({"phrase": _norme(y["phrase_croissance"])[:300], "adresse": p["adresse"], "le": p["le"]})
            parties.append(z)
        axe, perimetre = _norme(x["axe"])[:80], _norme(x.get("perimetre"))[:120] or "societe"
        deja = next((d for d in out if d["perimetre"].lower() == perimetre.lower() and (_meme(d["axe"], axe) or sum(any(_meme(a["nom"], b["nom"]) for b in d["parties"]) for a in parties) * 2 >= max(1, min(len(parties), len(d["parties"]))) and parties)), None)
        if deja is None:
            if parties:
                out.append({"axe": axe, "perimetre": perimetre, "parties": parties})
            continue
        for z in parties:
            b = next((b for b in deja["parties"] if _meme(b["nom"], z["nom"])), None)
            if b is None:
                deja["parties"].append(z)
                continue
            if b["part"] is None and z["part"] is not None:
                b |= {k: z[k] for k in ("part", "base", "periode")} | {"nom": max(b["nom"], z["nom"], key=len)}
            if not b["croissance"] and z["croissance"]:
                b |= {k: z[k] for k in ("croissance", "croissance_de")}
            b["pieces"] += [q for q in z["pieces"] if q not in b["pieces"]]
    for d in out:
        d["parties"] = _complementaires(d["parties"])
    return [d for d in out if len(d["parties"]) >= 2]


def _complementaires(ps: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """« Data Center » dit croître, « Data Center & Networks » dit peser : une seule partie, sous son nom entier. Deux noms proches qui pèsent chacun restent deux."""
    out: list[dict[str, Any]] = []
    for z in ps:
        b = next((b for b in out if _meme(b["nom"], z["nom"]) and (b["part"] is None) != (z["part"] is None) and bool(b["croissance"]) != bool(z["croissance"])), None)
        if b is None:
            out.append(z)
            continue
        poids, dit = (b, z) if b["part"] is not None else (z, b)
        b |= {k: poids[k] for k in ("nom", "part", "base", "periode")} | {k: dit[k] for k in ("croissance", "croissance_de")} | {"pieces": poids["pieces"] + dit["pieces"]}
    return out


async def relever(modele: Any, *, raison: str, ps: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], float]:
    """Une lecture (≈ 0,002 $). Rend les découpages vérifiés et la dépense."""
    r, lecture = _r(), coeur.referentiel()["lecture"]
    objet, d = await modele.completer(modele=lecture["modele"], consigne=str(r["consigne"]), message=message(raison, ps), temperature=0.0, max_jetons=int(lecture["max_jetons"]))
    return lire(objet, ps), d.total_usd


# ── Le conseil ──────────────────────────────────────────────────────────────────────────────────────
def ventes_publiees(comptes: Any, voulus: Sequence[str]) -> tuple[float | None, str, dict[str, float]]:
    """(ventes de la période, cette période, ventes par membre) : la période la plus récente où les activités `voulus` font toutes les ventes ; à défaut, la plus récente ventilée."""
    v = getattr(comptes, "ventilation", None)
    cells = [x for x in (v.cellules if v is not None else ()) if x.ligne == "chiffre_affaires" and x.axe in coeur.referentiel()["dossier"]["axes_des_metiers"]]
    totaux = {r.periode: r.total for r in (v.raccords if v is not None else ()) if r.ligne == "chiffre_affaires" and r.niveau == "total" and r.total}
    par: dict[str, dict[str, float]] = {}
    for x in cells:
        par.setdefault(x.periode, {})[x.membre] = float(x.valeur)
    vues = []
    for periode, membres in par.items():
        c = comptes.case("chiffre_affaires", periode)
        t = totaux.get(periode) or (c.valeur if c is not None else None)
        fin = max(re.findall(r"\d{4}-\d{2}-\d{2}", periode), default="")
        if t and fin:
            vues.append((sum(membres.get(m, 0.0) for m in voulus) >= .97 * float(t), fin, periode.startswith("FY"), periode, float(t), membres))
    if not vues:
        return None, "", {}
    _, _, _, periode, t, membres = max(vues, key=lambda z: z[:4])
    return t, periode, membres


def _ensemble(decoupages: Sequence[Mapping[str, Any]]) -> float | None:
    """La croissance de toute la société, refaite d'un découpage complet en part des ventes : la même base et la même période que ses parties."""
    for d in decoupages:
        ps = [(p["part"], croissance(p["croissance"])) for p in d["parties"] if p["part"] is not None and p["base"] == VENTES]
        if d["perimetre"] == "societe" and len(ps) == len(d["parties"]) and abs(sum(x for x, _ in ps) - 1) <= .03 and all(g is not None and g[0] == g[1] for _, g in ps):
            return sum(x * g[0] for x, g in ps)  # type: ignore[index]
    return None


def _juger(p: Mapping[str, Any], *, total: float, secteur: float, groupe: bool, ensemble: float | None) -> dict[str, Any]:
    """Une partie face aux trois questions : son poids est-il publié, croît-elle autrement, pèse-t-elle assez ?"""
    r, g = _r(), croissance(p["croissance"])
    out = {**p, "montant": None, "fourchette": None, "enjeu": None, "a_declarer": False}
    if p["part"] is None:
        return {**out, "conseil": SUIVRE if g is not None else FONDRE, "raison": "la société en dit la croissance, jamais le poids" if g is not None else "ni poids ni croissance publiés"}
    m = p["part"] * (total if groupe else secteur)
    bas, haut = (max(0.0, m + secteur - total), min(m, secteur)) if groupe else (m, m)
    ecart = None if g is None or ensemble is None else (g[0] - ensemble if g[0] > ensemble else g[1] - ensemble if g[1] < ensemble else 0.0)
    out |= {"montant": m, "fourchette": [bas, haut], "enjeu": None if ecart is None else m / total * ecart, "a_declarer": groupe and haut - bas > 2 / 3 * (haut + bas) / 2 or p["base"] != VENTES}
    if m / total < float(r["poids_min"]):
        return {**out, "conseil": FONDRE, "raison": f"{100 * m / total:.0f} % des ventes : trop peu pour changer le total"}
    if ecart is None:
        return {**out, "conseil": FONDRE, "raison": "son poids est publié, mais rien ne dit qu'elle croît autrement que le reste"}
    if abs(out["enjeu"]) < float(r["enjeu_min"]):
        return {**out, "conseil": FONDRE, "raison": "elle croît à peu près comme l'ensemble"}
    dit = "en mots" if g is not None and g[0] != g[1] else ""
    de = f", et c'est la {p['croissance_de']} qui croît, pas encore les ventes" if p["croissance_de"] == DEMANDE else ", et ce sont les commandes qui croissent, pas encore les ventes" if p["croissance_de"] == COMMANDES else ""
    return {**out, "conseil": A_PART, "raison": f"poids publié, croissance différente ({p['croissance']} contre {100 * ensemble:+.0f} % pour l'ensemble{', dite ' + dit if dit else ''}{de})"}


def conseiller(carte: C.Carte, rangs: Sequence[C.Rangee], decoupages: Sequence[Mapping[str, Any]], comptes: Any) -> dict[str, Any]:
    """Par activité vendue dont les ventes sont publiées : l'axe à retenir, le conseil pour chaque partie et pour les sous-lignes d'aujourd'hui, et les gestes qui l'appliquent.
    Sans ventes par activité dans les comptes, rien ne se conseille, et c'est dit."""
    total, periode, membres = ventes_publiees(comptes, [s for m in carte.metiers for s in m.segments])
    if not total:
        return {"periode": "", "activites": [], "retraits": [], "pourquoi": "les comptes ne publient pas les ventes par activité : le poids d'une ligne ne se mesure pas"}
    ensemble, noms_metiers = _ensemble(decoupages), [m.nom for m in carte.metiers if m.segments]
    ventes = {m.cle(): sum(membres[s] for s in m.segments if s in membres) for m in carte.metiers if any(s in membres for s in m.segments)}
    activites, prises = [], set()
    for m in sorted((m for m in carte.metiers if m.cle() in ventes and m.statut == C.METIER_VENDU), key=lambda m: -ventes[m.cle()]):
        i = next((i for i, r in enumerate(rangs) if r.cle == m.cle()), None)
        if i is None:
            continue
        sous = []
        for r in rangs[i + 1:]:
            if r.niveau <= rangs[i].niveau:
                break
            sous.append(r)
        if any(e.cle() in {r.cle for r in sous} and e.statut == C.EN_DEVELOPPEMENT for e in carte.elements):
            continue                            # un produit pas encore vendu a sa ligne par son marché et sa chance, pas par son poids
        s = ventes[m.cle()]
        publiees = dict.fromkeys(x.libelle for x in comptes.ventilation.cellules if x.ligne == "chiffre_affaires" and x.parent in m.segments)      # en montant, à une période au moins
        publiees = list(publiees) if len(publiees) >= 2 else []
        axes = []
        for d in decoupages:
            groupe = d["perimetre"].lower() == "societe"
            if not groupe and not _meme(d["perimetre"], m.nom) or groupe and sum(any(_meme(p["nom"], n) for n in noms_metiers) for p in d["parties"]) * 2 >= len(d["parties"]):
                continue                        # un autre périmètre, ou les secteurs des comptes eux-mêmes
            ps = [_juger(p, total=total, secteur=s, groupe=groupe, ensemble=ensemble) for p in d["parties"]]
            for p in ps:
                if p["conseil"] == A_PART and p["fourchette"][0] <= 0:
                    p |= {"conseil": SUIVRE, "raison": "elle pèse dans la société, mais rien de publié ne dit ce qui en revient à cette activité"}
            if not any(p["part"] is not None for p in ps):
                continue                        # rien que des croissances, sans un poids : rien à trancher
            axes.append({"axe": d["axe"], "groupe": groupe, "parties": ps, "enjeu": sum(abs(p["enjeu"] or 0.0) for p in ps if p["conseil"] == A_PART)})
        # Un axe de tout le groupe se loge dans l'activité qui le contient sûrement : celle où le bas de sa fourchette n'est pas nul.
        eligibles = [a for a in axes if a["enjeu"] > 0 and a["axe"] not in prises]
        choisi = None if publiees else max(eligibles, key=lambda a: a["enjeu"], default=None)
        gestes: list[dict[str, Any]] = []
        if publiees:
            conseil, pourquoi = "garder", f"la société publie ses ventes en montant pour {', '.join(publiees)} : rien ne vaut mieux"
            if not sous:
                conseil = "decouper"
                gestes.append({"genre": C.DECOUPER, "ligne": list(m.cle()), "vers": None, "noms": publiees})
        elif choisi is not None:
            prises.add(choisi["axe"])
            retenues = [p["nom"] for p in choisi["parties"] if p["conseil"] == A_PART]
            if choisi["groupe"] or len(retenues) < len(choisi["parties"]):
                retenues.append(f"Reste de {m.nom}")
            conseil = "decouper"
            pourquoi = f"« {choisi['axe']} » est l'axe publié dont les parties croissent le plus différemment" + (" ; les autres axes servent de contrôle" if len([a for a in axes if a["enjeu"] > 0]) > 1 else "")
            if [coeur.forme(r.nom) for r in sous] != [coeur.forme(x) for x in retenues]:
                gestes.append({"genre": C.DECOUPER, "ligne": list(m.cle()), "vers": None, "noms": retenues})
        else:
            conseil, pourquoi = "bloc", (f"aucune de ses {len(sous)} sous-lignes n'a de ventes publiées : les chiffrer serait inventer leurs parts" if sous else "aucun découpage publié ne change la prévision")
            if sous:
                gestes.append({"genre": C.DECOUPER, "ligne": list(m.cle()), "vers": None, "noms": []})
        activites.append({"ligne": list(m.cle()), "nom": m.nom, "ventes": s, "poids": s / total, "conseil": conseil, "pourquoi": pourquoi, "choisi": choisi["axe"] if choisi else "",
                          "axes": sorted(axes, key=lambda a: (a is not choisi, -a["enjeu"])), "sous_lignes": [r.nom for r in sous], "gestes": gestes})
    couvert = sum(ventes.values()) / total
    retraits = [{"ligne": list(m.cle()), "nom": m.nom, "pourquoi": f"les activités publiées font déjà {100 * couvert:.0f} % des ventes : à part, elle serait comptée deux fois",
                 "gestes": [{"genre": C.RETIRER, "ligne": list(m.cle()), "vers": None, "noms": []}]}
                for m in carte.metiers if m.statut == C.CANDIDAT and not m.segments and any(r.cle == m.cle() for r in rangs)] if couvert >= .97 else []
    return {"periode": periode, "total": total, "ensemble": ensemble, "activites": activites, "retraits": retraits, "pourquoi": ""}


# ── Relever, relire ─────────────────────────────────────────────────────────────────────────────────
async def demander(depot: C.Depot, emetteur: str, *, connaissance: Any, fiche: Any, modele: Any, carte: str, le: str) -> None:
    """Votre demande : une lecture des documents d'un an, rangée avec ce qu'elle a coûté. Refusée sans carte, sur une carte refaite depuis, ou sans passage chiffré à lire."""
    from . import rangement
    c = await rangement.derniere(depot, emetteur)
    if c is None or c.empreinte != carte:
        raise C.ValidationRefusee("la carte a été refaite depuis celle que vous avez vue : relisez la carte en vigueur")
    ps = await passages(connaissance, emetteur=emetteur, fiche=fiche, le=le)
    if not ps:
        raise C.ValidationRefusee("aucun document d'un an ne donne de part des ventes ou des commandes : rien à lire")
    lus, usd = await relever(modele, raison=fiche.raison_sociale, ps=ps)
    await depot.ajouter_decoupages({"emetteur": emetteur, "carte": carte, "le": le, "decoupages": lus, "usd": usd, "documents": len({p["adresse"] for p in ps})})


async def conseil(depot: C.Depot, emetteur: str, comptes: Any) -> dict[str, Any] | None:
    """Le conseil d'aujourd'hui : la dernière lecture, la carte en vigueur avec vos corrections, les comptes. Sans lecture, `le` est vide ; sans carte, None."""
    from . import rangement
    c = await rangement.derniere(depot, emetteur)
    if c is None or c.carte.statut_lecture != C.LUE:
        return None
    ls = await depot.decoupages(emetteur)
    if not ls:
        return {"le": "", "usd": 0.0, "documents": 0, "activites": [], "retraits": [], "periode": "", "pourquoi": ""}
    v = await rangement.validation_en_vigueur(depot, emetteur)
    gestes = tuple(await C.gestes_retenus(depot, emetteur, c.carte)) if v is not None else ()
    rangs, _ = c.carte.rejouer(gestes)
    return {"le": ls[-1]["le"], "usd": sum(x["usd"] for x in ls), "documents": ls[-1]["documents"], **conseiller(c.carte, rangs, ls[-1]["decoupages"], comptes)}
