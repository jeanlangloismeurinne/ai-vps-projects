"""Le parcours de la carte (M6, lot 4b, contrat 2.0.0) — le parcours v6 arbitré par l'utilisateur le 2026-12-13
(« retenir la dernière version »), transposé du banc `roadmap/V3/mesures/2026-12-13-banc-carte-ABC/parcours6.py`
(constats : son `LISEZMOI.md`). Il remplace le relevé d'une seule lecture et le classement (lots 1 et 2).

*Ce que ferait un vrai fonds* : l'analyste part des métiers que la société présente dans ses documents les plus
récents (les segments des comptes en plancher), vérifie dans les pages produits qu'aucun métier ne manque (ce qu'il
trouve, il le soumet au gérant), décide pour chaque métier comment le prévoir (produit par produit, par les
sous-marchés que la société publie, ou en bloc), dresse l'inventaire des produits × marchés, le met au propre, puis
la STRUCTURE décide des lignes ; il ne propose au comité que les débats.

Étapes (chacune : vérification mot pour mot par le code, un tour de correction sur ses refus) :
  1   métiers d'après les documents de synthèse, le plus récent faisant foi ; segments des comptes en plancher ;
      anciens noms gardés s'ils sont écrits ; la société absorbée dont l'activité est le métier en devient un ancien
      nom, sauf si la phrase qui présente le métier la nomme (un produit) ;
  2   métier manquant d'après les pages produits = CANDIDAT, cartographié jusqu'au bout ;
  3a  découpage de chaque métier (produits / sous-marchés publiés / en bloc) ;
  3b  inventaire, deux lectures, union (le code fusionne les noms d'un même produit), écarts listés ; un métier, un
      de ses anciens noms ou un sous-marché relevé comme élément est retiré (sinon compté deux fois) ;
  3c  classement de chaque entrée en champs fixes (produit, quoi, précision, moment, où) ; le code groupe :
      ligne = produit × quoi × moment, la précision et la zone sont des paramètres (contrat 2.1.0), une entrée
      moins précise se fond dans le seul groupe compatible ; accord vérifié par le code sur la phrase ;
  3d  stade relevé par le code (une phrase : produit + stade avancé + termes du marché) ;
  4   la structure décide les lignes (métier par produits : vendu, phase 2+, dépôt, accord vérifié → ligne, le reste
      en plateforme ; en bloc ou par sous-marchés : aucune ligne de produit) ; le modèle propose les débats (≤ 3),
      chacun avec son point d'arrivée en gestes que le code applique ;
  5   le modèle propose les axes de suivi (sans plafond : vous les arbitrez) ; contrôle contre les énumérations.
Chaque phrase gardée est citée par M3 ; une citation refusée est nommée. Un échec du modèle fait une carte en échec,
l'étape nommée, sa dépense comptée.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable, Mapping, Sequence

from app.modules.chef_de_dossier.contrat import Depense
from app.modules.connaissance import contrat as K

from . import coeur, releve
from . import contrat as C

F = coeur.forme
RANG = {C.VENDU: 4, C.ACCORD_NON_CONCLU: 3, C.EN_DEVELOPPEMENT: 2, C.PLATEFORME: 1}
CHAMPS = ("quoi", "precision", "moment", "ou")
ARTICLE = re.compile(r"^(the|a|an)\s+", re.I)   # article anglais en tête d'un nom recopié
CLE = ("quoi", "moment")            # une ligne = produit × quoi × moment ; la précision et la zone sont des
                                    # paramètres (contrat 2.1.0 : la géographie se suit dans un axe)


class _Echec(Exception):
    def __init__(self, etape: str, exc: BaseException) -> None:
        super().__init__(f"{etape} : {exc}")
        self.etape, self.exc = etape, exc


def _somme(a: Depense, b: Depense) -> Depense:
    return Depense(modeles_usd=a.modeles_usd + b.modeles_usd, web_usd=a.web_usd + b.web_usd)


def dans(a: Any, b: Any) -> bool:
    return releve._dans(str(a or ""), str(b or ""))


def alias(nom: Any) -> set[str]:
    return coeur.noms_de(str(nom or ""))


def metier_valide(m: Mapping[str, Any], valides: Sequence[C.Metier]) -> C.Metier | None:
    """Lot C ter, option A : le métier de la carte validée qu'un métier relevé reprend — les mêmes segments publiés ;
    sans segment de part et d'autre, le même nom (ou un ancien nom), jamais un nom voisin (`rattacher` accepte
    l'inclusion). Des segments différents : la société a changé sa présentation, rien n'est reconduit."""
    for v in valides:
        if m["segments"] or v.segments:
            if set(m["segments"]) == set(v.segments):
                return v
        elif (alias(v.nom) | {F(a) for a in v.anciens_noms}) & (alias(m["nom"]) | {F(a) for a in m["anciens_noms"]}):
            return v
    return None


def _liste(objet: Any, cle: str) -> list[Any]:
    v = objet.get(cle) if isinstance(objet, Mapping) else None
    return list(v) if isinstance(v, list) else []


def rattacher(nom: Any, metiers: Sequence[Mapping[str, Any]]) -> Mapping[str, Any] | None:
    """Le métier d'un élément : nom égal à un nom, un alias ou un ancien nom ; sinon nom contenu dans l'autre."""
    f = F(str(nom or ""))
    for m in metiers:
        if f in alias(m["nom"]) | {F(a) for a in m.get("anciens_noms") or []}:
            return m
    for m in metiers:
        if f and any(len(a) > 3 and (a in f or f in a) for a in alias(m["nom"])):
            return m
    return None


def _anciens(m: Mapping[str, Any]) -> str:
    """Les anciens noms d'un métier, tels que les étapes les voient (la société absorbée qui le forme comprise)."""
    return f" (anciens noms : {', '.join(m['anciens_noms'])})" if m.get("anciens_noms") else ""


