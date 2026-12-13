"""Gratuit : où apparaissent les métiers de NVDA dans ce que la carte montre (par document)."""
import asyncio, os, sys, re, collections
sys.path.insert(0, "/app"); sys.path.insert(0, "/app/tools")
from app.db.database import close_pool, get_db_session, init_pool
from app.modules.carte import coeur, releve
from app.modules.emetteurs import contrat as E
from app.modules.etude import contrat as T
import mesurer_carte as M
TERMES = sys.argv[2].split("|")
async def main(d):
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        comptes = await M._comptes(monde, d)
        dem = await M._documents_demandes(monde, d, comptes)
        passages, _, _ = await releve.montres(monde.connaissance, emetteur=d, comptes=comptes,
                    fiche=await E.lire_fiche(monde.emetteurs, d), r=coeur.referentiel(), documents_demandes=dem)
        par = collections.OrderedDict()
        for p in passages:
            k = ("entier" if "coupe" in p else "expr") + " " + p["genre"][:14] + " " + p["adresse"].split("/")[-1][:40]
            c = par.setdefault(k, collections.Counter())
            for t in TERMES: c[t] += len(re.findall(re.escape(t), p.get("texte",""), re.I))
        print("document".ljust(62), " ".join(t[:10].rjust(10) for t in TERMES))
        for k, c in par.items(): print(k.ljust(62), " ".join(str(c[t]).rjust(10) for t in TERMES))
        if len(sys.argv) > 3:
            for p in passages:
                if sys.argv[3] in p["adresse"]: print("\n=====", p["adresse"], "\n", p["texte"][:12000])
    await close_pool()
asyncio.run(main(sys.argv[1]))
