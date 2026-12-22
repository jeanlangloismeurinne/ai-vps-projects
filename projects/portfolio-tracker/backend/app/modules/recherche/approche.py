"""M8 lots 4b-1 et 4b-2 — la proposition par le modèle : comment approcher ce que ni le dossier ni le dehors ne
rendent.

*Ce que ferait un vrai fonds* : devant une case vide au bout de la recherche, l'analyste sait d'abord ce qu'il en
fera (étape 0) : une part de coût se tire des derniers mois publiés, une probabilité de succès s'ancre sur des cas
comparables, un consensus se lit ou manque ; seule une grandeur qu'on peut reconstruire part en décomposition — un
produit de grandeurs publiées (une population × une part × une valeur par unité). Il propose ; le modélisateur
vérifie que les unités se composent ; les chiffres viennent ensuite, cherchés comme les autres. La méthode de la
ligne est fixée par le code selon son stade (M7) : la proposition ne la change pas (lot 4b-2).

- **Les suites** (`suites`, gratuit) : chaque hypothèse introuvable reçoit sa suite à la carte de publiabilité du
  référentiel (historique, comparables, repère, hors recherche) ; une grandeur absente de la carte se décompose ;
  sans dimension, elle s'estime sur des comparables ; carte coupée : tout se décompose (règle simple).
- **Les lignes à approcher** (`a_approcher`, gratuit) : les hypothèses qui se décomposent, par ligne, dans l'ordre de
  la commande.
- **Une proposition par ligne** (`approcher`), toutes avec le même début de message que la lecture du dossier (la
  chemise : servie depuis le cache), sous le plafond de dépense.
- **Le code vérifie** : une modélisation par ses unités (liste fermée, composées jusqu'à la grandeur : `modelisation.evaluer`), ses ingrédients distincts de la
  grandeur visée, des mots de recherche que la collecte accepterait. Chaque proposition fautive est refusée, nommée ;
  les autres sont gardées (#128) ; une méthode de rechange proposée est refusée. Aucun chiffre n'est demandé au
  modèle. La question porte ce que les comptes publiés disent déjà de la ligne (`dossier.deja_publie`, le même
  détenteur que la lecture du dossier).

Rien n'est propre à une société : la consigne, le modèle et les unités sont au référentiel. Aucun réseau ici.
"""
from __future__ import annotations

import json
from typing import Any, Mapping, Sequence

from app.modules.classeur import contrat as m7
from app.modules.recueil import contrat as m2

from . import coeur
from . import contrat as C
from . import modelisation as M
from .dehors import motif_sujet
from .dossier import deja_publie

Cle = tuple[str, str]


# ── Les suites et les lignes à approcher (gratuit) ─────────────────────────────────────────────────
def _est_repere(c: m7.Commande, r: Mapping[str, Any]) -> bool:
    """Un repère (consensus, prévision de la direction) est ce qu'un tiers publie : il se lit, il ne se reconstruit
    jamais — le reconstruire fabriquerait un consensus."""
    return tuple(c.ligne) == tuple(r["repere"]["ligne"])


_MOTIFS = {
    C.HISTORIQUE: "se tire des derniers mois publiés (étape 2)",
    C.COMPARABLES: "s'ancre sur des cas comparables (étape 4)",
    C.REPERE: "repère : ce qu'un tiers publie se lit, il ne se reconstruit pas",
    C.HORS_RECHERCHE: "vient des comptes ou d'un calcul",
}


def sort_a_defaut(c: m7.Commande, r: Mapping[str, Any]) -> tuple[str, str]:
    """La suite d'une hypothèse restée introuvable, et son motif (étape 0). Carte coupée : tout se décompose."""
    if _est_repere(c, r):
        return C.REPERE, _MOTIFS[C.REPERE]
    pb = r["publiabilite"]
    sort = str(pb["a_defaut"].get(c.variable, C.DECOMPOSER)) if pb["actif"] else C.DECOMPOSER
    if sort == C.DECOMPOSER and M.dimension_de_variable(c.variable, r) is None:
        return C.COMPARABLES, "sans dimension : " + _MOTIFS[C.COMPARABLES]
    return sort, _MOTIFS.get(sort, "")


def _introuvables(classeur: m7.Classeur, fiches: Sequence[C.Fiche]) -> list[m7.Commande]:
    intro = {(tuple(f.ligne), f.variable) for f in fiches if f.sort == C.INTROUVABLE and f.modelisation is None}
    return [c for c in classeur.commande if (tuple(c.ligne), c.variable) in intro]


