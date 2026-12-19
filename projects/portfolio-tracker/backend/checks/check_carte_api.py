"""L'écran de la carte des sources de profit (M6 lot 3c : G7, G10 — `roadmap/V3/M6-carte-sources-profit.md`) et
la FORME servie par `app/api/carte_v2.py` — hors ligne : aucune base, aucun réseau, aucun modèle. Rougi par
`negatif_carte_api.sh`.

Le dossier est celui de `check_carte_dossier.py` (société fictive conduite par le déclencheur jusqu'à votre
relecture de la carte, modèle simulé, dépôts en mémoire) ; la connexion est un faux et `monde_en_base` rend ce
monde. Les routes sont appelées par `TestClient` sur un `FastAPI()` local qui ne monte que ce routeur.

  [A1] une société sans carte se lit : carte absente, aucune pièce, aucune validation ; les bornes de la
       validation (motif, nombre de débats) viennent du référentiel
  [A2] la carte du dossier : chaque pièce citée (éléments, listes, non nommés, débats proposés et validés) a son
       entrée — prouvé aussi sur une carte où chaque sorte a sa propre pièce ; ses lignes
       surlignées sont celles de la citation, avec des lignes autour ; ce que vaut sa source aujourd'hui est dit
       (admise ou non, motif) ; aucune pièce n'est « manquante »
  [A3] la page : une citation dans un PDF dit sa page (et la page de fin quand elle en change) ; un document relu
       depuis sous un autre lecteur : les lignes de la citation restent les siennes, la page n'est pas dite et
       l'écran dit pourquoi ; une citation longue est coupée et l'écran le dit ; une pièce inconnue de M3 ou dont
       la lecture a disparu est nommée, jamais omise ; connaissance sans son dépôt : refusé
  [A4] valider : un corps qui porte `auteur` ou `le` : 422 ; la carte refaite depuis, ou un débat hors de la
       carte : 409 qui le dit, rien de rangé ; sinon la validation est signée de l'utilisateur, datée du jour du
       serveur, en vigueur sur la carte en vigueur, et l'acte « relire la carte » du dossier est enregistré
  [A5] la route n'importe des modules que leurs `contrat` (vérifié par `ast`)
  [A6] le référentiel de l'écran : réglage absent ou hors bornes, refusé et nommé
  [A7] (lot 5b-1) le chat : un corps qui porte un auteur : 422 ; la carte refaite depuis : 409 qui le dit, sans appel
       au modèle ; sinon la réponse vérifiée, sa dépense et le budget, le modèle ayant reçu les pièces de l'écran
       (les lignes du document autour de la citation de la ligne interrogée) ; rien de rangé hors la dépense
"""
from __future__ import annotations

import ast
import asyncio
import copy
from dataclasses import replace
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import _carte_fictive as CF  # noqa: E402 — la société fictive de la carte (détenteur unique)
import check_carte_dossier as CDK  # noqa: E402 — le dossier conduit jusqu'à votre relecture (détenteur unique)
from app.api import carte_v2 as A  # noqa: E402
from app.modules.carte import contrat as C  # noqa: E402
from app.modules.carte import coeur as CC  # noqa: E402
from app.modules.carte import ecran as EC  # noqa: E402
from app.modules.chef_de_dossier import contrat as CD  # noqa: E402
from app.modules.connaissance import contrat as K  # noqa: E402
from app.modules.emetteurs import contrat as E  # noqa: E402
from app.modules.etude import contrat as T  # noqa: E402
from app.modules.recueil import contrat as R  # noqa: E402

b = CDK.KD.Bilan2()
DOSSIER = CDK.DOSSIER


class _FauxContexte:
    async def __aenter__(self):
        return object()

    async def __aexit__(self, *exc):
        return False


def client(monde):
    A.get_db_session = lambda: _FauxContexte()
    A.T.monde_en_base = lambda _conn, **_kw: monde
    app = FastAPI()
    app.include_router(A.router)
    return TestClient(app)


async def dossier_a_relire():
    monde = await CDK.monde_carte(CF.Simule(), avec_lot3b=False)
    e = await CDK.jusqu_a(monde, CD.ARRET_ACTE_HUMAIN)
    return monde, e


def _normal(t):
    return " ".join(str(t).split())


async def _connaissance(kd, emetteur):
    return await K.lire_connaissance(kd, recueil_depot=R.DepotMemoire(), emetteurs_depot=E.DepotMemoire(),
                                     emetteur=emetteur)


