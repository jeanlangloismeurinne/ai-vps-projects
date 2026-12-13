"""Banc A/B/C de la carte (M6 lot 4) — HORS dossier : transaction annulée, rien rangé, dépense imprimée ici.
    variante.py TICKER actuel|A|A_annuel|B|C|A_annuel_C PLAFOND"""
import asyncio, os, sys, re, json
sys.path.insert(0, "/app"); sys.path.insert(0, "/app/tools")
from app.db.database import close_pool, get_db_session, init_pool
from app.modules.carte import contrat as CARTE, coeur, releve
from app.modules.connaissance import contrat as K
from app.modules.emetteurs import contrat as E
from app.modules.etude import contrat as T
import mesurer_carte as M

PAGES_METIER = ("/networking/", "/data-center/products/", "/geforce/graphics-cards/")   # pages d'accueil d'un métier
CONSIGNE_C = (
 "Vous êtes analyste financier. On vous montre des passages des documents d'une société cotée et les segments "
 "qu'elle publie. Dressez la carte de ses sources de revenus actuelles ou futures SOUS FORME D'ARBRE : "
 "d'abord les métiers (les activités, plateformes de marché, divisions ou programmes par lesquels la société "
 "présente elle-même ses ventes ou sa recherche ; pour une société sans métiers distincts, chaque produit ou "
 "molécule est un métier), puis pour chaque métier les marchés visés qu'elle écrit, puis pour chaque marché "
 "les gammes ou générations de produits qu'elle nomme. Ajoutez aussi au niveau des métiers une acquisition ou un "
 "accord signé non encore conclu, et une plateforme de recherche. Un produit n'est jamais un métier quand la "
 "société le range dans un métier qu'elle décrit. Recopiez mot pour mot les noms, le marché s'il est écrit "
 "(sinon null) et la phrase qui en parle, avec son passage. Pour chaque marché : statut (vendu, en_developpement, "
 "accord_non_conclu, plateforme), stade tel qu'écrit, dernier et prochain jalon datés tels qu'écrits, origine "
 "(interne, acquisition, licence, partenariat, non_dit), segments publiés qui le contiennent (identifiants donnés, "
 "au plus un par axe). Ne jugez ni le succès ni la taille du marché. Répondez en JSON : {\"metiers\": [{\"nom\": "
 "\"...\", \"passage\": \"P1\", \"phrase\": \"...\", \"marches\": [{\"marche\": null, \"passage\": \"P1\", "
 "\"phrase\": \"...\", \"statut\": \"...\", \"stade\": \"...\", \"dernier_jalon\": null, \"prochain_jalon\": null, "
 "\"origine\": \"...\", \"segments\": [], \"gammes\": [{\"nom\": \"...\", \"passage\": \"P2\", \"phrase\": \"...\"}]}]}], "
 "\"non_nommes\": null}.")
GAMMES = []

def item1(lignes):
    """Section « Item 1. Business » d'un rapport annuel 10-K (titres de la forme SEC), sinon None."""
    debut = next((i for i, l in enumerate(lignes) if re.match(r"\s*item\s*1\.?\s*business\s*$", l, re.I)), None)
    if debut is None:
        debut = next((i for i, l in enumerate(lignes) if re.match(r"\s*item\s*1\.?\s*$", l, re.I) and i > 60), None)
    if debut is None: return None
    fin = next((i for i in range(debut + 1, len(lignes)) if re.match(r"\s*item\s*1a\.?", lignes[i], re.I)), None)
    return (debut, fin) if fin else None

def aplatir(objet):
    els = []
    for m in (objet or {}).get("metiers") or []:
        for mk in m.get("marches") or [{}]:
            els.append({"passage": mk.get("passage") or m.get("passage"), "phrase": mk.get("phrase") or m.get("phrase"),
                        "nom": m.get("nom"), "marche": mk.get("marche"), "statut": mk.get("statut") or "vendu",
                        "stade": mk.get("stade"), "dernier_jalon": mk.get("dernier_jalon"),
                        "prochain_jalon": mk.get("prochain_jalon"), "origine": mk.get("origine") or "non_dit",
                        "segments": mk.get("segments") or []})
            for g in mk.get("gammes") or []:
                GAMMES.append(f"{m.get('nom')} › {mk.get('marche')} › {g.get('nom')}")
    return {"elements": els, "non_nommes": (objet or {}).get("non_nommes")}

