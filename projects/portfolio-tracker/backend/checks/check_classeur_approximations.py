"""Contrôle du classeur (M7), lot 5 — le bas du classeur, les repères, les approximations, le calage, la triangulation
(arbitrages du 2026-12-21 : `roadmap/V3/M7-modele-entreprise.md` §6). Sans base, sans réseau, sans dépense. Rougi par
`negatif_classeur_approximations.sh`.

  [P1] une méthode-produit compose ses dimensions jusqu'au chiffre d'affaires ; sinon le référentiel est refusé (moteur
       de mauvaise dimension, moteur du produit absent des moteurs, approximation de départ qui n'en est pas une)
  [P2] approximation de départ : une ligne qui vend sans AUCUN chiffre publié à sa maille reconstruit son marché ; une
       ligne publiée garde sa méthode ; le kit passe avant ; sans la clé au référentiel, débrayée (règle simple)
  [P3] lignes de la société : impôt en taux du résultat avant impôt (montant, motivé, quand ce résultat est négatif) ;
       besoin en fonds de roulement en postes de bilan à la clôture ; trésorerie nette au dernier bilan, dans la colonne
       de sa date ; mois de survie seulement si la société consomme sa trésorerie ; émissions nettes d'actions ; nombre
       d'actions vide et nommé ; flux de trésorerie disponible des comptes
  [P4] repères de l'année 1 : prévision de la direction et consensus (années du référentiel), vides, pèsent tout le
       chiffre d'affaires, jamais « à trianguler »
  [P5] triangulation : une hypothèse est à trianguler ssi son poids atteint le seuil du référentiel
  [P6] calage : lien stable → fourchette autour de la tendance ; lien erratique → rejeté ; une erreur injectée (une
       grandeur ×10) rougit ; trop peu de colonnes → faible ; la dernière colonne prédite ou non ; colonne sans grandeur
       écartée et nommée ; seuils lus au référentiel
  [P7] prévu contre réalisé : l'écart d'un produit se décompose exactement par moteur ; non décomposable si un moteur
       est nul ou absent
  [P8] gestes : une méthode fixe (situation financière) ne se change pas ; une forme d'approximation se choisit par
       « changer de méthode » ; le besoin en fonds de roulement passe en montant
  [P9] le classeur passe `defauts` et se relit à l'identique
"""
from __future__ import annotations

import copy
import json
from dataclasses import replace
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
from app.modules.classeur import serialisation as SER  # noqa: E402
from app.modules.comptes import contrat as m4  # noqa: E402
from app.modules.comptes import serialisation as CS  # noqa: E402

FIXTURES = BACKEND / "checks" / "fixtures" / "classeur"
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


REF = K.referentiel()

# ── [P1] les dimensions ────────────────────────────────────────────────────────────────────────────
cible = K.dimension(REF, "marche_et_part")
check(cible == {"$": 1, "an": -1}, "[P1] marché × part a la dimension du chiffre d'affaires", str(cible))
produits = [m for m, d in REF["methodes"].items() if not m.startswith("_") and "produit" in d]
check(len(produits) >= 6 and all(K.dimension(REF, m) == cible for m in produits),
      "[P1] chaque méthode-produit du référentiel compose ses dimensions jusqu'au chiffre d'affaires",
      str({m: K.dimension(REF, m) for m in produits}))
r1 = copy.deepcopy(REF)
r1["variables"]["valeur_par_unite"]["dimension"] = {"$": 1}
_, e1 = essai(K.etablir, m6.Carte(emetteur="x", elements=(), listes=(), refus=(), signaux=(), statut_lecture=m6.LUE,
                                  raison="", passages=1, documents=1, comptes_document="", version_referentiel="",
                                  modele="", le=""), (), None, referentiel_=r1)
check(isinstance(e1, K.ReferentielInvalide) and "population_penetration_valeur" in str(e1),
      "[P1] un moteur de mauvaise dimension fait refuser le référentiel", repr(e1))
r2 = copy.deepcopy(REF)
r2["methodes"]["volumes_et_prix"]["moteurs"] = ["volumes"]
_, e2 = essai(K.etablir, m6.Carte(emetteur="x", elements=(), listes=(), refus=(), signaux=(), statut_lecture=m6.LUE,
                                  raison="", passages=1, documents=1, comptes_document="", version_referentiel="",
                                  modele="", le=""), (), None, referentiel_=r2)
check(isinstance(e2, K.ReferentielInvalide) and "volumes_et_prix" in str(e2),
      "[P1] un moteur du produit absent des moteurs fait refuser le référentiel", repr(e2))
