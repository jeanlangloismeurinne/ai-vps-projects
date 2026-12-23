"""M8 lot 4 — approcher ce qu'on ne trouve pas (arbitrages du 2026-12-22 après le lot 3) : pur, sans base, sans
réseau, sans modèle.

*Ce que ferait un vrai fonds* : une grandeur introuvable se reconstruit à partir de grandeurs que quelqu'un publie
(un produit d'ingrédients dont les unités se composent jusqu'à la sienne) ; chaque ingrédient introuvable peut à son
tour être reconstruit, jusqu'à une profondeur bornée ; au-delà, il s'estime sur une classe de cas comparables. Un
chiffre publié pour plusieurs lignes réunies se découpe par une clé sourcée, d'une seule source par rôle. Sans
consensus publié, le fonds reconstitue le sien à partir des prévisions de courtiers nommés. Une ligne dont la méthode
demande ce que personne ne publie prend une autre méthode du catalogue de M7, par son geste.

Le modèle propose (lot 4b) ; ce fichier vérifie et calcule. Rien n'y est propre à une société ni à un secteur : les
unités, la profondeur, les rôles de la clé et les seuils sont au référentiel (`modelisation`,
`consensus_reconstitue`). Seul `contrat.py` est lu du dehors.
"""
from __future__ import annotations

import math
import unicodedata
from dataclasses import replace
from datetime import date
from typing import Any, Mapping, Sequence

from app.modules.classeur import contrat as m7
from app.modules.recherche import contrat as C
from app.modules.recherche.coeur import _ref

Cle = tuple[str, str]


# ── Les dimensions ──────────────────────────────────────────────────────────────────────────────────

def _somme(dims: Sequence[Mapping[str, int]]) -> dict[str, int]:
    out: dict[str, int] = {}
    for d in dims:
        for k, e in d.items():
            out[k] = out.get(k, 0) + int(e)
    return {k: e for k, e in out.items() if e}


def _ecart(obtenue: Mapping[str, int], cible: Mapping[str, int], r: Mapping[str, Any]) -> str:
    """Lot 4b-3 : le facteur qui manque, nommé dans la liste fermée des unités (le renvoi devient actionnable : un flux
    par an × un prix par an laisse « an » manquant — une durée)."""
    manque = _somme([cible, {k: -e for k, e in obtenue.items()}])
    unites = r["modelisation"]["unites"]
    def noms(dim: Mapping[str, int]) -> list[str]:
        return [f"« {u} »" for u, x in unites.items() if _somme([x["dimension"]]) == dict(dim)]
    if not manque:
        return ""
    # Seulement ce qui manque, et seulement quand une unité le comble : « de trop » suggérait de retirer le flux
    # de la population (mesuré sur RVMD), un indice faux est pire que pas d'indice.
    return " ; il manque un facteur en " + " ou ".join(noms(manque)) if noms(manque) else ""


def completer_duree(ingredients: Sequence[C.Ingredient], cible: Mapping[str, int], r: Mapping[str, Any],
                    au_dehors: str = "") -> tuple[C.Ingredient, ...]:
    """Lot 4b-3bis — les présents = les arrivées par an × la durée de présence : une décomposition qui multiplie un
    flux (un compte de `populations` par an) par un prix par période laisse exactement une durée manquante ; le code
    l'ajoute, nommée d'après le flux, « à chercher » (ses mots se formulent à la recherche). Seulement dans ce cas
    strict (toutes unités connues, manque exactement an¹, un seul flux, aucune durée déjà là — celle ajoutée comprise ; la durée
    ajoutée ne compte pas dans le plafond) ;
    sinon la décomposition est rendue telle quelle et les unités la refusent."""
    mr = r["modelisation"]
    dc = mr["duree_completee"]
    us = [_unite(i.unite, r) for i in ingredients]
    if any(u is None for u in us):
        return tuple(ingredients)
    dims = [u[0] for u in us]
    if _somme([cible, {k: -e for k, e in _somme(dims).items()}]) != {"an": 1} or any(d == {"an": 1} for d in dims):
        return tuple(ingredients)
    pops = set(mr["populations"])
    flux = [i for i, d in zip(ingredients, dims)
            if d.get("an") == -1 and any(d.get(p) == 1 for p in pops) and set(d) <= pops | {"an"}]
    if len(flux) != 1:
        return tuple(ingredients)
    f = flux[0]
    duree = C.Ingredient(nom=dc["nom"].format(flux=f.nom), unite=dc["unite"], sort=C.A_CHERCHER,
                         perimetre=f.perimetre, correspond_a="aucune", complete_par_le_code=True,
                         au_dehors=au_dehors)   # Q14 : les mots donnés par la proposition ("" : ceux du code)
    k = list(ingredients).index(f) + 1
    return (*ingredients[:k], duree, *ingredients[k:])


