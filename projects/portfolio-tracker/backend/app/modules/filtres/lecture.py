"""La lecture des textes pour les filtres (M5, lot 2 ; question 1 → a, 2026-12-06).

*Ce que ferait un vrai fonds* : l'analyste ouvre le rapport, trouve le paragraphe « liquidité », la note sur
la dette, le passage sur le contrôle des votes, et cite la phrase. Ici :

1. la recherche par les mots de M3 (gratuite) sort les lignes qui contiennent une EXPRESSION du référentiel,
   ses mots dans l'ordre à peu de mots d'écart (lot 4 : d'un seul tenant, la prévision de RVMD n'était pas
   vue) ; une phrase répétée d'un dépôt à l'autre n'est gardée que dans le plus récent (#111) ;
   chaque passage est montré avec ses lignes voisines ;
2. un modèle classe chaque phrase pertinente dans une nature FERMÉE et la recopie mot pour mot ;
3. le code vérifie la nature, que la phrase est dans le passage montré, la fait citer par M3 (vérification
   mot pour mot, pièce rangée), relève lui-même le montant dans la phrase citée ; le niveau est celui que le
   référentiel attache à la nature — le modèle ne décide d'aucun niveau ni d'aucun chiffre.

Une réponse hors contrat ne fait pas tomber la lecture : le constat fautif est refusé et nommé (#128).
"""
from __future__ import annotations

import copy
import re
from typing import Any, Mapping

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.connaissance import contrat as K

from . import contrat as F

_LUE_M3 = "lue"


def _ref(ref: Mapping[str, Any] | None) -> dict[str, Any]:
    from . import coeur
    r = copy.deepcopy(dict(ref)) if ref is not None else coeur.referentiel()
    coeur.valider(r)
    return r


# ── 1. Les passages candidats (gratuit) ──────────────────────────────────────────────────────────────

async def _lectures_lues(depot: Any, emetteur: str) -> dict[tuple[str, str], Mapping[str, Any]]:
    return {(l["empreinte"], l["lecteur"]): l for l in await depot.lectures(emetteur) if l.get("statut") == _LUE_M3}


async def _lignes_du_passage(depot: Any, lues: Mapping[tuple[str, str], Mapping[str, Any]], p: K.Passage):
    """La lecture (lecteur) dont la ligne `p.ligne` est le texte trouvé, et toutes ses lignes."""
    for (empreinte, lecteur) in sorted(lues, reverse=True):
        if empreinte != p.empreinte:
            continue
        lignes = await K.lire_lignes(depot, empreinte, lecteur)
        if len(lignes) >= p.ligne and lignes[p.ligne - 1] == p.texte:
            return lecteur, lignes
    return None, ()


def _mots(texte: str) -> list[str]:
    return re.findall(r"\w+", K.normaliser(texte))


def _vaut(attendu: str, mot: str) -> bool:
    """Un mot de l'expression vaut pour ses flexions (« expense » → « expenses ») ; un mot court (« b », « of »)
    seulement pour lui-même — « class b common stock » attrapait tout mot commençant par b."""
    return mot == attendu or (len(attendu) >= 4 and mot.startswith(attendu))


def _dans_l_ordre(expression: list[str], mots: list[str], ecart: int) -> bool:
    """Les mots de l'expression figurent dans la ligne, dans l'ordre, chacun au plus `ecart` mots après le
    précédent ; un mot vaut pour ses flexions (`_vaut`). Une prévision s'écrit
    avec des qualificatifs intercalés : « expects full year 2026 GAAP operating expenses »."""
    if not expression:
        return False
    for depart, m in enumerate(mots):
        if not _vaut(expression[0], m):
            continue
        position, trouve = depart, True
        for attendu in expression[1:]:
            suivant = next((i for i in range(position + 1, min(len(mots), position + 2 + ecart))
                            if _vaut(attendu, mots[i])), None)
            if suivant is None:
                trouve = False
                break
            position = suivant
        if trouve:
            return True
    return False


def _la_plus_recente_fait_foi(constats: list[F.Constat], sujet: Mapping[str, Any]) -> list[F.Constat]:
    """Une déclaration que la société répète de rapport en rapport (son horizon de financement, sa prévision, un
    doute sur la continuité) : seule celle du document le plus récent fait foi (#111), même quand le texte change
    à la marge (« this Annual Report » / « this Quarterly Report »). Les natures concernées le disent au référentiel."""
    def date(c: F.Constat) -> str:
        return (c.piece.origines[0].get("publie_le") if c.piece.origines else "") or ""
    recentes: dict[str, str] = {}
    for c in constats:
        if sujet["natures"].get(c.nature, {}).get("la_plus_recente_fait_foi"):
            recentes[c.nature] = max(recentes.get(c.nature, ""), date(c))
    return [c for c in constats if c.nature not in recentes or date(c) == recentes[c.nature]]


