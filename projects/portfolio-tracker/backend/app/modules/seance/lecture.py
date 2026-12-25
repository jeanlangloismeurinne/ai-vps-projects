"""Lire ce que la société vient de publier, pour les seules questions dont dépend votre décision. Voir `contrat.py`.

*Ce que ferait un vrai fonds* : l'analyste lit le communiqué le soir même, un crayon à la main, avec la liste des signes à guetter et des débats ; il souligne les phrases, puis dit ce qu'elles changent. Il
prévient le gérant ; il ne rouvre pas la décision à sa place.

En deux temps, parce qu'un modèle lu une seule fois n'est pas stable : (1) relever des phrases, que le code retrouve mot pour mot dans le document ou écarte ; (2) juger chaque phrase, cinq avis indépendants,
gardée si la majorité dit la même chose. Un signe « donné » d'après le modèle est À LIRE, jamais une revue : c'est votre confirmation qui la demande.
"""
from __future__ import annotations

import asyncio
from collections import Counter
from typing import Any, Awaitable, Callable, Mapping, Sequence

from app.modules.connaissance import contrat as K

from . import contrat as C

# (consigne, message, température) → (objet JSON ou None, dépense en dollars)
Appel = Callable[[str, str, float], Awaitable[tuple[Any, float]]]
# un dépôt listé → (ses parties {partie, lignes}, ce qui a empêché de l'ouvrir)
Ouvrir = Callable[[Mapping[str, str]], Awaitable[tuple[Sequence[Mapping[str, Any]], str]]]
# un dépôt listé → les lignes du rapport périodique d'avant (vide : ce n'en est pas un, ou il n'y en a pas)
Avant = Callable[[Mapping[str, str]], Awaitable[Sequence[str]]]

RELEVER = """Vous êtes analyste dans un fonds. La société suivie vient de publier un document. On vous donne des QUESTIONS : des signes à guetter (S1, S2…) et les débats dont dépend la décision d'investissement (D1, D2…). On vous donne une PARTIE du document.
Relevez les phrases qui apportent un FAIT sur l'une de ces questions : un chiffre, un résultat, un événement survenu, une décision, une prévision chiffrée de la société. N'en relevez pas pour les généralités, les mises en garde types (« nos résultats pourraient différer »), les listes de risques possibles, les définitions.
Chaque phrase est recopiée MOT POUR MOT, entière, dans la langue du document ; une ligne de tableau se recopie entière. Au plus {max} phrases, les plus directes d'abord. Aucune phrase utile : une liste vide, c'est une réponse normale.
Répondez par un objet JSON : {"releves": [{"question": "S1", "phrase": "…"}]}"""
JUGER = """Vous êtes analyste dans un fonds. Le fonds a pris une décision sur une société, avec un SIGNE à guetter ou un DÉBAT dont elle dépend. La société vient de publier des phrases ; pour CHACUNE, dites ce qu'elle établit, à elle seule.
Pour un signe : "donne" (la phrase établit que ce signe s'est produit, tel qu'il est écrit : même grandeur, même sens, même seuil s'il en a un), "contraire" (elle établit qu'il ne s'est pas produit alors qu'il était attendu, ou que les choses vont dans l'autre sens), "sans_effet".
Pour un débat : "contre" (un fait neuf qui affaiblit ce que nous supposons), "pour" (un fait neuf qui l'appuie), "sans_effet".
"sans_effet" aussi quand la phrase redit ce que nous savions déjà le jour de la décision, porte sur un autre produit, une autre population ou une autre période, annonce une intention sans fait, ou demande une supposition pour être reliée à la question. Dans le doute : "sans_effet".
"en_clair" : une phrase en français, simple, qui dit ce que la société annonce et ce que cela change pour la question ; aucun chiffre qui ne soit dans la phrase citée.
Répondez par un objet JSON : {"phrases": [{"id": "P1", "verdict": "sans_effet", "en_clair": "…"}]}"""
SIGNE, DEBAT = "signe", "debat"
VERDICTS = {SIGNE: ("donne", "contraire", "sans_effet"), DEBAT: ("contre", "pour", "sans_effet")}
SANS_EFFET = "sans_effet"
RASSURE = ("pour", "contraire")             # inscrit sur la page, sans vous déranger


