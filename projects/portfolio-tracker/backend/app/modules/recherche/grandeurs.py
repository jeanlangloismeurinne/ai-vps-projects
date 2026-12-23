"""M8 lot 4b-4 — chercher les grandeurs d'une décomposition gardée (arbitrages Q7-Q10 du 2026-12-23).

*Ce que ferait un vrai fonds* : la décomposition validée devient une liste de courses. L'analyste va chercher chaque
grandeur chez qui la publie, ne garde un chiffre qu'avec sa phrase et son auteur, multiplie, puis regarde si le
résultat tient debout (un marché plus petit que les ventes de la ligne est faux).

- **Toute grandeur se cherche** (Q7 révisée : on ne sait pas d'avance ce qui se publie — la mesure le dira, la
  bibliothèque de 4b-6 l'apprendra). Une recherche par phrase distincte : une grandeur commune à deux lignes est
  cherchée une fois (`courses_au_dehors`).
- **Le dossier d'abord** (`lire_au_dossier`, I6) : toute grandeur s'y lit avant de partir au dehors ; ce qu'il donne ne
  part pas en recherche payante.
- **La durée ajoutée par le code** (Q8, Q14) : celle pendant laquelle une unité paie ; le code décide quand elle
  manque, la proposition donne les mots pour la chercher ; à défaut, le nom de la ligne et les termes du référentiel.
- **Une lecture par décomposition**, sur les seuls documents de SES courses (Q13 : la collecte n'est pas plafonnée, la
  lecture ne porte que sur l'utile), qui rend
  par grandeur ses sources ; **le code vérifie** chaque chiffre (document montré, phrase mot pour mot par M3, chiffre
  écrit, échelle, période accordée à la colonne, rang de la source par le code, unité écrite de la liste fermée et de
  même dimension — le code convertit —, une part dans [0, 1]).
- **Plusieurs sources** (Q9) : bas = la plus basse, haut = la plus haute, central = la mieux rangée (à rang égal, la plus
  récente) ; une seule : l'écart du référentiel selon son rang. Une part sans période vaut pour toutes les colonnes,
  reconduite et dite ; un montant ne vaut que pour sa colonne.
- **Le calcul** est celui de `modelisation` (produit par colonne ; une colonne non couverte reste vide, nommée) ;
  **le contrôle des ordres de grandeur** est celui du module `ordres` (Q10), sur les bornes que le référentiel
  déclare (`grandeurs.bornes`) : une borne ferme franchie par toute la fourchette refuse l'estimation.

Le modèle est reçu (`completer`), jamais construit ; rien n'est propre à une société ni à un secteur.
"""
from __future__ import annotations

import json
import re
from dataclasses import replace
from typing import Any, Callable, Mapping, Sequence

from app.modules.classeur import contrat as m7
from app.modules.ordres import contrat as O
from app.modules.recueil import contrat as m2

from . import coeur
from . import contrat as C
from . import dehors as DH
from . import dossier as D
from . import modelisation as M

Cle = tuple[str, str]
Ref = tuple[Cle, str, int]          # (ligne, variable, rang de la grandeur dans la décomposition)


# ── Ce qui reste à chercher ─────────────────────────────────────────────────────────────────────────
def a_chercher(fiches: Sequence[C.Fiche]) -> list[tuple[C.Fiche, int, C.Ingredient]]:
    """Les grandeurs « à chercher » des décompositions gardées, dans l'ordre des fiches puis des grandeurs."""
    out = []
    for f in fiches:
        m = f.modelisation
        if m is None:
            continue
        out += [(f, i, x) for i, x in enumerate(m.ingredients) if x.sort == C.A_CHERCHER]
    return out


def mots_de_la_duree(classeur: m7.Classeur, ligne: Cle, r: Mapping[str, Any]) -> str:
    """Q8 : les mots d'une durée ajoutée par le code — le nom de la ligne (ce qu'elle vend), puis les termes du
    référentiel ; les signes qui ne sont ni lettre ni chiffre tombent."""
    nom = re.sub(r"[^\w\s'+-]", " ", D._nom(classeur, ligne))
    return " ".join(f"{nom} {r['grandeurs']['duree']['termes']}".split())


