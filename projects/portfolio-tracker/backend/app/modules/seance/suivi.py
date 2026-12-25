"""Ce qu'on surveille après la décision, et contre quoi : la photo du jour où vous avez décidé. Voir `contrat.py`.

Constaté le 2026-12-25 : un nouveau trimestre périme les estimations, donc la valeur ; comparer aux chiffres du jour rendrait la surveillance muette au moment où elle sert. Constaté aussi : « une baisse sur
le trimestre » peut rester DANS notre fourchette annuelle. Un seuil se tire donc de ce que notre bas de fourchette laisse encore à faire, et un franchissement ne demande une revue que hors de la fourchette."""
from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta
from typing import Any, Mapping, Sequence

from . import contrat as C

_VENTES = "chiffre_affaires_de_la_ligne"
_PUBLIEES = ("publie", "par_difference", "difference_de_cumuls", "calcule")
EXERCICE, TRIMESTRE, PERIODE = "exercice", "trimestre", "periode"
_J = timedelta(days=1)
_d = date.fromisoformat


# ── Ce qui est publié ────────────────────────────────────────────────────────────────────────────────
def _genre(debut: str, fin: str) -> str:
    n, r = (_d(fin) - _d(debut)).days + 1, C.referentiel()
    a, b = r["trimestre_jours"]
    return EXERCICE if n >= int(r["exercice_jours_min"]) else TRIMESTRE if a <= n <= b else PERIODE


def publies(classeur: Any) -> list[dict[str, Any]]:
    if classeur is None:
        return []
    noms, cols = {x.cle: x.nom for x in classeur.lignes}, {c.id: c for c in classeur.colonnes_publiees()}
    out = []
    for x in classeur.cases:
        c = cols.get(x.colonne)
        if x.central is None or x.origine not in _PUBLIEES or not (c or x.colonne.startswith("FY")):
            continue
        fin = c.fin if c else x.colonne[2:]                    # un exercice plus ancien n'a pas de colonne au classeur : son nom porte sa clôture
        debut = c.debut if c else (_d(fin) - 364 * _J).isoformat()
        out.append({"ligne": list(x.ligne), "nom": noms.get(x.ligne, " × ".join(z for z in x.ligne if z)), "variable": x.variable, "debut": debut, "fin": fin, "genre": _genre(debut, fin), "valeur": x.central})
    return sorted(out, key=lambda p: (p["ligne"], p["variable"], p["fin"], p["debut"]))


def _cle(p: Mapping[str, Any]) -> tuple[Any, ...]:
    return (*p["ligne"], p["variable"], p["debut"], p["fin"])


def _cumul(serie: Sequence[Mapping[str, Any]], debut: date, fin: date) -> tuple[float, date]:
    """Ce qui est publié DANS cet exercice, sans l'exercice lui-même : la plus longue période partie du début, puis ce qui la suit ; et jusqu'où cela va."""
    tot, bout = 0.0, debut - _J
    while True:
        suite = [p for p in serie if p["genre"] != EXERCICE and abs((_d(p["debut"]) - bout).days - 1) <= 10 and _d(p["fin"]) <= fin + 20 * _J]
        if not suite:
            return tot, bout
        p = max(suite, key=lambda z: z["fin"])
        tot, bout = tot + p["valeur"], _d(p["fin"])