r3 = copy.deepcopy(REF)
r3["methode_de_depart"]["approximation_de_depart"] = "volumes_et_prix"
_, e3 = essai(K.etablir, m6.Carte(emetteur="x", elements=(), listes=(), refus=(), signaux=(), statut_lecture=m6.LUE,
                                  raison="", passages=1, documents=1, comptes_document="", version_referentiel="",
                                  modele="", le=""), (), None, referentiel_=r3)
check(isinstance(e3, K.ReferentielInvalide), "[P1] une approximation de départ qui n'en est pas une est refusée",
      repr(e3))

# ── La société fictive ─────────────────────────────────────────────────────────────────────────────
X = "x"
FY, Q1, H1 = "FY2025-12-31", "cumul du 2026-01-01 au 2026-03-31", "cumul du 2026-01-01 au 2026-06-30"
FAM = m4.Famille(id="generaliste", libelle="Généraliste", a_un_gabarit=True, auteur="systeme", motif="fictif")


def cel(membre, libelle, periode, valeur, parent=""):
    return m4.CelluleVentilee(axe="secteurs", ligne="chiffre_affaires", membre=f"{X}:{membre}", libelle=libelle,
                              periode=periode, valeur=valeur * 1e6, origine="publie",
                              parent=f"{X}:{parent}" if parent else "dom", concept="Revenues", document="doc-fictif",
                              depot=f"depot-{periode[:6]}")


def tot(periode, valeur):
    return m4.Raccord(axe="secteurs", ligne="chiffre_affaires", periode=periode, niveau="total", decoupage="d1",
                      statut="boucle", total=valeur * 1e6, somme=valeur * 1e6, reste=0.0)


def case(ligne, periode, v, etat="depose"):
    return m4.Case(ligne=ligne, periode=periode, etat=etat, valeur=None if v is None else v * 1e6,
                   origines=({"document": "doc-fictif", "concept": ligne, "periode": periode},))


def comptes(rai=200.0, fcf=-120.0):
    cellules = [cel("InstrumentsMember", "Instruments", FY, 700), cel("ConsumablesMember", "Consumables", FY, 300),
                cel("InstrumentsMember", "Instruments", Q1, 200), cel("ConsumablesMember", "Consumables", Q1, 100),
                cel("InstrumentsMember", "Instruments", H1, 420), cel("ConsumablesMember", "Consumables", H1, 210)]
    v = m4.Ventilation(statut="ventilee", axes=("secteurs",), cellules=tuple(cellules),
                       decoupages=(m4.Decoupage(axe="secteurs", id="d1", membres=(f"{X}:InstrumentsMember",
                                                                                 f"{X}:ConsumablesMember"),
                                                motif="fictif"),),
                       raccords=(tot(Q1, 300), tot(H1, 630)))
    cs = [case("chiffre_affaires", "FY2024-12-31", 800), case("chiffre_affaires", FY, 1000),
          case("cout_des_ventes", FY, 400), case("resultat_avant_impot", FY, rai), case("impot", FY, 30),
          case("stocks", "B2025-12-31", 100), case("creances_clients", "B2025-12-31", 150),
          case("fournisseurs", "B2025-12-31", 50),
          case("tresorerie", "B2026-06-30", 300), case("placements_court_terme", "B2026-06-30", 100),
          case("placements_long_terme", "B2026-06-30", None, etat="compte_zero"),
          case("dette_financiere_courante", "B2026-06-30", 20), case("dette_financiere_non_courante", "B2026-06-30", 50),
          case("autres_financements_portant_interet", "B2026-06-30", 30),
          case("flux_de_tresorerie_disponible", FY, fcf, etat="calcule"),
          case("emissions_d_actions", FY, 50), case("rachats_d_actions", FY, 10)]
    return m4.Comptes(emetteur="FICTIVE-LOT5", etat="reconstitues", famille=FAM, document="doc-fictif",
                      cases=tuple(cs), ventilation=v)


PIECE = m6.Piece(libelle="phrase citée", origines={"document": "doc-fictif", "lignes": "1-1"})
METIERS = (
    m6.Metier(nom="Instruments", statut=m6.METIER_VENDU, origine=m6.DE_LA_SYNTHESE, decoupage=m6.PAR_SOUS_MARCHES,
              segments=(f"{X}:InstrumentsMember",),
              sous_marches=tuple(m6.SousMarche(nom=s, piece=PIECE) for s in ("robots", "drones")), piece=PIECE),
    m6.Metier(nom="Consumables", statut=m6.METIER_VENDU, origine=m6.DE_LA_SYNTHESE, decoupage=m6.EN_BLOC,
              segments=(f"{X}:ConsumablesMember",), piece=PIECE),
)
CARTE = m6.Carte(emetteur="FICTIVE-LOT5", elements=(), listes=(), refus=(), signaux=(), statut_lecture=m6.LUE,
                 raison="", passages=1, documents=1, comptes_document="doc-fictif", version_referentiel="fictif",
                 modele="simulé", le="2026-12-21", metiers=METIERS)