def _carte_avec(pieces):
    return C.Carte(emetteur=CF.EMETTEUR, elements=(C.Element(nom="Zeta", marche="", statut=C.VENDU,
                                                             origine=C.ORIGINES[0], pieces=tuple(pieces)),),
                   listes=(), refus=(), signaux=(), statut_lecture=C.LUE, raison="",
                   passages=1, documents=1, version_referentiel="t", modele="t", le=CF.LE, comptes_document="")


def _corps() -> None:
    ref = C.referentiel()["ecran"]
    autour, citees_max = int(ref["lignes_autour"]), int(ref["lignes_citees_max"])

    # ── [A1] sans carte ─────────────────────────────────────────────────────────────────────────────
    monde = CDK.run(CDK.monde_carte(CF.Simule(), avec_lot3b=False))[0]
    cl = client(monde)
    r = cl.get("/v2/emetteurs/SANS-CARTE/carte")
    v = r.json() if r.status_code == 200 else {}
    sec = C.referentiel()
    b.check(v.get("regles_validation") == {"motif_min": int(sec["dossier"]["motif_min"]),
                                           "debats_min": int(sec["dossier"]["debats_min"]),
                                           "debats_max": int(sec["parcours"]["debats_max"]),
                                           "tableau_niveaux": int(sec["dossier"]["tableau_niveaux"]),
                                           "qualifications": list(C.QUALIFICATIONS), "gestes": list(C.GESTES)},
            "[A1] l'écran reçoit les bornes de la validation du référentiel (motif, nombre de débats, niveaux du "
            "tableau, qualifications et gestes des corrections)",
            f"{v.get('regles_validation')}")
    b.check(r.status_code == 200 and v.get("carte") is None and v.get("pieces") == {} and v.get("validations") == []
            and v.get("validation_en_vigueur") is None,
            "[A1] une société sans carte se lit : carte absente, aucune pièce, aucune validation",
            f"{r.status_code} {r.text[:300]}")

    # ── [A2] la carte du dossier ────────────────────────────────────────────────────────────────────
    (monde, e), exc = CDK.run(dossier_a_relire())
    if exc is not None or monde is None:
        b.check(False, f"[A2] le dossier n'a pas atteint votre relecture de la carte — {exc}")
        return
    b.check(e.arret is not None and any(a.cle == "lecture:carte" for a in e.arret.attentes),
            "[A2] le dossier attend votre relecture de la carte", f"{e.arret}")
    cl = client(monde)
    url = f"/v2/emetteurs/{DOSSIER}/carte"
    r = cl.get(url)
    v = r.json() if r.status_code == 200 else {}
    carte_obj = (v.get("carte") or {}).get("carte") or {}
    pieces = v.get("pieces") or {}
    citees = [m["piece"] for m in carte_obj.get("metiers", []) if m.get("piece")]
    citees += [s["piece"] for m in carte_obj.get("metiers", []) for s in m.get("sous_marches", []) if s.get("piece")]
    citees += [p for el in carte_obj.get("elements", []) for p in el.get("pieces", [])]
    citees += [l["piece"] for l in carte_obj.get("listes", []) if l.get("piece")]
    citees += [d["piece"] for d in carte_obj.get("debats", [])]
    ids = {p["origines"]["piece"] for p in citees}
    b.check(r.status_code == 200 and len(ids) >= 3 and ids <= set(pieces),
            "[A2] chaque pièce citée par la carte (métiers, sous-marchés, éléments, listes, débats) a son entrée à l'écran",
            f"{r.status_code} {len(ids)} {sorted(ids - set(pieces))[:3]}")
    cles = (v.get("carte") or {}).get("cles")
    b.check(cles == [list(el.cle()) for el in CDK.run(C.carte_en_vigueur(monde.cartes, DOSSIER))[0].carte.elements]
            and len(cles) == len(carte_obj.get("elements", [])),
            "[A2] la clé de chaque élément est servie, dans l'ordre des éléments (l'écran ne recalcule pas la forme)",
            f"{cles}")
    b.check(bool(carte_obj.get("debats")) and bool(carte_obj.get("listes")),
            "[A2] la carte du dossier a des débats proposés et des listes (le banc couvre ces pièces)")
    mauvais = []
    for p in citees:
        x = pieces.get(p["origines"]["piece"], {})
        surl = [l for l in x.get("contexte", []) if l["citee"]]
        a, f = (int(n) for n in p["origines"]["lignes"].split("-"))
        if x.get("manque") or not surl or [l["n"] for l in surl] != list(range(a, f + 1)) \
                or _normal(p["libelle"])[:40] not in _normal(" ".join(l["texte"] for l in surl)):
            mauvais.append((p["origines"]["piece"][:12], p["origines"]["lignes"], x.get("manque")))
    b.check(citees and not mauvais,
            "[A2] les lignes surlignées sont exactement celles de la citation, et portent son texte", f"{mauvais[:3]}")
    autour_ok = [x for x in pieces.values()
                 if any(not l["citee"] for l in x["contexte"]) and x["contexte"][0]["n"] >= 1]
    b.check(len(autour_ok) == len(pieces), "[A2] chaque citation se montre avec des lignes autour d'elle",
            f"{len(autour_ok)}/{len(pieces)}")
    valeurs = [x.get("valeur") for x in pieces.values()]
    b.check(valeurs and all(isinstance(w, dict) and isinstance(w.get("admise"), bool) and w.get("motif")
                            for w in valeurs),
            "[A2] ce que vaut la source aujourd'hui est dit pour chaque pièce (admise ou non, motif)",
            f"{valeurs[:2]}")

    # chaque sorte de pièce a la sienne : rien ne se cache derrière une phrase citée deux fois
    def pc(i):
        return C.Piece(libelle=f"phrase {i}", origines={"piece": f"p-{i}"})
    sortes = C.Carte(emetteur=CF.EMETTEUR,
                     elements=(C.Element(nom="Zeta", marche="", statut=C.VENDU, origine=C.ORIGINES[0],
                                         pieces=(pc("element"),)),),
                     listes=(C.EntreeDeListe(source=C.LISTE_DU_DOCUMENT, nom="Zeta", piece=pc("liste")),),
                     metiers=(C.Metier(nom="Instruments", statut=C.METIER_VENDU, origine=C.DE_LA_SYNTHESE,
                                       decoupage=C.PAR_SOUS_MARCHES, piece=pc("metier"),
                                       sous_marches=(C.SousMarche(nom="Hospital", piece=pc("sous-marche")),)),),
                     refus=(), signaux=(),
                     statut_lecture=C.LUE, raison="", passages=1, documents=1, version_referentiel="t", modele="t",
                     le=CF.LE, comptes_document="",
                     debats=(C.Debat(question="q", lignes=(("zeta", ""),), piece=pc("debat")),))
    valid = C.Validation(emetteur=CF.EMETTEUR, auteur="u", motif="m", le=CF.LE, carte="x",
                         debats=(C.DebatValide(question="q", lignes=(("zeta", ""),), origine=C.DEBAT_PROPOSE,
                                               piece=pc("valide")),
                                 C.DebatValide(question="q2", lignes=(("zeta", ""),), origine=C.DEBAT_DU_GERANT)))
    vues = [p.origines["piece"] for p in EC.pieces_de(sortes, [valid])]
    b.check(vues == ["p-metier", "p-sous-marche", "p-element", "p-liste", "p-debat", "p-valide"],
            "[A2] chaque sorte de pièce est montrée : métier, sous-marché, élément, liste, débat proposé, débat validé",
            f"{vues}")

    # ── [A4] valider (avant [A3] : sur la carte que l'écran vient de montrer) ──────────────────────
    emp = (v.get("carte") or {}).get("empreinte")
    debat = carte_obj["debats"][0] if carte_obj.get("debats") else {}
    bon = {"carte": emp, "motif": "carte relue contre le rapport annuel",
           "debats": [{"question": debat.get("question"), "lignes": debat.get("lignes"), "propose": 1}]}
    vu = cl.post(f"{url}/validation", json={**bon, "auteur": "quelqu'un"})
    vl = cl.post(f"{url}/validation", json={**bon, "le": "2020-01-01"})
    b.check(vu.status_code == 422 and vl.status_code == 422,
            "[A4] un corps qui porte un auteur ou une date : refusé (422)", f"{vu.status_code} {vl.status_code}")
    refaite = cl.post(f"{url}/validation", json={**bon, "carte": "0" * 64})
    hors = cl.post(f"{url}/validation", json={**bon, "debats": [{"question": "q", "lignes": [["Inconnu", ""]]}]})
    n_avant = len(CDK.run(monde.cartes.validations(DOSSIER))[0])
    b.check(refaite.status_code == 409 and "refaite" in refaite.json().get("detail", "")
            and hors.status_code == 409 and "absente" in hors.json().get("detail", "") and n_avant == 0,
            "[A4] la carte refaite depuis, ou un débat hors de la carte : 409 qui le dit, rien de rangé",
            f"{refaite.status_code} {refaite.text[:160]} {hors.status_code} {hors.text[:160]} {n_avant}")
    # lot 5a : l'aperçu de vos corrections (rien d'écrit) puis une validation qui les porte
    arbre = (v.get("carte") or {}).get("arbre") or []
    r0 = next((r for r in arbre if r["niveau"] == 0), None)
    corr = {"genre": "renommer", "ligne": r0["cle"] if r0 else ["", ""], "noms": ["Nom corrigé"]}
    ap = cl.post(f"{url}/apercu", json={"carte": emp, "gestes": [corr]})
    ap_ref = cl.post(f"{url}/apercu", json={"carte": "0" * 64, "gestes": [corr]})
    a_j = ap.json() if ap.status_code == 200 else {}
    b.check(ap.status_code == 200 and [x["sort"] for x in a_j.get("sorts", [])] == ["applique"]
            and "Nom corrigé" in [x["nom"] for x in a_j.get("arbre", [])] and ap_ref.status_code == 409
            and len(CDK.run(monde.cartes.validations(DOSSIER))[0]) == 0,
            "[A4] l'aperçu de vos corrections : le tableau rejoué par le serveur, 409 sur une carte refaite, rien "
            "de rangé", f"{ap.status_code} {ap.text[:200]} {ap_ref.status_code}")
    # ── [A7] le chat (lot 5b-1) : le modèle simulé remplace le modèle réel de la route ────────────────
    class ChatSimule:
        def __init__(self):
            self.messages = []

        async def completer(self, *, modele, consigne, message, temperature, max_jetons):
            self.messages.append(message)
            return {"reponse": "Parce que la société le publie.", "citations": [], "corrections": []}, \
                CD.Depense(modeles_usd=0.001)
    simule = ChatSimule()
    reel, A._modele_du_chat = A._modele_du_chat, (lambda: simule)
    try:
        sm = next((r for r in arbre if r["niveau"] == 1), None)
        q = {"carte": emp, "question": "Pourquoi cette ligne ?", "ligne": sm["cle"] if sm else None, "gestes": [corr]}
        c422 = cl.post(f"{url}/chat", json={**q, "auteur": "quelqu'un"})
        c409 = cl.post(f"{url}/chat", json={**q, "carte": "0" * 64})
        n_appels = len(simule.messages)
        c200 = cl.post(f"{url}/chat", json=q)
    finally:
        A._modele_du_chat = reel
    cj = c200.json() if c200.status_code == 200 else {}
    b.check(c422.status_code == 422 and c409.status_code == 409 and "refaite" in c409.json().get("detail", "")
            and n_appels == 0, "[A7] le chat : un corps qui porte un auteur (422), une carte refaite (409 qui le dit) — "
            "refusés sans appel au modèle", f"{c422.status_code} {c409.status_code} {n_appels}")
    b.check(c200.status_code == 200 and cj.get("reponse") == "Parce que la société le publie."
            and cj.get("depense_usd") == 0.001 and (cj.get("budget") or {}).get("depense_usd") == 0.001
            and len(simule.messages) == 1 and "Nom corrigé" in simule.messages[0],
            "[A7] le chat répond, sa dépense et le budget sont rendus ; il voit vos corrections en cours",
            f"{c200.status_code} {c200.text[:300]}")
    # les lignes autour de la citation de la ligne interrogée, qui ne sont la phrase d'aucune pièce de la carte
    pid_sm = next((x["piece"]["origines"]["piece"] for m in carte_obj.get("metiers", [])
                   for x in m.get("sous_marches", []) if sm and x["nom"] == sm["nom"] and x.get("piece")), "")
    phrases = str(carte_obj)
    lignes_vues = [x["texte"] for x in ((v.get("pieces") or {}).get(pid_sm) or {}).get("contexte") or []
                   if not x.get("citee") and x["texte"] not in phrases]
    b.check(bool(lignes_vues) and bool(simule.messages) and any(t in simule.messages[0] for t in lignes_vues),
            "[A7] le modèle reçoit les pièces de l'écran : les lignes du document autour de la citation interrogée",
            f"{len(lignes_vues)} lignes autour")
    b.check(len(CDK.run(monde.cartes.validations(DOSSIER))[0]) == 0
            and len(CDK.run(monde.cartes.questions(DOSSIER))[0]) == 1,
            "[A7] rien de rangé hors la dépense de la question")

    bon = {**bon, "gestes": [{**corr, "qualification": "propre_au_dossier"}]}
    ok = cl.post(f"{url}/validation", json=bon)
    w = ok.json() if ok.status_code == 200 else {}
    ve = w.get("validation_en_vigueur") or {}
    b.check(ok.status_code == 200 and ve.get("auteur") == T.UTILISATEUR and ve.get("le") == date.today().isoformat()
            and ve.get("sur_la_carte_en_vigueur") is True and len(w.get("validations", [])) == 1
            and len(ve.get("gestes", [])) == 1 and (w.get("carte") or {}).get("mesure", {}).get("corrections") == 1,
            "[A4] la validation est signée de l'utilisateur, datée du jour du serveur, en vigueur sur la carte vue, "
            "avec vos corrections et leur mesure",
            f"{ok.status_code} {ok.text[:300]}")
    e2 = CDK.run(CDK.etat(monde))[0]
    b.check(e2 is not None and "lecture:carte" in e2.actes_accomplis,
            "[A4] l'acte « relire la carte » du dossier est enregistré avec la validation",
            f"{e2 and e2.actes_accomplis}")

    # ── [A3] la page, la lecture relue, la citation longue, la pièce inconnue ───────────────────────
    async def s_pages():
        kd = K.DepotMemoire()
        lignes = [f"Ligne {i} du document fictif." for i in range(1, 41)]
        lignes[24] = "Our lead program Zeta targets pancreatic cancer in the United States."
        lignes[25] = "Zeta also targets lung cancer in first line."
        lec, _ = CF.lecture_m3("doc-pdf", "presentation_aux_investisseurs", "2026-11-01", lignes)
        lec = {**lec, "pages": [[1, 1], [11, 2], [26, 3]]}
        await kd.ranger_lecture(lec, lignes)
        p_page = await K.citer(kd, emetteur=CF.EMETTEUR, empreinte="doc-pdf", auteur="carte", le=CF.LE,
                               extrait=lignes[24] + "\n" + lignes[25])
        p_long = await K.citer(kd, emetteur=CF.EMETTEUR, empreinte="doc-pdf", auteur="carte", le=CF.LE,
                               extrait="\n".join(lignes[1:1 + citees_max + 5]))
        pieces_c = [C.Piece(libelle=p.extrait, origines={"piece": p.identifiant}) for p in (p_page, p_long)]
        pieces_c.append(C.Piece(libelle="inconnue", origines={"piece": "piece-inconnue"}))
        c = await _connaissance(kd, CF.EMETTEUR)
        vue1 = await EC.pieces_a_l_ecran(EC.pieces_de(_carte_avec(pieces_c)), connaissance=c, connaissance_depot=kd)
        # le document relu sous un autre lecteur : la citation garde ses lignes, la page n'est plus dite
        courante = next(l for l in c.lectures if l.empreinte == "doc-pdf")
        c2 = K.Connaissance(emetteur=c.emetteur, lectures=(replace(courante, lecteur="9.9.9", pages=((1, 1),)),),
                            a_lire=c.a_lire, pieces=c.pieces)
        vue2 = await EC.pieces_a_l_ecran(EC.pieces_de(_carte_avec(pieces_c[:1])), connaissance=c2, connaissance_depot=kd)
        # la lecture a disparu du dépôt
        try:
            vue3 = await EC.pieces_a_l_ecran(EC.pieces_de(_carte_avec(pieces_c[:1])), connaissance=c,
                                             connaissance_depot=K.DepotMemoire())
        except Exception as exc:  # noqa: BLE001 — un plantage est l'échec que [A3] nomme
            vue3 = {p_page.identifiant: {"manque": "", "contexte": [], "plantage": repr(exc)}}
        try:
            await C.vue_ecran(C.DepotMemoire(), CF.EMETTEUR, connaissance=c)
            seule = None
        except ValueError as exc:
            seule = str(exc)
        return p_page, p_long, vue1, vue2, vue3, seule
    r, exc = CDK.run(s_pages())
    if r is None:
        b.check(False, f"[A3] le scénario des pages a planté — {exc}")
    else:
        p_page, p_long, vue1, vue2, vue3, seule = r
        x = vue1.get(p_page.identifiant, {})
        b.check(x.get("pages") == {"debut": 2, "fin": 3} and not x.get("note_page"),
                "[A3] une citation dans un PDF dit sa page, et sa page de fin quand elle en change", f"{x.get('pages')}")
        b.check([l["n"] for l in x.get("contexte", []) if l["citee"]] == [25, 26]
                and [l["n"] for l in x.get("contexte", [])] == list(range(25 - autour, 27 + autour)),
                "[A3] les lignes citées surlignées, avec les lignes autour réglées au référentiel",
                f"{[(l['n'], l['citee']) for l in x.get('contexte', [])]}")
        y = vue1.get(p_long.identifiant, {})
        b.check(y.get("lignes_coupees") is True and sum(l["citee"] for l in y.get("contexte", [])) == citees_max,
                "[A3] une citation plus longue que le plafond est coupée, et l'écran le dit",
                f"{y.get('lignes_coupees')} {sum(l['citee'] for l in y.get('contexte', []))}")
        z = vue1.get("piece-inconnue", {})
        b.check(bool(z.get("manque")) and z.get("valeur") is None,
                "[A3] une pièce inconnue de la base de connaissance est nommée, jamais omise", f"{z}")
        x2 = vue2.get(p_page.identifiant, {})
        b.check(x2.get("pages") is None and "9.9.9" in x2.get("note_page", "")
                and [l["texte"] for l in x2.get("contexte", []) if l["citee"]] == [p_page.extrait.split("\n")[0],
                                                                                  p_page.extrait.split("\n")[1]],
                "[A3] document relu sous un autre lecteur : la citation garde ses lignes, la page n'est pas dite, "
                "l'écran dit pourquoi", f"{x2.get('pages')} {x2.get('note_page')!r}")
        x3 = vue3.get(p_page.identifiant, {})
        b.check(bool(x3.get("manque")) and x3.get("contexte") == [],
                "[A3] la lecture de la citation a disparu : nommé, aucune ligne inventée", f"{x3.get('manque')!r}")
        b.check(seule is not None, "[A3] la connaissance sans son dépôt : refusé", f"{seule}")

    # ── [A5] la route n'importe que des contrats ────────────────────────────────────────────────────
    arbre = ast.parse((BACKEND / "app" / "api" / "carte_v2.py").read_text(encoding="utf-8"))
    hors_contrat = [f"{n.module}.{a.name}" for n in ast.walk(arbre) if isinstance(n, ast.ImportFrom) and n.module
                    and n.module.startswith("app.modules") for a in n.names
                    if not f"{n.module}.{a.name}".endswith(".contrat")]
    hors_contrat += [a.name for n in ast.walk(arbre) if isinstance(n, ast.Import) for a in n.names
                     if a.name.startswith("app.modules.") and not a.name.endswith(".contrat")]
    b.check(not hors_contrat, "[A5] la route n'importe des modules que leurs `contrat`", f"{hors_contrat}")

    # ── [A6] le référentiel de l'écran ──────────────────────────────────────────────────────────────
    refus = {}
    for quoi, modif in {"section absente": lambda r: r.pop("ecran"),
                        "lignes_autour négatif": lambda r: r["ecran"].update(lignes_autour=-1),
                        "plafond nul": lambda r: r["ecran"].update(lignes_citees_max=0)}.items():
        rr = copy.deepcopy(C.referentiel())
        modif(rr)
        try:
            CC.valider(rr)
            refus[quoi] = None
        except C.ReferentielInvalide as exc:
            refus[quoi] = str(exc)
    b.check(all(refus.values()) and all("ecran" in m for m in refus.values()),
            "[A6] le réglage de l'écran absent ou hors bornes : refusé et nommé", f"{refus}")


def main() -> int:
    try:
        _corps()
    except Exception as exc:  # noqa: BLE001 — un plantage est un échec NOMMÉ, le bilan est atteint
        b.check(False, f"contrôle interrompu — {type(exc).__name__}: {exc}")
    return b.summary()


if __name__ == "__main__":
    sys.exit(main())
