"""La liste : les noms que la société écrit, vérifiés mot pour mot, rattachés à un déposant, puis relus par vous. Voir `contrat.py`."""
from __future__ import annotations

import re
import time
import unicodedata
from collections import Counter
from functools import lru_cache
from typing import Any, Mapping, Sequence

from . import contrat as C
from . import mesures

# Trois noms propres à la suite, séparés comme dans une liste : là où une société en nomme d'autres.
_NOMS = re.compile(r"(?:[A-Z][\w&.’'\-]+(?:[ /][A-Z(][\w&.’'\-)]+)*(?:,|;|\t|\s\|| and| et|$)\s*(?:and |et |or )?){3,}")
_SUJET = re.compile(r"\bcompet(?:e|es|itor|itors|ition|ing)\b|concurren(?:t|ts|ce)\b|\bpeers?\b|\bpanel\b|groupe de comparaison", re.I)
_FORME = re.compile(r"\b(?:incorporated|inc|corporation|corp|company|co|limited|ltd|plc|llc|lp|nv|sa|se|ag|ab|asa|spa|gmbh|kk|holdings?|group|the|de|new)\b")


def fenetres(lignes: Sequence[str]) -> list[tuple[int, int]]:
    avant, out = int(C.referentiel()["lignes_avant"]), []
    for i, x in enumerate(lignes):
        if _NOMS.search(x) and _SUJET.search(" ".join(lignes[max(0, i - avant):i + 2])):
            a, b = max(0, i - 2), min(len(lignes), i + 2)
            if out and a <= out[-1][1]:
                out[-1] = (out[-1][0], b)
            else:
                out.append((a, b))
    return out


async def passages(depot: Any, emetteur: str, le: str) -> list[dict[str, Any]]:
    """Où la société en nomme d'autres : par genre, le document le plus récent QUI EN NOMME. Un site qui ne date pas ses documents : la date écrite en tête. Gratuit."""
    from app.modules.connaissance import contrat as K
    r = C.referentiel()
    docs: dict[str, list[tuple[str, str, str, Mapping[str, Any], Sequence[str]]]] = {}
    for (e, lecteur), m in (await K.lectures_lues(depot, emetteur)).items():
        if m.get("genre") in r["genres"]:
            lignes = await K.lire_lignes(depot, e, lecteur)
            docs.setdefault(m["genre"], []).append((m.get("publie_le") or K.date_ecrite(lignes, au_plus=le) or "", lecteur, e, m, lignes))
    out, total, vus = [], 0, set()
    for g in r["genres"]:
        for quand, _, _, m, lignes in sorted(docs.get(g, ()), key=lambda z: z[:3], reverse=True):
            ws = fenetres(lignes)
            for a, b in ws:
                texte = "\n".join(lignes[a:b])
                if texte in vus or total + len(texte) > int(r["caracteres_max"]):
                    continue
                vus.add(texte)
                total += len(texte)
                out.append({"id": f"P{len(out) + 1}", "genre": g, "le": quand, "adresse": m.get("adresse"), "texte": texte})
            if ws:
                break
    return out


def _norme(x: Any) -> str:
    return " ".join(str(x or "").split())


