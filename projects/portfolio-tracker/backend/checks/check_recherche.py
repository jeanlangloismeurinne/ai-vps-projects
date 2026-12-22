"""M8 lot 1 — la recherche ciblée, contrat et cœur purs (`roadmap/V3/M8-recherche-ciblee.md`, arbitrages du 2026-12-22).
Hors ligne : aucune base, aucun réseau, aucune dépense ; `negatif_recherche.sh` prouve que chaque section vire au rouge.

  [L1] le référentiel se valide ; un seuil absurde, une unité du classeur sans bornes, une méthode inconnue sont refusés
  [L2] le périmètre (arbitrage n° 1) : par poids jusqu'à 90 % du CA, une part non publiée vient avec ses sœurs (son
       parent compté une fois) ; un débat fait entrer sa ligne ; coûts, société et plateformes toujours ; le reste hors
  [L3] la passe légère (arbitrage n° 3) : une ligne sans poids ne cherche d'abord que sa taille, selon sa méthode ; ses
       autres hypothèses attendent ; relevée, elle reçoit un poids provisoire et entre au-dessus du seuil
  [L4] le code vérifie (I3, I5, I6) : fourchette, bornes, colonnes commandées, pièce et extrait, cabinet daté, méthode
       d'une estimation, recherches nommées, le dossier avant le dehors ; une fiche juste ne porte aucun signal
  [L5] erreur injectée (I4) : une feuille × 10 fait signaler la rupture avec le publié, sur la fiche directe comme sur
       chaque moteur d'un produit ; deux méthodes qui divergent sont signalées
  [L6] le repère extérieur (I9) : l'année 1 issue des lignes face au consensus — dans la fourchette, hors fourchette,
       partielle sous la couverture minimale (jamais tranchée), sans repère
  [L7] la synthèse (arbitrage n° 2, pilotage senior) : entrée seule si vérifiée sans signal ; exception sinon (estimée,
       introuvable, déjà au dossier comprises) ; refus nommés (hors commande, en double, hors périmètre) ; cinq moteurs
       les plus lourds sans les repères ; sondage reproductible, indépendant de l'ordre, pris hors des moteurs parmi les
       entrées seules ; ce qui reste sans réponse est listé
  [L8] le réel (classeurs rangés NVDA 2480 et RVMD 2595, copiés de la production) : NVDA — Hyperscale et ACIE seuls
       (92,9 %), Edge hors, coûts tous dedans, Hugging Face en passe légère ; RVMD — daraxonrasib × PDAC 2L+ (100 %),
       zoldonrasib × CRC 1L par son débat, la plateforme dedans, quatre ventes au pic en passe légère ; NVDA consensus
       A1 lu comme repère
"""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.classeur import contrat as K  # noqa: E402
from app.modules.classeur import serialisation as KS  # noqa: E402
from app.modules.recherche import coeur as RC  # noqa: E402
from app.modules.recherche import contrat as R  # noqa: E402

B = Bilan()
FIX = BACKEND / "checks" / "fixtures" / "recherche"
REF = R.referentiel()

# ── Société fictive ─────────────────────────────────────────────────────────────────────────────────
BASE = "chiffre_affaires_de_la_ligne"
EX, TR = "FY2025", "T1-2026"
PROJ = [f"A{i}" for i in range(1, 6)]
A15 = tuple(PROJ)


def methode(mid: str) -> K.Methode:
    m = K.referentiel()["methodes"][mid]
    return K.Methode(id=mid, libelle=m.get("libelle", mid), moteurs=tuple(m.get("moteurs", ())),
                     formule=m.get("formule", ""))


def ligne(cle, genre, statut, mid, parent=None, niveau=2):
    return K.Ligne(cle=cle, nom=cle[1] or cle[0], niveau=niveau, parent=parent, genre=genre, statut=statut,
                   methodes=(methode(mid),))


