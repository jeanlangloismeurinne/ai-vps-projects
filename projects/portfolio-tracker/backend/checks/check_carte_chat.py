"""Le chat de la relecture de la carte (M6, lot 5b-1 ; spécification : `roadmap/V3/M6-carte-sources-profit.md`
« Spécification du lot 5b », arbitrages du 2026-12-19). Société fictive de la carte, modèle simulé : aucun réseau,
aucune dépense.

  [H1] « pourquoi ? » sur une ligne : le modèle voit le tableau, la ligne interrogée et ses pièces (marquées) ; une
       citation dont l'extrait est dans la pièce est retrouvée ; un appel ; la dépense est rangée, sans aucun texte
  [H2] une citation dont l'extrait n'est pas dans la pièce, ou une pièce inconnue, ou une réponse vide : renvoyée
       UNE fois, avec le refus nommé ; encore fautive, rendue marquée « non retrouvée » (jamais un troisième appel)
  [H3] une correction proposée qui s'applique est montrée (décrite, avec avant / après, sous la forme des gestes de
       l'écran) ; une correction impossible (ligne inconnue, geste inconnu, déjà faite) est écartée avec son motif,
       sans renvoi
  [H4] le chat voit vos corrections en cours : le tableau rejoué, les corrections listées ; ses propositions sont
       rejouées APRÈS elles
  [H5] refusée AVANT tout appel : carte refaite, question vide ou trop longue, ligne absente du tableau, modèle non
       branché, correction en cours en conflit, plafond atteint ; le plafond repart à la validation suivante
  [H6] un modèle en échec : la réponse le dit, sa dépense est rangée
  [H7] le référentiel : la consigne nomme chaque geste (sinon refusé) ; la section « chat » ne change pas la clé de
       relevé (régler le chat ne refait aucune carte) ; l'écran reçoit la dépense du chat et son plafond ; (lot 5b-2)
       une consigne qui ne nomme pas le champ « manque », ou sans plafond de recherches, est refusée
  [H8] (lot 5b-2) « il manque X » : un nom que la carte ne range nulle part et qu'aucune pièce montrée ne nomme est
       proposé en recherche ciblée ; un nom déjà rangé, nommé par une pièce, ou qui n'est pas un sujet (trop long)
       est écarté avec son motif, sans renvoi
  [H9] (lot 5b-2) votre recherche : rangée (sujet, genre ciblé, carte vue, validations vues — jamais la
       conversation) ; refusée AVANT d'être rangée si la carte a été refaite, si ce n'est pas un sujet, si la carte
       le range déjà, si les documents du dossier le nomment (cause de méthode), si la collecte l'a déjà cherché, s'il
       est déjà demandé, au-delà du plafond (qui repart à la validation) ; l'écran dit son état : pas encore lancée,
       puis, une carte relevée après elle, où elle range le sujet

Lancer : `python3 checks/check_carte_chat.py` (depuis `backend/`).
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _harness import Bilan  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

import _carte_fictive as CF  # noqa: E402 — la société fictive de la carte (détenteur unique)
from app.modules.carte import coeur  # noqa: E402
from app.modules.carte import contrat as C  # noqa: E402
from app.modules.carte import dossier as CDOS  # noqa: E402
from app.modules.carte import rangement as RG  # noqa: E402
from app.modules.chef_de_dossier.contrat import Depense  # noqa: E402

b = Bilan()


def run(coro):
    """Le résultat de la coroutine ; une exception fait rougir l'assert qui suit (le bilan est atteint)."""
    r, exc = CF.run(coro)
    if exc is not None:
        b.check(False, f"exception inattendue : {exc!r}")
    return r
EM = CF.EMETTEUR
HOSP = ["instruments", "hospital laboratories"]
RECH = ["instruments", "research institutes"]
EXTRAIT = "reported for two end markets: Hospital Laboratories"


def pieces_du_message(message: str) -> dict[str, str]:
    """P… → le texte montré de la pièce."""
    bloc = message.split("Pièces du dossier :\n", 1)[-1].split("\n\nQuestion du gérant", 1)[0]
    bloc = bloc.split("\n\nLigne interrogée", 1)[0]
    morceaux = re.split(r"^\[(P\d+)\] \([^\n]*\n", bloc, flags=re.M)
    return {morceaux[i]: morceaux[i + 1].strip() for i in range(1, len(morceaux) - 1, 2)}