def lire_noms(objet: Any, ps: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Les sociétés dites, chacune retrouvée : la phrase est dans son passage, le nom dans la phrase. Un nom deux fois dans le même rôle n'en fait qu'un."""
    par, out = {p["id"]: p for p in ps}, []
    ls = objet.get("societes") if isinstance(objet, Mapping) else None
    for x in ls if isinstance(ls, list) else ():
        if not isinstance(x, Mapping) or x.get("role") not in (C.RIVAL, C.PANEL, C.REMUNERATION):
            continue
        nom, phrase, p = _norme(x.get("nom")), _norme(x.get("phrase")), par.get(str(x.get("passage")))
        if p is None or len(nom) < 2 or nom not in phrase or phrase not in _norme(p["texte"]):
            continue
        if any(y["role"] == x["role"] and cle(y["nom"]) == cle(nom) for y in out):
            continue
        out.append({"nom": nom, "role": x["role"], "pour_soi": x.get("pour_soi") is True, "phrase": phrase[:300], "adresse": p["adresse"], "le": p["le"]})
    return out


# ── Rattacher un nom à un déposant ───────────────────────────────────────────────────
def cle(nom: str) -> str:
    x = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()
    x = re.sub(r"/.*$", "", re.sub(r"\(.*?\)", " ", x)) if not x.startswith("/") else x
    x = re.sub(r"[.'’]", "", x.replace(".com", " com"))
    return " ".join(_FORME.sub(" ", re.sub(r"[^a-z0-9]+", " ", x)).split())


@lru_cache(maxsize=1)
def _index() -> tuple[Mapping[str, str], Mapping[str, str]]:
    """Clé d'un nom → déposant ; et clé du début d'un nom → déposant, quand un seul le porte. Deux déposants pour un nom entier : le plus gros."""
    ss = mesures.table()["societes"]
    taille = {k: max(x[0] for x in s["ans"].values()) for k, s in ss.items()}
    entiers: dict[str, str] = {}
    debuts: dict[str, set[str]] = {}
    for k, s in ss.items():
        for n in (s["nom"], *s["aussi"]):
            c = cle(n)
            if not c:
                continue
            if c not in entiers or taille[k] > taille[entiers[c]]:
                entiers[c] = k
            mots = c.split()
            for i in range(1, len(mots)):
                debuts.setdefault(" ".join(mots[:i]), set()).add(k)
        for t in s["titres"]:
            debuts.setdefault("#" + t.lower(), set()).add(k)
    return entiers, {d: next(iter(ks)) for d, ks in debuts.items() if len(ks) == 1}


def rattacher(nom: str) -> str:
    """Le numéro du déposant, ou vide : jamais deviné quand deux sociétés peuvent porter ce nom."""
    entiers, debuts = _index()
    c = cle(nom)
    return entiers.get(c) or debuts.get(c) or (debuts.get("#" + nom.lower(), "") if nom.isupper() and len(nom) >= 3 else "")


def _soi(fiche: Any) -> str:
    n = next((str(int(r.valeur)) for r in getattr(fiche, "references", ()) if r.registre == C.referentiel()["registre_de_la_table"]), "")
    return mesures.retenu(n) if n else ""


# ── Relever, relire, rendre ──────────────────────────────────────────────────────────
async def relever(depot: C.Depot, emetteur: str, *, connaissance: Any, fiche: Any, modele: Any, le: str) -> None:
    r = C.referentiel()
    recents = [l for l in await depot.lignes(emetteur) if l["genre"] == "releve" and time.time() - l["a"] < float(r["plafond_jours"]) * 86400]
    if sum(l["usd"] for l in recents) >= float(r["plafond_usd"]):
        raise C.ListeRefusee("le plafond de dépense du mois est atteint pour cette société")
    ps = await passages(connaissance, emetteur, le)
    if not ps:
        raise C.ListeRefusee("ni les comptes annuels ni le document de convocation lus ne nomment d'autres sociétés : ajoutez-les vous-même")
    message = f"SOCIÉTÉ : {fiche.raison_sociale}\n\nPASSAGES\n\n" + "\n\n".join(f"[{p['id']}] ({p['genre'].replace('_', ' ')})\n{p['texte']}" for p in ps)
    objet, d = await modele.completer(modele=str(r["modele"]), consigne=str(r["consigne"]), message=message, temperature=0.0, max_jetons=16000)
    noms = [x for x in lire_noms(objet, ps) if cle(x["nom"]) != cle(fiche.raison_sociale)]
    await depot.ajouter({"genre": "releve", "emetteur": emetteur, "le": le, "a": time.time(), "usd": d.total_usd, "societes": noms})
    if not noms:
        raise C.ListeRefusee("aucun nom retrouvé mot pour mot dans les passages : ajoutez les comparables vous-même")


async def relire(depot: C.Depot, emetteur: str, *, retirer: Sequence[Mapping[str, str]], ajouter: Sequence[Mapping[str, str]], auteur: str, le: str) -> None:
    for x in (*retirer, *ajouter):
        if len(_norme(x.get("nom"))) < 2 or len(_norme(x.get("motif"))) < 3:
            raise C.ListeRefusee("chaque société retirée ou ajoutée demande un nom et un motif")
    garder = lambda xs: [{"nom": _norme(x["nom"])[:120], "motif": _norme(x["motif"])[:300]} for x in xs]  # noqa: E731
    await depot.ajouter({"genre": "relecture", "emetteur": emetteur, "le": le, "auteur": auteur, "retirer": garder(retirer), "ajouter": garder(ajouter)})


def etat(lignes: Sequence[Mapping[str, Any]], fiche: Any) -> dict[str, Any]:
    releve = next((l for l in reversed(lignes) if l["genre"] == "releve"), None)
    relecture = next((l for l in reversed(lignes) if l["genre"] == "relecture"), None)
    ss, soi = mesures.table()["societes"], _soi(fiche)
    par: dict[str, dict[str, Any]] = {}
    for x in (*(releve or {"societes": ()})["societes"], *({"nom": a["nom"], "role": C.AJOUTE, "pour_soi": False, "phrase": a["motif"], "adresse": "", "le": relecture["le"]} for a in (relecture or {"ajouter": ()})["ajouter"])):
        n = rattacher(x["nom"])
        if n and n == soi:
            continue
        y = par.setdefault(n or cle(x["nom"]), {"nom": x["nom"], "roles": [], "pour_soi": False, "pieces": [], "numero": n, "depose": ss[n]["nom"] if n else ""})
        y["roles"].append(x["role"])
        y["pour_soi"] = y["pour_soi"] or x["pour_soi"]
        y["pieces"].append({"phrase": x["phrase"], "adresse": x["adresse"], "role": x["role"]})
    otes = {rattacher(r["nom"]) or cle(r["nom"]): r["motif"] for r in (relecture or {"retirer": ()})["retirer"]}
    for k, y in par.items():
        # Le groupe de rémunération reflète la taille, pas le métier : seul, il ne fait pas un comparable.
        seul = set(y["roles"]) == {C.REMUNERATION}
        y["hors"] = (f"retiré par vous : {otes[k]}" if k in otes else "fait ces produits pour son propre usage : ses comptes disent un autre métier" if y["pour_soi"] and C.AJOUTE not in y["roles"]
                     else "nommé seulement pour les salaires des dirigeants" if seul else "pas dans la table : non coté aux États-Unis, ou sous un milliard de ventes" if not y["numero"] else "")
    societes = sorted(par.values(), key=lambda y: (bool(y["hors"]), y["nom"].lower()))
    retenues = [y["numero"] for y in societes if not y["hors"]]
    codes = Counter(ss[n]["sic"] for n in retenues if ss[n]["sic"])
    code = ss[soi]["sic"] if soi else next((c for c, n in codes.most_common(1) if n >= 2), "")          # hors des États-Unis : le code que deux d'entre elles partagent au moins
    return {"le": releve["le"] if releve else "", "relue_le": relecture["le"] if relecture else "", "retraits": list(relecture["retirer"]) if relecture else [], "ajouts": list(relecture["ajouter"]) if relecture else [], "societes": societes, "retenues": retenues, "otees": sorted({k for k in otes if k in ss} | {y["numero"] for y in societes if y["pour_soi"] and y["hors"] and y["numero"]}), "soi": soi, "industrie": code,
            "industrie_dite": mesures.table()["metiers"].get(code, ""), "usd": sum(l.get("usd", 0.0) for l in lignes)}