ROB, DRO = METIERS[0].cles_sous_marches()
INS, CON = METIERS[0].cle(), METIERS[1].cle()

# L'approximation de départ est COUPÉE au référentiel depuis le 2026-12-23 (l'enquête établit la base d'une ligne non publiée) :
# le mécanisme reste, éprouvé ici interrupteur allumé, avec la méthode générique d'alors.
RA = copy.deepcopy(REF)
RA["methode_de_depart"]["approximation_de_depart"] = "population_penetration_valeur"
RA["methode_de_depart"]["generique"]["vendu"] = "marche_et_part"
k, ek = essai(K.etablir, CARTE, (), comptes(), referentiel_=RA)
if k is None:
    b.check(False, "[P2] fictif : le classeur s'établit", repr(ek))
    sys.exit(b.summary())
Q2C = "2026-04-01→2026-06-30"


def case_de(cl, cle, var, col=""):
    c = cl.case(cle, var, col)
    return c


# ── [P2] l'approximation de départ ─────────────────────────────────────────────────────────────────
rob = k.ligne(ROB)
check(rob is not None and rob.methode.id == RA["methode_de_depart"]["approximation_de_depart"] and rob.methode.motif,
      "[P2] fictif : un sous-marché sans aucun chiffre publié reconstruit son marché (approximation de départ, motivée)",
      str(rob.methode if rob else None))
check(k.ligne(CON).methode.id == "marche_et_part",
      "[P2] fictif : une ligne publiée garde la méthode de son statut", k.ligne(CON).methode.id)
# Deux métiers sans segment publié, dont l'un a des sous-marchés : il est part à estimer partout, et reste leur somme.
CARTE2 = m6.Carte(**{**CARTE.__dict__, "metiers": (
    m6.Metier(nom="Instruments", statut=m6.METIER_VENDU, origine=m6.DE_LA_SYNTHESE, decoupage=m6.EN_BLOC, piece=PIECE),
    m6.Metier(nom="Services", statut=m6.METIER_VENDU, origine=m6.DE_LA_SYNTHESE, decoupage=m6.PAR_SOUS_MARCHES,
              sous_marches=tuple(m6.SousMarche(nom=x, piece=PIECE) for x in ("field", "remote")), piece=PIECE))})
k2, _ = essai(K.etablir, CARTE2, (), comptes(), referentiel_=RA)
sv = k2.ligne(CARTE2.metiers[1].cle()) if k2 else None
fi = k2.ligne(CARTE2.metiers[1].cles_sous_marches()[0]) if k2 else None
check(sv is not None and sv.methode.id == "somme_des_sous_lignes" and fi is not None
      and fi.methode.id == RA["methode_de_depart"]["approximation_de_depart"],
      "[P2] fictif : une ligne somme de ses sous-lignes n'est jamais approximée (ses sous-lignes le sont)",
      f"{sv.methode if sv else None} / {fi.methode if fi else None}")
pop = [c for c in k.cases if c.ligne == ROB and c.variable == "population_observable"]
check(len(pop) == REF["horizon"]["annees_detaillees"] and all(c.origine == K.VIDE for c in pop)
      and any(c.ligne == ROB and c.variable == "population_observable" for c in k.commande),
      "[P2] fictif : les feuilles de l'approximation sont des cases vides de la commande de M8", str(pop[:1]))
rk = copy.deepcopy(RA)
rk["methode_de_depart"]["kits"]["robotique"] = {"vendu": "volumes_et_prix"}
kk, _ = essai(K.etablir, CARTE, (), comptes(), specialite="robotique", referentiel_=rk)
check(kk is not None and kk.ligne(ROB).methode.id == "volumes_et_prix" and kk.ligne(ROB).methode.origine == "kit:robotique",
      "[P2] fictif : le kit passe avant l'approximation de départ", str(kk.ligne(ROB).methode if kk else None))
rd = copy.deepcopy(RA)
del rd["methode_de_depart"]["approximation_de_depart"]
kd, _ = essai(K.etablir, CARTE, (), comptes(), referentiel_=rd)
check(kd is not None and kd.ligne(ROB).methode.id == "marche_et_part",
      "[P2] fictif : sans approximation de départ au référentiel, la règle simple (débrayable)")

k0, _ = essai(K.etablir, CARTE, (), comptes())
check(k0 is not None and k0.ligne(ROB).methode.id == k0.ligne(CON).methode.id == "estimation_de_la_ligne"
      and {c.variable for c in k0.commande if c.ligne == CON} >= {"chiffre_affaires_estime", "croissance_de_long_terme"},
      "[P2] fictif : au référentiel en vigueur, une ligne vendue commande son chiffre d'affaires, publiée ou non",
      str(k0.ligne(ROB).methode if k0 else None))