def pid(message: str, aiguille: str) -> str:
    return next((k for k, t in pieces_du_message(message).items() if aiguille.lower() in t.lower()), "P?")


def lid(message: str, nom: str) -> str:
    m = re.search(r"^\[(L\d+)\]\s*" + re.escape(nom) + r"\b", message, flags=re.M)
    return m.group(1) if m else "L?"


class Chat:
    """Le modèle simulé : chaque réponse est une fonction du message (ou un objet), consommées dans l'ordre."""

    def __init__(self, *reponses, cout=0.002, echec=None):
        self.reponses, self.cout, self.echec = list(reponses), cout, echec
        self.appels: list[dict] = []

    async def completer(self, *, modele, consigne, message, temperature, max_jetons):
        self.appels.append({"modele": modele, "consigne": consigne, "message": message})
        if self.echec is not None:
            raise self.echec
        r = self.reponses.pop(0) if self.reponses else {"reponse": "rien", "citations": [], "corrections": []}
        return (r(message) if callable(r) else r), Depense(modeles_usd=self.cout)


def juste(message):
    return {"reponse": "La société publie deux marchés pour Instruments.",
            "citations": [{"piece": pid(message, EXTRAIT), "extrait": EXTRAIT}], "corrections": []}


def faux(message):
    return {"reponse": "La société publie trois marchés.",
            "citations": [{"piece": pid(message, EXTRAIT), "extrait": "reported for three end markets in Asia"}],
            "corrections": []}


async def monde():
    carte = await CF._relever(CF.Simule())
    if carte is None or carte.statut_lecture != C.LUE:
        raise RuntimeError("la société fictive ne se relève pas")
    depot = C.DepotMemoire()
    rangee = await RG.ranger(depot, carte, None, cle="a" * 64)
    return depot, rangee


def ask(modele=None, **k):
    """`demander` joué ; une exception rend (None, motif, dépôt vide) : l'assert qui suit rougit par son nom."""
    return run(demander(modele, **k)) or (None, "exception", C.DepotMemoire())


async def demander(modele, *, question="Pourquoi cette ligne ?", ligne=HOSP, gestes=(), carte=None, avant=None):
    depot, rangee = await monde()
    if avant is not None:
        await avant(depot)
    try:
        r = await C.demander_au_chat(depot, EM, carte=carte or rangee.empreinte, gestes=list(gestes), ligne=ligne,
                                     question=question, pieces={}, modele=modele, le=CF.LE)
    except C.QuestionRefusee as exc:
        return None, str(exc), depot
    return r, "", depot


# ── [H1] « pourquoi ? » ─────────────────────────────────────────────────────────────────────────────
m = Chat(juste)
r, refus, depot = ask(m)
msg = m.appels[0]["message"] if m.appels else ""
b.check(r is not None and r["statut"] == C.LUE and not refus, f"[H1] la question aboutit ({refus})")
b.check(len(m.appels) == 1, "[H1] un seul appel quand la réponse est juste")
b.check("Ligne interrogée : [" in msg and "Hospital Laboratories" in msg.split("Ligne interrogée", 1)[-1],
        "[H1] le modèle sait quelle ligne est interrogée")
b.check(re.search(r"^\[P\d+\] \([^\n]*pièce de la ligne interrogée\n[^\n]*" + re.escape("end markets"), msg, re.M)
        is not None, "[H1] la pièce de la ligne interrogée est montrée et marquée")
b.check("[L" in msg and "Research Institutes" in msg and "Therapeutics (métier)" in msg,
        "[H1] le modèle voit le tableau des lignes")
cits = (r or {}).get("citations") or []
b.require(cits, 1, "[H1] une citation rendue")
b.check(bool(cits) and cits[0]["retrouvee"] is True and cits[0]["citee"]["libelle"] == CF.COMMUNIQUE[3],
        "[H1] l'extrait cité est retrouvé dans sa pièce, et la pièce rendue est la sienne")
