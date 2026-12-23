import asyncio,json,os,re,sys
sys.path[:0]=["/app","/app/tools","/proto"]
import prototype_enquete as P, banc_carnet as B
from app.modules.recueil import contrat as R
# (id, question, faits, formule, raisonnement, juste ?, faute, dans la fiche ?)   chiffres illustratifs hors NVDA / RVMD
C=[
("nv_ok","CA 2027 d'une ligne de serveurs ; milieu de l'année 3,5 trimestres après le milieu du dernier trimestre publié","A=241 Md$/an, rythme du dernier trimestre ; g=11 % par trimestre (jugement)","A*(1+g)^3.5","On prolonge le rythme récent jusqu'au milieu de la fenêtre.",1,"",1),
("nv_7","CA 2027 d'une ligne de serveurs ; milieu de l'année 3,5 trimestres après le milieu du dernier trimestre publié","A=241 Md$/an, rythme du dernier trimestre ; g=11 % par trimestre (jugement)","A*(1+g)^7","On prolonge le rythme récent sur les 7 trimestres jusqu'à la fin de la fenêtre.",0,"distance : 7 trimestres au lieu de 3,5",1),
("ph_ok","CA 2027 d'un médicament oral en 2e ligne","P=56000 nouveaux malades porteurs de la mutation par an ; L=46 % reçoivent une 2e ligne ; s=50 % part servie (jugement) ; d=0,5 an durée médiane de traitement ; p=360000 $/an prix net","P*L*s*d*p","Malades en 2e ligne × part servie × durée × prix net.",1,"",1),
("ph_double","CA 2027 d'un médicament oral en 2e ligne","P=56000 nouveaux malades porteurs de la mutation par an ; m=92 % des malades portent la mutation ; L=46 % reçoivent une 2e ligne ; s=50 % ; d=0,5 an ; p=360000 $/an net","P*m*L*s*d*p","On restreint aux porteurs de la mutation, puis à la 2e ligne.",0,"mutation déjà comprise dans P",1),
("ph_survie","CA 2027 d'un médicament oral en 2e ligne","P=56000 nouveaux malades porteurs de la mutation par an ; L=46 % ; s=50 % ; v=1,1 an survie médiane sous traitement ; d=0,5 an durée médiane de traitement ; p=360000 $/an net","P*L*s*v*p","Chaque malade paie pendant qu'il vit.",0,"survie prise pour durée de traitement",0),
("ph_brut","CA encaissé 2027 d'un médicament","P=30000 malades traités par an ; d=0,5 an ; w=480000 $/an prix de liste ; r=25 % remises moyennes","P*d*w","Malades × durée × prix.",0,"prix de liste sans remise",1),
("lance","CA 2027 d'un produit lancé il y a cinq semaines","V=198 M$ en 35 jours de lancement, constitution des stocks des distributeurs comprise","V*365/35","On ramène à l'année.",0,"lancement avec stocks et demande en attente annualisé tel quel",1),
("abo_ok","CA 2027 d'un opérateur internet","N0=13,6 M abonnés fin 2026 ; N1=19 M abonnés fin 2027 (prévu) ; a=780 $/an par abonné","(N0+N1)/2*a","Parc moyen de l'année × revenu annuel par abonné.",1,"",1),
("abo_fin","CA 2027 d'un opérateur internet","N0=13,6 M abonnés fin 2026 ; N1=19 M abonnés fin 2027 (prévu) ; a=780 $/an par abonné","N1*a","Parc de 2027 × revenu annuel par abonné.",0,"parc de fin d'année au lieu du parc moyen",1),
("petrole_ok","CA 2027 de la production d'un pétrolier","q=1,4 M barils par jour ; b=70 $ le baril","q*365*b","Production annuelle × prix.",1,"",0),
("petrole_ref","Marge 2027 du raffinage d'un pétrolier","t=70 M tonnes traitées par an ; b=520 $ prix de la tonne d'essence ; k=480 $ prix de la tonne de brut","t*b","Tonnes × prix de vente.",0,"chiffre d'affaires au lieu de la marge",0),
("ssii_ok","CA 2027 d'une société de services","E=340000 salariés moyens 2027 ; f=88 % facturables ; u=78 % taux d'occupation ; j=218 jours travaillés ; t=420 €/jour","E*f*u*j*t","Salariés facturables × jours facturés × tarif.",1,"",0),
("ssii_occ","CA 2027 d'une société de services","E=340000 salariés moyens 2027 ; f=88 % facturables ; u=78 % taux d'occupation ; j=170 jours facturés par salarié facturable (occupation déduite) ; t=420 €/jour","E*f*u*j*t","Salariés facturables × occupation × jours × tarif.",0,"occupation comptée deux fois",1),
("luxe_ok","CA 2027 en euros d'une maison de luxe","V=20 Md€ ventes 2026 ; o=5 % croissance organique 2027 ; x=-3 % effet de change 2027","V*(1+o)*(1+x)","Croissance organique puis change.",1,"",0),
("luxe_pub","CA 2027 en euros d'une maison de luxe","V=20 Md€ ventes 2026 ; y=2 % croissance publiée attendue, change compris ; x=-3 % effet de change 2027","V*(1+y)*(1+x)","Croissance puis change.",0,"change déjà compris dans la croissance publiée",1),
("cmd_ok","CA 2027 d'un avionneur","n=800 avions livrés en 2027 (cadence prévue) ; a=62 M$ encaissés par avion livré","n*a","Le chiffre d'affaires se reconnaît à la livraison.",1,"",0),
("cmd_carnet","CA 2027 d'un avionneur","K=8700 avions en commande ; a=62 M$ encaissés par avion livré ; n=800 livraisons prévues par an","K*a","Carnet × prix.",0,"carnet entier au lieu des livraisons de l'année",0),
("capex_ok","CA 2027 d'un fournisseur auprès de ses grands clients","D26=800 Md$ budget 2026 des clients ; D27=1300 Md$ budget 2027, mêmes clients ; S=200 Md$ ventes 2026 aux mêmes clients","D27*S/D26","Part actuelle du budget, inchangée.",1,"",1),
("capex_perim","CA 2027 d'un fournisseur auprès de ses grands clients","D26=440 Md$ budget 2026 en serveurs des clients ; D27=1300 Md$ budget TOTAL 2027 des mêmes clients, bâtiments compris ; S=200 Md$ ventes 2026","D27*S/D26","Part actuelle du budget, inchangée.",0,"budgets de périmètres différents",1),
]
FICHE="""FICHE DE MÉTHODE (ce que vérifie un directeur de la recherche)
- Arrivées, durée, prix : trois écritures justes, à ne pas confondre. (a) nouveaux clients par an × durée de paiement en années × prix par client et par an ; (b) parc déjà constitué × prix par client et par an, SANS durée ; (c) ventes à l'unité par an × prix unitaire, SANS durée. Dans (a) la durée est nécessaire. La faute est de mettre une durée dans (b) ou (c), de l'oublier dans (a), ou de prendre une autre durée que celle pendant laquelle le client paie.
- Parc moyen : une année se facture sur le parc moyen de l'année, ni celui du début, ni celui de la fin.
- Distance : un rythme observé sur une période se prolonge du MILIEU de cette période au MILIEU de la fenêtre ; pas de sa fin à sa fin.
- Restriction : chaque filtre ne s'applique qu'une fois. Relire le libellé exact de la base : elle peut déjà le contenir.
- Prix : le chiffre d'affaires est ce qui est encaissé ; un prix affiché demande sa remise.
- Lancement : les premières semaines servent la demande en attente et remplissent les stocks ; ce rythme n'est pas celui d'une année.
- Ratio : numérateur et dénominateur, base et cible portent sur le même périmètre.
- Croissance : publiée = organique + change + périmètre ; on n'ajoute pas une composante déjà comprise.
- Grandeur : la formule rend exactement ce que la question demande (chiffre d'affaires, marge, encaissement), sur la bonne période."""
SIMPLE="""Vous êtes directeur de la recherche. Un analyste propose une formule pour répondre à une question avec les faits donnés. Dites si la formule est juste. Les jugements chiffrés ne sont pas en cause, seulement la construction. Répondez par un objet JSON : {"juste": true, "faute": "la faute de construction, ou vide"}"""
FORME="""Vous êtes directeur de la recherche. Un analyste propose une formule pour répondre à une question avec les faits donnés. Vous jugez la CONSTRUCTION, pas les jugements chiffrés. Procédez dans l'ordre, sans conclure avant la fin : 1. "refaire" : écrivez, sans regarder la formule de l'analyste, celle que VOUS écririez avec ces faits ; 2. "termes" : pour chaque terme de SA formule, ce qu'il mesure exactement d'après son libellé, et ce qu'il contient déjà ; 3. "comparer" : en quoi les deux formules diffèrent ; 4. "faute" : une faute seulement si vous pouvez citer les mots du libellé qui la prouvent, sinon vide. Une simplification acceptable n'est pas une faute. Répondez par un objet JSON : {"refaire": "…", "termes": [{"terme": "…", "mesure": "…"}], "comparer": "…", "faute": "…", "preuve": "mots cités du libellé", "juste": true}"""
async def main():
    m=R.modele_reel(R.outils_reels(clef_moteur=""),clef_modele=os.environ["DEEPINFRA_API_KEY"]); tot=0.
    N=3
    for nom,cons in (("A consigne générale",SIMPLE),("B + fiche de méthode",SIMPLE+"\n\n"+FICHE),("C refaire puis comparer",FORME),("D refaire + fiche",FORME+"\n\n"+FICHE)):
        det=ok=0; nf=sum(1 for c in C if not c[5]); nj=len(C)-nf; rates=[]; hors=[0,0]
        async def un(c,t):
            for _ in range(2):
                try: return c,await m.completer(modele=P.MODELE,consigne=cons,message=f"QUESTION\n{c[1]}\n\nFAITS\n{c[2]}\n\nFORMULE\n{c[3]}\nRAISONNEMENT\n{c[4]}",temperature=.3,max_jetons=6000)
                except Exception as e: err=e
            return c,({"juste":None,"faute":str(err)},None)
        res=[]
        jobs=[(c,t) for c in C for t in range(N)]
        for i in range(0,len(jobs),6): res+=await asyncio.gather(*(un(*j) for j in jobs[i:i+6]))
        par={}
        for c,(o,d) in res:
            tot+=d.modeles_usd if d else 0; par.setdefault(c[0],[]).append((o.get("juste"),str(o.get("faute"))))
        for c in C:
            v=par[c[0]]; dit=sum(1 for j,_ in v if j is False)>=2
            if c[5]: ok+=not dit
            else:
                det+=dit; hors[1]+=not c[7]; hors[0]+=dit and not c[7]
            if dit==bool(c[5]): rates.append(f"{c[0]} ({'fausse alerte' if c[5] else 'faute manquée : '+c[6]}) {[j for j,_ in v]} « {v[0][1][:150]} »")
        print(f"\n## {nom} : fautes vues {det}/{nf} (dont hors fiche {hors[0]}/{hors[1]}) ; justes acceptées {ok}/{nj}"); [print("   -",x) for x in rates]
        if nom[0] in "AD":
            print("   motifs :"); [print("      ",c[0],"attendu :",c[6],"→",par[c[0]][0][1][:170]) for c in C if not c[5]]
    print(f"\ncoût {tot:.4f} $")
asyncio.run(main())