# ── [P3] les lignes de la société ─────────────────────────────────────────────────────────────────
imp = case_de(k, ("#couts", "impot"), "taux_d_impot", FY)
check(imp is not None and imp.origine == K.CALCULE and abs(imp.central - 0.15) < 1e-9
      and k.ligne(("#couts", "impot")).methode.id == "taux_d_impot",
      "[P3] fictif : l'impôt en taux du résultat avant impôt (15 %)", str(imp))
kp, _ = essai(K.etablir, CARTE, (), comptes(rai=-100.0))
li = kp.ligne(("#couts", "impot")) if kp else None
check(li is not None and li.methode.id == "montant_annuel" and "resultat_avant_impot" in li.methode.motif,
      "[P3] fictif : résultat avant impôt négatif → l'impôt en montant, motivé", str(li.methode if li else None))
mince = comptes()
mince = replace(mince, cases=tuple(replace(c, valeur=1e6) if c.ligne == "chiffre_affaires" and c.periode == FY else c for c in mince.cases))
km, _ = essai(K.etablir, CARTE, (), mince)
cdv = km.ligne(("#couts", "cout_des_ventes")) if km else None
check(cdv is not None and cdv.methode.id == "part_du_chiffre_affaires" and "naît avec les ventes" in cdv.methode.motif
      and not [c for c in km.cases if c.ligne == cdv.cle and c.colonne.startswith("FY")]
      and not [x for c in km.commande if c.ligne == cdv.cle for x in c.colonnes if x.startswith("FY")],
      "[P3] fictif : presque rien n'est encore vendu → le coût des ventes reste une part, sans passé trompeur",
      str(cdv.methode if cdv else None))
FI = json.loads((BACKEND / "app/modules/filtres/referentiel.json").read_text())["lignes"]
check(set(REF["situation_financiere"]["dettes"]) == set(FI["dette_a_un_an"]) | set(FI["dette_au_dela"]),
      "[P3] la dette du classeur est celle des filtres, ligne pour ligne")
bfr = case_de(k, ("#couts", "besoin_en_fonds_de_roulement"), "part_du_chiffre_affaires", FY)
lb = k.ligne(("#couts", "besoin_en_fonds_de_roulement"))
check(bfr is not None and abs(bfr.central - 0.20) < 1e-9 and lb.genre == K.SOCIETE and "bilan" in bfr.formule,
      "[P3] fictif : besoin en fonds de roulement = (stocks + créances − fournisseurs) au bilan de clôture ÷ chiffre "
      "d'affaires (20 %)", str(bfr))
tn = case_de(k, ("#societe", "tresorerie"), "tresorerie_nette", Q2C)
check(tn is not None and tn.origine == K.CALCULE and abs(tn.central - 300e6) < 1 and "2026-06-30" in tn.formule
      and "non relevé" not in tn.formule,
      "[P3] fictif : trésorerie nette au dernier bilan, dans la colonne de sa date (300 = 300 + 100 + 0 − 20 − 50 − 30 : tout financement qui porte intérêt ; "
      "« compté zéro » par M4 est un zéro, pas un absent)",
      str(tn))
ms = case_de(k, ("#societe", "tresorerie"), "mois_de_survie", Q2C)
check(ms is not None and abs(ms.central - 40.0) < 1e-9,
      "[P3] fictif : mois de survie = liquidités ÷ consommation mensuelle (400 ÷ 10 = 40)", str(ms))
kf, _ = essai(K.etablir, CARTE, (), comptes(fcf=50.0))
check(kf is not None and kf.case(("#societe", "tresorerie"), "mois_de_survie", Q2C) is None,
      "[P3] fictif : une société qui ne consomme pas sa trésorerie n'a pas de mois de survie")
en = case_de(k, ("#societe", "actions"), "emissions_nettes_d_actions", FY)
check(en is not None and abs(en.central - 40e6) < 1, "[P3] fictif : émissions nettes d'actions = 50 − 10", str(en))
na = case_de(k, ("#societe", "actions"), "nombre_d_actions", "")
check(na is not None and na.origine == K.VIDE and "ni nombre moyen" in na.formule
      and any(c.ligne == ("#societe", "actions") and c.variable == "nombre_d_actions" for c in k.commande),
      "[P3] fictif : sans actions dans les comptes, le nombre d'actions est une case vide nommée de la commande", str(na))