b.check(r is not None and r["renvoyee"] is False and r["depense_usd"] == 0.002, "[H1] pas de renvoi ; dépense dite")
qs = run(depot.questions(EM))
b.require(qs, 1, "[H1] la dépense de la question est rangée")
b.check(bool(qs) and qs[0]["depense"]["modeles_usd"] == 0.002 and qs[0]["validations"] == 0
        and qs[0]["citations_non_retrouvees"] == 0,
        "[H1] la ligne rangée porte la dépense, les validations vues, la mesure de la réponse")
b.check(bool(qs) and not ({"question", "reponse", "texte"} & set(qs[0]))
        and "Pourquoi" not in str(qs[0]) and "deux marchés" not in str(qs[0]),
        "[H1] la conversation n'est pas gardée : aucun texte rangé")
b.check(m.appels and m.appels[0]["modele"] == coeur.referentiel()["chat"]["modele"]
        and "{extrait_mots_min}" not in m.appels[0]["consigne"]
        and f"au moins {coeur.referentiel()['chat']['extrait_mots_min']} mots" in m.appels[0]["consigne"],
        "[H1] le modèle et la consigne du référentiel (seuil de l'extrait écrit)")

# ── [H2] renvoi une fois ───────────────────────────────────────────────────────────────────────────
m = Chat(faux, juste)
r, _, _ = ask(m)
b.check(len(m.appels) == 2 and r is not None and r["renvoyee"] is True, "[H2] une citation fausse : renvoyée une fois")
b.check(len(m.appels) == 2 and "a été refusée par le contrôle" in m.appels[1]["message"]
        and "ne se trouve pas mot pour mot" in m.appels[1]["message"], "[H2] le renvoi nomme le refus")
b.check(r is not None and r["citations"] and r["citations"][0]["retrouvee"] is True and r["depense_usd"] == 0.004,
        "[H2] la seconde réponse est rendue ; les deux appels sont comptés")
m = Chat(faux, faux, juste)
r, _, depot = ask(m)
b.check(len(m.appels) == 2, "[H2] encore fautive : jamais un troisième appel")
b.check(r is not None and r["citations"] and r["citations"][0]["retrouvee"] is False and r["refus"],
        "[H2] rendue avec la citation marquée non retrouvée et les refus")
qs = run(depot.questions(EM)) or []
b.check(len(qs) == 1 and qs[0]["citations_non_retrouvees"] == 1 and qs[0]["renvoyee"],
        "[H2] la mesure rangée compte la citation non retrouvée et le renvoi")
m = Chat({"reponse": "x", "citations": [{"piece": "P999", "extrait": EXTRAIT}]}, juste)
r, _, _ = ask(m)
b.check(len(m.appels) == 2 and "pièce inconnue" in m.appels[1]["message"], "[H2] une pièce inconnue : renvoyée")
m = Chat({"reponse": "", "citations": []}, juste)
r, _, _ = ask(m)
b.check(len(m.appels) == 2 and "« reponse » vide" in m.appels[1]["message"], "[H2] une réponse vide : renvoyée")
m = Chat(lambda msg: {"reponse": "x", "citations": [{"piece": pid(msg, EXTRAIT), "extrait": "two end"}]}, juste)
r, _, _ = ask(m)
b.check(len(m.appels) == 2 and "moins de" in m.appels[1]["message"], "[H2] un extrait trop court : renvoyé")


# ── [H3] corrections proposées ─────────────────────────────────────────────────────────────────────
def propose(*corr):
    def f(msg):
        return {"reponse": "Je propose.", "citations": [{"piece": pid(msg, EXTRAIT), "extrait": EXTRAIT}],
                "corrections": [c(msg) if callable(c) else c for c in corr]}
    return f


fondre = lambda msg: {"geste": "fondre", "ligne": lid(msg, "Research Institutes"),  # noqa: E731
                      "vers": lid(msg, "Hospital Laboratories"), "noms": [], "motif": "trop petit"}
m = Chat(propose(fondre, {"geste": "fondre", "ligne": "L99", "vers": "L1"},
                 lambda msg: {"geste": "teleporter", "ligne": lid(msg, "Research Institutes")}))
r, _, _ = ask(m)
props = (r or {}).get("propositions") or []
b.require(props, 1, "[H3] la correction qui s'applique est montrée, et elle seule")
b.check(bool(props) and props[0]["geste"] == {"genre": "fondre", "ligne": RECH, "vers": HOSP, "noms": []}
        and props[0]["description"] == "fondre « Research Institutes » dans « Hospital Laboratories »"
        and props[0]["motif"] == "trop petit",
        "[H3] montrée sous la forme des gestes de l'écran, décrite, avec son motif")
