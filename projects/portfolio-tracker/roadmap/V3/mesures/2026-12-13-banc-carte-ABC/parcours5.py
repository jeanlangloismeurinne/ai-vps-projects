"""Banc du parcours en quatre étapes de la carte (M6 lot 4) — HORS dossier : rien rangé, rien déclaré, dépense ici.

    parcours.py TICKER PLAFOND

Arbitrages de l'utilisateur (2026-12-13) :
  1. Métiers d'après les documents de synthèse, le plus récent faisant foi (anciens noms rangés sous les nouveaux),
     métiers en construction compris ; les segments des derniers comptes sont un plancher (le code les rajoute).
  2. Pages produits, question étroite : un produit relève-t-il d'un métier absent de la liste ? Un métier manquant
     est un CANDIDAT à valider par l'utilisateur, mais il est cartographié jusqu'au bout (étapes 3 et 4) pour éclairer
     sa décision.
  3. Par métier : une analyse au niveau des produits est-elle envisageable ? Inventaire détaillé (produit × marché)
     là où oui, gammes seulement ailleurs ; deux lectures, leur union, leurs écarts listés.
  4. Par élément : ligne propre seulement sur un critère vérifiable (chiffres publiés, marché distinct documenté dans
     un document financier, stade avancé) ; sinon dans son métier, plateforme ou hors modèle. Le métier reste la ligne
     par défaut (ce que ses éléments ne portent pas). Les hésitations deviennent les débats.
À chaque étape : vérification mot pour mot par le code, un tour de correction.

v2 (corrections validées le 2026-12-13) : l'étape 2 voit la définition de chaque métier ; l'étape 3a choisit un
DÉCOUPAGE (produits qui ont chacun leur demande / sous-marchés publiés par la société / en bloc) ; les sous-marchés
publiés deviennent les lignes du métier ; les critères de l'étape 4 sont vérifiés par le code ; un produit chiffré
dans un métier déjà découpé par sous-marchés devient un débat, pas une ligne ; rattachement des éléments aux métiers
par nom contenu (alias entre parenthèses).

v3 : un produit cité sous plusieurs noms (marque, nom générique, code) est fusionné par le code ; une entrée par
produit × marché ; le métier, ses sous-marchés et les autres métiers ne sont plus relevés comme éléments ; les gammes
d'un métier en bloc sont relevées ; un produit vendu dans son marché propre relève du marché distinct ; sigles
reconnus au contrôle contre les listes.

v4 (2026-12-13) : LA STRUCTURE DÉCIDE. Métier découpé par produits → le code fait une ligne de chaque produit × marché
vendu, en phase 2 ou au-delà (ou dépôt / autorisation), ou d'accord signé ; le reste du métier part en plateforme.
Métier en bloc ou par sous-marchés → aucune ligne de produit. Le modèle ne propose plus que les débats (au plus 3).
Étape 1 : un métier ne porte jamais le nom d'un seul produit ; l'inventaire ne retire que les éléments dont le nom
complet est celui d'un métier ou d'un sous-marché.

v5 (2026-12-13) : ÉTAPE DE REGROUPEMENT, pour toute société. Le modèle range les entrées vérifiées comme un analyste
met ses notes au propre : même produit sous plusieurs noms (marque, générique, code), références et générations d'une
même famille en une gamme, même marché sous plusieurs formulations en un libellé court standard. Le code vérifie que
chaque entrée est rangée une fois et une seule, que le nom retenu est écrit dans une entrée, et garde la phrase vérifiée
comme preuve. Le statut d'un groupe est le plus avancé de ses entrées. « Accord signé non conclu » est réservé aux
acquisitions, cessions et licences signées non conclues ; une collaboration clinique garde le statut de la molécule.
"""
import asyncio, json, os, re, sys
sys.path.insert(0, "/app"); sys.path.insert(0, "/app/tools")
from app.db.database import close_pool, get_db_session, init_pool
from app.modules.carte import coeur, releve
from app.modules.connaissance import contrat as K
from app.modules.emetteurs import contrat as E
from app.modules.etude import contrat as T
import mesurer_carte as M

PAGES = "liste_des_programmes_ou_produits"
BUDGET_ACTIVITE = 25000
GAMMES_MAX = 8
F = coeur.forme
LECTEUR = None
LEC = coeur.referentiel()["lecture"]
PASSAGES = {}        # id → {texte, genre}
JOURNAL = []         # (étape, refus avant, refus après)


# ── Outils ────────────────────────────────────────────────────────────────────────────────────

def dans(a, b):
    return releve._dans(str(a or ""), str(b or ""))


