import asyncio,json,os,re,sys
sys.path[:0]=["/app","/app/tools","/proto"]
import prototype_enquete as P, banc_carnet as B, gabarits as G
from datetime import date
from app.modules.recueil import contrat as R
async def main():
    m=R.modele_reel(R.outils_reels(clef_moteur=""),clef_modele=os.environ["DEEPINFRA_API_KEY"]); tot=[0.]
    async def appel(c,msg,t=0.):
        o,d=await m.completer(modele=P.MODELE,consigne=c,message=msg,temperature=t,max_jetons=16000); tot[0]+=d.modeles_usd; return o
    for nom,(q,F) in B.cas().items():
        mil=date.fromisoformat(re.search(r"son milieu est le (\S+?)[. ]",q)[1].rstrip("."))
        for p in range(int(sys.argv[1])):
            print(f"\n===== {nom} passage {p+1}"); res=[]
            msg=f"QUESTION\n{q}\n\nGABARITS\n{json.dumps({k:{'quand':v['quand'],'cases':{c:{'unite':x[0],'quoi':x[1],'obligatoire':x[2]} for c,x in v['cases'].items()}} for k,v in G.GAB.items()},ensure_ascii=False,indent=1)}\n\nCARNET\n{P.carnet_texte(F)}"
            o=await appel(G.C_CASES,msg); poses={}
            for essai in range(3):
                rf=[]
                for g in o.get("gabarits") or []:
                    if g.get("utilisable") is False:
                        if essai==0: print("   non utilisable :",g.get("gabarit"),json.dumps(g.get("manque"),ensure_ascii=False)[:260])
                        continue
                    try:
                        n,x=G.poser(g,F,P); poses[n]=(x,g)
                    except G.Non as e: rf.append(str(e))
                if not rf or essai==2: break
                print("   refus:"," | ".join(rf)[:300]); o=await appel(G.C_CASES,msg+"\n\nVOTRE RÉPONSE\n"+json.dumps(o,ensure_ascii=False)+"\n\nREFUSÉ PAR LE CODE\n- "+"\n- ".join(rf)+"\n\nCorrigez les cases, ou retirez le gabarit s'il ne peut pas servir.")
            for n,(x,g) in poses.items():
                try: J,rp=await G.juger(appel,q,n,x,F,P,mil)
                except G.Non as e: print("  ",e); continue
                b,c,h,w,t=G.calculer(n,x,J); im=G.implique(n,x,J,F); ok=all(z[0] for z in im)
                print(f"  ▶ {n} : {P.md(b)} / {P.md(c)} / {P.md(h)}{'' if ok else '  REFUSÉ'}")
                for k,z in w: print(f"      {k} {'jugement '+str([round(y,3) for y in J[k][3]]) if k in J else 'faits '+','.join(x[k][4])+' ['+str(x[k][5].get('ecart'))+' '+str(x[k][5].get('difference') or '')[:120]+']'} {P.md(t[k][0])}/{P.md(t[k][1])}/{P.md(t[k][2])} [{100*z:.0f} %]"+(f" — {J[k][4][0][:200]}" if k in J else ""))
                for a,z in im: print("      implique :",z)
                if ok: res.append((b,c,h))
                if g.get("manque"): print("      manque :",json.dumps(g["manque"],ensure_ascii=False)[:300])
            if res: print("  ⇒ RETENU :"," / ".join(P.md(z) for z in G.concilier(res)))
    print(f"\ncoût {tot[0]:.4f} $")
asyncio.run(main())
