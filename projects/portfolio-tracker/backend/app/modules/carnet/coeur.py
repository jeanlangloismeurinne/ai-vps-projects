"""Le cœur du carnet de faits (pur, sauf le dépôt reçu). Voir `contrat.py`."""
from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from dataclasses import asdict
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import contrat as C

_NOMBRE = re.compile(r"\d+(?:[.,]\d+)*")
_FIN_DE_PHRASE = re.compile(r"[.!?][\"”’»)\]\d,\s]*$")
_JOUR = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@lru_cache(maxsize=1)
def _charge() -> str:
    return (Path(__file__).parent / "referentiel.json").read_text(encoding="utf-8")


def referentiel() -> dict[str, Any]:
    r = json.loads(_charge())
    valider(r)
    return r


def valider(r: Mapping[str, Any]) -> None:
    durees = {u for u, x in r["unites"].items() if x["dimension"] == {"an": 1}}
    if set(r["mots_de_duree"]) != durees or not all(r["mots_de_duree"].values()):
        raise ValueError("carnet : mots_de_duree = les unités de durée, chacune avec au moins un mot")
    if set(r["mots_d_echelle"]) != set(r["echelles"]) - {"unite", "pourcent"} or not all(r["mots_d_echelle"].values()):
        raise ValueError("carnet : mots_d_echelle = chaque échelle sauf unite et pourcent")
    if any(float(x["facteur"]) <= 0 for x in r["unites"].values()) or any(float(x) <= 0 for x in r["echelles"].values()):
        raise ValueError("carnet : facteurs et échelles > 0")
    if not (int(r["age_max_mois"]) > 0 and int(r["recherche_valable_jours"]) > 0 and 0 < float(r["ecart_meme_valeur"]) < 0.1):
        raise ValueError("carnet : âge, délai de recherche > 0 ; écart de même valeur dans ]0, 0,1[")
    if not r["mots_sans_objet"] or int(r["chiffres_significatifs"]) < 2 or not 0 < float(r["ecart_de_duree"]) < 1:
        raise ValueError("carnet : mots_sans_objet non vide, chiffres_significatifs ≥ 2, ecart_de_duree dans ]0, 1[")


# ── Établir un fait ─────────────────────────────────────────────────────────────────────────────────
def _net(x: Any) -> str:
    return " ".join(str(x or "").split())


def _plat(x: str) -> str:
    x = unicodedata.normalize("NFKC", x).translate(str.maketrans("’‘“”–—", "''\"\"--"))
    return " ".join(x.casefold().split())


def _nombres(texte: str) -> list[float]:
    return [float(m.replace(",", "")) for m in _NOMBRE.findall(texte) if m.replace(",", "").count(".") <= 1]


def _mots(texte: str) -> set[str]:
    return set(re.findall(r"[^\W\d_]+", texte.casefold()))


def _jour(x: Any, quoi: str) -> str:
    x = _net(x)
    if not x:
        return ""
    try:
        if not _JOUR.match(x):
            raise ValueError
        date.fromisoformat(x)
    except ValueError:
        raise C.FaitRefuse(f"{quoi} : date illisible {x!r} (AAAA-MM-JJ, ou rien)") from None
    return x


_AUTRE_MONNAIE = r"€|£|¥|₩|₹|\b(?:EUR|GBP|JPY|CNY|RMB|CHF|KRW|TWD|SEK|DKK|NOK|INR|CAD|AUD|HKD)\b|\b(?:HK|CA?|AU?|NT|NZ|S|R|MX)\$"
_APRES = re.compile(rf"\s*(?:(?:billions?|millions?|thousands?|trillions?|bn|m|k|milliards?|milliers?)\b\.?\s*)?(?:d['’e]\s*|of\s+)?(?:{_AUTRE_MONNAIE}|\b(?:euros?|pounds?|yen|yuan|won|francs?|livres?|kron\w+)\b)", re.I)
_AVANT = re.compile(rf"(?:{_AUTRE_MONNAIE})\s*$")