b.check(bool(props) and any(x["nom"] == "Research Institutes" for x in props[0]["avant"])
        and not any(x["nom"] == "Research Institutes" for x in props[0]["apres"]),
        "[H3] l'avant et l'après sont rendus par le code")
ec = (r or {}).get("ecartees") or []
b.require(ec, 2, "[H3] les deux corrections impossibles sont écartées")
b.check(len(ec) == 2 and "ligne inconnue" in ec[0]["motif"] and "geste inconnu" in ec[1]["motif"],
        "[H3] chacune avec son motif")
b.check(len(m.appels) == 1, "[H3] une correction écartée ne fait pas renvoyer la réponse")

# ── [H4] vos corrections en cours ──────────────────────────────────────────────────────────────────
en_cours = [{"genre": "fondre", "ligne": RECH, "vers": HOSP, "noms": []},
            {"genre": "renommer", "ligne": ["therapeutics", ""], "vers": None, "noms": ["Pharma"]}]
renommer = lambda msg: {"geste": "renommer", "ligne": lid(msg, "Pharma"), "noms": ["Pharma"]}  # noqa: E731
m = Chat(propose(fondre, renommer))
r, refus, _ = ask(m, gestes=en_cours)
msg = m.appels[0]["message"] if m.appels else ""
tableau = msg.split("Corrections déjà faites", 1)[0]
b.check(not refus and "Pharma (métier)" in tableau and "Hospital Laboratories (avec Research Institutes)" in tableau
        and re.search(r"^\[L\d+\]\s*Research Institutes", tableau, re.M) is None,
        f"[H4] le tableau montré est celui de vos corrections en cours ({refus})")
b.check("- fondre « Research Institutes » dans « Hospital Laboratories »" in msg
        and "- renommer « Therapeutics » en « Pharma »" in msg, "[H4] vos corrections en cours sont listées")
b.check(r is not None and not r["propositions"] and len(r["ecartees"]) == 2
        and "fait déjà" in r["ecartees"][1]["motif"],
        "[H4] une proposition déjà faite (ligne disparue, ou sans effet après vos corrections) est écartée : "
        "rejouée après vos corrections")

# ── [H5] refusée avant l'appel ─────────────────────────────────────────────────────────────────────
cas = {
    "carte refaite": dict(carte="b" * 64),
    "question vide": dict(question="   "),
    "question trop longue": dict(question="x" * (int(coeur.referentiel()["chat"]["question_max"]) + 1)),
    "ligne absente": dict(ligne=["instruments", "nulle part"]),
    "ligne mal formée": dict(ligne=["instruments"]),
    "correction en conflit": dict(gestes=[{"genre": "retirer", "ligne": ["instruments", "nulle part"],
                                           "vers": None, "noms": []}]),
}
for nom, k in cas.items():
    m = Chat(juste)
    r, refus, depot = ask(m, **k)
    b.check(r is None and refus and not m.appels and not run(depot.questions(EM)),
            f"[H5] {nom} : refusée avant l'appel, rien rangé ({refus})")
r, refus, _ = ask(None)
b.check(r is None and "pas branché" in refus, "[H5] sans modèle : refusée, et dit pourquoi")
plafond = float(coeur.referentiel()["chat"]["plafond_usd"])


async def deja_depense(depot):
    await depot.ajouter_question({"emetteur": EM, "carte": "c" * 64, "validations": 0, "le": CF.LE,
                                  "statut": C.LUE, "depense": {"modeles_usd": plafond, "web_usd": 0.0}})


m = Chat(juste)
r, refus, _ = ask(m, avant=deja_depense)
b.check(r is None and "plafond" in refus and not m.appels, "[H5] plafond atteint : refusée avant l'appel")


async def deja_puis_valide(depot):
    await deja_depense(depot)
    await depot.ajouter_validation({"emetteur": EM, "auteur": "vous", "motif": "validation d'essai", "le": CF.LE})


m = Chat(juste)
r, refus, depot = ask(m, avant=deja_puis_valide)
b.check(r is not None and len(m.appels) == 1 and r["budget"]["depense_usd"] == 0.002 and r["budget"]["validations"] == 1,
        f"[H5] après une validation, le plafond repart ({refus})")