# [P3] lot 6 — le nombre d'actions (arbitrage du 2026-12-21) : le plus grand du dilué moyen du dernier trimestre et
# des actions en circulation au dernier bilan, si ce bilan est à la même date ou plus récent.
def comptes_actions(dil, circ, date_circ):
    base = comptes()
    per = (m4.Periode("FY2024-12-31", "exercice", "flux", "2024-12-31", "E"),
           m4.Periode(FY, "exercice", "flux", "2025-12-31", "E"),
           m4.Periode("TTM2026-06-30", "douze_mois", "flux", "2026-06-30", "D"),
           m4.Periode(f"B{date_circ}", "dernier_bilan", "instant", date_circ, "B"))
    cs = base.cases + (case("actions_moyennes_diluees", "FY2024-12-31", 80), case("actions_moyennes_diluees", FY, 100),
                       case("actions_moyennes_diluees", "TTM2026-06-30", dil),
                       case("actions_en_circulation", f"B{date_circ}", circ))
    return replace(base, periodes=per, cases=cs)


ka, _ = essai(K.etablir, CARTE, (), comptes_actions(120, 125, "2026-06-30"))
na = ka and case_de(ka, ("#societe", "actions"), "nombre_d_actions", "")
check(na is not None and na.origine == K.CALCULE and abs(na.central - 125e6) < 1 and "actions en circulation" in na.formule
      and "120.0 M" in na.formule and not any(c.variable == "nombre_d_actions" for c in ka.commande),
      "[P3] lot 6 fictif : en circulation (125) plus grand que le dilué moyen (120) à la même date → 125, l'autre nommé",
      str(na))
kb, _ = essai(K.etablir, CARTE, (), comptes_actions(120, 130, "2025-12-31"))
nb = kb and case_de(kb, ("#societe", "actions"), "nombre_d_actions", "")
check(nb is not None and abs(nb.central - 120e6) < 1 and "écartées" in nb.formule,
      "[P3] lot 6 fictif : un bilan ANTÉRIEUR au dernier trimestre est écarté, même plus grand (130) → 120", str(nb))
kc, _ = essai(K.etablir, CARTE, (), comptes_actions(140, 125, "2026-06-30"))
nc = kc and case_de(kc, ("#societe", "actions"), "nombre_d_actions", "")
check(nc is not None and abs(nc.central - 140e6) < 1 and "diluées" in nc.formule.split(";")[0],
      "[P3] lot 6 fictif : le dilué moyen plus grand (140 > 125) est retenu", str(nc))
dp = ka and case_de(ka, ("#societe", "actions"), "dilution_nette", FY)
check(dp is not None and dp.origine == K.CALCULE and abs(dp.central - 0.25) < 1e-9
      and any(c.variable == "dilution_nette" and c.origine == K.VIDE for c in ka.cases),
      "[P3] lot 6 fictif : dilution passée 100 ÷ 80 − 1 = 25 % ; la dilution à venir reste à remplir", str(dp))
fl = case_de(k, ("#societe", "flux_disponible"), "flux_de_tresorerie_disponible", FY)
check(fl is not None and abs(fl.central + 120e6) < 1, "[P3] fictif : le flux de trésorerie disponible des comptes",
      str(fl))

# ── [P4] les repères ──────────────────────────────────────────────────────────────────────────────
rep = [c for c in k.commande if c.ligne == ("#societe", "reperes")]
cons = [c for c in k.cases if c.ligne == ("#societe", "reperes") and c.variable == "consensus_des_analystes"]
check({c.variable for c in rep} == {"prevision_de_la_direction", "consensus_des_analystes"}
      and all(c.poids == 1.0 and not c.trianguler for c in rep)
      and [c.colonne for c in cons] == [f"A{i}" for i in range(1, REF["reperes"]["annees_du_consensus"] + 1)],
      "[P4] fictif : prévision de la direction et consensus, vides, pèsent tout le chiffre d'affaires, sans "
      "triangulation", str(rep))

# Une charge que la société n'a jamais déposée sous un nom reconnu : inconnue, pas nulle ; déposée une seule fois, le zéro des autres années vaut.
AM = ("#couts", "amortissements")
_c = comptes()
_z = lambda p, v_=None: case("amortissements", p, v_, etat="compte_zero" if v_ is None else "depose")  # noqa: E731
km, _ = essai(K.etablir, CARTE, (), replace(_c, cases=(*_c.cases, _z("FY2024-12-31"), _z(FY))))
kd, _ = essai(K.etablir, CARTE, (), replace(_c, cases=(*_c.cases, _z("FY2024-12-31", 40.0), _z(FY))))
check(km is not None and not [c for c in km.cases if c.ligne == AM and c.colonne.startswith("FY")] and km.ligne(AM).methode.id == "part_du_chiffre_affaires" and any("inconnu, pas nul" in x for x in km.signaux)
      and any(c.ligne == AM for c in km.commande), "[P4] une charge jamais déposée : sans historique, à estimer, et dite", str([c for c in km.cases if c.ligne == AM][:2]) if km else "")
check(kd is not None and {c.colonne: c.central for c in kd.cases if c.ligne == AM and c.colonne.startswith("FY")} == {"FY2024-12-31": 0.05, FY: 0.0}, "[P4] déposée une année, son zéro d'une autre année est un zéro")

