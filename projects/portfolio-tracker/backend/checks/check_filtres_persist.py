"""Le rangement EN BASE des filtres (module M5, tables de la migration 067) contre une VRAIE base où elle est
appliquée. Tout se joue dans UNE transaction annulée à la fin : zéro résidu. Fixtures réelles et société
fictive : aucun réseau, aucun modèle réel, aucune dépense.

  [B0] la migration 067 est appliquée ICI (sinon : échec NOMMÉ, jamais un saut) ; aucun résidu
  [B1] les MÊMES gestes (versions A → A → B → A, filtres réels NVDA, RVMD, SpaceX, une lecture citée et sa
       déclaration, deux gestes) joués sur `DepotMemoire` et sur le dépôt base rendent la MÊME vue de
       l'écran, la MÊME version relue, les MÊMES lectures, le MÊME geste en vigueur
  [B2] les quatre registres sont en ajout seul : la base refuse UPDATE et DELETE, et le trigger qui le garantit
       aussi contre le propriétaire des tables est posé
  [B3] la base refuse ce que le contrat refuse : empreinte, date, contenu qui contredit ses colonnes, pas
       cinq filtres ; clé de lecture mal formée, dépense négative ; une lecture déclarée deux fois, ou pour
       un autre émetteur ; geste inconnu, signé du système, sans motif, sans version
  [B4] même résultat que la connexion ait ou non le codec JSON du service
  [B5] le passage du déclencheur avec les filtres rangés en base (collecte et modèle simulés) : mêmes
       versions, même lecture, même dépense déclarée qu'en mémoire

Lancer : `bash checks/avec_base.sh check_filtres_persist` (VPS, une fois 067 appliquée), ou sur une base
jetable où 063 → 067 sont appliquées : `CHECK_DB_URL=postgresql://… python3 checks/check_filtres_persist.py`.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _harness import Bilan, table_absente  # noqa: E402
import _residu as RS  # noqa: E402 — le résidu compté sur l'univers du test (la production écrit pendant)

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

b = Bilan()
_db_url = os.environ.get("CHECK_DB_URL", "")
if not _db_url or "@" not in _db_url:
    b.check(False, "§persistance non exécutée — CHECK_DB_URL absente ou factice ; l'état persisté "
                   "n'a PAS été mesuré")
    sys.exit(b.summary())

import asyncpg  # noqa: E402

import check_filtres_dossier as FDK  # noqa: E402 — la société fictive du dossier des filtres (détenteur unique)
from _filtres_fictive import fictive  # noqa: E402
from app.modules.chef_de_dossier import contrat as CD  # noqa: E402
from app.modules.filtres import contrat as F  # noqa: E402
from app.modules.filtres import rangement as RG  # noqa: E402
from app.modules.filtres import serialisation as S  # noqa: E402
from app.modules.etude import contrat as T  # noqa: E402

TABLES = ("filtres_lectures", "filtres_declarations", "filtres_versions", "filtres_gestes")
E_ = "FICTIVE-FILTRES-PERSIST"
JOUR = "2026-12-11"


async def _refuse(conn, sql: str, *args) -> bool:
    """Vrai si la base refuse l'instruction (jouée sous un point de reprise : la transaction survit)."""
    try:
        async with conn.transaction():
            await conn.execute(sql, *args)
    except asyncpg.PostgresError:
        return True
    return False


def _lectures(emetteur: str) -> F.Lectures:
    piece = F.Piece(genre="citation", libelle=FDK.PHRASE_CLAUSES,
                    origines=({"identifiant": "p-1", "document": "d" * 64, "lignes": [2, 2], "genre": "annonces_importantes"},))
    constat = F.Constat(sujet="clauses", nature="aucun_engagement_financier", libelle=FDK.PHRASE_CLAUSES,
                        niveau=F.RIEN_A_SIGNALER, piece=piece)
    sujets = (F.LectureSujet("prevision", "autonomie", F.SANS_PASSAGE, documents=2, raison="aucun passage"),
              F.LectureSujet("clauses", "clauses", F.LUE, constats=(constat,), refuses=("P9 : passage inconnu",),
                             passages=1, documents=2),
              F.LectureSujet("qui_decide", "qui_decide", F.EN_ECHEC, passages=1, documents=2, raison="échec simulé"))
    return F.Lectures(emetteur=emetteur, sujets=sujets, depense=CD.Depense(modeles_usd=0.012), modele="m-simule",
                      le=JOUR, version_referentiel=F.referentiel()["version"])