def dimension_de_variable(variable: str, r: Mapping[str, Any]) -> dict[str, int] | None:
    """La dimension d'une variable du classeur : celle de M7, sinon celle que M8 lui donne ; aucune → elle ne se
    modélise pas par un produit (une année, une croissance : elle s'estime)."""
    v = m7.referentiel()["variables"].get(variable, {})
    if v.get("dimension") is not None:
        return _somme([v["dimension"]])
    d = r["modelisation"]["dimension_des_variables"].get(variable)
    return None if d is None else _somme([d])


def _unite(unite: str, r: Mapping[str, Any]) -> tuple[dict[str, int], float] | None:
    u = r["modelisation"]["unites"].get(unite)
    return None if u is None else (_somme([u["dimension"]]), float(u["facteur"]))


# ── La modélisation ─────────────────────────────────────────────────────────────────────────────────

def _evaluer(m: C.Modelisation, cible: dict[str, int], colonnes: Sequence[str], profondeur: int,
             r: Mapping[str, Any]) -> C.Evaluation:
    mr = r["modelisation"]
    pmax = int(mr["profondeur_max"])
    signaux: list[str] = []
    manques: list[str] = []
    pieces: list[C.Piece] = []
    recherches: list[C.RechercheFaite] = []
    ou = f"« {m.cible} »"
    if profondeur > pmax:
        return C.Evaluation((), (), (), (f"{ou} : modélisée au-delà de la profondeur {pmax}",),
                            (f"{ou} : profondeur dépassée",), profondeur)
    if not m.motif.strip():
        signaux.append(f"{ou} : modélisation sans motif")
    if len(m.ingredients) < int(mr["ingredients_min"]):
        signaux.append(f"{ou} : une modélisation décompose en au moins {mr['ingredients_min']} ingrédients")
    proposes = [i for i in m.ingredients if not i.complete_par_le_code]
    if len(proposes) > int(mr["ingredients_max"]):
        # Lot 4b-3 : au-delà, la décomposition multiplie les incertitudes plus qu'elle ne les réduit. Lot 4b-3ter : le
        # plafond borne ce que la proposition apporte ; la durée ajoutée par le code n'y compte pas.
        signaux.append(f"{ou} : une modélisation décompose en au plus {mr['ingredients_max']} ingrédients "
                       f"({len(proposes)} proposés)")
    if len(m.ingredients) - len(proposes) > 1:
        signaux.append(f"{ou} : une seule durée s'ajoute par le code ({len(m.ingredients) - len(proposes)} portées)")
    noms = [_plat(i.nom) for i in m.ingredients]
    if len(set(noms)) != len(noms):
        signaux.append(f"{ou} : ingrédient en double")
    dims: list[dict[str, int]] = []
    facteurs: list[float] = []
    par_ingredient: list[Mapping[str, C.Valeur] | None] = []
    for ing in m.ingredients:
        oi = f"{ou} › « {ing.nom} »"
        u = _unite(ing.unite, r)
        if u is None:
            signaux.append(f"{oi} : unité inconnue « {ing.unite} »")
            par_ingredient.append(None)
            continue
        if ing.complete_par_le_code and u[0] != {"an": 1}:
            # L'exemption de mots ne vaut que pour la durée que le code ajoute : jamais une porte dérobée.
            signaux.append(f"{oi} : « complétée par le code » n'est permis qu'à une durée")
        dims.append(u[0])
        facteurs.append(u[1])
        recherches += list(ing.recherches)
        if ing.sort not in C.SORTS_D_INGREDIENT:
            signaux.append(f"{oi} : sort inconnu « {ing.sort} »")
            par_ingredient.append(None)
            continue
        if (ing.sort == C.MODELISEE) != (ing.modelisation is not None):
            signaux.append(f"{oi} : « modélisée » et sa modélisation vont ensemble")
            par_ingredient.append(None)
            continue
        if ing.sort == C.A_CHERCHER:
            # Proposé, pas encore cherché (lot 4b) : un manque ; ses mots de recherche sont exigés.
            manques.append(f"{oi} : à chercher")
            if not ing.au_dehors.strip() and not ing.complete_par_le_code:
                signaux.append(f"{oi} : à chercher sans mots de recherche")
            if ing.valeurs or ing.pieces:
                signaux.append(f"{oi} : « à chercher » porte déjà une valeur ou une pièce")
            par_ingredient.append(None)
            continue
        if ing.sort == C.INTROUVABLE:
            manques.append(f"{oi} : introuvable — " + (
                "à modéliser" if profondeur < pmax else "profondeur maximale atteinte : estimation sur une classe de "
                                                        "référence attendue"))
            if not ing.recherches:
                signaux.append(f"{oi} : introuvable sans recherche nommée")
            par_ingredient.append(None)
            continue
        if ing.sort == C.MODELISEE:
            sous = _evaluer(ing.modelisation, u[0], colonnes, profondeur + 1, r)
            signaux += sous.signaux
            manques += sous.manques
            pieces += list(sous.pieces)
            recherches += list(sous.recherches)
            # La valeur d'un ingrédient modélisé est dans son unité : le facteur s'applique ensuite.
            par_ingredient.append({v.colonne: v for v in sous.valeurs} if not sous.manques else None)
            continue
        # Trouvé ou estimé : ses propres pièces et sa fourchette.
        if not ing.pieces:
            signaux.append(f"{oi} : " + ("valeur sans pièce" if ing.sort == C.TROUVEE else "estimation sans pièce"))
        if ing.sort == C.ESTIMEE:
            if not ing.methode.strip():
                signaux.append(f"{oi} : estimation sans méthode nommée")
            if profondeur < pmax and ing.methode == C.METHODE_CLASSE:
                signaux.append(f"{oi} : estimée sur une classe de référence avant la profondeur maximale "
                               f"(pouvait être modélisée)")
        for p in ing.pieces:
            if not p.document.strip() or not p.extrait.strip():
                signaux.append(f"{oi} : pièce sans document ou sans extrait cité")
        pieces += list(ing.pieces)
        vals: dict[str, C.Valeur] = {}
        for v in ing.valeurs:
            trio = (v.bas, v.central, v.haut)
            if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in trio):
                signaux.append(f"{oi} : valeur non finie")
                continue
            if not v.bas <= v.central <= v.haut:
                signaux.append(f"{oi} : fourchette inversée ({v.colonne or 'sans période'})")
            if not u[0] and not (0 <= v.bas and v.haut <= 1):
                # Lot 4b-3 : une grandeur sans dimension est une part ; hors de [0, 1], elle est fausse.
                signaux.append(f"{oi} : part hors de [0, 1] ({v.colonne or 'sans période'})")
            vals[v.colonne] = v
        if not vals:
            manques.append(f"{oi} : aucune valeur")
            par_ingredient.append(None)
            continue
        par_ingredient.append(vals)

    if len(dims) != len(m.ingredients):
        manques.append(f"{ou} : une unité inconnue empêche le calcul")
    elif _somme(dims) != cible:
        signaux.append(f"{ou} : les unités ne se composent pas — {_somme(dims) or 'sans dimension'} ≠ "
                       f"{cible or 'sans dimension'}" + _ecart(_somme(dims), cible, r)
                       + " [" + " × ".join(i.unite for i in m.ingredients) + "]")
        manques.append(f"{ou} : unités incompatibles, aucune valeur calculée")
    valeurs: list[C.Valeur] = []
    trous: list[str] = []
    if not manques and all(x is not None for x in par_ingredient) and len(facteurs) == len(m.ingredients):
        for col in (colonnes or ("",)):
            trio = [1.0, 1.0, 1.0]
            ok = True
            for ing, vals, f in zip(m.ingredients, par_ingredient, facteurs):
                v = vals.get(col) or vals.get("")
                if v is None:
                    # Lot 4b-4 (Q9, 2026-12-23) : une colonne qu'un ingrédient ne couvre pas reste vide, nommée ; les
                    # colonnes couvertes gardent leur valeur (avant : toute la modélisation tombait).
                    trous.append(f"{ou} › « {ing.nom} » : pas de valeur pour {col or 'sans période'}")
                    ok = False
                    break
                trio = [trio[0] * v.bas * f, trio[1] * v.central * f, trio[2] * v.haut * f]
            if ok:
                lo, mi, hi = sorted(trio) if trio[0] > trio[2] else trio
                valeurs.append(C.Valeur(colonne=col, bas=lo, central=mi, haut=hi))
        if not valeurs:
            manques += trous     # aucune colonne couverte : un manque
            trous = []
    return C.Evaluation(tuple(valeurs), tuple(pieces), tuple(recherches), tuple(signaux), tuple(manques), profondeur,
                        tuple(trous))