# ── [H6] modèle en échec ───────────────────────────────────────────────────────────────────────────
m = Chat(echec=CF.EchecAvecDepense("délai dépassé"))
r, refus, depot = ask(m)
qs = run(depot.questions(EM))
b.check(r is not None and r["statut"] == C.EN_ECHEC and "délai dépassé" in r["raison"],
        "[H6] un modèle en échec : la réponse le dit")
b.check(len(qs) == 1 and qs[0]["depense"]["modeles_usd"] == 0.002 and qs[0]["statut"] == C.EN_ECHEC,
        "[H6] sa dépense est rangée")

# ── [H7] référentiel et écran ──────────────────────────────────────────────────────────────────────
r_sans = copy.deepcopy(coeur.referentiel())
r_sans["chat"]["consigne"] = r_sans["chat"]["consigne"].replace('"rattacher"', "rattacher")
try:
    coeur.valider(r_sans)
    b.check(False, "[H7] une consigne du chat qui ne nomme pas un geste est refusée")
except C.ReferentielInvalide as exc:
    b.check("rattacher" in str(exc), "[H7] une consigne du chat qui ne nomme pas un geste est refusée")
r_sans = copy.deepcopy(coeur.referentiel())
del r_sans["chat"]["plafond_usd"]
try:
    coeur.valider(r_sans)
    b.check(False, "[H7] un chat sans plafond est refusé")
except Exception as exc:  # noqa: BLE001 — refusé, et par le contrôle du référentiel (nommé), pas par un KeyError
    b.check(isinstance(exc, C.ReferentielInvalide), "[H7] un chat sans plafond est refusé")


async def cles():
    kd = await CF.depot_fictif()
    r2 = copy.deepcopy(coeur.referentiel())
    r2["chat"]["plafond_usd"] = 9.0
    r2["chat"]["consigne"] += " Soyez bref."
    return (await CDOS.cle_de_releve(kd, EM, CF.comptes()),
            await CDOS.cle_de_releve(kd, EM, CF.comptes(), r2))


a, c2 = run(cles())
b.check(a == c2, "[H7] régler le chat ne change pas la clé de relevé (aucune carte refaite)")


async def vue():
    depot, _ = await monde()
    await deja_depense(depot)
    return await C.vue_ecran(depot, EM)


v = run(vue())
b.check(v["chat"] == {"depense_usd": plafond, "plafond_usd": plafond, "validations": 0},
        "[H7] l'écran reçoit la dépense du chat depuis la dernière validation et son plafond")
def ck(condition, label, detail=""):
    """`b.check` avec le détail du constat ajouté au libellé quand il échoue (lot 5b-2)."""
    return b.check(bool(condition), label if condition or not detail else f"{label} — constaté : {detail}")


r_sans = copy.deepcopy(coeur.referentiel())
r_sans["chat"]["consigne"] = r_sans["chat"]["consigne"].replace('"manque"', "manque")
try:
    coeur.valider(r_sans)
    ck(False, "[H7] une consigne du chat qui ne nomme pas le champ « manque » est refusée")
except C.ReferentielInvalide as exc:
    ck("manque" in str(exc), "[H7] une consigne du chat qui ne nomme pas le champ « manque » est refusée")
r_sans = copy.deepcopy(coeur.referentiel())
del r_sans["chat"]["recherches_max"]
try:
    coeur.valider(r_sans)
    ck(False, "[H7] un chat sans plafond de recherches est refusé")
except Exception as exc:  # noqa: BLE001
    ck(isinstance(exc, C.ReferentielInvalide), "[H7] un chat sans plafond de recherches est refusé")
ck('"manque"' in coeur.referentiel()["chat"]["consigne"] and int(coeur.referentiel()["chat"]["recherches_max"]) >= 1,
        "[H7] la consigne demande le champ « manque » et le référentiel permet des recherches")

# ── [H8] « il manque X » dans la réponse ───────────────────────────────────────────────────────────
ABSENT = "Delta Kit"          # nommé ni par la carte, ni par une pièce, ni par les documents du dossier
DANS_LES_DOCUMENTS = "North America"   # absent de la carte, mais dans les documents du dossier
RANGE = "Omega Diagnostics"   # dans l'inventaire de la carte