GRAND, PETIT = ("alpha", "grand"), ("alpha", "petit")
BX, BY = ("beta", "x"), ("beta", "y")
GAMMA, DELTA, PLAT = ("gamma", ""), ("delta", ""), ("plat", "#plateformes")
CV, REP, EPS = ("#couts", "cout_des_ventes"), ("#societe", "reperes"), ("epsilon", "")
LIGNES = (
    ligne(("alpha", ""), K.REVENU, "vendu", "somme_des_sous_lignes", niveau=1),
    ligne(GRAND, K.REVENU, "vendu", "marche_et_part", ("alpha", "")),
    ligne(PETIT, K.REVENU, "vendu", "marche_et_part", ("alpha", "")),
    ligne(("beta", ""), K.REVENU, "vendu", "somme_des_sous_lignes", niveau=1),
    ligne(BX, K.REVENU, "vendu", "marche_et_part", ("beta", "")),
    ligne(BY, K.REVENU, "vendu", "marche_et_part", ("beta", "")),
    ligne(EPS, K.REVENU, "vendu", "marche_et_part", niveau=1),
    ligne(GAMMA, K.REVENU, "en_developpement", "lancement_et_pic", niveau=1),
    ligne(DELTA, K.REVENU, "en_construction", "accord_a_conclure", niveau=1),
    ligne(PLAT, K.REVENU, "plateforme", "depense_de_plateforme", niveau=1),
    ligne(CV, K.COUT, "", "marche_et_part", niveau=1),
    ligne(REP, K.SOCIETE, "", "marche_et_part", niveau=1),
)
COLONNES = (K.Colonne(EX, K.EXERCICE, "2025-01-01", "2025-12-31", "FY2025"),
            K.Colonne(TR, K.TRIMESTRE, "2026-01-01", "2026-03-31", "T1 2026"),
            *(K.Colonne(a, K.PROJECTION, f"{2025 + i}-01-01", f"{2025 + i}-12-31", a, etage=K.DETAILLE)
              for i, a in enumerate(PROJ, 1)))
P = {"document": "10-K"}
CASES = (
    K.Case(GRAND, BASE, EX, K.PUBLIE, 590.0, 590.0, 590.0, (P,)),
    K.Case(GRAND, BASE, TR, K.PUBLIE, 160.0, 160.0, 160.0, (P,)),
    K.Case(PETIT, BASE, EX, K.PUBLIE, 250.0, 250.0, 250.0, (P,)),
    K.Case(PETIT, BASE, TR, K.PUBLIE, 65.0, 65.0, 65.0, (P,)),
    K.Case(REP, "consensus_des_analystes", "A1", K.PREVU_PAR_UN_TIERS, 1000.0, 1100.0, 1200.0, (P,)),
)
RACCORDS = (K.Raccord(EX, 1000.0, 1000.0, 0.0, K.BOUCLE), K.Raccord(TR, 260.0, 260.0, 0.0, K.BOUCLE))


def cmd(cle, var, poids, au_plus=False, debats=(), colonnes=A15):
    return K.Commande(ligne=cle, variable=var, colonnes=colonnes, poids=poids, au_plus=au_plus, debats=debats)


COMMANDE = (
    cmd(REP, "prevision_de_la_direction", 1.0, colonnes=("",)),
    cmd(GRAND, "taille_du_marche", 0.50), cmd(GRAND, "part_de_marche", 0.50),
    cmd(GRAND, BASE, 0.50, colonnes=("A1",)),
    cmd(PETIT, "taille_du_marche", 0.25), cmd(PETIT, "part_de_marche", 0.25),
    cmd(BX, "taille_du_marche", 0.10, au_plus=True), cmd(BX, "part_de_marche", 0.10, au_plus=True),
    cmd(BY, "taille_du_marche", 0.10, au_plus=True), cmd(BY, "part_de_marche", 0.10, au_plus=True),
    cmd(EPS, "taille_du_marche", 0.08), cmd(EPS, "part_de_marche", 0.08),
    cmd(("epsilon", "bis"), "taille_du_marche", 0.05),
    cmd(("epsilon", "bis"), "croissance_de_long_terme", 0.05, debats=("prix",), colonnes=("",)),
    cmd(CV, "part_du_chiffre_affaires", 0.30),
    cmd(GAMMA, "ventes_au_pic", None, colonnes=("",)), cmd(GAMMA, "probabilite_de_succes", None, colonnes=("",)),
    cmd(DELTA, "taille_du_marche", None), cmd(DELTA, "part_de_marche", None),
    cmd(DELTA, "probabilite_de_conclusion", None, colonnes=("",)),
    cmd(PLAT, "depense_de_developpement", None),
)
LIGNES = LIGNES + (ligne(("epsilon", "bis"), K.REVENU, "vendu", "marche_et_part", niveau=1),)