def verifier(items, *, nom="nom", autres=()):
    """Refus que le code ferait : passage inconnu, phrase absente du passage, nom (et champs `autres`) absents."""
    out = []
    for i, x in enumerate(items):
        p = PASSAGES.get(str(x.get("passage")))
        if p is None:
            out.append((i, x.get(nom), f"passage inconnu {x.get('passage')!r}"))
        elif not dans(x.get("phrase"), p["texte"]):
            out.append((i, x.get(nom), f"la phrase n'est pas mot pour mot dans le passage {x.get('passage')}"))
        elif not dans(x.get(nom), p["texte"]):
            out.append((i, x.get(nom), f"« {x.get(nom)} » n'est pas écrit dans le passage {x.get('passage')}"))
        else:
            for a in autres:
                if x.get(a) and not dans(x.get(a), p["texte"]):
                    out.append((i, x.get(nom), f"{a} « {x.get(a)} » n'est pas écrit dans le passage {x.get('passage')}"))
    return out


MONTANT = re.compile(r"[$€£]\s?\d|\d[\d.,]*\s?(%|percent|million|billion|milliards?|millions?|bn\b|[MB]\b)|"
                     r"\d[\d.,]*\s+(units|unités|subscribers|abonnés|customers|clients)", re.I)
PHASE = re.compile(r"phase\s*(2|3|ii|iii)\b(?!\s*(dose|recommended|candidate))|phase\s*2/3|pivotal|registrational|\bNDA\b|\bBLA\b|\bMAA\b|"
                   r"approv|autoris|marketing application", re.I)


def alias(nom):
    """Le nom et ses formes entre parenthèses : « Super Intelligence ("SI") » → {super intelligence, si}."""
    n = str(nom or "")
    out = {F(n), F(re.sub(r"\(.*?\)", "", n))}
    out |= {F(x) for x in re.findall(r"\((.*?)\)", n)}
    return {x for x in out if x}


def rattacher(nom, metiers):
    """Le métier d'un élément : nom égal à un nom, un alias ou un ancien nom ; sinon nom contenu dans l'autre."""
    f = F(nom)
    for m in metiers:
        if f in alias(m["nom"]) | {F(a) for a in m.get("anciens_noms") or []}:
            return m
    for m in metiers:
        if f and any(len(a) > 3 and (a in f or f in a) for a in alias(m["nom"])):
            return m
    return None


async def appeler(etape, consigne, message, extraire, verif):
    """Un appel, puis un tour de correction sur les refus du code. `extraire(objet)` rend la liste vérifiée."""
    objet, _ = await LECTEUR.completer(modele=str(LEC["modele"]), consigne=consigne, message=message,
                                      temperature=float(LEC["temperature"]), max_jetons=int(LEC["max_jetons"]))
    avant = verif(extraire(objet))
    apres = avant
    if avant:
        fautes = "\n".join(f"- {r[1]} : {r[2]}" for r in avant)
        msg = (message + "\n\nVotre réponse (JSON) :\n" + json.dumps(objet, ensure_ascii=False) +
               "\n\nCes entrées sont refusées par la vérification mot pour mot :\n" + fautes +
               "\nRendez la réponse entière corrigée, même forme : recopiez exactement le nom et la phrase depuis un "
               "passage où ils figurent, ou retirez l'entrée si elle n'est écrite nulle part.")
        try:
            objet, _ = await LECTEUR.completer(modele=str(LEC["modele"]), consigne=consigne, message=msg,
                                              temperature=float(LEC["temperature"]), max_jetons=int(LEC["max_jetons"]))
            apres = verif(extraire(objet))
        except Exception as exc:  # noqa: BLE001
            print(f"  [{etape}] correction en échec : {exc}")
    JOURNAL.append((etape, len(avant), len(apres)))
    rejet = {r[0] for r in apres}
    return objet, [x for i, x in enumerate(extraire(objet)) if i not in rejet], apres


def corps(ids):
    return "\n\n".join(f"[{i}] ({PASSAGES[i]['genre']}, publié le {PASSAGES[i]['publie_le'] or 'date inconnue'})\n"
                       f"{PASSAGES[i]['texte']}" for i in ids)


def item1(lignes):
    debuts = [i for i, l in enumerate(lignes) if re.match(r"\s*(item\s*1\.?\s*)?business\.?\s*$", l, re.I)]
    fin_re = re.compile(r"\s*(item\s*1a\b.*|item\s*2\b.*|risk factors\.?|management\.?)\s*$", re.I)
    best = None
    for d in debuts:
        f = next((i for i in range(d + 1, len(lignes)) if fin_re.match(lignes[i])), None)
        if f and (best is None or f - d > best[1] - best[0]):
            best = (d, f)
    return best


def ouverture(lignes, s):
    gardees, total = [], 0
    for l in lignes[s[0]:s[1]]:
        if len(l.split()) < 6 and gardees:
            continue
        if total + len(l) > BUDGET_ACTIVITE:
            break
        gardees.append(l); total += len(l) + 1
    return "\n".join(gardees)


# ── Les consignes (vocabulaire standard) ──────────────────────────────────────────────────────