class _Lecteur:
    """Les appels d'un relevé : la dépense cumulée, le journal des corrections, les refus restants, les passages."""

    def __init__(self, modele: C.Modele, lecture: Mapping[str, Any], passages: Mapping[str, Mapping[str, Any]]):
        self.modele, self.lec, self.passages = modele, lecture, passages
        self.depense = Depense()
        self.journal: list[str] = []
        self.refus: list[str] = []
        self.signaux: list[str] = []

    async def _un(self, etape: str, consigne: str, message: str) -> Any:
        try:
            objet, d = await self.modele.completer(
                modele=str(self.lec["modele"]), consigne=consigne, message=message,
                temperature=float(self.lec["temperature"]), max_jetons=int(self.lec["max_jetons"]))
        except Exception as exc:  # noqa: BLE001 — l'échec est nommé avec son étape, sa dépense comptée
            d = getattr(exc, "depense", None)
            if isinstance(d, Depense):
                self.depense = _somme(self.depense, d)
            raise _Echec(etape, exc) from exc
        self.depense = _somme(self.depense, d)
        return objet

    def verifier(self, items: Sequence[Any], *, nom: str = "nom", autres: Sequence[str] = (),
                 en_plus: Callable[[Mapping[str, Any]], str] | None = None) -> list[tuple[int, Any, str]]:
        """Ce que le code refuse : pas un objet, passage inconnu, phrase absente du passage, nom (et `autres`) non
        écrits dans le passage, et ce que `en_plus` refuse."""
        out = []
        for i, x in enumerate(items):
            if not isinstance(x, Mapping):
                out.append((i, None, "pas un objet"))
                continue
            p = self.passages.get(str(x.get("passage")))
            if p is None:
                out.append((i, x.get(nom), f"passage inconnu {x.get('passage')!r}"))
            elif not dans(x.get("phrase"), p["texte"]):
                out.append((i, x.get(nom), f"la phrase n'est pas mot pour mot dans le passage {x.get('passage')}"))
            elif not dans(x.get(nom), p["texte"]):
                out.append((i, x.get(nom), f"« {x.get(nom)} » n'est pas écrit dans le passage {x.get('passage')}"))
            else:
                for a in autres:
                    if x.get(a) and not dans(x.get(a), p["texte"]):
                        out.append((i, x.get(nom), f"{a} « {x.get(a)} » n'est pas écrit dans le passage {x.get('passage')}"))
                        break
                else:
                    motif = en_plus(x) if en_plus else ""
                    if motif:
                        out.append((i, x.get(nom), motif))
        return out

    async def appeler(self, etape: str, consigne: str, message: str, extraire: Callable[[Any], list[Any]],
                      verif: Callable[[list[Any]], list[tuple[int, Any, str]]]) -> tuple[Any, list[Any]]:
        """Un appel, puis un tour de correction sur les refus du code. Rend la réponse et ses entrées gardées ; les
        refus restants sont nommés (#128 : une entrée fautive ne fait pas tomber l'étape)."""
        objet = await self._un(etape, consigne, message)
        avant = verif(extraire(objet))
        apres = avant
        if avant:
            fautes = "\n".join(f"- {r[1]} : {r[2]}" for r in avant)
            msg = (message + "\n\nVotre réponse (JSON) :\n" + json.dumps(objet, ensure_ascii=False, default=str) +
                   "\n\nCes entrées sont refusées par la vérification mot pour mot :\n" + fautes +
                   "\nRendez la réponse entière corrigée, même forme : recopiez exactement le nom et la phrase depuis un "
                   "passage où ils figurent, ou retirez l'entrée si elle n'est écrite nulle part.")
            try:
                objet = await self._un(f"{etape} (correction)", consigne, msg)
                apres = verif(extraire(objet))
            except _Echec as exc:   # la première réponse est gardée, ses refus nommés
                self.signaux.append(f"{etape} : correction en échec ({exc.exc}) — première réponse gardée")
        self.journal.append(f"{etape} : {len(avant)} refus → {len(apres)}")
        self.refus += [f"{etape} : {r[1]} — {r[2]}" for r in apres]
        rejet = {r[0] for r in apres}
        return objet, [x for i, x in enumerate(extraire(objet)) if i not in rejet]


# ── Ce que le parcours montre (gratuit) ───────────────────────────────────────────────────────────────

def ouverture(lignes: Sequence[str], pa: Mapping[str, Any]) -> str:
    """La section qui décrit l'activité dans un rapport annuel (la plus longue entre un titre d'ouverture et un titre
    de fin), sans ses lignes courtes, au plus `ouverture_caracteres`. Vide : pas de section reconnue."""
    deb, fin = re.compile(str(pa["ouverture_debut"]), re.I), re.compile(str(pa["ouverture_fin"]), re.I)
    best = None
    for d in (i for i, l in enumerate(lignes) if deb.match(l)):
        f = next((i for i in range(d + 1, len(lignes)) if fin.match(lignes[i])), None)
        if f and (best is None or f - d > best[1] - best[0]):
            best = (d, f)
    if best is None:
        return ""
    gardees: list[str] = []
    total = 0
    for l in lignes[best[0]:best[1]]:
        if len(l.split()) < int(pa["ouverture_mots_min"]) and gardees:
            continue
        if total + len(l) > int(pa["ouverture_caracteres"]):
            break
        gardees.append(l)
        total += len(l) + 1
    return "\n".join(gardees)


async def montrer(depot: Any, *, emetteur: str, comptes: Any, fiche: Any, r: Mapping[str, Any],
                  documents_demandes: frozenset[str] | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int,
                                                                       list[str], tuple[str, ...]]:
    """Les passages de synthèse (P1…, du plus récent au plus ancien) et les pages produits (S1…). La synthèse : ce
    que montre `releve.montres` (documents demandés en entier, puis passages par expressions) hors pages produits,
    le rapport annuel le plus récent remplacé par sa section sur l'activité. Les pages produits : en entier, sans
    leurs lignes courtes si leur demande le dit (`dossier.demandes`, détenteur unique du mode) — seulement celles qui répondent aux demandes en cours (`documents_demandes` ; None : toutes).
    Un document d'une source non admise n'est montré nulle part. Rend aussi (contrat 2.6.0) les documents lus que la
    lecture avait sous les yeux : ceux de M3, hors sources non admises."""
    pa, lecture = r["parcours"], r["lecture"]
    genre_pages = str(pa["genre_pages"])
    lues = await K.lectures_lues(depot, emetteur)
    meta = {e: m for (e, _), m in lues.items()}
    pages_lues = frozenset(e for e, m in meta.items() if m.get("genre") == genre_pages)
    dem_synthese = None if documents_demandes is None else frozenset(documents_demandes) - pages_lues
    passages, documents, signaux = await releve.montres(depot, emetteur=emetteur, comptes=comptes, fiche=fiche, r=r,
                                                        documents_demandes=dem_synthese)
    passages = [p for p in passages if not (p.get("genre") == genre_pages and "coupe" in p)]
    exclues = (frozenset() if fiche is None else
               frozenset(e for e, _, _ in await K.documents_non_admis(depot, emetteur=emetteur, fiche=fiche)))
    annuels = sorted(((m.get("publie_le") or "", e, l) for (e, l), m in lues.items()
                      if m.get("genre") == pa["ouverture_genre"] and e not in exclues), reverse=True)
    if annuels:
        _, e, l = annuels[0]
        texte = ouverture(await K.lire_lignes(depot, e, l), pa)
        if texte:
            passages = [p for p in passages if p["empreinte"] != e] + [
                {"empreinte": e, "genre": meta[e].get("genre"), "publie_le": meta[e].get("publie_le"), "texte": texte}]
        else:
            signaux.append("rapport annuel : section sur l'activité non reconnue — lu par ses passages")
    passages.sort(key=lambda p: p.get("publie_le") or "", reverse=True)
    synthese = [{**p, "id": f"P{i}"} for i, p in enumerate(passages, 1)]
    pages: list[dict[str, Any]] = []
    seulement = None if documents_demandes is None else frozenset(documents_demandes) & pages_lues
    if pages_lues and (seulement is None or seulement):
        longues = (genre_pages,) if coeur.genres_entiers(r).get(genre_pages, "lignes_longues") == "lignes_longues" else ()
        entiers, omis = await K.documents_en_entier(depot, emetteur=emetteur, genres=(genre_pages,), lecture=lecture,
                                                    exclues=exclues, seulement=seulement, lignes_longues=longues)
        signaux += [f"page produits non montrée : {a} ({m})" for _, a, m in omis]
        pages = [{**p, "id": f"S{i}"} for i, p in enumerate(entiers, 1)]
    lus_ici = tuple(sorted(e for e in meta if e not in exclues))
    return synthese, pages, documents, list(dict.fromkeys(signaux)), lus_ici