def autre_monnaie(ecrit: str, phrase: str) -> bool:
    """Le chiffre est écrit dans une autre monnaie que le dollar : le symbole est collé au nombre, pas ailleurs dans la phrase."""
    e = ecrit.strip().lstrip("-−+$€£¥").strip()
    ici = [m for m in re.finditer(re.escape(e), phrase)] if e else []
    return bool(ici) and all(_AVANT.search(phrase[:m.start()]) or _APRES.match(phrase[m.end():]) for m in ici)


def monnaie_ecrite(ecrit: str, phrase: str) -> str:
    """Le code de la monnaie dont le signe est collé au nombre dans la phrase ; vide si aucun, ou si deux se disputent le nombre."""
    e = ecrit.strip().lstrip("-−+$€£¥₩₹").strip()
    ici = list(re.finditer(r"(?<![\d.,])" + re.escape(e) + r"(?![\d])", phrase)) if e else []
    echelle = r"\s*(?:-\s*)?(?:(?:billions?|millions?|thousands?|trillions?|bn|mn|m|k|b|milliards?|milliers?|mds?|mio|mrd)\b\.?\s*)?(?:d['’e]\s*|of\s+)?"
    vues = {code for code, m in referentiel()["monnaies"].items() for x in ici
            if re.search(rf"(?:{m['avant']})\s*$", phrase[:x.start()]) or re.match(rf"{echelle}(?:{m['apres']})(?![^\W\d_])", phrase[x.end():], re.I)}
    return vues.pop() if len(vues) == 1 else ""


def _cours_moyen(cours: C.Cours | None, monnaie: str, debut: str, fin: str, publie_le: str) -> tuple[float, str] | None:
    """Le cours moyen de la période du fait ; pour une période à venir (ou non dite), celui du mois de la publication, à défaut le
    dernier connu avant elle. None si rien ne le donne : un cours ne se devine pas."""
    mois = sorted(m for c, m in (cours.valeurs if cours else {}) if c == monnaie)
    if not mois:
        return None
    dans = [m for m in mois if (debut or fin)[:7] <= m <= fin[:7]] if fin and fin[:7] <= mois[-1] else []
    if not dans:
        repere = (publie_le or mois[-1])[:7] if not fin or fin[:7] > mois[-1] or fin[:7] > (publie_le or fin)[:7] else ""
        dans = [m for m in mois if repere and m <= repere][-1:]
    if not dans:
        return None
    v = sum(cours.valeurs[(monnaie, m)] for m in dans) / len(dans)
    return v, dans[0] if len(dans) == 1 else f"{dans[0]} à {dans[-1]}"


