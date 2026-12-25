"""Ce que l'enquête (M8) garde sous elle : son référentiel, son périmètre, les documents qu'elle montre, qui répond d'un chiffre, et les ordres de grandeur.
Hors ligne ; `negatif_recherche.sh`. L'enquête elle-même : `check_enquete.py`, `check_developpement.py`, `check_hypotheses.py`, `check_page.py`, `check_fond.py`.

  [L1] le référentiel se valide ; un seuil absurde est refusé
  [L2] le périmètre : par poids jusqu'à 90 % ; une part non publiée vient avec ses sœurs ; coûts, société et plateformes toujours ; le réel (NVDA, RVMD)
  [L3] une ligne de coût suit une pente, sauf historique cassé ou débat de la carte
  [L9] la chemise du dossier (entière, ordonnée, omis nommés) et la citation d'un chiffre
  [L11] au dehors : ce qui se montre, et le rang de chaque source décidé par le code
  [L19] le module « ordres de grandeur »
"""
from __future__ import annotations

import asyncio
import copy
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
from app.modules.chef_de_dossier.contrat import Depense  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.classeur import serialisation as KS  # noqa: E402
from app.modules.connaissance import contrat as M3  # noqa: E402
from app.modules.emetteurs import contrat as EM  # noqa: E402
from app.modules.ordres import contrat as OG  # noqa: E402
from app.modules.recherche import coeur as RC  # noqa: E402
from app.modules.recherche import contrat as R  # noqa: E402
from app.modules.recherche import dehors as RDH  # noqa: E402
from app.modules.recherche import dossier as RD  # noqa: E402
from app.modules.recueil import contrat as M2  # noqa: E402

B, REF, LE = Bilan(), R.referentiel(), "2026-12-22"
FIX = BACKEND / "checks" / "fixtures" / "recherche"


def chk(f, label):
    try:
        ok = bool(f())
    except Exception as exc:  # noqa: BLE001 — un assert qui lève est un échec nommé, jamais la mort du script
        print(f"    (levée : {type(exc).__name__} {exc})")
        ok = False
    return B.check(ok, label)


def run(co):
    try:
        return asyncio.run(co)
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        return None


def refuse(chg):
    r = copy.deepcopy(REF)
    chg(r)
    try:
        RC.valider(r)
        return False
    except R.ReferentielInvalide:
        return True


# ── [L1] ────────────────────────────────────────────────────────────────────────────────────────────
chk(lambda: REF["version"] == "2.0.0", "[L1] le référentiel se charge et se valide")
for quoi, chg in (("couverture nulle", lambda r: r["perimetre"].update(couverture=0)), ("aucun jugement en tête", lambda r: r["synthese"].update(moteurs=0)),
                  ("cassure ≤ 1", lambda r: r["pente"].update(cassure=1)), ("pente vers une variable étrangère", lambda r: r["pente"]["methodes"].update(part_du_chiffre_affaires="ventes_au_pic")),
                  ("genre de document en double", lambda r: r["dossier"]["genres"].append(r["dossier"]["genres"][0])), ("échelle sans mot", lambda r: r["dossier"]["mots_d_echelle"].pop("million")),
                  ("rang de source inconnu", lambda r: r["dehors"]["rang_par_critere"].update(x="societe")), ("borne d'une variable inconnue", lambda r: r["societe"]["bornes"].update(inconnue=[0, 1])),
                  ("un travail plus cher que la société", lambda r: r["fond"].update(plafond_d_un_travail=5)), ("une section absente", lambda r: r.pop("fond"))):
    chk(lambda: refuse(chg), f"[L1] refusé : {quoi}")


# ── [L2] ────────────────────────────────────────────────────────────────────────────────────────────
def ligne(cle, genre=K.REVENU, statut="vendu", mid="marche_et_part", parent=None):
    m = K.referentiel()["methodes"][mid]
    return K.Ligne(cle=cle, nom=cle[1] or cle[0], niveau=1, parent=parent, genre=genre, statut=statut,
                   methodes=(K.Methode(id=mid, libelle=mid, moteurs=tuple(m.get("moteurs", ())), formule=""),))


