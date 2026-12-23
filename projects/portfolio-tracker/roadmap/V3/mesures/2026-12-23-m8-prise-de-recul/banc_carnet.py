import asyncio, json, os, re, sys
sys.path[:0]=["/app","/app/tools"]
import prototype_enquete as P
from app.modules.recueil import contrat as R
INV={v:dict(k) for k,v in P.CANONIQUE.items()}
def nb(x):
    m=re.match(r"([-\d.,e+]+)\s*(Md|M)?",x.strip()); return float(m[1].replace(",",""))*{"Md":1e9,"M":1e6,None:1}[m[2]]
def carnet(fichiers, exclus=()):
    F={}
    for f in fichiers:
        s=open(f"/proto/{f}.txt").read()
        for part in s.split("## 3. Carnet final\n")[1:]:
            for l in part.split("\n## 4.")[0].split("\n"):
                m=re.match(r"F\d+ = ([-\d.,e+]+(?: M?d?)?)(?: \(soit [^)]*\))? ?(sans unité|\$/unité/an|\$/unité|\$/an|unités/an|unités|\$|an)(?: \(de (.+?) à (.+?)\))?( \[MÊME[^\]]*\])? — (.*)",l)
                if not m: continue
                v=nb(m[1]); d=INV[m[2]]; txt=m[6]
                if any(re.search(e,txt) for e in exclus) or (m[2]=="an" and v>100): continue
                lo,hi=(nb(m[3].split("(")[0]),nb(m[4].split("(")[0])) if m[3] else (v,v)
                if m[2]=="$" and re.search(r"[Cc]apex 202|Dépenses mondiales",txt): d={"$":1,"an":-1}; txt+=" (montant d'une année)"
                if any(abs(x.central-v)<=3e-3*abs(v) and x.dim==d for x in F.values()): continue
                i=f"F{len(F)+1}"; q,_,o=txt.rpartition(" — ")
                F[i]=P.Terme(i,q or txt,min(lo,hi),v,max(lo,hi),d,o,role="meme_grandeur" if m[5] else "ingredient")
    return F
def cas():
    c={}
    for nom,fs,ex in (("RVMD",["rvmd2","rvmd3"],("sur 273 jours","sur 9 mois","Royalt|royalt","Comptes clients|clients représentant|inventaire|Coût des ventes|Trésorerie|Déficit|Stock|opérationnelles GAAP|rémunération|R&D","792","Evercore|Obligations|Effectif|SG&A|Perte nette")),("NVDA",["nvda2","nvda3"],("Rachats",))):
        c[nom]=(re.search(r"QUESTION : (.*)",open(f"/proto/{fs[-1]}.txt").read())[1],carnet(fs,ex))
    return c
