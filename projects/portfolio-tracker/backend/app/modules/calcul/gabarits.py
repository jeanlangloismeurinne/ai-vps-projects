"""Les calculs types : quatre formules générales tenues par le code ; le modèle choisit les faits, puis donne des jugements bornés.

Portage de `tools/prototype_gabarits.py`, réglé et mesuré le 2026-12-23 (NVDA, RVMD, SpaceX) : consignes, cases, repères et formules
sont ceux de la mesure, MOT POUR MOT. Une consigne se change ici avec une mesure neuve, jamais « en passant » : la réécrire pour
la formule libre a fait perdre RVMD (2,18 → 0,77 Md$) le jour même.
"""
# ruff: noqa: E701, E702, E741
import asyncio
import json
import math
import re
import statistics as st
from dataclasses import dataclass
from datetime import date, timedelta

from . import coeur as K
from . import contrat as C
from .contrat import FormuleRefusee as Non

# « ¤ » : la monnaie des comptes de la société, dite par `contrat.dire` au bord du module (« $ », « € ») ; la dimension, elle, s'écrit toujours « $ ».
# Les unités que les cases demandent : unité → (dimension,).
_UNITES = {"¤/an": ({"$": 1, "an": -1},), "unités": ({"unite": 1},), "unités/an": ({"unite": 1, "an": -1},), "¤/unité": ({"$": 1, "unite": -1},),
           "¤/unité/an": ({"$": 1, "unite": -1, "an": -1},), "part": ({},), "croissance": ({},), "an": ({"an": 1},)}


@dataclass(frozen=True)
class _T:
    """Une grandeur vue par les calculs types (les volumes du marché y sont dits par la case qu'ils remplissent)."""
    id: str
    quoi: str
    bas: float
    central: float
    haut: float
    dim: dict
    origine: str
    role: str
    debut: str
    fin: str
    comptes: bool
    base: bool
    cles: tuple = ()
    g: object = None


def _vers(g):
    return _T(g.id, g.quoi, g.bas, g.central, g.haut, {k: v for k, v in g.dimension if k != "marche"}, g.origine, "contexte" if g.genre == C.PREVISION else "ingredient",
              g.debut, g.fin, g.source in (C.COMPTES, C.BASE), g.source == C.BASE, g.cles, g)


def nom(d): return K.nom_dim(dict(d))


def md(x):
    a = abs(x)
    return f"{x / 1e9:,.2f} Md" if a >= 1e9 else f"{x / 1e6:,.2f} M" if a >= 1e6 else f"{x:,.4g}"


def _val(x): return f"{x.central:.3g} (soit {'+' if x.central >= 0 else ''}{100 * x.central:.1f} %)" if not x.dim else md(x.central)


def carnet_texte(F):
    return "\n".join(f"{k} = {_val(x)} {nom(x.dim)}" + (f" (de {md(x.bas)} à {md(x.haut)})" if x.bas != x.haut else "")
                     + (" [PRÉVISION DE VENTES DE LA SOCIÉTÉ : n'entre dans aucune case]" if x.role == "contexte" else "") + f" — {x.quoi} — {x.origine}"
                     for k, x in F.items())


FLUX={"$":1,"an":-1}
GAB={
 "prolonger_les_ventes":{"quand":"l'activité se vend depuis au moins deux trimestres",
   "cases":{"ventes_recentes":("¤/an","le rythme de ventes de la LIGNE demandée, période publiée la plus récente",True),
            "croissances_observees":("croissance","les croissances d'un trimestre sur l'autre de cette ligne, les plus récentes",True)},
   "jugements":{"croissance_par_trimestre":("croissance","croissance moyenne PAR TRIMESTRE de la ligne, entre la dernière période publiée et le milieu de la fenêtre")}},
 "abonnes_prix":{"quand":"les clients paient en continu (abonnement, location, usage) et leur nombre est publié",
   "cases":{"base_de_clients":("unités","le nombre de clients actifs, le plus récent",True),
            "prix":("¤/unité/an","ce que paie un client par an, encaissé (ou affiché, avec la remise)",True),
            "remise":("part","la remise entre prix affiché et prix encaissé, si le prix est un prix affiché",False)},
   "jugements":{"evolution_de_la_base":("ratio","nombre moyen de clients pendant la fenêtre ÷ nombre actuel"),
                "evolution_du_prix":("ratio","prix moyen encaissé par client pendant la fenêtre ÷ prix actuel (1 = inchangé)")}},
 "clients_prix_duree":{"quand":"de nouveaux clients (ou patients) arrivent chaque année, et chacun paie un prix, une fois ou pendant un temps",
   "cases":{"population":("unités/an","les clients possibles : combien de nouveaux par an",True),
            "part_concernee":("part","la part de cette population visée par la ligne demandée",False),
            "clients_deja_servis":("unités/an","les clients que la société a déjà servis sur cette ligne, sur une période dite",False),
            "prix":("¤/unité/an ou ¤/unité","le prix par client",True),
            "remise":("part","la remise entre prix affiché et prix encaissé, si le prix est un prix affiché",False),
            "duree":("an","combien de temps un client paie (un usage, un traitement, un contrat) — jamais une survie ni une garantie",False)},
   "jugements":{"part_servie":("part","part des clients concernés que la société servira pendant la fenêtre"),
                "part_concernee":("part","part de la population visée par la ligne"),"remise":("part","remise entre prix affiché et encaissé"),
                "duree":("an","durée de paiement d'un client, en ANNÉES")}},
 "depense_des_clients":{"quand":"on connaît le budget des clients pour la fenêtre et pour une période récente",
   "cases":{"depense_visee":("¤/an","le budget des clients pour la fenêtre demandée",True),
            "depense_recente":("¤/an","le MÊME budget, mêmes clients, pour l'année en cours",True),
            "ventes_recentes":("¤/an","les ventes de la LIGNE sur cette même année en cours",True)},
   "jugements":{"evolution_de_la_part":("ratio","part du budget qui revient à la ligne pendant la fenêtre ÷ part actuelle (1 = inchangée)")}}}
# Un produit pas encore vendu, supposé approuvé : chaque restriction de la population a son nom et ne sert qu'une fois.
FILTRES={"profil":"la part qui a la caractéristique visée par ce produit (une mutation, une taille d'entreprise, un type de machine)",
         "etape":"la part qui parvient au stade où ce produit s'emploie (stade de la maladie, ligne de traitement, renouvellement d'équipement)",
         "acces":"la part de ceux-là qui achète ou reçoit réellement un produit de ce genre, quel que soit le fournisseur"}
PIC={"clients_par_filtres":{"quand":"un produit pas encore vendu, supposé approuvé, à l'année de ses plus hautes ventes",
   "cases":{"population":("unités/an","la population de départ : combien de clients possibles nouveaux par an, sur un territoire dit",True),
            **{k:("part",v,False) for k,v in FILTRES.items()},
            "prix":("¤/unité/an ou ¤/unité","le prix par client de ce produit ; à défaut celui, réellement pratiqué, du produit le plus proche",True),
            "remise":("part","la remise entre prix affiché et prix encaissé, si le prix est un prix affiché",False),
            "duree":("an","combien de temps un client paie EN MOYENNE — jamais une survie, jamais une durée maximale",False)},
   "jugements":{**{k:("part",v) for k,v in FILTRES.items()},"part_servie":("part","part de ces clients que CE produit servira, face aux concurrents et aux autres produits de la société"),
                "remise":("part","remise entre prix affiché et encaissé"),"duree":("an","durée MOYENNE de paiement d'un client, en ANNÉES"),
                "reste_du_monde":("ajout","ventes que la société fera elle-même HORS du territoire de la population ÷ ventes sur ce territoire (0 : aucune ; prix et accès y diffèrent souvent beaucoup)")}}}