def _fenetre(lignes: tuple[str, ...], ligne: int, voisines: int, cars: int) -> tuple[int, int]:
    """Les lignes [debut, fin] (à partir de 1) autour de `ligne` : au plus `voisines` de chaque côté, et au
    plus `cars` caractères de chaque côté."""
    debut = fin = ligne
    total = 0
    while debut > 1 and ligne - debut < voisines and total + len(lignes[debut - 2]) <= cars:
        debut -= 1
        total += len(lignes[debut - 1])
    total = 0
    while fin < len(lignes) and fin - ligne < voisines and total + len(lignes[fin]) <= cars:
        fin += 1
        total += len(lignes[fin - 1])
    return debut, fin


async def candidats(depot: Any, *, emetteur: str, sujet: Mapping[str, Any], lecture: Mapping[str, Any]):
    """Les passages à montrer : liste de dicts {id, empreinte, lecteur, genre, publie_le, adresse, debut, fin,
    texte}, dans l'ordre des expressions puis du plus récent."""
    lues = await _lectures_lues(depot, emetteur)
    retenus: dict[str, tuple[tuple, K.Passage]] = {}
    for rang, expression in enumerate(sujet["expressions"]):
        forme = _mots(expression)
        for p in await K.chercher(depot, emetteur=emetteur, mots=expression):
            texte = K.normaliser(p.texte)
            # M3 cherche tous les mots n'importe où : ici, dans l'ordre, à peu de mots d'écart
            if not _dans_l_ordre(forme, _mots(texte), int(lecture["mots_intercales_max"])):
                continue
            cle = (rang, tuple(-int(x) for x in (p.publie_le or "0-0-0").split("-")), p.empreinte, p.ligne)
            deja = retenus.get(texte)
            # la même phrase dans plusieurs dépôts : le plus récent (#111) ; à date égale, la première expression
            if deja is None or (cle[1], cle[0]) < (deja[0][1], deja[0][0]):
                retenus[texte] = (cle, p)
    ordonnes = [p for _, p in sorted(retenus.values(), key=lambda x: x[0])]
    passages, couverts = [], set()
    for p in ordonnes:
        if len(passages) >= int(lecture["passages_max"]):     # le plafond porte sur ce qui est MONTRÉ
            break
        if (p.empreinte, p.ligne) in couverts:
            continue
        lecteur, lignes = await _lignes_du_passage(depot, lues, p)
        if lecteur is None:
            continue
        debut, fin = _fenetre(lignes, p.ligne, int(lecture["lignes_voisines"]), int(lecture["caracteres_voisins"]))
        couverts.update((p.empreinte, i) for i in range(debut, fin + 1))
        passages.append({"id": f"P{len(passages) + 1}", "empreinte": p.empreinte, "lecteur": lecteur,
                         "genre": p.genre, "publie_le": p.publie_le, "adresse": p.adresse, "debut": debut,
                         "fin": fin, "texte": "\n".join(lignes[debut - 1:fin])})
    documents = len({e for e, _ in lues})
    return passages, documents


def message(sujet: Mapping[str, Any], passages: list[Mapping[str, Any]]) -> str:
    natures = "\n".join(
        f"- {nid} : {n['libelle']}" + (" — recopiez aussi le montant tel qu'écrit" if n.get("montant") else "")
        for nid, n in sujet["natures"].items())
    corps = "\n\n".join(f"[{p['id']}] ({p['genre']}, publié le {p['publie_le'] or 'date inconnue'})\n{p['texte']}"
                        for p in passages)
    return f"Question : {sujet['question']}\n\nNatures possibles :\n{natures}\n\nPassages :\n\n{corps}"


# ── 3. La vérification ───────────────────────────────────────────────────────────────────────────────

_NOMBRE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*([a-z]+)?")


def montant(texte: str, unites: Mapping[str, float]) -> float | None:
    """Le montant écrit (« $2.2 billion », « 2,200 million », « $850,000 ») en dollars ; None s'il n'y a pas
    exactement un nombre lisible."""
    trouves = _NOMBRE.findall(K.normaliser(texte))
    if len(trouves) != 1:
        return None
    nombre, mot = trouves[0]
    try:
        v = float(nombre.replace(",", ""))
    except ValueError:
        return None
    return v * float(unites.get(mot or "", 1.0)) if (not mot or mot in unites) else None