def _sujet(classeur: m7.Classeur, f: C.Fiche, x: C.Ingredient, r: Mapping[str, Any]) -> tuple[str, str]:
    if x.complete_par_le_code and not x.au_dehors:
        return mots_de_la_duree(classeur, tuple(f.ligne), r), C.ORIGINE_DUREE
    return x.au_dehors, C.ORIGINE_PROPOSITION


def courses_au_dehors(classeur: m7.Classeur, fiches: Sequence[C.Fiche], *, le: str,
                      ref: Mapping[str, Any] | None = None) -> tuple[C.Course, ...]:
    """Une course par phrase distincte, pour chaque grandeur encore à chercher (une durée déjà cherchée au dossier
    comprise). Une phrase que la collecte refuserait est nommée dans la course, jamais envoyée."""
    r = coeur._ref(ref)
    genre = str(r["approche"]["genre_au_dehors"])
    depuis = DH.depuis(le, int(r["dehors"]["anciennete_mois"]))
    mots_max = m2.sujet_mots_max(genre)
    par: dict[str, dict[str, Any]] = {}
    for f, i, x in a_chercher(fiches):
        sujet, origine = _sujet(classeur, f, x, r)
        g = par.setdefault(sujet, {"refs": [], "origine": origine, "ecartee": DH.motif_sujet(sujet, mots_max)})
        g["refs"].append((tuple(f.ligne), f.variable, i))
    return tuple(C.Course(lieu=C.DEHORS, genre=genre, sujet=s, depuis=depuis, origine=g["origine"],
                          grandeurs=tuple(g["refs"]), ecartee=g["ecartee"]) for s, g in par.items())


# ── La vérification d'une grandeur lue ──────────────────────────────────────────────────────────────
def _rangeur_du_dossier() -> Callable[[C.DocumentMontre, str, str, str], tuple[str, str, str] | str]:
    """Au dossier, la source est la société, sauf un cabinet nommé dans la phrase (alors cité, daté)."""
    def ranger(doc: C.DocumentMontre, phrase: str, cabinet: str, date_: str) -> tuple[str, str, str] | str:
        cab = " ".join(str(cabinet or "").split())
        if not any(ch.isalpha() for ch in cab) or DH._plat(cab) not in DH._plat(phrase):
            return C.SOCIETE, "", doc.publie_le     # le document est celui de la société : elle en répond
        return C.CABINET_CITE, cab, str(date_ or "").strip() or doc.publie_le
    return ranger


def _sans_dimension(unite: str, r: Mapping[str, Any]) -> bool:
    u = M._unite(unite, r)
    return u is not None and not u[0]


def _combiner(cands: Sequence[tuple[float, C.Piece]], r: Mapping[str, Any]) -> tuple[float, float, float, str]:
    """Q9 : une source → l'écart de son rang ; plusieurs → bas la plus basse, haut la plus haute, central la mieux
    rangée (à rang égal, la plus récente)."""
    ordre = list(r["grandeurs"]["rang_prefere"])
    if len(cands) == 1:
        v, p = cands[0]
        e = r["dossier"]["ecart_d_un_chiffre_seul"][p.rang]
        return (v * (1 - float(e["bas"])), v, v * (1 + float(e["haut"])),
                f"chiffre seul : − {100 * float(e['bas']):g} % / + {100 * float(e['haut']):g} % (source {p.rang})")
    meilleur = sorted(cands, key=lambda c: (ordre.index(c[1].rang), _neg_date(c[1].date)))[0]
    vs = [c[0] for c in cands]
    qui = meilleur[1].cabinet or meilleur[1].rang
    return min(vs), meilleur[0], max(vs), f"{len(cands)} sources : bas et haut publiés, central de la mieux rangée ({qui})"


def _neg_date(d: str) -> tuple[int, ...]:
    chiffres = [int(x) for x in re.findall(r"\d+", d or "")][:3]
    return tuple(-x for x in chiffres) or (0,)