GRAND, PETIT, BX, BY, EPS, EPS2 = ("alpha", "grand"), ("alpha", "petit"), ("beta", "x"), ("beta", "y"), ("epsilon", ""), ("epsilon", "bis")
GAMMA, PLAT, CV = ("gamma", ""), ("plat", "#plateformes"), ("#couts", "cout_des_ventes")
LIGNES = (ligne(GRAND), ligne(PETIT), ligne(("beta", "")), ligne(BX, parent=("beta", "")), ligne(BY, parent=("beta", "")), ligne(EPS), ligne(EPS2),
          ligne(GAMMA, statut="en_developpement", mid="lancement_et_pic"), ligne(PLAT, statut="plateforme"), ligne(CV, K.COUT, ""))


def cmd(cle, var, poids, au_plus=False, debats=()): return K.Commande(ligne=cle, variable=var, colonnes=("A1",), poids=poids, au_plus=au_plus, debats=debats)


COMMANDE = (cmd(GRAND, "ventes", .5), cmd(PETIT, "ventes", .25), cmd(BX, "ventes", .1, True), cmd(BY, "ventes", .1, True), cmd(EPS, "ventes", .08), cmd(EPS2, "ventes", .05),
            cmd(EPS2, "croissance", .05, debats=("prix",)), cmd(CV, "part_du_chiffre_affaires", .3), cmd(GAMMA, "ventes_au_pic", None), cmd(PLAT, "depense", None))
COLS = (K.Colonne("T1", K.TRIMESTRE, "2026-01-01", "2026-03-31", "T1"), K.Colonne("A1", K.PROJECTION, "2026-01-01", "2026-12-31", "A1"))


def classeur(**chg):
    return K.Classeur(**{**dict(emetteur="Fictive", etat=K.ETABLI, colonnes=COLS, lignes=LIGNES, cases=(), raccords=(), contraintes=(), ponts=(), suivis=(), commande=COMMANDE, ecartes=(), signaux=(),
                                raison="", carte="0" * 16, comptes="0" * 16, specialite="", version_referentiel="t"), **chg})


PER = R.perimetre(classeur())
dans = [(tuple(c.ligne), c.variable) for c in PER.dans]
chk(lambda: {(GRAND, "ventes"), (PETIT, "ventes"), (BX, "ventes"), (BY, "ventes"), (EPS, "ventes")} <= set(dans) and (EPS2, "ventes") in {(tuple(c.ligne), c.variable) for c in PER.hors} and abs(PER.couverture - .93) < 1e-9,
    "[L2] par poids jusqu'à 90 % ; une part non publiée vient avec ses sœurs, comptée une fois")
chk(lambda: (EPS2, "croissance") in dans and "débat" in PER.motifs[(EPS2, "croissance")], "[L2] une hypothèse touchée par un débat entre quel que soit son poids")
chk(lambda: (CV, "part_du_chiffre_affaires") in dans and (PLAT, "depense") in dans, "[L2] coûts, société et plateformes toujours")
chk(lambda: [tuple(c.ligne) for c in PER.en_attente] == [GAMMA], "[L2] une ligne pas encore vendue a son propre chemin")
chk(lambda: [c.poids or 0 for c in PER.dans] == sorted((c.poids or 0 for c in PER.dans), reverse=True), "[L2] trié par poids décroissant")


def reel(nom): return KS.depuis_dict(K.Classeur, json.loads((FIX / nom).read_text(encoding="utf-8"))["classeur"])


