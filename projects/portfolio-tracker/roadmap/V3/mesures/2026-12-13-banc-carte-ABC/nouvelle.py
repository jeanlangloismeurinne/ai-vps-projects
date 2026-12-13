"""Banc de la nouvelle approche de la carte (M6 lot 4) — HORS dossier : transaction annulée, rien rangé ni déclaré.

    nouvelle.py TICKER PLAFOND

Une seule forme pour toutes les sociétés :
  1. matière de synthèse d'abord : présentation en entier, section « Activité » du rapport annuel en entier (rangée
     APRÈS les documents plus récents), passages par expressions ailleurs ; les pages produits ne sont pas lues ici ;
  2. niveau 1 de l'arbre = les métiers publiés, FOURNIS PAR LE CODE (comptes de M4 : axe « activites » s'il existe,
     sinon « secteurs », sinon la société entière) ; le modèle range dessous éléments puis marchés et dit, pour chaque
     nœud, s'il faudra une prévision de ventes distincte (règle Q1 → a) — la profondeur suit la règle, pas le nombre
     de métiers ;
  3. une boucle de correction, un tour : les nœuds que le code refuserait (passage, phrase, nom) sont renvoyés au
     modèle avec leur motif ;
  4. l'arbre aplati en lignes (segment = le métier, donné par le code), puis le classement existant ;
  5. tour de saturation : les pages produits déjà collectées, avec la carte ; le modèle ne rend QUE ce qui manque.
"""
import asyncio, json, os, re, sys
sys.path.insert(0, "/app"); sys.path.insert(0, "/app/tools")
from app.db.database import close_pool, get_db_session, init_pool
from app.modules.carte import contrat as CARTE, coeur, releve
from app.modules.connaissance import contrat as K
from app.modules.emetteurs import contrat as E
from app.modules.etude import contrat as T
import mesurer_carte as M

PAGES = "liste_des_programmes_ou_produits"
ETAT = {"passages": {}, "metiers": [], "arbre": None, "corrections": 0, "refus_avant": [], "refus_apres": []}

REGLE = ("Règle de finesse (celle d'un analyste qui construit le modèle) : un nœud porte sa propre ligne quand il "
         "faudra une prévision de ventes distincte, avec ses propres données de marché — par exemple une molécule dans "
         "une indication à partir de la phase 2, un produit qui vise un marché que son métier ne nomme pas, un accord "
         "ou une acquisition signés non conclus. Une génération ou une variante d'un produit, ou un produit vendu dans le "
         "marché de son métier, n'a pas de ligne propre : il est prévu à l'intérieur de son parent (les générations se "
         "remplacent). Un métier dont toutes les ventes sont prévues par ses éléments n'a pas de ligne propre lui-même.")


def consigne(metiers):
    liste = "\n".join(f"- {m['id']} : {m['nom']}" for m in metiers)
    return (
        "Vous êtes analyste financier. On vous montre des passages des documents d'une société cotée, du plus récent "
        "au plus ancien quand ils sont datés. Dressez la carte de ses sources de revenus actuelles ou futures SOUS "
        "FORME D'ARBRE. Le premier niveau est IMPOSÉ : ce sont les métiers que la société publie dans ses comptes les "
        f"plus récents :\n{liste}\n- hors_metiers : ce qui n'entre dans aucun d'eux (acquisition ou accord signé non "
        "conclu, plateforme de recherche, activité nouvelle)\n"
        "Si un document plus ancien présente les activités autrement, rangez ce qu'il décrit sous les métiers imposés. "
        "Sous chaque métier : les éléments qu'il vend ou prépare (gammes, générations, produits, services, molécules, "
        "accords, plateformes) ; sous chaque élément : les marchés visés écrits dans les documents (indication, type "
        "de client, région ; null si aucun n'est écrit). " + REGLE + " Pour chaque métier et chaque couple élément × "
        "marché, dites si une ligne propre est nécessaire (ligne_propre true ou false) et pourquoi en une phrase. "
        "Recopiez mot pour mot : chaque nom (le nom seul), chaque marché, et la phrase qui en parle, avec l'identifiant "
        "du passage où cette phrase figure ; le nom doit être écrit dans ce passage. Statut : vendu, en_developpement, "
        "accord_non_conclu ou plateforme ; origine : interne, acquisition, licence, partenariat ou non_dit ; stade et "
        "jalons tels qu'écrits. Ne jugez ni le succès ni la taille du marché. Répondez en JSON : "
        '{"metiers": [{"id": "...", "passage": "P1", "phrase": "...", "ligne_propre": true, "motif": "...", '
        '"elements": [{"nom": "...", "statut": "...", "origine": "...", "stade": null, "dernier_jalon": null, '
        '"prochain_jalon": null, "marches": [{"marche": null, "passage": "P2", "phrase": "...", "ligne_propre": false, '
        '"motif": "..."}]}]}], "non_nommes": null}.')