def evaluer(m: C.Modelisation, *, variable: str, colonnes: Sequence[str],
            ref: Mapping[str, Any] | None = None) -> C.Evaluation:
    r = _ref(ref)
    cible = dimension_de_variable(variable, r)
    if cible is None:
        return C.Evaluation((), (), (), (f"« {variable} » n'a pas de dimension : elle s'estime, elle ne se modélise "
                                         f"pas par un produit",), (f"« {variable} » non modélisable",), 1)
    return _evaluer(m, cible, tuple(colonnes), 1, r)


def _commande_de(classeur: m7.Classeur, ligne: Cle, variable: str) -> m7.Commande | None:
    return next((c for c in classeur.commande if tuple(c.ligne) == tuple(ligne) and c.variable == variable), None)


def modeliser(fiche: C.Fiche, m: C.Modelisation, classeur: m7.Classeur, *,
              ref: Mapping[str, Any] | None = None) -> C.Fiche:
    r = _ref(ref)
    cmd = _commande_de(classeur, fiche.ligne, fiche.variable)
    colonnes = tuple(cmd.colonnes) if cmd is not None else ()
    ev = evaluer(m, variable=fiche.variable, colonnes=colonnes, ref=r)
    recherches = fiche.recherches + tuple(x for x in ev.recherches if x not in fiche.recherches)
    if ev.manques or not ev.valeurs:
        return replace(fiche, sort=C.INTROUVABLE, valeurs=(), modelisation=m, recherches=recherches,
                       motif="; ".join(ev.manques + ev.signaux))
    motif = m.motif + (" — colonnes sans valeur : " + " ; ".join(ev.trous) if ev.trous else "")
    return replace(fiche, sort=C.ESTIMEE, valeurs=ev.valeurs, pieces=ev.pieces, methode=C.METHODE_MODELISATION,
                   modelisation=m, recherches=recherches, motif=motif)


