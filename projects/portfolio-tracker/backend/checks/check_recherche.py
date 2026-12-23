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
  [L10] arbitrages du 2026-12-22 après le lot 2 : une ligne de coût reçoit ses années détaillées manquantes en pente
       de l'année 1 au long terme (année 10), bornes sur leur pente, pièces des deux bouts ; une année publiée n'est
       jamais remplacée ; sans long terme, pas de pente ; calendrier propre (débat, cassure de l'historique) : pas de
       pente, exception nommée ; un chiffre d'affaires seul prend l'écart du consensus, sinon l'écart du rang (cabinet
       décalé vers le bas), débrayable
  [L9] la lecture du dossier (lot 2, modèle simulé, dossier en mémoire) : la chemise montre le dernier document de
       chaque genre d'abord, entier, lignes numérotées, et nomme chaque omis (plafond) ; toutes les lectures commencent
       par la même chemise ; une lecture par ligne ; chaque chiffre cité mot pour mot, écrit dans sa phrase, mis à
       l'échelle par le code ; plus ou moins publié, fourchette seule (milieu), chiffre seul (écart du référentiel,
       nommé) ; refus nommés (chiffre non écrit, échelle contraire à l'unité, paraphrase, document non montré,
       hypothèse inconnue, « pas au dossier » sans recherche) ; lecture en échec comptée ; plafond de dépense
  [L12] lot 4 (approcher ce qu'on ne trouve pas) : une grandeur introuvable approchée par un produit d'ingrédients
       dont les unités se composent (facteurs d'unité, bas × bas, colonne par colonne) ; chaque ingrédient peut être
       modélisé à son tour jusqu'à la profondeur du référentiel, au-delà signalé ; un ingrédient introuvable est un
       manque (à modéliser, ou classe de référence à la profondeur maximale) ; une classe de référence avant la
       profondeur maximale est signalée ; une variable sans dimension ne se modélise pas ; valeurs rejouées par le
       code ; classe de référence par quantiles, trop petite = introuvable ; clé de répartition (somme = chiffre
       réuni, raffinement pris s'il est complet et d'une seule source, sinon règle simple ; clé simple incomplète =
       repère, pas de découpage) ; consensus reconstitué (≥ 3 courtiers distincts, le plus récent de chacun, moins
       de 3 mois) ; méthode de rechange d'une ligne par le rejeu de M7, motivée par un introuvable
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
chk(lambda: REF["version"] == "1.13.0", "[L1] le référentiel se charge et se valide")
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

# ── [L9] la lecture du dossier (lot 2) ──────────────────────────────────────────────────────────────
import asyncio  # noqa: E402

from app.modules.chef_de_dossier.contrat import Depense  # noqa: E402
from app.modules.connaissance import contrat as M3  # noqa: E402
from app.modules.recherche import dossier as RD  # noqa: E402

LECTEUR = json.loads((BACKEND / "app/modules/connaissance/referentiel.json").read_text())["lecteur"]["version"]
DOC_A = ["Quarterly Report", "Revenue for the quarter was $260.0 million.", "Outlook",
         "Revenue for the second quarter is expected to be $280.0 million, plus or minus 2%.",
         "According to Gartner, the alpha grand market was $3.2 billion in 2026 and is expected to reach $4.0 billion "
         "in 2027.",
         "Our cost of revenue was 41.5% of revenue.",
         "The beta x market was between $100 million and $120 million in 2026."]
DOC_B = ["Older quarter", "Revenue for the older quarter was $240.0 million."]
DOC_C = ["Press release", "Peak sales of gamma could reach $1.5 billion.", "We expect strong demand."]
DOC_D = ["Annual report"] + [f"Item {i}. Long section about the business of Fictive Corp." for i in range(40)]


def lecture_m3(emp, genre, publie, lignes):
    return ({"empreinte": emp, "emetteur": "Fictive", "genre": genre, "lecteur": LECTEUR, "statut": "lue",
             "nb_lignes": len(lignes), "raison": "", "detail": "", "adresse": f"https://ex.test/{emp}",
             "publie_le": publie, "faits_au": publie, "lue_le": "2026-12-22"}, lignes)


async def depot_l9():
    d = M3.DepotMemoire()
    for x in (lecture_m3("doc-a", "comptes_intermediaires", "2026-11-05", DOC_A),
              lecture_m3("doc-b", "comptes_intermediaires", "2026-08-05", DOC_B),
              lecture_m3("doc-c", "annonces_importantes", "2026-10-01", DOC_C),
              lecture_m3("doc-d", "derniers_comptes_annuels", "2026-02-25", DOC_D),
              lecture_m3("doc-x", "page_inconnue", "2026-12-01", ["Not a genre of the chemise."])):
        await d.ranger_lecture(*x)
    return d


def run(co):
    try:
        return asyncio.run(co)
    except Exception as exc:  # noqa: BLE001
        print(f"    (levée : {type(exc).__name__} {exc})")
        return None


FINS = {"A1": "2026-12-31", "A2": "2027-12-31", "A3": "2028-12-31", "A4": "2029-12-31", "A5": "2030-12-31",
        "A9": "2034-12-31"}


def per(col, mois=12, fin=None):
    return {"colonne": col, "fin": fin or FINS[col], "mois": mois}


def cit(doc, ligne, phrase, ecrit, echelle):
    return {"document": doc, "ligne": ligne, "phrase": phrase, "ecrit": ecrit, "echelle": echelle}


class Simule:
    """Le modèle simulé : il lit le message (la chemise, puis les hypothèses en JSON) et répond selon la ligne."""

    def __init__(self, cout=0.01, echoue=()):
        self.messages, self.cout, self.echoue = [], cout, echoue

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        self.messages.append(message)
        qs = json.loads(message.split("HYPOTHÈSES À CHERCHER\n", 1)[1])
        docs = dict(re.findall(r"^=== (D\d+) · \S+ · publié le \S+ · https://ex.test/(\S+) ===$", message, re.M))
        par = {v: k for k, v in docs.items()}        # empreinte → D…
        A, C_ = par.get("doc-a", "D?"), par.get("doc-c", "D?")
        if qs and qs[0]["ligne"] in self.echoue:
            raise _Echec("délai dépassé", Depense(modeles_usd=self.cout))
        out = []
        for q in qs:
            g = (q["ligne"], q["grandeur"])
            h = {"id": q["id"]}
            if g == ("reperes", "prévision de la direction"):
                h.update(sort="trouvee", rang="societe", periode="second quarter", valeurs=[{
                    "colonne": "", "central": cit(A, 4, DOC_A[3], "280.0", "million"),
                    "plus_ou_moins": cit(A, 4, DOC_A[3], "2", "pourcent")}])
            elif g == ("grand", "taille du marché"):
                h.update(sort="trouvee", rang="cabinet_cite", cabinet="Gartner", date_du_cabinet="2026", valeurs=[
                    {**per("A1"), "central": cit(A, 5, DOC_A[4], "3.2", "milliard")},
                    {**per("A2"), "central": cit(A, 5, DOC_A[4], "4.0", "milliard")},
                    {**per("A3"), "central": cit(A, 5, DOC_A[4], "5.0", "milliard")},
                    {**per("A4", mois=3), "central": cit(A, 5, DOC_A[4], "3.2", "milliard")},
                    {**per("A5", fin="2026-12-31"), "central": cit(A, 5, DOC_A[4], "3.2", "milliard")},
                    {**per("A9"), "central": cit(A, 5, DOC_A[4], "4.0", "milliard")}])
            elif g == ("grand", "part prise"):
                h.update(sort="pas_au_dossier", recherches=[{"ou": f"{A}, Outlook", "cherche": "part de marché",
                                                             "trouve": "la taille du marché seulement"}])
            elif g == ("grand", "chiffre d'affaires de la ligne"):
                h.update(sort="pas_au_dossier", recherches=[])
            elif g == ("petit", "taille du marché"):
                h.update(sort="trouvee", rang="societe", valeurs=[
                    {**per("A1"), "central": cit(A, 5, "The petit market was $3.2 billion in 2026.", "3.2",
                                                     "milliard")}])
            elif g == ("petit", "part prise"):
                h.update(sort="trouvee", rang="societe", valeurs=[
                    {**per("A1"), "central": cit("D9", 5, DOC_A[4], "3.2", "pourcent")}])
            elif g == ("cout_des_ventes", "part du chiffre d'affaires"):
                h.update(sort="trouvee", rang="societe", valeurs=[
                    {**per("A1"), "central": cit(A, 6, DOC_A[5], "41.5", "million")}])
            elif g == ("x", "taille du marché"):
                h.update(sort="trouvee", rang="societe", valeurs=[
                    {**per("A1"), "central": None, "bas": cit(A, 7, DOC_A[6], "100", "million"),
                     "haut": cit(A, 7, DOC_A[6], "120", "million")}])
            elif g == ("gamma", "ventes au pic"):
                h.update(sort="trouvee", rang="societe", valeurs=[
                    {"colonne": "", "central": cit(C_, 2, DOC_C[1], "1.5", "milliard")}])
            else:
                h.update(sort="pas_au_dossier", recherches=[{"ou": "tout le dossier", "cherche": q["grandeur"],
                                                             "trouve": "rien"}])
            out.append(h)
        if qs and qs[0]["ligne"] == "grand":
            out.append({"id": "H99", "sort": "pas_au_dossier"})
        return {"hypotheses": out}, Depense(modeles_usd=self.cout)


class _Echec(RuntimeError):
    def __init__(self, motif, depense):
        super().__init__(motif)
        self.depense = depense


import re  # noqa: E402

LIRE = [c for c in KF.commande if tuple(c.ligne) in {REP, GRAND, PETIT, CV, BX, GAMMA, EPS}
        and c.variable != "probabilite_de_succes"]


async def _l9(cout=0.01, plafond=None, echoue=("epsilon",), ref=None):
    d = await depot_l9()
    m = Simule(cout=cout, echoue=echoue)
    lu = await R.lire_le_dossier(d, KF, LIRE, modele=m, le="2026-12-22", auteur="m8-lot2", plafond_usd=plafond,
                                 referentiel_=ref)
    return lu, m


L9 = run(_l9())
lu9, m9 = L9 if L9 else (None, None)
ch9 = lu9.chemise if lu9 else None
fi9 = {(tuple(f.ligne), f.variable): f for f in (lu9.fiches if lu9 else ())}
ref9 = " | ".join(lu9.refus) if lu9 else ""


def f9(cle, var):
    return fi9.get((cle, var))


chk(lambda: [x.empreinte for x in ch9.documents] == ["doc-c", "doc-a", "doc-d", "doc-b"],
    "[L9] chemise : le dernier document de chaque genre d'abord (ordre des genres), puis les plus anciens ; un genre "
    "hors liste n'est pas lu")
chk(lambda: "L4: Revenue for the second quarter is expected" in ch9.texte and "=== D2 · comptes_intermediaires" in ch9.texte,
    "[L9] chemise : documents entiers, lignes numérotées")
chk(lambda: len(m9.messages) == 7 and all(x.startswith(ch9.texte + "\n\nHYPOTHÈSES") for x in m9.messages),
    "[L9] une lecture par ligne ; toutes commencent par la même chemise (cache)")
pv = f9(REP, "prevision_de_la_direction")
chk(lambda: pv.sort == R.TROUVEE and pv.valeurs[0].central == 280e6 and abs(pv.valeurs[0].bas - 274.4e6) < 1
    and abs(pv.valeurs[0].haut - 285.6e6) < 1 and "plus ou moins publié" in pv.motif
    and pv.pieces[0].periode == "second quarter" and pv.pieces[0].extrait == DOC_A[3],
    "[L9] prévision : 280,0 M$ ± 2 % publiés → 274,4 / 280 / 285,6 M$, pièce mot pour mot, période dite")
chk(lambda: R.verifier(pv, KF) == (), "[L9] une fiche lue juste ne porte aucun signal du code")
tm = f9(GRAND, "taille_du_marche")
chk(lambda: [v.colonne for v in tm.valeurs] == ["A1", "A2"] and tm.valeurs[0].central == 3.2e9
    and tm.pieces[0].cabinet == "Gartner" and tm.pieces[0].date == "2026" and tm.pieces[0].rang == R.CABINET_CITE
    and abs(tm.valeurs[0].bas - 3.2e9 * 0.65) < 1 and abs(tm.valeurs[0].haut - 3.2e9 * 1.15) < 1
    and "− 35 % / + 15 %" in tm.motif,
    "[L9] cabinet cité : nommé, daté ; chiffre seul → écart du rang, décalé vers le bas (− 35 % / + 15 %), nommé")
chk(lambda: "A3 : central — le chiffre '5.0' n'est pas écrit dans la phrase citée" in ref9,
    "[L9] un chiffre absent de la phrase citée est refusé, nommé", )
chk(lambda: "colonne 'A9' non commandée" in ref9, "[L9] une colonne non commandée est refusée")
chk(lambda: "A4 : période du chiffre de 3 mois, la colonne A4 en compte 12" in ref9,
    "[L9] le chiffre d'un trimestre n'est pas celui d'une année : refusé")
chk(lambda: "A5 : période du chiffre close le 2026-12-31, la colonne A5 le 2030-12-31" in ref9,
    "[L9] le chiffre d'une autre année : refusé")
chk(lambda: "fin 2026-12-31, 12 mois" in tm.pieces[0].periode, "[L9] la pièce garde la période datée par la source")
chk(lambda: "l'exercice qui se termine en 2026 (fin le 2026-12-31, 12 mois)" in m9.messages[1],
    "[L9] la question nomme un exercice par l'année où il se termine, et le date")
chk(lambda: a(R.verifier(tm, KF), "colonnes rendues"),
    "[L9] des colonnes manquantes restent signalées par le code (exception)")
pm = f9(GRAND, "part_de_marche")
chk(lambda: pm.sort == R.INTROUVABLE and pm.recherches[0].lieu == R.DOSSIER and "Outlook" in pm.recherches[0].requete,
    "[L9] pas au dossier : introuvable AU DOSSIER, recherches nommées")
chk(lambda: f9(GRAND, BASE) is None and "« pas au dossier » sans dire où" in ref9,
    "[L9] « pas au dossier » sans recherche nommée : refusé")
chk(lambda: f9(PETIT, "taille_du_marche") is None and "citation refusée par la base de connaissance" in ref9,
    "[L9] une paraphrase est refusée par M3 (mot pour mot)")
chk(lambda: f9(PETIT, "part_de_marche") is None and "document non montré 'D9'" in ref9,
    "[L9] un document non montré est refusé")
chk(lambda: f9(CV, "part_du_chiffre_affaires") is None and "échelle 'million' incompatible avec l'unité '%'" in ref9,
    "[L9] une échelle contraire à l'unité est refusée")
bx = f9(BX, "taille_du_marche")
chk(lambda: bx.valeurs[0].bas == 100e6 and bx.valeurs[0].haut == 120e6 and bx.valeurs[0].central == 110e6
    and "milieu de la fourchette publiée" in bx.motif, "[L9] fourchette seule : bas et haut cités, le milieu par le code")
gp = f9(GAMMA, "ventes_au_pic")
chk(lambda: gp.valeurs[0].central == 1.5e9 and abs(gp.valeurs[0].haut - 1.65e9) < 1 and abs(gp.valeurs[0].bas - 1.35e9) < 1 and "− 10 % / + 10 %" in gp.motif,
    "[L9] chiffre seul de la société : − 10 % / + 10 %, nommé")
chk(lambda: "hypothèse inconnue 'H99'" in ref9, "[L9] une hypothèse inconnue de la réponse est refusée")
chk(lambda: any("lecture en échec" in m for c, m in lu9.non_lues if tuple(c.ligne) == EPS)
    and abs(lu9.depense_usd - 0.07) < 1e-9, "[L9] une lecture en échec : hypothèses nommées non lues, dépense comptée")
L9b = run(_l9(cout=0.6, plafond=1.0, echoue=()))
lub = L9b[0] if L9b else None
chk(lambda: len(lub.appels) == 1 and len(lub.non_lues) == len(LIRE) - 1 and all("plafond" in m for _, m in lub.non_lues),
    "[L9] plafond : la lecture suivante n'est pas faite si la dépense faite plus la dernière le dépasse")
r_pl = copy.deepcopy(REF)
r_pl["dossier"]["caracteres_max"] = len("\n".join(["=== D1 · annonces_importantes · publié le 2026-10-01 · "
                                                   "https://ex.test/doc-c ==="] + [f"L{i}: {x}" for i, x in
                                                                                   enumerate(DOC_C, 1)])) + 1
L9c = run(_l9(ref=r_pl, echoue=()))
chc = L9c[0].chemise if L9c else None
chk(lambda: [x.empreinte for x in chc.documents] == ["doc-c"] and {e for e, _, _ in chc.omis} >= {"doc-a", "doc-b", "doc-d"}
    and all("plafond" in m for _, _, m in chc.omis), "[L9] plafond de la chemise : jamais un document coupé, chaque omis nommé")
r_bad = copy.deepcopy(REF)
r_bad["dossier"]["ecart_d_un_chiffre_seul"].pop("cabinet_cite")


def _refuse(r):
    try:
        RC.valider(r)
        return False
    except R.ReferentielInvalide:
        return True


chk(lambda: _refuse(r_bad), "[L1] refusé : dossier — un écart manquant pour un rang de source")
r_bad2 = copy.deepcopy(REF)
r_bad2["dossier"]["echelles"].pop("pourcent")
chk(lambda: _refuse(r_bad2), "[L1] refusé : dossier — échelles sans « pourcent »")

# ── [L10] arbitrages du 2026-12-22 après le lot 2 : pente des coûts, calendrier propre, écart d'un chiffre seul ──
RD_ = ("#couts", "recherche_developpement")
_MC = K.referentiel()["methodes_des_couts"]["part_du_chiffre_affaires"]
L_RD = K.Ligne(cle=RD_, nom="R&D", niveau=0, parent=None, genre=K.COUT, statut="",
               methodes=(K.Methode(id="part_du_chiffre_affaires", libelle="part", moteurs=tuple(_MC["moteurs"]),
                                   formule=_MC["formule"], convergence=tuple(_MC["convergence"])),))
H_RD = (K.Case(RD_, "part_du_chiffre_affaires", EX, K.PUBLIE, 0.19, 0.19, 0.19, (P,)),)
C_RD = (cmd(RD_, "part_du_chiffre_affaires", 0.2), cmd(RD_, "part_normative", 0.2, colonnes=("",)))
PIECE_LT = R.Piece(document="sha:lt", extrait="long-term R&D of 11% of revenue", rang=R.SOCIETE, date="2026-03-01")


def kp(cases=H_RD, commande=C_RD):
    return classeur(lignes=LIGNES + (L_RD,), cases=CASES + tuple(cases), commande=COMMANDE + tuple(commande))


A1_RD = fiche(RD_, "part_du_chiffre_affaires", 0.18, 0.20, 0.22, cols=("A1",))
LT_RD = fiche(RD_, "part_normative", 0.10, 0.11, 0.12, cols=("",), pieces=(PIECE_LT,))


def _var(fs, v="part_du_chiffre_affaires"):
    return next((f for f in fs if f.variable == v), None)


def pente_(k, fs):
    try:
        return RC.pente(k, fs)
    except Exception as exc:  # noqa: BLE001
        print(f"    (pente levée : {type(exc).__name__} {exc})")
        return (), {}


KP = kp()
FP, PR = pente_(KP, [A1_RD, LT_RD])
fp = _var(FP)
chk(lambda: [v.colonne for v in fp.valeurs] == list(A15) and fp.valeur("A1").central == 0.20
    and abs(fp.valeur("A2").central - 0.19) < 1e-12 and abs(fp.valeur("A5").central - 0.16) < 1e-12
    and abs(fp.valeur("A5").bas - (0.18 - 0.08 * 4 / 9)) < 1e-12 and abs(fp.valeur("A5").haut - (0.22 - 0.10 * 4 / 9)) < 1e-12,
    "[L10] pente : A2-A5 de l'année 1 (20 %) au long terme (11 %) atteint en année 10 — A2 19 %, A5 16 %, bornes sur leur pente")
chk(lambda: "pente" in fp.motif and "A2, A3, A4, A5" in fp.motif and PIECE_LT in fp.pieces and PIECE in fp.pieces
    and PR == {}, "[L10] la pente est nommée et porte les pièces des deux bouts")
chk(lambda: not a(R.verifier(fp, KP), "colonnes rendues"), "[L10] la fiche complétée a toutes ses colonnes")
A13 = R.Fiche(ligne=RD_, variable="part_du_chiffre_affaires", sort=R.TROUVEE, pieces=(PIECE,), recherches=(DOS,),
              valeurs=(R.Valeur("A1", 0.18, 0.20, 0.22), R.Valeur("A3", 0.25, 0.25, 0.25)))
fp3 = _var(pente_(KP, [A13, LT_RD])[0])
chk(lambda: fp3.valeur("A3").central == 0.25 and "A2, A4, A5" in fp3.motif and fp3.valeur("A2") is not None,
    "[L10] (a) une année publiée par la source n'est jamais remplacée par la pente")
fp0 = _var(pente_(KP, [A1_RD])[0])
chk(lambda: [v.colonne for v in fp0.valeurs] == ["A1"], "[L10] sans niveau de long terme : aucune pente")
KD = kp(commande=(cmd(RD_, "part_du_chiffre_affaires", 0.2), cmd(RD_, "part_normative", 0.2, colonnes=("",),
                                                                   debats=("programme",))))
FD, PD = pente_(KD, [A1_RD, LT_RD])
chk(lambda: [v.colonne for v in _var(FD).valeurs] == ["A1"]
    and "débat" in PD.get((RD_, "part_du_chiffre_affaires"), ""),
    "[L10] (c) une ligne touchée par un débat garde son calendrier propre : pas de pente, raison nommée")
KC = kp(cases=H_RD + (K.Case(RD_, "part_du_chiffre_affaires", TR, K.PUBLIE, 0.40, 0.40, 0.40, (P,)),))
FC, PC = pente_(KC, [A1_RD, LT_RD])
chk(lambda: [v.colonne for v in _var(FC).valeurs] == ["A1"]
    and "cassure" in PC.get((RD_, "part_du_chiffre_affaires"), ""),
    "[L10] (b) cassure dans l'historique publié (19 % → 40 %) : calendrier propre, pas de pente")
SC = synth(KC, [A1_RD, LT_RD], graine="g")
chk(lambda: any(t.fiche.ligne == RD_ and t.fiche.variable == "part_du_chiffre_affaires"
                and a(t.signaux, "calendrier propre") for t in SC.exceptions),
    "[L10] le calendrier propre est une exception de la synthèse, nommée")
SP = synth(KP, [A1_RD, LT_RD], graine="g")
chk(lambda: any(t.fiche.ligne == RD_ and t.fiche.variable == "part_du_chiffre_affaires" and t.issue == R.ENTREE_SEULE
                for t in SP.entrees_seules), "[L10] la ligne complétée par la pente entre seule (aucun signal)")


def ecart_(*a_):
    try:
        return RD.ecart_d_un_chiffre_seul(*a_)
    except Exception as exc:  # noqa: BLE001
        print(f"    (écart levé : {type(exc).__name__} {exc})")
        return (None, None, "")


eb, eh, em = ecart_(KF, "prevision_de_la_direction", "", R.SOCIETE, REF)
chk(lambda: abs(eb - (1 - 1000 / 1100)) < 1e-12 and abs(eh - (1200 / 1100 - 1)) < 1e-12 and "consensus" in em,
    "[L10] chiffre d'affaires seul : l'écart de la fourchette du consensus (1 000 / 1 100 / 1 200) remplace ± 10 %")
chk(lambda: ecart_(KF, "part_du_chiffre_affaires", "A1", R.SOCIETE, REF)[:2] == (0.1, 0.1),
    "[L10] une grandeur hors chiffre d'affaires garde l'écart du rang")
chk(lambda: ecart_(classeur(cases=CASES[:-1]), BASE, "A1", R.SOCIETE, REF)[:2] == (0.1, 0.1),
    "[L10] sans consensus au classeur : l'écart du rang")
r_deb = copy.deepcopy(REF)
r_deb["dossier"]["ecart_par_consensus"]["variables"] = []
chk(lambda: ecart_(KF, "prevision_de_la_direction", "", R.SOCIETE, r_deb)[:2] == (0.1, 0.1),
    "[L10] débrayage : liste vide → la règle simple")
chk(lambda: ecart_(KF, "taille_du_marche", "A1", R.CABINET_CITE, REF)[:2] == (0.35, 0.15),
    "[L10] chiffre d'un cabinet seul : décalé vers le bas (− 35 % / + 15 %)")
for quoi, chg in (("pente.cassure ≤ 1", lambda r: r["pente"].__setitem__("cassure", 1.0)),
                  ("pente : méthode inconnue", lambda r: r["pente"]["methodes"].__setitem__("inconnue", "part_normative")),
                  ("pente : long terme hors de la méthode",
                   lambda r: r["pente"]["methodes"].__setitem__("part_du_chiffre_affaires", "part_de_marche")),
                  ("écart d'un rang symétrique en nombre seul",
                   lambda r: r["dossier"]["ecart_d_un_chiffre_seul"].__setitem__("societe", 0.1)),
                  ("écart par consensus : variable inconnue",
                   lambda r: r["dossier"]["ecart_par_consensus"].__setitem__("variables", ["inconnue"]))):
    r_x = copy.deepcopy(REF)
    chg(r_x)
    chk(lambda: _refuse(r_x), f"[L1] refusé : {quoi}")


# ── [L11] lot 3 : la recherche au dehors (société fictive, collecte et modèle simulés) ──────────────
from app.modules.emetteurs import contrat as EM  # noqa: E402
from app.modules.recherche import dehors as RDH  # noqa: E402
from app.modules.recueil import contrat as M2  # noqa: E402
from app.modules.recueil import coeur as M2C  # noqa: E402

LE11 = "2026-12-22"
DOS_G = R.RechercheFaite(R.DOSSIER, "D1, Outlook — taille du marché", "rien")


def intro(cle, var, sujet="", recherches=(DOS_G,)):
    return R.Fiche(ligne=cle, variable=var, sort=R.INTROUVABLE, recherches=recherches, motif="pas au dossier",
                   sujet_au_dehors=sujet)


PROPOSE_G = "alpha widget global market size forecast billion dollars 2026 2030"   # 10 mots : le web ouvert n'a pas de plafond
FICHES_DOS = (
    fiche(GRAND, BASE, cols=("A1",)),                                     # trouvée au dossier : ne part pas
    intro(GRAND, "taille_du_marche", PROPOSE_G),                          # proposée par la lecture
    intro(GRAND, "part_de_marche", "alpha widget market share"),          # une part se calcule : ne part pas
    intro(PETIT, "taille_du_marche", "2026 / 12"),                         # sans lettre : écartée
    intro(BX, "taille_du_marche", PROPOSE_G),                             # même recherche : une seule demande
    intro(EPS, "taille_du_marche"),                                       # sans proposition : le code
    intro(("epsilon", "bis"), "taille_du_marche", "epsilon bis market size",
          recherches=(DEH, DOS_G)),                                       # déjà cherchée au dehors : ne repart pas
    intro(GAMMA, "ventes_au_pic", "gamma peak sales"),
    intro(GAMMA, "probabilite_de_succes", "gamma success rate"),          # classe de référence (lot 4)
)
LU_DOS = R.LectureDuDossier(emetteur="Fictive", chemise=R.Chemise((), (), ""), fiches=FICHES_DOS, refus=(),
                            non_lues=(), appels=(), depense_usd=0.0, version_referentiel=REF["version"])


def dem11(ref=None):
    try:
        return R.demandes_au_dehors(KF, LU_DOS, le=LE11, referentiel_=ref)
    except Exception as exc:  # noqa: BLE001
        print(f"    (demandes levées : {type(exc).__name__} {exc})")
        return ()


D11 = dem11()
par_h = {h: d for d in D11 for h in d.hypotheses}
chk(lambda: set(par_h) == {(GRAND, "taille_du_marche"), (PETIT, "taille_du_marche"), (BX, "taille_du_marche"),
                           (EPS, "taille_du_marche"), (GAMMA, "ventes_au_pic")},
    "[L11] I6 : au dehors, seulement les hypothèses rendues « pas au dossier » par la lecture du dossier, et dont la "
    "grandeur se publie au dehors (ni une part, ni une probabilité, ni une trouvée, ni une déjà cherchée au dehors)")
chk(lambda: par_h[(GRAND, "taille_du_marche")] is par_h[(BX, "taille_du_marche")] and len(D11) == 4
    and par_h[(GRAND, "taille_du_marche")].sujet == PROPOSE_G
    and par_h[(GRAND, "taille_du_marche")].origine == R.ORIGINE_LECTURE
    and par_h[(GRAND, "taille_du_marche")].genre == "chiffres_de_marche",
    "[L11] les mots proposés par la lecture du dossier d'abord ; une même recherche une seule fois")
dp = par_h.get((PETIT, "taille_du_marche"))
chk(lambda: dp.origine == R.ORIGINE_CODE and dp.sujet == "petit market size forecast" and "écartée : aucune lettre" in dp.ecartee,
    "[L11] une proposition que la collecte refuserait est écartée, nommée ; le code forme les mots (nom + termes)")
_neuf = "un deux trois quatre cinq six sept huit neuf"
chk(lambda: RDH.motif_sujet(_neuf, None) == "" and RDH.motif_sujet(_neuf, 8) == "9 mots proposés, la collecte en admet 8"
    and RDH.motif_sujet("2026", None) == "aucune lettre",
    "[L11] la règle de la collecte : le plafond du genre s'il en a un (aucun au web ouvert), une lettre toujours")
chk(lambda: par_h[(EPS, "taille_du_marche")].sujet == "epsilon market size forecast"
    and par_h[(GAMMA, "ventes_au_pic")].genre == "chiffres_sur_la_societe",
    "[L11] sans proposition : les mots du code ; la grandeur choisit le genre de la collecte")
chk(lambda: all(d.depuis == "2025-06-22" for d in D11), "[L11] une publication de plus de 18 mois n'est pas demandée")
chk(lambda: RDH.sujet_du_code(KF, REP, "revenue consensus analysts", 8) == "revenue consensus analysts"
    and RDH.sujet_du_code(KF, ("gamma", "x" * 3), "peak sales estimate", 8) == "gamma xxx peak sales estimate"
    and RDH.sujet_du_code(KF, ("un deux trois quatre cinq six", ""), "market size forecast", 8)
    == "un deux trois quatre cinq market size forecast"
    and RDH.sujet_du_code(KF, ("un deux trois quatre cinq six", ""), "market size forecast", None)
    == "un deux trois quatre cinq six market size forecast",
    "[L11] une ligne de la société ne nomme aucun marché (les termes seuls) ; le nom est raccourci, jamais les termes")


def _acceptee(d):
    try:
        M2C.valider(d.demande("Fictive"))
        return True
    except M2.DemandeRefusee:
        return False


chk(lambda: D11 and all(_acceptee(d) for d in D11), "[L11] chaque demande est acceptée par la collecte (M2)")
r_off = copy.deepcopy(REF)
r_off["dehors"]["sujet_propose"] = False
chk(lambda: {d.sujet for d in dem11(r_off)} == {"grand market size forecast", "petit market size forecast",
                                                "x market size forecast", "epsilon market size forecast",
                                                "gamma peak sales estimate"},
    "[L11] interrupteur coupé : les seuls mots du code (ordre 0)")

# La collecte (simulée : un recueil comme M2 le rend), les lectures de M3, la fiche de l'émetteur.
NEWS = ["Widgets weekly", "According to IDC, the alpha widget market will reach $5.0 billion in 2026.",
        "The alpha widget market is about $5.5 billion, our reporter estimates.",
        "Analysts at Gartner see the market at $4.8 billion in 2026."]
TIERS = ["Autre Corp investor news", "We estimate the alpha widget market at $6.0 billion in 2027."]
OWN = ["Fictive news", "Fictive expects gamma peak sales of $2.0 billion."]
SECRET = ["Unknown blog", "The widget market will be $9.0 billion in 2026."]
DOCS11 = {"news-1": ("chiffres_de_marche", "https://news.test/widgets", "2026-11-01", NEWS),
          "ir-tiers": ("chiffres_de_marche", "https://ir.autre.test/pr", "2026-10-01", TIERS),
          "blog": ("chiffres_de_marche", "https://inconnu.test/x", "2026-10-15", SECRET),
          "own-1": ("chiffres_sur_la_societe", "https://fictive.test/news/1", "2026-09-01", OWN),
          "dup-1": ("annonces_importantes", "https://fictive.test/news/2", "2026-08-01", ["Already in the file."]),
          "non-lu": ("chiffres_de_marche", "https://news.test/pas-lu", "2026-11-02", [])}


def _doc(e):
    genre, adr, publie, _ = DOCS11[e]
    return M2.Document(empreinte=e, emetteur="Fictive", genre=genre,
                       provenance=M2.Provenance(adaptateur="web", adresse=adr, publie_le=publie),
                       type_media="text/html", taille=10, qualification=M2.Qualification(admise=True, niveau="B", motif=""),
                       collecte_le=LE11)


def recueil11(demandes):
    sujets = {d.sujet: d for d in demandes}
    reps = []
    g = sujets.get(PROPOSE_G)
    if g:
        reps.append(M2.Reponse(demande=g.demande("Fictive"), documents=tuple(_doc(e) for e in ("news-1", "ir-tiers", "blog",
                                                                                            "dup-1", "non-lu")),
                               indisponibilite=None, depense=Depense(), collecte_le=LE11))
    p_ = sujets.get("petit market size forecast")
    if p_:
        reps.append(M2.Reponse(demande=p_.demande("Fictive"), documents=(), depense=Depense(), collecte_le=LE11,
                               indisponibilite=M2.Indisponibilite(genre=p_.genre, emetteur="Fictive",
                                                                  raison="rien_publie", detail="aucun résultat")))
    gm = sujets.get("gamma peak sales")
    if gm:
        reps.append(M2.Reponse(demande=gm.demande("Fictive"), documents=(_doc("own-1"),), indisponibilite=None,
                               depense=Depense(), collecte_le=LE11))
    return M2.Recueil(emetteur="Fictive", reponses=tuple(reps))      # epsilon : pas encore collectée


async def monde11():
    d = M3.DepotMemoire()
    for e, (genre, adr, publie, lignes) in DOCS11.items():
        if not lignes:
            continue          # « non-lu » : rapporté par la collecte, pas encore lu par M3
        lec, _ = lecture_m3(e, genre, publie, lignes)
        await d.ranger_lecture({**lec, "adresse": adr}, lignes)
    ed = EM.DepotMemoire()
    await EM.etablir_fiche(ed, "Fictive", raison_sociale="Fictive Corp", auteur=EM.UTILISATEUR, motif="ouverture",
                           le=LE11, lieux=[("site", "fictive.test")])
    await EM.admettre_source(ed, source="news.test", portee=EM.PORTEE_GENERALE, natures=["interpretation"],
                             niveau="B", auteur=EM.UTILISATEUR, motif="presse admise", le=LE11)
    await EM.admettre_pages_investisseurs(ed, ["https://ir.autre.test/pr"], le=LE11)
    return d, await EM.lire_fiche(ed, "Fictive")


class Simule11:
    """Le modèle simulé du dehors : il lit les documents (en tête), puis la consigne, puis les hypothèses."""

    def __init__(self, cout=0.01):
        self.messages, self.systemes, self.cout = [], [], cout

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        self.messages.append(message)
        self.systemes.append(consigne)
        qs = json.loads(message.split("HYPOTHÈSES À CHERCHER\n", 1)[1])
        ids = dict(re.findall(r"^=== (D\d+) · \S+ · publié le \S+ · (\S+) ===$", message, re.M))
        par = {v: k for k, v in ids.items()}
        N, T, O = (par.get(x, "D?") for x in ("https://news.test/widgets", "https://ir.autre.test/pr",
                                              "https://fictive.test/news/1"))
        out = []
        for q in qs:
            h = {"id": q["id"]}
            if q["ligne"] == "grand":
                h.update(sort="trouvee", cabinet="IDC", date_du_cabinet="2026-10", valeurs=[
                    {**per("A1"), "central": cit(N, 2, NEWS[1], "5.0", "milliard")},
                    {**per("A2"), "central": cit(T, 2, TIERS[1], "6.0", "milliard")}])
            elif q["ligne"] == "x":
                h.update(sort="trouvee", cabinet="Gartner", valeurs=[
                    {**per("A1"), "central": cit(N, 2, NEWS[1], "5.0", "milliard")}])
            elif q["ligne"] == "petit":       # jamais montrée : rien n'a été rapporté pour elle
                h.update(sort="pas_au_dehors", recherches=[{"ou": "D1", "cherche": "x", "trouve": "rien"}])
            elif q["ligne"] == "gamma":
                h.update(sort="trouvee", cabinet="", valeurs=[
                    {"colonne": "", "central": cit(O, 2, OWN[1], "2.0", "milliard")}])
            out.append(h)
        return {"hypotheses": out}, Depense(modeles_usd=self.cout)


async def _l11(demandes=D11, cabinet_absent=False):
    d, fe = await monde11()
    m = Simule11()
    if cabinet_absent:
        orig = m.completer

        async def sans(**kw):
            o, dep = await orig(**kw)
            for h in o["hypotheses"]:
                h["cabinet"] = ""
            return o, dep
        m.completer = sans  # type: ignore[method-assign]
    lu = await R.lire_le_dehors(d, KF, LU_DOS, demandes, recueil11(demandes), modele=m, le=LE11, auteur="m8-lot3",
                                raison_sociale="Fictive Corp", fiche_emetteur=fe)
    return lu, m


L11 = run(_l11())
lu11, m11 = L11 if L11 else (None, None)
fi11 = {(tuple(f.ligne), f.variable): f for f in (lu11.fiches if lu11 else ())}
ref11 = " | ".join(lu11.refus) if lu11 else ""
ch11 = lu11.chemise if lu11 else None
chk(lambda: [x.empreinte for x in ch11.documents] == ["news-1", "ir-tiers", "own-1"]
    and any(e == "blog" and "source non admise" in m for e, _, m in ch11.omis),
    "[L11] chemise : les documents rapportés, dans l'ordre des demandes ; une source non admise n'est pas montrée, nommée")
chk(lambda: any(e == "dup-1" and m == "déjà au dossier (lu comme annonces_importantes)" for e, _, m in ch11.omis)
    and any(e == "non-lu" and "pas encore lu" in m for e, _, m in ch11.omis),
    "[L11] I7 : un document rapporté que le dossier avait déjà est nommé « déjà au dossier » ; un non lu, nommé")
chk(lambda: len(m11.messages) == 3 and all(x.startswith("SOCIÉTÉ : Fictive Corp\n\nDOCUMENTS TROUVÉS AU DEHORS")
                                           for x in m11.messages)
    and len({x.split("HYPOTHÈSES À CHERCHER", 1)[0] for x in m11.messages}) == 1
    and all(x.index("=== D1") < x.index("CONSIGNE.") < x.index("HYPOTHÈSES À CHERCHER") for x in m11.messages)
    and set(m11.systemes) == {REF["dehors"]["systeme"]},
    "[L11] une lecture par ligne qui a des documents ; même début (cache), documents en tête puis la consigne")
chk(lambda: all("moins de 45 jours de ce 31 décembre" in x and "{jours_d_ecart}" not in x for x in m11.messages),
    "[L11] la consigne dit au modèle l'écart de dates que le code accepte (lu au référentiel)")
tg = fi11.get((GRAND, "taille_du_marche"))
chk(lambda: tg.sort == R.TROUVEE and [p.rang for p in tg.pieces] == [R.CABINET_CITE, R.TIERS_PUBLIE]
    and tg.pieces[0].cabinet == "IDC" and tg.pieces[0].date == "2026-10" and tg.pieces[1].cabinet == ""
    and abs(tg.valeur("A1").bas - 5e9 * 0.65) < 1 and abs(tg.valeur("A2").bas - 6e9 * 0.85) < 1,
    "[L11] le rang de chaque source par le code : presse citant un cabinet nommé dans la phrase (− 35 % / + 15 %), "
    "page investisseurs d'une autre société = tiers publié (± 15 %)")
chk(lambda: [x.lieu for x in tg.recherches] == [R.DOSSIER, R.DEHORS, R.DEHORS] and PROPOSE_G in tg.recherches[1].requete
    and "D1" in tg.recherches[1].rendu and not a(R.verifier(tg, KF), "avant le dossier"),
    "[L11] une fiche du dehors porte la recherche du dossier, puis celle du dehors (mots, ce qu'elle a rapporté)")
chk(lambda: fi11.get((BX, "taille_du_marche")) is None and "« Gartner » n'est pas nommé dans la phrase citée" in ref11,
    "[L11] un cabinet qui n'est pas nommé dans la phrase citée : refusé, nommé")
gp11 = fi11.get((GAMMA, "ventes_au_pic"))
chk(lambda: gp11.pieces[0].rang == R.SOCIETE and "− 10 % / + 10 %" in gp11.motif,
    "[L11] un lieu de la fiche est la société, même trouvé au dehors")
pt = fi11.get((PETIT, "taille_du_marche"))
chk(lambda: pt.sort == R.INTROUVABLE and [x.lieu for x in pt.recherches] == [R.DOSSIER, R.DEHORS]
    and "rien rapporté : rien_publie" in pt.recherches[1].rendu and not any('"petit"' in x for x in m11.messages),
    "[L11] I5 : rien rapporté → introuvable sans lecture, le dossier puis le dehors nommés")
ep = fi11.get((EPS, "taille_du_marche"))
chk(lambda: ep.sort == R.INTROUVABLE and "pas encore collectée" in ep.recherches[-1].rendu,
    "[L11] une demande sans réponse de la collecte : « pas encore collectée », nommée")
L11b = run(_l11(cabinet_absent=True))
r11b = " | ".join(L11b[0].refus) if L11b else ""
chk(lambda: "aucun n'est nommé" in r11b and (GAMMA, "ventes_au_pic") in {(tuple(f.ligne), f.variable) for f in L11b[0].fiches},
    "[L11] un chiffre de presse sans cabinet ni fournisseur nommé : refusé (l'estimation d'un auteur ne compte pas)")
pas = run(_l11(demandes=tuple(d for d in D11 if d.sujet == "petit market size forecast")))
chk(lambda: pas and len(pas[1].messages) == 0 and pas[0].depense_usd == 0,
    "[L11] rien à lire : aucun appel au modèle, rien dépensé")
passage = R.fiches_du_passage(LU_DOS, lu11) if lu11 else ()
chk(lambda: len(passage) == len(FICHES_DOS) and tg in passage
    and fiche(GRAND, BASE, cols=("A1",)) in passage, "[L11] les fiches du passage : celles du dehors remplacent les siennes")


async def _au_dehors_lu():
    h = {"id": "H1", "sort": "pas_au_dossier", "recherches": [{"ou": "D1", "cherche": "taille", "trouve": "rien"}],
         "au_dehors": "  alpha  widget market size "}
    f, _ = await RD._fiche(None, h, cmd(GRAND, "taille_du_marche", 0.5), classeur=KF, docs={}, r=REF,
                           emetteur="Fictive", auteur="t", le=LE11)
    return f


fa = run(_au_dehors_lu())
chk(lambda: fa.sujet_au_dehors == "alpha widget market size", "[L11] la lecture du dossier garde les mots proposés pour le dehors")
for quoi, chg in (("dehors : genre sans sujet obligatoire",
                   lambda r: r["dehors"]["variables"]["taille_du_marche"].__setitem__("genre", "annonces_importantes")),
                  ("dehors : variable inconnue", lambda r: r["dehors"]["variables"].__setitem__("inconnue", {
                      "genre": "chiffres_de_marche", "termes": "x"})),
                  ("dehors : termes vides", lambda r: r["dehors"]["variables"]["taille_du_marche"].__setitem__(
                      "termes", " ")),
                  ("approche : genre au dehors inconnu", lambda r: r["approche"].__setitem__("genre_au_dehors", "x")),
                  ("approche : genre au dehors sans sujet obligatoire",
                   lambda r: r["approche"].__setitem__("genre_au_dehors", "liste_des_programmes_ou_produits"))):
    r_x = copy.deepcopy(REF)
    chg(r_x)
    chk(lambda: _refuse(r_x), f"[L1] refusé : {quoi}")


# ── [L12] lot 4 : approcher ce qu'on ne trouve pas (société fictive, pur) ───────────────────────────
DOC_A, DOC_B = "sha:epidemio", "sha:prix"


def pc(doc=DOC_A, ext="cited figure"):
    return R.Piece(document=doc, extrait=ext, rang=R.TIERS_PUBLIE, date="2026-10-01")


def ing(nom, unite, b, c, h, sort=R.TROUVEE, col="", doc=DOC_A, **kw):
    kw.setdefault("pieces", (pc(doc),) if sort in (R.TROUVEE, R.ESTIMEE) else ())
    if sort == R.INTROUVABLE:
        kw.setdefault("recherches", (DEH,))
    vals_ = () if sort in (R.INTROUVABLE, R.MODELISEE) else (
        tuple(R.Valeur(x, b, c, h) for x in col) if isinstance(col, tuple) else (R.Valeur(col, b, c, h),))
    return R.Ingredient(nom=nom, unite=unite, sort=sort, valeurs=vals_, **kw)


def modele(cible, *ings, motif="ventes au pic introuvables au dossier et au dehors"):
    return R.Modelisation(cible=cible, ingredients=tuple(ings), motif=motif)


PATIENTS = ing("patients éligibles", "unités", 8000, 10000, 12000)
TRAITES = ing("part traitée", "(0-1)", 0.2, 0.3, 0.4)
PRIX_M = ing("prix mensuel", "$/unité/mois", 8000, 10000, 12000, doc=DOC_B)
INTRO_G = fiche(GAMMA, "ventes_au_pic", sort=R.INTROUVABLE, cols=("",), recherches=(DOS, DEH))


def modeliser_(m, f=INTRO_G, k=KF, ref=None):
    try:
        return R.modeliser(f, m, k, referentiel_=ref)
    except Exception as exc:  # noqa: BLE001
        print(f"    (modéliser levé : {type(exc).__name__} {exc})")
        return None


def evaluer_(m, var="ventes_au_pic", cols=("",), ref=None):
    try:
        return R.evaluer(m, variable=var, colonnes=cols, referentiel_=ref)
    except Exception as exc:  # noqa: BLE001
        print(f"    (évaluer levé : {type(exc).__name__} {exc})")
        return None


m1 = modele("gamma × ventes au pic", PATIENTS, TRAITES, PRIX_M)
f1 = modeliser_(m1)
v1 = f1.valeur("") if f1 else None
chk(lambda: f1.sort == R.ESTIMEE and f1.methode == R.METHODE_MODELISATION and abs(v1.central - 3.6e8) < 1
        and abs(v1.bas - 8000 * 0.2 * 8000 * 12) < 1 and abs(v1.haut - 12000 * 0.4 * 12000 * 12) < 1,
        "[L12] une grandeur introuvable approchée par le produit de ses ingrédients (mois → an, bas × bas, haut × haut)")
chk(lambda: {p.document for p in f1.pieces} == {DOC_A, DOC_B} and f1.recherches[:2] == (DOS, DEH)
        and f1.modelisation is m1, "[L12] la fiche porte les pièces de toutes les feuilles, ses recherches et sa modélisation")
chk(lambda: not any("modélis" in x or "unités" in x or "calcule" in x for x in sig(f1)),
        "[L12] une modélisation juste ne porte aucun signal du code")
f_mal = modeliser_(modele("gamma", PATIENTS, TRAITES))
chk(lambda: f_mal.sort == R.INTROUVABLE and "ne se composent pas" in f_mal.motif and not f_mal.valeurs,
        "[L12] des unités qui ne se composent pas jusqu'à la grandeur : aucune valeur, motif nommé")
chk(lambda: f_mal is not None and a(R.verifier(R.Fiche(ligne=GAMMA, variable="ventes_au_pic", sort=R.ESTIMEE,
        valeurs=(R.Valeur("", 1, 2, 3),), pieces=(PIECE,), recherches=(DOS,), methode="modelisation",
        modelisation=f_mal.modelisation), KF), "ne se composent pas"),
        "[L12] verifier rejoue une modélisation portée (unités) au lieu de la croire")
f_faux = R.Fiche(ligne=GAMMA, variable="ventes_au_pic", sort=R.ESTIMEE, valeurs=(R.Valeur("", 1, 2, 3),),
                 pieces=f1.pieces if f1 else (), recherches=(DOS,), methode="modelisation", modelisation=m1)
chk(lambda: a(sig(f_faux), "valeurs différentes"), "[L12] des valeurs autres que celles du code sont signalées")

# Profondeur : un ingrédient modélisé à son tour (étage 2), puis un étage de trop.
traites_mod = ing("part traitée", "(0-1)", 0, 0, 0, sort=R.MODELISEE, modelisation=modele(
    "part traitée", ing("part des patients diagnostiqués", "(0-1)", 0.5, 0.6, 0.7, doc="sha:diag"),
    ing("part prise aux traitements existants", "(0-1)", 0.4, 0.5, 0.6), motif="part traitée introuvable"))
f2 = modeliser_(modele("gamma", PATIENTS, traites_mod, PRIX_M))
chk(lambda: f2.sort == R.ESTIMEE and abs(f2.valeur("").central - 10000 * 0.3 * 10000 * 12) < 1,
        "[L12] un ingrédient introuvable modélisé à son tour (étage 2) : sa valeur entre dans le produit")
chk(lambda: "sha:diag" in {p.document for p in f2.pieces},
        "[L12] la fiche porte les pièces des feuilles de l'étage 2")
trop = ing("part des patients diagnostiqués", "(0-1)", 0, 0, 0, sort=R.MODELISEE, modelisation=modele(
    "diagnostic", ing("a", "(0-1)", 0.5, 0.6, 0.7), ing("b", "(0-1)", 0.9, 1, 1), motif="introuvable"))
traites_3 = ing("part traitée", "(0-1)", 0, 0, 0, sort=R.MODELISEE, modelisation=modele(
    "part traitée", trop, ing("part prise", "(0-1)", 0.4, 0.5, 0.6), motif="introuvable"))
e3 = evaluer_(modele("gamma", PATIENTS, traites_3, PRIX_M))
chk(lambda: a(e3.signaux, "au-delà de la profondeur 2") and not e3.valeurs,
        "[L12] un troisième étage dépasse la profondeur du référentiel : signalé, aucune valeur")
r_p = copy.deepcopy(REF)
r_p["modelisation"]["profondeur_max"] = 1
e_p = evaluer_(modele("gamma", PATIENTS, traites_mod, PRIX_M), ref=r_p)
chk(lambda: a(e_p.signaux, "au-delà de la profondeur 1"), "[L12] la profondeur se lit au référentiel (1 : l'étage 2 est de trop)")
e_i1 = evaluer_(modele("gamma", PATIENTS, ing("part traitée", "(0-1)", 0, 0, 0, sort=R.INTROUVABLE), PRIX_M))
chk(lambda: a(e_i1.manques, "à modéliser") and not e_i1.valeurs,
        "[L12] un ingrédient introuvable avant la profondeur maximale : manque « à modéliser »")
traites_i2 = ing("part traitée", "(0-1)", 0, 0, 0, sort=R.MODELISEE, modelisation=modele(
    "part traitée", ing("diagnostic", "(0-1)", 0, 0, 0, sort=R.INTROUVABLE), ing("part prise", "(0-1)", 0.4, 0.5, 0.6),
    motif="introuvable"))
e_i2 = evaluer_(modele("gamma", PATIENTS, traites_i2, PRIX_M))
chk(lambda: a(e_i2.manques, "classe de référence attendue"),
        "[L12] introuvable à la profondeur maximale : une estimation sur une classe de référence est attendue")
classe_tot = ing("part traitée", "(0-1)", 0.2, 0.3, 0.4, sort=R.ESTIMEE, methode=R.METHODE_CLASSE)
chk(lambda: a(evaluer_(modele("gamma", PATIENTS, classe_tot, PRIX_M)).signaux, "avant la profondeur maximale"),
        "[L12] une classe de référence avant la profondeur maximale est signalée (pouvait être modélisée)")
traites_c2 = ing("part traitée", "(0-1)", 0, 0, 0, sort=R.MODELISEE, modelisation=modele(
    "part traitée", ing("diagnostic", "(0-1)", 0.5, 0.6, 0.7, sort=R.ESTIMEE, methode=R.METHODE_CLASSE),
    ing("part prise", "(0-1)", 0.4, 0.5, 0.6), motif="introuvable"))
e_c2 = evaluer_(modele("gamma", PATIENTS, traites_c2, PRIX_M))
chk(lambda: not e_c2.signaux and not e_c2.manques and e_c2.valeurs,
        "[L12] une classe de référence à la profondeur maximale passe sans signal")
e_nd = evaluer_(modele("x", PATIENTS, TRAITES), var="croissance_de_long_terme")
chk(lambda: a(e_nd.signaux, "n'a pas de dimension") and not e_nd.valeurs,
        "[L12] une variable sans dimension (une croissance) ne se modélise pas par un produit")
chk(lambda: a(evaluer_(modele("x", PATIENTS)).signaux, "au moins 2 ingrédients"),
        "[L12] une modélisation décompose (au moins deux ingrédients)")
e_u = evaluer_(modele("x", PATIENTS, ing("prix", "€/boîte", 1, 1, 1)))
chk(lambda: a(e_u.signaux, "unité inconnue") and a(e_u.manques, "unité inconnue empêche le calcul") and not e_u.valeurs, "[L12] une unité hors de la liste fermée : aucune valeur")
e_s = evaluer_(modele("x", PATIENTS, ing("part", "(0-1)", 0.3, 0.3, 0.3, pieces=()), PRIX_M))
chk(lambda: a(e_s.signaux, "valeur sans pièce"), "[L12] un ingrédient trouvé sans pièce est signalé")
# Colonne par colonne (marché d'une ligne vendue, années A1-A5).
marche = modele("grand × marché", ing("clients", "clients", 90, 100, 110, col=A15),
                ing("dépense par client", "$/client/an", 2.0, 2.0, 2.0))
e_col = evaluer_(marche, var="taille_du_marche", cols=A15)
chk(lambda: [v.colonne for v in e_col.valeurs] == list(A15) and abs(e_col.valeurs[0].central - 200) < 1e-9,
        "[L12] colonne par colonne : un ingrédient par année et un ingrédient constant")
e_col2 = evaluer_(modele("x", ing("clients", "clients", 90, 100, 110, col=("A1", "A2")),
                        ing("dépense par client", "$/client/an", 2, 2, 2)), var="taille_du_marche", cols=A15)
chk(lambda: a(e_col2.trous, "pas de valeur pour A3") and not e_col2.manques
    and [v.colonne for v in e_col2.valeurs] == ["A1", "A2"],
        "[L12] une colonne qu'un ingrédient ne couvre pas reste vide, nommée ; les colonnes couvertes gardent leur valeur (Q9)")
e_col3 = evaluer_(modele("x", ing("clients", "clients", 90, 100, 110, col=("B1",)),
                        ing("dépense par client", "$/client/an", 2, 2, 2)), var="taille_du_marche", cols=A15)
chk(lambda: a(e_col3.manques, "pas de valeur pour A1") and not e_col3.valeurs,
        "[L12] aucune colonne couverte : un manque nommé, aucune valeur")

# Classe de référence.
def obs(n, v, doc="sha:cas"):
    return R.Observation(nom=n, valeur=v, piece=pc(doc + n))


cl = R.classe_de_reference("délai phase 3 → lancement", "an",
                           [obs("A", 1.0), obs("B", 2.0), obs("C", 3.0), obs("D", 4.0), obs("a", 9.0)])
vc = cl.valeur("")
chk(lambda: cl.sort == R.ESTIMEE and cl.methode == R.METHODE_CLASSE and (vc.bas, vc.central, vc.haut) == (1.75, 2.5, 3.25)
        and len(cl.pieces) == 4, "[L12] classe de référence : quartiles des cas, un cas par nom (A = a)")
cl2 = R.classe_de_reference("x", "an", [obs("A", 1.0), obs("B", 2.0)])
chk(lambda: cl2.sort == R.INTROUVABLE and "trop petite" in cl2.motif, "[L12] une classe de référence trop petite est introuvable, nommée")

# Clé de répartition : un chiffre publié pour GRAND et PETIT réunis.
REUNI = R.ChiffreReuni(variable="taille_du_marche", lignes=(GRAND, PETIT), valeurs=vals(900.0, 1000.0, 1100.0),
                       pieces=(pc("sha:reuni"),))


def part(cle_, assiette, intensite=None, doc_a="sha:base", doc_i="sha:duree"):
    fs = [("assiette", ing("unités servies", "unités", assiette, assiette, assiette, doc=doc_a))]
    if intensite is not None:
        fs.append(("intensite", ing("durée d'usage", "mois", intensite, intensite, intensite, doc=doc_i)))
    return R.PartDeCle(ligne=cle_, facteurs=tuple(fs))


def repartir_(parts, reuni=REUNI, ref=None):
    try:
        return R.repartir(reuni, parts, KF, referentiel_=ref)
    except Exception as exc:  # noqa: BLE001
        print(f"    (répartir levé : {type(exc).__name__} {exc})")
        return None


rp = repartir_([part(GRAND, 300, 2), part(PETIT, 100, 1)])
fg = {tuple(f.ligne): f for f in (rp.fiches if rp else ())}
chk(lambda: rp.roles == ("assiette", "intensite") and abs(fg[GRAND].valeur("A1").central - 1000 * 6 / 7) < 1e-6
        and abs(sum(f.valeur("A3").central for f in fg.values()) - 1000) < 1e-6 and not rp.repere,
        "[L12] clé : assiette × intensité, part de chaque ligne, la somme des parts égale le chiffre réuni")
chk(lambda: all(f.sort == R.ESTIMEE and f.methode == R.METHODE_CLE and f.pieces[0].document == "sha:reuni"
                and not a(sig(f), "colonnes rendues") for f in fg.values()),
        "[L12] clé : une fiche estimée par ligne, pièce du chiffre réuni puis de la clé, colonnes commandées")
r_s = copy.deepcopy(REF)
r_s["modelisation"]["repartition"]["raffinement"] = False
rp_s = repartir_([part(GRAND, 300, 2), part(PETIT, 100, 1)], ref=r_s)
chk(lambda: rp_s.roles == ("assiette",) and abs(rp_s.fiches[0].valeur("A1").central - 750) < 1e-6,
        "[L12] raffinement débrayé : la clé par l'assiette seule (règle simple)")
rp_d = repartir_([part(GRAND, 300, 2), part(PETIT, 100, 1, doc_i="sha:autre")])
chk(lambda: rp_d.roles == ("assiette",) and a(rp_d.signaux, "raffinement « intensite » non pris"),
        "[L12] un raffinement de deux sources différentes n'est pas pris : règle simple, nommé")
rp_m = repartir_([part(GRAND, 300, 2), R.PartDeCle(ligne=PETIT, facteurs=())])
chk(lambda: rp_m.repere and not rp_m.fiches and a(rp_m.signaux, "repère"),
        "[L12] clé simple incomplète : pas de découpage, le chiffre réuni reste un repère")
rp_ds = repartir_([part(GRAND, 300), part(PETIT, 100, doc_a="sha:autre")])
chk(lambda: rp_ds.repere and a(rp_ds.signaux, "sources différentes"),
        "[L12] une assiette lue chez deux sources différentes n'est pas une clé")
rp_hc = repartir_([part(GRAND, 300), part(GAMMA, 100)],
                  reuni=R.ChiffreReuni("taille_du_marche", (GRAND, GAMMA), vals(1, 1, 1), (pc(),)))
chk(lambda: rp_hc.repere and a(rp_hc.signaux, "n'est pas demandée"), "[L12] une ligne qui ne commande pas la variable : refus nommé")

# Consensus reconstitué.
def prev(courtier, col, v, d):
    return R.PrevisionNommee(courtier=courtier, colonne=col, valeur=v, date=d, piece=pc("sha:" + courtier + d))


PREV = [prev("Truist", "A1", 900.0, "2026-10-01"), prev("Truist", "A1", 989.0, "2026-11-01"),
        prev("Evercore", "A1", 2800.0, "2026-12-01"), prev("Leerink", "A1", 1500.0, "2026-10-15"),
        prev("Ancien", "A1", 2000.0, "2026-06-01"), prev("", "A1", 1.0, "2026-12-01"),
        prev("Futur", "A1", 1.0, "2027-01-15"), prev("Truist", "A2", 1200.0, "2026-11-01")]


def cons_(ps, ref=None):
    try:
        return R.consensus_reconstitue(ps, le="2026-12-22", referentiel_=ref)
    except Exception as exc:  # noqa: BLE001
        print(f"    (consensus levé : {type(exc).__name__} {exc})")
        return None


cr = cons_(PREV)
va1 = cr.fiche.valeur("A1") if cr and cr.fiche else None
chk(lambda: (va1.bas, va1.haut) == (989.0, 2800.0) and abs(va1.central - (989 + 2800 + 1500) / 3) < 1e-9
        and cr.fiche.methode == R.METHODE_CONSENSUS and "3 courtiers" in cr.fiche.motif,
        "[L12] consensus reconstitué : bas, moyenne, haut des trois courtiers nommés (le plus récent de chacun)")
motifs = {(p.courtier, p.date): m for p, m in (cr.ecartees if cr else ())}
chk(lambda: "plus récente" in motifs.get(("Truist", "2026-10-01"), "") and "3 mois" in motifs.get(("Ancien", "2026-06-01"), "")
        and "non nommé" in motifs.get(("", "2026-12-01"), "") and "après" in motifs.get(("Futur", "2027-01-15"), ""),
        "[L12] écartées et nommées : ancienne du même courtier, plus de 3 mois, courtier non nommé, datée après le jour")
chk(lambda: cr.fiche.valeur("A2") is None and [p.courtier for p in cr.reperes_seuls] == ["Truist"],
        "[L12] sous trois courtiers, une colonne garde ses prévisions comme repères nommés")
r_c = copy.deepcopy(REF)
r_c["consensus_reconstitue"]["courtiers_min"] = 4
chk(lambda: cons_(PREV, ref=r_c).fiche is None, "[L12] le minimum de courtiers se lit au référentiel")

# Méthode de rechange d'une ligne (rejeu de M7).
INTRO_T = fiche(GRAND, "taille_du_marche", sort=R.INTROUVABLE, recherches=(DOS, DEH))


def rech(methode_, fiches_, motif="la taille du marché n'est publiée nulle part, la dépense des clients l'est"):
    try:
        return R.rechange(KF, GRAND, methode_, motif, fiches_)
    except Exception as exc:  # noqa: BLE001
        print(f"    (rechange levée : {type(exc).__name__} {exc})")
        return None


rc = rech("depense_des_clients_et_part", [INTRO_T])
chk(lambda: not rc.refus and rc.geste.genre == K.CHANGER_METHODE and {"depense_des_clients", "part_consacree"} <= {
        c.variable for c in rc.nouvelles}, "[L12] rechange : le geste de M7 rejoué, les hypothèses nouvelles commandées")
chk(lambda: "rien ne motive" in rech("depense_des_clients_et_part", []).refus,
        "[L12] rechange sans hypothèse introuvable sur la ligne : refusée")
chk(lambda: rech("inventee", [INTRO_T]).refus != "", "[L12] rechange vers une méthode inconnue : refusée par M7")
chk(lambda: "trop court" in rech("depense_des_clients_et_part", [INTRO_T], motif="x").refus,
        "[L12] rechange sans motif suffisant : refusée")
vp = [fiche(GRAND, v, sort=R.INTROUVABLE, recherches=(DOS, DEH)) for v in ("volumes", "prix_unitaire")]
chk(lambda: "déjà introuvables" in rech("volumes_et_prix", vp).refus,
        "[L12] rechange vers une méthode dont tous les moteurs sont déjà introuvables : refusée")
for quoi, chg in (("modelisation.profondeur_max < 1", lambda r: r["modelisation"].__setitem__("profondeur_max", 0)),
                  ("modelisation : dimension en double avec M7",
                   lambda r: r["modelisation"]["dimension_des_variables"].__setitem__("taille_du_marche", {"$": 1})),
                  ("modelisation : facteur nul", lambda r: r["modelisation"]["unites"]["mois"].__setitem__("facteur", 0)),
                  ("consensus : un seul courtier", lambda r: r["consensus_reconstitue"].__setitem__("courtiers_min", 1))):
    r_x = copy.deepcopy(REF)
    chg(r_x)
    chk(lambda: _refuse(r_x), f"[L1] refusé : {quoi}")

# ── [L13] lot 4b-1 : la proposition par le modèle (société fictive, modèle simulé) ───────────────────
# Carte de publiabilité COUPÉE (règle simple du lot 4b-2 : tout introuvable qui a une dimension se décompose) ; la
# carte elle-même est éprouvée en [L14].
from app.modules.recherche import approche as RA  # noqa: E402
from app.modules.recherche import dossier as RD  # noqa: E402

REF13 = copy.deepcopy(REF)
REF13["publiabilite"]["actif"] = False

CH13 = R.Chemise(documents=(), omis=(), texte="DOSSIER\n\n=== D1 · comptes · publié le 2026-11-05 ===\nL1: texte")
I13 = [fiche(GRAND, "taille_du_marche", sort=R.INTROUVABLE, recherches=(DOS, DEH)),
       fiche(GRAND, "part_de_marche", sort=R.INTROUVABLE, recherches=(DOS, DEH)),
       fiche(PETIT, "taille_du_marche"),
       fiche(GAMMA, "ventes_au_pic", sort=R.INTROUVABLE, cols=("",), recherches=(DOS, DEH)),
       fiche(GAMMA, "probabilite_de_succes", sort=R.INTROUVABLE, cols=("",), recherches=(DOS,)),
       fiche(("epsilon", "bis"), "croissance_de_long_terme", sort=R.INTROUVABLE, cols=("",), recherches=(DOS,)),
       fiche(CV, "part_du_chiffre_affaires", sort=R.INTROUVABLE, recherches=(DOS,)),
       fiche(DELTA, "taille_du_marche", sort=R.INTROUVABLE, recherches=(DOS, DEH)),
       fiche(REP, "prevision_de_la_direction", sort=R.INTROUVABLE, cols=("",), recherches=(DOS, DEH))]


def i13(nom, unite, mots="public statistics figure 2026", genre="statistique publique"):
    return {"nom": nom, "unite": unite, "perimetre": "monde, par an", "publieur": "un organisme nommé",
            "genre_du_publieur": genre, "correspond_a": "aucune", "au_dehors": mots}


class Simule13:
    """Le modèle simulé de la proposition : il lit la ligne (JSON après « LIGNE À APPROCHER ») et répond selon elle."""

    def __init__(self, cout=0.01):
        self.messages, self.renvois, self.cout = [], [], cout

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        self.messages.append(message)
        q, _ = json.JSONDecoder().raw_decode(message.split("LIGNE À APPROCHER\n", 1)[1])
        ids = {h["grandeur"]: h["id"] for h in q["hypotheses"]}
        if "VOTRE PREMIÈRE RÉPONSE" in message:     # le renvoi : « grand » se corrige, « cout_des_ventes » non
            self.renvois.append(message)
            if q["ligne"] == "grand":
                return {"rechange": {"methode": "inventee", "motif": "ignorée au renvoi, quel que soit le motif"},
                        "hypotheses": [{"id": ids["part prise"], "voie": "modelisation", "motif": "unités corrigées",
                                        "ingredients": [i13("part des clients servis", "(0-1)"),
                                                        i13("part gagnée", "(0-1)")]}]}, Depense(modeles_usd=self.cout)
            g = q["hypotheses"][0]["grandeur"]
            return {"hypotheses": [{"id": q["hypotheses"][0]["id"], "voie": "modelisation", "motif": "tautologie",
                                    "ingredients": [i13(g, "(0-1)"), i13("autre", "(0-1)")]}]}, Depense(
                modeles_usd=self.cout)
        if q["ligne"] == "delta":
            raise _Echec("délai dépassé", Depense(modeles_usd=self.cout))
        if q["ligne"] == "grand":
            out = {"rechange": {"methode": "depense_des_clients_et_part",
                                "motif": "personne ne mesure ce marché ; la dépense des clients est publiée"},
                   "hypotheses": [
                       {"id": ids["taille du marché"], "voie": "modelisation", "motif": "dépense publiée × part",
                        "ingredients": [i13("dépense annuelle des clients", "$/an"), i13("part consacrée", "(0-1)")]},
                       {"id": ids["part prise"], "voie": "modelisation", "motif": "unités faux",
                        "ingredients": [i13("clients servis", "unités"), i13("part gagnée", "(0-1)")]},
                       {"id": "H99", "voie": "aucune", "motif": "inventée"}]}
        elif q["ligne"] == "gamma":
            out = {"rechange": None, "hypotheses": [
                {"id": ids["ventes au pic"], "voie": "modelisation", "motif": "patients × part × prix",
                 "ingredients": [i13("patients éligibles", "unités"), i13("part traitée", "(0-1)"),
                                 i13("prix mensuel", "$/unité/mois")]},
                {"id": ids["probabilité de succès"], "voie": "aucune",
                 "motif": "une probabilité s'ancre sur des essais comparables"}]}
        elif q["ligne"] == "cout_des_ventes":
            g = q["hypotheses"][0]["grandeur"]
            out = {"rechange": {"methode": "volumes_et_prix", "motif": "une méthode qui ne se change pas, essayée"},
                   "hypotheses": [{"id": q["hypotheses"][0]["id"], "voie": "modelisation", "motif": "tautologie",
                                   "ingredients": [i13(g, "(0-1)"), i13("autre part", "(0-1)",
                                                                        mots="1 2 3")]}]}
        else:
            out = {"rechange": None, "hypotheses": []}
        return out, Depense(modeles_usd=self.cout)


async def _l13(cout=0.01, plafond=None, ref=None):
    m = Simule13(cout=cout)
    ap = await R.approcher(KF, I13, modele=m, chemise_=CH13, plafond_usd=plafond,
                           referentiel_=REF13 if ref is None else ref)
    return ap, m


aa = {}
try:
    aa = {tuple(x.ligne): x for x in RA.a_approcher(KF, I13, ref=REF13)}
except Exception as exc:  # noqa: BLE001
    print(f"    (a_approcher levé : {type(exc).__name__} {exc})")
chk(lambda: set(aa) == {GRAND, GAMMA, CV, DELTA} and PETIT not in aa,
        "[L13] carte coupée : les lignes à approcher sont les introuvables qui ont une dimension, par ligne")
su13 = {(tuple(x.ligne), x.variable): x for x in RA.suites(KF, I13, ref=REF13)}
chk(lambda: ("epsilon", "bis") not in aa and su13[(("epsilon", "bis"), "croissance_de_long_terme")].sort == R.COMPARABLES
        and "sans dimension" in su13[(("epsilon", "bis"), "croissance_de_long_terme")].motif
        and {c.variable for c in aa[GAMMA].modelisables} == {"ventes_au_pic", "probabilite_de_succes"},
        "[L13] une grandeur sans dimension (une croissance) s'estime sur des comparables ; les autres se modélisent")
chk(lambda: RA.unite_visee("ventes_au_pic", REF) == "$/an" and RA.unite_visee("part_de_marche", REF) == "(0-1)"
        and RA.unite_visee("croissance_de_long_terme", REF) == "", "[L13] l'unité visée est prise dans la liste fermée")
L13 = run(_l13())
ap13, m13 = L13 if L13 else (None, None)
fa13 = {(tuple(f.ligne), f.variable): f for f in (ap13.fiches if ap13 else ())}
rf13 = " | ".join(ap13.refus) if ap13 else ""
chk(lambda: m13.messages and all(x.startswith(CH13.texte + "\n\nLIGNE À APPROCHER\n") for x in m13.messages)
        and len(m13.messages) - len(m13.renvois) == 4, "[L13] une proposition par ligne, toutes avec la chemise du dossier en tête")
chk(lambda: len(m13.renvois) == 2 and "ne se composent pas" in m13.renvois[0] and "Reprenez SEULEMENT ces hypothèses : H2."
        in m13.renvois[0], "[L13] une proposition refusée est renvoyée une fois, refus du code nommés, seules les refusées")
chk(lambda: (GRAND, "part_de_marche") in fa13 and "part_de_marche : modélisation refusée" not in rf13.replace(
        "(renvoi) ", "§"), "[L13] corrigée au renvoi : gardée, son refus retiré")
chk(lambda: "(renvoi) cout_des_ventes" in rf13 and (CV, "part_du_chiffre_affaires") not in fa13,
        "[L13] encore fautive au renvoi : refusée, nommée « (renvoi) », pas de second renvoi")
chk(lambda: '"deja_publie_pour_la_ligne"' in m13.messages[0] and "160" in m13.messages[0]
        and "mots_de_recherche_au_plus" not in m13.messages[0] and "au plus 8" not in m13.messages[0]
        and "methodes_de_rechange" not in m13.messages[0],
        "[L13] la question porte l'historique publié de la ligne, sans plafond de mots ; aucune méthode de rechange")
chk(lambda: RD.deja_publie(KF, GRAND)[0].endswith(": 160") and RD.deja_publie(KF, GRAND)[1].endswith(": 590")
        and RD.deja_publie(KF, GRAND, 1) == RD.deja_publie(KF, GRAND)[:1],
        "[L13] l'historique publié d'une ligne : les colonnes les plus récentes d'abord (détenteur unique)")
fg13 = fa13.get((GAMMA, "ventes_au_pic"))
chk(lambda: fg13.sort == R.INTROUVABLE and [i.sort for i in fg13.modelisation.ingredients] == [R.A_CHERCHER] * 3
        and fg13.modelisation.ingredients[2].au_dehors and "à chercher" in fg13.motif and not sig(fg13),
        "[L13] une modélisation proposée et vérifiée : la fiche reste introuvable, ingrédients « à chercher », sans signal")
chk(lambda: (GRAND, "taille_du_marche") in fa13, "[L13] une modélisation dont les unités se composent est gardée")
r13r = copy.deepcopy(REF13)
r13r["approche"]["renvoi"] = False
L13r = run(_l13(ref=r13r))
ap13r, m13r = L13r if L13r else (None, None)
rf13r = " | ".join(ap13r.refus) if ap13r else ""
chk(lambda: not m13r.renvois and (GRAND, "part_de_marche") not in {(tuple(f.ligne), f.variable) for f in ap13r.fiches}
        and "part_de_marche : modélisation refusée" in rf13r and "ne se composent pas" in rf13r,
        "[L13] des unités qui ne se composent pas : refusée, nommée ; renvoi débrayé (règle simple)")
chk(lambda: "inconnue 'H99'" in rf13, "[L13] une hypothèse inventée par la réponse est refusée")
chk(lambda: "grand : méthode de rechange proposée" in rf13 and "cout_des_ventes : méthode de rechange proposée" in rf13
        and not hasattr(ap13, "rechanges") and (GRAND, "taille_du_marche") in fa13,
        "[L13] une méthode de rechange proposée est refusée, nommée (la méthode est fixée par le code) ; le reste est gardé")
chk(lambda: "la grandeur visée elle-même" in rf13r and (CV, "part_du_chiffre_affaires") not in fa13,
        "[L13] un ingrédient qui est la grandeur visée est refusé")
chk(lambda: "refusés par la collecte" in rf13r, "[L13] des mots de recherche que la collecte refuserait (sans lettre) : refusé")
sv13 = {(tuple(l), v): m for l, v, m in (ap13.sans_voie if ap13 else ())}
su13a = {(tuple(x.ligne), x.variable): x for x in (ap13.suites if ap13 else ())}
chk(lambda: REP not in aa and su13a[(REP, "prevision_de_la_direction")].sort == R.REPERE
        and "ne se reconstruit pas" in su13a[(REP, "prevision_de_la_direction")].motif,
        "[L13] un repère (ce qu'un tiers publie) ne se reconstruit pas, carte coupée comprise : suite nommée, aucune proposition")
chk(lambda: "essais comparables" in sv13.get((GAMMA, "probabilite_de_succes"), "")
        and (("epsilon", "bis"), "croissance_de_long_terme") in su13a,
        "[L13] sans voie : « aucune » avec son motif ; ce qui s'estime seulement est une suite")
chk(lambda: [l for l, _ in ap13.non_lues] == [DELTA] and abs(ap13.depense_usd - 0.06) < 1e-9
        and "échec" in ap13.appels[-1].issue, "[L13] une proposition en échec est nommée et sa dépense comptée")
L13p = run(_l13(cout=0.01, plafond=0.015))
chk(lambda: L13p[0] and len(L13p[1].messages) == 1 and len(L13p[0].non_lues) == 3
        and "renvoi non fait (plafond)" in L13p[0].appels[0].issue
        and "plafond" in L13p[0].non_lues[0][1], "[L13] plafond : la proposition suivante n'est pas faite, nommée")
e13 = evaluer_(R.Modelisation("x", (R.Ingredient("a", "unités", R.A_CHERCHER),
                                    R.Ingredient("b", "$/unité/an", R.A_CHERCHER, au_dehors="b price")), "motif"))
chk(lambda: a(e13.signaux, "sans mots de recherche") and a(e13.manques, "à chercher") and not e13.valeurs,
        "[L13] un ingrédient « à chercher » est un manque ; sans mots de recherche, signalé")
r13 = copy.deepcopy(REF)
r13["approche"]["consigne"] = ""
chk(lambda: _refuse(r13), "[L1] refusé : approche sans consigne")
r13b = copy.deepcopy(REF)
r13b["approche"]["renvoi"] = "oui"
chk(lambda: _refuse(r13b), "[L1] refusé : approche.renvoi ni vrai ni faux")

# ── [L14] lot 4b-2 : l'étape 0, la carte de publiabilité (société fictive, modèle simulé) ─────────────
su14 = {}
aa14 = {}
try:
    su14 = {(tuple(x.ligne), x.variable): x for x in R.suites(KF, I13)}
    aa14 = {tuple(x.ligne): [c.variable for c in x.modelisables] for x in R.a_approcher(KF, I13)}
except Exception as exc:  # noqa: BLE001
    print(f"    (suites levé : {type(exc).__name__} {exc})")
chk(lambda: aa14 == {GRAND: ["taille_du_marche"], GAMMA: ["ventes_au_pic"], DELTA: ["taille_du_marche"]},
        "[L14] seules les grandeurs que la carte envoie à la décomposition partent chez le modèle")
chk(lambda: su14[(CV, "part_du_chiffre_affaires")].sort == R.HISTORIQUE
        and su14[(GRAND, "part_de_marche")].sort == R.HISTORIQUE and "étape 2" in su14[(CV, "part_du_chiffre_affaires")].motif,
        "[L14] une part de coût, une part de marché actuelle : suite « historique » (étape 2), pas de proposition")
chk(lambda: su14[(GAMMA, "probabilite_de_succes")].sort == R.COMPARABLES
        and su14[(("epsilon", "bis"), "croissance_de_long_terme")].sort == R.COMPARABLES
        and "sans dimension" not in su14[(("epsilon", "bis"), "croissance_de_long_terme")].motif,
        "[L14] une probabilité de succès, une croissance de long terme : suite « comparables » (étape 4), par la carte")
chk(lambda: su14[(REP, "prevision_de_la_direction")].sort == R.REPERE and (GRAND, "taille_du_marche") not in su14,
        "[L14] un repère reste un repère ; une grandeur à décomposer n'est pas une suite")
r14a = copy.deepcopy(REF)
del r14a["publiabilite"]["a_defaut"]["part_de_marche"]
chk(lambda: aa14 and "part_de_marche" in [c.variable for x in RA.a_approcher(KF, I13, ref=r14a) if tuple(x.ligne) == GRAND
                                          for c in x.modelisables],
        "[L14] une grandeur absente de la carte se décompose (règle simple)")
r14b = copy.deepcopy(REF)
r14b["publiabilite"]["a_defaut"]["croissance_de_long_terme"] = R.DECOMPOSER
chk(lambda: (lambda x: x.sort == R.COMPARABLES and "sans dimension" in x.motif)(
        {(tuple(y.ligne), y.variable): y for y in RA.suites(KF, I13, ref=r14b)}[(("epsilon", "bis"), "croissance_de_long_terme")]),
        "[L14] une grandeur sans dimension envoyée à la décomposition s'estime sur des comparables, nommée")
r14c = copy.deepcopy(REF)
r14c["publiabilite"]["a_defaut"]["taille_du_marche"] = R.HORS_RECHERCHE
chk(lambda: (GRAND, "taille_du_marche") not in {(tuple(x.ligne), c.variable) for x in RA.a_approcher(KF, I13, ref=r14c)
                                                for c in x.modelisables}
        and {(tuple(y.ligne), y.variable): y for y in RA.suites(KF, I13, ref=r14c)}[(GRAND, "taille_du_marche")].sort
        == R.HORS_RECHERCHE, "[L14] la suite se lit à la carte du référentiel (aucune grandeur en dur)")
L14 = run(_l13(ref=REF))
ap14, m14 = L14 if L14 else (None, None)
chk(lambda: m14 and len(m14.messages) - len(m14.renvois) == 3 and not any('"grandeur": "part du chiffre' in x
                                                                          for x in m14.messages)
        and len(ap14.suites) == 5 and {(tuple(x.ligne), x.variable) for x in ap14.suites} == set(su14),
        "[L14] la proposition : une par ligne à décomposer ; les suites rendues avec elle, sans appel au modèle")
chk(lambda: "méthode de la ligne est fixée" in REF["approche"]["consigne"] and '"rechange"' not in REF["approche"]["consigne"],
        "[L14] la consigne fixe la méthode de la ligne et ne propose plus de rechange")
chk(lambda: "depense_des_clients" in REF["dehors"]["variables"]
        and set(REF["publiabilite"]["concurrents_et_clients"]) <= set(K.referentiel()["variables"]),
        "[L14] la dépense des clients se cherche au dehors ; les grandeurs des concurrents et clients sont des variables de M7")
for quoi, chg in (("publiabilite absente", lambda r: r.pop("publiabilite")),
                  ("publiabilite.actif ni vrai ni faux", lambda r: r["publiabilite"].__setitem__("actif", "oui")),
                  ("une suite inconnue", lambda r: r["publiabilite"]["a_defaut"].__setitem__("taille_du_marche", "deviner")),
                  ("une variable inconnue de M7", lambda r: r["publiabilite"]["a_defaut"].__setitem__("inventee", "historique")),
                  ("concurrents : variable inconnue", lambda r: r["publiabilite"]["concurrents_et_clients"].append("inventee"))):
    r_x = copy.deepcopy(REF)
    chg(r_x)
    chk(lambda: _refuse(r_x), f"[L1] refusé : {quoi}")

# ── [L15] lot 4b-3 : l'étape 3 réécrite — champs fixes, circularité, plafond, concordance (modèle simulé) ──
CG = next(c for c in KF.commande if tuple(c.ligne) == GAMMA and c.variable == "ventes_au_pic")
CT = next(c for c in KF.commande if tuple(c.ligne) == GRAND and c.variable == "taille_du_marche")


def prop15(c, ings, nom="ligne"):
    try:
        return RA.modelisation_proposee({"voie": "modelisation", "motif": "m", "ingredients": ings}, c, nom, REF,
                                        classeur=KF)
    except Exception as exc:  # noqa: BLE001
        print(f"    (modelisation_proposee levé : {type(exc).__name__} {exc})")
        return None, ["levé"]


BON = [i13("nouveaux patients par an", "unités/an"), i13("part traitée", "(0-1)"),
       i13("durée de traitement", "an"), i13("prix annuel net", "$/unité/an")]
m15, s15 = prop15(CG, BON)
chk(lambda: not s15 and [(i.perimetre, i.publieur, i.genre_du_publieur) for i in m15.ingredients][0]
        == ("monde, par an", "un organisme nommé", "statistique publique"),
        "[L15] une décomposition en champs fixes tous remplis est gardée ; périmètre, publieur et genre portés")
_, s15a = prop15(CG, [dict(i13("nouveaux patients par an", "unités/an"), perimetre="", publieur=" "),
                      i13("prix", "$/unité")])
chk(lambda: any("champs vides : perimetre, publieur" in x for x in s15a), "[L15] un champ fixe vide : refusé, nommé")
_, s15b = prop15(CG, [i13("patients", "unités", genre="intuition"), i13("prix", "$/unité/an")])
chk(lambda: any("genre de publieur inconnu « intuition »" in x for x in s15b),
        "[L15] un genre de publieur hors de la liste fermée : refusé")
_, s15c = prop15(CG, [i13("patients", "unités", genre="société étudiée"), i13("prix", "$/unité/an")])
chk(lambda: any("circulaire — publiée par société étudiée" in x for x in s15c),
        "[L15] circularité : une grandeur publiée par la société étudiée n'est pas un sous-jacent")
_, s15g = prop15(CT, [i13("dépense annuelle des clients", "$/an"),
                      dict(i13("part captée par les plateformes de la ligne", "(0-1)", genre="étude de marché"),
                           correspond_a="part_de_marche")], nom="grand")
chk(lambda: any("circulaire — correspond à « part_de_marche », une hypothèse de la ligne" in x for x in s15g),
        "[L15] circularité : une grandeur classée sur une hypothèse commandée de la ligne (sa part, sous un autre nom)")
_, s15h = prop15(CG, [dict(i13("patients", "unités"), correspond_a="intuition"), i13("prix", "$/unité/an")])
chk(lambda: any("« correspond_a » inconnu « intuition »" in x for x in s15h),
        "[L15] « correspond_a » hors du vocabulaire du classeur : refusé")
_, s15i = prop15(CG, [i13("nouveaux patients par an", "unités/an"),
                      dict(i13("part qui adopte", "(0-1)"), correspond_a="taux_de_penetration"),
                      i13("durée", "an"), i13("prix annuel net", "$/unité/an")])
_, s15j = prop15(CG, [dict(i13("chiffre visé", "$/an"), correspond_a="ventes_au_pic"), i13("part", "(0-1)")])
chk(lambda: not s15i and any("grandeur visée elle-même (ventes_au_pic)" in x for x in s15j),
        "[L15] une pénétration pour des ventes au pic est gardée (pas une hypothèse de la ligne) ; la grandeur visée, non")
_, s15d = prop15(CT, [i13("dépense annuelle des clients", "$/an"), i13("Part  prise", "(0-1)")], nom="grand")
chk(lambda: any("circulaire — l'ingrédient est une hypothèse de la ligne" in x for x in s15d),
        "[L15] circularité : une grandeur qui est une autre hypothèse de la ligne (la part prise) est refusée")
_, s15e = prop15(CG, [i13("nouveaux patients par an", "unités/an"), i13("durée", "an"), i13("prix annuel net", "$/unité/an"),
                      i13("fréquence", "/an")])
chk(lambda: any("ne se composent pas" in x and "il manque un facteur en « an » ou « mois »" in x for x in s15e),
        "[L15] il manque « an » mais une durée est déjà là : refusé par les unités, le facteur manquant nommé")
_, s15k = prop15(CG, [i13("nouveaux patients par an", "unités/an"), i13("part traitée", "(0-1)"),
                      i13("durée", "an"), i13("prix", "$/unité/an"), i13("sites", "unités")])
chk(lambda: any("ne se composent pas" in x for x in s15k) and not any("il manque" in x or "de trop" in x for x in s15k),
        "[L15] sans unité qui comble l'écart, aucun indice (jamais un indice faux)")
SIX = BON + [i13("part remboursée", "(0-1)"), i13("part observante", "(0-1)")]
_, s15f = prop15(CG, SIX)
chk(lambda: any("au plus 5 ingrédients (6 proposés)" in x for x in s15f), "[L15] plus de cinq grandeurs : refusé, nommé")
f15 = R.Fiche(ligne=GAMMA, variable="ventes_au_pic", sort=R.INTROUVABLE, valeurs=(), pieces=(), methode="",
              recherches=(DOS,), motif="à chercher", modelisation=m15 and R.Modelisation(
                  "x", tuple(R.Ingredient(i["nom"], i["unite"], R.A_CHERCHER, au_dehors="w x") for i in SIX), "m"))
chk(lambda: a(sig(f15), "au plus 5 ingrédients"), "[L15] le plafond est rejoué par `verifier` sur une fiche portée")
e15 = evaluer_(R.Modelisation("x", (R.Ingredient("a", "unités", R.TROUVEE, valeurs=(R.Valeur("", 10, 10, 10),),
                                                 pieces=(P15 := R.Piece("D1", "a 10", "societe"),)),
                                    R.Ingredient("b", "(0-1)", R.TROUVEE, valeurs=(R.Valeur("", 0.5, 0.9, 1.4),),
                                                 pieces=(P15,)),
                                    R.Ingredient("c", "$/unité/an", R.TROUVEE, valeurs=(R.Valeur("", 1, 1, 1),),
                                                 pieces=(P15,))), "m"))
chk(lambda: a(e15.signaux, "part hors de [0, 1]"), "[L15] une part chiffrée hors de [0, 1] : signalée")
class Simule15:
    """Rend pour chaque hypothèse une décomposition juste, selon son unité visée."""

    def __init__(self):
        self.messages = []

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        self.messages.append(message)
        q, _ = json.JSONDecoder().raw_decode(message.split("LIGNE À APPROCHER\n", 1)[1])
        par_unite = {"$/an": [i13("dépense annuelle des clients", "$/an"), i13("part consacrée", "(0-1)")]}
        return {"hypotheses": [{"id": h["id"], "voie": "modelisation", "motif": "m",
                                "ingredients": par_unite.get(h["unite_visee"], BON)}
                               for h in q["hypotheses"]]}, Depense(modeles_usd=0.001)


async def _l15():
    m = Simule15()
    return await R.approcher(KF, I13, modele=m, chemise_=CH13, referentiel_=REF), m


L15 = run(_l15())
q15 = {}
try:
    q15 = json.JSONDecoder().raw_decode(L15[1].messages[0].split("LIGNE À APPROCHER\n", 1)[1])[0]
except Exception as exc:  # noqa: BLE001
    print(f"    (question illisible : {type(exc).__name__} {exc})")
chk(lambda: q15["ligne"] == "grand" and q15["hypotheses_de_la_ligne"][:2] == ["taille du marché", "part prise"]
        and "société étudiée" not in q15["publieurs"] and "étude de marché" in q15["publieurs"]
        and (q15["ingredients_au_moins"], q15["ingredients_au_plus"]) == (2, 5),
        "[L15] la question porte les hypothèses de la ligne, les genres admis (sans le circulaire) et le nombre de grandeurs")
fa15 = {(tuple(f.ligne), f.variable): f for f in (L15[0].fiches if L15 else ())}
chk(lambda: fa15[(GRAND, "taille_du_marche")].modelisation.ingredients[0].publieur == "un organisme nommé",
        "[L15] la proposition gardée porte les champs fixes de ses grandeurs")
cs = REF["approche"]["consigne"]
chk(lambda: all(x in cs for x in ("Partez large", "périmètre de la ligne", "publieur", "exige une durée",
                                  "nette des remises", "circulaire", "ingredients_au_plus",
                                  "variables_du_classeur"))
        and "par exemple" not in cs.lower(),
        "[L15] la consigne porte les lignes directrices génériques, sans exemple")


def ap15(fiches, sans_voie=()):
    return R.Approche(emetteur="X", fiches=tuple(fiches), suites=(), sans_voie=tuple(sans_voie), refus=(), non_lues=(),
                      appels=(), depense_usd=0.0, version_referentiel="t")


def fm(cle, var, unites, n="n"):
    return R.Fiche(ligne=cle, variable=var, sort=R.INTROUVABLE, valeurs=(), pieces=(), methode="", recherches=(),
                   motif="", modelisation=R.Modelisation("x", tuple(R.Ingredient(f"{n}{i}", u, R.A_CHERCHER)
                                                                    for i, u in enumerate(unites)), "m"))


c15 = {}
try:
    c15 = {(x.ligne, x.variable): x.issue for x in R.concordance(
        ap15([fm(GRAND, "taille_du_marche", ["$/an", "(0-1)"]), fm(GAMMA, "ventes_au_pic", ["unités", "$/unité/an"]),
              fm(DELTA, "taille_du_marche", ["$/an", "(0-1)"])], [(EPS, "taille_du_marche", "rien")]),
        ap15([fm(GRAND, "taille_du_marche", ["(0-1)", "$/an"], n="autre nom "), fm(GAMMA, "ventes_au_pic", ["unités/an", "an",
                                                                                         "$/unité/an"])],
             [(EPS, "taille_du_marche", "rien"), (DELTA, "taille_du_marche", "rien")]))}
except Exception as exc:  # noqa: BLE001
    print(f"    (concordance levée : {type(exc).__name__} {exc})")
chk(lambda: c15 == {(GRAND, "taille_du_marche"): R.MEME_FORME, (GAMMA, "ventes_au_pic"): R.AUTRE_FORME,
                    (DELTA, "taille_du_marche"): R.UNE_FOIS, (EPS, "taille_du_marche"): R.SANS_VOIE_DEUX_FOIS},
        "[L15] concordance de deux passages : même forme (unités, ordre et noms indifférents), autre forme, une seule fois, "
        "sans voie aux deux")
for quoi, chg in (("ingredients_max < ingredients_min", lambda r: r["modelisation"].__setitem__("ingredients_max", 1)),
                  ("approche.publieurs absent", lambda r: r["approche"].pop("publieurs")),
                  ("approche.publieurs tous circulaires",
                   lambda r: r["approche"].__setitem__("publieurs", {"société étudiée": True}))):
    r_x = copy.deepcopy(REF)
    chg(r_x)
    chk(lambda: _refuse(r_x), f"[L1] refusé : {quoi}")

# ── [L16] lot 4b-3bis : unités symétriques, la durée complétée par le code, gardée aux deux passages ──────
from app.modules.recherche import modelisation as RM  # noqa: E402

m16, s16 = prop15(CG, [i13("nouveaux patients par an", "unités/an"), i13("part traitée", "(0-1)"),
                       i13("prix annuel net", "$/unité/an")])
d16 = [i for i in (m16.ingredients if m16 else ()) if i.complete_par_le_code]
chk(lambda: not s16 and len(m16.ingredients) == 4 and m16.ingredients[1] is d16[0] and d16[0].unite == "an"
        and "« nouveaux patients par an »" in d16[0].nom and d16[0].sort == R.A_CHERCHER and not d16[0].au_dehors,
        "[L16] un flux × un prix par an sans durée : gardé, la durée ajoutée par le code après le flux, nommée d'après lui")
m16b, s16b = prop15(CG, [i13("nouveaux patients par an", "clients/an"), i13("part traitée", "(0-1)"),
                         i13("prix mensuel net", "$/client/mois")])
chk(lambda: not s16b and sum(i.complete_par_le_code for i in m16b.ingredients) == 1,
        "[L16] unités symétriques : un flux de clients × un prix mensuel par client, la durée complétée")
m16c, s16c = prop15(CG, [i13("nouveaux clients par an", "clients/an"), i13("part qui achète", "(0-1)"),
                         i13("prix par achat", "$/client")])
chk(lambda: not s16c and not any(i.complete_par_le_code for i in m16c.ingredients),
        "[L16] un flux × un prix par achat se compose sans durée : rien n'est ajouté")
m16d, s16d = prop15(CG, [i13("nouveaux patients par an", "unités/an"), i13("prix annuel", "$/client/an")])
chk(lambda: not s16d and sum(i.complete_par_le_code for i in m16d.ingredients) == 1
        and all("client" not in u["dimension"] for u in REF["modelisation"]["unites"].values()),
        "[L17] un patient compté en unités × un prix par client : un seul compte, la durée complétée, gardé")
m16e, s16e = prop15(CG, [i13("nouveaux patients par an", "unités/an"), i13("part a", "(0-1)"), i13("part b", "(0-1)"),
                      i13("part c", "(0-1)"), i13("prix annuel net", "$/unité/an")])
chk(lambda: not s16e and len(m16e.ingredients) == 6 and m16e.ingredients[1].complete_par_le_code,
        "[L17] au plafond d'ingrédients, la durée s'ajoute hors plafond : gardé")
chk(lambda: any("[unités/an × (0-1) × an × $/unité/an × unités]" in x for x in s15k),
        "[L16] un refus d'unités montre les unités proposées (trace de la proposition)")
_, s16f = prop15(CG, [dict(i13("nouveaux patients par an", "unités/an"), perimetre=""), i13("prix annuel", "$/unité/an")])
chk(lambda: any("ne se composent pas" in x for x in s16f),
        "[L16] une proposition déjà refusée (champ vide) n'est pas complétée")
deux = RM.completer_duree([R.Ingredient("a", "unités/an", R.A_CHERCHER), R.Ingredient("b", "clients/an", R.A_CHERCHER)],
                          {"unite": 2, "an": -1}, REF)
chk(lambda: len(deux) == 2, "[L16] deux flux : aucune durée ajoutée (on ne saurait duquel)")
nonpop = RM.completer_duree([R.Ingredient("a", "/an", R.A_CHERCHER), R.Ingredient("b", "$", R.A_CHERCHER)],
                            {"$": 1}, REF)
chk(lambda: len(nonpop) == 2, "[L16] une fréquence sans compte n'est pas un flux : aucune durée ajoutée")
e16 = evaluer_(R.Modelisation("x", (R.Ingredient("a", "unités/an", R.A_CHERCHER, au_dehors="w x"),
                                    R.Ingredient("d", "an", R.A_CHERCHER, complete_par_le_code=True),
                                    R.Ingredient("p", "$/unité/an", R.A_CHERCHER, au_dehors="w x")), "m"))
e16b = evaluer_(R.Modelisation("x", (R.Ingredient("a", "unités/an", R.A_CHERCHER, au_dehors="w x",
                                                  complete_par_le_code=True),
                                     R.Ingredient("d", "an", R.A_CHERCHER, au_dehors="w x"),
                                     R.Ingredient("p", "$/unité/an", R.A_CHERCHER, au_dehors="w x")), "m"))
chk(lambda: not e16.signaux and a(e16b.signaux, "« complétée par le code » n'est permis qu'à une durée"),
        "[L16] l'exemption de mots vaut pour la durée ajoutée seulement ; ailleurs elle est refusée (pas de porte dérobée)")
f16 = R.Fiche(ligne=GAMMA, variable="ventes_au_pic", sort=R.INTROUVABLE, valeurs=(), pieces=(), methode="",
              recherches=(DOS,), motif="à chercher", modelisation=m16)
chk(lambda: not a(sig(f16), "sans mots") and not a(sig(f16), "complétée par le code"),
        "[L16] la relecture (verifier) rejoue une fiche portant la durée ajoutée sans la refuser")
deja = RM.completer_duree(m16.ingredients if m16 else (), {"$": 1, "an": -1}, REF) if m16 else ()
chk(lambda: deja == m16.ingredients, "[L17] une décomposition qui porte déjà la durée ajoutée n'en reçoit pas une seconde")
e17 = evaluer_(R.Modelisation("x", (R.Ingredient("a", "unités/an", R.A_CHERCHER, au_dehors="w x"),
                                    R.Ingredient("d", "an", R.A_CHERCHER, complete_par_le_code=True),
                                    R.Ingredient("d2", "an", R.A_CHERCHER, complete_par_le_code=True),
                                    R.Ingredient("p", "$/unité/an", R.A_CHERCHER, au_dehors="w x"),
                                    R.Ingredient("q", "/an", R.A_CHERCHER, au_dehors="w x")), "m"))
chk(lambda: a(e17.signaux, "une seule durée s'ajoute par le code (2 portées)"),
        "[L17] deux durées « ajoutées par le code » sur une fiche : signalé (l'exemption du plafond ne se cumule pas)")
f17 = R.Fiche(ligne=GAMMA, variable="ventes_au_pic", sort=R.INTROUVABLE, valeurs=(), pieces=(), methode="",
              recherches=(DOS,), motif="à chercher", modelisation=m16e)
chk(lambda: not a(sig(f17), "au plus 5"), "[L17] la relecture (verifier) ne compte pas la durée ajoutée dans le plafond")
chk(lambda: set(R.GARDEE_AUX_DEUX) == {R.MEME_FORME, R.AUTRE_FORME},
        "[L16] la stabilité compte une hypothèse gardée aux deux passages, quelle que soit sa forme")
for quoi, chg in (("modelisation.populations vide", lambda r: r["modelisation"].__setitem__("populations", [])),
                  ("duree_completee.unite qui n'est pas une durée",
                   lambda r: r["modelisation"]["duree_completee"].__setitem__("unite", "$")),
                  ("duree_completee.nom sans {flux}",
                   lambda r: r["modelisation"]["duree_completee"].__setitem__("nom", "Durée"))):
    r_x = copy.deepcopy(REF)
    chg(r_x)
    chk(lambda: _refuse(r_x), f"[L1] refusé : {quoi}")

# ── [L18] une phrase de recherche suit la règle du genre où elle se cherche (contrat M2 1.3.0, 2026-12-22) ─────────
_l18 = "us newly diagnosed patients per year incidence estimate 2026 registry data"   # 11 mots
m18, s18 = prop15(CG, [i13("nouveaux patients par an", "unités/an", mots=_l18),
                       i13("part traitée", "(0-1)"), i13("durée", "an"), i13("prix annuel net", "$/unité/an")])
chk(lambda: not s18 and m18 is not None and m18.ingredients[0].au_dehors == _l18,
        "[L18] une phrase de 11 mots au web ouvert : la décomposition est gardée, la phrase telle quelle")
_r18 = copy.deepcopy(REF)
_r18["approche"]["genre_au_dehors"] = "liste_des_programmes_ou_produits"
try:
    _, s18c = RA.modelisation_proposee({"voie": "modelisation", "motif": "m", "ingredients": [
        i13("nouveaux patients par an", "unités/an", mots=_l18), i13("part traitée", "(0-1)"), i13("durée", "an"),
        i13("prix annuel net", "$/unité/an")]}, CG, "ligne", _r18, classeur=KF)
except Exception as exc:  # noqa: BLE001
    s18c = [f"levé {exc}"]
chk(lambda: any("11 mots proposés, la collecte en admet 8" in x for x in s18c),
        "[L18] le plafond lu est celui du genre où la grandeur se cherche (un genre du site : 8 mots, refusée)")
_, s18b = prop15(CG, [i13("nouveaux patients par an", "unités/an", mots="2026 / 12"), i13("part traitée", "(0-1)"),
                      i13("durée", "an"), i13("prix annuel net", "$/unité/an")])
chk(lambda: any("mots de recherche refusés par la collecte (aucune lettre)" in x for x in s18b),
        "[L18] une phrase sans lettre reste refusée (seule la longueur est tolérée)")



# ── [L19] le module « ordres de grandeur » (Q10, 2026-12-23 ; pur) ─────────────────────────────────
from app.modules.ordres import contrat as OG  # noqa: E402

def og_(*a_, **k_):
    try:
        return OG.controler(*a_, **k_)
    except Exception as exc:  # noqa: BLE001
        print(f"    (ordres levé : {type(exc).__name__} {exc})")
        return None


PL = OG.Borne("ventes de la ligne", 100.0, OG.PLANCHER, ferme=True)
v_ok = og_("m", 120, 150, 200, (PL,))
chk(lambda: v_ok.tient and not v_ok.signaux and v_ok.rapports == (("ventes de la ligne", 1.5),),
    "[L19] une estimation au-dessus de son plancher tient ; le rapport à la borne est rendu")
v_bas = og_("m", 50, 80, 90, (PL,))
chk(lambda: not v_bas.tient and a(v_bas.refus, "toute la fourchette") and a(v_bas.refus, "ventes de la ligne"),
    "[L19] toute la fourchette sous un plancher ferme : refus nommé (la borne nommée)")
v_mi = og_("m", 50, 80, 120, (PL,))
chk(lambda: v_mi.tient and a(v_mi.signaux, "le central"), "[L19] le central seul sous le plancher : un signal, pas un refus")
v_souple = og_("m", 50, 80, 90, (OG.Borne("x", 100.0, OG.PLANCHER, ferme=False),))
chk(lambda: v_souple.tient and a(v_souple.signaux, "toute la fourchette"), "[L19] une borne souple franchie : un signal")
v_pf = og_("m", 300, 400, 500, (OG.Borne("marché", 250.0, OG.PLAFOND, ferme=True),))
chk(lambda: not v_pf.tient and a(v_pf.refus, "au-dessus"), "[L19] toute la fourchette au-dessus d'un plafond ferme : refus")
v_r = og_("m", 300, 400, 500, (OG.Borne("chiffre publié", 100.0, OG.REPERE, ferme=True),))
v_r2 = og_("m", 200, 250, 300, (OG.Borne("chiffre publié", 100.0, OG.REPERE),))
chk(lambda: v_r.tient and a(v_r.signaux, "plus de 3 fois") and not v_r2.signaux,
    "[L19] un repère à plus de 3 fois : un signal, jamais un refus (même déclaré ferme) ; à 2,5 fois, rien")
v_nan = og_("m", 1, float("nan"), 2, ())
v_inv = og_("m", 3, 2, 1, ())
v_vide = og_("m", 1, 2, 3, (OG.Borne("vide", 0.0, OG.PLANCHER, ferme=True),))
chk(lambda: not v_nan.tient and not v_inv.tient and v_vide.tient and a(v_vide.signaux, "pas de valeur utilisable"),
    "[L19] valeur non finie, fourchette inversée : refus ; une borne sans valeur : nommée, ignorée")
chk(lambda: OG.referentiel()["facteur_d_ecart_au_repere"] == 3.0 and OG.VERSION_CONTRAT == "1.0.0",
    "[L19] le facteur d'écart est au référentiel du module")


def _og_refuse(r):
    try:
        OG.controler("m", 1, 2, 3, (), referentiel_=r)
        return False
    except ValueError:
        return True


chk(lambda: _og_refuse({"version": "x", "facteur_d_ecart_au_repere": 1.0}), "[L19] un facteur d'écart ≤ 1 est refusé")


# ── [L20] lot 4b-4 : chercher les grandeurs d'une décomposition (société fictive, modèle simulé) ─────
from app.modules.recherche import grandeurs as RG  # noqa: E402

LE20 = "2026-12-23"


def ach(nom, unite, mots, **kw):
    return R.Ingredient(nom=nom, unite=unite, sort=R.A_CHERCHER, au_dehors=mots, perimetre="p", publieur="q",
                        genre_du_publieur="étude de marché", correspond_a="aucune", **kw)


DUREE = R.Ingredient(nom="durée de gamma", unite="an", sort=R.A_CHERCHER, perimetre="p", correspond_a="aucune",
                     complete_par_le_code=True)
M_GRAND = modele("grand · marché", ach("dépense des acheteurs", "$/an", "widget buyers annual spending"),
                 ach("part consacrée", "(0-1)", "share spent on widgets"), motif="dépense × part")
M_GAMMA = modele("gamma · pic", ach("nouveaux patients", "clients/an", "gamma disease new cases"), DUREE,
                 ach("prix", "$/client/an", "gamma annual price"), motif="patients × durée × prix")
M_BX = modele("bx · marché", ach("dépense des acheteurs", "$/an", "widget buyers annual spending"),
              ach("part de x", "(0-1)", "beta x share nowhere"), motif="dépense × part")


def af(cle, var, m, cols=A15):
    return R.Fiche(ligne=cle, variable=var, sort=R.INTROUVABLE, modelisation=m, recherches=(DOS,))


CA_A1 = fiche(GRAND, BASE, 1e9, 1e9, 1e9, cols=("A1",))
AP20 = R.Approche(emetteur="Fictive", fiches=(af(GRAND, "taille_du_marche", M_GRAND),
                                              af(GAMMA, "ventes_au_pic", M_GAMMA, cols=("",)),
                                              af(BX, "taille_du_marche", M_BX)),
                  suites=(), sans_voie=(), refus=(), non_lues=(), appels=(), depense_usd=0.0,
                  version_referentiel=REF["version"])
CO20 = R.courses_des_grandeurs(KF, AP20.fiches, le=LE20)
par_s = {c.sujet: c for c in CO20}
chk(lambda: len(CO20) == 6 and len(par_s["widget buyers annual spending"].grandeurs) == 2
    and par_s["widget buyers annual spending"].genre == "chiffres_de_marche",
    "[L20] une course par phrase distincte : une grandeur commune à deux lignes est cherchée une fois")
chk(lambda: par_s["gamma average duration"].origine == R.ORIGINE_DUREE
    and par_s["gamma average duration"].grandeurs == ((GAMMA, "ventes_au_pic", 1),),
    "[L20] Q8 : la durée ajoutée par le code reçoit les mots du code (nom de la ligne + termes du référentiel)")
chk(lambda: RG.mots_de_la_duree(KF, ("x × y (2L+)", ""), REF) == "x y 2L+ average duration",
    "[L20] les signes qui ne sont ni lettre ni chiffre tombent des mots de la durée")
chk(lambda: all(_acceptee(c) for c in CO20) and all(c.depuis == "2025-06-23" for c in CO20),
    "[L20] chaque course est acceptée par la collecte (M2), ancienneté du dehors")

W1 = "According to IDC, buyers spent $10.0 billion on widgets in 2026."
W2 = "Gartner estimates buyers spent $12.0 billion on widgets in 2026."
S1 = "IDC says 30% of that spending goes to widgets."
S2 = "IDC says buyers grew their widget budgets by 130% over the decade."
G1 = "The National Registry counts 5,000 new gamma cases each year."
P1 = "According to Analysys, gamma is priced at $240,000 per year."
DU = "Patients stayed on gamma therapy for a median of 18 months in the trial."
DOCS20 = {"w-1": ("chiffres_de_marche", "https://news.test/w1", "2026-11-01", ["Widgets", W1, S1, S2]),
          "w-2": ("chiffres_de_marche", "https://news.test/w2", "2026-10-01", ["Widgets", W2]),
          "g-1": ("chiffres_de_marche", "https://news.test/g1", "2026-09-01", ["Registry", G1]),
          "p-1": ("chiffres_de_marche", "https://news.test/p1", "2026-09-02", ["Pricing", P1]),
          "own-d": ("annonces_importantes", "https://fictive.test/trial", "2026-08-01", ["Trial results", DU])}
RAPPORTE = {"widget buyers annual spending": ("w-1", "w-2"), "share spent on widgets": ("w-1",),
            "gamma disease new cases": ("g-1",), "gamma annual price": ("p-1",)}


def _doc20(e):
    genre, adr, publie, _ = DOCS20[e]
    return M2.Document(empreinte=e, emetteur="Fictive", genre=genre,
                       provenance=M2.Provenance(adaptateur="web", adresse=adr, publie_le=publie),
                       type_media="text/html", taille=10,
                       qualification=M2.Qualification(admise=True, niveau="B", motif=""), collecte_le=LE20)


def recueil20(courses):
    reps = []
    for c in courses:
        if c.sujet in RAPPORTE:
            reps.append(M2.Reponse(demande=c.demande("Fictive"), documents=tuple(_doc20(e) for e in RAPPORTE[c.sujet]),
                                   indisponibilite=None, depense=Depense(), collecte_le=LE20))
        elif c.sujet == "beta x share nowhere":
            reps.append(M2.Reponse(demande=c.demande("Fictive"), documents=(), depense=Depense(), collecte_le=LE20,
                                   indisponibilite=M2.Indisponibilite(genre=c.genre, emetteur="Fictive",
                                                                      raison="rien_publie", detail="aucun résultat")))
    return M2.Recueil(emetteur="Fictive", reponses=tuple(reps))   # la durée : pas collectée (trouvée au dossier)


async def monde20():
    d = M3.DepotMemoire()
    for e, (genre, adr, publie, lignes) in DOCS20.items():
        lec, _ = lecture_m3(e, genre, publie, lignes)
        await d.ranger_lecture({**lec, "adresse": adr}, lignes)
    ed = EM.DepotMemoire()
    await EM.etablir_fiche(ed, "Fictive", raison_sociale="Fictive Corp", auteur=EM.UTILISATEUR, motif="ouverture",
                           le=LE20, lieux=[("site", "fictive.test")])
    await EM.admettre_source(ed, source="news.test", portee=EM.PORTEE_GENERALE, natures=["interpretation"],
                             niveau="B", auteur=EM.UTILISATEUR, motif="presse admise", le=LE20)
    return d, await EM.lire_fiche(ed, "Fictive")


class Simule20:
    """Le modèle simulé de la lecture des grandeurs : documents en tête, puis la consigne, puis les grandeurs.
    `faute` : une erreur injectée (« echelle » : les montants lus en millions ; « part » : 30 lu « 30 » en unités ;
    « unite » : le prix rendu en $/an ; « sans_colonne » : la dépense rendue sans colonne)."""

    def __init__(self, faute=""):
        self.messages, self.faute = [], faute

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        self.messages.append(message)
        q = json.loads(message.split("GRANDEURS À CHERCHER\n", 1)[1])
        ids = dict(re.findall(r"^=== (D\d+) · \S+ · publié le \S+ · (\S+) ===$", message, re.M))
        D_ = {v.rsplit("/", 1)[1]: k for k, v in ids.items()}
        f = self.faute
        out = []
        for g in q["grandeurs"]:
            n, h = g["nom"], {"id": g["id"], "sort": "trouvee"}
            mont = "million" if f == "echelle" else "milliard"
            if n == "dépense des acheteurs" and "w1" in D_:
                col = {"colonne": ""} if f == "sans_colonne" else per("A1")
                h["sources"] = [
                    {"cabinet": "IDC", "date_du_cabinet": "2026-10", "unite": "$/an", "valeurs": [
                        {**col, "periode": "2026", "citation": cit(D_["w1"], 2, W1, "10.0", mont)}]},
                    {"cabinet": "Gartner", "date_du_cabinet": "2026-09", "unite": "$/an", "valeurs": [
                        {**per("A1", fin="2027-12-31" if f == "periode" else None), "periode": "2026",
                     "citation": cit(D_["w2"], 2, W2, "12.0", mont)}]}]
            elif n == "part consacrée" and "w1" in D_:
                h["sources"] = [{"cabinet": "IDC", "unite": "pourcent", "valeurs": [
                    {"colonne": "", "periode": "2026", "citation": cit(D_["w1"], 3, S1, "30",
                                                                       "unite" if f == "part" else "pourcent")}]}]
                if f == "part130":
                    h["sources"][0]["valeurs"][0]["citation"] = cit(D_["w1"], 4, S2, "130", "pourcent")
            elif n == "nouveaux patients" and "g1" in D_:
                h["sources"] = [{"cabinet": "National Registry", "unite": "clients/an", "valeurs": [
                    {"colonne": "", "periode": "chaque année",
                     "citation": cit(D_["g1"], 2, G1, "5,000", "millier" if f == "milliers" else "unité")}]}]
            elif n == "prix" and "p1" in D_:
                h["sources"] = [{"cabinet": "Analysys", "unite": "$/an" if f == "unite" else "$/client/an",
                                 "valeurs": [{"colonne": "", "periode": "2026",
                                              "citation": cit(D_["p1"], 2, P1, "240,000", "unite")}]}]
            elif n == "durée de gamma" and "trial" in D_:
                h["sources"] = [{"cabinet": "", "unite": "an" if f == "annees" else "mois", "valeurs": [
                    {"colonne": "", "periode": "essai", "citation": cit(D_["trial"], 2, DU, "18", "unite")}]}]
            else:
                h = {"id": g["id"], "sort": "pas_trouvee", "recherches": [{"ou": "D1", "cherche": n, "trouve": "rien"}]}
            out.append(h)
        return {"grandeurs": out}, Depense(modeles_usd=0.01)


async def _l20(faute="", fiches_en_plus=(CA_A1,), sans_dossier=False):
    d, fe = await monde20()
    m = Simule20(faute)
    ap = R.Approche(**{**AP20.__dict__, "fiches": AP20.fiches + tuple(fiches_en_plus)})
    if not sans_dossier:
        chd = await R.chemise(d, emetteur="Fictive", fiche_emetteur=fe)
        au_d = await R.lire_les_grandeurs_au_dossier(d, KF, ap, chd, modele=m, le=LE20, auteur="m8-4b4",
                                                     raison_sociale="Fictive Corp")
        ap = au_d.approche
    courses = R.courses_des_grandeurs(KF, ap.fiches, le=LE20)
    n_dos = len(m.messages)
    lu = await R.lire_les_grandeurs(d, KF, ap, recueil20(courses), courses, modele=m, le=LE20, auteur="m8-4b4",
                                    raison_sociale="Fictive Corp", fiche_emetteur=fe)
    m.dossier, m.dehors = m.messages[:n_dos], m.messages[n_dos:]
    return lu, m


L20 = run(_l20())
lu20, m20 = L20 if L20 else (None, None)
fi20 = {(tuple(f.ligne), f.variable): f for f in (lu20.fiches if lu20 else ())}
gl20 = {(g.ligne, g.nom): g for g in (lu20.grandeurs if lu20 else ())}
fg = fi20.get((GRAND, "taille_du_marche"))
chk(lambda: fg.sort == R.ESTIMEE and [v.colonne for v in fg.valeurs] == ["A1"]
    and abs(fg.valeurs[0].central - 3e9) < 1 and "colonnes sans valeur" in fg.motif and "A2" in fg.motif,
    "[L20] le produit recalculé par le code (10 Md × 30 %) ; un montant ne vaut que pour sa colonne, les autres "
    "restent vides, nommées (Q9)")
dep = gl20.get((GRAND, "dépense des acheteurs"))
chk(lambda: dep.sort == R.TROUVEE and (dep.valeurs[0].bas, dep.valeurs[0].central, dep.valeurs[0].haut) == (10e9, 10e9, 12e9)
    and "2 sources" in dep.methode and "IDC" in dep.methode and len(dep.pieces) == 2,
    "[L20] Q9 : deux sources — bas la plus basse, haut la plus haute, central la mieux rangée (à rang égal, la plus récente)")
pt20 = gl20.get((GRAND, "part consacrée"))
chk(lambda: abs(pt20.valeurs[0].central - 0.3) < 1e-12 and pt20.valeurs[0].colonne == ""
    and "reconduite" in pt20.methode and "− 35 %" in pt20.methode,
    "[L20] une part sans période reconduite à toutes les colonnes, dite ; une seule source : l'écart de son rang ; "
    "l'unité écrite « pourcent » ramenée à « (0-1) » (mesuré NVDA 2026-12-23)")
fgm = fi20.get((GAMMA, "ventes_au_pic"))
du20 = gl20.get((GAMMA, "durée de gamma"))
chk(lambda: fgm.sort == R.ESTIMEE and abs(fgm.valeurs[0].central - 5000 * 1.5 * 240000) < 1,
    "[L20] le code convertit l'unité écrite (18 mois → 1,5 an) : 5 000 × 1,5 an × 240 000 $")
chk(lambda: du20.sort == R.TROUVEE and du20.pieces[0].rang == R.SOCIETE
    and [x.lieu for x in du20.recherches] == [R.DOSSIER] and "gamma average duration" not in {c.sujet for c in lu20.courses},
    "[L20] I6 : une grandeur trouvée au dossier (rang société) n'a pas de course au dehors")
chk(lambda: len(m20.dossier) == 3 and all("fictive.test/trial" in x and "news.test" not in x for x in m20.dossier)
    and '"prix"' in "".join(m20.dossier) and '"part consacrée"' in "".join(m20.dossier),
    "[L20] I6 : toutes les grandeurs se lisent d'abord au dossier, pas seulement la durée")
chk(lambda: [x.lieu for x in gl20[(GAMMA, "prix")].recherches] == [R.DOSSIER, R.DEHORS],
    "[L20] I6 : une grandeur trouvée au dehors porte la recherche du dossier, puis la sienne")
fbx = fi20.get((BX, "taille_du_marche"))
nul = gl20.get((BX, "part de x"))
chk(lambda: fbx.sort == R.INTROUVABLE and nul.sort == R.INTROUVABLE
    and "rien rapporté : rien_publie" in nul.recherches[-2].rendu and nul.recherches[-1].lieu == R.DEHORS
    and "autres grandeurs" in nul.recherches[-1].requete
    and gl20[(BX, "dépense des acheteurs")].sort == R.TROUVEE,
    "[L20] I5 : une grandeur sans rien rapporté est introuvable, recherche nommée ; la décomposition reste sans valeur")
chk(lambda: len(lu20.appels) == 3 and all(x.startswith("SOCIÉTÉ : Fictive Corp") for x in m20.messages)
    and all(x.index("=== D1") < x.index("CONSIGNE.") < x.index("GRANDEURS À CHERCHER") for x in m20.messages),
    "[L20] une lecture par décomposition, documents puis consigne")
ch20 = {(l, v): {x.empreinte for x in c.documents} for l, v, c in (lu20.chemises if lu20 else ())}
chk(lambda: ch20[(GRAND, "taille_du_marche")] == {"w-1", "w-2"} and ch20[(GAMMA, "ventes_au_pic")] == {"g-1", "p-1"}
    and "news.test/g1" not in m20.dehors[0] and "news.test/w1" not in m20.dehors[1],
    "[L20] Q13 : une décomposition ne lit que les documents de ses propres courses")
chk(lambda: all("{provenance}" not in x and "{jours_d_ecart}" not in x for x in m20.messages)
    and "AU DEHORS" in m20.dehors[0] and "dossier de la société (ses dépôts" in m20.dossier[0],
    "[L20] la consigne dit d'où viennent les documents et l'écart de dates accepté")
ct20 = [c for c in lu20.controles if c.ligne == GRAND] if lu20 else []
chk(lambda: len(ct20) == 1 and not ct20[0].refus and ct20[0].rapports and abs(ct20[0].rapports[0][1] - 3.0) < 1e-9,
    "[L20] Q10 : le marché estimé posé contre les ventes de la ligne à la même colonne (rapport 3)")
L20e = run(_l20(fiches_en_plus=(fiche(GRAND, BASE, 9e12, 9e12, 9e12, cols=("A1",)),)))
fe20 = {(tuple(f.ligne), f.variable): f for f in L20e[0].fiches} if L20e else {}
chk(lambda: fe20[(GRAND, "taille_du_marche")].sort == R.INTROUVABLE
    and "ordre de grandeur refusé" in fe20[(GRAND, "taille_du_marche")].motif
    and any(c.refus for c in L20e[0].controles),
    "[L20] Q10 : un marché estimé sous les ventes de la ligne est refusé, nommé")
L20z = run(_l20("echelle"))
chk(lambda: "n'écrit pas l'échelle « million »" in " | ".join(L20z[0].refus),
    "[L20] erreur injectée (« $10.0 billion » lu en millions) : refusée dès la citation, nommée")
L20s = run(_l20(fiches_en_plus=()))
fs20 = {(tuple(f.ligne), f.variable): f for f in L20s[0].fiches} if L20s else {}
chk(lambda: fs20[(GRAND, "taille_du_marche")].sort == R.ESTIMEE
    and any("FY2025 (autre période : souple)" in n for c in L20s[0].controles if c.ligne == GRAND for n, _ in c.rapports),
    "[L20] sans ventes à la même colonne, la dernière publiée sert de borne souple : un signal, pas un refus")
L20p = run(_l20("part"))
chk(lambda: L20p and "« part consacrée » · sans période : échelle 'unite' incompatible" in " | ".join(L20p[0].refus)
    and {(tuple(f.ligne), f.variable): f for f in L20p[0].fiches}[(GRAND, "taille_du_marche")].sort == R.INTROUVABLE,
    "[L20] erreur injectée (une part écrite 30 lue en unités) : refusée, nommée")
L20q = run(_l20("part130"))
chk(lambda: L20q and "part hors de [0, 1] (1.3)" in " | ".join(L20q[0].refus),
    "[L20] une part publiée au-delà de 100 % est refusée, nommée")
L20t = run(_l20("periode"))
g20t = {(g.ligne, g.nom): g for g in L20t[0].grandeurs} if L20t else {}
chk(lambda: "période du chiffre close le 2027-12-31" in " | ".join(L20t[0].refus)
    and g20t[(GRAND, "dépense des acheteurs")].valeurs[0].haut < 12e9,
    "[L20] un chiffre d'une autre période que sa colonne est refusé, nommé ; l'autre source reste")
L20m, L20a = run(_l20("milliers")), run(_l20("annees"))
chk(lambda: "n'écrit pas l'échelle « millier » (5,000)" in " | ".join(L20m[0].refus),
    "[L20] « 5,000 cases » lu en milliers (× 1 000) : la phrase n'écrit pas l'échelle, refusé (mesuré RVMD 2026-12-23)")
chk(lambda: L20a and {(g.ligne, g.nom): g for g in L20a[0].grandeurs}[(GAMMA, "durée de gamma")].sort == R.INTROUVABLE,
    "[L20] « 18 months » rendu en années (× 12) : la phrase ne dit pas « an », refusé (mesuré RVMD 2026-12-23)")
chk(lambda: not RD.echelle_non_ecrite("Purchases of property and equipment 15,234", "million", REF)
    and not RD.echelle_non_ecrite("Spending reached $5bn in 2026.", "milliard", REF)
    and RD.echelle_non_ecrite("More than 229,000 people are diagnosed each year.1,2", "millier", REF),
    "[L20] l'échelle se lit dans la phrase, collée ou non ; une ligne de tableau la tient de son en-tête")
L20u = run(_l20("unite"))
chk(lambda: L20u and "d'une autre dimension" in " | ".join(L20u[0].refus),
    "[L20] une unité écrite d'une autre dimension que la grandeur : refusée, nommée")
L20c = run(_l20("sans_colonne"))
g20c = {(g.ligne, g.nom): g for g in L20c[0].grandeurs} if L20c else {}
chk(lambda: "un montant sans colonne" in " | ".join(L20c[0].refus)
    and g20c[(GRAND, "dépense des acheteurs")].valeurs[0].central == 12e9,
    "[L20] un montant rendu sans colonne est refusé ; l'autre source reste")
L20d = run(_l20(sans_dossier=True))
g20d = {(g.ligne, g.nom): g for g in L20d[0].grandeurs} if L20d else {}
chk(lambda: g20d[(GAMMA, "durée de gamma")].sort == R.INTROUVABLE
    and any("pas encore collectée" in x.rendu for x in g20d[(GAMMA, "durée de gamma")].recherches),
    "[L20] sans lecture du dossier, la durée part au dehors ; rien collecté : introuvable, nommé")


class _Coupe(Simule20):
    async def completer(self, *, message, **kw):
        if "news.test/p1" in message:
            raise RuntimeError("réponse coupée")
        return await super().completer(message=message, **kw)


async def _l20_coupe():
    d, fe = await monde20()
    return await R.lire_les_grandeurs(d, KF, AP20, recueil20(CO20), CO20, modele=_Coupe(), le=LE20, auteur="t",
                                      raison_sociale="Fictive Corp", fiche_emetteur=fe)


L20k = run(_l20_coupe())
chk(lambda: "non lue : lecture en échec : réponse coupée" in
    {(g.ligne, g.nom): g for g in L20k.grandeurs}[(GAMMA, "prix")].recherches[-1].rendu,
    "[L20] une lecture en échec se dit « non lue », jamais « aucun document montré »")
# Q14 : les mots de la durée donnés par la proposition ; à défaut ceux du code.
CIB = RM.dimension_de_variable("ventes_au_pic", REF)
FLUX = (ach("nouveaux patients", "clients/an", "x cases"), ach("prix", "$/client/an", "x price"))
d14 = [[i for i in RM.completer_duree(FLUX, CIB, REF, m) if i.complete_par_le_code] for m in ("median time on x", "")]
su14 = [RG._sujet(KF, af(GAMMA, "ventes_au_pic", M_GAMMA), i, REF) for x in d14 for i in x]
chk(lambda: su14 == [("median time on x", R.ORIGINE_PROPOSITION), ("gamma average duration", R.ORIGINE_DUREE)],
    "[L20] Q14 : la durée se cherche avec les mots de la proposition ; à défaut, ceux du code")
H14 = {"motif": "m", "duree_au_dehors": "median time on x", "ingredients": [
    {"nom": n, "unite": u, "perimetre": "p", "publieur": "q", "genre_du_publieur": "étude de marché",
     "correspond_a": "aucune", "au_dehors": w} for n, u, w in (("malades nouveaux", "clients/an", "x cases"),
                                                              ("tarif annuel", "$/client/an", "x price"))]}


def _prop14(mots):
    m_, sg = RA.modelisation_proposee({**H14, "duree_au_dehors": mots}, cmd(GAMMA, "ventes_au_pic", None, colonnes=("",)),
                                      "gamma", REF, classeur=KF)
    return [i.au_dehors for i in m_.ingredients if i.complete_par_le_code], sg


chk(lambda: _prop14("median time on x") == (["median time on x"], []) and _prop14("2026")[0] == [""]
    and "duree_au_dehors" in REF["approche"]["consigne"],
    "[L20] Q14 : la proposition porte les mots de la durée ; des mots que la collecte refuserait sont écartés")


# Q11 : le rang d'une source sur sa propre page, par le critère de son admission (M1).
async def _q11():
    ed = EM.DepotMemoire()
    await EM.etablir_fiche(ed, "Fictive", raison_sociale="Fictive Corp", auteur=EM.UTILISATEUR, motif="o", le=LE20,
                           lieux=[("site", "fictive.test")])
    for src, crit, niv in (("agence.test", "autorite_publique", "A"), ("revue.test", "publication_scientifique", "B"),
                           ("cabinet.test", "organisme_publiant_ses_estimations", "B"),
                           ("presse.test", "presse_financiere", "B+")):
        await EM.admettre_source(ed, source=src, portee=EM.PORTEE_GENERALE, natures=["mesure", "interpretation"],
                                 niveau=niv, auteur=EM.AUTEUR_EVALUATEUR, motif="t", le=LE20, critere=crit)
    rg = RDH.rangeur(await EM.lire_fiche(ed, "Fictive"))

    def doc(h):
        return R.DocumentMontre(id="D1", empreinte="e", lecteur="l", genre="chiffres_de_marche", publie_le="2026-01-02",
                                adresse=f"https://{h}/x", lignes=1, caracteres=1)
    ph = "an estimated 67,530 new cases"
    return {h: rg(doc(h), ph, cab, "") for h, cab in (("agence.test", "Agence X"), ("revue.test", ""),
            ("cabinet.test", "Cabinet X"), ("presse.test", "Agence X"), ("inconnu.test", "Agence X"))}


q11 = run(_q11()) or {}
chk(lambda: q11["agence.test"] == q11["revue.test"] == (R.TIERS_PUBLIE, "", "2026-01-02"),
    "[L11] Q11 : un organisme public, une publication scientifique sur sa propre page répond de ses chiffres")
chk(lambda: q11["cabinet.test"] == (R.CABINET_CITE, "cabinet.test", "2026-01-02"),
    "[L11] Q11 : un cabinet sur sa propre page est un cabinet cité, nommé par son domaine")
chk(lambda: isinstance(q11["presse.test"], str) and isinstance(q11["inconnu.test"], str),
    "[L11] Q11 : la presse ne compte que par le cabinet nommé dans la phrase")
r_cr = copy.deepcopy(REF)
r_cr["dehors"]["rang_par_critere"]["presse_financiere"] = "societe"
chk(lambda: _refuse(r_cr), "[L1] refusé : dehors — un critère ramené au rang de la société")
r_dur = copy.deepcopy(REF)
r_dur["grandeurs"]["duree"]["termes"] = "  "
chk(lambda: _refuse(r_dur), "[L1] refusé : grandeurs — termes de la durée sans lettre")
r_bo = copy.deepcopy(REF)
r_bo["grandeurs"]["bornes"]["taille_du_marche"][0]["variable"] = "taille_du_marche"
chk(lambda: _refuse(r_bo), "[L1] refusé : grandeurs — une hypothèse bornée par elle-même")
r_rg = copy.deepcopy(REF)
r_rg["grandeurs"]["rang_prefere"] = ["societe", "societe", "cabinet_cite"]
chk(lambda: _refuse(r_rg), "[L1] refusé : grandeurs — un ordre des rangs incomplet")
r_md = copy.deepcopy(REF)
del r_md["grandeurs"]["mots_de_duree"]["mois"]
r_me = copy.deepcopy(REF)
r_me["dossier"]["mots_d_echelle"]["million"] = []
chk(lambda: _refuse(r_md) and _refuse(r_me), "[L1] refusé : une durée ou une échelle sans mot pour la reconnaître")
r_ue = copy.deepcopy(REF)
r_ue["grandeurs"]["unites_ecrites"]["%"] = "pour-mille"
chk(lambda: _refuse(r_ue), "[L1] refusé : grandeurs — un nom d'unité ramené hors de la liste fermée")


sys.exit(B.summary())