def corps(passages: Sequence[Mapping[str, Any]]) -> str:
    return "\n\n".join(
        f"[{p['id']}] ({'page produits ' + str(p.get('adresse') or '') if p['id'].startswith('S') else p['genre']}, "
        f"publié le {p.get('publie_le') or 'date inconnue'})\n{p['texte']}" for p in passages)


# ── Le parcours ───────────────────────────────────────────────────────────────────────────────────────

def _classement_controle(objet: Any, entrees: Mapping[str, Mapping[str, Any]]
                         ) -> tuple[dict[str, Mapping[str, Any]], list[str]]:
    """Chaque entrée classée une fois et une seule ; le produit retenu écrit dans l'inventaire (sinon le nom de
    l'entrée). Rend (classements par entrée, anomalies)."""
    classes: dict[str, Mapping[str, Any]] = {}
    anomalies: list[str] = []
    ecrits = {f for e in entrees.values() for f in alias(e.get("nom"))} | \
             {f for e in entrees.values() for a in e.get("autres_noms") or [] for f in alias(a)}
    for c in _liste(objet, "entrees"):
        if not isinstance(c, Mapping):
            anomalies.append("un classement qui n'est pas un objet")
            continue
        i = c.get("id")
        if i not in entrees:
            anomalies.append(f"identifiant inconnu {i}")
            continue
        if i in classes:
            anomalies.append(f"{i} classée deux fois")
            continue
        e = entrees[i]
        noms = ecrits | {f for a in c.get("autres_noms") or [] for f in alias(a)}
        if F(str(c.get("produit") or "")) not in noms and not dans(c.get("produit"), e.get("phrase")):
            anomalies.append(f"{i} : produit « {c.get('produit')} » écrit nulle part dans l'inventaire")
            c = dict(c, produit=e.get("nom"))
        classes[i] = c
    for i, e in entrees.items():
        if i not in classes:
            anomalies.append(f"entrée oubliée {i} ({e.get('nom')} × {e.get('marche')}) : classez-la")
    return classes, anomalies


def _decoupages(segments: Sequence[C.EntreeDeListe], pa: Mapping[str, Any]) -> str:
    """Les découpages publiés dans les derniers comptes, chacun sous son nom (référentiel 2.4.0) : la société a pu
    publier ses secteurs opérationnels (des activités, ou des zones) ET une ventilation par produits."""
    noms = pa.get("libelles_axes") or {}
    out = []
    for a in dict.fromkeys(s.axe for s in segments):
        out.append(f"Découpage « {noms.get(a, a)} » :\n" + "\n".join(f"- {s.membre} : {s.nom}" for s in segments
                                                                     if s.axe == a))
    return "\n".join(out) or "(aucun)"


