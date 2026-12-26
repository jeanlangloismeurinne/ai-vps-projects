"""Le relevé Nasdaq quand le site de la liste ne répond pas : il continue sur la dernière liste connue, il le dit, il prévient une fois.

Constaté du 17 au 25/12/2026 : sept passages en échec sur un délai dépassé, chiffres figés au 16, personne de prévenu.
Hors ligne, sans base ni réseau.
"""
import asyncio
import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.nasdaq import alertes as A  # noqa: E402
from app.nasdaq import job as J  # noqa: E402
from app.nasdaq.universe import Listing  # noqa: E402

ok_n, ko = 0, []


def check(nom, vrai):
    global ok_n
    if vrai:
        ok_n += 1
    else:
        ko.append(nom)


class Conn:
    """Les passages, l'instantané et les alertes, en mémoire ; seules les requêtes du code éprouvé sont comprises."""
    def __init__(self, db): self.db = db

    async def fetchval(self, sql, *a):
        if "nasdaq_alerts" in sql:
            return 1 if self.db["ouverte"] else None
        xs = [r for r in self.db["runs"] if r["status"] == "ok" and ("warning IS NULL" not in sql or r["warning"] is None)]
        return max((r["run_date"] for r in xs), default=None)

    async def fetch(self, sql, *a):
        if "nasdaq_indicators" in sql:
            return self.db["titres"].get(a[0], [])
        vus = {}
        for i, r in enumerate(self.db["runs"]):
            vus[r["run_date"]] = (i, r)
        rang = (lambda x: x[0]) if "j ORDER BY id DESC" in sql else (lambda x: x[1]["run_date"])
        return [r for _, r in sorted(vus.values(), key=rang, reverse=True)][:a[0]]

    async def execute(self, sql, *a):
        self.db["ouverte"] = sql.lstrip().startswith("INSERT")


class Sess:
    def __init__(self, db): self.db = db
    async def __aenter__(self): return Conn(self.db)
    async def __aexit__(self, *x): return False


def r(jour, status="ok", warning=None): return {"run_date": date(2026, 12, jour), "status": status, "warning": warning}


def univers(db, source):
    J.get_db_session, J.fetch_universe = (lambda: Sess(db)), source
    return asyncio.run(J._univers(J._Log()))


async def muet(): raise TimeoutError("ReadTimeout")
async def vide(): return [Listing("NVDA", "NVDA", "NVIDIA", None, 1.0)]
async def saine(): return [Listing("NVDA", "NVDA", "NVIDIA", 3e12, 142.0)]

T = lambda *xs: [{"ticker": x, "name": x, "price": 1.0, "market_cap": 1e12} for x in xs]  # noqa: E731
db = {"runs": [r(15), r(16), r(17, "ok", "liste du 16"), r(18, "failed", "x")], "titres": {date(2026, 12, 16): T("NVDA", "BRK.B"), date(2026, 12, 17): T("VIEUX")}, "ouverte": False}
ls, note = univers(db, saine)
check("site sain : sa liste, sans avertissement", [x.symbol for x in ls] == ["NVDA"] and note is None)
ls, note = univers(db, muet)
check("site muet : la dernière liste venue du SITE, pas une liste déjà reprise", [x.symbol for x in ls] == ["NVDA", "BRK.B"])
check("symbole des cours refait depuis le symbole Nasdaq", ls[1].yf == "BRK-B")
check("capitalisation gardée : le seuil de 50 Md$ s'applique encore", all(x.market_cap == 1e12 for x in ls))
check("la date de la liste est dite", bool(note) and "16/12/2026" in note)
ls, note = univers(db, vide)
check("liste reçue sans aucune capitalisation : traitée comme une panne", len(ls) == 2 and note is not None)
try:
    univers({"runs": [r(18, "failed", "x")], "titres": {}, "ouverte": False}, muet)
    check("aucune liste connue : l'échec remonte", False)
except TimeoutError:
    check("aucune liste connue : l'échec remonte", True)


def prevenir(db, part=True):
    dits = []
    async def post(t):
        dits.append(t)
        return part
    A.get_db_session = lambda: Sess(db)
    return asyncio.run(A.surveiller_le_releve(post)), dits


db = {"runs": [r(16), r(17, "failed", "Le job du jour a échoué (ReadTimeout).")], "titres": {}, "ouverte": False}
check("un seul jour en échec : silence", prevenir(db) == ("", []))
db["runs"].append(r(17, "failed", "x"))
check("deux passages le même jour ne font pas deux jours", prevenir(db) == ("", []))
db["runs"].append(r(18, "failed", "Le job du jour a échoué (ReadTimeout)."))
dit, ms = prevenir(db, part=False)
check("message non parti : rien d'inscrit, il repartira", dit == "" and len(ms) == 1 and not db["ouverte"])
dit, ms = prevenir(db)
check("deux jours en échec : prévenu, avec la date des derniers cours", dit == "prévenu" and "16/12/2026" in ms[0] and "ReadTimeout" in ms[0] and db["ouverte"])
db["runs"].append(r(21, "failed", "x"))
check("la panne dure : un seul message", prevenir(db) == ("", []))
db["runs"].append(r(22, "ok", "La liste des sociétés date du 16/12/2026"))
check("relevé reparti sur une vieille liste : la panne n'est pas close", prevenir(db) == ("", []) and db["ouverte"])
db["runs"].append(r(23))
check("premier passage sain : panne close, sans message", prevenir(db) == ("fermé", []) and not db["ouverte"])
db2 = {"runs": [r(21, "ok", "vieille liste"), r(22, "ok", "vieille liste")], "titres": {}, "ouverte": False}
check("deux jours sur une vieille liste : prévenu aussi", prevenir(db2)[0] == "prévenu")
db3 = {"runs": [r(24, "failed", "x"), r(25, "failed", "ReadTimeout"), r(24, "ok", "liste du 16")], "titres": {}, "ouverte": False}
check("un jour férié : le message porte sur le dernier PASSAGE, pas sur l'échec daté du lendemain de la séance", "liste du 16" in prevenir(db3)[1][0])
check("aucun passage : silence", prevenir({"runs": [], "titres": {}, "ouverte": False}) == ("", []))

# Le passage entier appelle bien les deux : en échec, la surveillance tourne ; publié, l'avertissement est rangé.
appels = []
async def _surv(post=None): appels.append("surveille")
async def _fin(*a, **k): appels.append(a[1])
async def _casse(log, today): raise TimeoutError("x")
A.surveiller_le_releve, J._finish_run, _vrai, J._run = _surv, _fin, J._run, _casse
res = asyncio.run(J.run_daily())
check("passage en échec : rangé puis surveillé", res["status"] == "failed" and appels == ["failed", "surveille"])

if ko:
    print(f"{len(ko)} FAIL : " + " | ".join(ko))
    sys.exit(1)
print(f"nasdaq relevé : {ok_n} ok / 0 FAIL")