C1 = ("Vous êtes analyste financier. On vous montre des passages des documents d'une société cotée (rapports, "
      "communiqués, présentation), datés, et les segments publiés dans ses derniers comptes. Dressez la liste de ses "
      "MÉTIERS : les activités par lesquelles elle présente ses ventes ou sa recherche dans ses documents LES PLUS "
      "RÉCENTS. Si un document plus ancien découpe autrement, suivez le plus récent et indiquez pour chaque métier les "
      "anciens noms qu'il reprend. Ajoutez les métiers en construction : acquisition ou accord signé non conclu, "
      "activité nouvelle annoncée. Un métier porte le nom d'une activité ou d'un domaine, jamais celui d'un seul "
      "produit ou d'une seule molécule. Un produit, une gamme ou une génération n'est pas un métier quand la société le range "
      "dans une activité ; une société qui ne présente qu'une activité a un seul métier. Recopiez mot pour mot le nom et "
      "la phrase qui le présente, avec l'identifiant du passage. Répondez en JSON : {\"metiers\": [{\"nom\": \"...\", "
      "\"passage\": \"P1\", \"phrase\": \"...\", \"statut\": \"vendu|en_construction\", \"anciens_noms\": [], "
      "\"segments\": []}]} (segments : identifiants des segments publiés qu'il recouvre).")

C2 = ("Vous êtes analyste financier. Voici la liste des métiers d'une société, chacun avec la phrase qui le définit "
      "et les anciens noms qu'il reprend, puis des pages produits de son site. Un métier couvre tout ce que sa phrase "
      "et ses anciens noms décrivent. Relevez SEULEMENT les produits qui ne relèvent d'AUCUN de ces métiers ; regroupez-les sous le métier qu'ils "
      "formeraient. Un produit qui entre dans un métier de la liste ne doit pas être relevé. Recopiez mot pour mot le "
      "nom de chaque produit et la phrase, avec l'identifiant du passage (S1, S2…). Rien ne manque : {\"candidats\": []}. "
      "Sinon : {\"candidats\": [{\"metier_propose\": \"...\", \"motif\": \"...\", \"produits\": [{\"nom\": \"...\", "
      "\"passage\": \"S1\", \"phrase\": \"...\"}]}]}.")

C3A = ("Vous êtes analyste financier et vous préparez le modèle de prévision d'une société. Pour chaque métier de la "
       "liste, choisissez comment le prévoir. Posez-vous la question : ses produits ont-ils chacun leur propre "
       "demande, ou se remplacent-ils sur la même demande ? "
       "decoupage = produits : ses produits ou molécules ont chacun leur demande (indications thérapeutiques "
       "différentes, clientèles différentes, usages différents) ; on prévoit produit par produit. "
       "decoupage = sous_marches : la société elle-même publie le métier découpé en sous-marchés (par type de client "
       "ou par région) dans ses documents les plus récents ; donnez ces sous-marchés, recopiés mot pour mot avec la "
       "phrase et le passage ; ils deviendront les lignes du métier. "
       "decoupage = bloc : ses produits sont des générations, des variantes ou des configurations qui se remplacent "
       "sur la même demande, et la société ne publie pas de sous-marchés ; on prévoit le métier en bloc. "
       "Un découpage par client ou par région n'est pas un découpage par produits. "
       "Répondez en JSON : {\"metiers\": [{\"nom\": \"...\", \"decoupage\": \"produits|sous_marches|bloc\", "
       "\"sous_marches\": [{\"nom\": \"...\", \"passage\": \"P1\", \"phrase\": \"...\"}], \"motif\": \"...\"}]}.")

C3B = ("Vous êtes analyste financier. On vous montre des passages des documents d'une société et la liste de ses "
       "métiers, chacun marqué DÉTAILLÉ ou GAMMES. Pour un métier DÉTAILLÉ : relevez chaque produit, molécule ou service, "
       "en développement compris, et chaque marché visé écrit (indication, type de client, région) : une entrée par "
       "produit × marché distinct. Un même produit cité sous plusieurs noms (marque, nom générique, code de recherche) est "
       "UN produit : mettez son nom générique dans nom et ses autres noms dans autres_noms. Deux formulations de la même "
       "indication (même maladie, même ligne de traitement) sont UN marché : recopiez la plus courte. "
       "Pour un métier GAMMES (prévu en bloc ou par sous-marchés), relevez quand même ses gammes ou familles de produits (au plus "
       f"{GAMMES_MAX}), sans les références ni les configurations. Ajoutez sous son métier tout accord ou acquisition "
       "signé non conclu et toute plateforme de recherche. Ne relevez pas comme élément un métier de la liste ni un "
       "sous-marché publié. Recopiez mot pour mot le nom (le nom seul), le marché s'il est "
       "écrit (sinon null) et la phrase, avec l'identifiant du passage. Statut : vendu, en_developpement, "
       "accord_non_conclu (seulement une acquisition, une cession ou une licence signée et pas encore conclue ; une "
       "collaboration ou un essai mené avec un partenaire garde le statut et le stade de la molécule), plateforme ; "
       "stade tel qu'écrit ; origine : interne, acquisition, licence, partenariat, "
       "non_dit. Répondez en JSON : {\"elements\": [{\"metier\": \"...\", \"nom\": \"...\", \"autres_noms\": [], \"marche\": null, "
       "\"passage\": \"P1\", \"phrase\": \"...\", \"statut\": \"...\", \"stade\": null, \"origine\": \"...\"}]}.")

