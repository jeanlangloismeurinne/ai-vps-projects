"""M4 C3 — contrôle des comptes de M4 par l'ancien système. LECTURE SEULE : rien n'est écrit en base.

Pour chaque émetteur : la version des comptes qui fait foi (classée en base par M4), et le MÊME
document de données structurées que M4 a lu (son empreinte est dans les comptes, son contenu dans le
recueil). Ce document est passé à l'ancienne reconstitution (`socle_comptes.reconstituer`, ancien
gabarit, ancien fichier de reclassements par société), puis chaque case est comparée.

Classement de chaque couple (ligne, période) :
  · identique         — même valeur (à 0,5 près, en unité déposée) ;
  · écart expliqué    — valeur différente pour une raison connue, nommée (voir EXPLICATIONS) ;
  · écart             — valeur différente sans explication : c'est ce que C3 interdit ;
  · M4 seul / ancien seul — la case n'existe que d'un côté (ligne ou période propre à un gabarit) :
                        listé, jamais compté comme écart, car ce n'est pas une même case.

    bash tools/controle_comptes_ancien.sh [EMETTEUR …] [--detail]

Le verdict est en dernière ligne, sous une forme fixe (« C3 : … ») ; un écart inexpliqué, un émetteur
sans comptes classés ou sans document lisible fait sortir en code 1.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncpg  # noqa: E402

from app.knowledge import socle_comptes as SC  # noqa: E402
from app.modules.comptes import contrat as M4  # noqa: E402
from app.modules.etude import contrat as ET  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402

TOLERANCE = 0.5
IDENTIQUE, EXPLIQUE, ECART, M4_SEUL, ANCIEN_SEUL = "identique", "écart expliqué", "écart", "M4 seul", "ancien seul"


def _faits(contenu: bytes) -> tuple[dict[str, list[dict[str, Any]]], Any]:
    """La même mise à plat que l'ancien système (`tools/montrer_socle.py`), et le CIK du document."""
    brut = json.loads(contenu)
    faits = {c: [{**p, "unit": u} for u, s in (b.get("units") or {}).items() for p in s]
             for c, b in ((brut.get("facts") or {}).get("us-gaap") or {}).items()}
    return faits, brut.get("cik")


def _cases_m4(comptes: Any) -> dict[tuple[str, str], dict[str, Any]]:
    return {(c["ligne"], c["periode"]): c for c in comptes["cases"]}


def _titres(comptes: dict[str, Any], socle: SC.SocleComptes) -> dict[str, dict[str, Any]]:
    """Par période de bilan : ce que chaque côté sépare en titres de participation, ligne par ligne
    (M4 : les lignes de sa règle générale ; l'ancien : celles de son reclassement propre à l'émetteur),
    et ce que M4 dit de ce bilan (non lu faute de rapport, montants non rapprochés, séparés par le rapport)."""
    m4 = _cases_m4(comptes)
    non_lus = {d for m in comptes.get("manques") or [] if m.get("objet") == "titres_non_lus"
               for d in m.get("periodes") or []}
    lignes = {r.ligne for r in socle.reclassements} | {
        x["vers"] for x in comptes.get("participations") or [] if x.get("vers")}
    out: dict[str, dict[str, Any]] = {}
    for p in comptes["periodes"]:
        if p.get("cadrage") != "instant":
            continue
        rels = [x for x in comptes.get("participations") or [] if x.get("instant") == p["fin"]]
        ecarts = {}
        for l in lignes:
            a = (m4.get((l, p["id"])) or {}).get("valeur") or 0.0
            b = socle.valeur(l, p["id"]) or 0.0
            if abs(a - b) > TOLERANCE:
                ecarts[l] = a - b
        if ecarts:
            out[p["id"]] = {"ecarts": ecarts, "non_lu": p["fin"] in non_lus,
                            "separes_par_rapport": {x["vers"] for x in rels if x.get("decision") == "separe"},
                            "non_rapproches": sum(x["montant"] for x in rels if x.get("decision") != "separe")}
    return out


def _explication(cle: tuple[str, str], va: float, vb: float, titres: dict[str, dict[str, Any]]) -> str:
    """Une raison CONNUE à un écart, ou "" (écart inexpliqué). Chaque raison est vérifiée PAR LES MONTANTS :
    sur une ligne de titres, l'écart est celui de la ligne et M4 dit pourquoi ; sur toute autre ligne
    (le solde « autres … », le capital employé), l'écart est exactement l'écart d'une ligne de titres du
    même bilan, ou leur somme — sa contrepartie."""
    t = titres.get(cle[1])
    if not t:
        return ""
    ligne, ecart = cle[0], va - vb
    if ligne in t["ecarts"]:
        if t["non_lu"] and va == 0:
            return ("titres non séparés par M4 faute de rapport détaillé (manque nommé, côté prudent) ; "
                    "l'ancien code les séparait par un reclassement propre à l'émetteur")
        if ligne in t["separes_par_rapport"]:
            return "titres séparés par la règle générale, lus dans le rapport détaillé (C9 bis)"
        if va == 0 and abs(ecart) <= t["non_rapproches"] + TOLERANCE:
            return "titres non rapprochés dans le rapport, nommés à vérifier ; rien n'est séparé (côté prudent)"
        return ""
    candidats = list(t["ecarts"].values()) + [sum(t["ecarts"].values())]
    if any(abs(abs(ecart) - abs(m)) <= TOLERANCE for m in candidats):
        return f"contrepartie des titres de participation du même bilan (écart {ecart:,.0f})"
    return ""


