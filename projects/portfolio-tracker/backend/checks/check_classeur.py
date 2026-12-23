"""Contrôle du module « Modèle de l'entreprise » (M7), lot 1 — société fictive et fixtures réelles (NVDA, RVMD,
SpaceX, copiées de la base le 2026-12-19), sans base, sans réseau, sans dépense. Acceptation :
`roadmap/V3/M7-modele-entreprise.md` §3. Rougi par `negatif_classeur.sh`.

  [T0]  ni réseau, ni base, ni modèle dans le module ; il ne lit la carte, les comptes et le chef de dossier que par leur contrat
  [H2]  la société fictive traverse : dernier exercice puis chaque trimestre publié depuis, projection en deux étages
  [H3]  base = chiffre d'affaires publié : raccord par colonne (même membre de l'ancien découpage repris, marqué, 2026-12-20) ; un ancien découpage → reste à répartir sous
        contrainte et pont montré ; sans compte de résultat → « pas de base » nommé (SpaceX)
  [H4]  sœurs = parent : sous-marché publié relié (même nom ou sigle), seule ligne qui vend par différence,
        plusieurs parts à estimer sous contrainte (jamais réparties par le code), trimestre = différence de cumuls
  [H5]  une ligne de carte = une ligne du classeur ; plateformes en une ligne ; écartés listés ; corrections rejouées
  [H6]  chaque case a une origine ; trois valeurs égales quand publiée ou calculée, aucune quand vide
  [H7]  méthode de départ par statut, depuis le référentiel (kit s'il existe) ; coûts en part ou en montant
  [H8]  la commande de M8 : triée par poids, débats attachés, poids inconnu pour ce qui ne vend pas encore
"""
from __future__ import annotations

import ast
import copy
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.carte import contrat as m6  # noqa: E402
from app.modules.carte import serialisation as KS  # noqa: E402
from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.comptes import contrat as m4  # noqa: E402
from app.modules.comptes import serialisation as CS  # noqa: E402

MODULE = BACKEND / "app" / "modules" / "classeur"
FIXTURES = BACKEND / "checks" / "fixtures" / "classeur"
INTERDITS_T0 = ("asyncpg", "urllib", "httpx", "requests", "socket", "openai", "aiohttp")
VAR = "chiffre_affaires_de_la_ligne"

b = Bilan()


def check(cond, label, detail=""):
    return b.check(bool(cond), label + (f" — {detail}" if detail and not cond else ""))


def essai(fn, *a, **k):
    try:
        return fn(*a, **k), None
    except Exception as exc:  # noqa: BLE001 — l'assert attendu rougit, le contrôle atteint son bilan
        print(f"  (exception : {exc!r})")
        return None, exc


# ── [T0] ────────────────────────────────────────────────────────────────────────────────────────────
for f in sorted(MODULE.glob("*.py")):
    arbre = ast.parse(f.read_text(encoding="utf-8"))
    importes = []
    for n in ast.walk(arbre):
        if isinstance(n, ast.Import):
            importes += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            importes += [f"{n.module or ''}.{a.name}" if n.level == 0 else "." for a in n.names]
    check(not [i for i in importes if i.split(".")[0] in INTERDITS_T0],
          f"[T0] ni réseau, ni base, ni modèle : {f.name}", str(importes))
    autres = [i for i in importes if i.startswith("app.") and not i.startswith("app.modules.classeur")]
    check(all(i in ("app.modules.carte.contrat", "app.modules.comptes.contrat", "app.modules.chef_de_dossier.contrat",
                    "app.modules.recueil.contrat")   # lot 7 : le consensus rangé par M2
              for i in autres),
          f"[T0] il ne lit la carte, les comptes, la collecte et le chef de dossier que par leur contrat : {f.name}",
          str(autres))

# ── La société fictive ─────────────────────────────────────────────────────────────────────────────
X = "x"
FY, Q1, H1 = "FY2025-12-31", "cumul du 2026-01-01 au 2026-03-31", "cumul du 2026-01-01 au 2026-06-30"
FAM = m4.Famille(id="generaliste", libelle="Généraliste", a_un_gabarit=True, auteur="systeme", motif="fictif")


