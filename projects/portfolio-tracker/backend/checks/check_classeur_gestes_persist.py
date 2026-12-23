"""Le journal de vos gestes sur le classeur EN BASE (module M7 lot 3, table de la migration 072) contre une VRAIE base où
elle est appliquée. Tout se joue dans UNE transaction annulée à la fin : zéro résidu (compté sur l'univers du test,
`FICTIVE-…`). Aucun réseau, aucun modèle, aucune dépense. Rougi par `negatif_classeur_gestes_persist.sh`.

  [P0] la migration 072 est appliquée ICI (sinon : échec NOMMÉ, jamais un saut) ; aucun résidu
  [P1] les MÊMES gestes (deux gestes, une annulation, un refus) joués sur `DepotMemoire` et sur le dépôt base rendent
       le MÊME journal (dans l'ordre, l'annulation visant le bon geste), les mêmes gestes en vigueur et le même écran
  [P2] le journal est en ajout seul : UPDATE et DELETE refusés, le trigger est posé
  [P3] la base refuse ce que le contrat refuse, chaque refus NOMMÉ par sa contrainte : émetteur vide, date mal formée,
       contenu qui contredit ses colonnes, genre inconnu, qualification inconnue ou ABSENTE (COALESCE), ligne qui
       n'est pas une clé, motif vide, méthode absente, variable absente, saisie non ordonnée ou non numérique,
       annulation sans motif ou d'un rang à venir, une inscription à la fois geste et annulation
  [P4] même résultat que la connexion ait ou non le codec JSON du service

Lancer : `CHECK_DB_URL=postgresql://… python3 checks/check_classeur_gestes_persist.py` (voir
`checks/negatif_classeur_gestes_persist.sh`, qui prépare une base jetable).
"""
from __future__ import annotations

import asyncio
import copy
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _harness import Bilan, table_absente  # noqa: E402
import _residu as RS  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

b = Bilan()


def ck(cond, label, detail=""):
    return b.check(bool(cond), label + (f" — {detail}" if detail and not cond else ""))


_db_url = os.environ.get("CHECK_DB_URL", "")
if not _db_url or "@" not in _db_url:
    b.check(False, "§persistance non exécutée — CHECK_DB_URL absente ou factice ; l'état persisté n'a PAS été mesuré")
    sys.exit(b.summary())

import asyncpg  # noqa: E402

from app.modules.carte import contrat as m6  # noqa: E402
from app.modules.carte import serialisation as KS  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.classeur import rangement as KR  # noqa: E402
from app.modules.comptes import serialisation as CS  # noqa: E402

TABLE = "chiffrage_gestes"
FIXTURES = BACKEND / "checks" / "fixtures" / "classeur"
JOUR = "2026-12-19"
E = "FICTIVE-GESTES-NVDA"
HYPER = ["data center", "hyperscale"]


class _Annule(Exception):
    pass


def _classeur() -> K.Classeur:
    cj = json.loads((FIXTURES / "carte_NVDA.json").read_text(encoding="utf-8"))
    kj = json.loads((FIXTURES / "comptes_NVDA.json").read_text(encoding="utf-8"))
    cj["carte"]["emetteur"] = kj["comptes"]["emetteur"] = E
    return K.etablir(KS.depuis_dict(m6.Carte, cj["carte"], tolerant=True), (), CS.depuis_dict(kj["comptes"]))


KN = _classeur()
PROJ0 = next(c.id for c in KN.colonnes if c.genre == K.PROJECTION)