async def _grandeur(depot: Any, g: Mapping[str, Any], x: C.Ingredient, cmd: m7.Commande, *, classeur: m7.Classeur,
                    docs: Mapping[str, C.DocumentMontre], r: Mapping[str, Any], emetteur: str, auteur: str, le: str,
                    lieu: str, requete: str, rangeur: Any, tete: str) -> tuple[C.Ingredient, list[str], bool]:
    """Une grandeur de la réponse → (l'ingrédient mis à jour, les refus nommés, trouvée ?). Non trouvée : la grandeur
    garde son sort et porte la recherche faite (la suivante, ou l'introuvable, en tient compte)."""
    refus: list[str] = []
    unites = r["modelisation"]["unites"]
    u_ing = M._unite(x.unite, r)
    part = _sans_dimension(x.unite, r)
    reconduire = part and bool(r["grandeurs"]["sans_periode"]["parts_reconduites"])
    cands: dict[str, list[tuple[float, C.Piece]]] = {}
    lus: list[str] = []
    periodes = tuple(c for c in cmd.colonnes if c)   # une commande sans période porte la colonne ""
    for s in (g.get("sources") or ()) if str(g.get("sort") or "") == "trouvee" else ():
        if not isinstance(s, Mapping):
            refus.append(f"{tete} : source mal formée")
            continue
        ue = str(s.get("unite") or "").strip()
        ue = str(r["grandeurs"]["unites_ecrites"].get(ue, ue))   # un nom naturel d'une unité de la liste fermée
        u = M._unite(ue, r)
        if u is None:
            refus.append(f"{tete} : unité écrite hors de la liste {ue!r}")
            continue
        if u_ing is None or u[0] != u_ing[0]:
            refus.append(f"{tete} : unité écrite « {ue} » d'une autre dimension que « {x.unite} »")
            continue
        conversion = u[1] / u_ing[1]
        cabinet = str(s.get("cabinet") or "").strip()
        for v in s.get("valeurs") or ():
            if not isinstance(v, Mapping):
                refus.append(f"{tete} : valeur mal formée")
                continue
            col = str(v.get("colonne") or "")
            if col and col not in cmd.colonnes:
                refus.append(f"{tete} : colonne {col!r} non commandée ({', '.join(cmd.colonnes) or 'sans période'})")
                continue
            if not col and periodes and not reconduire:
                refus.append(f"{tete} : un montant sans colonne — il ne vaut que pour la période dont il parle")
                continue
            hors = D.periode_accordee(classeur, col, v.get("fin"), v.get("mois"), r)
            if hors:
                refus.append(f"{tete} · {col} : {hors}")
                continue
            dite = str(v.get("periode") or "").strip()
            if v.get("fin"):
                dite = f"{dite} (fin {str(v.get('fin'))[:10]}, {v.get('mois')} mois)".strip()
            c = await D._citation(depot, v.get("citation"), unite=ue if ue in r["dossier"]["unites_en_pourcent"] else "",
                                  docs=docs, r=r, emetteur=emetteur, auteur=auteur, le=le, periode=dite, rang="",
                                  cabinet=cabinet, date_du_cabinet=str(s.get("date_du_cabinet") or "").strip(),
                                  rangeur=rangeur)
            if isinstance(c, str):
                refus.append(f"{tete} · {col or 'sans période'} : {c}")
                continue
            n, piece = c
            duree = r["grandeurs"]["mots_de_duree"].get(ue)
            if duree and not D._mots(piece.extrait) & set(duree):
                refus.append(f"{tete} · {col or 'sans période'} : la phrase citée ne dit pas « {ue} »")
                continue
            valeur = n * conversion
            if part and not 0 <= valeur <= 1:
                refus.append(f"{tete} · {col or 'sans période'} : part hors de [0, 1] ({valeur:g})")
                continue
            cands.setdefault(col, []).append((valeur, piece))
            lus.append(f"{col or 'sans période'} ← {piece.extrait[:80]}")
    valeurs, pieces, methodes = [], [], []
    for col, cs in cands.items():
        bas, central, haut, methode = _combiner(cs, r)
        valeurs.append(C.Valeur(colonne=col, bas=bas, central=central, haut=haut))
        if not col and periodes:
            methode += " ; part sans période, reconduite à toutes les colonnes"
        methodes.append(f"{col or 'sans période'} : {methode}")
        pieces += [p for _, p in cs if p not in pieces]
    if valeurs:
        rf = C.RechercheFaite(lieu=lieu, requete=requete, rendu="cité : " + " ; ".join(lus))
        return replace(x, sort=C.TROUVEE, valeurs=tuple(valeurs), pieces=tuple(pieces),
                       recherches=x.recherches + (rf,), methode=" ; ".join(methodes)), refus, True
    ou = []
    for y in g.get("recherches") or ():
        if isinstance(y, Mapping) and str(y.get("ou") or "").strip():
            ou.append(f"{y.get('ou')} : {str(y.get('cherche') or '').strip()} → {str(y.get('trouve') or 'rien').strip()}")
    rendu = ("rien de retenu" + (" — " + " ; ".join(ou) if ou else " (la lecture n'a pas dit où elle a cherché)")
             + (" ; refus : " + " | ".join(refus) if refus else ""))
    return replace(x, recherches=x.recherches + (C.RechercheFaite(lieu=lieu, requete=requete, rendu=rendu[:900]),)), \
        refus, False


