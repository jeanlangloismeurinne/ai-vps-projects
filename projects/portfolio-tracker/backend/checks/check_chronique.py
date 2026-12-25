"""LA CHRONIQUE (module `chronique`), hors ligne : dépôt en mémoire, page réelle de la valorisation, agrégateur simulé. Rougi par `negatif_chronique.sh`.

  [H1] trois relevés, le cours au jour de sa cotation ; rejouer n'ajoute que ce qui manquait   [H2] la valeur d'un jour se refait depuis sa pièce, au chiffre près
  [H3] des chiffres inchangés ne se recopient pas   [H4] un relevé manqué se nomme et ne s'invente pas   [H5] le consensus se lit sans rien ranger au dossier ; sa clef ne sort pas
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.chronique import contrat as H  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402
from app.modules.recueil import adaptateurs as AD  # noqa: E402
from app.modules.valorisation import contrat as M10  # noqa: E402

b = Bilan()
PAGE = json.loads((BACKEND / "checks/fixtures/valorisation_nvda.json").read_text(encoding="utf-8"))      # copiée du réel le 2026-12-24
COMP = json.loads((BACKEND / "checks/fixtures/comparables_nvda.json").read_text(encoding="utf-8"))      # copiés du réel le 2026-12-25
COURS = {"valeur": 141.83, "le": "2026-12-24"}
PAGE = {**PAGE, "valeur": M10.valoriser(PAGE, COURS, COMP, variantes=[]), "exceptions": ["ce que la valeur ne lit pas"]}
b.require([PAGE["valeur"]] if PAGE["valeur"]["possible"] else [], 1, "[H2] la page réelle a une valeur")
CLEF = "clef-secrete-de-controle"
CONS = {"fournisseur": "exemple.example", "lignes": [{"date": "2028-01-31", "revenueAvg": 110e9}]}


async def principal():
    d = H.DepotMemoire()
    r = await H.consigner(d, "FICT", le="2026-12-25", page=PAGE, comparables=COMP, consensus=CONS)
    x = await H.lire(d, "FICT")
    b.check(r == {"neufs": ["cours", "valeur", "consensus"], "manques": []} and [len(x[g]) for g in H.GENRES] == [1, 1, 1], "[H1] un soir : trois relevés, aucun manque")
    b.check([z["le"] for z in x["cours"]] == ["2026-12-24"] and x["valeur"][0]["le"] == "2026-12-25", "[H1] le cours est rangé au jour de sa cotation, la valeur au jour du relevé")
    r = await H.consigner(d, "FICT", le="2026-12-25", page=PAGE, comparables=COMP, consensus=CONS)
    b.check(r["neufs"] == [], "[H1] rejouer le même soir n'ajoute rien")

    v = x["valeur"][0]
    p = await H.lire_la_piece(d, v["piece"])
    try:
        refaite = M10.valeur_seule(p["page"], v["cours"], p["comparables"])
    except KeyError as exc:
        refaite = f"la pièce ne porte pas {exc}"
    b.check(refaite == v["central"], "[H2] la valeur du jour se refait depuis sa pièce, au chiffre près")
    b.check("exceptions" not in p["page"] and "valeur" not in p["page"], "[H2] la pièce ne garde que ce que la valorisation lit")
    b.check(v.get("taux") == PAGE["valeur"]["taux"] and v["bas"] < v["central"] < v["haut"], "[H2] la fourchette et le taux du jour sont gardés")

    await H.consigner(d, "FICT", le="2026-12-28", page={**PAGE, "exceptions": ["autre"]}, comparables=COMP, consensus=CONS)
    x = await H.lire(d, "FICT")
    b.check(len(x["valeur"]) == 2 and len({z["piece"] for z in x["valeur"]}) == 1 and len({z["piece"] for z in x["consensus"]}) == 1, "[H3] des chiffres inchangés : deux relevés, une seule pièce")
    b.check(len(x["cours"]) == 1, "[H3] un cours déjà coté ce jour-là ne se range pas deux fois")
    autre = json.loads(json.dumps(PAGE))
    autre["plan"]["tresorerie"] += 1
    await H.consigner(d, "FICT", le="2026-12-29", page=autre, comparables=COMP, consensus=CONS)
    b.check(len({z["piece"] for z in (await H.lire(d, "FICT"))["valeur"]}) == 2, "[H3] un chiffre qui bouge fait une pièce neuve")

    d = H.DepotMemoire()
    r = await H.consigner(d, "NUE", le="2026-12-25", page=None, comparables=None, sans_page="le classeur attend", sans_consensus="hors_offre")
    b.check(r["neufs"] == [] and [m.split(" : ")[1] for m in r["manques"]] == ["aucun cours connu", "le classeur attend", "hors_offre"], "[H4] sans page ni consensus : rien de rangé, trois manques nommés")
    b.check(all(not z for z in (await H.lire(d, "NUE")).values()), "[H4] le trou se voit à la lecture")
    r = await H.consigner(d, "NUE", le="2026-12-25", page=None, comparables=None, consensus=CONS)
    b.check(r["neufs"] == ["consensus"], "[H1] ce qui manquait se complète le même soir")
    r = await H.consigner(d, "NUE", le="2026-12-26", page=None, comparables=None, consensus={**CONS, "lignes": []}, sans_consensus="")
    b.check(r["neufs"] == [], "[H4] une réponse vide n'est pas un consensus")

    # [H5] l'agrégateur réel, son transport simulé : « PAYE » est hors de l'offre gratuite
    class Transport:
        vus: list[str] = []

        async def lire(self, adresse):
            self.vus.append(adresse)
            return AD.Lu(402, b"Premium", "text/plain") if "PAYE" in adresse else AD.Lu(200, json.dumps(CONS["lignes"]).encode(), "application/json")

    class Payant:
        """Un moteur de recherche payant qui saurait ce genre : il ne doit jamais être appelé."""
        nom, famille, appels = "payant", AD.WEB, 0

        def sait(self, genre):
            return True

        async def chercher(self, appel):
            Payant.appels += 1
            return AD.Trouvaille(raison="rien_publie", detail="cherché sur le web")

    class Outils:
        transport, moteur, adaptateurs = Transport(), None, (*AD.tous(clef_agregateur=CLEF), Payant())

    ed = E.DepotMemoire()
    for em, sym in (("FICT", "FICT"), ("PAYANTE", "PAYE")):
        await E.etablir_fiche(ed, em, raison_sociale=em, auteur=E.UTILISATEUR, motif="contrôle", le="2026-12-25", cotations=[("NASDAQ", sym)])
    lu, manque = await R.consensus_du_jour(emetteurs_depot=ed, outils=Outils, emetteur="FICT", le="2026-12-25")
    b.check(lu is not None and lu["lignes"] == CONS["lignes"] and manque == "", "[H5] couverte : les prévisions telles que reçues")
    b.check(any(CLEF in a for a in Transport.vus) and CLEF not in json.dumps([lu, manque]), "[H5] la clef sert à lire et ne sort pas")
    lu, manque = await R.consensus_du_jour(emetteurs_depot=ed, outils=Outils, emetteur="PAYANTE", le="2026-12-25")
    b.check(lu is None and "hors de l'offre" in manque and CLEF not in manque, "[H5] hors de l'offre gratuite : nommé, sans la clef")
    b.check(Payant.appels == 0 and len(Transport.vus) == 2, "[H5] l'agrégateur seul est interrogé, jamais le web payant")


asyncio.run(principal())
sys.exit(b.summary())