async def _jouer(depot) -> dict:
    """[P1] Les gestes ; rend ce qu'on peut COMPARER entre mémoire et base (les rangs réécrits en ordre d'arrivée)."""
    rangee = await KR.ranger(K.DepotMemoire(), KN, le=JOUR, carte_rang=1, carte_empreinte="a" * 64, corrections=0)
    vue = K.VueClasseur(E, rangee=rangee, a_jour=True)
    q = K.QUALIFICATIONS
    g1 = await K.ranger_geste(depot, vue, classeur=rangee.cle, qualification=q[0], auteur="gerant", le=JOUR, geste={
        "genre": K.SAISIR, "ligne": HYPER, "variable": "chiffre_affaires_estime", "colonne": PROJ0, "bas": 0.1, "central": 0.2,
        "haut": 0.3, "motif": "part estimée sur les rapports de marché"})
    await K.ranger_geste(depot, vue, classeur=rangee.cle, qualification=q[1], auteur="gerant", le=JOUR, geste={
        "genre": K.CHANGER_METHODE, "ligne": HYPER, "methode": "accord_a_conclure", "motif": "essai de la méthode"})
    try:
        await K.ranger_geste(depot, vue, classeur=rangee.cle, qualification=q[1], auteur="gerant", le=JOUR, geste={
            "genre": K.CHANGER_METHODE, "ligne": HYPER, "methode": "accord_a_conclure", "motif": "essai de la méthode"})
        refus = ""
    except K.GesteRefuse as e:
        refus = str(e)
    await K.annuler_geste(depot, E, rang=g1.rang, motif="part de marché revue", auteur="gerant", le=JOUR)
    j = await K.journal(depot, E)
    ordre = {i.rang: n for n, i in enumerate(j, start=1)}
    lu = [(ordre[i.rang], i.geste, i.qualification, ordre.get(i.annule, 0), i.motif_annulation, i.auteur, i.le) for i in j]
    ecran = await K.vue_ecran(depot, vue)
    for x in ecran["journal"]:
        x["rang"] = ordre[x["rang"]]
        x["annule"] = ordre.get(x["annule"], 0)
        x["annule_par"] = ordre.get(x["annule_par"]) if x["annule_par"] else None
    return {"journal": lu, "en_vigueur": [ordre[i.rang] for i in K.gestes_en_vigueur(j)], "refus": refus,
            "ecran": ecran}


async def _refus(conn, contenu: dict, **col) -> str | None:
    l = {"emetteur": contenu["emetteur"], "le": contenu["le"], "auteur": contenu["auteur"], **col}
    try:
        async with conn.transaction():
            await conn.execute(f"INSERT INTO {TABLE} (emetteur, le, auteur, contenu) VALUES ($1, $2, $3, $4::text::jsonb)",
                               l["emetteur"], l["le"], l["auteur"], json.dumps(contenu))
            raise _Annule()
    except _Annule:
        return None
    except asyncpg.PostgresError as exc:
        return getattr(exc, "constraint_name", None) or type(exc).__name__


def _m(l: dict, chemin: tuple, valeur=..., *, retirer=False) -> dict:
    c = copy.deepcopy(l)
    cible = c
    for p in chemin[:-1]:
        cible = cible[p]
    if retirer:
        del cible[chemin[-1]]
    else:
        cible[chemin[-1]] = valeur
    return c


async def _contraintes(conn, etiquette: str) -> None:
    F, GA = f"{TABLE}_forme", f"{TABLE}_geste_ou_annulation"
    geste = {"emetteur": "FICTIVE-CTR", "le": JOUR, "auteur": "gerant", "qualification": "propre_au_dossier", "annule": 0,
             "motif_annulation": "", "geste": {"genre": "saisir", "ligne": HYPER, "motif": "motif suffisant",
                                               "variable": "chiffre_affaires_estime", "colonne": PROJ0, "methode": "",
                                               "bas": 0.1, "central": 0.2, "haut": 0.3}}
    methode = _m(_m(_m(geste, ("geste", "genre"), "changer_methode"), ("geste", "methode"), "accord_a_conclure"),
                 ("geste", "variable"), "")
    annulation = {**geste, "geste": None, "qualification": "", "annule": 1, "motif_annulation": "revue"}

    async def attendu(nom, l, contrainte, **col):
        r = await _refus(conn, l, **col)
        ck(r == contrainte, f"[P3]{etiquette} {nom}", f"refusée par {r!r}, attendu {contrainte!r}")

    await attendu("(témoin) une saisie bien formée est acceptée", geste, None)
    await attendu("(témoin) un changement de méthode bien formé est accepté", methode, None)
    rang = await conn.fetchval(f"SELECT coalesce(max(rang), 0) + 100 FROM {TABLE}")
    await attendu("(témoin) une annulation bien formée est acceptée", annulation, None)
    await attendu("émetteur vide refusé", _m(geste, ("emetteur",), " "), F, emetteur=" ")
    await attendu("date mal formée refusée", _m(geste, ("le",), "19/12/2026"), F, le="19/12/2026")
    await attendu("contenu qui contredit sa colonne refusé", _m(geste, ("auteur",), "autre"), F, auteur="gerant")
    await attendu("annule qui n'est pas un nombre refusé", _m(geste, ("annule",), "0"), F)
    await attendu("genre inconnu refusé", _m(geste, ("geste", "genre"), "effacer"), GA)
    await attendu("qualification inconnue refusée", _m(geste, ("qualification",), "au_jugé"), GA)
    await attendu("qualification ABSENTE refusée", _m(geste, ("qualification",), retirer=True), GA)
    await attendu("ligne qui n'est pas une clé refusée", _m(geste, ("geste", "ligne"), ["x"]), GA)
    await attendu("motif vide refusé", _m(geste, ("geste", "motif"), "  "), GA)
    await attendu("changer de méthode sans méthode refusé", _m(methode, ("geste", "methode"), ""), GA)
    await attendu("saisie sans variable refusée", _m(geste, ("geste", "variable"), ""), GA)
    await attendu("saisie non ordonnée refusée", _m(geste, ("geste", "bas"), 0.5), GA)
    await attendu("saisie non numérique refusée", _m(geste, ("geste", "central"), "0,2"), GA)
    await attendu("saisie dont le champ « haut » est ABSENT refusée", _m(geste, ("geste", "haut"), retirer=True), GA)
    await attendu("annulation sans motif refusée", _m(annulation, ("motif_annulation",), ""), GA)
    await attendu("annulation d'un rang à venir refusée", _m(annulation, ("annule",), rang), GA)
    await attendu("inscription à la fois geste et annulation refusée", _m(geste, ("annule",), 1), GA)