# ── La lecture ──────────────────────────────────────────────────────────────────────────────────────
def _question(classeur: m7.Classeur, f: C.Fiche, cmd: m7.Commande, gs: Mapping[str, C.Ingredient],
              r: Mapping[str, Any]) -> dict[str, Any]:
    lib = m7.referentiel()["variables"].get(f.variable, {}).get("libelle", f.variable)
    return {
        "hypothese": f"{D._nom(classeur, tuple(f.ligne))} · {lib}",
        "decomposition": f.modelisation.motif if f.modelisation is not None else "",
        "unites": list(r["modelisation"]["unites"]),
        "grandeurs": [{"id": gid, "nom": x.nom, "perimetre": x.perimetre, "unite_de_calcul": x.unite,
                       "publieur_attendu": x.publieur,
                       "periodes": [{"colonne": c, "periode": D._periode(classeur, c)} for c in cmd.colonnes]
                       or [{"colonne": "", "periode": D._periode(classeur, "")}]}
                      for gid, x in gs.items()],
    }


async def _lire(depot: Any, classeur: m7.Classeur, groupes: Sequence[tuple[C.Fiche, Sequence[int]]], *,
                modele: Any, contexte: Callable[[C.Fiche], tuple[C.Chemise, str]], lieu: str,
                requetes: Mapping[Ref, str], rangeur: Any, r: Mapping[str, Any], le: str, auteur: str,
                plafond: float) -> tuple[dict[Ref, tuple[C.Ingredient, bool]], list[str], list[tuple[Ref, str]],
                                         list[C.Appel], float]:
    """Une lecture par décomposition (ses grandeurs à lire ensemble), sous le plafond. Rend, par grandeur, l'ingrédient
    mis à jour et s'il est trouvé ; les refus ; les non lues ; les appels ; la dépense."""
    gr = r["grandeurs"]
    commandes = {(tuple(c.ligne), c.variable): c for c in classeur.commande}
    out: dict[Ref, tuple[C.Ingredient, bool]] = {}
    refus: list[str] = []
    non_lues: list[tuple[Ref, str]] = []
    appels: list[C.Appel] = []
    depense = derniere = 0.0
    for f, indices in groupes:
        refs = [(tuple(f.ligne), f.variable, i) for i in indices]
        nom = f"{' × '.join(x for x in f.ligne if x)} · {f.variable}"
        cmd = commandes.get((tuple(f.ligne), f.variable))
        if cmd is None or f.modelisation is None:
            non_lues += [(k, "hors de la commande du classeur") for k in refs]
            continue
        if appels and depense + derniere > plafond:
            non_lues += [(k, f"plafond de {plafond:.2f} $ : {depense:.4f} $ dépensés, la dernière lecture a coûté "
                             f"{derniere:.4f} $") for k in refs]
            continue
        ch, debut = contexte(f)
        docs = {x.id: x for x in ch.documents}
        gs = {f"G{n}": f.modelisation.ingredients[i] for n, i in enumerate(indices, 1)}
        message = debut + "\n\nGRANDEURS À CHERCHER\n" + json.dumps(_question(classeur, f, cmd, gs, r),
                                                                     ensure_ascii=False, indent=1)
        try:
            objet, dep = await modele.completer(modele=str(r["dossier"]["modele"]), consigne=str(gr["systeme"]),
                                                message=message, temperature=float(r["dossier"]["temperature"]),
                                                max_jetons=int(gr["max_jetons"]))
        except Exception as exc:   # un échec est nommé ; sa dépense, s'il en porte une, est comptée
            cout = float(getattr(getattr(exc, "depense", None), "modeles_usd", 0.0) or 0.0)
            depense += cout
            derniere = cout
            appels.append(C.Appel(groupe=nom, hypotheses=len(refs), depense_usd=cout, issue=f"échec : {exc}"))
            non_lues += [(k, f"lecture en échec : {exc}") for k in refs]
            continue
        depense += dep.modeles_usd
        derniere = dep.modeles_usd
        rendues = objet.get("grandeurs") if isinstance(objet, Mapping) else None
        if not isinstance(rendues, list):
            appels.append(C.Appel(groupe=nom, hypotheses=len(refs), depense_usd=dep.modeles_usd,
                                  issue="réponse sans liste « grandeurs »"))
            non_lues += [(k, "réponse de la lecture sans liste « grandeurs »") for k in refs]
            continue
        vues: set[str] = set()
        trouvees = 0
        for g in rendues:
            gid = str(g.get("id", "")) if isinstance(g, Mapping) else ""
            if gid not in gs:
                refus.append(f"{nom} : grandeur inconnue {gid!r} dans la réponse")
                continue
            if gid in vues:
                refus.append(f"{nom} : {gid} rendue deux fois (la première est gardée)")
                continue
            vues.add(gid)
            i = indices[int(gid[1:]) - 1]
            k = (tuple(f.ligne), f.variable, i)
            x, rf, ok = await _grandeur(depot, g, gs[gid], cmd, classeur=classeur, docs=docs, r=r,
                                        emetteur=classeur.emetteur, auteur=auteur, le=le, lieu=lieu,
                                        requete=requetes[k], rangeur=rangeur, tete=f"{nom} › « {gs[gid].nom} »")
            refus += rf
            out[k] = (x, ok)
            trouvees += ok
        non_lues += [(refs[int(gid[1:]) - 1], "sans réponse de la lecture") for gid in gs if gid not in vues]
        appels.append(C.Appel(groupe=nom, hypotheses=len(refs), depense_usd=dep.modeles_usd,
                              issue=f"{trouvees}/{len(refs)} trouvées"))
    return out, refus, non_lues, appels, depense