NV, RV = reel("classeur_NVDA_2480.json"), reel("classeur_RVMD_2595.json")
pn, pr = R.perimetre(NV), R.perimetre(RV)
chk(lambda: {tuple(c.ligne) for c in pn.dans if NV.ligne(tuple(c.ligne)).genre == K.REVENU} == {("data center", "hyperscale"), ("data center", "acie")} and abs(pn.couverture - .929) < .001
    and any(tuple(c.ligne)[0] == "edge computing" for c in pn.hors), "[L2] NVDA : Hyperscale et ACIE, 92,9 % des ventes ; Edge hors")
chk(lambda: ("daraxonrasib", "pdac 2l") in {tuple(c.ligne) for c in pr.dans} and len({tuple(c.ligne) for c in pr.en_attente}) >= 4, "[L2] RVMD : la ligne vendue dedans, les produits à venir en attente")

# ── [L3] ────────────────────────────────────────────────────────────────────────────────────────────
def couts(*vs, debats=()):
    cs = tuple(K.Case(CV, "part_du_chiffre_affaires", f"FY{i}", K.CALCULE, v, v, v, ({"d": 1},), "x") for i, v in enumerate(vs))
    return classeur(cases=cs, commande=(cmd(CV, "part_du_chiffre_affaires", .3, debats=debats),))


chk(lambda: RC.calendrier_propre(couts(.25, .28), CV, "part_du_chiffre_affaires", REF) == "" and "cassure" in RC.calendrier_propre(couts(.19, .40), CV, "part_du_chiffre_affaires", REF), "[L3] un historique cassé n'a pas de pente")
chk(lambda: "débat" in RC.calendrier_propre(couts(.25, .28, debats=("mémoire",)), CV, "part_du_chiffre_affaires", REF), "[L3] une ligne débattue non plus")

# ── [L9] ────────────────────────────────────────────────────────────────────────────────────────────
LECTEUR = json.loads((BACKEND / "app/modules/connaissance/referentiel.json").read_text())["lecteur"]["version"]
DOC_A = ["Quarterly Report", "Revenue for the quarter was $260.0 million.", "According to Gartner, the market was $3.2 billion in 2026.", "Our cost of revenue was 41.5% of revenue.", "The unit grew to 45.2 this year."]


def lecture(emp, genre, publie, lignes, adresse=""):
    return ({"empreinte": emp, "emetteur": "Fictive", "genre": genre, "lecteur": LECTEUR, "statut": "lue", "nb_lignes": len(lignes), "raison": "", "detail": "", "adresse": adresse or f"https://ex.test/{emp}",
             "publie_le": publie, "faits_au": publie, "lue_le": LE}, lignes)


async def dossier(**kw):
    d = M3.DepotMemoire()
    for x in (lecture("doc-a", "comptes_intermediaires", "2026-11-05", DOC_A), lecture("doc-b", "comptes_intermediaires", "2026-08-05", ["Older"]), lecture("doc-c", "annonces_importantes", "2026-10-01", ["Press"]),
              lecture("doc-d", "derniers_comptes_annuels", "2026-02-25", ["Annual"] + ["Long section."] * 30), lecture("doc-x", "page_inconnue", "2026-12-01", ["No genre."])):
        await d.ranger_lecture(*x)
    return d, await R.chemise(d, emetteur="Fictive", **kw)


D9, CH = run(dossier()) or (None, None)
chk(lambda: [x.empreinte for x in CH.documents] == ["doc-c", "doc-a", "doc-d", "doc-b"], "[L9] le dernier document de chaque genre d'abord, puis les plus anciens ; un genre hors liste n'est pas lu")
chk(lambda: "L2: Revenue for the quarter was $260.0 million." in CH.texte and "=== D2 · comptes_intermediaires" in CH.texte and CH.texte.count("Long section.") == 30, "[L9] entiers, lignes numérotées")
petit = copy.deepcopy(REF)
petit["dossier"]["caracteres_max"] = 700
CHP = (run(dossier(referentiel_=petit)) or (None, None))[1]