def metiers_du_code(comptes):
    segs = coeur.segments_publies(comptes)
    for axe in ("activites", "secteurs"):
        ms = [{"id": s.membre, "nom": s.nom, "axe": axe} for s in segs if s.axe == axe]
        if ms:
            return ms
    return [{"id": "societe", "nom": "la société entière", "axe": ""}]


def noeuds(arbre):
    """Chaque nœud vérifiable : (chemin, nom, passage, phrase, marché)."""
    noms = {m["id"]: m["nom"] for m in ETAT["metiers"]}
    for m in (arbre or {}).get("metiers") or []:
        if m.get("id") in noms and m.get("ligne_propre"):
            yield (m["id"],), noms[m["id"]], m.get("passage"), m.get("phrase"), None
        for i, e in enumerate(m.get("elements") or []):
            for j, k in enumerate(e.get("marches") or [{}]):
                yield (m.get("id"), i, j), e.get("nom"), k.get("passage"), k.get("phrase"), k.get("marche")


def refus(arbre):
    out = []
    for chemin, nom, pid, phrase, marche in noeuds(arbre):
        texte = ETAT["passages"].get(str(pid))
        if texte is None:
            out.append((chemin, nom, f"passage inconnu {pid!r}"))
        elif not releve._dans(str(phrase or ""), texte):
            out.append((chemin, nom, f"la phrase n'est pas mot pour mot dans le passage {pid}"))
        elif not releve._dans(str(nom or ""), texte):
            out.append((chemin, nom, f"le nom « {nom} » n'est pas écrit dans le passage {pid}"))
    return out


def aplatir(arbre):
    noms = {m["id"]: m["nom"] for m in ETAT["metiers"]}
    els = []
    for m in (arbre or {}).get("metiers") or []:
        seg = [m["id"]] if m.get("id") in noms and m["id"] != "societe" else []
        if m.get("id") in noms and m.get("ligne_propre"):
            els.append({"passage": m.get("passage"), "phrase": m.get("phrase"), "nom": noms[m["id"]], "marche": None,
                        "statut": "vendu", "origine": "interne", "segments": seg})
        for e in m.get("elements") or []:
            for k in e.get("marches") or [{}]:
                els.append({"passage": k.get("passage"), "phrase": k.get("phrase"), "nom": e.get("nom"),
                            "marche": k.get("marche"), "statut": e.get("statut") or "vendu", "stade": e.get("stade"),
                            "dernier_jalon": e.get("dernier_jalon"), "prochain_jalon": e.get("prochain_jalon"),
                            "origine": e.get("origine") or "non_dit", "segments": seg})
    return {"elements": els, "non_nommes": (arbre or {}).get("non_nommes")}


def imprimer_arbre(arbre, titre):
    print(f"\n--- {titre}")
    for m in (arbre or {}).get("metiers") or []:
        print(f" [{m.get('id')}] ligne_propre={m.get('ligne_propre')} — {str(m.get('motif') or '')[:140]}")
        for e in m.get("elements") or []:
            for k in e.get("marches") or [{}]:
                print(f"    {'■' if k.get('ligne_propre') else '·'} {e.get('nom')} × {k.get('marche')} "
                      f"({e.get('statut')}) — {str(k.get('motif') or '')[:120]}")


