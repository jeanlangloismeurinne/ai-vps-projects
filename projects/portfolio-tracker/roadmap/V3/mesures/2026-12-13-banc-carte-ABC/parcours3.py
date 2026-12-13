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
PHASE = re.compile(r"phase\s*(2|3|ii|iii)\b|phase\s*2/3|pivotal|registrational|\bNDA\b|\bBLA\b|\bMAA\b|"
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
      "activité nouvelle annoncée. Un produit, une gamme ou une génération n'est pas un métier quand la société le range "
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
       "accord_non_conclu, plateforme ; stade tel qu'écrit ; origine : interne, acquisition, licence, partenariat, "
       "non_dit. Répondez en JSON : {\"elements\": [{\"metier\": \"...\", \"nom\": \"...\", \"autres_noms\": [], \"marche\": null, "
       "\"passage\": \"P1\", \"phrase\": \"...\", \"statut\": \"...\", \"stade\": null, \"origine\": \"...\"}]}.")

C4 = ("Vous êtes analyste financier et vous fixez les lignes du modèle de prévision. Chaque métier est une ligne par "
      "défaut : elle porte tout ce que ses éléments ne portent pas eux-mêmes. Un métier découpé en sous-marchés a déjà "
      "ses lignes (ses sous-marchés). Pour chaque élément de l'inventaire, décidez : ligne_propre (il aura sa propre "
      "prévision de ventes), dans_son_metier (prévu à l'intérieur de son métier), plateforme (recherche trop amont pour "
      "une prévision : regroupée), hors_modele (sans revenu à prévoir). "
      "Une ligne propre exige UN critère, prouvé par une phrase d'un passage P (jamais une page commerciale S) : "
      "chiffres_publies (la phrase nomme l'élément ET donne un montant ou un volume chiffré pour lui ; être cité comme "
      "moteur de croissance ne suffit pas) ; marche_distinct_documente (la phrase nomme un marché visé, différent de "
      "celui du métier : indication thérapeutique, autorisation, région ou client décrit à part ; donnez ce marché "
      "recopié mot pour mot) ; stade_avance (seulement pour un élément en développement : la phrase dit phase 2, "
      "phase 3, essai pivot, ou dépôt d'autorisation ; un produit lancé ne relève pas de ce critère) ; accord_signe "
      "(acquisition ou accord signé non conclu qui apporte un revenu nouveau). "
      "Un produit vendu dans une indication ou un marché qui lui est propre relève de marche_distinct_documente. Dans un "
      "métier DÉTAILLÉ, chaque produit × marché qui remplit un critère a sa ligne. Dans un métier prévu en bloc ou par "
      "sous-marchés, un produit n'a sa ligne que sur chiffres_publies. "
      "Proposez au plus 3 débats : les décisions où vous hésitez et dont la thèse dépend. Recopiez mot pour mot la "
      "phrase de preuve avec son passage. Répondez en JSON : {\"decisions\": [{\"metier\": \"...\", \"nom\": "
      "\"...\", \"marche\": null, \"decision\": \"...\", \"critere\": \"chiffres_publies|marche_distinct_documente|"
      "stade_avance|accord_signe|aucun\", \"passage\": \"P1\", \"phrase\": \"...\", \"motif\": \"...\"}], \"debats\": "
      "[{\"question\": \"...\", \"elements\": [\"...\"], \"passage\": \"P1\", \"phrase\": \"...\"}]}.")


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
    interdits = {a for m in metiers for a in alias(m["nom"])} | {F(sm["nom"]) for m in metiers for sm in m["sous_marches"]}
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
            if alias(e.get("nom")) & interdits:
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

    # 4. Décisions
    inv = "\n".join(f"- [{e.get('metier')}] {e.get('nom')}"
                    + (f" (autres noms : {', '.join(e['autres_noms'])})" if e.get("autres_noms") else "")
                    + f" × {e.get('marche')} ({e.get('statut')}, "
                    f"stade {e.get('stade')}) — {e.get('passage')}" for e in union.values())
    o4, decisions, r4 = await appeler(
        "4 décisions", C4, f"Métiers :\n{liste}\n\nInventaire :\n{inv}\n\n{msg_synth}",
        lambda o: [x for x in (o or {}).get("decisions") or [] if x.get("decision") == "ligne_propre"],
        lambda xs: [r for r in verifier(xs, nom="phrase")])
    toutes = list((o4 or {}).get("decisions") or [])
    refus4, debats_code = [], []
    for x in toutes:     # gardes du code : chaque critère se vérifie sur la phrase de preuve
        if x.get("decision") != "ligne_propre":
            continue
        m = rattacher(x.get("metier"), metiers) or {}
        el = next((e for e in union.values() if alias(e.get("nom")) & alias(x.get("nom"))
                   and F(e.get("marche") or "") == F(x.get("marche") or "")), None) or next(
            (e for e in union.values() if alias(e.get("nom")) & alias(x.get("nom"))), {})
        p, ph, crit = str(x.get("passage") or ""), str(x.get("phrase") or ""), x.get("critere")
        motif = None
        if p not in financiers:
            motif = f"preuve hors document financier ({p})"
        elif x not in decisions:
            motif = "phrase de preuve non vérifiée mot pour mot"
        elif crit == "chiffres_publies":
            if not dans(x.get("nom"), ph):
                motif = "chiffres publiés : la phrase ne nomme pas l'élément"
            elif not MONTANT.search(ph):
                motif = "chiffres publiés : aucun montant dans la phrase"
        elif crit == "marche_distinct_documente":
            mk = x.get("marche")
            if not mk or not dans(mk, PASSAGES[p]["texte"]):
                motif = "marché distinct : marché absent ou non écrit dans le passage"
            elif F(mk) in alias(m.get("nom")):
                motif = "marché distinct : c'est le marché du métier"
        elif crit == "stade_avance":
            if el.get("statut") != "en_developpement":
                motif = f"stade avancé : réservé à un élément en développement (statut {el.get('statut')})"
            elif not PHASE.search(ph):
                motif = "stade avancé : ni phase 2/3 ni autorisation dans la phrase"
        elif crit == "accord_signe":
            if el.get("statut") != "accord_non_conclu":
                motif = f"accord signé : statut {el.get('statut')}"
        else:
            motif = "aucun critère"
        if motif is None and m.get("decoupage") in ("bloc", "sous_marches") and crit != "chiffres_publies":
            motif = f"métier prévu {'en bloc' if m['decoupage'] == 'bloc' else 'par sous-marchés'} : seul un chiffre publié ouvre une ligne"
        if motif is None and m.get("decoupage") == "sous_marches":
            debats_code.append({"question": f"{x.get('nom')} est chiffré dans « {m['nom']} », déjà découpé par "
                                f"sous-marchés : faut-il le suivre à part ?", "elements": [x.get("nom")],
                                "passage": p, "phrase": ph})
            refus4.append(f"{x.get('nom')} : chiffré dans un métier découpé par sous-marchés → débat")
            x["decision"] = "dans_son_metier"
            continue
        if motif:
            refus4.append(f"{x.get('nom')} [{crit}] : {motif} → dans_son_metier")
            x["decision"] = "dans_son_metier"
    debats = list((o4 or {}).get("debats") or []) + debats_code

    # Contrôle contre les énumérations de la société (lecture des listes du référentiel)
    ol, listes, _ = await appeler("listes", str(LEC["consigne_listes"]), msg_synth,
                                  lambda o: list((o or {}).get("listes") or []), lambda xs: verifier(xs, nom="phrase"))
    connus = [a for m in metiers for a in alias(m["nom"])] + [F(sm["nom"]) for m in metiers for sm in m["sous_marches"]] + [F(a) for m in metiers for a in (m.get("anciens_noms") or [])] + \
             [F(e.get("nom")) for e in union.values()] + [F(e.get("marche") or "") for e in union.values()]
    def sigle(n):
        x = F("".join(w[0] for w in re.findall(r"[A-Za-z][\w-]*", str(n)) if w.lower() not in ("and", "et", "of")))
        return x if len(x) >= 3 else ""
    connus += [sigle(m["nom"]) for m in metiers] + [sigle(sm["nom"]) for m in metiers for sm in m["sous_marches"]]
    non_couverts = sorted({n for l in listes for n in (l.get("noms") or [])
                           if not any(F(x) and (F(x) in c or c in F(x)) for x in (n, sigle(n)) for c in connus if c)})
    return metiers, candidats, union, ecarts, toutes, refus4, debats, non_couverts


def imprimer(d, metiers, candidats, union, ecarts, toutes, refus4, debats, non_couverts):
    print(f"\n=== CARTE {d} (v3)")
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
            print(f"   ■ {x.get('nom')} × {x.get('marche')} — {x.get('critere')} — {str(x.get('motif'))[:100]}")
        for x in autres:
            print(f"     · {x.get('decision')} : {x.get('nom')} × {x.get('marche')}")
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