# Au-delà de ce que les faits portent : l'année d'avant, et une croissance qui s'use. Jamais proposé au choix : seulement quand rien d'autre ne tient.
SUITE={"suite_de_l_annee":{"quand":"aucun budget ni clientèle publié ne porte sur cette année",
   "cases":{"ventes_annee_avant":("¤/an","notre estimation de l'année d'avant",True)},
   "jugements":{"croissance_annuelle":("croissance","croissance de cette année sur la précédente ; une activité qui grandit vite ralentit d'année en année, et ne dépasse pas durablement ce que ses clients peuvent payer")}}}
# Une part d'une activité publiée, et celle qui s'en déduit : posées par la méthode du partage (module recherche), jamais proposées au choix.
PARTAGE={"part_du_parent":{"quand":"","cases":{"ventes_publiees_du_parent":("¤/an","les ventes publiées de l'activité dont la ligne est une part",True)},
   "jugements":{"part_de_depart":("part","part de la ligne dans l'activité publiée, le dernier exercice"),"croissance_annuelle":("croissance","croissance de cette année sur la précédente")}},
 "solde_du_parent":{"quand":"","cases":{"ventes_du_parent":("¤/an","les ventes prévues de l'activité publiée",True),"autres_lignes":("¤/an","les ventes prévues de ses autres lignes",True)},"jugements":{}}}
DEF={**GAB,**PIC,**SUITE,**PARTAGE}
# Ce qui grandit d'année en année se juge sur UN AN, et le code cumule (constaté le 2026-12-25 : × 1,35 demandé « de 2027 à 2028 », puis gardé tel quel pour 2029 et 2030, soit un budget et des ventes à
# l'arrêt). gabarit → (le facteur depuis le chiffre publié, le même sur un an, ce qui grandit, la case publiée dont il part).
CUMULES={"depense_des_clients":("passage_depense_visee","evolution_du_budget_sur_un_an","le budget de ces clients","depense_visee"),
         "abonnes_prix":("evolution_de_la_base","evolution_de_la_base_sur_un_an","le nombre moyen de clients","base_de_clients")}
DEJA=C.DEJA
def _cle_cumul(n,annee): return f"{n}.cumul_{annee}"
def composer(ts):
    """Des facteurs indépendants multipliés, leurs écarts composés comme dans `calculer`."""
    m=math.prod(t[1] for t in ts)
    return (m*math.exp(-math.sqrt(sum(math.log(t[1]/max(t[0],t[1]*1e-3))**2 for t in ts))),m,m*math.exp(math.sqrt(sum(math.log(t[2]/t[1])**2 for t in ts))))
def cumul(n,J,o):
    """Le facteur entre le chiffre publié et cette année, une fois l'année jugée ; None si rien ne s'est cumulé."""
    if n not in CUMULES: return None
    depuis,un_an,_,_=CUMULES[n]
    if un_an in J and DEJA in o: return composer([o[DEJA][:3],J[un_an][:3]])
    return tuple(J[depuis][:3]) if depuis in J else None
def enchainer(n,o,F,precedent,annee):
    """Si l'année d'avant a déjà un facteur, celle-ci ne juge que la suite. Rend le carnet du calcul (celui des autres ne change pas)."""
    avant=(precedent or {}).get(_cle_cumul(n,annee-1)) if n in CUMULES else None
    if avant is None or CUMULES[n][0] not in a_juger(n,o): return F
    _,_,quoi,case=CUMULES[n]; base=o[case][1]
    o[DEJA]=(*avant,{},["AVANT"],{"ecart":"identique","difference":""}); o["_annee"]=annee
    ans=sorted((int(k.rpartition("_")[2]),v[1]) for k,v in precedent.items() if k.startswith(f"{n}.cumul_") and int(k.rpartition("_")[2])<annee)
    o["_chemin"]=[f"{quoi} : publié {md(base)} ; retenu ensuite {', '.join(f'{md(base*v)} en {a}' for a,v in ans)}",
                  "à long terme, aucun budget ni aucune clientèle ne croît plus vite que l'économie mondiale, environ 4 à 6 % par an : l'évolution de cette année est sur le chemin qui y mène"]
    return {**F,"AVANT":_T("AVANT",f"{quoi} en {annee-1} ÷ le chiffre publié, déjà retenu",*avant,{},"calculé par le code sur les années d'avant","ingredient","","",False,False)}
NATURES=("observe","maximum","seuil","suppose","provisoire")
_NON_OBSERVE=re.compile(r"\bthreshold|\bseuil|\bassum(?:ed|ption)|\bsuppos|\bhypoth[eè]|\bmaxim(?:um|al)\w*|\bup to\b|\bcost-effective price",re.I)
C_PIC="""
CE GABARIT DEMANDE DEUX CHOSES DE PLUS.
(1) Chaque filtre (profil, etape, acces) porte "etat" : "fait" (des faits du carnet le donnent), "inclus" (la population choisie est DÉJÀ restreinte EXACTEMENT à ceux-là ; recopiez alors dans "mots" les mots du fait de population qui le disent ; une restriction plus large que celle du produit — toute une famille de mutations pour une seule, toutes les entreprises pour les grandes — n'est PAS incluse), "a_juger" (ni l'un ni l'autre). Deux filtres ne portent jamais sur la même restriction. Un fait d'une autre maladie ou d'un autre marché ne remplit pas un filtre.
(2) Chaque case remplie porte "nature" : "observe" (constaté ou réellement pratiqué), "maximum" (une borne, une durée maximale), "seuil" (un prix ou un niveau qu'il faudrait), "suppose" (posé par un auteur pour son calcul), "provisoire" (un essai dont le suivi n'est pas fini). Seul un chiffre observé remplit une case ; les autres éclairent un jugement.
Rendez aussi "territoire" : celui de la population choisie (« États-Unis », « monde »…).
Exemple : {"gabarits": [{"gabarit": "clients_par_filtres", "utilisable": true, "territoire": "États-Unis", "cases": {"population": {"faits": ["F3"], "combinaison": "", "nature": "observe", "ecart": "identique", "difference": ""}, "profil": {"etat": "inclus", "mots": "RAS mutant", "faits": []}, "etape": {"etat": "fait", "faits": ["F7"], "combinaison": "", "nature": "observe", "ecart": "identique", "difference": ""}, "acces": {"etat": "a_juger", "faits": []}, "prix": {"faits": ["F9"], "combinaison": "", "nature": "observe", "ecart": "plus_large", "difference": "prix d'un autre produit de la société"}}, "manque": []}]}"""
def _mots(x): return re.findall(r"[^\W_]+",str(x or "").casefold())
def _dit_le_profil(segment,texte):
    """Le segment de la ligne (« KRAS G12D », « RAS G12 / RAS mutant ») se lit-il dans le fait ? Une variante suffit, tous ses mots y sont (« RAS » pour « KRAS »)."""
    t=set(_mots(texte))
    return any(ms and all(m in t or any(len(z)>2 and m.endswith(z) for z in t) for m in ms) for ms in (_mots(v) for v in re.split(r"[/,;]",segment)))