def _consigne(r: Mapping[str, Any], lieu: str) -> str:
    gr = r["grandeurs"]
    return (str(gr["consigne"]).replace("{provenance}", str(gr["provenance"][lieu]))
            .replace("{jours_d_ecart}", str(r["dossier"]["periode"]["jours_d_ecart"])))


def _remplacer(fiches: Sequence[C.Fiche], maj: Mapping[Ref, C.Ingredient]) -> list[C.Fiche]:
    out = []
    for f in fiches:
        m = f.modelisation
        if m is None:
            out.append(f)
            continue
        ings = tuple(maj.get((tuple(f.ligne), f.variable, i), x) for i, x in enumerate(m.ingredients))
        out.append(replace(f, modelisation=replace(m, ingredients=ings)))
    return out


# ── Le contrôle des ordres de grandeur (module `ordres`) ─────────────────────────────────────────────
def _connue(classeur: m7.Classeur, fiches: Mapping[tuple[Cle, str], C.Fiche], ligne: Cle, variable: str,
            colonne: str) -> float | None:
    f = fiches.get((ligne, variable))
    if f is not None and f.sort in C.SORTS_AVEC_VALEUR:
        v = f.valeur(colonne)
        if v is not None:
            return v.central
    c = classeur.case(ligne, variable, colonne)
    return c.central if c is not None and c.central is not None else None