def cel(axe, membre, libelle, periode, valeur, parent):
    return m4.CelluleVentilee(axe=axe, ligne="chiffre_affaires", membre=f"{X}:{membre}", libelle=libelle,
                              periode=periode, valeur=valeur * 1e6, origine="publie",
                              parent=f"{X}:{parent}" if parent else "dom", concept="Revenues", document="doc-fictif",
                              depot=f"depot-{periode[:6]}")


def tot(periode, valeur, axe="secteurs"):
    return m4.Raccord(axe=axe, ligne="chiffre_affaires", periode=periode, niveau="total", decoupage="d1",
                      statut="boucle", total=valeur * 1e6, somme=valeur * 1e6, reste=0.0)


def case(ligne, periode, v):
    return m4.Case(ligne=ligne, periode=periode, etat="depose", valeur=v * 1e6,
                   origines=({"document": "doc-fictif", "concept": ligne, "periode": periode},))


def comptes_fictifs(sans_q1_instr=False):
    cellules = [
        cel("ancien", "OldAMember", "Old A", FY, 700, ""), cel("ancien", "OldBMember", "Old B", FY, 300, ""),
        cel("secteurs", "ConsumablesMember", "Consumables", FY, 90, ""),
        cel("secteurs", "InstrumentsMember", "Instruments", Q1, 200, ""),
        cel("secteurs", "InstrumentsMember", "Instruments", H1, 420, ""),
        cel("secteurs", "HospitalLabsMember", "Hospital Laboratories", Q1, 120, "InstrumentsMember"),
        cel("secteurs", "HospitalLabsMember", "Hospital Laboratories", H1, 250, "InstrumentsMember"),
        cel("secteurs", "ResearchMember", "Research Institutes", Q1, 80, "InstrumentsMember"),
        cel("secteurs", "ResearchMember", "Research Institutes", H1, 170, "InstrumentsMember"),
        cel("secteurs", "TherapeuticsMember", "Therapeutics", Q1, 60, ""),
        cel("secteurs", "TherapeuticsMember", "Therapeutics", H1, 130, ""),
        cel("secteurs", "ConsumablesMember", "Consumables", Q1, 25, ""),
        cel("secteurs", "ConsumablesMember", "Consumables", H1, 50, ""),
    ]
    if sans_q1_instr:
        cellules = [c for c in cellules if not (c.membre.endswith("InstrumentsMember") and c.periode == Q1)]
    v = m4.Ventilation(statut="ventilee", axes=("secteurs", "ancien"), cellules=tuple(cellules),
                       decoupages=(m4.Decoupage(axe="secteurs", id="d1", membres=(f"{X}:InstrumentsMember",
                                   f"{X}:TherapeuticsMember", f"{X}:ConsumablesMember"), motif="fictif"),),
                       raccords=(tot(Q1, 300), tot(H1, 630)))
    cases = [case("chiffre_affaires", "FY2023-12-31", 600), case("chiffre_affaires", "FY2024-12-31", 800),
             case("chiffre_affaires", FY, 1000), case("cout_des_ventes", FY, 400),
             case("recherche_developpement", FY, 1500), case("frais_commerciaux_administratifs", FY, 100),
             case("investissements_corporels", FY, -50), case("cout_des_ventes", "FY2024-12-31", 320)]
    return m4.Comptes(emetteur="FICTIVE-CLASSEUR", etat="reconstitues", famille=FAM, document="doc-fictif",
                      cases=tuple(cases), ventilation=v)


PIECE = m6.Piece(libelle="phrase citée", origines={"document": "doc-fictif", "lignes": "1-1"})


def metier(nom, statut, decoupage, segments=(), sous=()):
    return m6.Metier(nom=nom, statut=statut, origine=m6.DE_LA_SYNTHESE, decoupage=decoupage, segments=segments,
                     sous_marches=tuple(m6.SousMarche(nom=s, piece=PIECE) for s in sous), piece=PIECE)