def questions(decision: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Ce qu'on cherche dans un document : les signes que le code ne lit pas dans les comptes, et chaque débat du mémo signé."""
    memo = decision["photo"]
    out = {f"S{p['rang']}": {"genre": SIGNE, "rang": p["rang"], "nom": p["phrase"], "dit": f"SIGNE À GUETTER : {p['phrase']}" + (f" (à propos de : {p['origine']})" if p.get("origine") else "")}
           for p in decision["points"] if p["sorte"] != C.CHIFFRE}
    for i, d in enumerate(memo["debats"], 1):
        ans = [(a["fin"][:4], d["valeurs"][a["id"]]) for a in memo["annees"] if a["id"] in d["valeurs"]]
        suppose = " ; ".join(f"{an} : {v['central']:.4g} (de {v['bas']:.4g} à {v['haut']:.4g})" for an, v in ans)
        savait = " ; ".join(f"{x['quoi']}" for x in (d["pour"], d["contre"]) if x)
        out[f"D{i}"] = {"genre": DEBAT, "rang": i, "nom": d["question"] or d["nom"],
                        "dit": f"DÉBAT sur « {d['nom']} » : {d['question']} Ce que nous supposons — {d['quoi']}" + (f" : {suppose}" if suppose else "") + (f". Ce que nous savions déjà : {savait}" if savait else "")}
    return out


def a_lire(constats: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Les documents listés depuis la décision et pas encore lus, du plus ancien au plus récent ; un document trois fois impossible à lire vous reste."""
    lus = {c["document"] for c in constats if c["genre"] == "lecture"}
    rates = Counter(c["document"] for c in constats if c["genre"] == "lecture_manquee")
    return [c for c in constats if c["genre"] == "depot" and c.get("depot") and c["cle"] not in lus and rates[c["cle"]] < int(C.referentiel()["lecture"]["essais_max"])]


def _parties(parties: Sequence[Mapping[str, Any]], taille: int) -> list[str]:
    """Le document en morceaux d'au plus `taille` caractères, coupés entre deux lignes."""
    out: list[str] = []
    for p in parties:
        morceau: list[str] = []
        n = 0
        for x in p["lignes"]:
            if n + len(x) > taille and morceau:
                out.append(f"[{p['partie']}]\n" + "\n".join(morceau))
                morceau, n = [], 0
            morceau.append(x)
            n += len(x) + 1
        if morceau:
            out.append(f"[{p['partie']}]\n" + "\n".join(morceau))
    return out


class LectureImpossible(Exception):
    """Le modèle n'a pas répondu assez de fois pour conclure ; `usd` : ce que cela a coûté quand même."""

    def __init__(self, motif: str, usd: float) -> None:
        super().__init__(motif)
        self.usd = usd


async def lire_un_document(appel: Appel, decision: Mapping[str, Any], parties: Sequence[Mapping[str, Any]], *, raison_sociale: str, avant: Sequence[str] = ()) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """(ce que le document apporte, le compte de la lecture). Une réponse du modèle qui manque n'est jamais prise pour « rien à signaler ». `avant` : le rapport précédent ; une phrase qui y était déjà, mot pour
    mot, n'est pas une nouvelle (constaté sur NVIDIA : « extended lead times of more than 12 months », recopiée de trimestre en trimestre)."""
    deja_ecrit = K.normaliser(" ".join(avant))
    r, qs, usd = C.referentiel()["lecture"], questions(decision), 0.0
    morceaux = _parties(parties, int(r["caracteres_par_partie"]))
    if not qs:
        return [], {"usd": 0.0, "parties": len(morceaux), "relevees": 0, "ecartees": 0, "deja_ecrites": 0, "questions": 0}
    enonce = f"SOCIÉTÉ : {raison_sociale}. Décision prise le {decision['le']}.\n\nQUESTIONS\n" + "\n".join(f"{i} — {q['dit']}" for i, q in qs.items())
    consigne = RELEVER.replace("{max}", str(int(r["releves_max"])))
    trouvees: dict[str, list[str]] = {}
    ecartees, vieilles = 0, set()
    for m in morceaux:                                  # une partie après l'autre : deux lectures chacune, réunies
        reps = await asyncio.gather(*(appel(consigne, f"{enonce}\n\nPARTIE DU DOCUMENT\n{m}", 0.2) for _ in range(int(r["lectures"]))))
        usd += sum(d for _, d in reps)
        bonnes = [o["releves"] for o, _ in reps if isinstance(o, Mapping) and isinstance(o.get("releves"), list)]
        if not bonnes:
            raise LectureImpossible("le modèle n'a pas rendu de relevé lisible", usd)
        for x in (x for o in bonnes for x in o if isinstance(x, Mapping)):
            phrase, q = " ".join(str(x.get("phrase") or "").split()), str(x.get("question") or "")
            if q not in qs or not phrase:
                continue
            if K.extrait_introuvable([phrase], [m]) is not None:
                ecartees += 1
            elif deja_ecrit and K.normaliser(phrase) in deja_ecrit:
                vieilles.add(K.normaliser(phrase))
            elif not any(K.normaliser(phrase) in K.normaliser(y) or K.normaliser(y) in K.normaliser(phrase) for y in trouvees.get(q, ())):
                trouvees.setdefault(q, []).append(phrase)
    apports: list[dict[str, Any]] = []
    n = int(r["avis"])
    for i, phrases in trouvees.items():
        phrases, q = phrases[:int(r["phrases_max"])], qs[i]
        msg = f"SOCIÉTÉ : {raison_sociale}. Décision prise le {decision['le']}.\n\n{q['dit']}\n\nPHRASES PUBLIÉES\n" + "\n".join(f"P{k} : « {p} »" for k, p in enumerate(phrases, 1))
        reps = await asyncio.gather(*(appel(JUGER, msg, 0.3) for _ in range(n)))
        usd += sum(d for _, d in reps)
        avis = [{str(x.get("id")): x for x in o["phrases"] if isinstance(x, Mapping) and x.get("verdict") in VERDICTS[q["genre"]]} for o, _ in reps if isinstance(o, Mapping) and isinstance(o.get("phrases"), list)]
        if len(avis) <= n // 2:
            raise LectureImpossible(f"{len(avis)} avis lisibles sur {n}", usd)
        for k, p in enumerate(phrases, 1):
            siens = [a[f"P{k}"] for a in avis if f"P{k}" in a]
            v, voix = Counter(x["verdict"] for x in siens).most_common(1)[0] if siens else (SANS_EFFET, 0)
            if v != SANS_EFFET and voix > n // 2:
                clair = next((" ".join(str(x.get("en_clair") or "").split()) for x in siens if x["verdict"] == v and x.get("en_clair")), "")
                meme = next((a for a in apports if (a["question"], a["verdict"]) == (i, v)), None)
                if meme is None:
                    apports.append({"question": i, **{z: q[z] for z in ("genre", "rang", "nom")}, "verdict": v, "voix": voix, "avis": n, "phrase": p[:600], "autres": [], "en_clair": clair[:400]})
                else:                                   # une question, un sens : un seul constat, avec toutes ses phrases
                    meme["autres"].append(p[:600])
    return apports, {"usd": round(usd, 6), "parties": len(morceaux), "relevees": sum(map(len, trouvees.values())), "ecartees": ecartees, "deja_ecrites": len(vieilles), "questions": len(qs)}


_DIT = {"donne": "signe peut-être donné, à confirmer par vous", "contraire": "va à l'encontre d'un signe guetté", "contre": "fait neuf contre notre hypothèse", "pour": "fait neuf pour notre hypothèse"}


async def lire_les_documents(depot: C.Depot, emetteur: str, *, ouvrir: Ouvrir, avant: Avant, appel: Appel, raison_sociale: str, le: str) -> list[dict[str, Any]]:
    """Tous les documents en attente, jusqu'au plafond du soir ; ce qui reste attend demain. Chaque document s'inscrit d'un bloc : interrompu, il se relit."""
    r = C.referentiel()["lecture"]
    ds = await depot.decisions(emetteur)
    if not r["actif"] or not ds or ds[-1]["decision"] not in C.SUIVIES:
        return []
    dec, neufs, usd = ds[-1], [], 0.0

    async def inscrire(cle: str, contenu: Mapping[str, Any]) -> None:
        if await depot.constater(dec["rang"], cle, {**contenu, "le": le}):
            neufs.append({"cle": cle, **contenu})
    for c in a_lire(await depot.constats(dec["rang"])):
        if usd >= float(r["plafond_usd"]):
            break
        parties, panne = await ouvrir(c["depot"])
        if not parties:
            await inscrire(f"lecture_manquee:{c['cle']}:{le}", {"genre": "lecture_manquee", "niveau": C.DIT, "document": c["cle"], "dit": f"pas pu être ouvert : {panne}", "usd": 0.0})
            continue
        try:
            anciennes = await avant(c["depot"])
        except Exception as exc:  # noqa: BLE001 — sans le rapport d'avant, de vieilles phrases passeraient pour neuves : on relira demain
            await inscrire(f"lecture_manquee:{c['cle']}:{le}", {"genre": "lecture_manquee", "niveau": C.DIT, "document": c["cle"], "dit": f"pas lu : {exc}"[:300], "usd": 0.0})
            continue
        try:
            apports, compte = await lire_un_document(appel, dec, parties, raison_sociale=raison_sociale, avant=anciennes)
        except LectureImpossible as exc:
            usd += exc.usd
            await inscrire(f"lecture_manquee:{c['cle']}:{le}", {"genre": "lecture_manquee", "niveau": C.DIT, "document": c["cle"], "dit": f"lecture sans résultat : {exc}", "usd": exc.usd})
            continue
        usd += compte["usd"]
        for k, a in enumerate(apports, 1):
            await inscrire(f"lu_dans:{c['cle']}:{k}", {"genre": "lu_dans", "niveau": C.DIT if a["verdict"] in RASSURE else C.A_LIRE, "document": c["cle"], "adresse": c["adresse"], "depose_le": c["depose_le"], "sur": a["genre"],
                                                        **({"point": a["rang"]} if a["genre"] == SIGNE else {}), **{z: a[z] for z in ("verdict", "voix", "avis", "phrase", "autres", "en_clair", "nom")},
                                                        "dit": f"{_DIT[a['verdict']]} — {a['en_clair'] or a['nom']}"})
        # En dernier : tant qu'elle n'est pas inscrite, le document n'est pas tenu pour lu.
        await inscrire(f"lecture:{c['cle']}", {"genre": "lecture", "niveau": C.DIT, "document": c["cle"], "adresse": c["adresse"], "apports": len(apports), **compte,
                                               "dit": f"lu en entier : {len(apports)} point(s) sur vos signes ou vos débats" if apports else "lu en entier : rien sur vos signes ni sur vos débats"})
    return neufs
