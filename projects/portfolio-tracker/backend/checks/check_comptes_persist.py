"""Le classement EN BASE des comptes (module M4, tables de la migration 066) contre une VRAIE base où elle
est appliquée. Tout se joue dans UNE transaction annulée à la fin : zéro résidu. Fixtures réelles et
société fictive : aucun réseau, aucun modèle, aucune dépense.

  [B0] la migration 066 est appliquée ICI (sinon : échec NOMMÉ, jamais un saut) ; aucun résidu
  [B1] les MÊMES gestes (ranger NVDA réel, RVMD réel, A → B → A, corrections) joués sur `DepotMemoire` et
       sur le dépôt base rendent la MÊME `vue_ecran` et la MÊME version relue — comparées en entier
  [B2] versions et corrections sont en ajout seul : la base refuse UPDATE et DELETE
  [B3] la base refuse ce que le contrat refuse : empreinte mal formée, date mal formée, contenu qui
       contredit ses colonnes, état inconnu ; correction signée du système, sans motif, incohérente
  [B4] même résultat que la connexion ait ou non le codec JSON du service
  [B5] le passage du déclencheur sur une base où 063 → 066 sont appliquées classe les comptes (monde en
       base, collecte simulée) : mêmes versions qu'en mémoire

Lancer : `bash checks/avec_base.sh check_comptes_persist` (VPS, une fois 066 appliquée), ou sur une base
jetable où 063 → 066 sont appliquées : `CHECK_DB_URL=postgresql://… python3 checks/check_comptes_persist.py`.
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

import check_comptes as KC  # noqa: E402 — fixtures réelles (détenteur unique)
import check_comptes_dossier as KD  # noqa: E402 — société fictive du dossier (détenteur unique)
from app.modules.comptes import contrat as C  # noqa: E402
from app.modules.etude import contrat as T  # noqa: E402

TABLES = ("comptes_etablissements", "comptes_corrections")
E_ = "FICTIVE-COMPTES-PERSIST"


def _vue(c):
    return C.VueComptes(c.emetteur, c, C.demandes_au_fil(c))


async def _refuse(conn, sql: str, *args) -> bool:
    """Vrai si la base refuse l'instruction (jouée sous un point de reprise : la transaction survit)."""
    try:
        async with conn.transaction():
            await conn.execute(sql, *args)
    except asyncpg.PostgresError:
        return True
    return False


async def _gestes(depot, reels) -> dict:
    a = KD.comptes(KC.societe_fictive(), emetteur=E_)
    bb = KD.comptes(KC.societe_fictive(annees=range(2022, 2027)), emetteur=E_)
    for c, le in ((a, "2026-12-01"), (a, "2026-12-02"), (bb, "2026-12-03"), (a, "2026-12-04")):
        await C.ranger(depot, _vue(c), le=le)
    for nom, c in reels.items():
        await C.ranger(depot, _vue(c), le="2026-12-05")
    await depot.ajouter_correction({"emetteur": E_, "famille": "bancaire", "auteur": "gerant",
                                    "motif": "activité de dépôt constatée", "le": "2026-12-06"})
    await depot.ajouter_correction({"emetteur": E_, "famille": "generaliste", "auteur": "gerant",
                                    "motif": "retour après revue du bilan", "le": "2026-12-07"})
    rendu = {}
    for e in (E_, *reels):
        rendu[e] = (await C.vue_ecran(depot, e), await C.lire_comptes_classes(depot, e),
                    await C.correction_en_vigueur(depot, e))
    return rendu


async def _comparer(conn, reels, etiquette: str) -> dict:
    mem = await _gestes(C.DepotMemoire(), reels)
    base = await _gestes(C.depot_base(conn), reels)
    for e in mem:
        b.check(mem[e][0] == base[e][0], f"[B1]{etiquette} {e} : même vue de l'écran en base et en mémoire")
        b.check(mem[e][1] == base[e][1] and base[e][1] is not None,
                f"[B1]{etiquette} {e} : même version relue (objet égal) en base et en mémoire")
        b.check(mem[e][2] == base[e][2], f"[B1]{etiquette} {e} : même correction en vigueur")
    b.check(len(base[E_][0]["versions"]) == 3 and base[E_][2]["famille"] == "generaliste",
            f"[B1]{etiquette} A → A → B → A : trois versions ; la correction la plus récente l'emporte",
            )
    return base


async def _verifier_ajout_seul(conn, etiquette: str) -> None:
    for t in TABLES:
        b.check(await _refuse(conn, f"UPDATE {t} SET emetteur = emetteur WHERE emetteur = $1", E_),
                f"[B2]{etiquette} {t} : UPDATE refusé")
        b.check(await _refuse(conn, f"DELETE FROM {t} WHERE emetteur = $1", E_),
                f"[B2]{etiquette} {t} : DELETE refusé")