def element(nom, marche, statut, metier_, traitement, stade=""):
    return m6.Element(nom=nom, marche=marche, statut=statut, origine="interne", metier=metier_,
                      traitement=traitement, stade=stade, pieces=(PIECE,))


ELEMENTS = (
    element("sigmacept", "disease A", m6.VENDU, "Therapeutics", m6.LIGNE_PROPRE),
    element("alphamab", "disease C", m6.VENDU, "Therapeutics", m6.LIGNE_PROPRE),
    element("alphamab", "disease B", m6.EN_DEVELOPPEMENT, "Therapeutics", m6.LIGNE_PROPRE, "Phase 3"),
    element("tri-target platform", "", m6.PLATEFORME, "Therapeutics", m6.EN_PLATEFORME),
    element("analyser A1", "", m6.VENDU, "Instruments", m6.DANS_SON_METIER),
    element("kit K", "lab testing", m6.VENDU, "Consumables", m6.LIGNE_PROPRE),
    element("kit L", "home testing", m6.EN_DEVELOPPEMENT, "Consumables", m6.LIGNE_PROPRE, "Phase 2"),
    element("orphan X", "", m6.VENDU, "", m6.SANS_METIER),
)
METIERS = (
    metier("Instruments", m6.METIER_VENDU, m6.PAR_SOUS_MARCHES, (f"{X}:InstrumentsMember",),
           ("Hospital Laboratories", "RI")),
    metier("Therapeutics", m6.METIER_VENDU, m6.PAR_PRODUITS, (f"{X}:TherapeuticsMember",)),
    metier("Consumables", m6.METIER_VENDU, m6.PAR_PRODUITS, (f"{X}:ConsumablesMember",)),
    metier("Services", m6.METIER_VENDU, m6.EN_BLOC),
    metier("Omega Diagnostics", m6.EN_CONSTRUCTION, m6.EN_BLOC),
)
CLE = {e.nom + "|" + e.marche: e.cle() for e in ELEMENTS}
K_THER = METIERS[1].cle()
CARTE = m6.Carte(
    emetteur="FICTIVE-CLASSEUR", elements=ELEMENTS, listes=(), refus=(), signaux=(), statut_lecture=m6.LUE, raison="",
    passages=1, documents=1, comptes_document="doc-fictif", version_referentiel="fictif", modele="simulé",
    le="2026-12-19", metiers=METIERS,
    debats=(m6.Debat(question="alphamab réussit-il en disease B ?", lignes=(CLE["alphamab|disease B"],), piece=PIECE),),
    axes=(m6.AxeDeSuivi(angle="Géographie", nom="Asie", parametre="part du chiffre d'affaires en Asie",
                        lignes=(K_THER,), effet="informe", piece=PIECE),))

k, exc = essai(K.etablir, CARTE, (), comptes_fictifs())
if k is None:
    print("Le classeur fictif ne s'établit pas : arrêt.")
    b.check(False, "[H2] fictif : le classeur s'établit")
    sys.exit(b.summary())

cols = k.colonnes_publiees()
I, R, T, CO, SV, OM = (METIERS[0].cle(), METIERS[0].cles_sous_marches()[1], K_THER, METIERS[2].cle(),
                       METIERS[3].cle(), METIERS[4].cle())
HL = METIERS[0].cles_sous_marches()[0]
Q1C, Q2C = "2026-01-01→2026-03-31", "2026-04-01→2026-06-30"


def v(cle, col, var=VAR):
    c = k.case(cle, var, col)
    return None if c is None else c.central


def ori(cle, col, var=VAR):
    c = k.case(cle, var, col)
    return None if c is None else c.origine


# ── [H2] ───────────────────────────────────────────────────────────────────────────────────────────
check(k.etat == K.ETABLI, "[H2] fictif : le classeur s'établit", k.raison)
check([(c.id, c.genre) for c in cols] == [(FY, K.EXERCICE), (Q1C, K.TRIMESTRE), (Q2C, K.TRIMESTRE)],
      "[H2] fictif : dernier exercice, puis chaque trimestre publié depuis", str([(c.id, c.genre) for c in cols]))