async def sans_date():
    d = M3.DepotMemoire()
    for x in (lecture("doc-n", "annonces_importantes", "", ["Next release: February 26, 2099", "Rueil, October 16, 2026"]), lecture("doc-o", "annonces_importantes", "2026-10-01", ["Issued November 9, 2026"]),
              lecture("doc-p", "annonces_importantes", "", ["No date here"])):
        await d.ranger_lecture(*x)
    return [(x.empreinte, x.publie_le) for x in (await R.chemise(d, emetteur="Fictive")).documents]
chk(lambda: asyncio.run(sans_date()) == [("doc-n", "2026-10-16"), ("doc-o", "2026-10-01"), ("doc-p", "")], "[L9] un document que son site ne date pas prend la date qu'il écrit en tête, et sa place ; celle de la source prime")
chk(lambda: any(e == "doc-d" and "plafond" in m for e, _, m in CHP.omis) and "doc-b" in {x.empreinte for x in CHP.documents}, "[L9] au-delà du plafond : omis en entier, nommé, jamais coupé")


def cite(phrase, ecrit, echelle, unite="$", doc="D2", cabinet=""):
    docs = {x.id: x for x in CH.documents}
    return run(RD._citation(D9, {"document": doc, "phrase": phrase, "ecrit": ecrit, "echelle": echelle}, unite=unite, docs=docs, r=REF, emetteur="Fictive", auteur="t", le=LE, periode="", rang="", cabinet=cabinet,
                            date_du_cabinet="", rangeur=RD.rangeur_du_dossier()))


c1 = cite(DOC_A[1], "260.0", "million")
chk(lambda: c1[0] == 260e6 and c1[1].extrait == DOC_A[1] and c1[1].rang == R.SOCIETE and c1[1].date == "2026-11-05", "[L9] la valeur est calculée par le code, la phrase gardée mot pour mot ; la société répond de son document")
chk(lambda: (x := cite(DOC_A[2], "3.2", "milliard", cabinet="Gartner"))[1].rang == R.CABINET_CITE and x[1].cabinet == "Gartner" and cite(DOC_A[2], "3.2", "milliard", cabinet="IDC")[1].rang == R.SOCIETE, "[L9] un cabinet compte s'il est nommé dans la phrase")
for quoi, mot, a in (("un chiffre absent de la phrase", "n'est pas écrit", (DOC_A[1], "999", "million")), ("une paraphrase", "refusée par la base", ("Quarter revenue was $260.0 million.", "260.0", "million")),
                     ("un pourcentage lu en dollars", "incompatible", (DOC_A[3], "41.5", "pourcent")), ("un document non montré", "non montré", (DOC_A[1], "260.0", "million", "$", "D9")),
                     ("une échelle que la phrase n'écrit pas", "n'écrit pas l'échelle", (DOC_A[4], "45.2", "milliard")), ("une échelle inconnue", "hors de la liste", (DOC_A[1], "260.0", "douzaine"))):
    chk(lambda: isinstance(x := cite(*a), str) and mot in x, f"[L9] refusé : {quoi}")

# ── [L11] ───────────────────────────────────────────────────────────────────────────────────────────
NEWS, TIERS, OWN = ["According to IDC, the market will reach $5.0 billion in 2026."], ["We estimate the market at $6.0 billion."], ["Fictive expects sales of $2.0 billion."]
DOCS = {"news-1": ("chiffres_de_marche", "https://news.test/widgets", "2026-11-01", NEWS), "ir-tiers": ("chiffres_de_marche", "https://ir.autre.test/pr", "2026-10-01", TIERS),
        "blog": ("chiffres_de_marche", "https://inconnu.test/x", "2026-10-15", ["The market will be $9.0 billion."]), "own-1": ("chiffres_de_marche", "https://fictive.test/news/1", "2026-09-01", OWN),
        "dup-1": ("annonces_importantes", "https://fictive.test/news/2", "2026-08-01", ["Already there."]), "non-lu": ("chiffres_de_marche", "https://news.test/pas-lu", "2026-11-02", [])}