def suites(classeur: m7.Classeur, fiches: Sequence[C.Fiche], *,
           ref: Mapping[str, Any] | None = None) -> tuple[C.Suite, ...]:
    r = coeur._ref(ref)
    out = []
    for c in _introuvables(classeur, fiches):
        sort, motif = sort_a_defaut(c, r)
        if sort != C.DECOMPOSER:
            out.append(C.Suite(ligne=tuple(c.ligne), variable=c.variable, sort=sort, motif=motif))
    return tuple(out)


def a_approcher(classeur: m7.Classeur, fiches: Sequence[C.Fiche], *,
                ref: Mapping[str, Any] | None = None) -> tuple[C.LigneAApprocher, ...]:
    r = coeur._ref(ref)
    par: dict[Cle, list[m7.Commande]] = {}
    for c in _introuvables(classeur, fiches):
        if sort_a_defaut(c, r)[0] == C.DECOMPOSER:
            par.setdefault(tuple(c.ligne), []).append(c)
    return tuple(C.LigneAApprocher(ligne=ligne, modelisables=tuple(cmds)) for ligne, cmds in par.items())


# ── Le message ──────────────────────────────────────────────────────────────────────────────────────
def unite_visee(variable: str, r: Mapping[str, Any]) -> str:
    """L'unité de la liste fermée (facteur 1) qui a la dimension de la variable ; à défaut, la dimension écrite."""
    cible = M.dimension_de_variable(variable, r)
    if cible is None:
        return ""
    for nom, u in r["modelisation"]["unites"].items():
        if float(u["facteur"]) == 1 and M._somme([u["dimension"]]) == cible:
            return nom
    return json.dumps(cible, ensure_ascii=False)


def _nom(classeur: m7.Classeur, cle: Cle) -> str:
    lg = classeur.ligne(cle)
    return lg.nom if lg is not None else " × ".join(x for x in cle if x)


def question(classeur: m7.Classeur, a: C.LigneAApprocher, fiches: Sequence[C.Fiche],
             r: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, m7.Commande]]:
    """Ce que la proposition reçoit pour une ligne, et les identifiants de ses hypothèses (H1, H2…)."""
    variables = m7.referentiel()["variables"]
    lg = classeur.ligne(a.ligne)
    meth = lg.methode if lg is not None else None
    de_la_ligne = [f for f in fiches if tuple(f.ligne) == tuple(a.ligne)]
    hyps = {f"H{i}": c for i, c in enumerate(a.modelisables, 1)}
    cherche = {f.variable: [f"{x.lieu} — {x.requete[:160]} → {x.rendu[:160]}" for x in f.recherches][:6]
               for f in de_la_ligne}
    q: dict[str, Any] = {
        "ligne": _nom(classeur, a.ligne),
        "dans": _nom(classeur, lg.parent) if lg is not None and lg.parent else "",
        "statut": lg.statut if lg is not None else "",
        "methode_actuelle": {"libelle": meth.libelle, "formule": meth.formule,
                             "moteurs": list(meth.moteurs)} if meth is not None else None,
        "deja_publie_pour_la_ligne": deja_publie(classeur, a.ligne),
        "deja_trouve_pendant_ce_passage": [
            f"{variables.get(f.variable, {}).get('libelle', f.variable)} · {v.colonne or 'sans période'} : "
            f"{v.central:,.6g}" for f in de_la_ligne if f.sort in C.SORTS_AVEC_VALEUR for v in f.valeurs][:12],
        "hypotheses": [{
            "id": hid,
            "grandeur": variables.get(c.variable, {}).get("libelle", c.variable),
            "definition": variables.get(c.variable, {}).get("definition", ""),
            "unite_visee": unite_visee(c.variable, r),
            "periodes": list(c.colonnes),
            "deja_cherche": cherche.get(c.variable, []),
        } for hid, c in hyps.items()],
        "unites": list(r["modelisation"]["unites"]),
        "mots_de_recherche_au_plus": m2.sujet_mots_max(),
    }
    return q, hyps