def classeur(**chg) -> K.Classeur:
    base = dict(emetteur="Fictive", etat=K.ETABLI, colonnes=COLONNES, lignes=LIGNES, cases=CASES, raccords=RACCORDS,
                contraintes=(), ponts=(), suivis=(), commande=COMMANDE, ecartes=(), signaux=(), raison="",
                carte="0" * 16, comptes="0" * 16, specialite="", version_referentiel="t")
    base.update(chg)
    return K.Classeur(**base)


KF = classeur()
DOS = R.RechercheFaite(R.DOSSIER, "taille du marché", "rapport annuel, page 12")
DEH = R.RechercheFaite(R.DEHORS, "market size 2027", "deux articles")
PIECE = R.Piece(document="sha:abc", extrait="the market was $1.0 billion", rang=R.SOCIETE, date="2026-02-01")


def vals(b, c, h, cols=A15):
    return tuple(R.Valeur(x, b, c, h) for x in cols)


def fiche(cle, var, b=1.0, c=1.0, h=1.0, cols=A15, sort=R.TROUVEE, **kw):
    kw.setdefault("pieces", (PIECE,))
    kw.setdefault("recherches", (DOS,))
    return R.Fiche(ligne=cle, variable=var, sort=sort, valeurs=vals(b, c, h, cols) if sort in R.SORTS_AVEC_VALEUR
                   else (), **kw)


def sig(f, k=KF):
    return R.verifier(f, k)


def a(signaux, mot):
    return any(mot in s for s in signaux)


def chk(f, label):
    return B.check(sur(f), label)


def sur(f):
    """Un assert qui lève (mutation qui casse un objet) est un ÉCHEC nommé, jamais la mort du script."""
    try:
        return bool(f())
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        return False


def synth(*a_, **k_):
    try:
        return R.synthese(*a_, **k_)
    except Exception as exc:  # noqa: BLE001
        print(f"    (synthèse levée : {type(exc).__name__} {exc})")
        return None


def rep_(*a_, **k_):
    s_ = synth(*a_, **k_)
    return s_.repere if s_ is not None else None


def perim(*a_, **k_):
    try:
        return R.perimetre(*a_, **k_)
    except Exception as exc:  # noqa: BLE001
        print(f"    (périmètre levé : {type(exc).__name__} {exc})")
        return None


# ── [L1] référentiel ────────────────────────────────────────────────────────────────────────────────
chk(lambda: REF["version"] == "1.0.0", "[L1] le référentiel se charge et se valide")
for chemin, valeur, quoi in ((("perimetre", "couverture"), 0, "couverture nulle"),
                             (("rupture", "facteur"), 1, "facteur de rupture ≤ 1"),
                             (("passe_legere", "par_methode"), {"inconnue": ["ventes_au_pic"]}, "méthode inconnue"),
                             (("passe_legere", "par_methode"), {"lancement_et_pic": ["taux_d_impot"]},
                              "variable hors des moteurs de la méthode")):
    r = copy.deepcopy(REF)
    r[chemin[0]][chemin[1]] = valeur
    try:
        RC.valider(r)
        chk(lambda: False, f"[L1] refusé : {quoi}")
    except R.ReferentielInvalide:
        chk(lambda: True, f"[L1] refusé : {quoi}")
r = copy.deepcopy(REF)
del r["bornes"]["par_unite"]["$"]
try:
    RC.valider(r)
    chk(lambda: False, "[L1] refusé : une unité du classeur sans bornes")
except R.ReferentielInvalide:
    chk(lambda: True, "[L1] refusé : une unité du classeur sans bornes")

# ── [L2] périmètre ──────────────────────────────────────────────────────────────────────────────────
PER = perim(KF)
dans = {(tuple(c.ligne), c.variable) for c in (PER.dans if PER else ())}
lignes_dans = {tuple(c.ligne) for c in (PER.dans if PER else ())}
hors = {tuple(c.ligne) for c in (PER.hors if PER else ())}
chk(lambda: {GRAND, PETIT} <= lignes_dans, "[L2] les lignes les plus lourdes d'abord (50 %, 25 %)")
chk(lambda: {BX, BY} <= lignes_dans, "[L2] une part non publiée vient avec ses sœurs")
chk(lambda: abs(PER.couverture - 0.93) < 1e-9, "[L2] couverture : le parent d'une part non publiée compté une fois (93 %)")
chk(lambda: EPS in lignes_dans and (("epsilon", "bis"), "taille_du_marche") not in dans
    and (("epsilon", "bis"), "taille_du_marche") in {(tuple(c.ligne), c.variable) for c in (PER.hors if PER else ())},
    "[L2] au-delà de 90 % : hors du périmètre (tendance passée)")