# ── [P5] la triangulation ─────────────────────────────────────────────────────────────────────────
seuil = REF["triangulation"]["poids_min"]
mal = [c for c in k.commande if c.ligne != ("#societe", "reperes")
       and c.trianguler != (c.poids is not None and c.poids >= seuil)]
check(not mal and any(c.trianguler for c in k.commande) and any(c.poids is not None and not c.trianguler
                                                                for c in k.commande),
      "[P5] fictif : à trianguler ssi le poids atteint le seuil du référentiel", str(mal[:2]))
rt = copy.deepcopy(REF)
rt["triangulation"]["poids_min"] = 0.95
kt, _ = essai(K.etablir, CARTE, (), comptes(), referentiel_=rt)
check(kt is not None and not any(c.trianguler for c in kt.commande if c.poids is not None and c.poids < 0.95),
      "[P5] fictif : le seuil de triangulation est lu au référentiel")

# ── [P6] le calage ─────────────────────────────────────────────────────────────────────────────────
COLS = [f"c{i}" for i in range(5)]
OBS = [100.0, 110.0, 120.0, 130.0, 140.0]


def serie(liens, obs=OBS):
    return list(zip(COLS, [o * l for o, l in zip(obs, liens)])), list(zip(COLS, obs))


v, o = serie([0.100, 0.102, 0.104, 0.106, 0.108])
cs = K.caler(v, o)
check(cs.statut == K.STABLE and abs(cs.central - 0.110) < 1e-9 and cs.predit is True and cs.dispersion < 1e-9,
      "[P6] un lien qui suit sa tendance : stable, prolongé (0,110), la dernière colonne prédite", str(cs))
v, o = serie([0.100, 0.105, 0.098, 0.104, 0.101])
cb = K.caler(v, o)
check(cb.statut == K.STABLE and cb.bas < cb.central < cb.haut,
      "[P6] un lien bruité mais stable : fourchette bas < central < haut autour de la tendance", str(cb))
v, o = serie([0.10, 0.30, 0.05, 0.25, 0.02])
ce = K.caler(v, o)
check(ce.statut == K.ERRATIQUE and ce.motif, "[P6] un lien erratique : approximation rejetée, motif dit", str(ce))
v, o = serie([0.100, 0.102, 0.104, 0.106, 0.108])
o_err = [(c, x * (10 if c == "c2" else 1)) for c, x in o]
ci = K.caler(v, o_err)
check(ci.statut == K.ERRATIQUE, "[P6] une erreur injectée (une grandeur ×10) fait rougir le calage", str(ci))
v, o = serie([0.10, 0.10, 0.10])
cf = K.caler(v[:3], o[:3])
check(cf.statut == K.FAIBLE and str(REF["calage"]["points_min"]) in cf.motif and cf.hors_echantillon is not None,
      "[P6] trop peu de colonnes : faible, dit (jamais présenté comme établi)", str(cf))
v, o = serie([0.10, 0.10, 0.10, 0.10, 0.15])
cr = K.caler(v, o)
check(cr.predit is False and cr.hors_echantillon > REF["calage"]["ecart_hors_echantillon_max"],
      "[P6] une rupture à la dernière colonne : elle n'est pas prédite depuis les autres", str(cr))
v, o = serie([0.100, 0.102, 0.104, 0.106, 0.108])
o0 = [(c, 0.0 if c == "c1" else x) for c, x in o]
c0, _ = essai(K.caler, v, o0)
check(c0 is not None and len(c0.liens) == 4 and "c1" in c0.motif, "[P6] une colonne sans grandeur positive est écartée et nommée", str(c0))
rc = copy.deepcopy(REF)
rc["calage"]["dispersion_max"] = 0.001
v, o = serie([0.100, 0.105, 0.098, 0.104, 0.101])
check(K.caler(v, o, referentiel_=rc).statut == K.ERRATIQUE, "[P6] le seuil de dispersion est lu au référentiel")

# ── [P7] prévu contre réalisé ─────────────────────────────────────────────────────────────────────
P = {"population_observable": 100.0, "taux_de_penetration": 0.5, "valeur_par_unite": 2.0}
d1 = K.decomposer_ecart(P, {**P, "population_observable": 110.0})
parts = {v_: p for v_, _, p in d1.moteurs}
check(abs(d1.total - 1.1) < 1e-9 and abs(parts["population_observable"] - 1.0) < 1e-9
      and abs(parts["taux_de_penetration"]) < 1e-12,
      "[P7] l'écart vient d'un seul moteur : il en porte toute la part", str(d1))