def signaux_de_modelisation(fiche: C.Fiche, classeur: m7.Classeur, r: Mapping[str, Any]) -> tuple[str, ...]:
    """Lu par `coeur.verifier` : les signaux d'une fiche portant une modélisation (rejoués, jamais crus)."""
    if fiche.modelisation is None:
        return ()
    cmd = _commande_de(classeur, fiche.ligne, fiche.variable)
    ev = evaluer(fiche.modelisation, variable=fiche.variable, colonnes=tuple(cmd.colonnes) if cmd else (), ref=r)
    out = list(ev.signaux)
    if fiche.sort == C.ESTIMEE:
        if ev.manques:
            out.append("estimée alors que sa modélisation a des manques")
        elif {v.colonne: (v.bas, v.central, v.haut) for v in fiche.valeurs} != {
                v.colonne: (v.bas, v.central, v.haut) for v in ev.valeurs}:
            out.append("valeurs différentes de celles que le code calcule depuis la modélisation")
    return tuple(out)


# ── La classe de référence ──────────────────────────────────────────────────────────────────────────

def _quantile(xs: Sequence[float], q: float) -> float:
    s = sorted(xs)
    pos = q * (len(s) - 1)
    i = int(math.floor(pos))
    j = min(i + 1, len(s) - 1)
    return s[i] + (s[j] - s[i]) * (pos - i)