chk(lambda: (("epsilon", "bis"), "croissance_de_long_terme") in dans,
    "[L2] une hypothèse touchée par un débat entre quel que soit son poids")
chk(lambda: (CV, "part_du_chiffre_affaires") in dans and (REP, "prevision_de_la_direction") in dans,
        "[L2] coûts et société toujours dans le périmètre")
chk(lambda: (PLAT, "depense_de_developpement") in dans, "[L2] une plateforme (dépense) toujours dans le périmètre")
chk(lambda: all("poids" in PER.motifs[(GRAND, v)] for v in ("taille_du_marche", "part_de_marche")),
        "[L2] chaque hypothèse retenue porte son motif")
chk(lambda: [c.poids or 0.0 for c in (PER.dans if PER else ())] == sorted((c.poids or 0.0 for c in PER.dans), reverse=True)
    and [tuple(c.ligne) for c in (PER.dans if PER else ())].index(CV) < [tuple(c.ligne) for c in (PER.dans if PER else ())].index(PETIT),
    "[L2] le périmètre est trié par poids décroissant")

# ── [L3] passe légère ───────────────────────────────────────────────────────────────────────────────
leg = {(tuple(c.ligne), c.variable) for c in (PER.passe_legere if PER else ())}
att = {(tuple(c.ligne), c.variable) for c in (PER.en_attente if PER else ())}
chk(lambda: (GAMMA, "ventes_au_pic") in leg and (GAMMA, "probabilite_de_succes") in att,
        "[L3] développement : les ventes au pic d'abord, le reste attend son poids")
chk(lambda: {(DELTA, "taille_du_marche"), (DELTA, "part_de_marche")} <= leg and (DELTA, "probabilite_de_conclusion") in att,
        "[L3] accord à conclure : marché et part visés d'abord, selon sa méthode")
PER2 = perim(KF, pics={GAMMA: 300.0, DELTA: 50.0})
d2 = {(tuple(c.ligne), c.variable) for c in (PER2.dans if PER2 else ())}
chk(lambda: (GAMMA, "probabilite_de_succes") in d2 and "provisoire" in PER2.motifs[(GAMMA, "probabilite_de_succes")],
        "[L3] relevée (300 pour un CA annuel de 1 040) : poids provisoire, la ligne entre au périmètre")
chk(lambda: (DELTA, "probabilite_de_conclusion") in {(tuple(c.ligne), c.variable) for c in (PER2.hors if PER2 else ())},
        "[L3] sous le seuil (50 pour 1 040) : hors du périmètre")
ordre2 = [tuple(c.ligne) for c in (PER2.dans if PER2 else ())]
chk(lambda: ordre2.index(GAMMA) < ordre2.index(BX), "[L3] le poids provisoire range la ligne parmi les autres")

# ── [L4] vérifications ──────────────────────────────────────────────────────────────────────────────
BONNE = fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3)
chk(lambda: sig(BONNE) == (), "[L4] une fiche juste ne porte aucun signal")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", 0.3, 0.25, 0.2)), "fourchette inversée"), "[L4] fourchette inversée")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", 0.2, 0.5, 1.2)), "hors bornes"), "[L4] une part au-delà de 100 %")
chk(lambda: a(sig(fiche(GRAND, "taille_du_marche", -5, 1, 2)), "hors bornes"), "[L4] un marché négatif")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3, cols=("A1", "A2"))), "colonnes rendues"),
        "[L4] des colonnes commandées manquent")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3, pieces=())), "sans pièce"), "[L4] une valeur sans pièce")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3, pieces=(R.Piece("sha:a", " ", R.SOCIETE),))),
          "sans extrait"), "[L4] une pièce sans extrait cité")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3,
                    pieces=(R.Piece("sha:a", "x", R.CABINET_CITE, date="2026-01-01"),))), "cabinet"),
        "[L4] le chiffre d'un cabinet sans le cabinet nommé")