class ModeleNouveau:
    def __init__(self, m): self.m = m
    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        if not consigne.startswith(coeur.referentiel()["lecture"]["consigne_elements"]):
            return await self.m.completer(modele=modele, consigne=consigne, message=message,
                                          temperature=temperature, max_jetons=max_jetons)
        c = globals()["consigne"](ETAT["metiers"])
        arbre, d = await self.m.completer(modele=modele, consigne=c, message=message,
                                          temperature=temperature, max_jetons=max_jetons)
        ETAT["refus_avant"] = refus(arbre)
        if ETAT["refus_avant"]:
            fautes = "\n".join(f"- {r[1]} ({'/'.join(map(str, r[0]))}) : {r[2]}" for r in ETAT["refus_avant"])
            corr = (message + "\n\nVotre carte (JSON) :\n" + json.dumps(arbre, ensure_ascii=False) +
                    "\n\nCes nœuds sont refusés par la vérification mot pour mot :\n" + fautes +
                    "\nRendez la carte entière corrigée, même forme : pour chaque nœud refusé, recopiez le nom et la "
                    "phrase exactement depuis un passage où ils figurent, ou retirez le nœud s'il n'est écrit nulle part.")
            try:
                arbre2, d2 = await self.m.completer(modele=modele, consigne=c, message=corr,
                                                    temperature=temperature, max_jetons=max_jetons)
                ETAT["corrections"] += 1
                d = type(d)(modeles_usd=d.modeles_usd + d2.modeles_usd) if hasattr(d, "modeles_usd") else d
                arbre = arbre2
            except Exception as exc:  # noqa: BLE001
                print("correction en échec :", exc)
        ETAT["refus_apres"] = refus(arbre)
        ETAT["arbre"] = arbre
        return aplatir(arbre), d


BUDGET_ACTIVITE = 25000   # caractères : l'ouverture de la section Activité (vue d'ensemble), comme un analyste


def item1(lignes):
    """Section « Activité » d'un document annuel américain (10-K « Item 1. Business », prospectus « BUSINESS ») : de
    toutes les occurrences du titre, celle qui ouvre la plus longue section (la table des matières en ouvre une
    courte), jusqu'au titre suivant (facteurs de risque, propriétés, dirigeants)."""
    debuts = [i for i, l in enumerate(lignes) if re.match(r"\s*(item\s*1\.?\s*)?business\.?\s*$", l, re.I)]
    fin_re = re.compile(r"\s*(item\s*1a\b.*|item\s*2\b.*|risk factors\.?|management\.?)\s*$", re.I)
    best = None
    for d in debuts:
        f = next((i for i in range(d + 1, len(lignes)) if fin_re.match(lignes[i])), None)
        if f and (best is None or f - d > best[1] - best[0]):
            best = (d, f)
    return best


def ouverture(lignes, s):
    """Les lignes d'au moins 6 mots de la section, dans l'ordre, jusqu'au budget : (texte, coupée ?)."""
    gardees, total = [], 0
    for l in lignes[s[0]:s[1]]:
        if len(l.split()) < 6 and gardees:
            continue
        if total + len(l) > BUDGET_ACTIVITE:
            return "\n".join(gardees), True
        gardees.append(l); total += len(l) + 1
    return "\n".join(gardees), False