DEM = R.DemandeAuDehors(genre="chiffres_de_marche", sujet="alpha widget market size", depuis="2025-06-22")


def rapporte(e):
    genre, adr, publie, _ = DOCS[e]
    return M2.Document(empreinte=e, emetteur="Fictive", genre=genre, provenance=M2.Provenance(adaptateur="web", adresse=adr, publie_le=publie), type_media="text/html", taille=10,
                       qualification=M2.Qualification(admise=True, niveau="B", motif=""), collecte_le=LE)


async def dehors(ref=None):
    d, ed = M3.DepotMemoire(), EM.DepotMemoire()
    for e, (genre, adr, publie, ls) in DOCS.items():
        if ls:
            await d.ranger_lecture(*lecture(e, genre, publie, ls, adr))
    await EM.etablir_fiche(ed, "Fictive", raison_sociale="Fictive Corp", auteur=EM.UTILISATEUR, motif="ouverture", le=LE, lieux=[("site", "fictive.test")])
    await EM.admettre_source(ed, source="news.test", portee=EM.PORTEE_GENERALE, natures=["interpretation"], niveau="B", auteur=EM.UTILISATEUR, motif="presse admise", le=LE)
    await EM.admettre_pages_investisseurs(ed, ["https://ir.autre.test/pr"], le=LE)
    f = await EM.lire_fiche(ed, "Fictive")
    rec = M2.Recueil(emetteur="Fictive", reponses=(M2.Reponse(demande=DEM.demande("Fictive"), documents=tuple(rapporte(e) for e in DOCS), indisponibilite=None, depense=Depense(), collecte_le=LE),))
    return f, await RDH.chemise(d, [DEM], rec, emetteur="Fictive", fiche_emetteur=f, ref=ref)


F11, (CD, PAR) = run(dehors()) or (None, (None, None))
chk(lambda: [x.empreinte for x in CD.documents] == ["news-1", "ir-tiers", "own-1"] and list(PAR.values()) == [("D1", "D2", "D3")], "[L11] les documents rapportés, dans l'ordre")
omis = {e: m for e, _, m in (CD.omis if CD else ())}
chk(lambda: "source non admise" in omis["blog"] and "déjà au dossier" in omis["dup-1"] and "pas encore lu" in omis["non-lu"], "[L11] ce qui ne se montre pas est nommé : source non admise, déjà au dossier, pas encore lu")
bas = copy.deepcopy(REF)
bas["dehors"]["caracteres_max"] = 200
chk(lambda: any("plafond" in m for _, _, m in run(dehors(bas))[1][0].omis), "[L11] au-delà du plafond : nommé")
RG = RDH.rangeur(F11) if F11 else None
DO = {x.empreinte: x for x in (CD.documents if CD else ())}
chk(lambda: RG(DO["news-1"], NEWS[0], "IDC", "2026-10") == (R.CABINET_CITE, "IDC", "2026-10") and RG(DO["ir-tiers"], TIERS[0], "", "")[0] == R.TIERS_PUBLIE and RG(DO["own-1"], OWN[0], "", "")[0] == R.SOCIETE,
    "[L11] le rang, par le code : presse citant un cabinet, page investisseurs d'un tiers, lieu de la société")
chk(lambda: "aucun n'est nommé" in RG(DO["news-1"], NEWS[0], "", "") and "n'est pas nommé dans la phrase" in RG(DO["news-1"], NEWS[0], "Gartner", ""), "[L11] sans cabinet nommé dans la phrase : refusé, avec la raison")


async def organismes():
    ed = EM.DepotMemoire()
    await EM.etablir_fiche(ed, "Fictive", raison_sociale="Fictive Corp", auteur=EM.UTILISATEUR, motif="ouverture", le=LE, lieux=[("site", "fictive.test")])
    return await EM.lire_fiche(ed, "Fictive")