chk(lambda: sig(fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3,
                  pieces=(R.Piece("sha:a", "x", R.CABINET_CITE, date="2026-01-01", cabinet="IDC"),))) == (),
        "[L4] le chiffre d'un cabinet cité, nommé et daté, est admis (arbitrage n° 4)")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3, sort=R.ESTIMEE)), "sans méthode"),
        "[L4] une estimation sans méthode nommée")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", sort=R.INTROUVABLE, recherches=())), "aucune recherche"),
        "[L4] introuvable sans recherche nommée (I5)")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3, recherches=(DEH,))), "dehors avant le dossier"),
        "[L4] cherché au dehors sans le dossier (I6)")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3, recherches=(DEH, DOS))), "dehors avant le dossier"),
        "[L4] cherché au dehors avant le dossier (I6)")
chk(lambda: sig(fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3, recherches=(DOS, DEH))) == (),
        "[L4] le dossier puis le dehors : admis")
chk(lambda: a(sig(fiche(GRAND, "taux_d_impot", 0.2, 0.2, 0.2)), "hors commande"), "[L4] une hypothèse non commandée")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", sort=R.DEJA_AU_DOSSIER, pieces=())), "déjà au dossier sans la pièce"),
        "[L4] déjà au dossier sans la pièce qui y était")

# ── [L5] erreur injectée ────────────────────────────────────────────────────────────────────────────
chk(lambda: sig(fiche(GRAND, BASE, 700, 720, 740, cols=("A1",))) == (), "[L5] un chiffre d'affaires plausible : aucun signal")
chk(lambda: a(sig(fiche(GRAND, BASE, 7000, 7200, 7400, cols=("A1",))), "rupture"),
        "[L5] un chiffre d'affaires × 10 : rupture avec le publié signalée")
chk(lambda: a(sig(fiche(GRAND, BASE, 60, 72, 74, cols=("A1",))), "rupture"),
        "[L5] un chiffre d'affaires ÷ 10 : rupture avec le publié signalée")
chk(lambda: a(sig(fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3, autres_methodes=(("volumes_et_prix", 0.40),))),
          "divergent"), "[L5] deux méthodes qui divergent de plus de 25 %")
chk(lambda: sig(fiche(GRAND, "part_de_marche", 0.2, 0.25, 0.3, autres_methodes=(("volumes_et_prix", 0.27),))) == (),
        "[L5] deux méthodes proches : aucun signal")
T_OK = fiche(GRAND, "taille_du_marche", 2500, 2800, 3000)
P_OK = fiche(GRAND, "part_de_marche", 0.24, 0.25, 0.26)
S10 = synth(KF, [fiche(GRAND, "taille_du_marche", 25000, 28000, 30000), P_OK], graine="g")
chk(lambda: all(a(t.signaux, "rupture") for t in S10.exceptions if t.fiche.ligne == GRAND) and len(S10.exceptions) == 2,
        "[L5] une feuille × 10 : la rupture signalée sur chaque moteur du produit")
S1 = synth(KF, [T_OK, P_OK], graine="g")
chk(lambda: not any(a(t.signaux, "rupture") for t in (*S1.exceptions, *S1.entrees_seules)),
        "[L5] des feuilles justes : aucune rupture")

# ── [L6] repère extérieur ───────────────────────────────────────────────────────────────────────────
def les_lignes(tg, pg, tp, pp, tx=1000.0, ty=1000.0):
    out = [fiche(GRAND, "taille_du_marche", tg, tg, tg), fiche(GRAND, "part_de_marche", pg, pg, pg),
           fiche(PETIT, "taille_du_marche", tp, tp, tp), fiche(PETIT, "part_de_marche", pp, pp, pp)]
    for cle, t in ((BX, tx), (BY, ty)):
        out += [fiche(cle, "taille_du_marche", t, t, t), fiche(cle, "part_de_marche", 0.05, 0.05, 0.05)]
    return out + [fiche(EPS, "taille_du_marche", 100, 100, 100), fiche(EPS, "part_de_marche", 0.5, 0.5, 0.5)]


RP = rep_(KF, les_lignes(2800, 0.25, 1000, 0.3), graine="g")
chk(lambda: RP.statut == R.DANS_LA_FOURCHETTE and abs(RP.central - 1150) < 1e-6,
        "[L6] année 1 = 700 + 300 + 50 + 50 + 50 = 1 150, dans la fourchette du consensus 1 000 – 1 200")
