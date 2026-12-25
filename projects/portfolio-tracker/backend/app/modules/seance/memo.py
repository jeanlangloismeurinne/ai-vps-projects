"""Le mémo : une projection de la page de synthèse. Le code choisit et range ; il n'écrit aucune phrase de fond. Voir `contrat.py`."""
from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping, Sequence

from . import contrat as C

_VALEUR = ("possible", "pourquoi", "methode", "methode_dite", "taux", "bas", "central", "haut", "marge_de_securite", "rendement_au_cours", "suppose", "issues", "alertes", "manques", "version_contrat")
NON_EXAMINE = ("la gouvernance et la qualité des dirigeants", "l'emploi passé du capital (acquisitions, rachats, dividendes)")


def _groupes(xs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Les exceptions par ligne : « ACIE, exercice 2028-01 » et « ACIE » ne font qu'un sujet (constaté : une ligne en porte six sur sept)."""
    out: dict[str, list[str]] = {}
    for x in xs:
        ou = str(x["ou"]).split(", exercice ")
        out.setdefault(ou[0], []).append((f"exercice {ou[1]} : " if len(ou) > 1 else "") + str(x["quoi"]))
    return [{"ou": k, "quoi": v} for k, v in out.items()]


def _debats(page: Mapping[str, Any], valeur: Mapping[str, Any]) -> list[dict[str, Any]]:
    seuls = {(d["genre"] if d["genre"] == "marge" else "", d["nom"]): d for d in valeur.get("debats") or ()}
    out = []
    for d in (page.get("debats") or {}).get("debats") or ():
        s = seuls.get(("", d["nom"])) or seuls.get(("marge", d["nom"]))
        out.append({k: d[k] for k in ("genre", "ligne", "nom", "quoi", "unite", "valeurs", "effet", "question", "signe", "parce_que", "pour", "contre")} | {"seul": s})
    return out


def memo(page: Mapping[str, Any], *, raison_sociale: str, publies: Sequence[Mapping[str, Any]], filtres: Sequence[Mapping[str, Any]], arret: str) -> dict[str, Any]:
    v, e = page.get("valeur") or {"possible": False, "pourquoi": "pas encore de valeur"}, page.get("ensemble") or {}
    debats, scen, oublis = page.get("debats") or {}, page.get("scenarios") or {}, page.get("oublis") or {}
    effets = {s["dit"]: s["valeur"] for s in v.get("scenarios") or ()}
    m = {
        "raison_sociale": raison_sociale, "monnaie": page["monnaie"], "signe": page["signe"], "cle_page": page["cle"],
        "cours": v.get("cours") or e.get("cours"), "valeur": {k: v[k] for k in _VALEUR if k in v},
        "chiffres": {"a_accepter": page["a_accepter"], "estimations": [{k: a[k] for k in ("genre", "rang", "nom", "le", "chiffres", "au_classeur")} for a in page["accord"]]},
        "these": debats.get("these", ""), "debats": _debats(page, v),
        "pertes": {"scenarios": [{"cause": s["cause"], "signe": s["signe"], "valeur": effets.get(s["cause"]), "faits": s["faits"]} for s in scen.get("scenarios") or ()],
                   "objections": [{"dit": o["dit"], "valeur": o["valeur"]} for o in v.get("objections") or ()],
                   "constats": [{k: j[k] for k in ("question", "nature", "sens", "mecanisme")} for j in e.get("jugements") or ()], "noir": e.get("noir")},
        "annee": {k: page["annee"].get(k) for k in ("colonne", "fin", "estime", "consensus", "direction", "verdict", "hors")},
        "annees": page["ventes"]["colonnes"],
        "lignes": [{"ligne": x["ligne"], "nom": x["nom"], "annees": x["annees"], "variable": "chiffre_affaires_de_la_ligne"} for x in page["ventes"]["lignes"] if x["annees"]],
        # Une activité publiée dont les lignes ne le sont pas : c'est elle qui se compare à ce que la société publiera.
        "activites": [{"ligne": x["ligne"], "nom": x["nom"], "annees": x["annees"], "variable": "chiffre_affaires_de_la_ligne", "lignes": x["lignes"]} for x in page["ventes"].get("parents") or ()],
        "couts": [{"ligne": j["ligne"], "nom": j["nom"], "annees": j["valeurs"], "variable": j["jugement"]} for j in page["tous"] if j["genre"] == "societe" and j["ligne"][0] == "#couts"],
        "resultat": [{k: r[k] for k in ("colonne", "ventes", "resultat", "marge")} for r in page["resultat"]],
        "a_venir": [{"nom": d["nom"], "espere": d["espere"], "probabilite_de_succes": d["probabilite_de_succes"], "annee_de_lancement": d["annee_de_lancement"]} for d in page.get("developpement") or ()],
        "publies": [dict(p) for p in publies], "filtres": [dict(f) for f in filtres],
        "exceptions": _groupes(page["exceptions"]), "oublies": [{k: o[k] for k in ("dit", "publie", "nom", "mecanisme", "poids", "adresse")} for o in oublis.get("liens") or ()],
        "perimes": [f"{n} : {'fait sur des chiffres d’avant' if x.get('le') else 'pas encore cherché'}" for n, x in (("ce qui décide", debats), ("si la thèse est fausse", scen), ("les faits oubliés", oublis)) if x.get("possible") and not x.get("a_jour")],
        "arret": arret, "non_examine": list(NON_EXAMINE), "manques": [*(e.get("manques") or ()), *(v.get("manques") or ())],
    }
    return m | {"empreinte": hashlib.sha256(json.dumps([m, C.VERSION_CONTRAT], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:24]}