def manque(nom):
    return lambda message: {**juste(message), "manque": nom}


m = Chat(manque(ABSENT))
r, refus, _ = ask(m)
ck(r is not None and r["recherche"] == {"sujet": ABSENT} and not r["recherche_ecartee"] and len(m.appels) == 1,
        f"[H8] un nom que rien ne range ni ne nomme : la recherche ciblée est proposée ({refus})")
m = Chat(manque("  Delta   Kit "))
r, _, _ = ask(m)
ck(r is not None and r["recherche"] == {"sujet": ABSENT}, "[H8] le sujet proposé est ramené à ses mots")
for nom, attendu, quoi in ((RANGE, "range déjà", "déjà rangé par la carte"),
                           ("chronic urticaria", "nomme déjà", "nommé par une pièce montrée"),
                           ("un nom beaucoup trop long pour être un sujet de recherche de la collecte", "pas un sujet",
                            "trop long pour la collecte")):
    m = Chat(manque(nom))
    r, _, _ = ask(m)
    ck(r is not None and r["recherche"] is None and attendu in r["recherche_ecartee"] and len(m.appels) == 1,
            f"[H8] {quoi} : écarté, motif nommé, sans renvoi", f"{r and r['recherche_ecartee']}")
m = Chat(juste)
r, _, _ = ask(m)
ck(r is not None and r["recherche"] is None and r["recherche_ecartee"] == "",
        "[H8] sans « manque » : rien de proposé, rien d'écarté")


# ── [H9] votre recherche ───────────────────────────────────────────────────────────────────────────
from app.modules.recueil import contrat as R  # noqa: E402


async def chercher(sujet=ABSENT, *, carte=None, avant=None, deja_collecte=False, n=1):
    depot, rangee = await monde()
    kd = await CF.depot_fictif()
    if avant is not None:
        await avant(depot)
    travaux = {}
    if deja_collecte:
        d = R.Demande(genre=CDOS.genre_cible(), emetteur=EM, depuis="", sujet=sujet)
        travaux[d.cle] = {"cle": d.cle, "statut": R.REPONDUE}
    vue = R.VueTravaux(travaux)
    rendu, refus = None, ""
    for _ in range(n):
        try:
            rendu = await C.demander_une_recherche(depot, EM, carte=carte or rangee.empreinte, sujet=sujet,
                                                   connaissance=kd, vue_recueil=vue, le=CF.LE)
        except C.RechercheRefusee as exc:
            refus = str(exc)
    return rendu, refus, depot, rangee


r = run(chercher())
rendu, refus, depot, rangee = r if r else (None, "exception", C.DepotMemoire(), None)
rs = run(depot.recherches(EM)) or []
ck(rendu is not None and not refus and len(rs) == 1, f"[H9] votre recherche est rangée ({refus})")
ck(len(rs) == 1 and rs[0]["sujet"] == ABSENT and rs[0]["genre"] == CDOS.genre_cible() and rs[0]["genre"]
        and rangee is not None and rs[0]["carte"] == rangee.empreinte and rs[0]["rang_carte"] == rangee.rang
        and rs[0]["validations"] == 0
        and rs[0]["par"] == "utilisateur", "[H9] rangée avec son sujet, le genre ciblé, la carte vue, les validations vues")
ck(len(rs) == 1 and not ({"question", "reponse", "texte"} & set(rs[0])),
        "[H9] la conversation n'est pas gardée avec la recherche")
ck(rendu is not None and rendu["recherches"] and rendu["recherches"][0]["collecte"] == "pas_encore_lancee"
        and rendu["recherches"][0]["carte_relevee"] is None,
        "[H9] l'écran la dit pas encore lancée, aucune carte relevée depuis", f"{rendu}")

cas_r = {
    "carte refaite": dict(carte="b" * 64),
    "pas un sujet": dict(sujet="un nom beaucoup trop long pour être un sujet de recherche de la collecte"),
    "déjà rangée par la carte": dict(sujet=RANGE),
    "nommée par les documents du dossier (cause de méthode)": dict(sujet=DANS_LES_DOCUMENTS),
    "déjà cherchée par la collecte": dict(deja_collecte=True),
}
attendus = {"carte refaite": "refaite", "pas un sujet": "pas un sujet", "déjà rangée par la carte": "range déjà",
            "nommée par les documents du dossier (cause de méthode)": "cause de méthode",
            "déjà cherchée par la collecte": "déjà été cherché"}
