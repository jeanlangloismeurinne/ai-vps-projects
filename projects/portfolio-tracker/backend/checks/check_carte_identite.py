"""Lot C quater — une ligne garde son identité d'une relève à l'autre (M4 rouvert : `roadmap/V3/M4-reouverture-refaits.md`,
« Lot C quater », lignes Q1-Q7) sur la société FICTIVE de la carte : aucune base, aucun réseau, aucun modèle, aucune
dépense. Rougi par `negatif_carte_identite.sh`.

*Ce que ferait un vrai fonds* : l'analyste suit le même produit d'une note à l'autre, quel que soit le libellé qu'il lui
donne ce trimestre ; il ne prend un produit pour un autre que si le doute est réel, et il le dit.

  [Q1] même nom, libellé de marché changé, produit hors ligne propre : retrouvé (même vers un libellé sans rapport)
  [Q2] ligne propre : libellés compatibles retrouvés ; incompatibles jamais
  [Q3] par un autre nom, à défaut du même nom ; le même nom prime ; une ligne de métier n'est jamais « retrouvée »
  [Q4] plusieurs candidats : ambiguë, candidats nommés, jamais choisie (rejeu d'une correction : conflit nommé)
  [Q5] reconduction : axe et débat dont les lignes sont retrouvées restent reconductibles, mention ancienne → nouvelle ;
       reconduits, ils portent les clés de la carte relevée
  [Q6] rejeu des corrections : ligne retrouvée appliquée, le sort le dit ; l'écran et le classeur reçoivent la
       correction avec les nouvelles clés ; reprise ainsi, la validation suivante l'accepte
  [Q7] métier reconduit : le nom validé tient, le nom relu devient un ancien nom, ses produits y restent rattachés
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _carte_fictive as CF  # noqa: E402 — la société fictive de la carte (détenteur unique)
import check_carte_dossier as CDK  # noqa: E402 — `etablir` au dossier, la collecte réglée (détenteur unique)
import check_comptes_dossier as KD  # noqa: E402 — le bilan
from app.modules.carte import contrat as C  # noqa: E402

b = KD.Bilan2()
EM, JOUR = CF.EMETTEUR, CF.LE
PLUS_TARD = "2026-12-20"
ECRAN = Path("/frontend/components/v2/CarteEmetteur.js")
# Au relevé suivant, le classement redécide : Zeta Analyzer sans marché, Fictinib « plaque psoriasis ».
CHAMPS2 = {**CF.CHAMPS,
           ("Zeta Analyzer", "hospital laboratories"): {"produit": "Zeta Analyzer", "precision": "hospital"},
           ("Zeta Analyzer 2", "hospital laboratories"): {"produit": "Zeta Analyzer", "precision": "hospital"},
           ("Fictinib", "psoriasis"): {"produit": "Fictinib", "quoi": "plaque psoriasis"}}
RENOMME_INS = "Instruments (INS) revenue is reported for two end markets."


def avec(carte, cible, **champs):
    """La carte, un élément (par son nom) modifié — une relève qui le relit autrement."""
    return replace(carte, elements=tuple(replace(e, **champs) if e.nom == cible else e for e in carte.elements))


def elt(carte, nom, quoi=None):
    return next(e for e in carte.elements if e.nom == nom and (quoi is None or e.quoi == quoi))


async def scenario():
    depot, kd = C.DepotMemoire(), await CF.depot_fictif()
    c1 = (await CDK.etablir(depot, kd, modele=CF.Simule())).rangee
    zeta, fictinib = elt(c1.carte, "Zeta Analyzer").cle(), elt(c1.carte, "Fictinib").cle()
    geste = {"genre": C.RENOMMER, "ligne": list(fictinib), "noms": ["Fictinib (psoriasis)"],
             "qualification": C.PROPRE_AU_DOSSIER}
    v1 = await C.valider(depot, EM, carte=c1.empreinte, auteur="gerant", motif="carte relue contre le rapport",
                         le=JOUR, debats=[{"question": "Zeta Analyzer et Fictinib : deux paris distincts ?",
                                           "lignes": [list(zeta), list(fictinib)]}],
                         axes=[{"angle": "produit", "nom": "Fictinib", "parametre": "part des ventes",
                                "effet": "porte la croissance", "lignes": [list(fictinib)]}],
                         gestes=[geste])
    lec, lignes = CF.lecture_m3("doc-communique-3", "annonces_importantes", "2026-12-02",
                                ["Communiqué fictif trois.", "Our products include the Zeta Analyzer 4."])
    await kd.ranger_lecture(lec, lignes)
    c2 = (await CDK.etablir(depot, kd, modele=CF.Simule(champs=CHAMPS2))).rangee
    ecran2 = await C.vue_ecran(depot, EM)
    classeur = await C.gestes_retenus(depot, EM, c2.carte)
    rep = ecran2["carte"]["retenue"]["gestes"][0]
    reprise = {"genre": rep["genre"], "ligne": rep["ligne"], "noms": rep["noms"],
               "qualification": C.PROPRE_AU_DOSSIER}
    try:
        v2 = await C.valider(depot, EM, carte=c2.empreinte, auteur="gerant", motif="carte relevée relue contre le T3",
                             le=PLUS_TARD, debats=[{"reconduit": 1}], axes=[{"reconduit": 1}], gestes=[reprise])
    except C.ValidationRefusee as exc:
        v2 = str(exc)
    return dict(c1=c1, c2=c2, v1=v1, v2=v2, ecran2=ecran2, classeur=classeur, zeta=zeta, fictinib=fictinib)


async def scenario_nom():
    """Q7 : relevé après validation, le modèle nomme Instruments « Instruments (INS) »."""
    depot, kd = C.DepotMemoire(), await CF.depot_fictif()
    c1 = (await CDK.etablir(depot, kd, modele=CF.Simule())).rangee
    await C.valider(depot, EM, carte=c1.empreinte, auteur="gerant", motif="carte relue contre le rapport", le=JOUR,
                    debats=[CDK.bon_debat(c1.carte)])
    lec, lignes = CF.lecture_m3("doc-communique-4", "annonces_importantes", "2026-12-03",
                                ["Communiqué fictif quatre.", RENOMME_INS])
    await kd.ranger_lecture(lec, lignes)
    metiers = [{**CF.METIERS[0], "nom": "Instruments (INS)", "phrase": RENOMME_INS}, CF.METIERS[1]]
    inventaire = [{**e, "metier": "Instruments (INS)"} if e["metier"] == "Instruments" else e for e in CF.INVENTAIRE]
    c2 = (await CDK.etablir(depot, kd, modele=CF.Simule(metiers=metiers, inventaire=inventaire))).rangee
    return c1, c2


def main() -> int:
    o, exc = CF.run(scenario())
    if exc is not None:
        b.check(False, f"[Q] le scénario principal a planté : {exc!r}")
        return b.summary()
    a = o["c1"].carte

    # ── [Q1] hors ligne propre : le libellé n'est qu'une description ──
    zeta = elt(a, "Zeta Analyzer")
    b.check(zeta.traitement != C.LIGNE_PROPRE, "[Q1] la fixture : Zeta Analyzer est dans son métier", zeta.traitement)
    sans = avec(a, "Zeta Analyzer", quoi="", marche="")
    autre = avec(a, "Zeta Analyzer", quoi="imaging", marche="imaging")
    r1, n1 = sans.retrouver(zeta.cle(), a)
    r2, _ = autre.retrouver(zeta.cle(), a)
    b.check(r1 == ("zeta analyzer", "") and "retrouvée" in n1 and r2 == ("zeta analyzer", "imaging"),
            "[Q1] même nom, marché changé, hors ligne propre : retrouvé, la mention dit ancienne → nouvelle",
            f"{r1} {n1} {r2}")

    # ── [Q2] ligne propre : libellés compatibles seulement ──
    fic = elt(a, "Fictinib")
    b.check(fic.traitement == C.LIGNE_PROPRE, "[Q2] la fixture : Fictinib est une ligne propre", fic.traitement)
    ok, _ = avec(a, "Fictinib", quoi="plaque psoriasis").retrouver(fic.cle(), a)
    ko, nko = avec(a, "Fictinib", quoi="eczema").retrouver(fic.cle(), a)
    b.check(ok == ("fictinib", "plaque psoriasis") and ko is None and "absente" in nko,
            "[Q2] ligne propre : « psoriasis » / « plaque psoriasis » retrouvée ; « eczema » jamais (absente)",
            f"{ok} {ko} {nko}")

    # ── [Q3] par un autre nom ; le même nom prime ; jamais une ligne de métier ──
    alias = avec(a, "Zeta Analyzer", nom="ZA-100", autres_noms=("Zeta Analyzer",))
    r3, _ = alias.retrouver(zeta.cle(), a)
    deux = replace(a, elements=a.elements + (replace(zeta, nom="Zeta Lab", autres_noms=("Zeta Analyzer",),
                                                     quoi="imaging", marche="imaging"),))
    deux = replace(deux, elements=tuple(replace(e, quoi="", marche="") if e.nom == "Zeta Analyzer" else e
                                        for e in deux.elements))
    r4, _ = deux.retrouver(zeta.cle(), a)
    metier = a.metiers[0].cle()
    r5, n5 = replace(a, metiers=a.metiers[1:]).retrouver(metier, a)
    from app.modules.carte import coeur
    b.check(r3 == (coeur.forme("ZA-100"), "diagnostics"),
            "[Q3] renommé, l'ancien nom en autre nom : retrouvé par son autre nom", f"{r3}")
    b.check(r4 == ("zeta analyzer", ""), "[Q3] le même nom prime sur un autre produit qui porte ce nom en autre nom",
            f"{r4}")
    b.check(r5 is None and "absente" in n5, "[Q3] une ligne de métier disparue n'est jamais « retrouvée »", f"{r5} {n5}")

    # ── [Q4] plusieurs candidats : ambiguë ──
    fictimab = [e for e in a.elements if e.nom == "Fictimab"]
    b.require(fictimab, 2, "[Q4] la fixture : Fictimab a deux indications")
    depuis = replace(a, elements=tuple(e for e in a.elements if e.nom != "Fictimab")
                     + (replace(fictimab[0], quoi="", moment="", marche=""),))
    r6, n6 = a.retrouver(("fictimab", ""), depuis)
    g = C.Geste(genre=C.RENOMMER, ligne=("fictimab", ""), noms=("Fictimab",))
    _, sorts = a.rejouer([g], depuis)
    b.check(r6 is None and "ambiguë" in n6 and "asthma" in n6 and "urticaria" in n6,
            "[Q4] sans marché sur la carte précédente, deux indications ici : ambiguë, les deux nommées", f"{r6} {n6}")
    b.check(sorts[0].sort == C.CONFLIT and "ambiguë" in sorts[0].motif,
            "[Q4] rejeu d'une correction sur une ligne ambiguë : conflit, l'ambiguïté nommée", f"{sorts}")

    # ── [Q5] la reconduction ──
    rec = o["ecran2"]["carte"]["reconduction"] or {}
    nz, nf = ["zeta analyzer", ""], ["fictinib", "plaque psoriasis"]
    d0 = (rec.get("debats") or [{}])[0]
    a0 = (rec.get("axes") or [{}])[0]
    b.check(o["c2"].empreinte != o["c1"].empreinte and d0.get("reconductible") and a0.get("reconductible")
            and d0.get("lignes") == [nz, nf] and a0.get("lignes") == [nf]
            and len(d0.get("retrouvees") or []) == 2 and len(a0.get("retrouvees") or []) == 1,
            "[Q5] relevée, les produits reclassés : débat et axe reconductibles, chaque ligne retrouvée mentionnée, "
            "les clés de la carte relevée montrées", f"{d0} {a0}"[:700])
    v2 = o["v2"]
    b.check(not isinstance(v2, str) and [list(k) for k in v2.debats[0].lignes] == [nz, nf]
            and [list(k) for k in v2.axes[0].lignes] == [nf] and v2.debats[0].origine == C.DEBAT_RECONDUIT,
            "[Q5] reconduits : débat et axe portent les clés de la carte relevée", f"{v2}"[:500])

    # ── [Q6] le rejeu des corrections ──
    ret = o["ecran2"]["carte"]["retenue"]
    s0 = ret["sorts"][0]
    b.check(s0["sort"] == C.APPLIQUE and "retrouvée" in s0["motif"] and ret["gestes"][0]["ligne"] == nf
            and "Fictinib (psoriasis)" in [x["nom"] for x in ret["arbre"]],
            "[Q6] la correction sur une ligne reclassée : appliquée, le sort dit « ligne retrouvée », l'écran la "
            "reçoit avec la nouvelle clé", f"{ret}"[:600])
    b.check(len(o["classeur"]) == 1 and list(o["classeur"][0].ligne) == nf,
            "[Q6] le classeur reçoit la correction avec la nouvelle clé (`gestes_retenus`)", f"{o['classeur']}")
    b.check(not isinstance(v2, str) and [list(g.geste.ligne) for g in v2.gestes] == [nf] and not v2.abandons,
            "[Q6] reprise avec la nouvelle clé, la validation suivante l'accepte (ni oubliée ni abandonnée)", f"{v2}"[:400])
    vue_s = ECRAN.read_text() if ECRAN.exists() else ""
    b.check("c.retenue.gestes" in vue_s and "x.retrouvees" in vue_s,
            "[Q6] l'écran reprend les corrections réancrées et montre les lignes retrouvées", str(ECRAN.exists()))

    # ── [Q7] le nom du métier reconduit ──
    r7, exc7 = CF.run(scenario_nom())
    if exc7 is not None:
        b.check(False, f"[Q7] le scénario a planté : {exc7!r}")
    else:
        n1_, n2_ = r7
        m2 = {m.nom: m for m in n2_.carte.metiers}
        b.check("Instruments" in m2 and "Instruments (INS)" in m2["Instruments"].anciens_noms
                and "reconduit" in m2["Instruments"].motif
                and any(e.metier == "Instruments" and e.nom == "Zeta Analyzer" for e in n2_.carte.elements)
                and {k for k, _ in n1_.carte.lignes() if k[1] == ""} <= {k for k, _ in n2_.carte.lignes()},
                "[Q7] métier relu « Instruments (INS) » : le nom validé tient, l'autre en ancien nom, ses produits "
                "rattachés, ses lignes de métier inchangées",
                str([(m.nom, m.anciens_noms) for m in n2_.carte.metiers]))
    return b.summary()


if __name__ == "__main__":
    sys.exit(main())