def _derniere_connue(classeur: m7.Classeur, fiches: Mapping[tuple[Cle, str], C.Fiche], ligne: Cle, variable: str
                     ) -> tuple[float, str] | None:
    """La valeur la plus récente connue d'une ligne (publiée au classeur, ou trouvée pendant le passage) et sa colonne ;
    pour un plancher, la plus grande des colonnes annuelles publiées les plus récentes."""
    publiees = {c.id: c for c in classeur.colonnes_publiees() if c.genre == m7.EXERCICE}
    cases = sorted((c for c in classeur.cases if c.ligne == ligne and c.variable == variable
                    and c.colonne in publiees and c.central is not None),
                   key=lambda c: publiees[c.colonne].fin or "", reverse=True)
    if cases:
        return cases[0].central, cases[0].colonne
    f = fiches.get((ligne, variable))
    if f is not None and f.sort in C.SORTS_AVEC_VALEUR and f.valeurs:
        v = max(f.valeurs, key=lambda v: v.central)
        return v.central, v.colonne
    return None


def bornes(classeur: m7.Classeur, fiches: Sequence[C.Fiche], f: C.Fiche, colonne: str, *,
           ref: Mapping[str, Any] | None = None) -> tuple[O.Borne, ...]:
    """Ce qu'on sait déjà de la ligne, pour l'hypothèse estimée `f` à cette colonne (référentiel `grandeurs.bornes`)."""
    r = coeur._ref(ref)
    par = {(tuple(x.ligne), x.variable): x for x in fiches}
    variables = m7.referentiel()["variables"]
    out = []
    for b in r["grandeurs"]["bornes"].get(f.variable, ()):
        lib = variables.get(b["variable"], {}).get("libelle", b["variable"])
        v = _connue(classeur, par, tuple(f.ligne), b["variable"], colonne) if colonne else None
        if v is not None:
            out.append(O.Borne(nom=f"{lib}, {colonne}", valeur=v, sens=b["sens"], ferme=bool(b["ferme"])))
            continue
        d = _derniere_connue(classeur, par, tuple(f.ligne), b["variable"])
        if d is not None:
            out.append(O.Borne(nom=f"{lib}, {d[1] or 'sans période'} (autre période : souple)",
                               valeur=d[0], sens=b["sens"], ferme=False))
    return tuple(out)


def controler(classeur: m7.Classeur, fiches: Sequence[C.Fiche], *, ref: Mapping[str, Any] | None = None
              ) -> tuple[list[C.Fiche], list[C.ControleDOrdre]]:
    """Chaque fiche estimée par décomposition posée contre ses bornes, colonne par colonne. Une colonne refusée perd sa
    valeur (nommée) ; une fiche sans plus aucune valeur redevient introuvable, le refus dans son motif."""
    r = coeur._ref(ref)
    out: list[C.Fiche] = []
    controles: list[C.ControleDOrdre] = []
    for f in fiches:
        if f.sort != C.ESTIMEE or f.methode != C.METHODE_MODELISATION:
            out.append(f)
            continue
        gardees, refusees = [], []
        for v in f.valeurs:
            vd = O.controler(f"{' × '.join(x for x in f.ligne if x)} · {f.variable} · {v.colonne or 'sans période'}",
                             v.bas, v.central, v.haut, bornes(classeur, fiches, f, v.colonne, ref=r))
            controles.append(C.ControleDOrdre(ligne=tuple(f.ligne), variable=f.variable, colonne=v.colonne,
                                              refus=vd.refus, signaux=vd.signaux, rapports=vd.rapports))
            (gardees if vd.tient else refusees).append((v, vd))
        if not refusees:
            out.append(f)
            continue
        motif = "ordre de grandeur refusé : " + " ; ".join(x for _, vd in refusees for x in vd.refus)
        if gardees:
            out.append(replace(f, valeurs=tuple(v for v, _ in gardees), motif=f"{f.motif} — {motif}"))
        else:
            out.append(replace(f, sort=C.INTROUVABLE, valeurs=(), motif=motif))
    return out, controles


# ── Le passage ──────────────────────────────────────────────────────────────────────────────────────
def _groupes(fiches: Sequence[C.Fiche], quelles: Callable[[C.Fiche, int, C.Ingredient], bool]
             ) -> list[tuple[C.Fiche, list[int]]]:
    par: dict[tuple[Cle, str], tuple[C.Fiche, list[int]]] = {}
    for f, i, x in a_chercher(fiches):
        if quelles(f, i, x):
            par.setdefault((tuple(f.ligne), f.variable), (f, []))[1].append(i)
    return list(par.values())