proj = [c for c in k.colonnes if c.genre == K.PROJECTION]
check(len(proj) == 10 and [c.etage for c in proj].count(K.DETAILLE) == 5 and proj[0].fin.startswith("2026"),
      "[H2] fictif : dix ans projetés, cinq détaillés puis cinq de convergence",
      str([(c.id, c.etage, c.fin) for c in proj]))

# ── [H3] ───────────────────────────────────────────────────────────────────────────────────────────
rac = {r.colonne: r for r in k.raccords}
rac = {**{c: None for c in (FY, Q1C, Q2C)}, **rac}
check(rac[Q1C] and rac[Q1C].statut == K.BOUCLE and abs(rac[Q1C].total - 300e6) < 1, "[H3] fictif : le trimestre 1 boucle",
      str(rac.get(Q1C)))
check(rac[Q2C] and rac[Q2C].statut == K.BOUCLE and abs(rac[Q2C].total - 330e6) < 1,
      "[H3] fictif : le trimestre 2 (différence des cumuls) boucle sur 330", str(rac.get(Q2C)))
check(rac[FY] and rac[FY].statut == K.RESTE_A_REPARTIR and abs(rac[FY].reste - 910e6) < 1,
      "[H3] fictif : exercice dans l'ancien découpage → reste à répartir", str(rac.get(FY)))
cfy = [c for c in k.contraintes if c.colonne == FY and c.parent is None]
check(len(cfy) == 1 and set(cfy[0].parts) == {I, T, SV} and abs(cfy[0].montant - 910e6) < 1
      and ori(CO, FY) == K.PUBLIE, "[H3] fictif : contrainte de l'exercice sur les métiers qui vendent sans montant "
      "publié (Consumables publié à part)", str(cfy))
pfy = [p for p in k.ponts if p.colonne == FY]
check(len(pfy) == 1 and {lib for _, lib, _ in pfy[0].montants} == {"Old A", "Old B"},
      "[H3] fictif : le pont montre l'ancien découpage de l'exercice (et lui seul)", str(pfy))
check(not [p for p in k.ponts if p.colonne != FY], "[H3] fictif : pas de pont quand le découpage retenu est publié")

# ── [H4] ───────────────────────────────────────────────────────────────────────────────────────────
check(ori(HL, Q1C) == K.PUBLIE and abs(v(HL, Q1C) - 120e6) < 1, "[H4] fictif : sous-marché publié relié par son nom")
check(ori(R, Q1C) == K.PUBLIE and abs(v(R, Q1C) - 80e6) < 1, "[H4] fictif : sous-marché publié relié par son sigle",
      f"{ori(R, Q1C)} {v(R, Q1C)}")
check(ori(I, Q2C) == K.DIFFERENCE_DE_CUMULS and abs(v(I, Q2C) - 220e6) < 1,
      "[H4] fictif : trimestre 2 = différence de deux cumuls publiés", f"{ori(I, Q2C)} {v(I, Q2C)}")
check(ori(SV, Q1C) == K.PAR_DIFFERENCE and abs(v(SV, Q1C) - 15e6) < 1,
      "[H4] fictif : seule ligne sans montant qui vend = total − lignes publiées", f"{ori(SV, Q1C)} {v(SV, Q1C)}")
kk, kl = CLE["kit K|lab testing"], CLE["kit L|home testing"]
check(ori(kk, Q1C) == K.PAR_DIFFERENCE and abs(v(kk, Q1C) - 25e6) < 1 and ori(kl, Q1C) == K.PAS_ENCORE_VENDU,
      "[H4] fictif : seule ligne qui vend sous un parent publié", f"{ori(kk, Q1C)} {v(kk, Q1C)} {ori(kl, Q1C)}")