def preparer_pic(n,g,F,segment=""):
    """Le gabarit d'un produit pas encore vendu : états des filtres et natures lus et vérifiés ; rend le gabarit prêt à poser, et ce que la population inclut."""
    cs={k:dict(v) for k,v in (g.get("cases") or {}).items() if isinstance(v,dict)}; inclus=set()
    pop=[f for f in (cs.get("population") or {}).get("faits") or () if f in F]
    if not str(g.get("territoire") or "").strip(): raise Non(f"{n} : dites le territoire de la population")
    for k in FILTRES:
        x=cs.get(k) or {}; e=x.get("etat")
        if e not in ("fait","inclus","a_juger"): raise Non(f"{n} · {k} : dites son état (fait, inclus, a_juger)")
        # « représentant 30 % des cas » : la population EST déjà cette part, quoi qu'en dise la réponse.
        texte=" ".join(f"{F[p].quoi} {F[p].origine}" for p in pop)
        if e=="fait" and any(K.deja_compris(F[p].g,F[f].g) for p in pop for f in x.get("faits") or () if f in F): e="inclus"
        elif e=="inclus" and (not _mots(x.get("mots")) or " ".join(_mots(x["mots"])) not in " ".join(_mots(texte))): raise Non(f"{n} · {k} : « inclus » se prouve par les mots du fait de population (\"mots\", recopiés) ; sinon a_juger")
        if e=="inclus" and k=="profil" and segment and not _dit_le_profil(segment,texte): e="a_juger"      # « RAS mutés » n'est pas « KRAS G12D »
        if e=="inclus": inclus.add(k)
        if e!="fait": cs[k]={**x,"faits":[]}
    vus={}
    for k in FILTRES:
        for f in cs[k].get("faits") or ():
            if f in vus: raise Non(f"{n} : {f} sert à la fois « {vus[f]} » et « {k} » : une restriction ne se compte qu'une fois")
            vus[f]=k
    for k,x in cs.items():
        if not x.get("faits") : continue
        if x.get("nature") not in NATURES: raise Non(f"{n} · {k} : dites la nature du chiffre ({', '.join(NATURES)})")
        dits=[f for f in x["faits"] if f in F and _NON_OBSERVE.search(f"{F[f].quoi} {F[f].origine}")]
        if x["nature"]=="observe" and not dits: continue
        quoi=f"chiffre « {x['nature']} »" if x["nature"]!="observe" else f"{', '.join(dits)} se dit maximum, seuil ou supposé"
        if DEF[n]["cases"][k][2]: raise Non(f"{n} · {k} : {quoi} ; il faut un chiffre observé, au besoin d'un périmètre voisin avec son écart")
        x["ecart"]=x.get("ecart") if x.get("ecart") in ("plus_large","plus_etroit") else "plus_large"; x["difference"]=f"{quoi} : une indication, pas la valeur. {x.get('difference') or ''}".strip()
    return {**g,"cases":cs},inclus
C_CASES="""Vous êtes analyste dans un fonds. On vous donne une QUESTION, un CARNET de faits vérifiés (F1, F2…), et des GABARITS de calcul. Le code tient les formules : vous choisissez quels faits du carnet remplissent les cases de chaque gabarit utilisable. Vous ne calculez rien.
Règles : une case reçoit un ou plusieurs faits, dans l'unité demandée. Plusieurs faits : "somme" s'ils mesurent des entités différentes qui s'additionnent (quatre clients), "fourchette" si ce sont plusieurs mesures de la même chose. "ecart" : "identique" si le périmètre du fait est celui de la case, "plus_large" ou "plus_etroit" sinon, avec la différence dans "difference". Lisez le périmètre entier de chaque fait : un fait peut déjà inclure une restriction, ne la comptez pas deux fois. Préférez le fait le plus récent, le plus direct, le mieux sourcé. Une case sans fait convenable reste vide, dite dans "manque" avec ce qu'il faudrait chercher. Deux faits qui mesurent la même chose se donnent ensemble, en fourchette. Un fait au périmètre voisin (plus large ou plus étroit) REMPLIT une case, avec son écart : le code demandera le facteur de passage. Une case n'est vide que si aucun fait du carnet n'approche la grandeur. Rendez TOUS les gabarits, dans l'ordre donné : un gabarit dont une case obligatoire ne peut pas être remplie porte "utilisable": false et dit dans "manque" ce qu'il faudrait chercher.
Répondez par un objet JSON : {"gabarits": [{"gabarit": "…", "utilisable": true, "cases": {"<case>": {"faits": ["F3"], "combinaison": "fourchette", "ecart": "identique", "difference": ""}}, "manque": [{"case": "…", "chercher": "…"}]}]}"""
C_JUGE="""Vous êtes analyste dans un fonds. Un calcul est posé ; il lui manque les JUGEMENTS listés. Pour chacun, donnez bas < central < haut : le central est votre meilleure estimation, bas et haut les valeurs que vous seriez surpris de voir dépassées. Partez des REPÈRES CALCULÉS et des faits ; ne contredisez un repère qu'avec une raison. Répondez par un objet JSON : {"jugements": {"<nom>": {"bas": 0, "central": 0, "haut": 0, "appui": "…"}}}"""
def unites_ok(dim,attendu): return any(dim==_UNITES[u][0] for u in attendu.split(" ou "))
def brut(t):
    m=re.search(r"publié : ([-\d.,e+]+)( Md| M)? ([$€£¤]|unités) sur ([\d.]+) jours",t.quoi)
    return None if not m else (float(m[1].replace(",",""))*{" Md":1e9," M":1e6,None:1}[m[2]],float(m[4]))
def periode(t):
    return (date.fromisoformat(t.debut),date.fromisoformat(t.fin)) if t.debut and t.fin else None
def dernieres_ventes(F):
    """Les ventes de la ligne sur la période la plus récente de ses comptes (ou sa base) ; à fin égale, la plus courte."""
    v=[(x.fin,x.debut,i) for i,x in F.items() if x.comptes and x.fin and x.debut and dict(x.dim)=={"$":1,"an":-1}]
    return max(v)[2] if v else None
def ventes_de_l_annee(F,annee):
    """Les ventes de la ligne sur une année civile, par les comptes : chaque période pour ses jours dans l'année ; après la
    dernière, son rythme (aucune croissance ajoutée) ; avant la première, rien n'est supposé. None sans comptes."""
    a,b=date(annee,1,1),date(annee,12,31)
    ps=sorted(((date.fromisoformat(x.debut),date.fromisoformat(x.fin),x.central,i) for i,x in F.items()
               if x.comptes and x.debut and x.fin and dict(x.dim)=={"$":1,"an":-1}),key=lambda z:z[1])
    j=v=0; ids=[]
    for d,f,c,i in ps:
        n=(min(f,b)-max(d,a)).days+1
        if n>0: j+=n; v+=n*c; ids.append(i)
    if not ids: return None
    r=(b-max(ps[-1][1],a-timedelta(days=1))).days
    if r>0: j+=r; v+=r*ps[-1][2]
    return (v/j,ids) if j>=270 else None
def exclure(poses):
    """Un parc publié et ses arrivées ne se comptent pas par deux chemins : les seuls nouveaux clients oublient ceux qui sont là."""
    if "abonnes_prix" in poses and "clients_prix_duree" in poses: poses.pop("clients_prix_duree"); return "clients_prix_duree"
    return ""