def classe_de_reference(nom: str, unite: str, observations: Sequence[C.Observation], *,
                        ref: Mapping[str, Any] | None = None) -> C.Ingredient:
    r = _ref(ref)
    cr = r["modelisation"]["classe_de_reference"]
    gardees: dict[str, C.Observation] = {}
    for o in observations:
        if o.nom.strip() and math.isfinite(o.valeur) and o.piece.document.strip() and o.piece.extrait.strip():
            gardees.setdefault(_plat(o.nom), o)
    n = len(gardees)
    if n < int(cr["cas_min"]):
        return C.Ingredient(nom=nom, unite=unite, sort=C.INTROUVABLE,
                            recherches=(C.RechercheFaite(lieu=C.DEHORS, requete=f"cas comparables : {nom}",
                                                         rendu=f"{n} cas sourcés, {cr['cas_min']} attendus"),),
                            motif=f"classe de référence trop petite ({n} cas sourcés < {cr['cas_min']})")
    xs = [o.valeur for o in gardees.values()]
    qb, qc, qh = (float(q) for q in cr["quantiles"])
    return C.Ingredient(nom=nom, unite=unite, sort=C.ESTIMEE,
                        valeurs=(C.Valeur(colonne="", bas=_quantile(xs, qb), central=_quantile(xs, qc),
                                          haut=_quantile(xs, qh)),),
                        pieces=tuple(o.piece for o in gardees.values()), methode=C.METHODE_CLASSE,
                        motif=f"classe de référence : {n} cas ({', '.join(o.nom for o in gardees.values())})")


# ── La clé de répartition ───────────────────────────────────────────────────────────────────────────