sg, ac = CLE["sigmacept|disease A"], CLE["alphamab|disease C"]
check(ori(sg, Q1C) == K.PART_A_ESTIMER and v(sg, Q1C) is None and ori(ac, Q1C) == K.PART_A_ESTIMER,
      "[H4] fictif : plusieurs lignes qui vendent sans détail → parts à estimer, jamais réparties")
ct = [c for c in k.contraintes if c.colonne == Q1C and c.parent == T]
check(len(ct) == 1 and set(ct[0].parts) == {sg, ac} and abs(ct[0].montant - 60e6) < 1,
      "[H4] fictif : contrainte sœurs = parent publié", str(ct))
check(m6.membre_du_nom("HL", [("a", "Hospital Laboratories"), ("b", "Home Labs")]) is None,
      "[H4] un nom qui désigne deux membres publiés n'en désigne aucun (jamais tranché)")
k2, _ = essai(K.etablir, CARTE, (), comptes_fictifs(sans_q1_instr=True))
check(k2 is not None and k2.case(HL, VAR, Q1C) is not None and k2.case(HL, VAR, Q1C).origine == K.PUBLIE,
      "[H4] fictif : un sous-marché publié reste publié quand son parent ne l'est pas")

# ── [H5] ───────────────────────────────────────────────────────────────────────────────────────────
revenus = [x for x in k.lignes if x.genre == K.REVENU]
attendu = [r.cle for r in CARTE.arbre()]
check([x.cle for x in revenus if not x.cle[1].startswith("#")] == attendu,
      "[H5] fictif : une ligne de la carte = une ligne du classeur, dans l'ordre de la carte",
      str([x.cle for x in revenus]))
plat = [x for x in revenus if x.cle[1] == "#plateformes"]
check(len(plat) == 1 and plat[0].parent == T and "tri-target platform" in plat[0].rappels
      and ori(plat[0].cle, Q1C) == K.PAS_ENCORE_VENDU,
      "[H5] fictif : les plateformes d'un métier en une ligne, sans chiffre d'affaires", str(plat))
check(any("orphan X" in n for n, _ in k.ecartes), "[H5] fictif : ce que la carte écarte est listé", str(k.ecartes))
check("analyser A1" in (k.ligne(I).rappels if k.ligne(I) else ()), "[H5] fictif : un élément dans son métier est rappelé")
ren = m6.Geste(genre=m6.RENOMMER, ligne=SV, noms=("Field services",))
sci = m6.Geste(genre=m6.SCINDER, ligne=CLE["alphamab|disease B"], noms=("alphamab B adults", "alphamab B children"))
bad = m6.Geste(genre=m6.RETIRER, ligne=("inexistant", ""))
k3, _ = essai(K.etablir, CARTE, (ren,), comptes_fictifs())
check(k3 is not None and k3.ligne(SV) is not None and k3.ligne(SV).nom == "Field services",
      "[H5] fictif : vos corrections de la carte sont rejouées (renommer)")
k4, _ = essai(K.etablir, CARTE, (sci,), comptes_fictifs())
neuves = [x for x in (k4.lignes if k4 else ()) if x.cle[0] == CLE["alphamab|disease B"][0] and "#" in x.cle[1]]
check(len(neuves) == 2 and all(x.statut == m6.EN_DEVELOPPEMENT for x in neuves),
      "[H5] fictif : une ligne scindée garde le statut de la ligne d'origine", str(neuves))
k5, _ = essai(K.etablir, CARTE, (bad,), comptes_fictifs())
check(k5 is not None and any("conflit" in s for s in k5.signaux), "[H5] fictif : une correction en conflit est signalée")
check(k3 is not None and K.empreinte(k3) != K.empreinte(k), "[H5] une correction change l'empreinte du classeur")

# ── [H6] ───────────────────────────────────────────────────────────────────────────────────────────