def etablir(rel: Mapping[str, Any], *, emetteur: str, preuve: C.Preuve, lignes_connues: Sequence[tuple[str, str]], le: str,
            monnaie: str = "USD", cours: C.Cours | None = None) -> C.Fait:
    r = referentiel()
    quoi, perimetre = _net(rel.get("quoi")), _net(rel.get("perimetre"))
    if not quoi or not perimetre:
        raise C.FaitRefuse("un fait dit ce qu'il mesure et son périmètre")
    if not _net(emetteur) or not _jour(le, "noté le"):
        raise C.FaitRefuse("émetteur et date de la note exigés")
    if not _net(preuve.document) or not _net(preuve.adresse) or not _net(preuve.rang):
        raise C.FaitRefuse("une preuve nomme son document, son adresse et le rang de sa source")
    phrase = preuve.phrase.strip()
    if not phrase or _plat(phrase) not in _plat(preuve.passage):
        raise C.FaitRefuse("la phrase n'est pas dans le passage du document")
    unite, echelle = _net(rel.get("unite")), _net(rel.get("echelle"))
    if unite not in r["unites"]:
        raise C.FaitRefuse(f"unité hors de la liste : {unite!r}")
    if echelle not in r["echelles"]:
        raise C.FaitRefuse(f"échelle hors de la liste : {echelle!r}")
    sans_dim = not r["unites"][unite]["dimension"]
    if echelle == "pourcent" and not sans_dim or echelle != "pourcent" and unite in ("part", "croissance"):
        raise C.FaitRefuse(f"échelle « {echelle} » incompatible avec l'unité « {unite} »")
    ecrits = [rel.get("ecrit")] if _net(rel.get("ecrit")) else [rel.get("ecrit_bas"), rel.get("ecrit_haut")]
    dans, vs = _nombres(phrase), []
    for e in ecrits:
        n = _nombres(_net(e))
        if len(n) != 1 or n[0] not in dans:
            raise C.FaitRefuse(f"le chiffre {_net(e)!r} n'est pas écrit dans la phrase")
        vs.append(n[0] * (-1 if unite == "croissance" and _net(e).startswith(("-", "−")) else 1))
    en_argent = "$" in r["unites"][unite]["dimension"]
    ecrite = monnaie
    if en_argent and monnaie != "USD":
        lues = {monnaie_ecrite(_net(e), phrase) for e in ecrits} - {""}
        dite = _net(rel.get("monnaie")).upper()
        if len(lues) > 1:
            raise C.FaitRefuse("les deux bornes ne sont pas dans la même monnaie")
        ecrite = lues.pop() if lues else dite
        if ecrite not in r["monnaies"]:
            raise C.FaitRefuse("dites dans « monnaie » le code à trois lettres de la monnaie du montant (la phrase, le tableau ou le document le dit)")
    if en_argent and monnaie == "USD" and any(autre_monnaie(_net(e), phrase) for e in ecrits):
        raise C.FaitRefuse("ce montant n'est pas en dollars : le carnet ne tient que des dollars pour l'instant ; ne le convertissez pas, abandonnez-le")
    mots = r["mots_d_echelle"].get(echelle)
    if mots and _FIN_DE_PHRASE.search(phrase) and not _mots(phrase) & set(mots):
        raise C.FaitRefuse(f"la phrase n'écrit pas l'échelle « {echelle} »")
    if unite in r["mots_de_duree"] and not _mots(phrase) & set(r["mots_de_duree"][unite]):
        raise C.FaitRefuse(f"la phrase ne dit pas « {unite} »")
    publies = [v * float(r["echelles"][echelle]) for v in vs]
    dim, k = dict(r["unites"][unite]["dimension"]), float(r["unites"][unite]["facteur"])
    vals = [v * k for v in publies]
    debut, fin = _jour(rel.get("debut"), "début"), _jour(rel.get("fin"), "fin")
    if debut and fin and debut > fin:
        raise C.FaitRefuse("la période finit avant de commencer")
    # Un montant ou un compte réalisé sur une période devient un rythme annuel ; à une date, il reste ce qu'il est.
    nature = _net(rel.get("nature"))
    if nature not in ("sur_une_periode", "a_une_date"):
        raise C.FaitRefuse("nature à dire : sur_une_periode ou a_une_date")
    suite = ""
    if nature == "sur_une_periode" and dim and "an" not in dim:
        try:
            jours = float(rel.get("jours_couverts") or 0)
        except (TypeError, ValueError):
            jours = 0.0
        if debut and fin:       # les dates priment sur un nombre de jours déclaré
            jours = (date.fromisoformat(fin) - date.fromisoformat(debut)).days + 1
        if not 0 < jours <= 3700:
            raise C.FaitRefuse("un montant sur une période sans dates ni nombre de jours")
        vals, suite = [v * 365.25 / jours for v in vals], f" sur {jours:g} jours"
        dim["an"] = -1
    change = ""
    if ecrite != monnaie:
        c = _cours_moyen(cours, ecrite, debut, fin, preuve.publie_le)
        if c is None:
            raise C.FaitRefuse(f"montant en {r['monnaies'][ecrite]['mot']} sans cours de change pour sa période : ne le convertissez pas, abandonnez-le")
        vals = [v * c[0] for v in vals]
        change = f", converti à 1 {r['monnaies'][ecrite]['signe']} = {c[0]:.4g} {C.signe(monnaie)} (moyenne {c[1]}{', ' + cours.source if cours.source else ''})"
    if not all(math.isfinite(v) for v in vals):
        raise C.FaitRefuse("valeur non finie")
    if unite == "part" and not all(0 <= v <= 1 for v in vals):
        raise C.FaitRefuse("une part est entre 0 et 1")
    if dim == {"an": 1} and not all(0 < v <= float(r["duree_max_ans"]) for v in vals):
        raise C.FaitRefuse("une durée est positive et bornée (une année n'est pas une durée)")
    statut, portee = _net(rel.get("statut")), _net(rel.get("portee"))
    if statut not in C.STATUTS or portee not in C.PORTEES:
        raise C.FaitRefuse(f"statut parmi {C.STATUTS}, portée parmi {C.PORTEES}")
    if statut == C.REALISE and fin and preuve.publie_le and fin > preuve.publie_le[:10]:
        raise C.FaitRefuse("un fait réalisé ne finit pas après sa publication")
    connues = {tuple(x) for x in lignes_connues}
    lignes = tuple(sorted({tuple(map(str, x)) for x in rel.get("lignes") or () if isinstance(x, (list, tuple)) and len(x) == 2}))
    inconnues = [x for x in lignes if x not in connues]
    if inconnues:
        raise C.FaitRefuse(f"ligne inconnue de la société : {inconnues[0]}")
    prevoit = rel.get("prevoit_ses_ventes") is True
    if prevoit and (statut != C.PREVU or "$" not in dim):
        prevoit = False           # une croissance passée ou un nombre de clients ne prévoit pas des ventes
    fam = "$" if "$" in dim else "unite" if "unite" in dim else "an" if dim else unite
    publie = f"{' à '.join(f'{v:g}' for v in publies)} {unite.replace('$', r['monnaies'][ecrite]['signe']) if en_argent and ecrite in r['monnaies'] else unite}{suite}{change}"
    cle = hashlib.sha256(json.dumps([_plat(phrase), sorted(vs), unite, echelle], ensure_ascii=False).encode()).hexdigest()
    return C.Fait(emetteur=_net(emetteur), quoi=quoi, perimetre=perimetre, periode=_net(rel.get("periode")), debut=debut, fin=fin,
                  statut=statut, portee=portee, lignes=lignes, genre_d_unite=fam, dimension=tuple(sorted(dim.items())),
                  bas=min(vals), central=sum(vals) / len(vals), haut=max(vals), publie=publie, prevoit_ses_ventes=prevoit,
                  preuve=preuve, note_le=le, cle=cle)