def poser(g,F,segment=""):
    """Les cases remplies → {case: (bas, central, haut, dim, faits, écart)} ; lève Non si le gabarit ne peut pas servir."""
    n=g.get("gabarit")
    if n not in DEF: raise Non(f"gabarit inconnu {n!r}")
    out={}; inclus=set()
    if n in PIC: g,inclus=preparer_pic(n,g,F,segment)
    # Le point de départ n'est pas un choix : la période la plus récente des comptes de la ligne, ou sa base conservée.
    d=dernieres_ventes(F)
    if d and "ventes_recentes" in DEF[n]["cases"]:
        g={**g,"cases":{**(g.get("cases") or {}),"ventes_recentes":{"faits":[d],"combinaison":"","ecart":"identique","difference":"fixé par le code"}}}
    if n=="prolonger_les_ventes": g=sans_la_saison(n,g,F)
    for c,(u,quoi,obl) in DEF[n]["cases"].items():
        x=(g.get("cases") or {}).get(c) or {}; fs=[f for f in x.get("faits") or []]
        if not fs:
            if obl: raise Non(f"{n} : case « {c} » vide")
            continue
        for f in fs:
            if f not in F: raise Non(f"{n} · {c} : {f} n'est pas au carnet")
            if F[f].role in ("meme_grandeur","contexte") and nom(F[f].dim) in ("¤/an","$"): raise Non(f"{n} · {c} : {f} est une prévision des ventes de la société, il n'entre dans aucune case")
            if c in ("part_concernee",*FILTRES) and F[f].g is not None and F[f].g.propre: raise Non(f"{n} · {c} : {f} dit ce que la société sert, pas ce qu'est sa clientèle possible : il éclaire « part_servie », il ne restreint pas la population")
            if not unites_ok(F[f].dim,u): raise Non(f"{n} · {c} : {f} est en « {nom(F[f].dim)} », il faut « {u} »")
        ts=[F[f] for f in fs]
        if len({nom(t.dim) for t in ts})>1: raise Non(f"{n} · {c} : unités mélangées")
        if len(ts)==1: v=(ts[0].bas,ts[0].central,ts[0].haut)
        elif x.get("combinaison")=="somme": v=tuple(sum(getattr(t,k) for t in ts) for k in ("bas","central","haut"))
        elif x.get("combinaison")=="produit" and u=="part": v=tuple(math.prod(getattr(t,k) for t in ts) for k in ("bas","central","haut"))
        elif u=="part" and max(t.central for t in ts)>2*max(min(t.central for t in ts),1e-9):
            raise Non(f"{n} · {c} : {', '.join(f'{f} = {100*F[f].central:.0f} %' for f in fs)} ne mesurent pas la même chose, une fourchette n'a pas de sens ; si ce sont des filtres "
                      "SUCCESSIFS, \"combinaison\": \"produit\" ; sinon gardez le seul qui convient")
        else: v=(min(t.bas for t in ts),st.median(t.central for t in ts),max(t.haut for t in ts))
        if u=="part" and v[1]>1: raise Non(f"{n} · {c} : {' + '.join(fs)} font {100*v[1]:.0f} %, une part ne dépasse pas 100 % ; ces parts ne s'additionnent pas")
        muets=[f for f in fs if u=="part" and "base non dite" in F[f].quoi.casefold()]
        if muets and not obl:                        # « 46 % reçoivent une 2e ligne » : 46 % de qui ? (constaté sur RVMD : des malades traités, multiplié par tous les malades)
            x={**x,"ecart":"plus_large","difference":f"la base de {', '.join(muets)} n'est pas dite : cherchez de qui c'est la part, au besoin contre un nombre de clients publié"}
        if x.get("ecart") not in ("identique","plus_large","plus_etroit"): raise Non(f"{n} · {c} : écart à dire (identique, plus_large, plus_etroit)")
        if x["ecart"]!="identique" and not obl:      # un fait d'un autre périmètre éclaire un jugement, il ne le remplace pas
            out.setdefault("_indices",{})[c]=(fs,x); continue
        out[c]=(*v,ts[0].dim,fs,x)
    if n in PIC: out["_inclus"]=inclus; out["_territoire"]=str(g["territoire"]).strip(); out["_population"]=" ; ".join(F[f].quoi for f in out["population"][4])[:300]
    if n=="clients_prix_duree" and "population" in out:
        for f in [*(out["part_concernee"][4] if "part_concernee" in out else ()),*(out.get("_indices",{}).get("part_concernee",((),))[0])]:
            for p in out["population"][4]:
                if K.deja_compris(F[p].g,F[f].g): raise Non(f"{n} · part_concernee : {f} décrit {p} ({p} EST cette part du total) : les multiplier compte la restriction deux fois ; laissez la case vide ou prenez une autre population")
    if n=="abonnes_prix":
        # Calé sur le publié : les ventes de la LIGNE ÷ ses clients, quel que soit le périmètre du prix affiché.
        b=next((x for x in F.values() if x.base),None); c=out["base_de_clients"][1]
        if b:
            ec={"ecart":"identique","difference":"calé par le code : base de la ligne ÷ nombre de clients"}
            out["prix"]=(b.bas/c,b.central/c,b.haut/c,{"$":1,"unite":-1,"an":-1},[b.id],ec)
            out["base_de_clients"]=(*out["base_de_clients"][:5],{**out["base_de_clients"][5],"ecart":"identique"})
            out.pop("remise",None); out.get("_indices",{}).pop("remise",None); out["_cale"]=True
    if n=="prolonger_les_ventes":
        f=F[out["ventes_recentes"][4][0]]; b=brut(f)
        if b and b[1]<80: raise Non(f"{n} : {b[1]:g} jours de ventes ne font pas une tendance")
    return n,out
def _annee(F,ids):
    """L'année d'un budget daté sur une année entière ; None s'il ne l'est pas."""
    ps=[periode(F[f]) for f in ids]
    if not ps or any(p is None or (p[1]-p[0]).days<300 for p in ps): return None
    ans={(p[0]+(p[1]-p[0])/2).year for p in ps}
    return ans.pop() if len(ans)==1 else None
def a_la_fenetre(n,o,F,q):
    """Ce qu'une année lointaine ou entamée interdit : un rythme trimestriel prolongé trop loin, un budget d'une autre année pris pour le sien."""
    milieu=date.fromisoformat(q.debut)+(date.fromisoformat(q.fin)-date.fromisoformat(q.debut))/2
    if n=="prolonger_les_ventes":
        p=periode(F[o["ventes_recentes"][4][0]]); loin=float(K.referentiel()["trimestres_max_de_prolongation"])
        nq=(milieu-(p[0]+(p[1]-p[0])/2)).days/91.3 if p else 0
        if nq>loin: raise Non(f"{n} : {nq:.0f} trimestres séparent le dernier rythme de la fenêtre ; au-delà de {loin:g}, un rythme trimestriel ne se prolonge plus")
        if nq<=0: raise Non(f"{n} : la fenêtre n'est pas postérieure au dernier rythme publié")
    if n=="depense_des_clients":
        v,r=(_annee(F,o[c][4]) for c in ("depense_visee","depense_recente"))
        if v is None: raise Non(f"{n} : on ne sait pas de quelle année est le budget visé ; il servirait le même chiffre à chaque année")
        if r is not None and v<=r: raise Non(f"{n} : le budget visé ({v}) doit suivre le budget récent ({r})")
        if v!=milieu.year:
            x=o["depense_visee"]; o["_autre_annee"]=True
            o["depense_visee"]=(*x[:5],{**x[5],"difference":f"ce budget est celui de {v} ; il faut celui de {milieu.year} : son évolution d'ici là, plafonnée par ce que ces clients peuvent payer"})
def par_les_comptes(n,o,F,annee):
    """Le budget récent des clients est celui d'une année : les ventes en face aussi, calculées par le code sur les comptes."""
    if n!="depense_des_clients" or not all(F[f].comptes or F[f].debut for f in o["ventes_recentes"][4]): return
    annee=_annee(F,o["depense_recente"][4]) or annee          # les ventes de l'année du budget, quelle que soit la fenêtre
    c=ventes_de_l_annee(F,annee)
    if c: o["ventes_recentes"]=(c[0],c[0],c[0],o["ventes_recentes"][3],c[1],{"ecart":"identique","difference":f"année {annee}, calculée sur les comptes"})