par_critere = REF["dehors"]["rang_par_critere"]
garde = EM.critere_de
try:
    f0, d0 = run(organismes()), replace(DO["news-1"], adresse="https://agence.test/x")
    rangs = {}
    for crit in par_critere:
        EM.critere_de = lambda *a, crit=crit: crit
        rangs[crit] = RDH.rangeur(f0)(d0, "About 55,000 cases.", "", "")
finally:
    EM.critere_de = garde
chk(lambda: rangs and all(not isinstance(v, str) and v[0] == par_critere[c] for c, v in rangs.items()) and set(par_critere.values()) == {R.TIERS_PUBLIE, R.CABINET_CITE},
    "[L11] un organisme sur sa propre page répond de ses chiffres, selon le critère de son admission")
chk(lambda: RDH.motif_sujet("", None) and RDH.motif_sujet("2026 / 12", None) == "aucune lettre" and "admet 8" in RDH.motif_sujet("un deux trois quatre cinq six sept huit neuf", 8) and RDH.motif_sujet("market size", None) == ""
    and RDH.depuis("2026-12-31", 18) == "2025-06-28", "[L11] les mots et l'ancienneté d'une recherche, comme la collecte les admet")

# ── [L19] ───────────────────────────────────────────────────────────────────────────────────────────
def og(b, c, h, *bs): return OG.controler("m", b, c, h, bs)


def a(xs, mot): return any(mot in x for x in xs)


PL = OG.Borne("ventes de la ligne", 100.0, OG.PLANCHER, ferme=True)
chk(lambda: (v := og(120, 150, 200, PL)).tient and not v.signaux and v.rapports == (("ventes de la ligne", 1.5),), "[L19] au-dessus de son plancher : tient ; le rapport à la borne est rendu")
chk(lambda: not (v := og(50, 80, 90, PL)).tient and a(v.refus, "toute la fourchette") and a(v.refus, "ventes de la ligne"), "[L19] toute la fourchette sous un plancher ferme : refus nommé")
chk(lambda: (v := og(50, 80, 120, PL)).tient and a(v.signaux, "le central"), "[L19] le central seul sous le plancher : un signal")
chk(lambda: (v := og(50, 80, 90, OG.Borne("x", 100.0, OG.PLANCHER))).tient and a(v.signaux, "toute la fourchette"), "[L19] une borne souple franchie : un signal")
chk(lambda: not (v := og(300, 400, 500, OG.Borne("marché", 250.0, OG.PLAFOND, ferme=True))).tient and a(v.refus, "au-dessus"), "[L19] au-dessus d'un plafond ferme : refus")
chk(lambda: (v := og(300, 400, 500, OG.Borne("publié", 100.0, OG.REPERE, ferme=True))).tient and a(v.signaux, "plus de 3 fois") and not og(200, 250, 300, OG.Borne("publié", 100.0, OG.REPERE)).signaux,
    "[L19] un repère à plus de 3 fois : un signal, jamais un refus")
chk(lambda: not og(1, float("nan"), 2).tient and not og(3, 2, 1).tient and a(og(1, 2, 3, OG.Borne("vide", 0.0, OG.PLANCHER, ferme=True)).signaux, "pas de valeur utilisable"), "[L19] non finie ou inversée : refus ; une borne sans valeur : ignorée, nommée")


def og_refuse(r):
    try:
        OG.controler("m", 1, 2, 3, (), referentiel_=r)
        return False
    except ValueError:
        return True


chk(lambda: og_refuse({"version": "x", "facteur_d_ecart_au_repere": 1.0}) and OG.referentiel()["facteur_d_ecart_au_repere"] == 3.0, "[L19] un facteur d'écart ≤ 1 est refusé")
sys.exit(B.summary())