# ── Ranger et lire ──────────────────────────────────────────────────────────────────────────────────
def _vers(f: C.Fait) -> dict[str, Any]:
    return json.loads(json.dumps(asdict(f), ensure_ascii=False))


def _depuis(d: Mapping[str, Any]) -> C.Fait:
    x = dict(d)
    x["preuve"] = C.Preuve(**x["preuve"])
    x["lignes"] = tuple(tuple(z) for z in x["lignes"])
    x["dimension"] = tuple((a, int(b)) for a, b in x["dimension"])
    return C.Fait(**x)


async def noter(depot: C.Depot, f: C.Fait) -> int | None:
    return await depot.ranger({"emetteur": f.emetteur, "genre": C.FAIT, "cle": f.cle, "le": f.note_le, "contenu": _vers(f)})


async def rayer(depot: C.Depot, emetteur: str, *, rang: int, motif: str, auteur: str, le: str) -> int | None:
    if len(_net(motif)) < 5 or not _net(auteur):
        raise C.FaitRefuse("rayer un fait exige un motif et un auteur")
    vise = next((n for n in await depot.notes(emetteur) if n["rang"] == rang and n["genre"] == C.FAIT), None)
    if vise is None:
        raise C.FaitRefuse(f"aucun fait n° {rang} au carnet de {emetteur}")
    return await depot.ranger({"emetteur": emetteur, "genre": C.RATURE, "cle": vise["cle"], "le": _jour(le, "le"),
                               "contenu": {"motif": _net(motif), "auteur": _net(auteur), "rang": rang}})