C4 = ("Vous êtes analyste financier. Voici la carte des lignes du modèle de prévision d'une société, décidée selon "
      "le découpage de chaque métier, puis son inventaire et des passages de ses documents. Ne refaites pas la carte. "
      "Proposez au plus 3 DÉBATS : les questions de découpage dont la thèse d'investissement dépend (par exemple un "
      "produit chiffré dans un métier prévu en bloc, une région ou un client à suivre à part, un accord dont le revenu "
      "est incertain). Chaque débat cite mot pour mot une phrase d'un passage P avec son identifiant. Répondez en JSON : "
      "{\"debats\": [{\"question\": \"...\", \"elements\": [\"...\"], \"passage\": \"P1\", \"phrase\": \"...\"}]}.")


C5 = ("Vous êtes analyste financier et vous mettez au propre l'inventaire des produits d'une société avant de "
      "construire son modèle de prévision. Chaque entrée (E1, E2…) a déjà été vérifiée dans les documents. Regroupez : "
      "1) PRODUITS : les entrées qui désignent le même produit sous des noms différents (marque, nom générique, code de "
      "recherche, nom court ou long, avec ou sans le nom de la société) forment un produit ; dans un métier marqué "
      "GAMMES, les références, générations et configurations d'une même famille forment une gamme. Ne regroupez pas "
      "deux produits distincts. 2) MARCHÉS : pour chaque produit, les entrées qui désignent le même marché sous des "
      "formulations différentes (même maladie et même ligne de traitement ; même type de client ; même région ; même "
      "usage) forment un marché, nommé par un libellé court standard (six mots au plus) ; des marchés réellement "
      "différents restent séparés. Les entrées sans marché vont dans le marché \"ensemble\". Chaque entrée va dans un "
      "groupe et un seul. Le nom du produit est l'un des noms des entrées regroupées (de préférence le nom générique ou "
      "le nom de la gamme) ; ses autres noms vont dans autres_noms. Répondez en JSON : {\"produits\": [{\"metier\": "
      "\"...\", \"nom\": \"...\", \"autres_noms\": [], \"marches\": [{\"libelle\": \"...\", \"entrees\": [\"E1\"]}]}]}.")

RANG = {"vendu": 4, "accord_non_conclu": 3, "en_developpement": 2, "plateforme": 1}


def regrouper_controle(objet, entrees):
    """Contrôle du code : chaque entrée rangée une fois et une seule ; nom retenu écrit dans une entrée du groupe ;
    libellé court. Rend (groupes, anomalies) ; une entrée oubliée devient son propre groupe."""
    vus, groupes, anomalies = set(), [], []
    for pr in (objet or {}).get("produits") or []:
        for mk in pr.get("marches") or []:
            ids = [i for i in mk.get("entrees") or [] if i in entrees]
            doubles = [i for i in ids if i in vus]
            if doubles:
                anomalies.append(f"rangées deux fois : {doubles}")
            ids = [i for i in ids if i not in vus]
            inconnus = [i for i in mk.get("entrees") or [] if i not in entrees]
            if inconnus:
                anomalies.append(f"identifiants inconnus : {inconnus}")
            if not ids:
                continue
            vus |= set(ids)
            membres = [entrees[i] for i in ids]
            nom = pr.get("nom")
            noms_membres = {F(m.get("nom")) for m in membres} | {f for m in membres for f in alias(m.get("nom"))}
            ecrits = {f for e in entrees.values() for f in alias(e.get("nom"))} | \
                     {f for e in entrees.values() for a in e.get("autres_noms") or [] for f in alias(a)}
            if F(nom) not in noms_membres and not any(dans(nom, m.get("phrase")) for m in membres) and F(nom) not in ecrits:
                anomalies.append(f"nom « {nom} » écrit dans aucune entrée du groupe → {membres[0].get('nom')}")
                nom = membres[0].get("nom")
            lib = str(mk.get("libelle") or "").strip()
            if len(lib.split()) > 8:
                anomalies.append(f"libellé trop long « {lib[:60]} »")
            groupes.append({"metier": pr.get("metier") or membres[0].get("metier"), "nom": nom,
                            "autres_noms": pr.get("autres_noms") or [], "libelle": lib, "membres": membres})
    for i, e in entrees.items():
        if i not in vus:
            anomalies.append(f"entrée oubliée {i} ({e.get('nom')} × {e.get('marche')}) : rangez-la dans un groupe")
            groupes.append({"metier": e.get("metier"), "nom": e.get("nom"), "autres_noms": [],
                            "libelle": e.get("marche") or "ensemble", "membres": [e]})
    return groupes, anomalies


