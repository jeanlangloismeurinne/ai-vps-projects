"""Faut-il chiffrer cette ligne à part ? (`carte.decoupages`, `connaissance.dates`, geste `decouper`). Hors ligne ; `negatif_decoupages.sh`.

  [D1] la date écrite en tête d'un document que sa source ne date pas
  [D2] ce qui est montré : les parts et leur base, avec les lignes qui nomment la partie ; ni document ancien, ni répétition
  [D3] ce qui est lu : chaque chiffre retrouvé dans son passage ; une croissance en mots donne un intervalle
  [D4] le conseil : poids publié, croissance différente, effet sur le total ; un seul axe par activité ; ce qui n'a pas de ventes publiées se tient en bloc
  [D5] le geste : les sous-lignes refaites, la ligne garde sa clé   [D6] relever, ranger, relire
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
from app.modules.carte import contrat as C  # noqa: E402
from app.modules.carte import decoupages as D  # noqa: E402
from app.modules.comptes import contrat as m4  # noqa: E402
from app.modules.connaissance import contrat as K  # noqa: E402

B = Bilan()


def chk(f, nom):
    try:
        ok, dit = bool(f()), ""
    except Exception as exc:  # noqa: BLE001
        ok, dit = False, f" — {type(exc).__name__}: {exc}"
    B.check(ok, nom + dit)


run = asyncio.run
AU = "2026-12-24"
chk(lambda: K.date_ecrite(["Rueil (France), October 16, 2026 – results"], au_plus=AU) == "2026-10-16" and K.date_ecrite(["Paris, le 30 juillet 2026"], au_plus=AU) == "2026-07-30"
    and K.date_ecrite(["Apr. 3rd, 2026"], au_plus=AU) == "2026-04-03", "[D1] en anglais et en français")
chk(lambda: K.date_ecrite(["Next release: February 26, 2027", "Issued 30 April 2026"], au_plus=AU) == "2026-04-30" and K.date_ecrite(["In 2026, February"], au_plus=AU) == ""
    and K.date_ecrite(["x"] * 80 + ["May 7, 2026"], au_plus=AU) == "" and K.date_ecrite(["February 31, 2026"], au_plus=AU) == "", "[D1] une date à venir, incomplète, impossible ou loin de la tête n'en est pas une")

# ── [D2] ──
RAPPORT = ["Annual report", "March 27, 2026", *["prose"] * 80, "Labs end market", "Demand is strong.", "End market exposure", "30%", "of 2025 orders", *["prose"] * 30, "Employees up 4% in the year"]
chk(lambda: D.fenetres(RAPPORT) and any("Labs end market" in RAPPORT[a:b] and "30%" in RAPPORT[a:b] for a, b in D.fenetres(RAPPORT)) and not any("Employees up 4% in the year" in RAPPORT[a:b] for a, b in D.fenetres(RAPPORT)),
    "[D2] une part et sa base, avec le titre qui nomme la partie ; un pourcentage sans base n'est pas montré")
DOCS = {"a": ({"genre": "comptes", "publie_le": "", "adresse": "https://ex.test/a"}, RAPPORT), "b": ({"genre": "communique", "publie_le": "2026-10-16", "adresse": "https://ex.test/b"}, ["October 16, 2026", "Systems (35% of Q3 revenues) grew +22% organic in the third quarter"]),
        "c": ({"genre": "communique", "publie_le": "2026-04-16", "adresse": "https://ex.test/c"}, ["Systems (35% of Q3 revenues) grew +22% organic in the third quarter", "Labs (20% of Q1 revenues) and others in the same quarter"]),
        "v": ({"genre": "comptes", "publie_le": "2024-03-01", "adresse": "https://ex.test/v"}, ["Labs were 99% of 2023 orders in this very old document"])}


async def _lues(depot, e): return {(k, "l"): m for k, (m, _) in DOCS.items()}
async def _lignes(depot, e, l): return DOCS[e][1]
vrais = K.lectures_lues, K.lire_lignes
K.lectures_lues, K.lire_lignes = _lues, _lignes
ps = run(D.passages(None, emetteur="X", fiche=None, le=AU))
tout = "\n".join(p["texte"] for p in ps)
chk(lambda: [p["le"] for p in ps][0] == "2026-10-16" and "2026-03-27" in {p["le"] for p in ps} and "of 2025 orders" in tout, "[D2] du plus récent au plus ancien, un document sans date de source compris")
chk(lambda: "99%" not in tout and tout.count("Systems (35%") == 1 and "Labs (20%" in tout, "[D2] ni document de plus d'un an, ni la même phrase deux fois")

# ── [D3] ──
P = [{"id": "P1", "le": "2026-10-16", "adresse": "https://ex.test/b", "texte": "Systems (35% of Q3 revenues) grew +22% organic.\nProducts (48% of Q3 revenues) grew +17% organic.\nServices (17% of Q3 revenues) grew +7% organic.\nled by Labs up triple-digit"},
     {"id": "P2", "le": "2026-03-27", "adresse": "https://ex.test/a", "texte": "Labs & Networks end market\nexposure\n30%\nof 2025 orders\nHomes end market\n70%\nof 2025 orders"}]


def part(nom, p=None, base="ventes", ph=None, cr=None, ph2=None, de="ventes", ou="P1", ou2="P1"):
    return {"nom": nom, "part": p, "base": base, "periode": "x", "passage": ou, "phrase": ph, "croissance": cr, "croissance_de": de, "passage_croissance": ou2, "phrase_croissance": ph2}


MODELE_EC = {"axe": "modèle économique", "perimetre": "societe", "parties": [part("Systems", "35%", ph="Systems (35% of Q3 revenues)", cr="+22%", ph2="grew +22% organic"), part("Products", "48%", ph="Products (48% of Q3 revenues)", cr="+17%", ph2="grew +17% organic"),
                                                                            part("Services", "17%", ph="Services (17% of Q3 revenues)", cr="+7%", ph2="grew +7% organic")]}
MARCHES = [{"axe": "marchés finaux", "perimetre": "societe", "parties": [part("Labs", cr="up triple-digit", ph2="led by Labs up triple-digit", de="demande")]},
           {"axe": "marché final", "perimetre": "societe", "parties": [part("Labs & Networks", "30%", "commandes", "30% of 2025 orders", ou="P2"), part("Homes", "70%", "commandes", "70% of 2025 orders", ou="P2")]}]
ds = D.lire({"decoupages": [MODELE_EC, *MARCHES]}, P)
ax = {d["axe"]: {p["nom"]: p for p in d["parties"]} for d in ds}
chk(lambda: len(ds) == 2 and ax["modèle économique"]["Systems"]["part"] == .35 and ax["modèle économique"]["Systems"]["pieces"][0]["adresse"] == "https://ex.test/b", "[D3] chaque chiffre avec sa phrase et son document")
chk(lambda: (ax["marchés finaux"]["Labs & Networks"]["part"], ax["marchés finaux"]["Labs & Networks"]["croissance"], ax["marchés finaux"]["Labs & Networks"]["croissance_de"]) == (.3, "up triple-digit", "demande") and len(ax["marchés finaux"]) == 2,
    "[D3] une partie dite croître ici et peser là n'en fait qu'une")
ensemble_ = D.lire({"decoupages": [{**MARCHES[0], "parties": [*MARCHES[0]["parties"], *MARCHES[1]["parties"]]}]}, P)
chk(lambda: [(p["nom"], p["part"], p["croissance"]) for p in ensemble_[0]["parties"]] == [("Labs & Networks", .3, "up triple-digit"), ("Homes", .7, "")], "[D3] de même quand la réponse donne les deux noms dans la même liste")
faux = D.lire({"decoupages": [{"axe": "x", "perimetre": "societe", "parties": [part("Systems", "45%", ph="Systems (35% of Q3 revenues)"), part("Products", "48%", ph="Products are 48%"), part("Inventée", "10%", ph="10%")]}]}, P)
chk(lambda: [(p["nom"], p["part"]) for p in faux[0]["parties"]] == [("Systems", None), ("Products", None)], "[D3] un chiffre ou une phrase que le passage n'écrit pas est retiré, un nom inventé aussi")
chk(lambda: D.lire({"decoupages": "x"}, P) == [] and D.lire(None, P) == [] and D.lire({"decoupages": [{"axe": "x", "parties": [3, part("Systems")]}]}, P) == [], "[D3] une réponse mal formée, ou d'une seule partie : rien")
chk(lambda: D.croissance("+22% organic") == (.22, .22) and D.croissance("down 5%") == (-.05, -.05) and D.croissance("up triple-digit")[0] == 1. and D.croissance("down low-single digit") == (-.03, -.01)
    and D.croissance("strong demand") is None, "[D3] en chiffres un nombre, en mots un intervalle, sinon rien")

# ── [D4] ──
FY = "FY2025-12-31"


def cel(membre, v, parent="", periode=FY):
    return m4.CelluleVentilee(axe="secteurs", ligne="chiffre_affaires", membre=membre, libelle=membre.split(":")[1], periode=periode, valeur=v, origine="publie", parent=parent, concept="c", document="d", depot="d")


def comptes(*cs, total=100e9):
    return m4.Comptes(emetteur="X", etat="reconstitues", famille=m4.Famille(id="g", libelle="g", a_un_gabarit=True, auteur="s", motif="f"), document="d",
                      cases=(m4.Case(ligne="chiffre_affaires", periode=FY, etat="depose", valeur=total, origines=()),), ventilation=m4.Ventilation(statut="ventilee", axes=("secteurs",), cellules=tuple(cs), decoupages=(), raccords=()))


def metier(nom, seg=(), sous=(), statut=C.METIER_VENDU):
    return C.Metier(nom=nom, statut=statut, origine=C.DE_LA_SYNTHESE, decoupage=C.PAR_SOUS_MARCHES if sous else C.EN_BLOC, segments=tuple(seg), sous_marches=tuple(C.SousMarche(x) for x in sous))


def carte(*ms):
    return C.Carte(emetteur="X", elements=(), listes=(), refus=(), signaux=(), statut_lecture=C.LUE, raison="", passages=1, documents=1, comptes_document="d", version_referentiel="f", modele="s", le=AU, metiers=ms)


GRANDE, PETITE, HORS = metier("Energy", ("n:energy",), ("Systems", "Products", "Services")), metier("Automation", ("n:auto",), ("Gamme A", "Gamme B")), metier("Cooling", statut=C.CANDIDAT)
CC, CO_ = carte(GRANDE, PETITE, HORS), comptes(cel("n:energy", 83e9), cel("n:auto", 17e9))


def avis(c=CC, d=ds, co=CO_):
    return D.conseiller(c, c.arbre(), d, co)


VIDE = {"axes": [], "choisi": "", "gestes": [], "conseil": "", "pourquoi": ""}
try:
    o = avis()
    E, A = o["activites"]
except Exception as exc:  # noqa: BLE001 — un conseil qui lève rougit ses contrôles, il ne tue pas le script
    print("    (conseil impossible :", type(exc).__name__, exc, ")")
    o, E, A = {"ensemble": 0., "retraits": []}, VIDE, VIDE


def partie(nom):
    return next((p for a in E["axes"] for p in a["parties"] if p["nom"] == nom), {"conseil": "", "raison": "", "montant": 0., "fourchette": None, "a_declarer": False})


labs = partie("Labs & Networks")
chk(lambda: abs(o["ensemble"] - (.35 * .22 + .48 * .17 + .17 * .07)) < 1e-9 and E["choisi"] == "marchés finaux" and E["gestes"] == [{"genre": "decouper", "ligne": ["energy", ""], "vers": None, "noms": ["Labs & Networks", "Reste de Energy"]}],
    "[D4] l'axe dont les parties croissent le plus différemment l'emporte ; le reste se tient par différence")
chk(lambda: labs["conseil"] == "a_part" and labs["montant"] == 30e9 and labs["fourchette"] == [13e9, 30e9] and labs["a_declarer"] and "demande" in labs["raison"] and "en mots" in labs["raison"],
    "[D4] une part de tout le groupe : ce qui revient à l'activité tient dans une fourchette ; la demande n'est pas la vente")
homes, prod = partie("Homes"), partie("Products")
chk(lambda: homes["conseil"] == "fondre" and "rien ne dit" in homes["raison"] and prod["conseil"] == "fondre" and "à peu près" in prod["raison"], "[D4] un poids sans croissance connue, ou une croissance d'ensemble : dans le reste")
chk(lambda: A["conseil"] == "bloc" and A["gestes"][0]["noms"] == [] and "inventer" in A["pourquoi"] and all(p["conseil"] != "a_part" for x in A["axes"] for p in x["parties"] if p["fourchette"] and p["fourchette"][0] <= 0),
    "[D4] des sous-lignes sans une vente publiée : en bloc ; un axe du groupe ne se loge pas où rien ne le prouve")
chk(lambda: [r["nom"] for r in o["retraits"]] == ["Cooling"] and avis(co=comptes(cel("n:energy", 60e9), cel("n:auto", 17e9)))["retraits"] == [], "[D4] un métier de trop quand les activités publiées font tout ; pas quand il en manque")
leger = D.lire({"decoupages": [MODELE_EC, {"axe": "m", "perimetre": "societe", "parties": [part("Labs", "5%", ph="5% of sales", cr="up triple-digit", ph2="up triple-digit"), part("Homes", "95%", ph="95% of sales")]}]},
               [{**P[0], "texte": P[0]["texte"] + "\nLabs 5% of sales Homes 95% of sales"}])
chk(lambda: next(p for a in avis(d=leger)["activites"][0]["axes"] for p in a["parties"] if p["nom"] == "Labs")["conseil"] == "fondre", "[D4] trop légère pour changer le total")
pub = comptes(cel("n:energy", 83e9), cel("n:auto", 17e9), cel("n:Compute", 50e9, "n:energy", "cumul du 2026-01-01 au 2026-06-30"), cel("n:Edge", 33e9, "n:energy", "cumul du 2026-01-01 au 2026-06-30"))
chk(lambda: (avis(co=pub)["activites"][0]["conseil"], avis(co=pub)["activites"][0]["gestes"]) == ("garder", []) and avis(carte(metier("Energy", ("n:energy",)), PETITE), co=pub)["activites"][0]["gestes"][0]["noms"] == ["Compute", "Edge"],
    "[D4] des ventes publiées en montant l'emportent sur toute part ; une activité en bloc y gagne ses sous-lignes")
chk(lambda: avis(co=None)["activites"] == [] and "ne publient pas" in avis(co=None)["pourquoi"], "[D4] sans ventes par activité : rien à conseiller, et c'est dit")
deja = carte(metier("Energy", ("n:energy",), ("Labs & Networks", "Reste de Energy")), metier("Automation", ("n:auto",)))
chk(lambda: all(a["gestes"] == [] for a in avis(deja)["activites"]), "[D4] une carte qui suit déjà le conseil n'a plus rien à corriger")

# ── [D5] ──
G = C.Geste(C.DECOUPER, ("energy", ""), None, ("Labs", "Reste"))
apres, sorts = CC.rejouer((G, C.Geste(C.DECOUPER, ("automation", ""))))
chk(lambda: [(r.nom, r.niveau) for r in apres] == [("Energy", 0), ("Labs", 1), ("Reste", 1), ("Automation", 0), ("Cooling", 0)] and apres[0].cle == ("energy", "") and apres[1].cle == ("energy", "labs"), "[D5] les sous-lignes refaites, la ligne garde sa clé ; sans nom, en bloc")
chk(lambda: [CC.rejouer((g,))[1][0].sort for g in (C.Geste(C.DECOUPER, ("energy", ""), None, ("Seule",)), C.Geste(C.DECOUPER, ("energy", ""), None, ("A", "a")), C.Geste(C.DECOUPER, ("energy", ""), None, ("Systems", "Products", "Services")))]
    == [C.CONFLIT, C.CONFLIT, C.DEJA_ACQUIS], "[D5] une seule sous-ligne, ou deux du même nom : refusé ; déjà fait : dit")


# ── [D6] ──
class Modele:
    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        self.message = message
        return {"decoupages": []}, N(total_usd=.002)


async def parcours():
    depot, m = C.DepotMemoire(), Modele()
    from app.modules.carte import rangement as RG
    rangee = N(empreinte="e" * 64, carte=CC)

    async def der(d, e): return rangee
    vraie, RG.derniere = RG.derniere, der
    try:
        avant = await C.conseil_de_decoupage(depot, "X", CO_)
        kw = {"connaissance": None, "fiche": N(raison_sociale="Société X"), "modele": m, "le": AU}
        K.documents_non_admis = _aucun
        refus = ""
        try:
            await C.demander_les_decoupages(depot, "X", carte="autre", **kw)
        except C.ValidationRefusee as exc:
            refus = str(exc)
        await C.demander_les_decoupages(depot, "X", carte="e" * 64, **kw)
        return avant, refus, await C.conseil_de_decoupage(depot, "X", CO_), m.message, await depot.decoupages("X")
    finally:
        RG.derniere = vraie


async def _aucun(depot, *, emetteur, fiche): return []
av, refus, apres_, msg, rang = run(parcours())
chk(lambda: av["le"] == "" and av["activites"] == [] and "refaite" in refus and len(rang) == 1, "[D6] rien sans votre demande ; refusé si la carte a changé")
chk(lambda: apres_["le"] == AU and apres_["usd"] == .002 and apres_["documents"] == 3 and "Société X" in msg and "of 2025 orders" in msg and len(apres_["activites"]) == 2, "[D6] la lecture rangée, le conseil refait de la carte et des comptes d'aujourd'hui")
K.lectures_lues, K.lire_lignes = vrais
sys.exit(B.summary())