def quoi_juger(n,x,o):
    if n in CUMULES and x==CUMULES[n][1]:
        a=o["_annee"]; return "ratio",f"{CUMULES[n][2]} en {a} ÷ en {a-1} (1 = inchangé) : l'évolution de cette SEULE année, le code la cumule avec les précédentes ; ce qui grandit vite ralentit d'année en année, et ne dépasse pas durablement ce que ces clients peuvent payer"
    if x.startswith("passage_"):
        c=x[8:]; return "ratio",f"facteur par lequel multiplier « {c} » pour le ramener au périmètre voulu ({DEF[n]['cases'][c][1]}) — différence relevée : {o[c][5].get('difference')}"
    u,q=DEF[n]["jugements"][x]; i=(o.get("_indices") or {}).get(x)
    if n in PIC and x in FILTRES:            # la base du pourcentage se dit : la population porte déjà ses propres restrictions (constaté : « G12D parmi KRAS parmi le côlon » pour des cas déjà mutés)
        avant=[k for k in FILTRES if k in o or k in o["_inclus"] or list(FILTRES).index(k)<list(FILTRES).index(x)]
        avant=[k for k in avant if k!=x]
        q+=f". La base, vos 100 %, est « {o['_population']} »"+(f", une fois passés les filtres {', '.join(avant)}" if avant else "")+" : ne remultipliez par AUCUNE restriction que cette base porte déjà"
    return u,q+(f" — indice d'un périmètre voisin : {', '.join(i[0])} ({i[1].get('ecart')} : {i[1].get('difference')})" if i else "")
def a_juger(n,o):
    j=_a_juger(n,o)
    return [CUMULES[n][1] if n in CUMULES and x==CUMULES[n][0] else x for x in j] if DEJA in o else j
def _a_juger(n,o):
    j=list(DEF[n]["jugements"])
    if n=="abonnes_prix" and o.get("_cale"): return j
    if n=="clients_prix_duree":
        j=[x for x in j if x=="part_servie" or (x not in o and not(x=="duree" and "an" not in o["prix"][3]))]
    if n in PIC:
        j=[x for x in j if x not in o["_inclus"] and x not in o and not(x=="duree" and "an" not in o["prix"][3]) and not(x=="reste_du_monde" and re.search(r"\bmond|\bworld|\bglobal",o["_territoire"],re.I))]
        return j+[f"passage_{c}" for c in ("prix",) if o[c][5]["ecart"]!="identique"]      # la population, ce sont les filtres qui la ramènent à la ligne : un facteur de plus compterait deux fois
    # Une restriction ne se compte qu'une fois : la part concernée EST le passage de la population ; un même budget large aux
    # deux dates ne sert que par son évolution.
    sans={"population"} if n=="clients_prix_duree" else set()
    if n=="depense_des_clients" and o["depense_visee"][5]["ecart"]==o["depense_recente"][5]["ecart"]: sans={"depense_visee","depense_recente"}
    if o.get("_cale"): return j
    if o.get("_autre_annee"): j=j+["passage_depense_visee"]; sans=sans|{"depense_visee"}
    return j+[f"passage_{c}" for c,v in o.items() if c not in sans and not c.startswith("_") and c in DEF[n]["cases"] and v[5]["ecart"]!="identique"
              and c not in ("croissances_observees","clients_deja_servis")]
_SEQUENTIELLE=re.compile(r"s[ée]quenti|trimestre sur l.autre|trimestre pr[ée]c[ée]dent|(?:previous|prior|preceding) quarter|quarter.over.quarter|\bq/q\b|\bqoq\b",re.I)
_SUR_UN_AN=re.compile(r"annuel|sur un an|year.over.year|year.on.year|a year ago|\by/y\b|\byoy\b",re.I)
def sur_un_an(g):
    """Une croissance publiée se mesure sur la même période de l'an passé, sauf si elle dit « séquentielle » (constaté le 2026-12-25 : +8 % sur un an, prolongés comme +8 % PAR TRIMESTRE)."""
    if g.comptes: return False                       # calculée par le code, d'un trimestre sur l'autre
    return True if _SUR_UN_AN.search(g.quoi) else not (_SEQUENTIELLE.search(g.quoi) or _SEQUENTIELLE.search(g.origine))
def sans_la_saison(n,g,F):
    """Des variations d'un trimestre sur l'autre qui changent de signe disent la saison, pas la tendance : on lit alors celles SUR UN AN, si le carnet en a (constaté le 2026-12-25 sur Schneider : +18 % au
    deuxième trimestre, -1 % au troisième, pour +17 % sur un an)."""
    x=(g.get("cases") or {}).get("croissances_observees") or {}; fs=[f for f in x.get("faits") or () if f in F]
    ans=[f for f in fs if sur_un_an(F[f])]; suite=[F[f].central for f in fs if f not in ans]
    if not (suite and min(suite)<0<max(suite)): return g
    if ans: return {**g,"cases":{**g["cases"],"croissances_observees":{**x,"faits":ans}}}
    if any(z.g is not None and z.g.unite=="croissance" and z.role!="contexte" and "(PRÉVU)" not in z.quoi and sur_un_an(z) for z in F.values()):
        raise Non(f"{n} · croissances_observees : d'un trimestre sur l'autre elles changent de signe, c'est la saison ; prenez les croissances publiées SUR UN AN de cette ligne")
    return g