def defauts_h6(cl):
    out = []
    for c in cl.cases:
        if c.origine not in K.ORIGINES:
            out.append(f"origine inconnue {c}")
        elif c.origine in K.ORIGINES_AVEC_VALEUR:
            if c.central is None or not (c.bas == c.central == c.haut):
                out.append(f"valeur manquante ou trois valeurs inégales {c}")
            if c.origine == K.PUBLIE and not c.pieces:
                out.append(f"publié sans pièce {c}")
            if c.origine in (K.PAR_DIFFERENCE, K.CALCULE, K.DIFFERENCE_DE_CUMULS, K.PAS_ENCORE_VENDU) and not (
                    c.formule or c.pieces):
                out.append(f"calcul sans formule {c}")
        elif any(x is not None for x in (c.bas, c.central, c.haut)):
            out.append(f"case vide avec une valeur {c}")
    return out


d6 = defauts_h6(k)
check(not d6, "[H6] fictif : chaque case a son origine, trois valeurs ou aucune", "; ".join(d6[:3]))

# ── [H7] ───────────────────────────────────────────────────────────────────────────────────────────
mid = {x.cle: x.methode.id for x in k.lignes}
check(mid[HL] == "estimation_de_la_ligne" and mid[CLE["alphamab|disease B"]] == "lancement_et_pic"
      and mid[OM] == "accord_a_conclure" and plat and mid[plat[0].cle] == "depense_de_plateforme",
      "[H7] fictif : méthode de départ par statut, lue au référentiel", str(mid))
check(mid[I] == "somme_des_sous_lignes" and mid[T] == "somme_des_sous_lignes",
      "[H7] fictif : une ligne qui a des sous-lignes est leur somme")
ref = K.referentiel()
ref2 = copy.deepcopy(ref)
ref2["methode_de_depart"]["kits"]["diagnostic"] = {"en_developpement": "marche_et_part"}
k6, _ = essai(K.etablir, CARTE, (), comptes_fictifs(), specialite="diagnostic", referentiel_=ref2)
x6 = k6.ligne(CLE["alphamab|disease B"]) if k6 else None
check(x6 is not None and x6.methode.id == "marche_et_part" and x6.methode.origine == "kit:diagnostic",
      "[H7] fictif : le kit d'une spécialité remplace la méthode de départ", str(x6.methode if x6 else None))
ref3 = copy.deepcopy(ref)
ref3["methode_de_depart"]["generique"]["vendu"] = "methode_inconnue"
_, e3 = essai(K.etablir, CARTE, (), comptes_fictifs(), referentiel_=ref3)
check(isinstance(e3, K.ReferentielInvalide), "[H7] un référentiel incohérent est refusé (méthode inconnue)", repr(e3))
moteurs_ex = {c.colonne for c in k.cases if c.ligne == HL and c.variable == "chiffre_affaires_estime"}
check(moteurs_ex == {f"A{i}" for i in range(1, 6)}, "[H7] fictif : un moteur annuel a une case par année détaillée",
      str(moteurs_ex))
cdv = k.ligne(("#couts", "cout_des_ventes"))
rd = k.ligne(("#couts", "recherche_developpement"))
pc = k.case(("#couts", "cout_des_ventes"), "part_du_chiffre_affaires", FY)
check(cdv is not None and cdv.methode.id == "part_du_chiffre_affaires" and pc is not None and abs(pc.central - 0.4) < 1e-9,
      "[H7] fictif : un coût en part du chiffre d'affaires (40 %)", str(pc))
mr = k.case(("#couts", "recherche_developpement"), "montant_annuel", FY)
check(rd is not None and rd.methode.id == "montant_annuel" and rd.methode.motif and mr is not None
      and abs(mr.central - 1500e6) < 1, "[H7] fictif : au-delà du seuil, un coût en montant annuel, motivé", str(mr))

# ── [H8] ───────────────────────────────────────────────────────────────────────────────────────────
cmd = k.commande
poids = [c.poids for c in cmd if c.poids is not None]
check(poids == sorted(poids, reverse=True) and all(c.poids is None for c in cmd[len(poids):]),
      "[H8] fictif : la commande est triée par poids, les poids inconnus à la fin")