d2 = K.decomposer_ecart(P, {**P, "population_observable": 110.0, "valeur_par_unite": 2.2})
p2 = {v_: p for v_, _, p in d2.moteurs}
check(abs(d2.total - 1.21) < 1e-9 and abs(p2["population_observable"] - 0.5) < 1e-9
      and abs(sum(p2.values()) - 1.0) < 1e-9, "[P7] deux moteurs également fautifs : moitié chacun, parts sommées à 1",
      str(d2))
d3, _ = essai(K.decomposer_ecart, P, {**P, "taux_de_penetration": 0.0})
check(d3 is not None and not d3.moteurs and "non décomposable" in d3.motif, "[P7] un moteur nul : non décomposable, dit", str(d3))

# ── [P8] les gestes ────────────────────────────────────────────────────────────────────────────────
g_fixe = K.Geste(genre=K.CHANGER_METHODE, ligne=("#societe", "tresorerie"), motif="essai de changement",
                 methode="part_du_chiffre_affaires")
_, s_fixe = K.retenir(k, [g_fixe])
check(s_fixe and s_fixe[0].sort == K.CONFLIT and "fixe" in s_fixe[0].motif,
      "[P8] une méthode de la situation financière ne se change pas", str(s_fixe))
g_bfr = K.Geste(genre=K.CHANGER_METHODE, ligne=("#couts", "besoin_en_fonds_de_roulement"),
                motif="le ratio ne dit rien ici", methode="montant_annuel")
kb, s_bfr = K.retenir(k, [g_bfr])
check(s_bfr and s_bfr[0].sort == K.APPLIQUE and kb.ligne(("#couts", "besoin_en_fonds_de_roulement")).methode.id
      == "montant_annuel", "[P8] le besoin en fonds de roulement passe en montant annuel", str(s_bfr))
g_forme = K.Geste(genre=K.CHANGER_METHODE, ligne=CON, motif="la société publie ses volumes",
                  methode="volumes_et_prix")
kv, s_v = K.retenir(k, [g_forme])
check(s_v and s_v[0].sort == K.APPLIQUE and any(c.ligne == CON and c.variable == "volumes" for c in kv.commande),
      "[P8] une forme d'approximation se choisit par « changer de méthode », ses feuilles entrent à la commande",
      str(s_v))

# ── [P9] le contrat ────────────────────────────────────────────────────────────────────────────────
from app.modules.classeur import coeur as _coeur  # noqa: E402 — `defauts` n'est exporté que par le cœur

check(_coeur.defauts(k) == [], "[P9] fictif : le classeur passe `defauts`", str(_coeur.defauts(k)[:3]))
check(SER.depuis_dict(K.Classeur, SER.vers_dict(k)) == k, "[P9] fictif : le classeur se relit à l'identique")

# ── Réel (fixtures copiées de la base) ─────────────────────────────────────────────────────────────


def reel(t, comptes_="", ref=None):
    cj = json.loads((FIXTURES / f"carte_{t}.json").read_text(encoding="utf-8"))
    kj = json.loads((FIXTURES / (comptes_ or f"comptes_{t}.json")).read_text(encoding="utf-8"))
    return K.etablir(KS.depuis_dict(m6.Carte, cj["carte"], tolerant=True), (), CS.depuis_dict(kj["comptes"]),
                     referentiel_=ref)


n, en_ = essai(reel, "NVDA", "comptes_NVDA_refaits.json")
na, _ = essai(reel, "NVDA", "comptes_NVDA_refaits.json", RA)
check(na is not None and all(x.methode.id == "population_penetration_valeur" for x in na.lignes if x.parent == ("edge computing", ""))
      and na.ligne(("data center", "hyperscale")).methode.id == "marche_et_part",
      "[P2] NVDA réel, interrupteur allumé : les six sous-marchés d'Edge reconstruisent leur marché, Hyperscale (publié) non")