for nom, k in cas_r.items():
    r = run(chercher(**k))
    rendu, refus, depot, _ = r if r else (None, "", C.DepotMemoire(), None)
    ck(rendu is None and attendus[nom] in refus and not run(depot.recherches(EM)),
            f"[H9] {nom} : refusée avant d'être rangée, motif nommé", refus)
r = run(chercher(n=2))
rendu, refus, depot, _ = r if r else (None, "", C.DepotMemoire(), None)
ck("déjà demandé" in refus and len(run(depot.recherches(EM)) or []) == 1,
        "[H9] la même recherche demandée deux fois : refusée la seconde", refus)
pl = int(coeur.referentiel()["chat"]["recherches_max"])


async def pleines(depot):
    for i in range(pl):
        await depot.ajouter_recherche({"emetteur": EM, "carte": "c" * 64, "rang_carte": 1, "sujet": f"Produit {i}", "genre": "g",
                                       "le": CF.LE, "par": "utilisateur", "validations": 0})


r = run(chercher(avant=pleines))
rendu, refus, depot, _ = r if r else (None, "", C.DepotMemoire(), None)
ck(rendu is None and "validez la carte" in refus and len(run(depot.recherches(EM)) or []) == pl,
        "[H9] plafond de recherches atteint : refusée", refus)


async def pleines_puis_valide(depot):
    await pleines(depot)
    await depot.ajouter_validation({"emetteur": EM, "auteur": "vous", "motif": "validation d'essai", "le": CF.LE})


r = run(chercher(avant=pleines_puis_valide))
rendu, refus, depot, _ = r if r else (None, "", C.DepotMemoire(), None)
rs = run(depot.recherches(EM)) or []
ck(rendu is not None and len(rs) == pl + 1 and rs[-1]["validations"] == 1,
        "[H9] après une validation, le plafond de recherches repart", refus)


async def apres_releve():
    depot, rangee = await monde()
    kd = await CF.depot_fictif()
    await C.demander_une_recherche(depot, EM, carte=rangee.empreinte, sujet=ABSENT, connaissance=kd,
                                   vue_recueil=R.VueTravaux({}), le=CF.LE)
    # une carte relevée après la recherche — ici À L'IDENTIQUE (même empreinte : la reconnaître par son rang) :
    # l'écran dit où elle range le sujet (ici, nulle part)
    autre = await CF._relever(CF.Simule())
    await RG.ranger(depot, autre, None, cle="d" * 64)
    d = R.Demande(genre=CDOS.genre_cible(), emetteur=EM, depuis="", sujet=ABSENT)
    v = await C.vue_ecran(depot, EM, vue_recueil=R.VueTravaux({d.cle: {"cle": d.cle, "statut": R.REPONDUE}}))
    return v["recherches"], RG.ou_est(autre, "Zeta Analyzer Pro")


r = run(apres_releve())
rech, ou = r if r else ([], {})
ck(len(rech) == 1 and rech[0]["collecte"] == R.REPONDUE and rech[0]["carte_relevee"] is not None
        and rech[0]["carte_relevee"]["ou"] == "nulle_part", "[H9] une carte relevée après la recherche : l'écran dit "
        "l'état de sa collecte et où la carte range le sujet", f"{rech}")
# « Hospital Laboratories » est une ligne (sous-marché) ; la règle de couverture seule la rend à son métier Instruments
# (constaté sur NVDA le 2026-12-19 : « Data Center » rendu comme l'élément « UFM » dont le marché le contient)
_hl = RG.ou_est(rangee.carte, "Hospital Laboratories") if rangee is not None else {}
ck(_hl.get("ou") == "ligne" and _hl.get("nom") == "Hospital Laboratories",
   "[H9] un nom qui est celui d'une ligne : rangé comme cette ligne (pas comme le métier ou le produit qui le couvre)",
   f"{_hl}")
ck(ou.get("ou") in ("ligne", "inventaire") and ou.get("nom"),
        "[H9] où la carte range un nom : une ligne ou un élément de l'inventaire, nommé", f"{ou}")

sys.exit(b.summary())
