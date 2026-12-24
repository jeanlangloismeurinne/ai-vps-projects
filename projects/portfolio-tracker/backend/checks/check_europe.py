"""Une société européenne, de son dépôt à la question posée au modèle (Schneider Electric, rapports réels allégés de leur mise en page).
Hors ligne ; `negatif_europe.sh`.

  [U1] le dépôt européen : l'identité par le nom, à la forme sociale près ; jamais une société du registre américain, jamais un homonyme
       tranché ; un dépôt par exercice, déjà rangé jamais relu
  [U2] les comptes : cinq exercices, tout boucle, en euros ; une fin de période exclusive se lit la veille ; aucune autre monnaie mêlée
  [U3] la ventilation lue dans les notes : retenue seulement si elle s'additionne au chiffre d'affaires déposé
  [U4] le carnet en euros : un montant en dollars converti au cours de sa période, le publié restant écrit ; sans cours, refusé
  [U5] la consigne et la question parlent en euros ; une société en dollars garde la consigne réglée
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Bilan  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.modules.calcul import contrat as CA  # noqa: E402
from app.modules.carnet import contrat as CN  # noqa: E402
from app.modules.comptes import contrat as m4  # noqa: E402
from app.modules.comptes import serialisation as Z  # noqa: E402
from app.modules.comptes.adaptateurs import donnees_structurees as DS  # noqa: E402
from app.modules.comptes.adaptateurs import notes as NT  # noqa: E402
from app.modules.comptes import coeur as K4  # noqa: E402
from app.modules.recherche import change as CH  # noqa: E402
from app.modules.recherche import releve as RV  # noqa: E402
from app.modules.recueil import adaptateurs as AD  # noqa: E402
from app.modules.recueil.adaptateurs import registre_esef as RE  # noqa: E402
from app.modules.recueil.adaptateurs.banque_centrale import BanqueCentrale  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures" / "europe"
ANS = {2021: "2022-03-30", 2022: "2023-04-01", 2023: "2024-04-01", 2024: "2025-04-01", 2025: "2026-04-01"}
RAPPORTS = {a: (FIX / f"schneider_{a}.json").read_bytes() for a in ANS}
LEI = "969500A1YF1XUYYXS284"
b = Bilan()


def chk(f, nom):
    try:
        ok, detail = bool(f()), ""
    except Exception as exc:  # noqa: BLE001 — une exception est un rouge, avec son motif
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    b.check(ok, nom + (f" — {detail}" if detail else ""))


# ── [U1] ──────────────────────────────────────────────────────────────────────
class Fiche:
    def __init__(self, nom, pays="", **refs):
        self.emetteur, self.raison_sociale, self.pays, self.cotations, self._r = "SU", nom, pays, (), refs

    def reference(self, r):
        return self._r.get(r)


class T:
    def __init__(self, pages):
        self.pages, self.vues = pages, []

    async def lire(self, adresse):
        self.vues.append(adresse)
        x = next((v for k, v in self.pages.items() if k in adresse), None)
        return x if x is not None else AD.Lu(404)


def js(o):
    return AD.Lu(200, json.dumps(o).encode(), "application/json")


def entite(lei, nom, etat="ACTIVE", pays="FR"):
    return {"attributes": {"lei": lei, "entity": {"legalName": {"name": nom}, "status": etat, "jurisdiction": pays}}}


def depot(an, **kw):
    return {"attributes": {"period_end": f"{an}-12-31", "date_added": f"{ANS.get(an, '2021-04-01')} 00:00:00", "fxo_id": f"{LEI}-{an}", "json_url": f"/{an}.json", "report_url": f"/{an}.xhtml", **kw}}


GLEIF = [entite(LEI, "SCHNEIDER ELECTRIC SE"), entite("HU", "SE - CEE SCHNEIDER ELECTRIC KFT", pays="HU"), entite("X", "Schneider Electric SA", etat="INACTIVE")]
esef = RE.RegistreEsef()
ident = lambda f, l=GLEIF: asyncio.run(esef.identifier(f, T({"gleif": js({"data": l})})))  # noqa: E731
i1 = ident(Fiche("Schneider Electric"))
chk(lambda: i1.issue == "trouvee" and i1.references == (("lei", LEI),) and i1.pays == "FR", "[U1] trouvée par son nom, à la forme sociale près ; ni filiale ni société radiée")
chk(lambda: ident(Fiche("Schneider Electric", sec_cik="1")).issue == "inconnue", "[U1] une société du registre américain n'est pas cherchée en Europe par son nom")
chk(lambda: ident(Fiche("Schneider Electric"), GLEIF + [entite("L2", "Schneider Electric S.A.", pays="LU")]).issue == "homonyme", "[U1] deux entités actives du même nom : jamais tranché")

TROIS = GLEIF + [entite("BE1", "Schneider Electric", pays="BE"), entite("IT1", "SCHNEIDER ELECTRIC S.P.A.", pays="IT")]
chk(lambda: ident(Fiche("Schneider Electric", "FR"), TROIS).references == (("lei", LEI),) and ident(Fiche("Schneider Electric", "DE"), TROIS).issue == "homonyme", "[U1] des filiales du même nom : le pays de la fiche départage, sinon rien")

from app.modules.emetteurs import contrat as E  # noqa: E402


async def completee():
    d = E.DepotMemoire()
    await E.etablir_fiche(d, "SU", raison_sociale="Schneider Electric", pays="FR", auteur=E.UTILISATEUR, motif="ouverture", le="2026-12-24", cotations=[("Euronext Paris", "SU")])
    await E.completer_identite(d, "SU", raison_sociale=i1.raison_sociale, pays=i1.pays, cotations=list(i1.cotations), references=list(i1.references), auteur="systeme:documentation", motif="identité lue au dépôt européen", le="2026-12-24")
    return await E.lire_fiche(d, "SU")
try:
    fc = asyncio.run(completee())
except Exception as exc:  # noqa: BLE001 — l'assert qui suit le dit
    fc = N(reference=lambda r, e=exc: str(e), raison_sociale="", cotations=())
chk(lambda: fc.reference("lei") == LEI and fc.raison_sociale == "SCHNEIDER ELECTRIC SE" and [(x.place, x.symbole) for x in fc.cotations] == [("Euronext Paris", "SU")], "[U1] la fiche se complète ; un registre muet sur les cotations ne les efface pas")


def chercher(genre, deja=None, fiche=None, extra=()):
    t = T({"/filings": js({"data": [depot(a) for a in range(2018, 2026)] + list(extra)}), ".json": js({"facts": {}}), ".xhtml": AD.Lu(200, b"<html>x</html>", "application/xhtml+xml")})

    async def d(i):
        return (deja or {}).get(i, {})
    return asyncio.run(esef.chercher(AD.Appel(N(genre=genre, depuis=""), fiche or Fiche("x", lei=LEI), {}, t, None, d, "2026-12-24"))), t


tr, _ = chercher("donnees_comptables_structurees")
chk(lambda: [x.provenance.faits_au[:4] for x in tr.trouves] == ["2025", "2024", "2023", "2022", "2021", "2020"] and len({x.provenance.identifiant for x in tr.trouves}) == 6,
    "[U1] un dépôt par exercice, les six derniers, chacun à son identifiant")
tr2, t2 = chercher("donnees_comptables_structurees", {f"{LEI}-2025": {"donnees": "abc"}})
chk(lambda: tr2.trouves[0].empreinte_connue == "abc" and not any("/2025.json" in v for v in t2.vues), "[U1] un dépôt déjà rangé n'est pas relu")
chk(lambda: chercher("derniers_comptes_annuels", extra=[depot(2025, date_added="2026-06-01 00:00:00", report_url="/corrige.xhtml")])[0].trouves[0].provenance.adresse.endswith("/corrige.xhtml"),
    "[U1] un exercice déposé deux fois : le dernier dépôt")
chk(lambda: chercher("donnees_comptables_structurees", fiche=Fiche("x"))[0].raison == "non_applicable", "[U1] sans identifiant : non applicable, dit")


from app.modules.recueil.adaptateurs.registre_sec import RegistreSec  # noqa: E402
SYMBOLES = js({"fields": ["cik", "name", "ticker", "exchange"], "data": [[311337, "SUNCOR ENERGY INC", "SU", "NYSE"], [1045810, "NVIDIA CORP", "NVDA", "Nasdaq"]]})


def en_amerique(nom, *cotations, emetteur="SU"):
    f = Fiche(nom)
    f.emetteur, f.cotations = emetteur, tuple(N(place=p, symbole=x) for p, x in cotations)
    i = asyncio.run(RegistreSec().identifier(f, T({"company_tickers": SYMBOLES, "submissions": js({"name": "x"})})))
    return i.issue, dict(i.references).get("sec_cik")


chk(lambda: en_amerique("Schneider Electric", ("Euronext Paris", "SU")) == ("inconnue", None), "[U1] « SU » à Paris n'est pas « SU » à New York : un symbole n'est unique que sur sa place")
chk(lambda: en_amerique("Suncor", ("NYSE", "SU")) == ("trouvee", "311337") and en_amerique("NVDA", emetteur="NVDA") == ("trouvee", "1045810"), "[U1] cotée sur une place du registre, ou sans cotation déclarée : trouvée par son symbole")

from app.modules.recueil.adaptateurs.site import SiteEmetteur  # noqa: E402
PAGE = "".join(f'<a href="/assets/pdf/{x}">{t}</a>' for x, t in (("release-q1-revenues-2026", "Q1 revenues"), ("accounts-hy-results-2026", "Financial statements"), ("release-Q3-revenues-2026", "Q3 revenues"), ("governance", "Governance")))


def site(genre):
    async def rien(i):
        return {}
    f = Fiche("x")
    f.lieux = [N(genre="relations_investisseurs", adresse="ex.test/ir/")]
    t = T({"/ir/": AD.Lu(200, PAGE.encode(), "text/html"), "/assets/": AD.Lu(200, b"%PDF-1.7 x", "application/pdf")})
    return [x.provenance.adresse.rsplit("/", 1)[1] for x in asyncio.run(SiteEmetteur().chercher(AD.Appel(N(genre=genre, depuis="", sujet="", adresse=""), f, {}, t, None, rien, "2026-12-24"))).trouves]


chk(lambda: site("comptes_intermediaires") == ["accounts-hy-results-2026"] and site("annonces_importantes") == ["release-q1-revenues-2026", "release-Q3-revenues-2026"],
    "[U1] sur le site : les comptes semestriels et les communiqués de ventes, sous les noms que l'Europe leur donne")


der = lambda **r: asyncio.run(esef.dernier_depot(Fiche("x", **r), T({"/filings": js({"data": [depot(a) for a in (2024, 2025, 2023)]})}), ["derniers_comptes_annuels"]))  # noqa: E731
chk(lambda: (der(lei=LEI).identifiant, der(lei=LEI).depose_le) == (f"{LEI}-2025", ANS[2025]) and der().identifiant == "", "[U1] le courrier : le dernier rapport annuel déposé en Europe est relevé")


def annuel(liste, bout=b"%PDF-1.7 x"):
    async def rien(i):
        return {}
    f = Fiche("x")
    f.lieux = [N(genre="relations_investisseurs", adresse="ex.test/ir/")]
    t = T({"/ir/": AD.Lu(200, b'<a href="/annual-reports/">Annual reports</a>', "text/html"), "/annual-reports/": AD.Lu(200, liste, "text/html"), "/files": AD.Lu(200, bout, "application/pdf" if bout[:1] == b"%" else "text/html")})
    return [x.provenance.adresse.split("ex.test")[1] for x in asyncio.run(SiteEmetteur().chercher(AD.Appel(N(genre="derniers_comptes_annuels", depuis="", sujet="", adresse=""), f, {}, t, None, rien, "2026-12-24"))).trouves]


LISTE = b'<a href="/annual-reports/">Annual reports</a><a href="/files?ref=vigilance">Plan</a><a href="/files?ref=2025-URD">Access the report</a>'
chk(lambda: annuel(LISTE) == ["/files?ref=2025-URD"], "[U1] une page qui liste les rapports n'est pas le rapport : on suit son lien")
chk(lambda: annuel(LISTE, b"<html>x</html>") == ["/annual-reports/"] and annuel(b"<p>rien</p>") == ["/annual-reports/"], "[U1] sans document au bout, la page reste, telle quelle")


class Panne(T):
    async def lire(self, adresse):
        self.vues.append(adresse)
        return AD.Lu(0) if len(self.vues) <= 2 else await super().lire(adresse)


async def en_panne():
    vraie, RE.asyncio.sleep = RE.asyncio.sleep, lambda s: vraie(0)
    try:
        async def d(i):
            return {}
        return await esef.chercher(AD.Appel(N(genre="derniers_comptes_annuels", depuis=""), Fiche("x", lei=LEI), {}, Panne({"/filings": js({"data": [depot(2025)]}), ".xhtml": AD.Lu(200, b"<html>x</html>", "application/xhtml+xml")}), None, d, "2026-12-24"))
    finally:
        RE.asyncio.sleep = vraie
chk(lambda: len(asyncio.run(en_panne()).trouves) == 1, "[U1] un registre muet un instant est attendu, pas remplacé par une source plus faible")

# ── [U2] ──────────────────────────────────────────────────────────────────────
def etablir(rapports=RAPPORTS, plus=None):
    f = DS.reunir([DS.faits(c, ["us-gaap", "ifrs-full"], publie_le=ANS[a], depot=str(a)) for a, c in rapports.items()])
    for k, v in (plus or {}).items():
        f.setdefault(k, []).extend(v)
    return m4.etablir_comptes(f, emetteur="SU", document="d", rapports=[{"document": str(a), "depot": str(a), "publie_le": ANS[a], "annuel_balise": c} for a, c in rapports.items()])


c = etablir()
v = lambda l, p, c_=c: c_.case(l, p).valeur  # noqa: E731
chk(lambda: [v("chiffre_affaires", f"FY{a}-12-31") for a in ANS] == [28905e6, 34176e6, 35902e6, 38153e6, 40152e6], "[U2] cinq exercices de chiffre d'affaires, tels que déposés")
chk(lambda: v("total_passif", "B2025-12-31") + v("capitaux_propres", "B2025-12-31") == v("total_actif", "B2025-12-31") == 62504e6 and c.case("capitaux_propres", "B2025-12-31").etat == "depose", "[U2] le bilan boucle : dettes et capitaux propres font l'actif")
chk(lambda: v("resultat_net", "FY2025-12-31") == 4163e6, "[U2] le résultat net est la part du groupe, sans les minoritaires (4 351 avec eux)")
chk(lambda: all(abs(x.ecart) <= 20e6 for x in c.bouclages if x.statut != "ok") and len([x for x in c.bouclages if x.statut != "ok"]) == 2, "[U2] deux écarts d'arrondi publiés, aucun autre")
chk(lambda: DS.bornes("2025-01-01T00:00:00/2026-01-01T00:00:00") == ("2025-01-01", "2025-12-31") and DS.bornes("2026-01-01T00:00:00") == (None, "2025-12-31"), "[U2] une fin de période à minuit se lit la veille")
brut25 = DS.faits(RAPPORTS[2025], ["ifrs-full"], publie_le="p", depot="d")
chk(lambda: {p["val"] for p in brut25["Equity"] if p["end"] == "2025-12-31"} == {24455e6}, "[U2] une composante des capitaux propres n'est pas pour leur total")
chk(lambda: c.monnaie == "EUR" and [m.objet for m in c.manques] == ["intermediaires_en_texte"], "[U2] la monnaie des comptes est l'euro ; ne manque que ce qui n'est publié qu'en texte")
chk(lambda: {(d.genre, d.depuis) for d in K4.demandes_au_fil(c)} == {("comptes_intermediaires", "2025-12-31"), ("annonces_importantes", "2025-12-31")}, "[U2] les semestres et les communiqués depuis la clôture sont demandés à la collecte")
chk(lambda: v("participations_publiees", "B2025-12-31") == 2338e6 and v("placements_long_terme", "B2025-12-31") is None and v("capital_employe", "B2025-12-31") == 39885e6,
    "[U2] une participation n'est pas une liquidité ; elle reste hors du capital employé")
rat = json.dumps(K4.ratios(c), ensure_ascii=False)
chk(lambda: "M€" in rat and "M$" not in rat, "[U2] les ratios maison disent la monnaie des comptes")
usd = [{"start": "2025-01-01", "end": "2025-12-31", "val": 45e9, "unit": "USD", "filed": "2026-05-01", "form": "20-F", "fp": "FY", "accn": "z"}] * 60
chk(lambda: v("chiffre_affaires", "FY2025-12-31", etablir(plus={"RevenueFromContractsWithCustomers": usd})) == 40152e6, "[U2] une conversion « pour le lecteur » ne se mêle pas aux comptes")
chk(lambda: Z.depuis_dict(json.loads(json.dumps(Z.vers_dict(c)))) == c, "[U2] rangés puis relus : identiques")

# ── [U3] ──────────────────────────────────────────────────────────────────────
parts = {(x.axe, x.libelle.replace("’", "'"), x.periode[2:6]): x.valeur for x in c.ventilation.cellules}
chk(lambda: parts[("secteurs", "Gestion de l'énergie", "2025")] == 33130e6 and parts[("secteurs", "Automatismes Industriels", "2025")] == 7022e6, "[U3] les secteurs, lus dans la note")
chk(lambda: sum(x for (a, _, p), x in parts.items() if a == "geographie" and p == "2025") == 40152e6 and not any("dont" in n for _, n, _ in parts), "[U3] les zones, sans les « dont »")
chk(lambda: {r.statut for r in c.ventilation.raccords} == {"boucle"} and len(c.ventilation.perimetres) == 2 and all(p.decoupages_successifs == 1 for p in c.ventilation.perimetres),
    "[U3] tout retombe sur le total ; une apostrophe ne fait pas un nouveau secteur")
R = K4.referentiel()["notes_en_tableaux"]


def lu(tableau, note="DisclosureOfOperatingSegmentsExplanatory", total=100e6, annee_avant=80e6):
    q = lambda a, x: {"value": x, "dimensions": {"concept": "ifrs-full:Revenue", "period": f"{a}-01-01T00:00:00/{a + 1}-01-01T00:00:00", "unit": "iso4217:EUR"}}  # noqa: E731
    t = "<table>" + "".join("<tr>" + "".join(f"<td>{z}</td>" for z in r) + "</tr>" for r in tableau) + "</table>"
    d, refus = NT.lire(json.dumps({"documentInfo": {}, "facts": {"a": q(2025, total), "b": q(2024, annee_avant), "n": {"value": t, "dimensions": {"concept": f"ifrs-full:{note}", "period": "x"}}}}).encode(), R, depot="d", publie_le="p")
    return {d.etiquettes[f.membres[0][1]]: f.valeur / 1e6 for f in d.faits if f.membres and f.fin == "2025-12-31"} if d else {}, refus


chk(lambda: lu([["", "A", "B", "Total"], ["Ventes", "60", "40", "100"]])[0] == {"A": 60, "B": 40}, "[U3] un tableau simple")
chk(lambda: lu([["", "2025", "2024"], ["A", "60", "50"], ["B", "40", "30"], ["Total", "100", "80"]])[0] == {"A": 60, "B": 40}, "[U3] les secteurs en lignes, les années en colonnes")
chk(lambda: lu([["", "A", "B", "Total"], ["Ventes", "60", "30", "100"]])[0] == {}, "[U3] une addition fausse : rien n'est retenu")
chk(lambda: lu([["", "A", "B", "C", "D", "Total"], ["Ventes", "60", "40", "70", "30", "100"]])[0] == {}, "[U3] deux additions possibles : rien n'est choisi")
chk(lambda: lu([["", "A", "", "Total"], ["Ventes", "60", "40", "100"]]) [1] != [], "[U3] une colonne sans titre : refusée, et dit")
chk(lambda: lu([["", "A", "B", "Autres", "Total"], ["Ventes", "70", "40", "(10)", "100"]])[0] == {"A": 70, "B": 40, "Autres": -10}, "[U3] une élimination négative compte dans l'addition")
chk(lambda: lu([["", "A", "B", "Total"], ["Part", "60 %", "40 %", "100 %"]])[0] == {}, "[U3] des pourcentages ne sont pas des ventes")

# ── [U4] ──────────────────────────────────────────────────────────────────────
cours = CH.lire((FIX / "cours_bce.csv").read_bytes(), "EUR", "BCE")
juin = cours.valeurs[("USD", "2025-06")]
chk(lambda: .8 < juin < .95 and 1.1 < cours.valeurs[("GBP", "2025-06")] < 1.25 and cours.valeurs[("JPY", "2025-06")] < .01, "[U4] les cours, dans le bon sens")
croise = CH.lire((FIX / "cours_bce.csv").read_bytes(), "GBP", "BCE")
chk(lambda: abs(croise.valeurs[("EUR", "2025-06")] * cours.valeurs[("GBP", "2025-06")] - 1) < 1e-9 and ("USD", "2025-06") in croise.valeurs, "[U4] toute monnaie de la banque centrale peut être celle des comptes")


def fait(phrase, ecrit, monnaie="EUR", c_=cours, debut="2025-06-01", fin="2025-06-30", publie="2026-10-15", **kw):
    r = {"quoi": "marché", "perimetre": "monde", "debut": debut, "fin": fin, "statut": "prevu", "portee": "monde", "lignes": [], "unite": "$/an", "nature": "a_une_date", "echelle": "milliard", "ecrit": ecrit, "monnaie": kw.pop("dite", ""), **kw}
    return CN.etablir(r, emetteur="SU", lignes_connues=(), le="2026-12-24", monnaie=monnaie, cours=c_, preuve=CN.Preuve("d", "https://ex.test", publie, "cabinet", "X", phrase, phrase))


def refus(mot, *a, **kw):
    try:
        fait(*a, **kw)
    except CN.FaitRefuse as exc:
        return mot in str(exc)
    return False


P = "The market was worth $30 billion in 2025, or about €27 billion for some."
f1 = fait(P, "30")
chk(lambda: abs(f1.central - 30e9 * juin) < 1 and "3e+10 $/an" in f1.publie and "converti" in f1.publie and "2025-06" in f1.publie, "[U4] trente milliards de dollars, convertis au cours de leur mois ; le publié et le cours restent écrits")
chk(lambda: fait(P, "27").central == 27e9 and "converti" not in fait(P, "27").publie and "€" in fait(P, "27").publie, "[U4] un montant déjà en euros n'est pas touché")
chk(lambda: refus("monnaie", "Electrical Americas 11.7 billion", "11.7"), "[U4] ni signe ni code : la monnaie est à dire, jamais supposée")
an = sum(cours.valeurs[("USD", f"2025-{m:02d}")] for m in range(1, 13)) / 12
f2 = lambda: fait("Electrical Americas 11.7 billion", "11.7", debut="2025-01-01", fin="2025-12-31", unite="$", nature="sur_une_periode", dite="USD")  # noqa: E731
chk(lambda: abs(f2().central / (11.7e9 * 365.25 / 365 * an) - 1) < 1e-9, "[U4] une monnaie dite sans signe dans la phrase ; un exercice entier : la moyenne de ses douze mois")
chk(lambda: abs(fait("It will reach $40 billion in 2030.", "40", debut="2030-01-01", fin="2030-12-31").central - 40e9 * cours.valeurs[("USD", "2026-10")]) < 1, "[U4] une année à venir : le cours du mois où c'est écrit")
chk(lambda: refus("sans cours", P, "30", c_=None) and refus("sans cours", "It was $5 billion in 2010.", "5", debut="2010-01-01", fin="2010-12-31", publie="2011-01-01"), "[U4] sans cours pour sa période : refusé, jamais deviné")
chk(lambda: refus("sans cours", "The market reached NT$30 billion.", "30") and not refus("sans cours", "The market reached US$30 billion.", "30"), "[U4] un dollar de Taïwan n'est pas un dollar")
chk(lambda: refus("pas en dollars", P, "27", monnaie="USD", c_=None) and fait(P, "30", monnaie="USD", c_=None).central == 30e9 and "converti" not in fait(P, "30", monnaie="USD", c_=None).publie, "[U4] une société en dollars : comme avant")
bce = asyncio.run(BanqueCentrale().chercher(AD.Appel(N(genre="cours_de_change"), None, {}, T({"ecb": AD.Lu(200, (FIX / "cours_bce.csv").read_bytes(), "text/csv")}), None, None, "2026-12-24")))
chk(lambda: len(bce.trouves) == 1 and asyncio.run(BanqueCentrale().chercher(AD.Appel(N(genre="cours_de_change"), None, {}, T({"ecb": AD.Lu(200, b"<html>maintenance", "text/html")}), None, None, "2026-12-24"))).raison == "illisible",
    "[U4] les cours collectés tels quels ; une page d'erreur n'en est pas")

chk(lambda: all(m4.signe(x) == CN.signe(x) for x in ("", "USD", "EUR", "GBP", "JPY", "CHF")), "[U5] un seul signe par monnaie, des comptes au carnet")
from app.modules.filtres import contrat as m5  # noqa: E402
flt = m5.etablir_filtres(c)
chk(lambda: flt.signe == "€" and " M€" in str(flt) and "M$" not in str(flt), "[U5] les filtres de tri disent les montants en euros")

# ── [U5] ──────────────────────────────────────────────────────────────────────


def passage(monnaie):
    p = object.__new__(RV._PassageSociete)
    p.k, p.r, p.noms, p.raison = N(monnaie=monnaie), RV.referentiel()["enquete"], "L1 = A", "Schneider"
    return p


eur, dol = passage("EUR").consigne_du_carnet(), passage("USD").consigne_du_carnet()
chk(lambda: "€/unité/an" in eur and '"unite": "€", "monnaie": "EUR"' in eur and "$" not in eur and "NE CONVERTISSEZ JAMAIS" in eur, "[U5] la consigne de relevé en euros, chaque montant disant sa monnaie")
chk(lambda: "MONNAIE" not in dol and "€" not in dol and dol == passage("").consigne_du_carnet(), "[U5] en dollars : la consigne réglée, sans ajout")
vus = []


async def appel(consigne, message, t=0.0):
    vus.append(consigne + message)
    return {"touches": [{"id": "X", "unite": "€/an"}]}
doc = CA.Grandeur("F1", "marché, « $30 billion » dans la phrase", 1e9, 1e9, 1e9, (("$", 1), ("an", -1)), origine="« $30 billion »")
chk(lambda: "Md €/an" in CA.texte([doc], "€") and "« $30 billion »" in CA.texte([doc], "€") and "Md $/an" in CA.texte([doc]) and "¤" not in CA.texte([doc]), "[U5] nos unités en euros, la phrase du document intacte")
asyncio.run(CA.estimer(appel, CA.Question("ventes", (("$", 1), ("an", -1)), "2026-01-01", "2026-12-31", monnaie="€"), [doc], CN.referentiel()["unites"]))
chk(lambda: vus and not any("¤" in x for x in vus) and any("€/an" in x for x in vus) and not any("$/an" in x for x in vus), "[U5] le calcul parle en euros au modèle")

sys.exit(b.summary())