def _mois(avant: str, apres: str) -> float:
    a, b = date.fromisoformat(avant[:10]), date.fromisoformat(apres[:10])
    return (b - a).days / 30.4375


def _meme(a: C.Fait, b: C.Fait, ecart: float) -> bool:
    return (a.dimension == b.dimension and a.genre_d_unite == b.genre_d_unite and a.statut == b.statut
            and a.prevoit_ses_ventes == b.prevoit_ses_ventes and a.debut == b.debut and a.fin == b.fin and set(a.lignes) == set(b.lignes)
            and all(abs(x - y) <= ecart * max(abs(x), abs(y)) for x, y in ((a.bas, b.bas), (a.central, b.central), (a.haut, b.haut))))


async def lire(depot: C.Depot, emetteur: str, *, le: str, ligne: tuple[str, str] | None = None) -> C.CarnetLu:
    r = referentiel()
    notes = list(await depot.notes(emetteur))
    ratures = {n["cle"]: n["contenu"]["motif"] for n in notes if n["genre"] == C.RATURE}
    faits: list[C.FaitLu] = []
    perimes: list[C.FaitLu] = []
    rayes: list[tuple[C.FaitLu, str]] = []
    lus = [C.FaitLu(n["rang"], _depuis(n["contenu"])) for n in notes if n["genre"] == C.FAIT]
    # Les plus récents d'abord : la fin de la période décrite, à défaut la publication ; puis l'ordre des notes.
    lus.sort(key=lambda x: (x.fait.fin or x.fait.preuve.publie_le or x.fait.note_le, -x.rang), reverse=True)
    for x in lus:
        f = x.fait
        if ligne is not None and f.lignes and tuple(ligne) not in f.lignes:
            continue
        if f.cle in ratures:
            rayes.append((x, ratures[f.cle]))
            continue
        ref = f.preuve.publie_le or f.note_le
        if _mois(ref, le) > float(r["age_max_mois"]):
            perimes.append(x)
            continue
        i = next((i for i, y in enumerate(faits) if _meme(y.fait, f, float(r["ecart_meme_valeur"]))
                  and y.fait.preuve.document != f.preuve.document), None)
        if i is not None:
            y = faits[i]
            faits[i] = C.FaitLu(y.rang, y.fait, y.confirmations + (f.preuve,))
        else:
            faits.append(x)
    return C.CarnetLu(emetteur=emetteur, ligne=ligne, faits=tuple(faits), perimes=tuple(perimes), rayes=tuple(rayes),
                      version_referentiel=str(r["version"]), contradictions=_contradictions(faits, r))


# ── Les contradictions ──────────────────────────────────────────────────────────────────────────────
def _grandeur(f: C.Fait, vides: set[str]) -> frozenset[str]:
    """Ce que le fait dit mesurer (grandeur et périmètre), sans les mots vides ni ceux de la période, que ses dates portent."""
    return frozenset(_mots(f"{f.quoi} {f.perimetre}") - vides)


def _publies(f: C.Fait) -> list[float]:
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?(?:e[+-]?\d+)?", f.publie.split(" sur ")[0])][:2 if f.bas != f.haut else 1]


def _arrondi(f: C.Fait, v: float) -> tuple[float, int]:
    """La demi-unité du dernier chiffre écrit dans la phrase pour la valeur publiée `v`, et le nombre de chiffres écrits."""
    for m in _NOMBRE.findall(f.preuve.phrase):
        n = m.replace(",", "")
        if n.count(".") > 1 or not float(n) or not v:
            continue
        for e in (1.0, 1e3, 1e6, 1e9, 1e12, 0.01):
            if abs(float(n) * e / abs(v) - 1) < 1e-5:
                return 0.5 * 10 ** -len(n.partition(".")[2]) * e, len(n.replace(".", "").lstrip("0"))
    return 0.0, 0