async def main(d, plafond):
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        comptes = await M._comptes(monde, d)
        ETAT["metiers"] = metiers_du_code(comptes)
        print(f"Métiers fournis par le code : {[(m['id'], m['nom']) for m in ETAT['metiers']]}")
        dem = set(await M._documents_demandes(monde, d, comptes))
        lues = await K.lectures_lues(monde.connaissance, d)
        meta = {e: m for (e, _), m in lues.items()}
        pages = {e for e in dem if meta.get(e, {}).get("genre") == PAGES}
        dem -= pages
        orig = releve.montres

        async def montres(depot, **kw):
            passages, ndoc, sig = await orig(depot, **kw)
            passages = [p for p in passages if not (p.get("genre") == PAGES and "coupe" in p)]
            ann = sorted([(m.get("publie_le") or "", e, l, m) for (e, l), m in lues.items()
                          if m.get("genre") == "derniers_comptes_annuels"], reverse=True)
            if ann:
                _, e, lect, m = ann[0]
                lignes = await K.lire_lignes(depot, e, lect)
                s = item1(lignes)
                if s:
                    passages = [p for p in passages if p["empreinte"] != e] + [{
                        "id": "X", "empreinte": e, "lecteur": lect, "genre": m["genre"], "publie_le": m.get("publie_le"),
                        "adresse": m.get("adresse"), "debut": s[0] + 1, "fin": s[1],
                        "texte": ouverture(lignes, s)[0], "coupe": ouverture(lignes, s)[1]}]
                    sig = sig + [f"BANC : rapport annuel, section Activité lignes {s[0]+1}-{s[1]} "
                                 f"({sum(len(x) for x in lignes[s[0]:s[1]])} car.), ouverture montrée "
                                 f"({len(ouverture(lignes, s)[0])} car.{', coupée' if ouverture(lignes, s)[1] else ''}), en dernier"]
                else:
                    sig = sig + ["BANC : section Activité introuvable dans le rapport annuel (passages par expressions seuls)"]
            passages = [{**p, "id": f"P{i}"} for i, p in enumerate(passages, 1)]
            ETAT["passages"] = {p["id"]: p["texte"] for p in passages}
            sig = sig + [f"BANC : {len(passages)} passages, {sum(len(p['texte']) for p in passages)} car."]
            return passages, ndoc, sig

        releve.montres = montres
        lecteur = M._reel(plafond, "banc nouvelle")
        try:
            async with conn.transaction():
                carte = await CARTE.relever(monde.connaissance, emetteur=d, comptes=comptes,
                                            modele=ModeleNouveau(lecteur), le=M._le(),
                                            fiche=await E.lire_fiche(monde.emetteurs, d),
                                            documents_demandes=frozenset(dem))
                raise M._Annule
        except M._Annule:
            pass
        print(f"=== {d} nouvelle : statut {carte.statut_lecture} {carte.raison} — {len(carte.elements)} lignes — "
              f"relevé + classement {lecteur.total:.4f} $ ({lecteur.appels} appels)")
        print(f"Correction : {len(ETAT['refus_avant'])} nœud(s) refusé(s) avant, {len(ETAT['refus_apres'])} après "
              f"({ETAT['corrections']} tour)")
        for r in ETAT["refus_apres"]:
            print("   reste refusé :", r)
        imprimer_arbre(ETAT["arbre"], "arbre rendu par le modèle (■ = ligne propre selon le modèle)")
        M.imprimer_carte(CARTE.CarteRangee(rang=0, emetteur=d, cle="-", le=M._le(), empreinte="(banc nouvelle)", carte=carte))

        # Tour de saturation : les pages produits, avec la carte ; seulement ce qui manque.
        r = coeur.referentiel()
        entiers, _ = await K.documents_en_entier(monde.connaissance, emetteur=d, genres=(PAGES,), lecture=r["lecture"],
                                                 seulement=frozenset(pages) or None, lignes_longues=(PAGES,))
        if not entiers:
            print("\n=== Saturation : aucune page produits collectée")
        else:
            corps = "\n\n".join(f"[S{i}] ({p['adresse']})\n{p['texte']}" for i, p in enumerate(entiers, 1))
            msg = ("Carte actuelle (JSON) :\n" + json.dumps(ETAT["arbre"], ensure_ascii=False) +
                   "\n\nNouveaux documents (pages produits du site de la société) :\n\n" + corps)
            cs = (consigne(ETAT["metiers"]) + " CETTE FOIS : une carte existe déjà (ci-dessous) ; on vous montre de "
                  "nouveaux documents. Ne rendez QUE ce qui manque à la carte (même forme JSON, passages S1, S2…) : un "
                  "élément ou un marché absent, ou un nœud dont la ligne propre change. Rien ne manque : "
                  '{"metiers": []}.')
            try:
                ajout, _ = await lecteur.completer(modele=str(r["lecture"]["modele"]), consigne=cs, message=msg,
                                                   temperature=float(r["lecture"]["temperature"]),
                                                   max_jetons=int(r["lecture"]["max_jetons"]))
                n = sum(len(k.get("marches") or [{}]) for m in ajout.get("metiers") or [] for k in m.get("elements") or [])
                p = sum(1 for m in ajout.get("metiers") or [] for k in m.get("elements") or []
                        for x in k.get("marches") or [] if x.get("ligne_propre"))
                print(f"\n=== Saturation ({len(entiers)} pages produits, {sum(len(x['texte']) for x in entiers)} car.) : "
                      f"{n} ajout(s), dont {p} ligne(s) propre(s) nouvelle(s)")
                imprimer_arbre(ajout, "ajouts du tour de saturation")
            except Exception as exc:  # noqa: BLE001
                print("\n=== Saturation en échec :", exc)
        print(f"\nDépense totale du banc : {lecteur.total:.4f} $ ({lecteur.appels} appels)")
    await close_pool()

asyncio.run(main(sys.argv[1], float(sys.argv[2])))