# ── Le parcours ───────────────────────────────────────────────────────────────────────────────

async def parcours(monde, d, comptes, synthese_ids, pages_ids, segs_plancher, financiers):
    msg_synth = ("Segments publiés dans les derniers comptes :\n" +
                 ("\n".join(f"- {s['id']} : {s['nom']}" for s in segs_plancher) or "(aucun)") +
                 "\n\nPassages :\n\n" + corps(synthese_ids))

    # 1. Métiers
    _, metiers, r1 = await appeler("1 métiers", C1, msg_synth, lambda o: list((o or {}).get("metiers") or []),
                                   lambda xs: verifier(xs))
    couverts = {s for m in metiers for s in (m.get("segments") or [])}
    noms = {F(m["nom"]) for m in metiers} | {F(a) for m in metiers for a in (m.get("anciens_noms") or [])}
    for s in segs_plancher:
        if s["id"] not in couverts and F(s["nom"]) not in noms:
            metiers.append({"nom": s["nom"], "statut": "vendu", "segments": [s["id"]], "origine_liste": "plancher",
                            "passage": None, "phrase": "segment des derniers comptes, ajouté par le code"})
    for m in metiers:
        m.setdefault("origine_liste", "synthese")

    # 2. Pages produits : métier manquant ?
    candidats = []
    if pages_ids:
        liste = "\n".join(f"- {m['nom']} : {m.get('phrase') or ''}"
                          + (f" (anciens noms : {', '.join(m['anciens_noms'])})" if m.get("anciens_noms") else "")
                          for m in metiers)
        _, cands, _ = await appeler(
            "2 métier manquant", C2, f"Métiers :\n{liste}\n\nPages produits :\n\n{corps(pages_ids)}",
            lambda o: [dict(p, metier=c.get("metier_propose"), motif=c.get("motif"))
                       for c in (o or {}).get("candidats") or [] for p in c.get("produits") or []],
            lambda xs: verifier(xs))
        par = {}
        for p in cands:
            par.setdefault(p["metier"], []).append(p)
        for nom, produits in par.items():
            cite = [p["nom"] for p in produits if any(dans(p["nom"], PASSAGES[i]["texte"]) for i in financiers)]
            candidats.append({"nom": nom, "produits": produits, "cite_ailleurs": cite, "motif": produits[0].get("motif")})
            metiers.append({"nom": nom, "statut": "candidat", "origine_liste": "candidat (pages produits)",
                            "segments": [], "passage": None, "phrase": ""})

    # 3a. Découpage de chaque métier
    liste = "\n".join(f"- {m['nom']}" + (" (candidat)" if m["statut"] == "candidat" else "") for m in metiers)
    o3a, _, r3a = await appeler(
        "3a découpage", C3A, f"Métiers :\n{liste}\n\n{msg_synth}",
        lambda o: [dict(sm, metier=x.get("nom")) for x in (o or {}).get("metiers") or []
                   if x.get("decoupage") == "sous_marches" for sm in x.get("sous_marches") or []],
        lambda xs: verifier(xs))
    refuses = {(r[1]) for r in r3a}
    for m in metiers:
        x = next((x for x in (o3a or {}).get("metiers") or [] if rattacher(x.get("nom"), [m])), {})
        dec = x.get("decoupage") if x.get("decoupage") in ("produits", "sous_marches", "bloc") else "bloc"
        sms = [sm for sm in x.get("sous_marches") or [] if sm.get("nom") not in refuses] if dec == "sous_marches" else []
        if dec == "sous_marches" and len(sms) < 2:     # un seul sous-marché vérifié ne découpe rien
            dec, sms = "bloc", []
        m["decoupage"], m["sous_marches"] = dec, sms
        m["detaille"] = dec == "produits"
        m["motif_niveau"] = x.get("motif") or "(non répondu : bloc)"

    # 3b. Inventaire, deux lectures, union
    liste = "\n".join(f"- {m['nom']} : {'DÉTAILLÉ' if m['detaille'] else 'GAMMES'}"
                      + (f" (prévu par sous-marchés : {', '.join(sm['nom'] for sm in m['sous_marches'])})"
                         if m["sous_marches"] else " (prévu en bloc)" if not m["detaille"] else "")
                      for m in metiers)
    msg3 = f"Métiers :\n{liste}\n\n{msg_synth}" + (f"\n\nPages produits :\n\n{corps(pages_ids)}" if pages_ids else "")
    lectures = []
    for k in (1, 2):
        _, els, _ = await appeler(f"3b inventaire {k}", C3B, msg3, lambda o: list((o or {}).get("elements") or []),
                                  lambda xs: verifier(xs, autres=("marche",)))
        lectures.append({(F(e.get("nom")), F(e.get("marche") or "")): e for e in els})
    # le code fusionne : même produit (noms, alias entre parenthèses, autres noms) × même marché (forme égale) ;
    # le métier, ses sous-marchés et les autres métiers ne sont pas des éléments
    interdits = {F(m["nom"]) for m in metiers} | {F(sm["nom"]) for m in metiers for sm in m["sous_marches"]}
    groupes = []                                   # [ensemble de formes de noms]
    def groupe(e):
        noms = alias(e.get("nom")) | {f for a in e.get("autres_noms") or [] for f in alias(a)}
        hits = [g for g in groupes if g & noms]
        g = set(noms).union(*hits) if hits else set(noms)
        for h in hits:
            groupes.remove(h)
        groupes.append(g)
        return g
    retires = 0
    brut = []
    for k, lec in enumerate(lectures):
        for e in lec.values():
            if F(e.get("nom")) in interdits:
                retires += 1; continue
            groupe(e); brut.append((k, e))
    def cle(e):
        g = next(i for i, g in enumerate(groupes) if alias(e.get("nom")) & g)
        return (g, F(e.get("marche") or ""))
    par_lecture = [{}, {}]
    for k, e in brut:
        par_lecture[k].setdefault(cle(e), e)
    union = {**par_lecture[1], **par_lecture[0]}
    ecarts = sorted((sorted(groupes[g])[0], mk) for g, mk in set(par_lecture[0]) ^ set(par_lecture[1]))
    print(f"  [3b] fusion : {sum(len(l) for l in lectures)} entrées lues → {len(union)} produit × marché "
          f"({len(groupes)} produits) ; {retires} retirées (métier ou sous-marché relevé comme élément)")

    # 3c. Regroupement (toute société) : le modèle range, le code contrôle
    entrees = {f"E{k}": e for k, e in enumerate(union.values(), 1)}
    inv_num = "\n".join(f"- {i} [{e.get('metier')}] {e.get('nom')}"
                        + (f" (autres noms : {', '.join(e['autres_noms'])})" if e.get("autres_noms") else "")
                        + f" × {e.get('marche')} ({e.get('statut')}, stade {e.get('stade')})" for i, e in entrees.items())
    # le tour de correction reçoit les anomalies du contrôle (entrée oubliée, rangée deux fois, nom non écrit)
    o5, _, _ = await appeler("3c regroupement", C5, f"Métiers :\n{liste}\n\nInventaire :\n{inv_num}",
                             lambda o: [o], lambda xs: [(0, "regroupement", a) for a in regrouper_controle(xs[0], entrees)[1]])
    groupes, anomalies = regrouper_controle(o5, entrees)
    regroupes = []
    for g in groupes:
        ms = g["membres"]
        st = max((m.get("statut") for m in ms), key=lambda x: RANG.get(x, 0))
        avance = next((PHASE.search(f"{m.get('stade') or ''} {m.get('phrase') or ''}") for m in ms
                       if m.get("statut") == "en_developpement" and PHASE.search(f"{m.get('stade') or ''} {m.get('phrase') or ''}")), None)
        regroupes.append({"metier": g["metier"], "nom": g["nom"], "autres_noms": g["autres_noms"],
                          "marche": None if F(g["libelle"]) in ("", "ensemble") else g["libelle"],
                          "statut": st, "stade": avance.group(0) if (avance and st == "en_developpement") else ms[0].get("stade"),
                          "phrase": " | ".join(str(m.get("phrase")) for m in ms), "n": len(ms)})
    print(f"  [3c] regroupement : {len(entrees)} entrées → {len({F(g['nom']) for g in groupes})} produits ou gammes, "
          f"{len(groupes)} produit × marché ; anomalies relevées par le code : {len(anomalies)}")
    for a in anomalies[:10]:
        print(f"     anomalie : {a}")

    # 3d. Stade relevé par le code dans les documents : une phrase qui nomme le produit (ou un autre nom), au moins
    # deux mots du libellé de son marché et un stade avancé ; la phrase trouvée devient la preuve
    phrases = [(i, ph) for i in synthese_ids for ph in re.split(r"(?<=[.;:])\s+", PASSAGES[i]["texte"])]
    def mots(lib):
        return {w.lower() for w in re.findall(r"[A-Za-z0-9-]+", str(lib or "")) if len(w) >= 3 or re.search(r"\d", w)}
    for e in regroupes:
        if e["statut"] in ("vendu", "accord_non_conclu") or not e.get("marche"):
            continue
        if e["statut"] == "en_developpement" and PHASE.search(f"{e.get('stade') or ''} {e.get('phrase') or ''}"):
            continue
        noms = [e["nom"], *e.get("autres_noms", [])]
        cible = mots(e["marche"])
        for i, ph in phrases:
            if any(dans(n, ph) for n in noms) and PHASE.search(ph) and len(cible & mots(ph)) >= 2:
                e.update(statut="en_developpement", stade=PHASE.search(ph).group(0), phrase=ph, preuve_code=i)
                print(f"  [3d] stade relevé par le code : {e['nom']} × {e['marche']} ({i}) : {ph[:150]}")
                break

    # 4. Lignes décidées par la structure ; le modèle ne propose que les débats
    toutes, refus4 = [], []
    for e in regroupes:
        m = rattacher(e.get("metier"), metiers)
        if m is None:
            toutes.append(dict(e, decision="sans_metier", critere="")); continue
        st, texte = e.get("statut"), f"{e.get('stade') or ''} {e.get('phrase') or ''}"
        if m["decoupage"] != "produits":
            dec, crit = "dans_son_metier", f"métier prévu {'en bloc' if m['decoupage'] == 'bloc' else 'par sous-marchés'}"
        elif st == "vendu":
            dec, crit = "ligne_propre", "vendu"
        elif st == "accord_non_conclu":
            dec, crit = "ligne_propre", "accord signé non conclu"
        elif st == "en_developpement" and PHASE.search(texte):
            dec, crit = "ligne_propre", f"en développement avancé ({PHASE.search(texte).group(0)})"
        else:
            dec, crit = "plateforme", f"{st}, stade {e.get('stade') or 'non dit'}"
        toutes.append(dict(e, decision=dec, critere=crit, motif=""))
    # un produit qui a des lignes par marché n'a pas en plus une ligne « marché non précisé »
    avec_marche = {frozenset(alias(x["nom"])) for x in toutes if x["decision"] == "ligne_propre" and x.get("marche")}
    for x in toutes:
        if x["decision"] == "ligne_propre" and not x.get("marche") and any(alias(x["nom"]) & g for g in avec_marche):
            x["decision"], x["critere"] = "fondu", "déjà porté par ses lignes par marché"
    carte = "\n".join(f"- [{x.get('metier')}] {x['nom']} × {x.get('marche')} : {x['decision']} ({x['critere']})"
                      for x in toutes)
    o4, debats, _ = await appeler(
        "4 débats", C4, f"Métiers :\n{liste}\n\nCarte :\n{carte}\n\n{msg_synth}",
        lambda o: list((o or {}).get("debats") or []), lambda xs: verifier(xs, nom="phrase"))

    # Contrôle contre les énumérations de la société (lecture des listes du référentiel)
    ol, listes, _ = await appeler("listes", str(LEC["consigne_listes"]), msg_synth,
                                  lambda o: list((o or {}).get("listes") or []), lambda xs: verifier(xs, nom="phrase"))
    connus = [a for m in metiers for a in alias(m["nom"])] + [F(sm["nom"]) for m in metiers for sm in m["sous_marches"]] + [F(a) for m in metiers for a in (m.get("anciens_noms") or [])] + \
             [F(e.get("nom")) for e in union.values()] + [F(e.get("marche") or "") for e in union.values()] + \
             [f for g in regroupes for a in [g["nom"], *g["autres_noms"]] for f in alias(a)]
    def sigle(n):
        x = F("".join(w[0] for w in re.findall(r"[A-Za-z][\w-]*", str(n)) if w.lower() not in ("and", "et", "of")))
        return x if len(x) >= 3 else ""
    connus += [sigle(m["nom"]) for m in metiers] + [sigle(sm["nom"]) for m in metiers for sm in m["sous_marches"]]
    non_couverts = sorted({n for l in listes for n in (l.get("noms") or [])
                           if not any(F(x) and (F(x) in c or c in F(x)) for x in (n, sigle(n)) for c in connus if c)})
    return metiers, candidats, union, ecarts, toutes, refus4, debats, non_couverts


