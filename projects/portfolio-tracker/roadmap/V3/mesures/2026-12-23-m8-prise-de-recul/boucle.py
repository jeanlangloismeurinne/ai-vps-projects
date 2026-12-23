import asyncio,json,os,re,sys
sys.path[:0]=["/app","/app/tools","/proto"]
import importlib.util
src=open("/proto/evalue.py").read().split("async def main():")[0]; exec(src)
EVAL=SIMPLE+' Une faute se prouve : citez dans "preuve" les mots du libellé ou de la question qui la montrent. Si l\'analyste a raison, dites-le. Le CODE a déjà vérifié les unités et ramené durées et rythmes à l\'année : ne contestez jamais les unités. Un jugement chiffré, même discutable, n\'est pas une faute.'+"\n\n"+FICHE
async def main():
    m=R.modele_reel(R.outils_reels(clef_moteur=""),clef_modele=os.environ["DEEPINFRA_API_KEY"]); tot=[0.]
    async def appel(c,x,t=0.,k=16000):
        for i in range(2):
            try: o,d=await m.completer(modele=P.MODELE,consigne=c,message=x,temperature=t,max_jetons=k); tot[0]+=d.modeles_usd; return o
            except Exception as e: err=e
        return {}
    print("### Motifs de la version avec fiche")
    fx=[c for c in C if not c[5]]
    js=[]
    for i in range(0,len(C),7):
        js+=zip(C[i:i+7],await asyncio.gather(*(appel(EVAL,f"QUESTION\n{c[1]}\n\nFAITS\n{c[2]}\n\nFORMULE\n{c[3]}\nRAISONNEMENT\n{c[4]}",.3,6000) for c in C[i:i+7])))
    for c,o in js: print(f"  {'OK ' if o.get('juste') is bool(c[5]) else 'NON'} {c[0]} | {c[6] or 'juste'} | {str(o.get('faute'))[:210]}")
    cible={"$":1,"an":-1}; U=", ".join(P.UNITES)
    async def passe(fiche,nom,q,F,p):
            if 1:
                out=[]; print=lambda *z: out.append(" ".join(map(str,z)))
                x0=f"QUESTION\n{q}\n\nCARNET\n{P.carnet_texte(F)}"; cons=P.C_CHEMIN.replace("{unites}",U)+("\n\n"+FICHE if fiche else ""); x=x0; hist=[]; der=None
                for e in range(5):
                    o=await appel(cons,x,.2); bs,rf=P.lire_chemins(o,F,cible)
                    if rf and not bs: x=x0+"\n\nVOTRE RÉPONSE\n"+json.dumps(o,ensure_ascii=False)+"\n\nREFUSÉ PAR LE CODE\n- "+"\n- ".join(rf)+"\n\nRendez l'objet entier, corrigé."; hist.append("code"); continue
                    der=(bs,o)
                    if not fiche: break
                    fautes=[]
                    for b,t,brut in bs:
                        f=f"QUESTION\n{q}\n\nFAITS ET JUGEMENTS\n"+"\n".join(f"{k} = {P.md(v.central)} {P.nom_dim(v.dim)} — {v.quoi}" for k,v in t.items())+f"\n\nFORMULE\n{b.formule}\nUNITÉS VÉRIFIÉES PAR LE CODE : "+" × ".join(f"{k} [{P.nom_dim(v.dim)}]" for k,v in t.items())+f" → $/an\nRAISONNEMENT\n{brut.get('raisonnement')}"
                        vs=await asyncio.gather(*(appel(EVAL,f,.3,6000) for _ in range(3)))
                        non=[v for v in vs if v.get("juste") is False]
                        if len(non)>=2: fautes.append(f"{b.nom} : "+" / ".join(str(v.get("faute"))[:300]+" (preuve : "+str(v.get("preuve"))[:120]+")" for v in non))
                    if not fautes: hist.append("accepté"); break
                    hist.append("faute: "+fautes[0][:200]); x=x0+"\n\nVOTRE RÉPONSE\n"+json.dumps(o,ensure_ascii=False)+"\n\nFAUTES DE CONSTRUCTION RELEVÉES PAR LE DIRECTEUR DE LA RECHERCHE\n- "+"\n- ".join(fautes)+"\n\nRendez l'objet entier, corrigé."
                print(f"\n== {nom} {'fiche+évaluateur' if fiche else 'libre, sans rien'} #{p+1} : "+(" ; ".join(f"[{b.nom[:50]}] {P.md(b.central)} = {b.formule}" for b,_,_ in der[0]) if der else "RIEN"))
                for h in hist: print("     ",h)
                if der:
                    for b,t,_ in der[0]: print("     ",", ".join(f"{k}={P.md(v.central)} {v.quoi[:60]}" for k,v in t.items())[:420])
                return "\n".join(out)
    import builtins
    cs=B.cas()
    for nom,(q,F) in cs.items():
        for r_ in await asyncio.gather(*(passe(True,nom,q,F,p) for p in range(4))): builtins.print(r_,flush=True)
    print(f"\ncoût {tot[0]:.4f} $")
asyncio.run(main())