def reperes(n,o,F,milieu):
    r=list(o.get("_reperes") or ())
    if n=="prolonger_les_ventes":
        pr=periode(F[o["ventes_recentes"][4][0]])
        nq=((milieu-(pr[0]+(pr[1]-pr[0])/2)).days/91.3) if pr else 3.0
        o["_trimestres"]=nq
        gs=[F[f].central for f in o["croissances_observees"][4]]
        ans=[g.central for g in (F[f] for f in o["croissances_observees"][4]) if sur_un_an(g)]
        if ans:                                      # deux mesures différentes ne se lisent pas dans la même liste : celle sur un an est ramenée au trimestre
            t=lambda g: (1+max(g,-.9))**.25-1
            suite=[F[f].central for f in o["croissances_observees"][4] if not sur_un_an(F[f])]
            m=st.median(ans)
            return [f"croissances publiées SUR UN AN (chacune face à la même période de l'année d'avant, jamais d'un trimestre sur l'autre) : {', '.join(f'{100*g:+.0f} %' for g in ans)} ; "
                    f"le rythme PAR TRIMESTRE qui y mène : {', '.join(f'{100*t(g):+.1f} %' for g in ans)}",
                    *([f"croissances observées d'un trimestre sur l'autre : {', '.join(f'{100*g:+.0f} %' for g in suite)}"] if suite else []),
                    f"distance à couvrir : {nq:.1f} trimestres ; {100*t(m):+.1f} % par trimestre donne × {(1+t(m))**nq:.2f}, le double × {(1+2*t(m))**nq:.2f}, zéro × 1.00"]
        r=[f"croissances observées d'un trimestre sur l'autre, de la plus récente à la plus ancienne si le carnet le dit : {', '.join(f'{100*g:+.0f} %' for g in gs)}",
           f"distance à couvrir : {nq:.1f} trimestres ; +5 % par trimestre donne × {1.05**nq:.2f}, +10 % × {1.1**nq:.2f}, +20 % × {1.2**nq:.2f}"]
    if n=="clients_prix_duree":
        pop=o["population"][1]*(o["part_concernee"][1] if "part_concernee" in o else 1)
        r=[f"population : {md(pop)} {'par an' if 'an' in o['population'][3] else ''}{'' if 'part_concernee' in o else ' (avant votre part concernée)'}"]
        if "clients_deja_servis" in o:
            b=brut(F[o["clients_deja_servis"][4][0]])
            if b: r.append(f"déjà servis : {b[0]:,.0f} clients en {b[1]:g} jours, soit {100*b[0]/pop:.0f} % d'une année de cette population. Un début de vente sert d'abord ceux qui attendaient : le rythme annuel ne s'en déduit pas, mais une année entière sert au moins ce nombre")
        r.append("un client servi depuis peu n'a encore payé que le début : ventes ÷ clients au lancement ne dit rien de la durée")
    if n in PIC:
        p=o["population"][1]*math.prod(o[k][1] for k in FILTRES if k in o); reste=[k for k in FILTRES if k not in o and k not in o["_inclus"]]
        r=[f"population de départ ({o['_territoire']}) : {md(o['population'][1])} par an ; après les filtres publiés : {md(p)}",
           "déjà compris dans la population, à ne PAS recompter : "+("; ".join(f"{k} ({FILTRES[k]})" for k in sorted(o["_inclus"])) or "rien")]
        if reste: r.append(f"restent à votre jugement : {', '.join(reste)} — chacun une seule restriction")
    if n=="abonnes_prix": r=[f"au nombre et au prix actuels : {md(o['base_de_clients'][1]*o['prix'][1]*(1-(o['remise'][1] if 'remise' in o else 0)))} ¤/an"]
    if n=="depense_des_clients":
        pa=o["ventes_recentes"][1]/o["depense_recente"][1]; o["_part"]=pa
        r=[f"part actuelle du budget des clients qui revient à la ligne : {100*pa:.0f} %",f"budget de la fenêtre ÷ budget récent : × {o['depense_visee'][1]/o['depense_recente'][1]:.2f}",
           f"à part inchangée, la ligne ferait {md(o['depense_visee'][1]*pa)} ¤/an"]
        if DEJA in o: r[1:]=[f"à part inchangée et budget de l'année d'avant, la ligne ferait {md(o['depense_visee'][1]*o[DEJA][1]*pa)} ¤/an"]
    if n=="abonnes_prix" and DEJA in o: r=[f"au nombre de clients de l'année d'avant et au prix actuel : {md(o['base_de_clients'][1]*o[DEJA][1]*o['prix'][1]*(1-(o['remise'][1] if 'remise' in o else 0)))} ¤/an"]
    return r+list(o.get("_chemin") or ())
def calculer(n,o,J):
    """Central, puis chaque terme bougé seul, écarts composés en racine des carrés."""
    t={k:v[:3] for k,v in o.items() if not k.startswith("_") and k not in("croissances_observees","clients_deja_servis")}; t.update({k:v[:3] for k,v in J.items()})
    def f(x):
        x={k:v*x.get(f"passage_{k}",1) for k,v in x.items()}
        if DEJA in x: k=CUMULES[n][3]; x[k]=x[k]*x[DEJA]*x[CUMULES[n][1]]
        if n=="prolonger_les_ventes": return x["ventes_recentes"]*(1+x["croissance_par_trimestre"])**o["_trimestres"]
        if n=="part_du_parent": return x["ventes_publiees_du_parent"]*x["part_de_depart"]*(1+x["croissance_annuelle"])
        if n=="solde_du_parent": return x["ventes_du_parent"]-x["autres_lignes"]
        if n=="suite_de_l_annee": return x["ventes_annee_avant"]*(1+x["croissance_annuelle"])
        if n=="depense_des_clients": return x["depense_visee"]*x["ventes_recentes"]/x["depense_recente"]*x["evolution_de_la_part"]
        if n=="abonnes_prix": return x["base_de_clients"]*x.get("evolution_de_la_base",1)*x["prix"]*(1-x.get("remise",0))*x["evolution_du_prix"]
        if n in PIC: return x["population"]*math.prod(x.get(k,1) for k in FILTRES)*x["part_servie"]*x["prix"]*(1-x.get("remise",0))*x.get("duree",1)*(1+x.get("reste_du_monde",0))
        return x["population"]*x.get("part_concernee",1)*x["part_servie"]*x["prix"]*(1-x.get("remise",0))*(x["duree"] if "duree" in x else 1)
    c={k:v[1] for k,v in t.items()}; m=f(c); a=b=0; w={}
    for k,v in t.items():
        ys=[f({**c,k:z}) for z in (v[0],v[2])]; lo,hi=min(*ys,m),max(*ys,m)
        a+=math.log(m/max(lo,m*1e-3))**2; b+=math.log(hi/m)**2; w[k]=math.log(hi/max(lo,m*1e-3))**2
    s=sum(w.values()) or 1
    return m*math.exp(-math.sqrt(a)),m,m*math.exp(math.sqrt(b)),sorted(((k,x/s) for k,x in w.items()),key=lambda z:-z[1]),t
def implique(n,o,J,F):
    """Ce que le calcul implique, confronté à ce qui est déjà arrivé."""
    s=[]
    if n=="clients_prix_duree" and "clients_deja_servis" in o:
        b=brut(F[o["clients_deja_servis"][4][0]]); pc=(o.get("part_concernee") or J.get("part_concernee") or (1,1,1))[1]
        an=o["population"][1]*pc*J["part_servie"][1]
        if b: s.append((an>=b[0],f"{an:,.0f} clients servis dans l'année, contre {b[0]:,.0f} déjà servis en {b[1]:g} jours"))
    return s