async def _verifier_contraintes(conn, etiquette: str) -> None:
    bon = {"emetteur": E_, "empreinte": "a" * 64, "etabli_le": "2026-12-01",
           "comptes": {"emetteur": E_, "etat": "reconstitues"}, "demandes": []}

    async def etab(ligne, emetteur=E_, empreinte="a" * 64, le="2026-12-01"):
        return await _refuse(conn, "INSERT INTO comptes_etablissements (emetteur, empreinte, etabli_le, contenu) "
                                   "VALUES ($1, $2, $3, $4::text::jsonb)", emetteur, empreinte, le, json.dumps(ligne))
    b.check(not await etab(bon), f"[B3]{etiquette} (témoin) une version bien formée est acceptée")
    b.check(await etab({**bon, "empreinte": "xyz"}, empreinte="xyz"), f"[B3]{etiquette} empreinte mal formée : refusée")
    b.check(await etab({**bon, "etabli_le": "hier"}, le="hier"), f"[B3]{etiquette} date mal formée : refusée")
    b.check(await etab({**bon, "emetteur": "AUTRE"}), f"[B3]{etiquette} contenu qui contredit ses colonnes : refusé")
    b.check(await etab({**bon, "comptes": {"emetteur": "AUTRE", "etat": "reconstitues"}}),
            f"[B3]{etiquette} comptes d'un autre émetteur : refusés")
    b.check(await etab({**bon, "comptes": {"emetteur": E_, "etat": "inventé"}}), f"[B3]{etiquette} état inconnu : refusé")

    corr = {"emetteur": E_, "famille": "bancaire", "auteur": "gerant", "motif": "une raison suffisante", "le": "2026-12-01"}

    async def cor(ligne, emetteur=E_):
        return await _refuse(conn, "INSERT INTO comptes_corrections (emetteur, contenu) VALUES ($1, $2::text::jsonb)",
                             emetteur, json.dumps(ligne))
    b.check(not await cor(corr), f"[B3]{etiquette} (témoin) une correction bien formée est acceptée")
    b.check(await cor({**corr, "auteur": "systeme"}), f"[B3]{etiquette} correction signée du système : refusée")
    b.check(await cor({**corr, "motif": "court"}), f"[B3]{etiquette} correction sans motif suffisant : refusée")
    b.check(await cor({**corr, "famille": " "}), f"[B3]{etiquette} correction sans famille : refusée")
    b.check(await cor(corr, emetteur="AUTRE"), f"[B3]{etiquette} correction qui contredit sa colonne : refusée")


async def _verifier_passage(conn, etiquette: str) -> None:
    """[B5] le déclencheur, monde en base (063 → 066), collecte simulée : il classe les comptes."""
    async def jouer(monde_de):
        monde, _ = await KD.nouveau_monde()
        monde = monde_de(monde)
        await T.mettre_a_l_etude(monde, KD.EMETTEUR, par="gerant", motif="initiation", le="2026-12-01")
        for j in range(1, 13):
            await T.passer(monde, KD.EMETTEUR, le=f"2026-12-{j:02d}")
        return [(h["empreinte"], h["etabli_le"]) for h in await monde.comptes.etablissements(KD.EMETTEUR)]
    mem = await jouer(lambda m: replace(m, comptes=C.DepotMemoire()))
    base = await jouer(lambda m: replace(m, comptes=C.depot_base(conn)))
    b.check(mem and mem == base, f"[B5]{etiquette} le passage classe les mêmes versions en base qu'en mémoire",
            )


async def main() -> None:
    url = _db_url.replace("+asyncpg", "")
    reels = {
        # Émetteurs propres au contrôle : en production, NVDA et RVMD ont leurs propres versions classées.
        "NVDA-PERSIST": C.etablir_comptes(KC.fixture("socle_comptes/NVDA.json"), emetteur="NVDA-PERSIST",
                                          document="d", rapports=[KC._rapport_reel("NVDA", a) for a in KC.NVDA_RAPPORTS]),
        "RVMD-PERSIST": C.etablir_comptes(KC.fixture("socle_comptes/RVMD.json"), emetteur="RVMD-PERSIST", document="d"),
    }
    precedent = None
    for avec_codec in (False, True):
        conn = await asyncpg.connect(url)
        etiquette = " (codec JSON)" if avec_codec else ""
        if avec_codec:
            await conn.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")
        absentes = [t for t in TABLES if await table_absente(conn, t)]
        if not b.check(not absentes, f"[B0]{etiquette} migration 066 appliquée sur cette base"
                                     + (f" — tables absentes : {', '.join(absentes)}" if absentes else "")):
            await conn.close()
            return
        avant = [await RS.compte(conn, t) for t in TABLES]
        tr = conn.transaction()
        await tr.start()
        try:
            base = await _comparer(conn, reels, etiquette)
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


asyncio.run(main())
sys.exit(b.summary())