async def _ajout_seul(conn, etiquette: str) -> None:
    n = await conn.fetchval("SELECT count(*) FROM pg_trigger WHERE tgrelid = $1::regclass AND tgname = $2",
                            f"public.{TABLE}", f"{TABLE}_immuable")
    ck(n == 1, f"[P2]{etiquette} {TABLE} : le trigger d'ajout seul est posé")
    for verbe, sql in (("UPDATE", f"UPDATE {TABLE} SET emetteur = emetteur WHERE emetteur LIKE 'FICTIVE-%'"),
                       ("DELETE", f"DELETE FROM {TABLE} WHERE emetteur LIKE 'FICTIVE-%'")):
        try:
            async with conn.transaction():
                await conn.execute(sql)
            refuse = False
        except asyncpg.PostgresError:
            refuse = True
        ck(refuse, f"[P2]{etiquette} {TABLE} : {verbe} refusé")


async def main() -> None:
    url = _db_url.replace("+asyncpg", "")
    memoire = await _jouer(K.DepotMemoire())
    ck(memoire["refus"] and memoire["en_vigueur"] == [2] and len(memoire["journal"]) == 3,
       "[P1] mémoire : deux gestes, un refus (sans effet), une annulation", str(memoire["journal"]))
    precedent = None
    for avec_codec in (False, True):
        conn = await asyncpg.connect(url)
        etiquette = " (codec JSON)" if avec_codec else ""
        if avec_codec:
            await conn.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")
        if not ck(not await table_absente(conn, TABLE), f"[P0]{etiquette} migration 072 appliquée sur cette base — "
                                                         f"tables absentes : {TABLE}"):
            await conn.close()
            return
        avant = await RS.compte(conn, TABLE)
        tr = conn.transaction()
        await tr.start()
        try:
            base = await _jouer(K.depot_base(conn))
            ck(base == memoire, f"[P1]{etiquette} les mêmes gestes rendent le même journal en base et en mémoire",
               f"{base['journal']} ≠ {memoire['journal']}")
            await _ajout_seul(conn, etiquette)
            await _contraintes(conn, etiquette)
            if precedent is not None:
                ck(precedent == base, "[P4] même résultat avec et sans codec JSON sur la connexion")
            precedent = base
        except Exception as exc:  # noqa: BLE001 — un plantage est un échec NOMMÉ, le bilan est atteint
            import traceback
            traceback.print_exc()
            ck(False, f"section interrompue{etiquette} — {type(exc).__name__}: {exc}")
        finally:
            await tr.rollback()
            ck(await RS.compte(conn, TABLE) == avant, f"[P0]{etiquette} aucun résidu : la transaction est annulée")
            await conn.close()


asyncio.run(main())
sys.exit(b.summary())