dB = [c for c in cmd if c.ligne == CLE["alphamab|disease B"]]
check(dB and all(c.poids is None and c.debats for c in dB),
      "[H8] fictif : une ligne qui ne vend pas encore : poids inconnu, ses débats attachés", str(dB[:1]))
dsg = [c for c in cmd if c.ligne == sg and c.variable == VAR]
check(dsg and dsg[0].au_plus and abs(dsg[0].poids - 70 / 330) < 1e-6,
      "[H8] fictif : une part à estimer pèse au plus son parent", str(dsg))
check(len(k.suivis) == 1 and k.suivis[0].lignes == (T,), "[H8] fictif : l'axe de suivi est rattaché à ses lignes")

# ── Réel (fixtures copiées de la base le 2026-12-19) ───────────────────────────────────────────────


def reel(t, comptes=""):
    cj = json.loads((FIXTURES / f"carte_{t}.json").read_text(encoding="utf-8"))
    kj = json.loads((FIXTURES / (comptes or f"comptes_{t}.json")).read_text(encoding="utf-8"))
    return K.etablir(KS.depuis_dict(m6.Carte, cj["carte"], tolerant=True), (), CS.depuis_dict(kj["comptes"]))


n, en = essai(reel, "NVDA")
if n is not None:
    rn = {r.colonne: r for r in n.raccords}
    check(rn.get("2026-01-26→2026-04-26") and rn["2026-01-26→2026-04-26"].statut == K.BOUCLE
          and abs(rn["2026-01-26→2026-04-26"].total - 81_615e6) < 1, "[H3] NVDA réel : le trimestre 1 boucle sur 81 615 M$")
    check(rn.get("2026-04-27→2026-07-26") and rn["2026-04-27→2026-07-26"].statut == K.BOUCLE
          and abs(rn["2026-04-27→2026-07-26"].total - 96_222e6) < 1, "[H3] NVDA réel : le trimestre 2 boucle sur 96 222 M$")
    # Réouverture du 2026-12-20 : le chiffre publié dans l'ancien découpage pour le MÊME membre est repris, marqué.
    check(rn.get("FY2026-01-25") and rn["FY2026-01-25"].statut == K.BOUCLE
          and abs(rn["FY2026-01-25"].total - 215_938e6) < 1,
          "[H3] NVDA réel : l'exercice 2026 boucle sur 215 938 M$ (ancien découpage repris pour le même membre)",
          str(rn.get("FY2026-01-25")))
    dc26 = n.case(("data center", ""), VAR, "FY2026-01-25")
    check(dc26 is not None and dc26.origine == K.PUBLIE and abs(dc26.central - 193_737e6) < 1
          and all(p.get("origine") == "anterieur" for p in dc26.pieces) and "ancien découpage" in dc26.formule,
          "[H3] NVDA réel : Data Center 2026 = 193 737 M$, publié dans l'ancien découpage, marqué comme tel", str(dc26))
    ed26 = n.case(("edge computing", ""), VAR, "FY2026-01-25")
    check(ed26 is not None and ed26.origine == K.PAR_DIFFERENCE and abs(ed26.central - 22_201e6) < 1,
          "[H3] NVDA réel : Edge 2026 = 22 201 M$ par différence (jamais par les anciens noms de la carte)", str(ed26))
    check(not any(c.ligne == ("data center", "") and c.variable == VAR for c in n.commande),
          "[H8] NVDA réel : un chiffre publié (Data Center 2026) ne part jamais à la recherche (commande de M8)")
    pn = [p for p in n.ponts if p.colonne == "FY2026-01-25"]
    check(pn and {lib for _, lib, _ in pn[0].montants} == {"Compute & Networking", "Graphics"},
          "[H3] NVDA réel : le pont montre Compute & Networking et Graphics", str(pn))
    acie = ("data center", "acie")
    c_acie = n.case(acie, VAR, "2026-01-26→2026-04-26")
    check(c_acie is not None and c_acie.origine == K.PUBLIE and abs(c_acie.central - 37_377e6) < 1,
          "[H4] NVDA réel : ACIE relié à son montant publié par le sigle", str(c_acie))
    edge = [c for c in n.contraintes if c.colonne == "2026-01-26→2026-04-26" and c.parent == ("edge computing", "")]
    check(edge and len(edge[0].parts) == 6 and abs(edge[0].montant - 6_369e6) < 1,
          "[H4] NVDA réel : six sous-marchés d'Edge à estimer sous 6 369 M$", str(edge))
    check(not defauts_h6(n), "[H6] NVDA réel : chaque case a son origine", "; ".join(defauts_h6(n)[:2]))
