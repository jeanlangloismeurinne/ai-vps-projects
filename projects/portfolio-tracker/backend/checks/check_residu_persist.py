"""Le compte du résidu des contrôles en base (`checks/_residu.py`) contre une VRAIE base, dans UNE transaction
annulée : zéro résidu. Rougi par `negatif_residu_persist.sh`.

  [U1] une ligne d'une société fictive se compte (table par émetteur, table par dossier)
  [U2] une ligne d'une vraie société ne se compte pas — c'est ce que la production écrit pendant un contrôle ;
       sur les vraies données, les lignes et contenus rattachés aux documents des vraies sociétés sont hors du compte
  [U3] une table inconnue du compte : refusée, jamais comptée entière en silence ; toutes les tables que les
       contrôles en base comptent sont connues
  [U4] aucun résidu : la transaction est annulée
"""
from __future__ import annotations

import ast
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asyncpg  # noqa: E402

import _residu as RS  # noqa: E402
from _harness import Bilan  # noqa: E402


class _Bilan(Bilan):
    def check(self, condition: bool, label: str, detail: str = "") -> bool:
        return super().check(bool(condition), label + (f" — {detail}" if detail and not condition else ""))


b = _Bilan()
_db_url = os.environ.get("CHECK_DB_URL", "")
CHECKS = Path(__file__).resolve().parent


async def _corps(conn) -> None:
    tables = ("profits_validations", "etude_etudes")
    avant = {t: await RS.compte(conn, t) for t in tables}
    tr = conn.transaction()
    await tr.start()
    try:
        r = await conn.fetchval("SELECT coalesce(max(rang), 0) FROM profits_validations")
        await conn.execute("INSERT INTO profits_validations (rang, emetteur, contenu) VALUES "
                           "($1, 'FICTIVE-RESIDU', '{}'), ($2, 'VRAIE-SOCIETE-RESIDU', '{}')", r + 1, r + 2)
        await conn.execute("INSERT INTO etude_etudes (dossier, contenu) VALUES "
                           "('FICTIVE-RESIDU', '{}'), ('VRAIE-SOCIETE-RESIDU', '{}')")
        pendant = {t: await RS.compte(conn, t) for t in tables}
    finally:
        await tr.rollback()
    apres = {t: await RS.compte(conn, t) for t in tables}
    b.check(all(pendant[t] == avant[t] + 1 for t in tables),
            "[U1] une ligne d'une société fictive se compte ; [U2] celle d'une vraie société ne se compte pas",
            f"avant {avant} pendant {pendant}")
    b.check(apres == avant, "[U4] aucun résidu : la transaction est annulée", f"{avant} {apres}")
    # Les tables rattachées par leur document : sur les vraies données, les lignes et contenus des vraies
    # sociétés (NVDA, RVMD, SpaceX, rangés par la production) sont hors du compte.
    reelles = {}
    for t in ("connaissance_lignes", "recueil_contenus", "recueil_documents", "chef_etats"):
        reelles[t] = (await RS.compte(conn, t), await conn.fetchval(f"SELECT count(*) FROM {t}"))
    b.check(all(du_test < total for du_test, total in reelles.values()),
            "[U2] sur les vraies données : lignes, contenus, documents et dossiers des vraies sociétés hors du compte",
            f"{reelles}")


def _tables_comptees() -> set[str]:
    """Les tables que les contrôles en base comptent avec `_residu` (constantes TABLES* de leurs fichiers)."""
    out: set[str] = set()
    for f in CHECKS.glob("check_*_persist.py"):
        src = f.read_text(encoding="utf-8")
        if "RS.compte(" not in src:
            continue
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id.startswith("TABLES")
                                                 for t in n.targets):
                for c in ast.walk(n.value):
                    if isinstance(c, ast.Constant) and isinstance(c.value, str):
                        out.add(c.value)
    return out


async def main() -> None:
    try:
        RS.condition("table_inconnue")
        inconnue = None
    except KeyError as exc:
        inconnue = str(exc)
    b.check(inconnue is not None and "inconnue" in inconnue, "[U3] une table inconnue du compte : refusée", f"{inconnue}")
    comptees = _tables_comptees()
    non_connues = []
    for t in sorted(comptees):
        try:
            RS.condition(t)
        except KeyError:
            non_connues.append(t)
    b.check(len(comptees) >= 15 and not non_connues,
            "[U3] toutes les tables que les contrôles en base comptent sont connues du compte",
            f"{len(comptees)} {non_connues}")
    if not _db_url or "factice" in _db_url:
        b.check(False, "§persistance non exécutée — CHECK_DB_URL absente ou factice")
        return
    conn = await asyncpg.connect(_db_url.replace("+asyncpg", ""))
    try:
        await _corps(conn)
    except Exception as exc:  # noqa: BLE001 — un plantage est un échec NOMMÉ, le bilan est atteint
        b.check(False, f"[U1] section interrompue — {type(exc).__name__}: {exc}")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
    sys.exit(b.summary())