def _plafond(r: Mapping[str, Any], plafond_usd: float | None) -> float:
    return float(r["perimetre"]["plafond_dollars_par_passage"]) if plafond_usd is None else float(plafond_usd)


async def lire_au_dossier(depot: Any, classeur: m7.Classeur, approche: C.Approche, chemise_: C.Chemise, *,
                          modele: Any, le: str, auteur: str, raison_sociale: str, plafond_usd: float | None = None,
                          ref: Mapping[str, Any] | None = None) -> C.GrandeursAuDossier:
    """I6 : toute grandeur à chercher se lit d'abord au dossier de la société (débrayable)."""
    r = coeur._ref(ref)
    if not r["grandeurs"]["au_dossier_d_abord"] or not chemise_.documents:
        return C.GrandeursAuDossier(approche=approche, refus=(), non_lues=(), appels=(), depense_usd=0.0)
    gp = _groupes(approche.fiches, lambda f, i, x: True)
    req = {(tuple(f.ligne), f.variable, i): f"dossier « {f.modelisation.ingredients[i].nom} »"
           for f, idx in gp for i in idx}
    debut = f"SOCIÉTÉ : {raison_sociale}\n\n{chemise_.texte}\n\n{_consigne(r, C.DOSSIER)}"
    lus, refus, non_lues, appels, depense = await _lire(
        depot, classeur, gp, modele=modele, contexte=lambda f: (chemise_, debut), lieu=C.DOSSIER, requetes=req,
        rangeur=_rangeur_du_dossier(), r=r, le=le, auteur=auteur, plafond=_plafond(r, plafond_usd))
    fiches = _remplacer(approche.fiches, {k: x for k, (x, _) in lus.items()})
    return C.GrandeursAuDossier(approche=replace(approche, fiches=tuple(fiches)), refus=tuple(refus),
                                non_lues=tuple(non_lues), appels=tuple(appels), depense_usd=depense)