else:
    check(False, "[H3] NVDA réel : le classeur s'établit", repr(en))

# Comptes établis par M4 2.6.0 depuis les pièces réelles (10-Q de T1 et de T2 : reclassement d'ACIE vers Hyperscale).
n2, en2 = essai(reel, "NVDA", "comptes_NVDA_refaits.json")
if n2 is not None:
    q1, q2 = "2026-01-26→2026-04-26", "2026-04-27→2026-07-26"
    vals = {(x, c): (lambda k: k and (None if k.central is None else round(k.central / 1e6), k.origine))(n2.case(("data center", x), VAR, c))
            for x in ("hyperscale", "acie") for c in (q1, q2)}
    check(vals == {("hyperscale", q1): (43051, K.PUBLIE), ("hyperscale", q2): (48710, K.DIFFERENCE_DE_CUMULS),
                   ("acie", q1): (32195, K.PUBLIE), ("acie", q2): (40313, K.DIFFERENCE_DE_CUMULS)},
          "[H3] NVDA réel, périodes refaites : T1 43 051 / 32 195 et T2 48 710 / 40 313 (ceux de la société)",
          str(vals))
    h1 = n2.case(("data center", "hyperscale"), VAR, q1)
    check(h1 is not None and "refaite par la société" in h1.formule
          and any(p.get("origine") == "refait" for p in h1.pieces),
          "[H6] NVDA réel : la case refaite le dit, avec sa pièce", str(h1))
    rn2 = {r.colonne: r.statut for r in n2.raccords}
    check(rn2.get(q1) == K.BOUCLE and rn2.get(q2) == K.BOUCLE and not defauts_h6(n2),
          "[H3] NVDA réel, périodes refaites : les trimestres bouclent, chaque case a son origine", str(rn2))
else:
    check(False, "[H3] NVDA réel (comptes refaits) : le classeur s'établit", repr(en2))

r_, er = essai(reel, "RVMD")
if r_ is not None:
    rr = {x.colonne: x for x in r_.raccords}
    p9 = "2026-01-01→2026-09-30"
    check(rr.get(p9) and rr[p9].statut == K.BOUCLE and abs(rr[p9].total - 197_559_000) < 1,
          "[H3] RVMD réel : les neuf mois bouclent sur 197,6 M$")
    dx = ("daraxonrasib", "pdac 2l")
    cdx = r_.case(dx, VAR, p9)
    check(cdx is not None and cdx.origine == K.PAR_DIFFERENCE and abs(cdx.central - 197_559_000) < 1,
          "[H4] RVMD réel : daraxonrasib × PDAC 2L+ porte seul les ventes", str(cdx))
    rdl = r_.ligne(("#couts", "recherche_developpement"))
    check(rdl is not None and rdl.methode.id == "montant_annuel",
          "[H7] RVMD réel : la R&D en montant annuel (une part du chiffre d'affaires n'a pas de sens)")
    check(not defauts_h6(r_), "[H6] RVMD réel : chaque case a son origine", "; ".join(defauts_h6(r_)[:2]))
else:
    check(False, "[H3] RVMD réel : le classeur s'établit", repr(er))

s_, es = essai(reel, "SpaceX")
check(s_ is not None and s_.etat == K.PAS_DE_BASE and "ressaisir" in s_.raison and not s_.raccords,
      "[H3] SpaceX réel : pas de base, le manque des comptes nommé, rien d'inventé",
      (s_.raison if s_ else repr(es)))

sys.exit(b.summary())