async def _gestes(depot) -> dict:
    lu = _lectures(E_)
    rl = await RG.ranger_lecture(depot, lu, cle="c" * 64)
    await depot.declarer(E_, [rl.rang])
    a, bb = replace(fictive(), emetteur=E_), replace(fictive(tresorerie=50, placements=50), emetteur=E_)
    for c, le in ((a, "2026-12-01"), (a, "2026-12-02"), (bb, "2026-12-03"), (a, "2026-12-04")):
        await RG.ranger_version(depot, F.etablir_filtres(c, lectures=lu), le=le)
    await F.enregistrer_geste(depot, E_, geste=F.GESTE_ARRETER, auteur="gerant", motif="autonomie trop courte", le=JOUR)
    await F.enregistrer_geste(depot, E_, geste=F.GESTE_CONTINUER, auteur="gerant", motif="la levée est faite", le=JOUR)
    for nom in ("NVDA", "RVMD", "SpaceX"):
        c = replace(FDK.reel(nom), emetteur=f"{nom}-PERSIST")
        await RG.ranger_version(depot, F.etablir_filtres(c), le=JOUR)
    rendu = {}
    for e in (E_, "NVDA-PERSIST", "RVMD-PERSIST", "SpaceX-PERSIST"):
        rendu[e] = (await F.vue_ecran(depot, e), await F.lire_filtres_classes(depot, e),
                    [(l.cle, l.le, l.lectures) for l in await RG.lectures_rangees(depot, e)],
                    len(await depot.declarees(e)), await F.geste_en_vigueur(depot, e))
    return rendu


async def _comparer(conn, etiquette: str) -> dict:
    mem = await _gestes(F.DepotMemoire())
    base = await _gestes(F.depot_base(conn))
    for e in mem:
        b.check(mem[e][0] == base[e][0], f"[B1]{etiquette} {e} : même vue de l'écran en base et en mémoire")
        b.check(mem[e][1] == base[e][1] and base[e][1] is not None,
                f"[B1]{etiquette} {e} : même version relue (objet égal) en base et en mémoire")
        b.check(mem[e][2:] == base[e][2:], f"[B1]{etiquette} {e} : mêmes lectures, déclarations et geste en vigueur")
    v = base[E_]
    b.check(len(v[0]["versions"]) == 3 and v[4] is not None and v[4].geste == F.GESTE_CONTINUER
            and len(v[2]) == 1 and v[2][0][2] == _lectures(E_) and v[3] == 1,
            f"[B1]{etiquette} A → A → B → A : trois versions ; la lecture relue à l'identique, déclarée une fois ; "
            "le geste le plus récent en vigueur")
    return base


async def _verifier_ajout_seul(conn, etiquette: str) -> None:
    for t in TABLES:
        # Le contrôle se connecte avec le rôle applicatif : sans privilège UPDATE/DELETE, la base refuse
        # avant même le trigger. Le trigger (ce qui protège aussi contre le propriétaire) se vérifie posé.
        n = await conn.fetchval("SELECT count(*) FROM pg_trigger WHERE tgrelid = $1::regclass AND tgname = $2",
                                f"public.{t}", f"{t}_immuable")
        b.check(n == 1, f"[B2]{etiquette} {t} : le trigger d'ajout seul est posé")
        b.check(await _refuse(conn, f"UPDATE {t} SET emetteur = emetteur WHERE emetteur = $1", E_),
                f"[B2]{etiquette} {t} : UPDATE refusé")
        b.check(await _refuse(conn, f"DELETE FROM {t} WHERE emetteur = $1", E_),
                f"[B2]{etiquette} {t} : DELETE refusé")


