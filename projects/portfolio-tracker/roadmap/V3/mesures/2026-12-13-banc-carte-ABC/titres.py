import asyncio, os, sys, re
sys.path.insert(0, "/app")
from app.db.database import close_pool, get_db_session, init_pool
from app.modules.connaissance import contrat as K
from app.modules.etude import contrat as T
async def main(d):
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        for (e, l), m in (await K.lectures_lues(monde.connaissance, d)).items():
            if m.get("genre") != "derniers_comptes_annuels": continue
            lignes = await K.lire_lignes(monde.connaissance, e, l)
            print(m.get("adresse"), l, len(lignes))
            for i, x in enumerate(lignes):
                if re.match(sys.argv[2], x.strip(), re.I) and len(x) < 120: print("  ", i, repr(x[:100]))
    await close_pool()
asyncio.run(main(sys.argv[1]))