RP = rep_(KF, les_lignes(5000, 0.25, 1000, 0.3), graine="g")
chk(lambda: RP.statut == R.HORS_FOURCHETTE and "justifier" in RP.detail, "[L6] année 1 hors de la fourchette : écart à justifier")
_L = les_lignes(2800, 0.25, 1000, 0.3)
RP = rep_(KF, _L[:6] + _L[8:], graine="g")   # beta × y non calculée : sa sœur ne compte pas seule
chk(lambda: RP.statut == R.PARTIEL and abs(RP.couverture - 0.83) < 1e-9 and "beta × y" in RP.lignes_non_calculees,
        "[L6] lignes calculées sous 90 % du CA : partiel, les lignes manquantes nommées, jamais tranché")
RP = rep_(classeur(cases=CASES[:4]), les_lignes(2800, 0.25, 1000, 0.3), graine="g")
chk(lambda: RP.statut == R.SANS_REPERE, "[L6] ni consensus ni prévision : sans repère, dit")
RP = rep_(classeur(cases=CASES[:4]), [*les_lignes(2800, 0.25, 1000, 0.3),
                fiche(REP, "prevision_de_la_direction", 1200, 1250, 1300, cols=("",))], graine="g")
chk(lambda: RP.statut == R.HORS_FOURCHETTE and "prévision de la direction" in RP.detail,
        "[L6] sans consensus : la prévision de la direction rendue par la recherche sert de repère")

# ── [L7] synthèse ───────────────────────────────────────────────────────────────────────────────────
FICHES = [*les_lignes(2800, 0.25, 1000, 0.3),
          fiche(CV, "part_du_chiffre_affaires", 0.28, 0.3, 0.32),
          fiche(("epsilon", "bis"), "croissance_de_long_terme", 0.02, 0.03, 0.04, cols=("",), sort=R.ESTIMEE,
                methode="classe de référence"),
          fiche(PLAT, "depense_de_developpement", sort=R.INTROUVABLE, recherches=(DOS, DEH),
                methode_proposee="depense_de_plateforme"),
          fiche(REP, "prevision_de_la_direction", sort=R.DEJA_AU_DOSSIER, cols=("",)),
          fiche(GRAND, "taux_d_impot", 0.2, 0.2, 0.2),
          fiche(("epsilon", "bis"), "taille_du_marche", 1, 1, 1),
          fiche(GRAND, "part_de_marche", 0.24, 0.25, 0.26)]
SY = synth(KF, FICHES, graine="passage-1")
ex = {(t.fiche.ligne, t.fiche.variable): t for t in (SY.exceptions if SY else ())}
en = {(t.fiche.ligne, t.fiche.variable) for t in (SY.entrees_seules if SY else ())}
chk(lambda: (GRAND, "taille_du_marche") in en and (CV, "part_du_chiffre_affaires") in en,
        "[L7] vérifiée sans signal : entre seule au classeur")
chk(lambda: a(ex[(("epsilon", "bis"), "croissance_de_long_terme")].signaux, "sans source directe"), "[L7] une estimation : exception")
chk(lambda: a(ex[(PLAT, "depense_de_developpement")].signaux, "méthode de rechange proposée"),
        "[L7] introuvable : exception, la méthode de rechange dite")
chk(lambda: a(ex[(REP, "prevision_de_la_direction")].signaux, "renvoyé à M3"),
        "[L7] déjà au dossier : exception, défaut de rangement renvoyé à M3")
motifs_refus = {(f.ligne, f.variable): m for f, m in (SY.refusees if SY else ())}
chk(lambda: "hors commande" in motifs_refus.get((GRAND, "taux_d_impot"), ""), "[L7] refusée : hors commande")
chk(lambda: "hors du périmètre" in motifs_refus.get((("epsilon", "bis"), "taille_du_marche"), ""),
        "[L7] refusée : hors du périmètre du passage (le plafond tient)")
chk(lambda: "en double" in motifs_refus.get((GRAND, "part_de_marche"), ""), "[L7] refusée : une seconde fiche pour la même hypothèse")
mot = [(t.fiche.ligne, t.fiche.variable) for t in (SY.moteurs if SY else ())]
chk(lambda: len(mot) == 5 and mot[0][0] == GRAND and all(m[0] != REP for m in mot),
        "[L7] les cinq moteurs les plus lourds, sans les repères")