def _plat(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return " ".join("".join(ch for ch in s if not unicodedata.combining(ch)).lower().split())


def _role_complet(role: str, parts: Sequence[C.PartDeCle]) -> str:
    """Vide si le rôle est utilisable pour toutes les lignes (valeur centrale > 0, même unité, une seule source) ;
    sinon pourquoi pas."""
    facteurs = [p.facteur(role) for p in parts]
    if any(f is None for f in facteurs):
        return "absent pour " + ", ".join(p.ligne[1] for p, f in zip(parts, facteurs) if f is None)
    for p, f in zip(parts, facteurs):
        v = f.valeur("")
        if f.sort not in C.SORTS_AVEC_VALEUR or v is None or not (math.isfinite(v.central) and v.central > 0):
            return f"sans valeur positive pour {p.ligne[1]}"
        if not f.pieces:
            return f"sans pièce pour {p.ligne[1]}"
    if len({f.unite for f in facteurs}) != 1:
        return "unités différentes d'une ligne à l'autre"
    sources = {tuple(sorted({x.document for x in f.pieces})) for f in facteurs}
    if len(sources) != 1:
        return "sources différentes d'une ligne à l'autre (une clé se lit chez une seule source)"
    return ""


def repartir(reuni: C.ChiffreReuni, parts: Sequence[C.PartDeCle], classeur: m7.Classeur, *,
             ref: Mapping[str, Any] | None = None) -> C.Repartition:
    r = _ref(ref)
    rr = r["modelisation"]["repartition"]
    signaux: list[str] = []

    def sans(motif: str) -> C.Repartition:
        return C.Repartition(reuni=reuni, roles=(), cle=(), fiches=(), signaux=tuple(signaux + [motif]), repere=True)

    lignes = [tuple(x) for x in reuni.lignes]
    if len(lignes) < 2 or len(set(lignes)) != len(lignes):
        return sans("un chiffre réuni couvre au moins deux lignes distinctes")
    if not reuni.pieces or not reuni.valeurs:
        return sans("chiffre réuni sans valeur ou sans pièce")
    for lg in lignes:
        if _commande_de(classeur, lg, reuni.variable) is None:
            return sans(f"{lg} × {reuni.variable} n'est pas demandée par le classeur")
    if sorted(tuple(p.ligne) for p in parts) != sorted(lignes):
        return sans("la clé ne porte pas exactement les lignes du chiffre réuni")
    roles = list(rr["roles"])
    parts_par_ligne = {tuple(p.ligne): p for p in parts}
    ordre = [parts_par_ligne[lg] for lg in lignes]
    pourquoi = _role_complet(roles[0], ordre)
    if pourquoi:
        return sans(f"clé incomplète ({roles[0]} : {pourquoi}) : pas de découpage, le chiffre réuni reste un repère "
                    f"sur la somme des lignes")
    retenus = [roles[0]]
    for role in roles[1:]:
        if not rr["raffinement"]:
            break
        pq = _role_complet(role, ordre)
        if pq:
            signaux.append(f"raffinement « {role} » non pris ({pq}) : clé par {' × '.join(retenus)}")
        else:
            retenus.append(role)
    poids = []
    for p in ordre:
        w = 1.0
        for role in retenus:
            w *= p.facteur(role).valeur("").central
        poids.append(w)
    total = sum(poids)
    cle = tuple((lg, w / total) for lg, w in zip(lignes, poids))
    pieces_cle = tuple(x for p in ordre for role in retenus for x in p.facteur(role).pieces)
    fiches = []
    for (lg, part), p in zip(cle, ordre):
        fiches.append(C.Fiche(
            ligne=lg, variable=reuni.variable, sort=C.ESTIMEE,
            valeurs=tuple(C.Valeur(colonne=v.colonne, bas=v.bas * part, central=v.central * part,
                                   haut=v.haut * part) for v in reuni.valeurs),
            pieces=tuple(reuni.pieces) + tuple(dict.fromkeys(pieces_cle)),
            recherches=tuple(x for role in retenus for x in p.facteur(role).recherches),
            methode=C.METHODE_CLE,
            motif=f"part {part:.1%} du chiffre réuni pour {len(lignes)} lignes, clé par {' × '.join(retenus)}"))
    return C.Repartition(reuni=reuni, roles=tuple(retenus), cle=cle, fiches=tuple(fiches), signaux=tuple(signaux),
                         repere=False)


# ── Le consensus reconstitué ────────────────────────────────────────────────────────────────────────

def _mois_entre(avant: str, apres: str) -> float:
    a, b = date.fromisoformat(avant[:10]), date.fromisoformat(apres[:10])
    return (b - a).days / (365.25 / 12)


def consensus_reconstitue(previsions: Sequence[C.PrevisionNommee], *, le: str,
                          ref: Mapping[str, Any] | None = None) -> C.ConsensusReconstitue:
    r = _ref(ref)
    cr = r["consensus_reconstitue"]
    nmin, mmax = int(cr["courtiers_min"]), float(cr["mois_max"])
    ecartees: list[tuple[C.PrevisionNommee, str]] = []
    gardees: dict[tuple[str, str], C.PrevisionNommee] = {}
    for p in previsions:
        if not p.courtier.strip():
            ecartees.append((p, "courtier non nommé"))
            continue
        if not p.piece.document.strip() or not p.piece.extrait.strip():
            ecartees.append((p, "sans pièce"))
            continue
        if not (isinstance(p.valeur, (int, float)) and math.isfinite(p.valeur)):
            ecartees.append((p, "valeur non finie"))
            continue
        try:
            age = _mois_entre(p.date, le)
        except ValueError:
            ecartees.append((p, "date illisible"))
            continue
        if age < 0:
            ecartees.append((p, "datée après le jour du passage"))
            continue
        if age > mmax:
            ecartees.append((p, f"publiée il y a plus de {cr['mois_max']} mois"))
            continue
        k = (p.colonne, _plat(p.courtier))
        if k in gardees:
            vieille, neuve = sorted((gardees[k], p), key=lambda x: x.date)
            ecartees.append((vieille, "une prévision plus récente du même courtier"))
            gardees[k] = neuve
        else:
            gardees[k] = p
    par_colonne: dict[str, list[C.PrevisionNommee]] = {}
    for (col, _), p in gardees.items():
        par_colonne.setdefault(col, []).append(p)
    valeurs, pieces, effectifs, seuls = [], [], [], []
    for col in sorted(par_colonne):
        ps = par_colonne[col]
        effectifs.append((col, len(ps)))
        if len(ps) < nmin:
            seuls += ps
            continue
        xs = [p.valeur for p in ps]
        valeurs.append(C.Valeur(colonne=col, bas=min(xs), central=sum(xs) / len(xs), haut=max(xs)))
        pieces += [p.piece for p in ps]
    fiche = None
    if valeurs:
        ligne = tuple(r["repere"]["ligne"])
        fiche = C.Fiche(ligne=ligne, variable="consensus_des_analystes", sort=C.ESTIMEE, valeurs=tuple(valeurs),
                        pieces=tuple(pieces), methode=C.METHODE_CONSENSUS,
                        recherches=(C.RechercheFaite(lieu=C.DEHORS, requete="prévisions de courtiers nommés",
                                                     rendu=f"{len(gardees)} prévisions retenues"),),
                        motif="consensus reconstitué (" + ", ".join(
                            f"{c} : {n} courtiers" for c, n in effectifs if n >= nmin) + ")")
    return C.ConsensusReconstitue(fiche=fiche, effectifs=tuple(effectifs), reperes_seuls=tuple(seuls),
                                  ecartees=tuple(ecartees))


# ── La méthode de rechange d'une ligne ──────────────────────────────────────────────────────────────

def rechange(classeur: m7.Classeur, ligne: Cle, methode: str, motif: str, fiches: Sequence[C.Fiche], *,
             ref: Mapping[str, Any] | None = None) -> C.Rechange:
    ligne = tuple(ligne)

    def refus(pourquoi: str) -> C.Rechange:
        return C.Rechange(ligne=ligne, methode=methode, motif=motif, geste=None, nouvelles=(), signaux=(),
                          refus=pourquoi)

    introuvables = {f.variable for f in fiches if tuple(f.ligne) == ligne and f.sort == C.INTROUVABLE}
    if not introuvables:
        return refus("aucune hypothèse introuvable sur la ligne : rien ne motive une autre méthode")
    rk = m7.referentiel()
    if len(motif.strip()) < int(rk["gestes"]["motif_min"]):
        return refus(f"motif trop court (au moins {rk['gestes']['motif_min']} caractères)")
    geste = m7.Geste(genre=m7.CHANGER_METHODE, ligne=ligne, motif=motif, methode=methode)
    retenu, sorts = m7.retenir(classeur, [geste])
    if not sorts or sorts[0].sort != m7.APPLIQUE:
        return refus(sorts[0].motif if sorts else "geste non rejoué")
    nouvelle = next(x for x in retenu.lignes if x.cle == ligne).methode
    moteurs = set(nouvelle.moteurs)
    if moteurs and moteurs <= introuvables:
        return refus(f"tous les moteurs de « {methode} » sont déjà introuvables")
    signaux = tuple(f"reprend « {v} », déjà introuvable" for v in sorted(moteurs & introuvables))
    nouvelles = tuple(c for c in retenu.commande if tuple(c.ligne) == ligne)
    return C.Rechange(ligne=ligne, methode=methode, motif=motif, geste=geste, nouvelles=nouvelles, signaux=signaux)