def comparer(comptes: dict[str, Any], socle: SC.SocleComptes) -> list[tuple[str, tuple[str, str], str]]:
    m4 = _cases_m4(comptes)
    titres = _titres(comptes, socle)
    out: list[tuple[str, tuple[str, str], str]] = []
    for cle in sorted(set(m4) | set(socle.cellules)):
        a, b = m4.get(cle), socle.cellules.get(cle)
        if a is None:
            out.append((ANCIEN_SEUL, cle, f"ancien {b.valeur}"))
            continue
        if b is None:
            out.append((M4_SEUL, cle, f"M4 {a.get('valeur')}"))
            continue
        # une case « comptée zéro » vaut zéro (son absence de dépôt est son état, pas sa valeur)
        va = 0.0 if a.get("etat") == "compte_zero" and a.get("valeur") is None else a.get("valeur")
        vb = 0.0 if b.etat == "compte_zero" and b.valeur is None else b.valeur
        if va is None and vb is None or (va is not None and vb is not None and abs(va - vb) <= TOLERANCE):
            out.append((IDENTIQUE, cle, ""))
            continue
        raison = _explication(cle, va, vb, titres) if va is not None and vb is not None else ""
        detail = f"M4 {va} ({a.get('etat')}) / ancien {vb} ({b.etat})"
        out.append((EXPLIQUE if raison else ECART, cle, f"{detail} — {raison}" if raison else detail))
    return out


async def controler(conn: Any, emetteurs: list[str]) -> dict[str, Any]:
    depot = M4.depot_base(conn)
    if not emetteurs:   # par défaut : les sociétés à l'étude, lues par le contrat du module `etude`
        emetteurs = sorted(e.etude.dossier for e in await ET.lire_etudes(ET.monde_en_base(conn)))
    resultats: dict[str, Any] = {}
    for em in emetteurs:
        vue = await M4.vue_ecran(depot, em)
        etab = vue.get("etablissement")
        if not etab:
            resultats[em] = "aucune version des comptes classée"
            continue
        comptes = etab["comptes"]
        try:
            contenu = await R.lire_contenu(R.depot_base(conn), comptes["document"])
            faits, cik = _faits(contenu)
        except Exception as exc:  # noqa: BLE001 — pré-requis manquant : dit, compté en échec
            resultats[em] = f"document {comptes['document'][:12]} illisible ({exc})"
            continue
        gabarit = SC.charger_gabarit()
        socle = SC.reconstituer(faits, gabarit, reclassements=SC.charger_reclassements(cik, gabarit))
        resultats[em] = {"cik": cik, "gabarit_m4": comptes.get("version_gabarit"),
                         "gabarit_ancien": socle.version_gabarit, "lignes": comparer(comptes, socle)}
    return resultats


def imprimer(resultats: dict[str, Any], detail: bool) -> int:
    total: Counter = Counter()
    en_echec = 0
    for em, r in resultats.items():
        if isinstance(r, str):
            print(f"{em} : ÉCHEC — {r}")
            en_echec += 1
            continue
        n = Counter(s for s, _, _ in r["lignes"])
        total.update(n)
        print(f"{em} (CIK {r['cik']}, gabarit M4 {r['gabarit_m4']} / ancien {r['gabarit_ancien']}) : "
              + ", ".join(f"{n[s]} {s}" for s in (IDENTIQUE, EXPLIQUE, ECART, M4_SEUL, ANCIEN_SEUL)))
        for s, (ligne, per), txt in r["lignes"]:
            if s in (ECART, EXPLIQUE) or (detail and s != IDENTIQUE):
                print(f"  {s:<15} {ligne:<40} {per:<14} {txt}")
    print(f"C3 : {len(resultats)} émetteurs — {total[IDENTIQUE]} cases identiques, {total[EXPLIQUE]} écarts "
          f"expliqués, {total[ECART]} écarts inexpliqués, {total[M4_SEUL]} M4 seul, {total[ANCIEN_SEUL]} "
          f"ancien seul, {en_echec} en échec")
    return 1 if total[ECART] or en_echec or not resultats else 0


async def main(argv: list[str]) -> int:
    url = os.environ.get("DATABASE_URL", "").replace("+asyncpg", "")
    if "@" not in url:
        print("DATABASE_URL absente", file=sys.stderr)
        return 2
    conn = await asyncpg.connect(url)
    try:
        async with conn.transaction(readonly=True):
            resultats = await controler(conn, [a for a in argv if not a.startswith("--")])
    finally:
        await conn.close()
    return imprimer(resultats, "--detail" in argv)


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