# ── La vérification d'une proposition ───────────────────────────────────────────────────────────────
def modelisation_proposee(h: Mapping[str, Any], c: m7.Commande, nom_ligne: str, r: Mapping[str, Any]
                          ) -> tuple[C.Modelisation | None, list[str]]:
    """Une modélisation proposée → (Modelisation à ingrédients « à chercher », signaux) ; signaux non vides = refus."""
    variables = m7.referentiel()["variables"]
    libelle = variables.get(c.variable, {}).get("libelle", c.variable)
    ings = []
    signaux: list[str] = []
    for x in h.get("ingredients") or ():
        if not isinstance(x, Mapping):
            signaux.append("ingrédient mal formé")
            continue
        nom = " ".join(str(x.get("nom") or "").split())
        if not nom:
            signaux.append("ingrédient sans nom")
            continue
        if M._plat(nom) in {M._plat(libelle), M._plat(c.variable.replace("_", " "))}:
            signaux.append(f"« {nom} » : l'ingrédient est la grandeur visée elle-même")
        mots = " ".join(str(x.get("au_dehors") or "").split())
        pq = motif_sujet(mots, m2.sujet_mots_max())
        if pq:
            signaux.append(f"« {nom} » : mots de recherche refusés par la collecte ({pq})")
        ings.append(C.Ingredient(nom=nom, unite=str(x.get("unite") or ""), sort=C.A_CHERCHER,
                                 definition=" ".join(str(x.get("definition") or "").split()), au_dehors=mots))
    m = C.Modelisation(cible=f"{nom_ligne} · {libelle}", ingredients=tuple(ings),
                       motif=" ".join(str(h.get("motif") or "").split()))
    ev = M.evaluer(m, variable=c.variable, colonnes=c.colonnes, ref=r)
    return m, signaux + list(ev.signaux)


def _verifier(classeur: m7.Classeur, a: C.LigneAApprocher, objet: Any, hyps: Mapping[str, m7.Commande],
              fiches: Sequence[C.Fiche], r: Mapping[str, Any]
              ) -> tuple[list[C.Fiche], list[tuple[Cle, str, str]], list[str], set[str]]:
    """Rend (fiches gardées, sans voie, refus nommés, hypothèses refusées — renvoyables une fois)."""
    nom = _nom(classeur, a.ligne)
    refusees: set[str] = set()
    gardees: list[C.Fiche] = []
    sans_voie: list[tuple[Cle, str, str]] = []
    refus: list[str] = []
    if not isinstance(objet, Mapping):
        return [], [], [f"{nom} : réponse mal formée"], set(hyps)
    if objet.get("rechange") not in (None, {}, ""):
        # La méthode de la ligne est fixée par le code selon son stade (lot 4b-2) : la proposition ne la change pas.
        refus.append(f"{nom} : méthode de rechange proposée — la méthode de la ligne est fixée par le code")
    par_cle = {(tuple(f.ligne), f.variable): f for f in fiches}
    vues: set[str] = set()
    for h in objet.get("hypotheses") or ():
        hid = str(h.get("id", "")) if isinstance(h, Mapping) else ""
        if hid not in hyps:
            refus.append(f"{nom} : hypothèse inconnue {hid!r} dans la réponse")
            continue
        if hid in vues:
            refus.append(f"{nom} : {hid} rendue deux fois (la première est gardée)")
            continue
        vues.add(hid)
        c = hyps[hid]
        voie, motif = str(h.get("voie") or ""), " ".join(str(h.get("motif") or "").split())
        if voie == "aucune":
            if not motif:
                refus.append(f"{nom} · {c.variable} : « aucune » sans motif")
                refusees.add(hid)
            else:
                sans_voie.append((tuple(c.ligne), c.variable, f"aucune décomposition proposée : {motif}"))
            continue
        if voie != "modelisation":
            refus.append(f"{nom} · {c.variable} : voie inconnue {voie!r}")
            refusees.add(hid)
            continue
        m, signaux = modelisation_proposee(h, c, nom, r)
        if signaux:
            refus.append(f"{nom} · {c.variable} : modélisation refusée — " + " | ".join(signaux))
            refusees.add(hid)
            continue
        gardees.append(M.modeliser(par_cle[(tuple(c.ligne), c.variable)], m, classeur, ref=r))
    refus += [f"{nom} · {c.variable} : sans réponse de la proposition" for hid, c in hyps.items() if hid not in vues]
    refusees |= {hid for hid in hyps if hid not in vues}
    return gardees, sans_voie, refus, refusees


def renvoi(message: str, objet: Any, refus: Sequence[str], refusees: Sequence[str]) -> str:
    """Le message du renvoi (une fois, #136) : la même question, la réponse rendue, les refus du code, et seulement
    les hypothèses refusées à reprendre. Même début de message : servi depuis le cache."""
    return (message + "\n\nVOTRE PREMIÈRE RÉPONSE\n" + json.dumps(objet, ensure_ascii=False)
            + "\n\nREFUSÉE PAR LE CODE (les règles de la consigne n'étaient pas tenues)\n"
            + "\n".join(f"- {x}" for x in refus)
            + "\n\nReprenez SEULEMENT ces hypothèses : " + ", ".join(sorted(refusees))
            + ". Même format.")


def _refus_par_hypothese(refus: Sequence[str], hyps: Mapping[str, m7.Commande], nom: str
                         ) -> list[tuple[str, str]]:
    """Chaque refus et l'hypothèse qu'il nomme (« » pour un refus de la ligne : rechange, hypothèse inventée)."""
    out = []
    for x in refus:
        hid = next((h for h, c in hyps.items() if x.startswith(f"{nom} · {c.variable} :")), "")
        out.append((x, hid))
    return out