def imprimer(d, metiers, candidats, union, ecarts, toutes, refus4, debats, non_couverts):
    print(f"\n=== CARTE {d} (v5)")
    for m in metiers:
        mien = [x for x in toutes if rattacher(x.get("metier"), metiers) is m]
        props = [x for x in mien if x.get("decision") == "ligne_propre"]
        autres = [x for x in mien if x.get("decision") != "ligne_propre"]
        print(f"\n MÉTIER {m['nom']} [{m['statut']}, {m['origine_liste']}] — {m['decoupage'].upper()} : "
              f"{m['motif_niveau'][:110]}" + (f" — anciens noms {m.get('anciens_noms')}" if m.get("anciens_noms") else ""))
        if m["sous_marches"]:
            for sm in m["sous_marches"]:
                print(f"   ■ sous-marché publié : {sm['nom']}")
            print(f"   ▪ ligne « reste de {m['nom']} » (si les sous-marchés ne couvrent pas tout)")
        else:
            print(f"   ▪ ligne « {m['nom']} » (tout ce que ses éléments ne portent pas)")
        for x in props:
            print(f"   ■ {x.get('nom')} × {x.get('marche')} — {x.get('critere')} ({x.get('n', 1)} entrées)"
                  + (f" — autres noms {x['autres_noms']}" if x.get("autres_noms") else ""))
        for dec in ("plateforme", "dans_son_metier", "fondu"):
            noms = [f"{x.get('nom')}" + (f" × {x.get('marche')}" if x.get("marche") else "") for x in autres if x.get("decision") == dec]
            if noms:
                print(f"     · {dec} ({len(noms)}) : " + " ; ".join(noms)[:400])
    orph = [x for x in toutes if rattacher(x.get("metier"), metiers) is None]
    for x in orph:
        print(f"   ? sans métier connu [{x.get('metier')}] {x.get('decision')} : {x.get('nom')} × {x.get('marche')}")
    for c in candidats:
        print(f"\n CANDIDAT « {c['nom']} » (à valider) — {str(c['motif'])[:120]} ; produits {[p['nom'] for p in c['produits']][:8]} ; "
              f"cités dans un document financier : {c['cite_ailleurs'] or 'aucun'}")
    print(f"\n Inventaire : {len(union)} entrées (union) ; écarts entre les deux lectures : {len(ecarts)}")
    for e in ecarts[:25]:
        print(f"   écart : {e}")
    for r in refus4:
        print(f" Garde (étape 4) : {r}")
    for b in debats:
        print(f" Débat : {b.get('question')} — {b.get('elements')}")
    print(f" Noms des énumérations de la société non couverts : {non_couverts or 'aucun'}")
    print(" Correction par étape (refus avant → après) : " + " ; ".join(f"{e} {a}→{b}" for e, a, b in JOURNAL))