if n is not None:
    edge = [x for x in n.lignes if x.parent == ("edge computing", "")]
    check(len(edge) == 6 and all(x.methode.id == "estimation_de_la_ligne" for x in edge)
          and n.ligne(("data center", "hyperscale")).methode.id == "estimation_de_la_ligne",
          "[P2] NVDA réel : Hyperscale et les six sous-marchés d'Edge commandent leur chiffre d'affaires",
          str([(x.nom, x.methode.id) for x in edge]))
    ti = n.case(("#couts", "impot"), "taux_d_impot", "FY2026-01-25")
    check(ti is not None and abs(ti.central - 21_383 / 141_450) < 1e-9, "[P3] NVDA réel : impôt 15,1 % du résultat avant impôt",
          str(ti))
    bf = n.case(("#couts", "besoin_en_fonds_de_roulement"), "part_du_chiffre_affaires", "FY2026-01-25")
    check(bf is not None and abs(bf.central - (21_403 + 38_466 - 9_812) / 215_938) < 1e-9,
          "[P3] NVDA réel : besoin en fonds de roulement 23,2 % du chiffre d'affaires", str(bf))
    tr = n.case(("#societe", "tresorerie"), "tresorerie_nette", "2026-04-27→2026-07-26")
    check(tr is not None and abs(tr.central - (22_443 + 34_143 - 1_000 - 32_366) * 1e6) < 1
          and n.case(("#societe", "tresorerie"), "mois_de_survie", "2026-04-27→2026-07-26") is None,
          "[P3] NVDA réel : trésorerie nette au bilan du 2026-07-26, aucun mois de survie (elle ne consomme pas)", str(tr))
    em = n.case(("#societe", "actions"), "emissions_nettes_d_actions", "FY2026-01-25")
    check(em is not None and abs(em.central - (644 - 40_086) * 1e6) < 1,
          "[P3] NVDA réel : rachats nets de 39,4 Md$ (relution)", str(em))
    hy = [c for c in n.commande if c.ligne == ("data center", "hyperscale")]
    check(hy and all(c.trianguler for c in hy), "[P5] NVDA réel : Hyperscale (la moitié du chiffre d'affaires) à trianguler")
    check(_coeur.defauts(n) == [], "[P9] NVDA réel : le classeur passe `defauts`", str(_coeur.defauts(n)[:3]))
else:
    check(False, "[P2] NVDA réel : le classeur s'établit", repr(en_))

# Lot 6, réel (comptes établis sous M4 2.8.0 depuis la production le 2026-12-21).
na_n, ena = essai(reel, "NVDA", "comptes_NVDA_actions.json")
if na_n is not None:
    c = na_n.case(("#societe", "actions"), "nombre_d_actions", "")
    check(c is not None and abs(c.central - 24_186e6) < 1 and "écartées" in c.formule,
          "[P3] lot 6 NVDA réel : 24 186 M dilués au T3 (2026-10-25) ; actions en circulation au 2026-01-25 écartées",
          str(c))
    d = [x for x in na_n.cases if x.variable == "dilution_nette" and x.origine == K.CALCULE]
    check(len(d) >= 2 and all(-0.02 < x.central < 0 for x in d),
          "[P3] lot 6 NVDA réel : dilution passée négative et petite (rachats), jamais un facteur 10 de division",
          str([(x.colonne, round(x.central, 4)) for x in d]))
else:
    check(False, "[P3] lot 6 NVDA réel : le classeur s'établit", repr(ena))
na_r, enr = essai(reel, "RVMD", "comptes_RVMD_actions.json")
if na_r is not None:
    c = na_r.case(("#societe", "actions"), "nombre_d_actions", "")
    d = {x.colonne: x.central for x in na_r.cases if x.variable == "dilution_nette" and x.origine == K.CALCULE}
    check(c is not None and abs(c.central - 216_251_663) < 1 and "214.9 M" in c.formule
          and abs(d.get("FY2025-12-31", 0) - (190_129_154 / 167_737_672 - 1)) < 1e-9,
          "[P3] lot 6 RVMD réel : 216,3 M en circulation au 2026-09-30 (> 214,9 M dilués, société en perte) ; "
          "dilution passée 2025 +13,3 %", f"{c} {d}")
else:
    check(False, "[P3] lot 6 RVMD réel : le classeur s'établit", repr(enr))

r_, er = essai(reel, "RVMD")
if r_ is not None:
    ms = r_.case(("#societe", "tresorerie"), "mois_de_survie", "2026-01-01→2026-09-30")
    tnr = r_.case(("#societe", "tresorerie"), "tresorerie_nette", "2026-01-01→2026-09-30")
    check(tnr is not None and abs(tnr.central - (615_908 + 3_035_477 - 487_880 - 572_311) * 1e3) < 1,
          "[P3] RVMD réel : l'avance remboursée par des redevances se déduit (2 591 M$)", str(tnr))
    check(r_.ligne(("#couts", "cout_des_ventes")).methode.id == "part_du_chiffre_affaires",
          "[P3] RVMD réel : à la veille de vendre, le coût des ventes est une part des ventes")
    check(ms is not None and abs(ms.central - (615_908 + 3_035_477) / (913_731 / 12)) < 1e-6,
          "[P3] RVMD réel : 48 mois de survie (liquidités au 2026-09-30 ÷ consommation de 2025)", str(ms))
    ri = r_.ligne(("#couts", "impot"))
    check(ri is not None and ri.methode.id == "montant_annuel" and ri.methode.motif,
          "[P3] RVMD réel : résultat avant impôt négatif → impôt en montant, motivé")
    check(_coeur.defauts(r_) == [], "[P9] RVMD réel : le classeur passe `defauts`", str(_coeur.defauts(r_)[:3]))
else:
    check(False, "[P3] RVMD réel : le classeur s'établit", repr(er))

sys.exit(b.summary())