async def lire(depot: Any, classeur: m7.Classeur, approche: C.Approche, recueil: m2.Recueil,
               courses: Sequence[C.Course], *, modele: Any, le: str, auteur: str, raison_sociale: str,
               fiche_emetteur: Any = None, plafond_usd: float | None = None,
               ref: Mapping[str, Any] | None = None) -> C.LectureDesGrandeurs:
    """Le passage d'un lot 4b-4, après le dossier : (1) par décomposition, la chemise de SES documents (Q13) ; (2) la
    lecture des grandeurs encore à chercher ; (3) celles sans rien de retenu deviennent introuvables, recherches
    nommées ; (4) le calcul par `modelisation` ; (5) le contrôle des ordres de grandeur."""
    r = coeur._ref(ref)
    emetteur = classeur.emetteur
    fiches = list(approche.fiches)
    reponses = DH._reponses(recueil)
    en_cours = {x.cle for x in recueil.en_cours}
    course_de: dict[Ref, C.Course] = {k: c for c in courses for k in c.grandeurs}
    req = {k: f"{c.genre} « {c.sujet} » depuis le {c.depuis} ({c.origine})" for k, c in course_de.items()}
    # (1) Une chemise par décomposition : les documents de ses courses, et eux seuls.
    vus_de: dict[Ref, tuple[str, ...]] = {}
    chemises: dict[tuple[Cle, str], C.Chemise] = {}
    for f, indices in _groupes(fiches, lambda f, i, x: True):
        refs = [(tuple(f.ligne), f.variable, i) for i in indices]
        siennes = list(dict.fromkeys(course_de[k] for k in refs if k in course_de and not course_de[k].ecartee))
        ch, montres = await DH.chemise(depot, siennes, recueil, emetteur=emetteur, fiche_emetteur=fiche_emetteur, ref=r)
        chemises[(tuple(f.ligne), f.variable)] = ch
        for k in refs:
            c = course_de.get(k)
            vus_de[k] = () if c is None or c.ecartee else montres.get(c.demande(emetteur).cle, ())
    # (2) Toutes les grandeurs d'une décomposition se cherchent dans tous ses documents.
    gp = _groupes(fiches, lambda f, i, x: bool(chemises[(tuple(f.ligne), f.variable)].documents)
                  and (tuple(f.ligne), f.variable, i) in course_de)

    def contexte(f: C.Fiche) -> tuple[C.Chemise, str]:
        ch = chemises[(tuple(f.ligne), f.variable)]
        return ch, f"SOCIÉTÉ : {raison_sociale}\n\n{ch.texte}\n\n{_consigne(r, C.DEHORS)}"

    lus, refus, non_lues, appels, depense = await _lire(
        depot, classeur, gp, modele=modele, contexte=contexte, lieu=C.DEHORS, requetes=req,
        rangeur=DH.rangeur(fiche_emetteur, r), r=r, le=le, auteur=auteur, plafond=_plafond(r, plafond_usd))
    fiches = _remplacer(fiches, {k: x for k, (x, _) in lus.items()})
    lues_au_dehors = set(lus)
    # (3) Ce qui reste : introuvable, recherches nommées (une course jamais lue dit pourquoi).
    motif_non_lue = dict(non_lues)

    def de_sa_course(c: C.Course) -> str:
        if c.ecartee:
            return f"non envoyée : {c.ecartee}"
        cle = c.demande(emetteur).cle
        return DH._rendu(C.DemandeAuDehors(genre=c.genre, sujet=c.sujet, depuis=c.depuis, hypotheses=(),
                                           origine=c.origine), reponses.get(cle), (), cle in en_cours)

    maj: dict[Ref, C.Ingredient] = {}
    for f, i, x in a_chercher(fiches):
        k = (tuple(f.ligne), f.variable, i)
        rfs = x.recherches
        c = course_de.get(k)
        if k not in lues_au_dehors:
            if c is None:
                rendu, requete = "aucune course au dehors", "dehors"
            elif k in motif_non_lue:
                rendu, requete = f"non lue : {motif_non_lue[k]}", req[k]
            else:
                rendu, requete = de_sa_course(c), req[k]
            rfs = rfs + (C.RechercheFaite(lieu=C.DEHORS, requete=requete, rendu=rendu),)
        elif c is not None and not vus_de.get(k):
            # Lue dans les documents rapportés pour les autres grandeurs : sa propre course n'a rien donné, dit aussi.
            rfs = rfs[:-1] + (C.RechercheFaite(lieu=C.DEHORS, requete=req[k], rendu=de_sa_course(c)),
                              replace(rfs[-1], requete="les documents des autres grandeurs de la décomposition"))
        maj[k] = replace(x, sort=C.INTROUVABLE, recherches=rfs,
                         motif="introuvable au dossier et au dehors : à modéliser un étage plus bas, ou classe de "
                               "référence à la profondeur maximale (lot 4b-4b)")
    fiches = _remplacer(fiches, maj)
    # (4) Le calcul, rejoué par le code ; (5) le contrôle des ordres de grandeur.
    calculees = [M.modeliser(f, f.modelisation, classeur, ref=r) if f.modelisation is not None else f for f in fiches]
    controlees, controles = controler(classeur, calculees, ref=r)
    lues = tuple(C.GrandeurLue(ligne=tuple(f.ligne), variable=f.variable, nom=x.nom, unite=x.unite,
                               complete_par_le_code=x.complete_par_le_code, sort=x.sort,
                               sujet=course_de[(tuple(f.ligne), f.variable, i)].sujet
                               if (tuple(f.ligne), f.variable, i) in course_de else "",
                               documents=len(vus_de.get((tuple(f.ligne), f.variable, i), ())),
                               recherches=x.recherches, valeurs=x.valeurs, pieces=x.pieces, methode=x.methode)
                 for f in fiches if f.modelisation is not None for i, x in enumerate(f.modelisation.ingredients))
    return C.LectureDesGrandeurs(emetteur=emetteur, courses=tuple(courses),
                                 chemises=tuple((l, v, ch) for (l, v), ch in chemises.items()), fiches=tuple(controlees),
                                 grandeurs=lues, controles=tuple(controles), refus=tuple(refus),
                                 non_lues=tuple(non_lues), appels=tuple(appels), depense_usd=depense,
                                 version_referentiel=str(r["version"]))