C_TOUCHE="""Vous êtes analyste dans un fonds. Votre estimation est faite. Des FAITS NEUFS sont arrivés depuis. Pour chaque ÉLÉMENT de l'estimation (un jugement, ou un chiffre publié qu'elle emploie), dites quels faits neufs l'obligent à être revu : ceux qui MESURENT cet élément (même tôt, même en partie), qui le BORNENT, ou qui le contredisent. Un fait sur un autre sujet, une autre population ou un autre produit n'oblige à rien. Ne dites pas si l'élément change ni de combien : seulement s'il faut le rouvrir.
Répondez par un objet JSON : {"elements": [{"id": "E1", "faits": ["F12"], "pourquoi": "…"}]} ; un élément qu'aucun fait neuf ne touche porte "faits": []."""
async def touches(appel,question,elements,neufs,N=3):
    """élément → faits neufs qui obligent à le revoir, à la majorité de `N` lectures ; un élément que rien ne touche n'y est pas."""
    msg=f"QUESTION\n{question}\n\nÉLÉMENTS\n"+"\n".join(f"{i} — {x}" for i,x in elements.items())+"\n\nFAITS NEUFS\n"+"\n".join(f"{i} = {x}" for i,x in neufs.items())
    voix={}
    for r in await asyncio.gather(*(appel(C_TOUCHE,msg,0.2) for _ in range(N))):
        vus={x["id"]:fs for x in ((r.get("elements") or ()) if isinstance(r,dict) else ()) if isinstance(x,dict) and x.get("id") in elements and (fs:=[f for f in x.get("faits") or () if f in neufs])}
        for i,fs in vus.items(): voix.setdefault(i,[]).append(fs)
    return {i:sorted({f for fs in v for f in fs}) for i,v in voix.items() if len(v)>N//2}
def _vu(x): return list(x.cles) or [x.quoi]
async def reviser(appel,q,faits,choix,derniere,N=3):
    """Ce qui tient de la dernière estimation : (jugements gardés tels quels, modèle de la ligne ou rien s'il faut le remonter, ce qui est rouvert et par quels faits).
    Le code voit ce qui est neuf ; le modèle dit seulement ce que cela oblige à revoir (constaté le 2026-12-24 : prié de « garder sauf si un fait contredit », il gardait toujours)."""
    F={g.id:_vers(g) for g in faits if g.source!=C.CALCULE}
    neufs={i:x for i,x in F.items() if x.role!="contexte" and any(z not in derniere.vus for z in _vu(x))} if derniere.vus else {}
    if not neufs: return dict(derniere.jugements),choix,{}
    cases=[(g["gabarit"],c) for g in choix for c,x in g["cases"].items() if x.get("faits")]
    el={f"E{i}":k for i,k in enumerate([*derniere.jugements,*(f"case:{n}.{c}" for n,c in cases)],1)}
    def dit(k):
        n,_,x=k.removeprefix("case:").partition("."); d=DEF.get(n,{"cases":{},"jugements":{}})
        quoi=(d["cases"].get(x) or ("","",0))[1] if k.startswith("case:") else f"{CUMULES[n][2]}, évolution sur un an" if x==CUMULES.get(n,("",""))[1] else (d["jugements"].get(x) or ("",f"ajustement de « {x[8:]} » au périmètre voulu"))[1]
        v=derniere.jugements.get(k); return f"{'chiffre publié employé' if k.startswith('case:') else 'jugement'} : {quoi}"+(f" — vous aviez retenu {v[0]:.3g} / {v[1]:.3g} / {v[2]:.3g}" if v else "")
    t=await touches(appel,q.texte,{i:dit(k) for i,k in el.items()},{i:f"{_val(x)} {nom(x.dim)} — {x.quoi} — {x.origine}" for i,x in neufs.items()},N)
    touches_={el[i]:v for i,v in t.items()}
    return {k:v for k,v in derniere.jugements.items() if k not in touches_},(() if any(k.startswith("case:") for k in touches_) else choix),{k:[neufs[f].quoi for f in v] for k,v in touches_.items()}
async def juger(appel,question,n,o,F,milieu,N=5,precedent=None,tenus=None,appuis=None):
    tous_=a_juger(n,o); gardes={x:(*tenus[f"{n}.{x}"],[tenus[f"{n}.{x}"][1]],[(appuis or {}).get(f"{n}.{x}") or "gardé de la dernière estimation : aucun fait neuf ne le touche"]) for x in tous_ if tenus and f"{n}.{x}" in tenus}
    noms=[x for x in tous_ if x not in gardes]; rp=reperes(n,o,F,milieu)
    if not noms: return gardes,rp
    if gardes: rp.append("déjà retenus, à ne pas rejuger : "+" ; ".join(f"{x} = {v[1]:.3g}" for x,v in gardes.items()))
    if precedent:
        for x in noms:
            v=precedent.get(f"{n}.{x}")
            if v and x!="croissance_par_trimestre" and x not in CUMULES.get(n,())[:2]:
                rp.append(f"retenu pour l'année d'avant : {x} = {v[0]:.3g} / {v[1]:.3g} / {v[2]:.3g} ; dites ce qui change d'une année à l'autre, sinon gardez")
    def l(c,v): return f"- {c} : {md(v[0])} / {md(v[1])} / {md(v[2])} {nom(v[3])} — "+" ; ".join(F[f].quoi for f in v[4])+("" if v[5].get("ecart")=="identique" else f" [{v[5].get('ecart')} : {v[5].get('difference')}]")
    msg=(f"QUESTION\n{question}\n\nCALCUL ({n})\n"+"\n".join(l(c,v) for c,v in o.items() if not c.startswith("_"))+"\n\nREPÈRES CALCULÉS\n- "+"\n- ".join(rp)
         +"\n\nJUGEMENTS À DONNER\n"+"\n".join(f"- {x} ({quoi_juger(n,x,o)[0]}) : {quoi_juger(n,x,o)[1]}" for x in noms)
         +"\n\nAUTRES FAITS DU CARNET\n"+carnet_texte(F))
    tous={x:[] for x in noms}; dits={x:[] for x in noms}
    lots=await asyncio.gather(*(appel(C_JUGE,msg,0.3) for _ in range(N)))
    for rep in [*lots,None,None]:
        if all(len(v)>=N for v in tous.values()): break
        r=((rep if rep is not None else await appel(C_JUGE,msg,0.3)) or {}).get("jugements") or {}
        for x in noms:
            try: b,c,h=(float(r[x][k]) for k in("bas","central","haut"))
            except Exception: continue
            u=quoi_juger(n,x,o)[0]
            # un facteur de passage peut être certain (« 1 : même périmètre ») ; un jugement sur l'avenir a toujours une fourchette
            if not (b<=c<=h if x.startswith("passage_") or u=="ajout" else b<c<h) or (u=="part" and not(0<=b and h<=1)) or (u in("an","ratio") and b<=0) or (u=="ajout" and not(0<=b and h<=5)) or (u=="croissance" and not(-0.9<b and h<3)): continue
            tous[x].append((b,c,h)); dits[x].append(str(r[x].get("appui"))[:260])
    if any(not v for v in tous.values()): raise Non(f"{n} : jugement non rendu ({[k for k,v in tous.items() if not v]})")
    return gardes|{x:(*(st.median(z[i] for z in v) for i in range(3)),[z[1] for z in v],dits[x]) for x,v in tous.items()},rp

# Ce que seuls les comptes de la ligne disent, ou qui est à venir : jamais une recherche.
PAR_LES_COMPTES = ("ventes_recentes", "croissances_observees", "croissance_par_trimestre", "evolution_de_la_part")
FORMULES = {"prolonger_les_ventes": "ventes récentes × (1 + croissance par trimestre) ^ distance", "abonnes_prix": "clients × évolution × prix × évolution du prix",
            "clients_prix_duree": "clients possibles × part concernée × part servie × durée × prix net",
            "depense_des_clients": "budget des clients × (ventes récentes ÷ budget récent) × évolution de cette part",
            "suite_de_l_annee": "ventes de l'année d'avant × (1 + croissance de l'année)",
            "part_du_parent": "ventes publiées du parent × part × (1 + croissance de l'année)", "solde_du_parent": "ventes du parent − ses autres lignes",
            "clients_par_filtres": "clients possibles × profil × étape × accès × part servie × durée × prix net × (1 + reste du monde)"}


async def suite(appel,q,faits,avant,N,bornes=(),tenus=None,appuis=None):
    """`avant` : nos estimations des années précédentes, de la plus ancienne à la plus récente. Un calcul, ou Non."""
    F={g.id:_vers(g) for g in faits if g.source!=C.CALCULE}; n="suite_de_l_annee"
    milieu=date.fromisoformat(q.debut)+(date.fromisoformat(q.fin)-date.fromisoformat(q.debut))/2
    v=avant[-1]; F["AVANT"]=_T("AVANT","notre estimation de l'année d'avant",*v,{"$":1,"an":-1},"calculée par le code","ingredient","","",False,False)
    o={"ventes_annee_avant":(*v,{"$":1,"an":-1},["AVANT"],{"ecart":"identique","difference":""}),
       "_reperes":[f"nos estimations d'année en année : {' ; '.join(md(x[1]) for x in avant)}"]+([f"croissances d'une année sur l'autre, de la plus ancienne à la plus récente : {', '.join(f'{100*(b[1]/a[1]-1):+.0f} %' for a,b in zip(avant,avant[1:]))}"] if len(avant)>1 else [])
                  +["à long terme, aucune activité ne croît plus vite que l'économie mondiale, environ 4 à 6 % par an : la croissance de cette année est sur le chemin qui y mène"]
                  +[f"{b.nom} : {md(b.valeur)} ¤" for b in bornes]}
    J,rp=await juger(appel,q.texte,n,o,F,milieu,N,None,tenus,appuis)
    b,m,h,w,t=calculer(n,o,J)
    ts=[C.Grandeur(c,quoi_juger(n,c,o)[1],*t[c],(),unite="croissance",genre=C.JUGEMENT,origine=J[c][4][0] if J[c][4] else "") if c in J else
        C.Grandeur(c,"notre estimation de l'année d'avant",*t[c],(("$",1),("an",-1)),origine="calculée par le code") for c,_ in w]
    return C.Calcul(n,FORMULES[n],"calcul type",b,m,h,tuple(ts),tuple(w),tuple(rp)),{f"{n}.{c}":tuple(x[:3]) for c,x in J.items()}


def _marque(x): return f"{x.quoi} | {x.origine}"


def _memoriser(o, F):
    """Les cases remplies, chaque fait par ce qu'il dit : son numéro change quand le carnet s'enrichit."""
    out = []
    for g in (o.get("gabarits") or ()) if isinstance(o, dict) else ():
        if isinstance(g, dict) and g.get("utilisable") is not False:
            out.append({**g, "cases": {c: {**x, "faits": [_marque(F[f]) for f in x.get("faits") or () if f in F]} for c, x in (g.get("cases") or {}).items() if isinstance(x, dict)}})
    return tuple(out)


def _reprendre(choix, F):
    ids = {_marque(x): i for i, x in F.items()}
    return {"gabarits": [{**g, "cases": {c: {**x, "faits": [ids[m] for m in x["faits"] if m in ids]} for c, x in g["cases"].items()}} for g in choix]}


async def par_calculs_types(appel, q, faits, choix=(), precedent=None, tenus=None, appuis=None):
    """Remplir les cases (deux renvois au plus), juger à la médiane, calculer. Rend (calculs, motifs, manques, choix, jugements)."""
    r = K.referentiel()
    jeu, consigne = (PIC, C_CASES + C_PIC) if q.jeu == C.AU_PIC else (GAB, C_CASES)
    # L'année en cours est recalculée ici sur les comptes (`par_les_comptes`) : la montrer changerait le contexte réglé.
    F = {g.id: _vers(g) for g in faits if g.source != C.CALCULE}
    milieu = date.fromisoformat(q.debut) + (date.fromisoformat(q.fin) - date.fromisoformat(q.debut)) / 2
    gab = json.dumps({n: {"quand": v["quand"], "cases": {c: {"unite": x[0], "quoi": x[1], "obligatoire": x[2]} for c, x in v["cases"].items()}}
                      for n, v in jeu.items()}, ensure_ascii=False, indent=1)
    msg = f"QUESTION\n{q.texte}\n\nGABARITS\n{gab}\n\nCARNET\n{carnet_texte(F)}"
    motifs, manques, poses = [], [], {}
    o = None
    if choix:                              # le modèle de la ligne est monté : on le déroule ; un calcul que cette année interdit sort
        o = _reprendre(choix, F)
        for g in o["gabarits"]:
            try:
                n, x = poser(g, F, q.segment)
                a_la_fenetre(n, x, F, q)
                poses[n] = x
            except Non as exc:
                motifs.append(f"modèle de la ligne : {exc}")
    repris = bool(poses)
    if not repris:
        o = await appel(consigne, msg, 0.0)
    for essai in range(0 if repris else 3):
        refus, poses, manques = [], {}, []
        for g in (o.get("gabarits") or ()) if isinstance(o, dict) else ():
            if not isinstance(g, dict):
                continue
            if g.get("utilisable") is False:
                manques += [C.Manque(f"{g['gabarit']}.{x['case']}", str(x.get("chercher")), DEF[g["gabarit"]]["cases"][x["case"]][0], 0.5) for x in g.get("manque") or ()
                            if isinstance(x, dict) and x.get("chercher") and x.get("case") not in PAR_LES_COMPTES
                            and DEF.get(g.get("gabarit"), {"cases": {}})["cases"].get(x.get("case"), (0, 0, False))[2]][:1]
                continue
            try:
                if g.get("gabarit") not in jeu:
                    raise Non(f"gabarit inconnu {g.get('gabarit')!r}")
                n, x = poser(g, F, q.segment)
                a_la_fenetre(n, x, F, q)
                poses[n] = x
            except Non as exc:
                refus.append(str(exc))
        if not refus and not poses:
            refus = ["aucun gabarit retenu : au moins un doit servir, avec les faits les plus proches et leur écart de périmètre"]
        motifs += [f"essai {essai + 1}, code : {x}" for x in refus]
        if not refus or essai == 2:
            break
        o = await appel(consigne, msg + "\n\nVOTRE RÉPONSE\n" + json.dumps(o, ensure_ascii=False) + "\n\nREFUSÉ PAR LE CODE\n- " + "\n- ".join(refus)
                        + "\n\nCorrigez les cases, ou déclarez le gabarit non utilisable.", 0.0)
    ote = exclure(poses)
    if ote:
        motifs.append(f"{ote} retiré : un parc de clients est publié, ses seules arrivées ne font pas le chiffre d'affaires")
    for n, x in poses.items():
        par_les_comptes(n, x, F, milieu.year - 1)
    carnets = {n: enchainer(n, x, F, precedent, milieu.year) for n, x in poses.items()}
    rendus = await asyncio.gather(*(juger(appel, q.texte, n, x, carnets[n], milieu, int(r["jugements"]), precedent, tenus, appuis) for n, x in poses.items()), return_exceptions=True)
    calculs, juges = [], {}
    for (n, x), rendu in zip(poses.items(), rendus):
        if isinstance(rendu, Non):
            motifs.append(str(rendu))
            continue
        if isinstance(rendu, BaseException):
            raise rendu
        J, rp = rendu
        juges |= {f"{n}.{c}": tuple(v[:3]) for c, v in J.items()}
        if (z := cumul(n, J, x)) is not None:
            juges[_cle_cumul(n, milieu.year)] = z
        lo, m, hi, w, t = calculer(n, x, J)
        mauvais = [z for ok, z in implique(n, x, J, F) if not ok]
        if mauvais:
            motifs.append(f"{n} : {' ; '.join(mauvais)}")
            continue
        termes = []
        for c, _ in w:
            b, v, h = t[c]
            if c in J:
                termes.append(C.Grandeur(c, quoi_juger(n, c, x)[1], b, v, h, (), unite=quoi_juger(n, c, x)[0], genre=C.JUGEMENT, origine=J[c][4][0] if J[c][4] else ""))
            else:
                F_ = carnets[n]
                termes.append(C.Grandeur(c, " ; ".join(F_[f].quoi for f in x[c][4]), b, v, h, tuple(sorted(x[c][3].items())), origine=", ".join(x[c][4]),
                                          cles=tuple(dict.fromkeys(z for f in x[c][4] for z in F_[f].cles)), unite="ratio" if c == DEJA else ""))
        calculs.append(C.Calcul(n, FORMULES[n], "calcul type", lo, m, hi, tuple(termes), tuple(w), tuple(z for _, z in implique(n, x, J, F)) + tuple(rp)))
        manques += [C.Manque(f"{n}.{c}", quoi_juger(n, c, x)[1], quoi_juger(n, c, x)[0], p * (hi / lo - 1)) for c, p in w
                    if c in J and c not in PAR_LES_COMPTES and (p >= 0.25 or c in DEF[n]["cases"])]   # une case qu'un fait publié remplirait se cherche, même légère
    return calculs, motifs, list({z.besoin: z for z in sorted(manques, key=lambda z: z.poids)}.values())[::-1], (tuple(choix) if repris else _memoriser(o, F)), juges
