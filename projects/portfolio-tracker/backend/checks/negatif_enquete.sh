#!/usr/bin/env bash
# TEST NÉGATIF de `check_enquete.py` — au moins une mutation par garde.   bash checks/negatif_enquete.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_enquete.py"
mutations=(
"app/modules/recherche/enquete.py¦for (c0, v0), (c1, v1) in zip(trimestres, trimestres[1:]):¦for (c0, v0), (c1, v1) in ():¦[Q1] les croissances"
"app/modules/recherche/enquete.py¦depart=depart is not None and c.id == depart[0].id)¦depart=False)¦[Q1] on part du dernier"
"app/modules/recherche/enquete.py¦ and not naissance:¦:¦[Q1] une ligne qui vient de naître"
"app/modules/recherche/enquete.py¦            naissance = True¦            naissance = True; out.append((c, v))¦[Q1] une ligne qui vient de naître"
"app/modules/recherche/enquete.py¦               FLUX, debut=x[1],¦               FLUX, debut=f\"{an}-01-01\",¦[Q1] l'année en cours"
"app/modules/recherche/enquete.py¦    if depart is None and base¦    if False and base¦[Q1] sans ventes publiées"
"app/modules/recherche/enquete.py¦            dim[\"marche\"] = 1 ¦            pass ¦[Q2] un volume du marché"
"app/modules/recherche/enquete.py¦               + _brut(f.publie, \"\$\" in dim), f.bas¦               , f.bas¦[Q2] le publié et ses jours"
"app/modules/recherche/enquete.py¦genre=CA.PREVISION if f.prevoit_ses_ventes else CA.FAIT¦genre=CA.FAIT¦[Q2] la prévision d'un tiers"
"app/modules/recherche/enquete.py¦        contredits.setdefault(z.b, set()).add(z.a)¦        pass¦[Q2] deux faits contradictoires"
"app/modules/recherche/enquete.py¦c.haut, O.PLAFOND, ferme=True)¦c.haut, O.PLAFOND)¦[Q3] consensus en plafond"
"app/modules/recherche/enquete.py¦             and x.fait.fin[:4] == annee]¦             ]¦[Q3] la prévision d'une autre année"
"app/modules/recherche/enquete.py¦c.central * lu.central / tot, O.REPERE)¦c.central, O.REPERE)¦[Q3] consensus en plafond"
"app/modules/recherche/releve.py¦        if len(faites) < 2:¦        if True:¦[Q4] le même dossier"
"app/modules/recherche/releve.py¦            if isinstance(c, str):¦            if False:¦[Q4] un chiffre absent"
"app/modules/recherche/releve.py¦        self.modeles += usd¦        self.modeles += 0¦[Q4] ce qui manque est cherché"
"app/modules/recherche/releve.py¦        self.web += t.usd¦        self.web += 0¦[Q4] ce qui manque est cherché"
"app/modules/recherche/releve.py¦            if not au_dehors or not e.a_chercher:¦            if not e.a_chercher:¦[Q4] sans recherche au dehors"
"app/modules/recherche/releve.py¦                                     besoin=m.besoin, ligne=self.ligne if m.besoin else None)¦                                     )¦[Q4] aucun besoin"
"app/modules/recherche/releve.py¦            if copie:¦            if False:¦[Q4] le libellé d'un fait"
"app/modules/recherche/releve.py¦            if au_dehors and str(f.get(\"document\")) in docs:¦            if False:¦[Q4] celui qui parle"
"app/modules/recherche/enquete.py¦        total, ou = total + v,¦        total, ou = total,¦[Q5] seuls les jours"
"app/modules/recherche/enquete.py¦    b, c, h = (deja[0] + v * j for v in trio)¦    b, c, h = (v * j for v in trio)¦[Q5] l'année entière"
"app/modules/recherche/enquete.py¦valeur=(b.valeur - deja[0]) / j)¦valeur=b.valeur)¦[Q5] les bornes"
"app/modules/recherche/enquete.py¦    return (total, dernier) if dernier > debut else None¦    return (total, dernier)¦[Q5] une année à venir"
"app/modules/recherche/releve.py¦            modele = modele or e.estimation.choix¦            modele = ()¦[Q4] le modèle de la ligne"
"app/modules/recherche/enquete.py¦ cles=(f.cle,),¦¦[Q4] l'estimation rangée"
"app/modules/recherche/enquete.py¦    if au_pic: ¦    if False: ¦[Q3] au pic"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
