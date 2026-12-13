"""Gratuit : le rapport annuel en entier — taille, et où sont décrits les métiers (section « Business »)."""
import asyncio, os, sys, re
sys.path.insert(0, "/app")
from app.db.database import close_pool, get_db_session, init_pool
from app.modules.connaissance import contrat as K
from app.modules.etude import contrat as T
async def main(d, motif, termes):
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        lues = await K.lectures_lues(monde.connaissance, d)
        for (emp, lecteur), meta in lues.items():
            if motif not in str(meta.get("adresse", "")) and motif not in str(meta): continue
            lignes = await K.lire_lignes(monde.connaissance, emp, lecteur)
            txt = "\n".join(lignes)
            print(meta.get("adresse", emp), lecteur, len(lignes), "lignes", len(txt), "car.")
            for t in termes.split("|"): print(f"   {t}: {len(re.findall(re.escape(t), txt, re.I))}")
            # sections Item 1 / Item 1A
            i1 = [i for i, l in enumerate(lignes) if re.match(r"\s*item\s*1\.?\s*(business)?\s*$", l, re.I)]
            i1a = [i for i, l in enumerate(lignes) if re.match(r"\s*item\s*1a\.?", l, re.I)]
            print("   Item 1 aux lignes", i1[:4], "; Item 1A aux lignes", i1a[:4])
            if len(sys.argv) > 4:
                a, b = map(int, sys.argv[4].split(":"))
                seg = "\n".join(lignes[a:b]); print(f"   section {a}-{b} : {len(seg)} car."); print(seg[:int(sys.argv[5]) if len(sys.argv)>5 else 6000])
    await close_pool()
asyncio.run(main(*sys.argv[1:4]))
