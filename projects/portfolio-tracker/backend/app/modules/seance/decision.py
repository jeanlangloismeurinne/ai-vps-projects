"""Votre décision : ce qui la rend impossible, ce qu'elle garde en réserve, et la photo qu'elle fige. Voir `contrat.py`.

Un refus protège d'une seule chose : investir sur un brouillon, au-dessus du prix qu'on s'est fixé, ou sur une page qui a changé pendant qu'on la lisait. Tout le reste se signe, avec sa réserve écrite."""
from __future__ import annotations

from datetime import date
from typing import Any, Mapping

from . import contrat as C


def _propre(s: Mapping[str, Any], r: Mapping[str, Any]) -> dict[str, Any]:
    t = lambda k: " ".join(str(s.get(k) or "").split())  # noqa: E731
    marge = s.get("marge_exigee")
    return {"decision": t("decision"), "conviction": t("conviction"), "motif": t("motif"), "marge_exigee": float(r["marge_exigee"] if marge is None else marge), "motif_marge": t("motif_marge"),
            "revue_le": t("revue_le"), "conditions": [c for x in s.get("conditions") or () if (c := " ".join(str(x).split()))],
            "reponses": [{k: " ".join(str(x.get(k) or "").split()) for k in ("objection", "reponse", "motif")} for x in s.get("reponses") or ()], "points": list(s.get("points") or ())}


def _jours(a: str, b: str) -> int | None:
    try:
        return (date.fromisoformat(b) - date.fromisoformat(a)).days
    except ValueError:
        return None


def examiner(memo: Mapping[str, Any], saisie: Mapping[str, Any], en_vigueur: Mapping[str, Any] | None, *, le: str) -> dict[str, Any]:
    from . import suivi
    r = C.referentiel()
    s, v, refus, reserves = _propre(saisie, r), memo["valeur"], [], []
    d, achat = s["decision"], s["decision"] == C.INVESTIR
    grave = refus if achat else reserves                      # ce qui interdit d'investir reste écrit à côté de toute autre décision
    if str(saisie.get("empreinte") or "") != memo["empreinte"]:
        refus.append("le mémo a changé depuis que vous l'avez ouvert : relisez-le avant de signer")
    if d not in C.DECISIONS:
        refus.append("dites votre décision : " + ", ".join(C.DECISIONS.values()))
    if d == C.SORTIR and (en_vigueur or {}).get("decision") != C.INVESTIR:
        refus.append("on ne sort que d'une société où l'on a investi")
    if s["conviction"] not in C.CONVICTIONS:
        refus.append("dites votre conviction : " + ", ".join(C.CONVICTIONS))
    if len(s["motif"]) < int(r["motif_min"]):
        refus.append("écrivez votre motif : c'est le seul texte que personne d'autre ne peut écrire")
    n = _jours(le, s["revue_le"]) if s["revue_le"] else None
    if (d in C.SUIVIES or s["revue_le"]) and (n is None or n <= 0 or n > int(r["revue_jours_max"])):
        refus.append("fixez une date de revue à venir, dans l'année")
    if not 0 <= s["marge_exigee"] < 0.9:
        refus.append("la marge exigée est une part de notre valeur, entre 0 et 90 %")
    elif abs(s["marge_exigee"] - float(r["marge_exigee"])) > 1e-9 and len(s["motif_marge"]) < int(r["motif_min"]):
        refus.append(f"dites pourquoi une marge exigée différente de {float(r['marge_exigee']):.0%}".replace("%", " %"))
    # Les objections chiffrées : retenue, elle abaisse la valeur sur laquelle le prix maximal se calcule ; repoussée, votre motif reste.
    dites, valeur = {x["objection"]: x for x in s["reponses"]}, v.get("central") if v.get("possible") else None
    for o in memo["pertes"]["objections"]:
        x = dites.get(o["dit"])
        if x is None or x["reponse"] not in ("retenue", "repoussee") or (x["reponse"] == "repoussee" and len(x["motif"]) < int(r["motif_min"])):
            grave.append(f"sans réponse de votre part : {o['dit']}")
        elif x["reponse"] == "retenue" and valeur is not None and o["valeur"] is not None:
            valeur = min(valeur, o["valeur"])
    prix_max = None if valeur is None else max(0.0, valeur * (1 - s["marge_exigee"]))
    if memo["chiffres"]["a_accepter"]:
        grave.append(f"{memo['chiffres']['a_accepter']} chiffres n'ont pas encore votre accord")
    if valeur is None:
        grave.append(f"pas de valeur : {v.get('pourquoi') or 'non dite'}")
    cours = memo["cours"]
    age = _jours(cours["le"], le) if cours else None
    if age is None or age > int(r["cours_jours_max"]):
        grave.append("aucun cours connu : relevez-le" if age is None else f"le dernier cours a {age} jours : relevez-le")
    elif achat and prix_max is not None and cours["valeur"] > prix_max:
        refus.append(f"le cours ({cours['valeur']:.2f}) dépasse le prix maximal que vous vous fixez ({prix_max:.2f}) : c'est « attendre »")
    if memo["oublies"]:
        reserves.append(f"{len(memo['oublies'])} faits que nos prévisions n'ont jamais eus sous les yeux")
    if memo["annee"]["hors"]:
        reserves.append(f"l'année en cours : {memo['annee']['verdict']}")
    reserves += [f"à relire : {a}" for a in v.get("alertes") or ()] + [f"fait sur des chiffres d'avant : {p}" for p in memo["perimes"]] + ([f"dossier arrêté : {memo['arret']}"] if memo["arret"] else [])
    points = []
    if d in C.SUIVIES or d not in C.DECISIONS:
        points, fautes = suivi.verifier(s["points"], memo, revue_le=s["revue_le"], le=le)
        refus += fautes
        reserves += [f"déjà vrai aujourd'hui, ce signe ne préviendra de rien : {p['phrase']}" for p in points if p["deja_vrai"]]
        if not points and not fautes:
            reserves.append("aucun signe à guetter")
    return {"refus": refus, "reserves": reserves, "valeur_retenue": valeur, "prix_max": prix_max, "saisie": s | {"points": points}}


async def decider(depot: C.Depot, emetteur: str, memo: Mapping[str, Any], saisie: Mapping[str, Any], *, auteur: str, le: str) -> int:
    ds = await depot.decisions(emetteur)
    en_vigueur = ds[-1] if ds else None
    x = examiner(memo, saisie, en_vigueur, le=le)
    if x["refus"]:
        raise C.DecisionRefusee(" ; ".join(x["refus"]))
    s = x["saisie"]
    return await depot.decider(emetteur, en_vigueur["rang"] if en_vigueur else 0,
                               {**s, "reserves": x["reserves"], "valeur_retenue": x["valeur_retenue"], "prix_max": x["prix_max"], "auteur": auteur, "le": le, "empreinte": memo["empreinte"],
                                "photo": memo, "version_contrat": C.VERSION_CONTRAT})