async def _parcours(L: _Lecteur, pa: Mapping[str, Any], synthese: list[dict[str, Any]],
                    pages: list[dict[str, Any]], segments: Sequence[C.EntreeDeListe],
                    retenus: C.Retenus | None = None) -> dict[str, Any]:
    stade_re = re.compile(str(pa["stade_avance"]), re.I)
    accord_re = re.compile(str(pa["accord"]), re.I)
    moments = {str(k): str(v) for k, v in pa["moments"].items()}
    msg_synth = ("Segments publiés dans les derniers comptes :\n" + _decoupages(segments, pa) +
                 "\n\nPassages :\n\n" + corps(synthese))

    # 1. Métiers ; les segments des derniers comptes en plancher
    def statut_metier(x: Mapping[str, Any]) -> str:
        return "" if x.get("statut") in (C.METIER_VENDU, C.EN_CONSTRUCTION) else \
            f"statut hors de la liste {x.get('statut')!r}"
    _, metiers = await L.appeler("1 métiers", str(pa["consigne_metiers"]), msg_synth,
                                 lambda o: _liste(o, "metiers"), lambda xs: L.verifier(xs, en_plus=statut_metier))
    metiers = [dict(m) for m in metiers]
    # Le découpage que la société a choisi (relecture G7, 2026-12-19) : celui dont les métiers, lus dans les documents
    # les plus récents, reprennent le plus de segments ; à égalité, ou si aucun n'est repris, l'ordre `axes_plancher`.
    # Un seul découpage : un segment d'un autre est refusé et nommé (les ventes seraient comptées deux fois).
    lus = {id(m): [x for x in (coeur.membre_de(str(s or ""), segments) for s in m.get("segments") or []) if x]
           for m in metiers}
    for m in metiers:
        for s in m.get("segments") or []:
            if coeur.membre_de(str(s or ""), segments) is None:
                L.signaux.append(f"métier « {m['nom']} » : segment {s!r} non publié dans les comptes — retiré")
    ordre = list(dict.fromkeys(s.axe for s in segments))
    compte = {a: sum(1 for xs in lus.values() for x in xs if x.axe == a) for a in ordre}
    retenu = max(ordre, key=lambda a: (compte[a], -ordre.index(a))) if ordre else None
    plancher = tuple(s for s in segments if s.axe == retenu)
    for m in metiers:
        segs = []
        for seg in lus[id(m)]:
            if seg.axe != retenu:
                L.refus.append(f"1 métiers : « {m['nom']} » reprend « {seg.nom} », d'un autre découpage des comptes "
                               f"({seg.axe}) que celui retenu ({retenu}) — retiré : un seul découpage, sinon les ventes "
                               "seraient comptées deux fois")
            elif seg.membre not in segs:
                segs.append(seg.membre)
        m["segments"] = segs
        m["origine"] = C.DE_LA_SYNTHESE
        donnes, m["anciens_noms"] = m.get("anciens_noms") or [], []
        for a in (str(x or "").strip() for x in donnes):
            if not a:
                continue
            if any(dans(a, p["texte"]) for p in synthese):   # un ancien nom est écrit, comme le nom
                m["anciens_noms"].append(a)
            else:
                L.signaux.append(f"métier « {m['nom']} » : ancien nom « {a} » écrit dans aucun passage — retiré")
        # la société absorbée dont l'activité EST le métier : un ancien nom du métier, jamais une ligne à côté de ses
        # propres produits. Si la phrase qui présente le métier la nomme, c'est un produit du métier : refusée (dans le
        # doute, une ligne en double que le relecteur relève plutôt qu'une ligne perdue).
        for a in (str(x or "").strip() for x in m.get("societes_absorbees") or []):
            if not a or F(a) in {F(x) for x in m["anciens_noms"]}:
                continue
            if not any(dans(a, p["texte"]) for p in synthese):
                L.signaux.append(f"métier « {m['nom']} » : société absorbée « {a} » écrite dans aucun passage — ignorée")
            elif dans(a, m.get("phrase")):
                L.signaux.append(f"métier « {m['nom']} » : « {a} » est nommée dans la phrase qui présente le métier — "
                                 "un produit du métier, pas la société absorbée")
            else:
                m["anciens_noms"] += [a]
                L.signaux.append(f"métier « {m['nom']} » : société absorbée « {a} » rangée comme ancien nom")
    couverts = {s for m in metiers for s in m["segments"]}
    noms = {F(m["nom"]) for m in metiers} | {F(a) for m in metiers for a in m["anciens_noms"]}
    for s in plancher:
        if s.membre not in couverts and F(s.nom) not in noms:
            metiers.append({"nom": s.nom, "statut": C.METIER_VENDU, "segments": [s.membre], "origine": C.DU_PLANCHER,
                            "anciens_noms": [], "passage": None, "phrase": ""})
            L.signaux.append(f"métier « {s.nom} » : segment des derniers comptes qu'aucun métier ne reprend, ajouté")

    # 2. Pages produits : un métier manquant ? (candidat, cartographié jusqu'au bout)
    if pages:
        liste = "\n".join(f"- {m['nom']} : {m.get('phrase') or ''}"
                          + _anciens(m)
                          for m in metiers)
        _, cands = await L.appeler(
            "2 métier manquant", str(pa["consigne_metier_manquant"]),
            f"Métiers :\n{liste}\n\nPages produits :\n\n{corps(pages)}",
            lambda o: [dict(p, metier=c.get("metier_propose"), motif=c.get("motif"))
                       for c in _liste(o, "candidats") if isinstance(c, Mapping)
                       for p in c.get("produits") or [] if isinstance(p, Mapping)],
            lambda xs: L.verifier(xs))
        par: dict[str, list[Mapping[str, Any]]] = {}
        for p in cands:
            if str(p.get("metier") or "").strip():
                par.setdefault(str(p["metier"]).strip(), []).append(p)
        for nom, produits in par.items():
            if rattacher(nom, metiers) is not None:
                L.signaux.append(f"candidat « {nom} » : déjà un métier de la liste — ignoré")
                continue
            cite = [str(p["nom"]) for p in produits if any(dans(p["nom"], x["texte"]) for x in synthese)]
            metiers.append({"nom": nom, "statut": C.CANDIDAT, "origine": C.DES_PAGES_PRODUITS, "segments": [],
                            "anciens_noms": [], "passage": produits[0].get("passage"),
                            "phrase": produits[0].get("phrase"), "motif_candidat": str(produits[0].get("motif") or ""),
                            "produits": [str(p["nom"]) for p in produits], "cite_ailleurs": cite})

    # 3a. Découpage de chaque métier. Lot C ter, option A : un métier de la carte validée qui recouvre les mêmes
    # segments publiés (sans segment : le même nom) garde son découpage et ses sous-marchés, pièces comprises — la
    # société n'a pas changé sa présentation ; seuls les autres sont demandés au modèle (aucun appel s'il n'en reste pas).
    reconduits: dict[int, C.Metier] = {}
    for m in metiers:
        v = metier_valide(m, () if retenus is None else retenus.metiers)
        if v is not None and m["statut"] != C.CANDIDAT:
            reconduits[id(m)] = v
            if m["nom"] != v.nom:   # lot C quater : le nom validé tient, le nom relu devient un ancien nom
                L.signaux.append(f"métier « {m['nom']} » : nom validé « {v.nom} » gardé, « {m['nom']} » en ancien nom")
                m["anciens_noms"] = list(dict.fromkeys([*m["anciens_noms"], m["nom"]]))
                m["nom"] = v.nom
            m["decoupage"] = v.decoupage
            m["sous_marches"] = [{"nom": sm.nom, "piece_reconduite": sm.piece} for sm in v.sous_marches]
            m["motif"] = f"découpage reconduit de la carte validée le {retenus.le} (« {v.nom} »)"
            L.signaux.append(f"métier « {m['nom']} » : découpage de la carte validée reconduit — {v.decoupage}"
                             + (f" ({', '.join(sm.nom for sm in v.sous_marches)})" if v.sous_marches else ""))
    a_decouper = [m for m in metiers if id(m) not in reconduits]
    liste = "\n".join(f"- {m['nom']}" + (" (candidat)" if m["statut"] == C.CANDIDAT else "") for m in a_decouper)
    o3a, gardes = ({}, []) if not a_decouper else await L.appeler(
        "3a découpage", str(pa["consigne_decoupage"]), f"Métiers :\n{liste}\n\n{msg_synth}",
        # le nom d'un sous-marché est son identité : un article recopié en tête (« the sale of… ») n'en fait pas un
        # autre — retiré avant la vérification mot pour mot (le nom sans article reste écrit)
        lambda o: [dict(sm, metier=x.get("nom"), nom=ARTICLE.sub("", str(sm.get("nom") or "")))
                   if isinstance(sm, Mapping) else sm    # pas un objet : refusé par la vérification
                   for x in _liste(o, "metiers") if isinstance(x, Mapping)
                   and x.get("decoupage") == C.PAR_SOUS_MARCHES for sm in x.get("sous_marches") or []],
        lambda xs: L.verifier(xs))
    for m in a_decouper:
        x = next((x for x in _liste(o3a, "metiers") if isinstance(x, Mapping) and rattacher(x.get("nom"), [m])), {})
        dec = x.get("decoupage") if x.get("decoupage") in C.DECOUPAGES else C.EN_BLOC
        sms = [sm for sm in gardes if rattacher(sm.get("metier"), [m])] if dec == C.PAR_SOUS_MARCHES else []
        if dec == C.PAR_SOUS_MARCHES and len(sms) < 2:     # un seul sous-marché vérifié ne découpe rien
            L.signaux.append(f"métier « {m['nom']} » : moins de deux sous-marchés vérifiés — prévu en bloc")
            dec, sms = C.EN_BLOC, []
        m["decoupage"], m["sous_marches"] = dec, sms
        m["motif"] = str(x.get("motif") or "") or "(découpage non répondu : en bloc)"

    # 3b. Inventaire, deux lectures, union
    liste = "\n".join(f"- {m['nom']}"
                      + _anciens(m)
                      + f" : {'DÉTAILLÉ' if m['decoupage'] == C.PAR_PRODUITS else 'GAMMES'}"
                      + (f" (prévu par sous-marchés : {', '.join(str(sm['nom']) for sm in m['sous_marches'])})"
                         if m["sous_marches"] else " (prévu en bloc)" if m["decoupage"] != C.PAR_PRODUITS else "")
                      for m in metiers)
    msg3 = f"Métiers :\n{liste}\n\n{msg_synth}" + (f"\n\nPages produits :\n\n{corps(pages)}" if pages else "")

    def statut_element(x: Mapping[str, Any]) -> str:
        return "" if x.get("statut") in C.STATUTS else f"statut hors de la liste {x.get('statut')!r}"
    consigne3 = str(pa["consigne_inventaire"]).replace("{gammes_max}", str(int(pa["gammes_max"])))
    lectures = []
    for k in (1, 2):
        _, els = await L.appeler(f"3b inventaire {k}", consigne3, msg3, lambda o: _liste(o, "elements"),
                                 lambda xs: L.verifier(xs, autres=("marche",), en_plus=statut_element))
        lectures.append(els)
    # ni un métier, ni un de ses anciens noms (dont la société absorbée qui le forme), ni un sous-marché publié
    interdits = {F(m["nom"]) for m in metiers} | {F(a) for m in metiers for a in m["anciens_noms"]} | \
        {F(str(sm["nom"])) for m in metiers for sm in m["sous_marches"]}
    groupes: list[set[str]] = []

    def grouper(e: Mapping[str, Any]) -> None:
        nms = alias(e.get("nom")) | {f for a in e.get("autres_noms") or [] for f in alias(a)}
        hits = [g for g in groupes if g & nms]
        for h in hits:
            groupes.remove(h)
        groupes.append(set(nms).union(*hits))
    retires = 0
    brut: list[tuple[int, Mapping[str, Any]]] = []
    for k, els in enumerate(lectures):
        for e in els:
            if F(str(e.get("nom") or "")) in interdits:
                retires += 1
                continue
            grouper(e)
            brut.append((k, e))

    def cle_produit(e: Mapping[str, Any]) -> tuple[int, str]:
        g = next(i for i, g in enumerate(groupes) if alias(e.get("nom")) & g)
        return g, F(str(e.get("marche") or ""))
    par_lecture: list[dict[tuple[int, str], Mapping[str, Any]]] = [{}, {}]
    for k, e in brut:
        par_lecture[k].setdefault(cle_produit(e), e)
    union = {**par_lecture[1], **par_lecture[0]}
    ecarts = sorted(f"{sorted(groupes[g])[0]} × {mk or 'sans marché'} : lu par la lecture {1 if (g, mk) in par_lecture[0] else 2} seulement"
                    for g, mk in set(par_lecture[0]) ^ set(par_lecture[1]))
    if retires:
        L.signaux.append(f"inventaire : {retires} entrée(s) retirée(s) (un métier, un de ses anciens noms ou un sous-marché relevé comme élément)")

    # 3c. Classement de chaque entrée en champs fixes ; le code groupe par champs égaux
    entrees = {f"E{k}": dict(e) for k, e in enumerate(union.values(), 1)}
    inv = "\n".join(f"- {i} [{e.get('metier')}] {e.get('nom')}"
                    + (f" (autres noms : {', '.join(map(str, e['autres_noms']))})" if e.get("autres_noms") else "")
                    + f" × {e.get('marche')} ({e.get('statut')}, stade {e.get('stade')})" for i, e in entrees.items())
    classes: dict[str, Mapping[str, Any]] = {}
    anomalies: list[str] = []
    if entrees:
        o5, _ = await L.appeler("3c classement", str(pa["consigne_classement"]), f"Métiers :\n{liste}\n\nInventaire :\n{inv}",
                                lambda o: [o], lambda xs: [(0, "classement", a) for a in _classement_controle(xs[0], entrees)[1]])
        classes, anomalies = _classement_controle(o5, entrees)
    for i, e in entrees.items():   # accord vérifié par le code sur la phrase de l'entrée
        if e.get("statut") == C.ACCORD_NON_CONCLU and not accord_re.search(str(e.get("phrase") or "")):
            anomalies.append(f"{i} {e.get('nom')} : « accord signé » sans acquisition, fusion, cession ni licence "
                             "dans la phrase → en développement")
            e["statut"] = C.EN_DEVELOPPEMENT
    L.signaux += [f"classement : {a}" for a in anomalies]
    prods: list[dict[str, Any]] = []
    for i, e in entrees.items():
        c = classes.get(i, {})
        nms = alias(e.get("nom")) | alias(c.get("produit")) | \
            {f for a in [*(c.get("autres_noms") or []), *(e.get("autres_noms") or [])] for f in alias(a)}
        hits = [g for g in prods if g["noms"] & nms]
        g = {"noms": set(nms).union(*[h["noms"] for h in hits]), "ids": [x for h in hits for x in h["ids"]] + [i],
             "nom": (hits[0]["nom"] if hits else str(c.get("produit") or e.get("nom")))}
        for h in hits:
            prods.remove(h)
        prods.append(g)
    cle: dict[str, tuple[str, tuple[str, ...]]] = {}
    for g in prods:
        for i in g["ids"]:
            c = classes.get(i, {})
            cle[i] = (g["nom"], tuple(F(str(c.get(k) or "")) for k in CLE))
    pleins: dict[tuple[str, tuple[str, ...]], list[str]] = {}
    for i, k in cle.items():
        pleins.setdefault(k, []).append(i)
    for k in sorted(pleins, key=lambda k: sum(1 for v in k[1] if v)):   # le moins précis d'abord
        if k not in pleins or not any(k[1]):
            continue
        compat = [k2 for k2 in pleins if k2 != k and k2[0] == k[0] and
                  all(a == "" or a == b for a, b in zip(k[1], k2[1])) and sum(1 for v in k2[1] if v) > sum(1 for v in k[1] if v)]
        if len(compat) == 1:
            pleins[compat[0]] += pleins.pop(k)
        elif len(compat) > 1:
            pleins.setdefault((k[0], ("",) * len(CLE)), []).extend(pleins.pop(k))
    regroupes: list[dict[str, Any]] = []
    for (nom, champs), ids in pleins.items():
        ms = [entrees[i] for i in ids]
        st = max((str(m.get("statut")) for m in ms), key=lambda x: RANG.get(x, 0))
        avance = next((stade_re.search(f"{m.get('stade') or ''} {m.get('phrase') or ''}") for m in ms
                       if m.get("statut") == C.EN_DEVELOPPEMENT
                       and stade_re.search(f"{m.get('stade') or ''} {m.get('phrase') or ''}")), None)
        g = next(g for g in prods if g["nom"] == nom)
        precs = sorted({str(classes.get(x, {}).get("precision") or "") for x in ids} - {""})
        c0 = classes.get(ids[0], {})
        zones = sorted({str(classes.get(x, {}).get("ou") or "").strip() for x in ids} - {""})
        lib = " · ".join(str(v) for v in (c0.get("quoi"), c0.get("moment")) if v) if any(champs) else ""
        tous = {str(entrees[x].get("nom")) for x in g["ids"]} | \
            {str(a) for x in g["ids"] for a in [*(entrees[x].get("autres_noms") or []),
                                                 *(classes.get(x, {}).get("autres_noms") or [])]}
        regroupes.append({"metier": ms[0].get("metier"), "nom": nom,
                          "autres_noms": sorted(a for a in tous if a.strip() and F(a) != F(nom)),
                          "marche": f"{lib} [{' / '.join(precs)}]" if (precs and lib) else lib, "statut": st,
                          "quoi": str(c0.get("quoi") or "") if any(champs) else "",
                          "moment": str(c0.get("moment") or "") if any(champs) else "",
                          "ou": " / ".join(zones), "precisions": precs,
                          "stade": avance.group(0) if (avance and st == C.EN_DEVELOPPEMENT) else str(ms[0].get("stade") or ""),
                          "origine": next((str(m.get("origine")) for m in ms if m.get("origine") in C.ORIGINES), "non_dit"),
                          "entrees": ms, "preuve": None})

    # 3d. Stade relevé par le code : une phrase qui nomme le produit (ou un autre nom), un stade avancé, chaque terme
    # de « quoi », la ligne de traitement (codes et synonymes) et, si la ligne n'a qu'une précision, ses termes.
    fenetres = [(p, x) for p in synthese for x in re.split(r"(?<=[.;:])\s+", p["texte"])]

    def mots(lib: Any) -> set[str]:
        return {w.lower() for w in re.findall(r"[A-Za-z0-9-]+", str(lib or "")) if len(w) >= 3 or re.search(r"\d", w)}

    def couvre(e: Mapping[str, Any], f: str) -> bool:
        fm = mots(f) | {w.lower() for w in re.findall(r"[A-Za-z0-9-]+", f)}
        if not mots(e["quoi"]) or not mots(e["quoi"]) <= fm:
            return False
        if len(e["precisions"]) == 1 and not mots(e["precisions"][0]) <= fm:
            return False
        mo = F(e["moment"]).replace("+", "").strip()
        motif = next((v for k, v in moments.items() if mo.startswith(k)), None)
        if mo and mo != "all lines" and (motif is None or not re.search(motif, f, re.I)):
            return False
        return True
    for e in regroupes:
        if e["statut"] in (C.VENDU, C.ACCORD_NON_CONCLU) or not e["marche"]:
            continue
        if e["statut"] == C.EN_DEVELOPPEMENT and any(stade_re.search(f"{m.get('stade') or ''} {m.get('phrase') or ''}")
                                                     for m in e["entrees"]):
            continue
        noms_e = [e["nom"], *e["autres_noms"]]
        for p, f in fenetres:
            if any(dans(n, f) for n in noms_e) and stade_re.search(f) and couvre(e, f):
                e.update(statut=C.EN_DEVELOPPEMENT, stade=stade_re.search(f).group(0), preuve=(p, f))
                L.signaux.append(f"stade relevé par le code : « {e['nom']} » × « {e['marche']} » ({p['id']})")
                break

    # 4. La structure décide les lignes
    for e in regroupes:
        m = rattacher(e.get("metier"), metiers)
        e["metier_carte"] = m
        texte = f"{e.get('stade') or ''} " + " ".join(str(x.get("phrase") or "") for x in e["entrees"]) + \
            (f" {e['preuve'][1]}" if e["preuve"] else "")
        if m is None:
            e["decision"], e["critere"] = C.SANS_METIER, f"métier « {e.get('metier')} » absent de la carte"
        elif m["decoupage"] != C.PAR_PRODUITS:
            e["decision"] = C.DANS_SON_METIER
            e["critere"] = f"métier prévu {'en bloc' if m['decoupage'] == C.EN_BLOC else 'par sous-marchés'}"
        elif e["statut"] == C.VENDU:
            e["decision"], e["critere"] = C.LIGNE_PROPRE, "vendu"
        elif e["statut"] == C.ACCORD_NON_CONCLU:
            e["decision"], e["critere"] = C.LIGNE_PROPRE, "accord signé non conclu (vérifié sur la phrase)"
        elif e["statut"] == C.EN_DEVELOPPEMENT and stade_re.search(texte):
            e["decision"], e["critere"] = C.LIGNE_PROPRE, f"en développement avancé ({stade_re.search(texte).group(0)})"
        else:
            e["decision"], e["critere"] = C.EN_PLATEFORME, f"{e['statut']}, stade {e.get('stade') or 'non dit'}"
    # un produit qui a des lignes par marché n'a pas en plus une ligne « marché non précisé »
    avec_marche = [alias(x["nom"]) for x in regroupes if x["decision"] == C.LIGNE_PROPRE and x["marche"]]
    for x in regroupes:
        if x["decision"] == C.LIGNE_PROPRE and not x["marche"] and any(alias(x["nom"]) & g for g in avec_marche):
            x["decision"], x["critere"] = C.FONDU, "déjà porté par ses lignes par marché"
    return {"metiers": metiers, "regroupes": regroupes, "ecarts": ecarts, "msg_synth": msg_synth, "liste": liste,
            "plancher": plancher,
            "union": list(union.values())}