async def main(d, plafond):
    global LECTEUR
    LECTEUR = M._reel(plafond, f"parcours {d}")
    await init_pool(os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://"))
    async with get_db_session() as conn:
        monde = T.monde_en_base(conn)
        comptes = await M._comptes(monde, d)
        segs = coeur.segments_publies(comptes)
        axe = next((a for a in ("activites", "secteurs") if any(s.axe == a for s in segs)), None)
        plancher = [{"id": s.membre, "nom": s.nom} for s in segs if s.axe == axe]
        dem = set(await M._documents_demandes(monde, d, comptes))
        lues = await K.lectures_lues(monde.connaissance, d)
        meta = {e: m for (e, _), m in lues.items()}
        pages = {e for e in dem if meta.get(e, {}).get("genre") == PAGES}
        fiche = await E.lire_fiche(monde.emetteurs, d)
        passages, _, _ = await releve.montres(monde.connaissance, emetteur=d, comptes=comptes, fiche=fiche,
                                              r=coeur.referentiel(), documents_demandes=frozenset(dem - pages))
        passages = [p for p in passages if not (p.get("genre") == PAGES and "coupe" in p)]
        ann = sorted([(m.get("publie_le") or "", e, l, m) for (e, l), m in lues.items()
                      if m.get("genre") == "derniers_comptes_annuels"], reverse=True)
        if ann:
            _, e, lect, m = ann[0]
            lignes = await K.lire_lignes(monde.connaissance, e, lect)
            s = item1(lignes)
            if s:
                passages = [p for p in passages if p["empreinte"] != e] + [
                    {"genre": m["genre"], "publie_le": m.get("publie_le"), "texte": ouverture(lignes, s)}]
        # du plus récent au plus ancien (date inconnue en dernier)
        passages.sort(key=lambda p: p.get("publie_le") or "", reverse=True)
        for i, p in enumerate(passages, 1):
            PASSAGES[f"P{i}"] = {"texte": p["texte"], "genre": p["genre"], "publie_le": p.get("publie_le")}
        synthese = [f"P{i}" for i in range(1, len(passages) + 1)]
        financiers = set(synthese)
        entiers, _ = await K.documents_en_entier(monde.connaissance, emetteur=d, genres=(PAGES,), lecture=LEC,
                                                 seulement=frozenset(pages) or None, lignes_longues=(PAGES,))
        pages_ids = []
        for i, p in enumerate(entiers, 1):
            PASSAGES[f"S{i}"] = {"texte": p["texte"], "genre": f"page produits {p['adresse']}", "publie_le": p.get("publie_le")}
            pages_ids.append(f"S{i}")
        print(f"{d} : plancher {[(s['id'], s['nom']) for s in plancher]} ; synthèse {len(synthese)} passages "
              f"({sum(len(PASSAGES[i]['texte']) for i in synthese)} car.) ; pages produits {len(pages_ids)} "
              f"({sum(len(PASSAGES[i]['texte']) for i in pages_ids)} car.)")
        if plafond <= 0:
            print("plafond nul : à blanc, aucun appel")
        else:
          try:
            res = await parcours(monde, d, comptes, synthese, pages_ids, plancher, financiers)
            imprimer(d, *res)
          except Exception as exc:  # noqa: BLE001
            print(f"PARCOURS EN ÉCHEC : {type(exc).__name__} {exc}")
        print(f"\nDépense : {LECTEUR.total:.4f} $ ({LECTEUR.appels} appels)")
    await close_pool()

asyncio.run(main(sys.argv[1], float(sys.argv[2])))