async def _verifier(depot: Any, *, emetteur: str, sujet_id: str, sujet: Mapping[str, Any], objet: Any,
                    passages: list[Mapping[str, Any]], lecture: Mapping[str, Any], unites: Mapping[str, float],
                    le: str):
    constats: list[F.Constat] = []
    refuses: list[str] = []
    par_id = {p["id"]: p for p in passages}
    liste = objet.get("constats") if isinstance(objet, Mapping) else None
    if not isinstance(liste, list):
        return [], ["la réponse ne porte pas de liste « constats »"]
    vus = set()
    for i, c in enumerate(liste, start=1):
        if not isinstance(c, Mapping):
            refuses.append(f"constat {i} : pas un objet")
            continue
        p, nature, phrase = par_id.get(str(c.get("passage", ""))), str(c.get("nature", "")), str(c.get("phrase") or "")
        if p is None:
            refuses.append(f"constat {i} : passage inconnu {c.get('passage')!r}")
            continue
        n = sujet["natures"].get(nature)
        if n is None:
            refuses.append(f"constat {i} : nature hors de la liste {nature!r}")
            continue
        if not phrase.strip() or K.normaliser(phrase) not in K.normaliser(p["texte"]):
            refuses.append(f"constat {i} : la phrase n'est pas dans le passage {p['id']} montré")
            continue
        valeur = None
        if n.get("montant"):
            ecrit = str(c.get("montant") or "")
            if not ecrit.strip() or K.normaliser(ecrit) not in K.normaliser(phrase):
                refuses.append(f"constat {i} : le montant {ecrit!r} n'est pas écrit dans la phrase citée")
                continue
            valeur = montant(ecrit, unites)
            if valeur is None:
                refuses.append(f"constat {i} : montant illisible {ecrit!r}")
                continue
        periode = str(c.get("periode") or "").strip()
        try:
            piece = await K.citer(depot, emetteur=emetteur, empreinte=p["empreinte"], extrait=phrase,
                                  auteur=str(lecture["auteur"]), le=le, periode=periode)
        except K.PieceRefusee as exc:
            refuses.append(f"constat {i} : citation refusée par la base de connaissance — {exc}")
            continue
        cle = (nature, piece.identifiant)
        if cle in vus:
            continue
        vus.add(cle)
        constats.append(F.Constat(
            sujet=sujet_id, nature=nature, libelle=str(n["libelle"]), niveau=n.get("niveau"), montant=valeur,
            periode=periode,
            piece=F.Piece(genre="citation", libelle=piece.extrait, valeur=valeur, periode=piece.periode,
                          origines=({"piece": piece.identifiant, "document": piece.empreinte,
                                     "lecteur": piece.lecteur, "lignes": f"{piece.ligne_debut}-{piece.ligne_fin}",
                                     "genre": piece.genre, "adresse": piece.adresse,
                                     "publie_le": piece.publie_le},))))
    return constats, refuses


# ── La lecture ───────────────────────────────────────────────────────────────────────────────────────

async def lire(depot: Any, *, emetteur: str, modele: F.Modele, le: str,
               ref: Mapping[str, Any] | None = None) -> F.Lectures:
    r = _ref(ref)
    lecture = r["lecture"]
    total = Depense()
    sujets: list[F.LectureSujet] = []
    for sid, sujet in lecture["sujets"].items():
        passages, documents = await candidats(depot, emetteur=emetteur, sujet=sujet, lecture=lecture)
        if not passages:
            sujets.append(F.LectureSujet(sid, sujet["filtre"], F.SANS_PASSAGE, documents=documents, raison=(
                f"aucun passage sur le sujet dans les {documents} document(s) lu(s)" if documents
                else "aucun document lu pour cet émetteur")))
            continue
        try:
            objet, depense = await modele.completer(
                modele=str(lecture["modele"]), consigne=str(lecture["consigne"]), message=message(sujet, passages),
                temperature=float(lecture["temperature"]), max_jetons=int(lecture["max_jetons"]))
        except Exception as exc:  # noqa: BLE001 — un échec du modèle est nommé, jamais tu ; sa dépense comptée
            d = getattr(exc, "depense", None)
            if isinstance(d, Depense):
                total = Depense(modeles_usd=total.modeles_usd + d.modeles_usd, web_usd=total.web_usd + d.web_usd)
            sujets.append(F.LectureSujet(sid, sujet["filtre"], F.EN_ECHEC, passages=len(passages),
                                         documents=documents, raison=f"lecture en échec : {exc}"))
            continue
        total = Depense(modeles_usd=total.modeles_usd + depense.modeles_usd, web_usd=total.web_usd + depense.web_usd)
        constats, refuses = await _verifier(depot, emetteur=emetteur, sujet_id=sid, sujet=sujet, objet=objet,
                                            passages=passages, lecture=lecture, unites=r["unites_de_montant"],
                                            le=le)
        constats = _la_plus_recente_fait_foi(constats, sujet)
        sujets.append(F.LectureSujet(sid, sujet["filtre"], F.LUE, constats=tuple(constats), refuses=tuple(refuses),
                                     passages=len(passages), documents=documents))
    return F.Lectures(emetteur=emetteur, sujets=tuple(sujets), depense=total, modele=str(lecture["modele"]), le=le,
                      version_referentiel=str(r["version"]))