async def relever(depot: Any, *, emetteur: str, comptes: Any, modele: C.Modele, le: str,
                  ref: Mapping[str, Any] | None = None, fiche: Any = None,
                  documents_demandes: frozenset[str] | None = None, retenus: C.Retenus | None = None) -> C.Carte:
    r = releve._ref(ref)
    lecture, pa = r["lecture"], r["parcours"]
    segments = coeur.segments_publies(comptes)
    # Les découpages des comptes qui peuvent porter les métiers, dans l'ordre `axes_plancher` (jamais la ventilation
    # géographique d'ensemble : une société découpée par zones les publie comme secteurs opérationnels). Le plancher
    # est celui que les métiers retiennent (`_parcours`) ; avant eux, le premier publié.
    segments = tuple(s for a in pa["axes_plancher"] for s in segments if s.axe == a)
    axe = segments[0].axe if segments else None
    plancher = tuple(s for s in segments if s.axe == axe)
    synthese, pages, documents, signaux, lus_ici = await montrer(depot, emetteur=emetteur, comptes=comptes,
                                                                 fiche=fiche, r=r, documents_demandes=documents_demandes)
    base = dict(emetteur=emetteur, comptes_document=getattr(comptes, "document", "") or "", documents_lus=lus_ici,
                version_referentiel=str(r["version"]), modele=str(lecture["modele"]), le=le, documents=documents,
                passages=len(synthese) + len(pages))
    if not synthese:
        return C.Carte(elements=(), listes=coeur.couvrir((), (), plancher, r), refus=(), signaux=tuple(signaux),
                       statut_lecture=C.SANS_PASSAGE, raison=(
                           f"aucun passage sur ce que la société vend ou prépare dans les {documents} document(s) lu(s)"
                           if documents else "aucun document lu pour cet émetteur"), **base)
    par_id = {p["id"]: p for p in synthese + pages}
    L = _Lecteur(modele, lecture, par_id)
    L.signaux += signaux
    try:
        res = await _parcours(L, pa, synthese, pages, segments, retenus)
    except _Echec as exc:
        return C.Carte(elements=(), listes=coeur.couvrir((), (), plancher, r), refus=tuple(L.refus),
                       signaux=tuple(L.signaux), statut_lecture=C.EN_ECHEC,
                       raison=f"étape « {exc.etape} » en échec : {exc.exc}", depense=L.depense,
                       journal=tuple(L.journal), **base)
    plancher = res["plancher"]
    auteur = str(lecture["auteur"])

    async def citer(pid: Any, phrase: Any, quoi: str) -> C.Piece | None:
        p = par_id.get(str(pid))
        if p is None or not str(phrase or "").strip():
            return None
        try:
            return await releve._citer(depot, emetteur=emetteur, p=p, phrase=str(phrase), auteur=auteur, le=le)
        except K.PieceRefusee as exc:
            L.refus.append(f"{quoi} : citation refusée par la base de connaissance — {exc}")
            return None

    metiers: list[C.Metier] = []
    for m in res["metiers"]:
        sms = []
        for sm in m["sous_marches"]:
            sms.append(C.SousMarche(nom=str(sm["nom"]), piece=sm["piece_reconduite"] if "piece_reconduite" in sm
                                    else await citer(sm.get("passage"), sm.get("phrase"),
                                                     f"sous-marché « {sm['nom']} »")))
        motif = m["motif"] + (f" — candidat : {m['motif_candidat']}" if m.get("motif_candidat") else "")
        metiers.append(C.Metier(
            nom=str(m["nom"]), statut=str(m["statut"]), origine=str(m["origine"]), decoupage=m["decoupage"],
            anciens_noms=tuple(m["anciens_noms"]), segments=tuple(m["segments"]), sous_marches=tuple(sms),
            motif=motif, piece=await citer(m.get("passage"), m.get("phrase"), f"métier « {m['nom']} »"),
            produits=tuple(m.get("produits") or ()), cites_ailleurs=tuple(m.get("cite_ailleurs") or ())))
        if m["statut"] == C.CANDIDAT:
            L.signaux.append(f"métier candidat « {m['nom']} » (pages produits) : à votre relecture — produits "
                             f"{', '.join((m.get('produits') or [])[:8])} ; cités dans un document financier : "
                             f"{', '.join(m.get('cite_ailleurs') or []) or 'aucun'}")
    par_nom = {id(m): metiers[i] for i, m in enumerate(res["metiers"])}
    elements: list[C.Element] = []
    for e in res["regroupes"]:
        pieces: list[C.Piece] = []
        for x in e["entrees"]:
            pc = await citer(x.get("passage"), x.get("phrase"), f"élément « {e['nom']} »")
            if pc is not None and pc.origines.get("piece") not in {y.origines.get("piece") for y in pieces}:
                pieces.append(pc)
        if e["preuve"]:
            pc = await citer(e["preuve"][0]["id"], e["preuve"][1], f"stade de « {e['nom']} »")
            if pc is not None and pc.origines.get("piece") not in {y.origines.get("piece") for y in pieces}:
                pieces.append(pc)
        if not pieces:
            L.signaux.append(f"« {e['nom']} » : aucune phrase citée par la base de connaissance")
        m = par_nom.get(id(e["metier_carte"])) if e["metier_carte"] is not None else None
        elements.append(C.Element(
            nom=str(e["nom"]), marche=str(e["marche"]), statut=e["statut"], origine=e["origine"],
            segments=m.segments if m else (), stade=str(e["stade"] or ""), pieces=tuple(pieces),
            metier=m.nom if m else str(e.get("metier") or ""), autres_noms=tuple(e["autres_noms"]), quoi=e["quoi"],
            precisions=tuple(e["precisions"]), moment=e["moment"], ou=e["ou"], traitement=e["decision"],
            motif=e["critere"]))
    provisoire = C.Carte(elements=tuple(elements), listes=(), refus=(), signaux=(), statut_lecture=C.LUE, raison="",
                         metiers=tuple(metiers), **base)
    ids = coeur.identifiants(provisoire)
    lid_de = {k: lid for lid, k in ids.items()}
    descr = {k: d for k, d in provisoire.lignes()}
    lignes_txt = []
    for k, lid in lid_de.items():
        el = next((x for x in elements if x.cle() == k), None)
        if el is not None and el.traitement != C.LIGNE_PROPRE:
            lignes_txt.append(f"[{lid}] (inventaire, {el.traitement}) [{el.metier}] {el.nom}"
                              + (f" × {el.marche}" if el.marche else "") + (f" — zones : {el.ou}" if el.ou else "")
                              + f" — {el.motif}")
        else:
            m = next((x for x in metiers if x.cle() == k), None)
            lignes_txt.append(f"[{lid}] ligne : {descr.get(k, k)}"
                              + (f" — zones : {el.ou}" if el is not None and el.ou else "")
                              + (f" — prévu {m.decoupage}" if m is not None else f" — {el.motif}" if el else ""))
    debats_max = int(pa["debats_max"])
    # Lot C ter (contrat 2.6.0) : sur une carte relevée après votre validation, ce que vous avez retenu est montré aux
    # étapes des débats et des axes (« ne pas les reproposer ») ; le code retire ce qui le répète (structure : le nom
    # d'un axe, le point d'arrivée d'un débat) et marque chaque proposition « document nouveau » ou « déjà lu ».
    deja, en_plus = "", ""
    if retenus is not None:
        def _lid(k: Any) -> str:
            k = tuple(k)
            return lid_de.get(k) or f"{k[0]}" + (f" × {k[1]}" if k[1] else "")
        en_plus = "\n\n" + str(pa["consigne_retenus"])
        deja = ("\n\nDéjà retenus par le gérant :\nDébats :\n"
                + ("\n".join(f"- {d.question} (lignes {', '.join(_lid(k) for k in d.lignes)})" for d in retenus.debats)
                   or "- aucun")
                + "\nAxes de suivi :\n"
                + ("\n".join(f"- {a.nom} ({a.angle}) : {a.parametre} (lignes {', '.join(_lid(k) for k in a.lignes)})"
                             for a in retenus.axes) or "- aucun"))
    arrivees_retenues = set() if retenus is None else {tuple(d.arrivee) for d in retenus.debats if d.arrivee}
    noms_retenus = set() if retenus is None else {coeur.forme(a.nom) for a in retenus.axes}

    def gestes(x: Mapping[str, Any]) -> tuple[C.Geste, ...]:
        """Le point d'arrivée écrit par le modèle, en gestes typés (identifiants → clés). `GesteImpossible` sinon."""
        brut = x.get("arrivee")
        if not isinstance(brut, list) or not brut:
            raise C.GesteImpossible("point d'arrivée absent : au moins un geste")
        out = []
        for n, g in enumerate(brut, 1):
            if not isinstance(g, Mapping) or str(g.get("ligne")) not in ids:
                raise C.GesteImpossible(f"geste {n} : ligne inconnue {g.get('ligne') if isinstance(g, Mapping) else g!r}")
            vers = g.get("vers")
            if vers not in (None, "") and str(vers) not in ids:
                raise C.GesteImpossible(f"geste {n} : ligne d'arrivée inconnue {vers!r}")
            noms = g.get("noms") or []
            out.append(C.Geste(genre=str(g.get("geste") or ""), ligne=ids[str(g["ligne"])],
                               vers=ids[str(vers)] if vers not in (None, "") else None,
                               noms=tuple(str(v) for v in (noms if isinstance(noms, list) else [noms]))))
        provisoire.arrivee(tuple(out))     # s'applique-t-il ? sinon le motif nommé part au tour de correction
        return tuple(out)

    def verif_debat(x: Mapping[str, Any]) -> str:
        lids = [str(v) for v in x.get("lignes") or []]
        if not str(x.get("question") or "").strip():
            return "débat sans question"
        if not lids or [v for v in lids if v not in ids]:
            return f"lignes absentes ou inconnues {[v for v in lids if v not in ids] or lids}"
        try:
            gestes(x)
        except C.GesteImpossible as exc:
            return f"point d'arrivée : {exc}"
        return ""
    _, debats_bruts = await _sans_echec(L, "4 débats", L.appeler(
        "4 débats", str(pa["consigne_debats"]).replace("{debats_max}", str(debats_max)) + en_plus,
        f"Métiers :\n{res['liste']}\n\nCarte :\n" + "\n".join(lignes_txt) + deja + f"\n\n{res['msg_synth']}",
        lambda o: _liste(o, "debats"), lambda xs: L.verifier(xs, nom="phrase", en_plus=verif_debat)))
    debats: list[C.Debat] = []
    for i, d in enumerate(debats_bruts, 1):
        if len(debats) >= debats_max:
            L.refus.append(f"4 débats : débat {i} au-delà des {debats_max} débats permis")
            continue
        arrivee = gestes(d)
        if arrivee in arrivees_retenues:
            L.signaux.append(f"débat {i} « {str(d['question']).strip()} » : même point d'arrivée qu'un débat que vous "
                             "avez retenu — retiré (il reste retenu)")
            continue
        pc = await citer(d.get("passage"), d.get("phrase"), f"débat {i}")
        if pc is None:
            continue
        debats.append(C.Debat(question=str(d["question"]).strip(),
                              lignes=tuple(dict.fromkeys(ids[str(v)] for v in d["lignes"])), piece=pc,
                              arrivee=arrivee, nouveau=None if retenus is None else retenus.nouveau(pc)))

    # 5. Les axes de suivi (contrat 2.1.0, relecture G7) : ce qu'on suit à travers les lignes sans en faire une ligne
    # (une zone, un type de client, un partenaire). Sans plafond : vous les arbitrez à la validation. Comme les
    # débats, ils ne portent pas la carte : leur échec est nommé, la carte reste lue.
    lignes_modele = {lid for lid, k in ids.items() if k in descr}

    def verif_axe(x: Mapping[str, Any]) -> str:
        lids = [str(v) for v in x.get("lignes") or []]
        for champ in ("angle", "nom", "parametre", "effet"):
            if not str(x.get(champ) or "").strip():
                return f"axe sans {champ}"
        if not lids or [v for v in lids if v not in lignes_modele]:
            return (f"lignes absentes ou hors des lignes du modèle {[v for v in lids if v not in lignes_modele] or lids}"
                    " (un axe informe des LIGNES, pas des éléments de l'inventaire)")
        return ""
    _, axes_bruts = await _sans_echec(L, "5 axes de suivi", L.appeler(
        "5 axes de suivi", str(pa["consigne_axes"]) + en_plus,
        f"Métiers :\n{res['liste']}\n\nCarte :\n" + "\n".join(lignes_txt) + deja + f"\n\n{res['msg_synth']}",
        lambda o: _liste(o, "axes"), lambda xs: L.verifier(xs, nom="phrase", en_plus=verif_axe)))
    axes: list[C.AxeDeSuivi] = []
    for i, a in enumerate(axes_bruts, 1):
        if coeur.forme(str(a["nom"]).strip()) in noms_retenus:
            L.signaux.append(f"axe {i} « {str(a['nom']).strip()} » : un axe que vous avez retenu porte ce nom — retiré "
                             "(il reste retenu)")
            continue
        pc = await citer(a.get("passage"), a.get("phrase"), f"axe {i}")
        if pc is None:
            continue
        axes.append(C.AxeDeSuivi(angle=str(a["angle"]).strip(), nom=str(a["nom"]).strip(),
                                 parametre=str(a["parametre"]).strip(),
                                 lignes=tuple(dict.fromkeys(ids[str(v)] for v in a["lignes"])),
                                 effet=str(a["effet"]).strip(), piece=pc,
                                 nouveau=None if retenus is None else retenus.nouveau(pc)))

    # Contrôle contre les énumérations de la société : sans lui, l'exhaustivité ne serait pas vérifiée — son échec
    # fait une carte en échec (un contrôle qui n'a pas tourné n'est pas un vert).
    try:
        _, listes_bruts = await L.appeler("listes", str(lecture["consigne_listes"]), res["msg_synth"],
                                          lambda o: _liste(o, "listes"), lambda xs: L.verifier(xs, nom="phrase"))
    except _Echec as exc:
        return C.Carte(elements=tuple(elements), listes=coeur.couvrir(metiers, elements, plancher, r),
                       refus=tuple(L.refus), signaux=tuple(L.signaux), statut_lecture=C.EN_ECHEC,
                       raison=f"étape « {exc.etape} » en échec : {exc.exc}", depense=L.depense, debats=tuple(debats),
                       metiers=tuple(metiers), ecarts=tuple(res["ecarts"]), journal=tuple(L.journal),
                       axes=tuple(axes), **base)
    listes_doc = await releve._listes(depot, emetteur=emetteur, objet={"listes": listes_bruts}, par_id=par_id,
                                      lecture=lecture, le=le, refus=L.refus)
    groupes = coeur.alias([n for e in elements for n in (e.nom, *e.autres_noms)] + [x.nom for x in listes_doc],
                          [p["texte"] for p in synthese], int(r["couverture"]["alias_mots_max"]))
    listes = coeur.couvrir(metiers, elements, tuple(plancher) + tuple(listes_doc), r, groupes)
    for x in listes:
        if not x.couvert_par:
            L.signaux.append(f"nom publié par la société non couvert : « {x.nom} »")
    return C.Carte(elements=tuple(elements), listes=listes, refus=tuple(dict.fromkeys(L.refus)),
                   signaux=tuple(dict.fromkeys(L.signaux)), statut_lecture=C.LUE, raison="", depense=L.depense,
                   debats=tuple(debats), metiers=tuple(metiers), ecarts=tuple(res["ecarts"]), journal=tuple(L.journal),
                   axes=tuple(axes), **base)


async def _sans_echec(L: _Lecteur, etape: str, appel: Any) -> tuple[Any, list[Any]]:
    """Les débats ne portent pas la carte (vous pouvez écrire les vôtres) : leur échec est nommé, la carte reste lue."""
    try:
        return await appel
    except _Echec as exc:
        L.signaux.append(f"{etape} : en échec ({exc.exc}) — la carte reste lue sans cette étape")
        return None, []
