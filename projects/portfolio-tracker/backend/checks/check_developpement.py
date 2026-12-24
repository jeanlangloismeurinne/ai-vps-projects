"""Les lignes pas encore vendues (`recherche.developpement`, étape 4). Hors ligne, sur le classeur réel de RVMD ; `negatif_developpement.sh`.

  [D1] calendrier et probabilité : médiane, cohérence des dates, majorité, bornes ; une preuve est une phrase du document
  [D2] les ventes au pic se demandent « supposé approuvé », à l'année du pic
  [D3] un chiffre isolé d'un graphique ne se rattache pas ; une unité mal orthographiée se lit ; « 55,000 » n'est pas « 55 000 milliers »
  [D4] ranger, relire à part des hypothèses de société, accepter
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _estimation_jouee as J  # noqa: E402
from app.modules.carnet import contrat as CN  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.classeur import rangement as KR  # noqa: E402
from app.modules.recherche import contrat as C  # noqa: E402
from app.modules.recherche import developpement as DV  # noqa: E402
from app.modules.recherche import enquete as Q  # noqa: E402
from app.modules.recherche import releve as RV  # noqa: E402

B, E, LE = Bilan(), J.E, J.LE


def run(co): return asyncio.run(co)


def chk(f, label):
    try:
        ok = bool(f())
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        ok = False
    return B.check(ok, label)


KRV = J.classeur("RVMD")
LS = DV.lignes(KRV)
BREVET = "The latest of our patents covering the product are currently expected to expire in 2045."
TXT = {"D1": f"Intro.\n{BREVET}\nSuite."}


def rep(lan=2029, pic=2034, exc=2044, p=.6, phrase=BREVET, n=None):
    def t(c, d=1): return {"bas": c - d, "central": c, "haut": c + d}
    return {"lignes": [{"id": f"P{i}", "lancement": t(lan), "pic": t(pic), "exclusivite": t(exc), "probabilite": t(p, .1), "preuves": {"exclusivite": {"document": "D1", "phrase": phrase}},
                        "raisonnement": {"lancement": f"vers {lan}"}} for i in range(1, (n or len(LS)) + 1)]}


cs, m = DV.retenir(LS, [rep(lan=x) for x in (2028, 2029, 2029, 2030, 2031)], TXT, annee=2026)
chk(lambda: len(LS) >= 4 and m == () and cs[0].valeurs["annee_de_lancement"] == (2028, 2029, 2030) and cs[0].appuis["annee_de_lancement"] == "vers 2029", "[D1] la médiane, et la réponse la plus proche d'elle parle pour elle")
chk(lambda: cs[0].preuves["fin_d_exclusivite"][1] == BREVET and DV.retenir(LS, [rep(phrase="A sentence that nobody wrote in there.")] * 5, TXT, annee=2026)[0][0].preuves == {}, "[D1] une preuve est une phrase du document, sinon elle ne compte pas")
chk(lambda: len(DV.retenir(LS, [rep(lan=2036)] * 5, TXT, annee=2026)[1]) == len(LS), "[D1] un lancement après son pic est refusé")
chk(lambda: len(DV.retenir(LS, [rep(p=.95)] * 5, TXT, annee=2026)[1]) == len(LS) and len(DV.retenir(LS, [rep(lan=2025)] * 5, TXT, annee=2026)[1]) == len(LS), "[D1] ni certitude, ni lancement passé")
chk(lambda: len(DV.retenir(LS, [rep(), rep(), None, {}, {"lignes": 3}], TXT, annee=2026)[1]) == len(LS), "[D1] deux réponses sur cinq ne font pas une majorité")
qs = Q.question(KRV, LS[0].cle, "2034-12-31", raison_sociale="X", le=LE, suppose_approuve=True)
chk(lambda: "SUPPOSEZ-le approuvé" in qs.texte and "SUPPOSEZ" not in Q.question(KRV, LS[0].cle, "2034-12-31", raison_sociale="X", le=LE).texte and qs.fin == "2034-12-31", "[D2] la probabilité reste hors des ventes au pic")

# Copié du réel : le schéma de RVMD, et la diapositive de NVDA (2026-12-23).
RV1 = ["~ 55,0001", "(de novo or recurrent)", "~ 41,000", "New Metastatic PDAC Patients Per Year in U.S.", "Typical cytotoxic", "chemotherapy"]
NV1 = ["$60.1B", "Q3 FY26 Q3 FY27", "Hyperscale", "$16.1B", "$47.5B", "Q3 FY26 Q3 FY27"]
chk(lambda: RV.chiffre_indecidable(RV1, "~ 41,000 New Metastatic PDAC Patients Per Year in U.S.", "41,000") and RV.chiffre_indecidable(NV1, "Hyperscale $16.1B $47.5B", "47.5"), "[D3] un chiffre seul parmi d'autres chiffres seuls : étiquette indécidable")
chk(lambda: not RV.chiffre_indecidable(["Q3'26 net product revenue", "$198M", "strong start for patients"], "Q3'26 net product revenue $198M", "198")
    and not RV.chiffre_indecidable(["Hyperscale 60.1 48.7 35.1 23% 71%", "ACIE 47.5 40.3"], "Hyperscale 60.1 48.7 35.1 23% 71%", "60.1")
    and not RV.chiffre_indecidable(["12", "About 55,000 patients are diagnosed.", "13"], "About 55,000 patients are diagnosed.", "55,000"), "[D3] un chiffre seul sans voisin, une ligne de tableau, une phrase : permis")
U = RV._Passage._unite
chk(lambda: (U("pourcent", "pourcent"), U("$/unite/mois", "unite"), U("unite/an", "unite"), U("€", "unite"), U("pourcent", "unite")) == ("part", "$/unité/mois", "unités/an", "€", "pourcent"), "[D3] une unité mal orthographiée se lit, une unité inconnue reste refusée")

DOC = ["About 55,000 patients are diagnosed each year.", *RV1]


class Doc:
    async def lignes(self, d): return DOC
    async def citer(self, x, **kw):
        self.ech = x["echelle"]
        return 0.0, C.Piece(document="dos", extrait=x["phrase"], rang="societe", date="2026-11-04", cabinet="", periode="")


async def noter(phrase, ecrit, ech):
    m_, cn_ = Doc(), CN.DepotMemoire()
    p = RV._Passage(KRV, E, LS[0].cle, "2034", "X", m_, cn_, LE, 1.0, True)
    d = C.DocumentMontre(id="D1", empreinte="dos", lecteur="l", genre="g", publie_le="2026-11-04", adresse="https://ex.test/d", lignes=4, caracteres=9)
    n, r = await p.noter({"faits": [{"quoi": "malades", "perimetre": "États-Unis", "statut": "realise", "portee": "monde", "lignes": [], "unite": "unites/an", "nature": "a_une_date", "document": "D1",
                                     "phrase": phrase, "ecrit": ecrit, "echelle": ech}]}, {"D1": d}, None)
    return n, r, [x["contenu"].get("central") for x in await cn_.notes(E)]


chk(lambda: run(noter(DOC[0], "55,000", "millier")) == (1, [], [55000.0]), "[D3] « 55,000 patients » est écrit en entier")
chk(lambda: (r := run(noter("~ 41,000 New Metastatic PDAC Patients Per Year in U.S.", "41,000", "unite")))[0] == 0 and "étiquette" in r[1][0], "[D3] le fait d'un graphique mêlé n'entre pas au carnet")

# [D4]
f = J.fait()
t = N(id="population", central=41000.0, cles=(f.cle,))
pic = N(trio=(3e9, 4.7e9, 6e9), colonne="2034", signaux=(), estimation=N(retenus=(N(formule="clients × prix", termes=(t,)),)))
DEV = RV.Developpement(cs, {LS[0].cle: pic}, (), "Taux de succès 38 %", .1)
d, cn = C.depot_des_hypotheses(), CN.DepotMemoire()
rf = run(CN.noter(cn, f))
n1 = run(C.ranger_developpement(d, KRV, DEV, emetteur=E, le=LE))
h = run(C.hypotheses(d, cn, KRV, E, genre="developpement"))
chk(lambda: n1 == 1 and h.etat == "en_vigueur" and run(C.hypotheses(d, cn, KRV, E)) is None and h.contenu["taux_de_base"].startswith("Taux"), "[D4] rangé à part des hypothèses de société")
depot = K.DepotMemoire()
rg = run(KR.ranger(depot, KRV, le=LE, carte_rang=1, carte_empreinte="a" * 64, corrections=0))
try:
    run(C.accepter_estimation(h, classeurs=depot, vue=K.VueClasseur(E, rangee=rg, a_jour=True), classeur=rg.cle, auteur="gerant", le=LE))
except Exception as exc:  # noqa: BLE001
    print("    (accord impossible :", type(exc).__name__, exc, ")")
kr = K.retenir(KRV, [i.geste for i in K.gestes_en_vigueur(run(K.journal(depot, E)))])[0]
chk(lambda: kr.case(LS[0].cle, "ventes_au_pic", "").central == 4.7e9 and kr.case(LS[0].cle, "annee_de_lancement", "").central == 2029 and not [c for c in kr.commande if c.ligne == LS[0].cle], "[D4] accepté, le classeur n'a plus rien à commander pour cette ligne")
run(CN.rayer(cn, E, rang=rf, motif="mauvaise étiquette", auteur="gerant", le=LE))
chk(lambda: run(C.hypotheses(d, cn, KRV, E, genre="developpement")).etat == "perimee", "[D4] un fait rayé périme les ventes au pic")
sys.exit(B.summary())
