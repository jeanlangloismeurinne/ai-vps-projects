"""Gratuit, lecture seule : ce que la carte montre au modèle, document par document, pour un dossier."""
import asyncio, os, sys, collections
sys.path.insert(0, "/app"); sys.path.insert(0, "/app/tools")
from app.db.database import close_pool, get_db_session, init_pool
from app.modules.carte import contrat as CARTE, coeur, releve
from app.modules.emetteurs import contrat as E
from app.modules.etude import contrat as T
import mesurer_carte as M

async def main(d):
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        comptes = await M._comptes(monde, d)
        dem = await M._documents_demandes(monde, d, comptes)
        print("segments publiés :", [ (s.axe, s.nom) for s in coeur.segments_publies(comptes)])
        r = coeur.referentiel() if hasattr(coeur, "referentiel") else CARTE.referentiel()
        passages, ndoc, sig = await releve.montres(monde.connaissance, emetteur=d, comptes=comptes,
                    fiche=await E.lire_fiche(monde.emetteurs, d), r=r, documents_demandes=dem)
        par = collections.OrderedDict()
        for p in passages:
            k = (p.get("genre", "?"), p.get("adresse", "?"), "entier" if "coupe" in p else "expr")
            a = par.setdefault(k, [0, 0]); a[0] += 1; a[1] += len(p.get("texte", "") or "")
        tot = sum(v[1] for v in par.values())
        print(f"{d} : {len(passages)} passages, {ndoc} documents, {tot} caractères")
        for (g, a, mode), (n, c) in par.items():
            print(f"  {mode:6} {c:7} car. {100*c/max(tot,1):4.0f}%  {n:3} p.  {g:32} {a[:110]}")
    await close_pool()
asyncio.run(main(sys.argv[1]))