# ── La proposition ──────────────────────────────────────────────────────────────────────────────────
async def approcher(classeur: m7.Classeur, fiches: Sequence[C.Fiche], *, modele: Any, chemise_: C.Chemise,
                    plafond_usd: float | None = None, ref: Mapping[str, Any] | None = None) -> C.Approche:
    r = coeur._ref(ref)
    ap = r["approche"]
    plafond = float(r["perimetre"]["plafond_dollars_par_passage"]) if plafond_usd is None else float(plafond_usd)
    gardees: list[C.Fiche] = []
    sans_voie: list[tuple[Cle, str, str]] = []
    refus: list[str] = []
    non_lues: list[tuple[Cle, str]] = []
    appels: list[C.Appel] = []
    depense = derniere = 0.0
    for a in a_approcher(classeur, fiches, ref=r):
        if not a.modelisables:
            continue
        nom = _nom(classeur, a.ligne)
        if appels and depense + derniere > plafond:
            non_lues.append((a.ligne, f"plafond de {plafond:.2f} $ : {depense:.4f} $ dépensés, la dernière "
                                      f"proposition a coûté {derniere:.4f} $"))
            continue
        q, hyps = question(classeur, a, fiches, r)
        message = chemise_.texte + "\n\nLIGNE À APPROCHER\n" + json.dumps(q, ensure_ascii=False, indent=1)
        try:
            objet, dep = await modele.completer(modele=str(ap["modele"]), consigne=str(ap["consigne"]),
                                                message=message, temperature=float(ap["temperature"]),
                                                max_jetons=int(ap["max_jetons"]))
        except Exception as exc:   # un échec est nommé ; sa dépense, s'il en porte une, est comptée
            cout = float(getattr(getattr(exc, "depense", None), "modeles_usd", 0.0) or 0.0)
            depense += cout
            derniere = cout
            appels.append(C.Appel(groupe=nom, hypotheses=len(hyps), depense_usd=cout, issue=f"échec : {exc}"))
            non_lues.append((a.ligne, f"proposition en échec : {exc}"))
            continue
        depense += dep.modeles_usd
        derniere = dep.modeles_usd
        g, sv, rf, refusees = _verifier(classeur, a, objet, hyps, fiches, r)
        cout_ligne, issue = dep.modeles_usd, ""
        if refusees and ap["renvoi"]:
            # Renvoyée une fois (#136) : seules les hypothèses refusées, avec les refus du code ; le reste est gardé.
            hyps2 = {hid: hyps[hid] for hid in sorted(refusees)}
            if depense + derniere > plafond:
                issue = " ; renvoi non fait (plafond)"
            else:
                try:
                    objet2, dep2 = await modele.completer(
                        modele=str(ap["modele"]), consigne=str(ap["consigne"]),
                        message=renvoi(message, objet, rf, list(hyps2)), temperature=float(ap["temperature"]),
                        max_jetons=int(ap["max_jetons"]))
                except Exception as exc:
                    c2 = float(getattr(getattr(exc, "depense", None), "modeles_usd", 0.0) or 0.0)
                    depense += c2
                    cout_ligne += c2
                    issue = f" ; renvoi en échec : {exc}"
                else:
                    depense += dep2.modeles_usd
                    cout_ligne += dep2.modeles_usd
                    g2, sv2, rf2, _ = _verifier(classeur, a, objet2, hyps2, fiches, r)
                    gardes = {(tuple(f.ligne), f.variable) for f in g2} | {(l, v) for l, v, _ in sv2}
                    # Un refus du premier tour corrigé au renvoi disparaît ; sinon le refus du renvoi le remplace.
                    rf = [x for x, hid in _refus_par_hypothese(rf, hyps, nom) if hid not in hyps2] + \
                         [f"(renvoi) {x}" for x in rf2]
                    g, sv = g + g2, sv + sv2
                    issue = f" ; renvoi : {len(gardes)}/{len(hyps2)} reprises"
        gardees += g
        sans_voie += sv
        refus += rf
        appels.append(C.Appel(groupe=nom, hypotheses=len(hyps), depense_usd=cout_ligne,
                              issue=f"{len(g)} modélisations gardées" + issue))
    return C.Approche(emetteur=classeur.emetteur, fiches=tuple(gardees), suites=suites(classeur, fiches, ref=r),
                      sans_voie=tuple(sans_voie), refus=tuple(refus), non_lues=tuple(non_lues), appels=tuple(appels),
                      depense_usd=depense, version_referentiel=str(r["version"]))