def _contradictions(faits: Sequence[C.FaitLu], r: Mapping[str, Any]) -> tuple[C.Contradiction, ...]:
    ecart, vides = float(r["ecart_meme_valeur"]), set(r["mots_sans_objet"])
    vus = []
    for x in faits:
        p = _publies(x.fait)
        v = sum(p) / len(p)
        d, n = _arrondi(x.fait, p[0])
        vus.append((x, _grandeur(x.fait, vides), v, d, n))
    rendu = []

    def egaux(v: float, d: float, w: float, e: float) -> bool:
        return abs(v - w) <= max(ecart * max(abs(v), abs(w)), (d + e) * (1 + 1e-9))
    for i, (x, gx, v, d, n) in enumerate(vus):
        for y, gy, w, e, m in vus[i + 1:]:
            f, g = x.fait, y.fait
            if (f.dimension, f.genre_d_unite, f.statut, f.portee) != (g.dimension, g.genre_d_unite, g.statut, g.portee) \
                    or f.prevoit_ses_ventes != g.prevoit_ses_ventes or f.fin != g.fin:
                continue
            if f.statut == C.PREVU and f.preuve.publieur != g.preuve.publieur:
                continue                  # deux prévisionnistes ont le droit de ne pas être d'accord
            lignes = not f.lignes and not g.lignes or bool(set(f.lignes) & set(g.lignes))
            net, genre = min(n, m) >= int(r["chiffres_significatifs"]), ""    # assez de chiffres écrits pour que l'égalité ne soit pas un hasard
            if f.debut == g.debut and v * w and net:
                k = round(math.log10(abs(v / w)) / 3) if v * w > 0 else 0
                if k and egaux(v / 1000.0 ** k, d / 1000.0 ** k, w, e):
                    genre, motif = C.ECHELLE, "les mêmes chiffres à une échelle près"
            if not genre and lignes and f.fin:
                if f.debut == g.debut and gx == gy and not egaux(v, d, w, e):
                    genre, motif = C.CHIFFRE, "la même grandeur sur la même période a deux valeurs"
                elif net and " sur " in f.publie and " sur " in g.publie and egaux(v, d, w, e) \
                        and abs(f.central / g.central - 1) > float(r["ecart_de_duree"]):
                    genre, motif = C.DUREE, "le même montant est rapporté à deux durées"
            if genre:
                rendu.append(C.Contradiction(genre, x.rang, y.rang, f"{motif} : {f.publie} (n° {x.rang}) et {g.publie} (n° {y.rang})"))
    return tuple(rendu)


# ── Les recherches payées ───────────────────────────────────────────────────────────────────────────
def _cle_de_recherche(mots: str) -> str:
    return " ".join(sorted(_plat(mots).split()))


async def noter_recherche(depot: C.Depot, emetteur: str, *, mots: str, cherchait: str, documents: int, faits: int, le: str,
                          besoin: str = "", ligne: tuple[str, str] | None = None) -> int | None:
    if not _mots(mots):
        raise C.FaitRefuse("une recherche a des mots")
    if bool(_net(besoin)) != (ligne is not None):
        raise C.FaitRefuse("un besoin se dit pour une ligne, et l'un ne va pas sans l'autre")
    contenu: dict[str, Any] = {"mots": _net(mots), "cherchait": _net(cherchait), "documents": int(documents), "faits": int(faits)}
    cle = _cle_de_recherche(mots)
    if ligne is not None:
        contenu |= {"besoin": _net(besoin), "ligne": list(ligne)}
        cle += f" ¤{_net(besoin)}¤{ligne[0]}¤{ligne[1]}"
    return await depot.ranger({"emetteur": emetteur, "genre": C.RECHERCHE, "cle": f"{cle} @{_jour(le, 'le')}", "le": le, "contenu": contenu})