class ModeleC:
    def __init__(self, m): self.m = m
    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        if consigne.startswith(releve.coeur.referentiel()["lecture"]["consigne_elements"]):
            objet, d = await self.m.completer(modele=modele, consigne=CONSIGNE_C, message=message,
                                              temperature=temperature, max_jetons=max_jetons)
            return aplatir(objet), d
        return await self.m.completer(modele=modele, consigne=consigne, message=message,
                                      temperature=temperature, max_jetons=max_jetons)

async def main(d, variante, plafond):
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        comptes = await M._comptes(monde, d)
        dem = set(await M._documents_demandes(monde, d, comptes))
        lues = await K.lectures_lues(monde.connaissance, d)
        meta = {e: m for (e, _), m in lues.items()}
        pages = {e for e in dem if meta.get(e, {}).get("genre") == "liste_des_programmes_ou_produits"}
        if variante.startswith("A"):  # A, A_annuel, A_C, A_annuel_C
            dem -= pages
        elif variante == "B":
            dem -= {e for e in pages if not any(p in meta[e].get("adresse", "") for p in PAGES_METIER)}
        orig = releve.montres
        async def montres(depot, **kw):
            passages, ndoc, sig = await orig(depot, **kw)
            if "annuel" in variante:
                ann = [(e, l, m) for (e, l), m in lues.items() if m.get("genre") == "derniers_comptes_annuels"]
                ann.sort(key=lambda x: (x[2].get("publie_le") or "", x[1]), reverse=True)
                e, lect, m = ann[0]
                lignes = await K.lire_lignes(depot, e, lect)
                s = item1(lignes)
                if s:
                    texte = "\n".join(lignes[s[0]:s[1]])
                    passages = [{"id": "X", "empreinte": e, "lecteur": lect, "genre": m["genre"],
                                 "publie_le": m.get("publie_le"), "adresse": m.get("adresse"), "debut": s[0] + 1,
                                 "fin": s[1], "texte": texte, "coupe": False}] + [p for p in passages if p["empreinte"] != e]
                    sig = sig + [f"BANC : rapport annuel, section Business lignes {s[0]+1}-{s[1]} ({len(texte)} car.) montrée en entier"]
                else:
                    sig = sig + ["BANC : section Business introuvable dans le rapport annuel"]
                passages = [{**p, "id": f"P{i}"} for i, p in enumerate(passages, 1)]
            tot = sum(len(p["texte"]) for p in passages)
            ent = sum(len(p["texte"]) for p in passages if "coupe" in p)
            sig = sig + [f"BANC {variante} : {len(passages)} passages, {tot} car. dont {ent} en documents entiers"]
            return passages, ndoc, sig
        releve.montres = montres
        lecteur = M._reel(plafond, f"banc {variante}")
        modele = ModeleC(lecteur) if variante.endswith("C") else lecteur
        try:
            async with conn.transaction():
                carte = await CARTE.relever(monde.connaissance, emetteur=d, comptes=comptes, modele=modele, le=M._le(),
                                            fiche=await E.lire_fiche(monde.emetteurs, d), documents_demandes=frozenset(dem))
                raise M._Annule
        except M._Annule:
            pass
        print(f"=== {d} variante {variante} : statut {carte.statut_lecture} {carte.raison} — {len(carte.elements)} lignes — "
              f"dépense {lecteur.total:.4f} $ ({lecteur.appels} appels)")
        for g in GAMMES: print("  gamme (C, rattachée par la forme) :", g)
        M.imprimer_carte(CARTE.CarteRangee(rang=0, emetteur=d, cle="-", le=M._le(), empreinte=f"(banc {variante})", carte=carte))
    await close_pool()
asyncio.run(main(sys.argv[1], sys.argv[2], float(sys.argv[3])))