async def _verifier_contraintes(conn, etiquette: str) -> None:
    filtres = S.vers_dict(F.etablir_filtres(replace(fictive(), emetteur=E_)))
    bon = {"emetteur": E_, "empreinte": "a" * 64, "etabli_le": JOUR, "filtres": filtres}

    async def ver(ligne, emetteur=E_, empreinte="a" * 64, le=JOUR):
        return await _refuse(conn, "INSERT INTO filtres_versions (emetteur, empreinte, etabli_le, contenu) "
                                   "VALUES ($1, $2, $3, $4::text::jsonb)", emetteur, empreinte, le, json.dumps(ligne))
    b.check(not await ver(bon), f"[B3]{etiquette} (témoin) une version bien formée est acceptée")
    b.check(await ver({**bon, "empreinte": "xyz"}, empreinte="xyz"), f"[B3]{etiquette} version : empreinte mal formée refusée")
    b.check(await ver({**bon, "etabli_le": "hier"}, le="hier"), f"[B3]{etiquette} version : date mal formée refusée")
    b.check(await ver({**bon, "emetteur": "AUTRE"}), f"[B3]{etiquette} version : contenu qui contredit ses colonnes refusé")
    b.check(await ver({**bon, "filtres": {**filtres, "emetteur": "AUTRE"}}),
            f"[B3]{etiquette} version : filtres d'un autre émetteur refusés")
    b.check(await ver({**bon, "filtres": {**filtres, "filtres": filtres["filtres"][:4]}}),
            f"[B3]{etiquette} version : pas cinq filtres, refusée")

    lec = {"emetteur": E_, "cle": "c" * 64, "le": JOUR, "lectures": S.vers_dict(_lectures(E_))}

    async def lire(ligne, emetteur=E_, cle="c" * 64, le=JOUR):
        return await _refuse(conn, "INSERT INTO filtres_lectures (emetteur, cle, le, contenu) "
                                   "VALUES ($1, $2, $3, $4::text::jsonb)", emetteur, cle, le, json.dumps(ligne))
    b.check(not await lire(lec), f"[B3]{etiquette} (témoin) une lecture bien formée est acceptée")
    b.check(await lire({**lec, "cle": "k"}, cle="k"), f"[B3]{etiquette} lecture : clé mal formée refusée")
    b.check(await lire({**lec, "lectures": {**lec["lectures"], "emetteur": "AUTRE"}}),
            f"[B3]{etiquette} lecture : lectures d'un autre émetteur refusées")
    b.check(await lire({**lec, "lectures": {**lec["lectures"], "depense": {"modeles_usd": -1, "web_usd": 0}}}),
            f"[B3]{etiquette} lecture : dépense négative refusée")

    rang = await conn.fetchval("INSERT INTO filtres_lectures (emetteur, cle, le, contenu) "
                               "VALUES ($1, $2, $3, $4::text::jsonb) RETURNING rang", E_, "c" * 64, JOUR, json.dumps(lec))
    b.check(not await _refuse(conn, "INSERT INTO filtres_declarations (emetteur, lecture) VALUES ($1, $2)", E_, rang),
            f"[B3]{etiquette} (témoin) une lecture déclarée une fois est acceptée")
    b.check(await _refuse(conn, "INSERT INTO filtres_declarations (emetteur, lecture) VALUES ($1, $2)", E_, rang),
            f"[B3]{etiquette} une lecture déclarée deux fois : refusée (sa dépense compterait double)")
    autre = await conn.fetchval("INSERT INTO filtres_lectures (emetteur, cle, le, contenu) "
                                "VALUES ($1, $2, $3, $4::text::jsonb) RETURNING rang", E_, "c" * 64, JOUR, json.dumps(lec))
    b.check(await _refuse(conn, "INSERT INTO filtres_declarations (emetteur, lecture) VALUES ($1, $2)", "AUTRE", autre),
            f"[B3]{etiquette} une lecture déclarée pour un autre émetteur : refusée")

    g = {"emetteur": E_, "geste": "arreter", "auteur": "gerant", "motif": "une raison suffisante", "le": JOUR,
         "version": "a" * 64}

    async def ges(ligne, emetteur=E_):
        return await _refuse(conn, "INSERT INTO filtres_gestes (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                             emetteur, json.dumps(ligne))
    b.check(not await ges(g), f"[B3]{etiquette} (témoin) un geste bien formé est accepté")
    b.check(await ges({**g, "geste": "suspendre"}), f"[B3]{etiquette} geste inconnu : refusé")
    b.check(await ges({**g, "auteur": "systeme"}), f"[B3]{etiquette} geste signé du système : refusé")
    b.check(await ges({**g, "motif": "court"}), f"[B3]{etiquette} geste sans motif suffisant : refusé")
    b.check(await ges({**g, "version": ""}), f"[B3]{etiquette} geste sans version vue : refusé")
    b.check(await ges(g, emetteur="AUTRE"), f"[B3]{etiquette} geste qui contredit sa colonne : refusé")


async def _verifier_passage(conn, etiquette: str) -> None:
    """[B5] le déclencheur, filtres rangés en base, collecte et modèle simulés."""
    async def jouer(depot):
        monde, _, _ = await FDK.nouveau_monde()
        monde.filtres = depot
        await FDK.jusqu_a(monde, CD.ARRET_PARCOURS_TERMINE)
        for _ in range(2):
            await T.passer(monde, FDK.EMETTEUR, le=JOUR)
        e = await FDK.etat(monde)
        return ([h["empreinte"] for h in await depot.versions(FDK.EMETTEUR)],
                [l.lectures for l in await RG.lectures_rangees(depot, FDK.EMETTEUR)],
                len(await depot.declarees(FDK.EMETTEUR)), FDK.depense_filtres(e),
                e.arret.motif if e.arret else "", sorted(monde.lecteur_filtres.appels))
    mem = await jouer(F.DepotMemoire())
    base = await jouer(F.depot_base(conn))
    b.check(mem == base and mem[0] and len(mem[1]) == 1 and mem[2] == 1 and mem[4] == CD.ARRET_PARCOURS_TERMINE,
            f"[B5]{etiquette} le passage range en base les mêmes versions, la même lecture, la même dépense "
            "déclarée une fois qu'en mémoire", )


async def main() -> None:
    url = _db_url.replace("+asyncpg", "")
    precedent = None
    for avec_codec in (False, True):
        conn = await asyncpg.connect(url)
        etiquette = " (codec JSON)" if avec_codec else ""
        if avec_codec:
            await conn.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")
        absentes = [t for t in TABLES if await table_absente(conn, t)]
        if not b.check(not absentes, f"[B0]{etiquette} migration 067 appliquée sur cette base"
                                     + (f" — tables absentes : {', '.join(absentes)}" if absentes else "")):
            await conn.close()
            return
        avant = [await RS.compte(conn, t) for t in TABLES]
        tr = conn.transaction()
        await tr.start()
        try:
            base = await _comparer(conn, etiquette)
            await _verifier_ajout_seul(conn, etiquette)
            await _verifier_contraintes(conn, etiquette)
            await _verifier_passage(conn, etiquette)
            if precedent is not None:
                b.check(precedent == base, "[B4] même résultat avec et sans codec JSON sur la connexion")
            precedent = base
        except Exception as exc:  # noqa: BLE001 — un plantage est un échec NOMMÉ, le bilan est atteint
            b.check(False, f"section interrompue{etiquette} — {type(exc).__name__}: {exc}")
        finally:
            await tr.rollback()
            apres = [await RS.compte(conn, t) for t in TABLES]
            b.check(apres == avant, f"[B0]{etiquette} aucun résidu : la transaction est annulée")
            await conn.close()


# Le passage [B5] mène le dossier au bout pour les filtres : la relecture de la carte (M6) coupée le temps du contrôle
# (son arrêt est prouvé par `check_carte_dossier` et `check_carte_persist`).
from check_etude import relecture  # noqa: E402
with relecture(carte=False):
    asyncio.run(main())
sys.exit(b.summary())