async def deja_cherche(depot: C.Depot, emetteur: str, mots: str, *, le: str, besoin: str = "", ligne: tuple[str, str] | None = None
                       ) -> Mapping[str, Any] | None:
    k, delai = _cle_de_recherche(mots), int(referentiel()["recherche_valable_jours"])
    for n in reversed(list(await depot.notes(emetteur))):
        if n["genre"] != C.RECHERCHE or (date.fromisoformat(le) - date.fromisoformat(n["le"])).days > delai:
            continue
        x = n["contenu"]
        if k and _cle_de_recherche(x["mots"]) == k or besoin and ligne is not None and x.get("besoin") == _net(besoin) and x.get("ligne") == list(ligne):
            return {"le": n["le"], **x}
    return None


# ── La base d'une ligne ─────────────────────────────────────────────────────────────────────────────
def etablir_base(lu: C.CarnetLu, *, ligne: tuple[str, str], contient: Sequence[str], retranche: Sequence[tuple[str, bool]],
                 motif: str, auteur: str, le: str) -> C.Base:
    par = {x.fait.cle: x.fait for x in lu.faits}
    contient, ote = tuple(contient), tuple((str(k), bool(t)) for k, t in retranche)
    cles = [*contient, *(k for k, _ in ote)]
    if not contient or len(set(cles)) != len(cles):
        raise C.FaitRefuse("la base contient au moins un fait, chacun une seule fois")
    if len(_net(motif)) < 10 or not _net(auteur):
        raise C.FaitRefuse("la base d'une ligne exige un motif et un auteur")
    absents = [k for k in cles if k not in par]
    if absents:
        raise C.FaitRefuse(f"fait absent du carnet en vigueur : {absents[0][:12]}")
    faits = [par[k] for k in cles]
    for f in faits:
        if dict(f.dimension) != {"$": 1, "an": -1} or f.statut != C.REALISE:
            raise C.FaitRefuse(f"« {f.quoi} » n'est pas une vente réalisée sur une période")
        if not f.debut or not f.fin:
            raise C.FaitRefuse(f"« {f.quoi} » n'a pas de dates : la base est celle d'une période")
    if len({(f.debut, f.fin) for f in faits}) != 1:
        raise C.FaitRefuse("les faits de la base décrivent des périodes différentes")
    haut = sum(par[k].central for k in contient)
    haut -= sum(par[k].central for k, tout in ote if tout)
    bas = haut - sum(par[k].central for k, tout in ote if not tout)
    if bas <= 0:
        raise C.FaitRefuse("la base est nulle ou négative : trop retranché")
    return C.Base(emetteur=lu.emetteur, ligne=tuple(ligne), contient=contient, retranche=ote, bas=bas, central=math.sqrt(bas * haut), haut=haut,
                  debut=faits[0].debut, fin=faits[0].fin, motif=_net(motif), auteur=_net(auteur), le=_jour(le, "le"))


async def noter_base(depot: C.Depot, b: C.Base) -> int | None:
    x = asdict(b)
    cle = hashlib.sha256(json.dumps([b.ligne, sorted(b.contient), sorted(b.retranche), b.auteur]).encode()).hexdigest()
    return await depot.ranger({"emetteur": b.emetteur, "genre": C.BASE, "cle": cle, "le": b.le, "contenu": json.loads(json.dumps(x))})


async def base_de(depot: C.Depot, emetteur: str, ligne: tuple[str, str]) -> C.Base | None:
    notes = list(await depot.notes(emetteur))
    rayes = {n["cle"] for n in notes if n["genre"] == C.RATURE}
    ok = []
    for n in notes:
        if n["genre"] != C.BASE or tuple(n["contenu"]["ligne"]) != tuple(ligne):
            continue
        x = n["contenu"]
        if rayes & {*x["contient"], *(k for k, _ in x["retranche"])}:
            continue
        ok.append((x["fin"], n["rang"], C.Base(**{**x, "ligne": tuple(x["ligne"]), "contient": tuple(x["contient"]),
                                                  "retranche": tuple((k, bool(t)) for k, t in x["retranche"])})))
    return max(ok, key=lambda z: z[:2])[2] if ok else None