chk(lambda: len(SY.sondage) == 3 and all(t.issue == R.ENTREE_SEULE for t in SY.sondage)
        and not ({(t.fiche.ligne, t.fiche.variable) for t in SY.sondage} & set(mot)),
        "[L7] sondage : trois entrées seules, hors des moteurs")
SYR = synth(KF, list(reversed(FICHES)), graine="passage-1")
chk(lambda: [(t.fiche.ligne, t.fiche.variable) for t in SYR.sondage] ==
        [(t.fiche.ligne, t.fiche.variable) for t in SY.sondage], "[L7] le sondage ne dépend pas de l'ordre des fiches")
tirages = {tuple((t.fiche.ligne, t.fiche.variable) for t in (getattr(synth(KF, FICHES, graine=f"p{i}"), "sondage", ())))
           for i in range(8)}
chk(lambda: len(tirages) > 1, "[L7] le sondage change avec la graine du passage (tiré, pas choisi)")
chk(lambda: (GAMMA, "ventes_au_pic") in {(tuple(c.ligne), c.variable) for c in SY.sans_reponse},
        "[L7] la passe légère sans réponse est listée")
chk(lambda: ("epsilon", "bis") in {tuple(c.ligne) for c in SY.hors_perimetre}, "[L7] le hors périmètre est listé")

# ── [L8] le réel ────────────────────────────────────────────────────────────────────────────────────
def reel(nom):
    return KS.depuis_dict(K.Classeur, json.loads((FIX / nom).read_text(encoding="utf-8"))["classeur"])


NV = reel("classeur_NVDA_2480.json")
pn = perim(NV)
ln = {tuple(c.ligne) for c in (pn.dans if pn else ()) if NV.ligne(tuple(c.ligne)).genre == K.REVENU}
chk(lambda: ln == {("data center", "hyperscale"), ("data center", "acie")} and abs(pn.couverture - 0.929) < 0.001,
        "[L8] NVDA : Hyperscale et ACIE seuls, 92,9 % du CA")
chk(lambda: all(tuple(c.ligne)[0] == "edge computing" for c in (pn.hors if pn else ()) if NV.ligne(tuple(c.ligne)).genre == K.REVENU)
        and any(tuple(c.ligne)[0] == "edge computing" for c in pn.hors), "[L8] NVDA : les sous-marchés d'Edge hors")
couts = {tuple(c.ligne) for c in NV.commande if NV.ligne(tuple(c.ligne)).genre == K.COUT}
chk(lambda: couts and couts <= {tuple(c.ligne) for c in (pn.dans if pn else ())}, "[L8] NVDA : toutes les lignes de coûts dedans")
chk(lambda: {tuple(c.ligne) for c in (pn.passe_legere if pn else ())} == {("hugging face", "")}, "[L8] NVDA : Hugging Face en passe légère")
chk(lambda: rep_(NV, [], graine="g").consensus == (406915351562.0, 423569006789.0, 433336340444.0),
        "[L8] NVDA : le consensus de l'année 1 lu comme repère (406,9 / 423,6 / 433,3 Md$)")
RV = reel("classeur_RVMD_2595.json")
pr = perim(RV)
lr = {tuple(c.ligne): pr.motifs[(tuple(c.ligne), c.variable)] for c in (pr.dans if pr else ())}
chk(lambda: ("daraxonrasib", "pdac 2l") in lr and "100.0" in lr[("daraxonrasib", "pdac 2l")],
        "[L8] RVMD : daraxonrasib × PDAC 2L+ (100 %)")
chk(lambda: "débat" in lr.get(("zoldonrasib", "crc 1l"), ""), "[L8] RVMD : zoldonrasib × CRC 1L par son débat")
chk(lambda: "plateforme" in lr.get(("ras on inhibitors", "#plateformes"), ""), "[L8] RVMD : la plateforme (dépense) dedans")
chk(lambda: len(pr.passe_legere) == 4 and {c.variable for c in (pr.passe_legere if pr else ())} == {"ventes_au_pic"},
        "[L8] RVMD : quatre ventes au pic en passe légère")

sys.exit(B.summary())