def reunir(avant: Sequence[Mapping[str, Any]], apres: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """L'histoire connue le jour de la décision et ce qui est publié depuis ; le dernier trimestre d'un exercice, que personne ne publie, se tire par différence (`deduit`)."""
    tous = {_cle(p): dict(p) for p in (*avant, *apres)}
    for p in list(tous.values()):
        if p["genre"] != EXERCICE or p["variable"] != _VENTES:
            continue
        serie = [q for q in tous.values() if q["ligne"] == p["ligne"] and q["variable"] == _VENTES]
        cumul, bout = _cumul(serie, _d(p["debut"]), _d(p["fin"]))
        debut = (bout + _J).isoformat()
        if bout >= _d(p["debut"]) and bout < _d(p["fin"]) and _genre(debut, p["fin"]) == TRIMESTRE:
            q = p | {"debut": debut, "genre": TRIMESTRE, "valeur": p["valeur"] - cumul, "deduit": True}
            tous.setdefault(_cle(q), q)
    return sorted(tous.values(), key=lambda p: (p["fin"], p["debut"]))


# ── Nos chiffres en face ───────────────────────────────────────────────────────────────────────────
def _prevu(memo: Mapping[str, Any], ligne: Sequence[str], variable: str) -> Mapping[str, Any] | None:
    return next((x for x in (*memo["lignes"], *memo["activites"], *memo["couts"]) if list(x["ligne"]) == list(ligne) and x["variable"] == variable), None)


def attendu(memo: Mapping[str, Any], prevu: Mapping[str, Any], p: Mapping[str, Any], serie: Sequence[Mapping[str, Any]]) -> tuple[float, float, int] | None:
    """(bas, haut, périodes qui restent, celle-ci comprise) pour cette période : ce que notre fourchette de l'année lui laisse, une fois déduit ce qui était déjà publié."""
    fin = _d(p["fin"])
    ans = [(c, _d(c["fin"])) for c in memo["annees"] if prevu["annees"].get(c["id"])]
    c = next(((c, f) for c, f in ans if f >= fin - 45 * _J), None)
    if c is None:
        return None
    t = prevu["annees"][c[0]["id"]]
    if p["genre"] == EXERCICE:
        return (t["bas"], t["haut"], 1) if abs((c[1] - fin).days) <= 45 else None
    if p["genre"] != TRIMESTRE or prevu["variable"] != _VENTES:
        return None
    cumul, bout = _cumul([q for q in serie if q["fin"] < p["fin"]], c[1] - 364 * _J, c[1])
    if abs((_d(p["debut"]) - bout).days - 1) > 10:
        return None                                            # un trimestre manque avant celui-ci : le reste à faire ne se connaît pas
    n = max(1, round((c[1] - bout).days / 91.25))
    return (t["bas"] - cumul) / n, (t["haut"] - cumul) / n, n


def _serie(ps: Sequence[Mapping[str, Any]], ligne: Sequence[str], variable: str) -> list[Mapping[str, Any]]:
    return sorted((p for p in ps if list(p["ligne"]) == list(ligne) and p["variable"] == variable), key=lambda p: (p["fin"], p["debut"]))


def _mesure(point: Mapping[str, Any], p: Mapping[str, Any], serie: Sequence[Mapping[str, Any]]) -> float | None:
    """Ce que le point regarde dans cette période ; None si la période de comparaison n'est pas publiée : illisible, jamais zéro."""
    if point["lecture"] == "niveau":
        return p["valeur"]
    recul = 0 if point["lecture"] == "variation_sequentielle" else 365
    memes = [q for q in serie if q["genre"] == p["genre"] and q["fin"] < p["fin"]]
    ref = next((q for q in memes if abs((_d(p["debut"]) - _d(q["fin"])).days - 1) <= 10), None) if not recul else next((q for q in memes if abs((_d(p["fin"]) - _d(q["fin"])).days - recul) <= 20), None)
    return None if ref is None or ref["valeur"] <= 0 else p["valeur"] / ref["valeur"] - 1


def _franchi(point: Mapping[str, Any], x: float) -> bool:
    return x < point["seuil"] if point["sens"] == C.SOUS else x > point["seuil"]


def proposer(memo: Mapping[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for d in memo["debats"]:
        quoi = {"phrase": d["signe"] or f"{d['nom']} : hors de notre fourchette", "origine": d["question"] or d["nom"]}
        ligne = list(d["ligne"])
        v = _VENTES if ligne[0] != "#couts" else next((x["variable"] for x in memo["couts"] if x["ligne"] == ligne), "")
        # Une ligne que la société ne publie pas ne se guette pas : l'activité publiée qui la contient, si (constaté le 2026-12-25 : Schneider ne publie jamais ses ventes aux centres de données).
        au_dessus = next((x for x in memo["activites"] if ligne in x["lignes"]), None) if not _serie(memo["publies"], ligne, v) else None
        if au_dessus:
            ligne = list(au_dessus["ligne"])
        prevu, serie = _prevu(memo, ligne, v), _serie(memo["publies"], ligne, v)
        if prevu is None or not serie or d["genre"] == "developpement":
            out.append(quoi | {"sorte": C.DOCUMENT})
            continue
        genre = TRIMESTRE if v == _VENTES and any(p["genre"] != EXERCICE for p in serie) else EXERCICE
        debut = _d(serie[-1]["fin"]) + _J
        a = attendu(memo, prevu, {"genre": genre, "debut": debut.isoformat(), "fin": (debut + (90 if genre == TRIMESTRE else 364) * _J).isoformat()}, serie)
        if a is None:
            out.append(quoi | {"sorte": C.DOCUMENT})
            continue
        if any(z.get("ligne") == ligne and z["variable"] == v for z in out):      # deux débats sur deux lignes d'une même activité : un seul chiffre à lire
            continue
        haut = ligne[0] == "#couts"
        out.append(quoi | {"sorte": C.CHIFFRE, "ligne": ligne, "nom": prevu["nom"], "variable": v, "periode": genre, "lecture": "niveau", "sens": C.AU_DESSUS if haut else C.SOUS, "seuil": a[1] if haut else a[0]})
    out += [{"phrase": s["signe"], "origine": s["cause"], "sorte": C.DEHORS} for s in memo["pertes"]["scenarios"] if s["signe"]]
    return out[:int(C.referentiel()["points_max"])]


def verifier(points: Sequence[Mapping[str, Any]], memo: Mapping[str, Any], *, revue_le: str, le: str) -> tuple[list[dict[str, Any]], list[str]]:
    r, out, fautes = C.referentiel(), [], []
    if len(points) > int(r["points_max"]):
        fautes.append(f"au plus {r['points_max']} signes à guetter : au-delà, personne ne les suit")
    for i, x in enumerate(points[:int(r["points_max"])], 1):
        p = {"rang": i, "phrase": " ".join(str(x.get("phrase") or "").split()), "origine": str(x.get("origine") or ""), "sorte": x.get("sorte"), "attendu_le": str(x.get("attendu_le") or revue_le), "deja_vrai": False}
        try:
            tot = (_d(p["attendu_le"]) - _d(le)).days
        except ValueError:
            tot = 0
        if len(p["phrase"]) < int(r["motif_min"]) or p["sorte"] not in C.SORTES:
            fautes.append(f"signe {i} : dites ce qu'on verrait, et où on le lirait")
        elif not 0 < tot <= int(r["revue_jours_max"]):
            fautes.append(f"signe {i} : dites avant quelle date on doit l'avoir lu, dans l'année")
        elif p["sorte"] == C.CHIFFRE:
            p |= {k: x.get(k) for k in ("ligne", "variable", "periode", "lecture", "sens", "seuil")}
            prevu = _prevu(memo, p["ligne"] or (), p["variable"])
            if prevu is None or p["periode"] not in (TRIMESTRE, EXERCICE) or p["lecture"] not in C.LECTURES or p["sens"] not in (C.SOUS, C.AU_DESSUS) or isinstance(p["seuil"], bool) \
                    or not isinstance(p["seuil"], (int, float)):
                fautes.append(f"signe {i} : choisissez une ligne chiffrée, ce qu'on y lit et un seuil")
                continue
            serie = _serie(memo["publies"], p["ligne"], p["variable"])
            dernier = next((q for q in reversed(serie) if q["genre"] == p["periode"]), None)
            m = _mesure(p, dernier, serie) if dernier else None
            # Un montant à dépasser au prochain trimestre n'est pas un signe déjà donné : seule une variation peut l'être.
            p |= {"nom": prevu["nom"], "deja_vrai": p["lecture"] != "niveau" and m is not None and _franchi(p, m)}
        out.append(p)
    return out, fautes


# ── Le passage du jour ────────────────────────────────────────────────────────────────────────────
def _prix(dec: Mapping[str, Any], cours: float) -> tuple[str, str, str]:
    """(état du cours, niveau, en clair) face aux bornes que la décision a fixées."""
    v, pire = dec["photo"]["valeur"], [s["valeur"] for s in dec["photo"]["pertes"]["scenarios"] if s["valeur"] is not None]
    if dec["decision"] == C.ATTENDRE and dec["prix_max"] is not None and cours <= dec["prix_max"]:
        return "au_prix", C.REVUE, f"le cours ({cours:.2f}) est passé sous le prix maximal que vous vous êtes fixé ({dec['prix_max']:.2f})"
    if dec["decision"] == C.INVESTIR and pire and cours < min(pire):
        return "sous_le_pire", C.REVUE, f"le cours ({cours:.2f}) est sous la valeur de notre pire scénario ({min(pire):.2f}) : le marché sait peut-être ce que nous ne savons pas"
    if dec["decision"] == C.INVESTIR and v.get("haut") is not None and cours > v["haut"]:
        return "au_dessus_du_haut", C.REVUE, f"le cours ({cours:.2f}) dépasse le haut de notre fourchette ({v['haut']:.2f}) : il ne reste plus rien à attendre de nos propres chiffres"
    return "entre", C.DIT, f"le cours ({cours:.2f}) est revenu entre les bornes de votre décision"


def _des_publications(dec: Mapping[str, Any], publies_: Sequence[Mapping[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    memo, out = dec["photo"], []
    tous, connus = reunir(memo["publies"], publies_), {_cle(p) for p in reunir(memo["publies"], ())}
    debattues = {tuple(d["ligne"]) for d in memo["debats"]}
    debattues |= {tuple(x["ligne"]) for x in memo["activites"] if debattues & {tuple(z) for z in x["lignes"]}}
    for p in tous:
        prevu = _prevu(memo, p["ligne"], p["variable"])
        serie = _serie(tous, p["ligne"], p["variable"])
        if prevu is None or _cle(p) in connus or p["fin"] <= max((q["fin"] for q in serie if _cle(q) in connus), default=""):
            continue
        a = attendu(memo, prevu, p, serie)
        dans = a is not None and a[0] <= p["valeur"] <= a[1]
        base = {"nom": prevu["nom"], "ligne": list(p["ligne"]), "variable": p["variable"], "debut": p["debut"], "fin": p["fin"], "observe": p["valeur"], "bas": a[0] if a else None, "haut": a[1] if a else None}
        if not p.get("deduit"):
            # Une année close hors de la fourchette dément la prévision ; un trimestre dont il en reste d'autres peut encore se rattraper.
            clos = a is not None and a[2] == 1
            niveau = C.DIT if a is None or dans else C.REVUE if clos and tuple(p["ligne"]) in debattues else C.A_LIRE
            dit = "publié, sans prévision comparable en face" if a is None else "publié, dans notre fourchette" if dans else f"publié, {'sous' if p['valeur'] < a[0] else 'au-dessus de'} ce que notre fourchette laissait attendre"
            out.append((f"publie:{'|'.join(p['ligne'])}:{p['variable']}:{p['debut']}:{p['fin']}", {"genre": "publie", "niveau": niveau, "dit": dit, **base}))
        for q in dec["points"]:
            if q["sorte"] != C.CHIFFRE or list(q["ligne"]) != list(p["ligne"]) or q["variable"] != p["variable"] or q["periode"] != p["genre"]:
                continue
            m = _mesure(q, p, serie)
            if m is None:
                continue
            f = _franchi(q, m)
            out.append((f"point:{q['rang']}:{p['fin']}", {"genre": "point", "point": q["rang"], "niveau": C.DIT if not f else C.A_LIRE if dans else C.REVUE,
                                                           "dit": f"{'seuil franchi' if f else 'seuil non franchi'} : {q['phrase']}", "franchi": f, "mesure": m, "seuil": q["seuil"], **base}))
    return out


def _des_publications_du_site(deja: Sequence[Mapping[str, Any]], depots: Mapping[str, Any], le: str) -> list[tuple[str, dict[str, Any]]]:
    """Une société sans registre : sa page de publications ne date pas ses liens, un lien est neuf s'il n'y était pas au premier passage. Une page en panne ce jour-là ne sert pas de point de départ : tout y
    paraîtrait neuf le lendemain."""
    xs = depots.get("publications")
    if xs is None:
        return []
    connus = next((set(c["liens"]) for c in deja if c["genre"] == "publications"), None)
    if connus is None:
        return [] if depots["panne"] else [("publications", {"genre": "publications", "niveau": C.DIT, "liens": sorted(x["identifiant"] for x in xs), "dit": f"{len(xs)} publications déjà en ligne sur le site de la société"})]
    return [(f"depot:{x['identifiant']}", {"genre": "depot", "niveau": C.A_LIRE, "dit": f"publié sur le site de la société, vu le {le} : {x['titre'] or x['adresse'].rstrip('/').rpartition('/')[2]}", "adresse": x["adresse"], "depose_le": le,
                                          "depot": dict(x)}) for x in xs if x["identifiant"] not in connus]


async def veiller(depot: C.Depot, emetteur: str, etat: Mapping[str, Any], *, le: str) -> list[dict[str, Any]]:
    ds = await depot.decisions(emetteur)
    if not ds or ds[-1]["decision"] not in C.SUIVIES:
        return []
    dec, r = ds[-1], C.referentiel()
    memo, deja, faits, pannes = dec["photo"], await depot.constats(dec["rang"]), [], []
    # Le cours : une alerte par franchissement, pas une par jour.
    cours = etat.get("cours")
    if cours is None or (_d(le) - _d(cours["le"])).days > int(r["cours_jours_max"]):
        pannes.append("aucun cours récent : le prix n'est pas surveillé" + (f" depuis le {cours['le']}" if cours else ""))
    else:
        dernier = next((c["etat"] for c in reversed(deja) if c["genre"] == "prix"), _prix(dec, memo["cours"]["valeur"])[0] if memo["cours"] else "entre")
        ou, niveau, dit = _prix(dec, cours["valeur"])
        if ou != dernier:
            faits.append((f"prix:{ou}:{cours['le']}", {"genre": "prix", "niveau": niveau, "etat": ou, "dit": dit, "observe": cours["valeur"]}))
    faits += _des_publications(dec, etat.get("publies") or ())
    # Nos propres chiffres, refaits depuis.
    if "rangs" in etat:
        rangs = sorted([a["genre"], a["rang"]] for a in etat["rangs"])
        change, avant, neuf = rangs != sorted([a["genre"], a["rang"]] for a in memo["chiffres"]["estimations"]), memo["valeur"].get("central"), etat.get("valeur")
        ecart = None if avant is None or neuf is None else neuf / avant - 1 if avant else None
        quoi = ("revue", C.REVUE, f"notre valeur est passée de {avant:.2f} à {neuf:.2f}") if ecart is not None and abs(ecart) >= float(r["ecart_de_valeur"]) else \
            ("perimee", C.A_LIRE, "nos estimations sont périmées ou incomplètes : la surveillance se fait contre les chiffres du jour de la décision") if avant is not None and neuf is None else \
            ("change", C.A_LIRE, "une estimation a été refaite ; notre valeur change peu") if change else None
        if quoi:
            faits.append((f"valeur:{quoi[0]}:{hashlib.sha256(json.dumps(rangs).encode()).hexdigest()[:12]}", {"genre": "valeur", "niveau": quoi[1], "dit": quoi[2], "observe": neuf}))
    if etat.get("faits_valides") is not None:
        valides = set(etat["faits_valides"])
        for f, pour in [(d["pour"], True) for d in memo["debats"]] + [(d["contre"], False) for d in memo["debats"]]:
            if f and f["rang"] not in valides:
                faits.append((f"raye:{f['rang']}", {"genre": "raye", "niveau": C.REVUE if pour else C.A_LIRE, "dit": f"un fait qui {'appuyait' if pour else 'contredisait'} votre décision ne vaut plus : {f['quoi']}"}))
    # Ce que la société a déposé : listé, à lire par vous.
    depots = etat.get("depots") or {"registre": "", "depots": [], "panne": ""}
    if depots["panne"]:
        pannes.append(f"dépôts de la société non relevés : {depots['panne']}")
    elif not depots["registre"] and depots.get("publications") is None:
        pannes.append("aucun registre ne liste les annonces de cette société : elles sont à lire sur son site")
    faits += [(f"depot:{x['identifiant']}", {"genre": "depot", "niveau": C.A_LIRE, "dit": f"déposé le {x['depose_le']} : {x['formulaire']}", "adresse": x["adresse"], "depose_le": x["depose_le"], "depot": dict(x)}) for x in depots["depots"]]
    faits += _des_publications_du_site(deja, depots, le)
    if le >= dec["revue_le"]:
        faits.append(("revue", {"genre": "revue", "niveau": C.REVUE, "dit": f"la revue était fixée au {dec['revue_le']}"}))
    vus = {c["point"] for c in (*deja, *(f for _, f in faits)) if c["genre"] in ("point", "vous")}
    faits += [(f"muet:{p['rang']}", {"genre": "muet", "point": p["rang"], "niveau": C.A_LIRE, "dit": f"attendu avant le {p['attendu_le']}, rien n'a été lu : {p['phrase']}"})
              for p in dec["points"] if p["rang"] not in vus and le > p["attendu_le"]]
    neufs = [{"cle": k, **f} for k, f in faits if await depot.constater(dec["rang"], k, {**f, "le": le})]
    await depot.constater(dec["rang"], f"passage:{le}", {"genre": "passage", "niveau": C.DIT, "le": le, "pannes": pannes, "dit": f"passage du {le}", "cours": cours, "registre": depots["registre"]})
    return neufs


async def repondre(depot: C.Depot, emetteur: str, *, point: int, constat: int, reponse: str, motif: str, auteur: str, le: str) -> None:
    ds = await depot.decisions(emetteur)
    if not ds:
        raise C.DecisionRefusee("aucune décision en vigueur")
    dec, motif = ds[-1], " ".join(motif.split())
    if constat:
        if reponse != "lu" or not any(c["rang"] == constat and c["niveau"] == C.A_LIRE for c in await depot.constats(dec["rang"])):
            raise C.DecisionRefusee("ce constat n'est pas à lire")
        await depot.constater(dec["rang"], f"lu:{constat}", {"genre": "lu", "niveau": C.DIT, "constat": constat, "dit": motif, "auteur": auteur, "le": le})
        return
    if reponse not in ("constate", "pas_constate") or point not in {p["rang"] for p in dec["points"]}:
        raise C.DecisionRefusee("dites de quel signe il s'agit, et s'il est constaté")
    if len(motif) < int(C.referentiel()["motif_min"]):
        raise C.DecisionRefusee("dites où vous l'avez lu")
    if not await depot.constater(dec["rang"], f"vous:{point}:{le}:{reponse}", {"genre": "vous", "point": point, "niveau": C.REVUE if reponse == "constate" else C.DIT, "dit": motif, "franchi": reponse == "constate", "auteur": auteur, "le": le}):
        raise C.DecisionRefusee("déjà inscrit aujourd'hui")


async def lire(depot: C.Depot, emetteur: str, *, le: str) -> dict[str, Any]:
    ds = await depot.decisions(emetteur)
    resume = lambda d: {k: d[k] for k in ("rang", "decision", "conviction", "motif", "marge_exigee", "prix_max", "revue_le", "le", "auteur", "reserves", "conditions")} | {  # noqa: E731
        "cours": d["photo"]["cours"], "valeur": {k: d["photo"]["valeur"].get(k) for k in ("bas", "central", "haut")}}
    if not ds:
        return {"etat": "aucune", "decision": None, "avant": [], "points": [], "a_lire": [], "revues": [], "dits": [], "passage": None, "lectures": []}
    dec, cs = ds[-1], await depot.constats(ds[-1]["rang"])
    lus = {c["constat"] for c in cs if c["genre"] == "lu"}
    vus = {c["document"] for c in cs if c["genre"] == "lecture"}          # lus en entier par l'outil : ce qu'ils apportent est à lire, plus eux
    revues = [c for c in cs if c["niveau"] == C.REVUE]
    suivie = dec["decision"] in C.SUIVIES
    if suivie and le >= dec["revue_le"] and not any(c["genre"] == "revue" for c in revues):      # la date est passée, même si aucun passage n'a tourné depuis
        revues.append({"genre": "revue", "niveau": C.REVUE, "dit": f"la revue était fixée au {dec['revue_le']}", "le": le})
    return {"etat": "close" if not suivie else "a_revoir" if revues else "en_vigueur", "decision": resume(dec) | {"points": dec["points"], "reponses": dec["reponses"], "photo": dec["photo"]},
            "avant": [resume(d) for d in reversed(ds[:-1])],
            "points": [p | {"dernier": next((c for c in reversed(cs) if c.get("point") == p["rang"]), None)} for p in dec["points"]],
            "a_lire": [c for c in cs if c["niveau"] == C.A_LIRE and c["rang"] not in lus and not (c["genre"] == "depot" and c["cle"] in vus)], "revues": revues,
            "dits": [c for c in cs if c["niveau"] == C.DIT and c["genre"] not in ("passage", "lu", "lecture", "lecture_manquee", "envoi", "publications")], "passage": next((c for c in reversed(cs) if c["genre"] == "passage"), None),
            "lectures": [{**c, "titre": next((d["dit"] for d in cs if d["cle"] == c["document"]), "")} for c in cs if c["genre"] in ("lecture", "lecture_manquee")]}
