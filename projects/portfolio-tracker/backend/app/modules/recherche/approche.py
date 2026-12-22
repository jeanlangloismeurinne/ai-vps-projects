"""M8 lot 4b-1 — la proposition par le modèle : comment approcher ce que ni le dossier ni le dehors ne rendent.

*Ce que ferait un vrai fonds* : devant une case vide au bout de la recherche, l'analyste se demande comment quelqu'un
d'autre l'aurait chiffrée — une autre méthode dont les moteurs se publient (la dépense des clients plutôt qu'un
marché que personne ne mesure), ou un produit de grandeurs publiées (une population × une part × une valeur par
unité). Il propose ; le modélisateur vérifie que la méthode existe et que les unités se composent ; les chiffres
viennent ensuite, cherchés comme les autres (lot 4b-2).

- **Les lignes à approcher** (`a_approcher`, gratuit) : les hypothèses commandées restées introuvables au bout du
  passage, par ligne, dans l'ordre de la commande ; celles qui ont une dimension se modélisent, les autres (une
  année, une croissance) s'estiment sur une classe de référence ; la méthode de la ligne se change si le geste de M7
  le permet (catalogue de M7, détenteur unique).
- **Une proposition par ligne** (`approcher`), toutes avec le même début de message que la lecture du dossier (la
  chemise : servie depuis le cache), sous le plafond de dépense.
- **Le code vérifie** : une méthode de rechange par le rejeu de M7 (`modelisation.rechange`) ; une modélisation par
  ses unités (liste fermée, composées jusqu'à la grandeur : `modelisation.evaluer`), ses ingrédients distincts de la
  grandeur visée, des mots de recherche que la collecte accepterait. Chaque proposition fautive est refusée, nommée ;
  les autres sont gardées (#128). Aucun chiffre n'est demandé au modèle.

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

Cle = tuple[str, str]


# ── Les lignes à approcher (gratuit) ────────────────────────────────────────────────────────────────
def _rechange_possible(classeur: m7.Classeur, ligne: Cle) -> bool:
    lg = classeur.ligne(ligne)
    if lg is None or any(x.parent is not None and tuple(x.parent) == tuple(ligne) for x in classeur.lignes):
        return False
    return lg.methode.id in m7.catalogue_des_methodes(lg.genre)


def _est_repere(c: m7.Commande, r: Mapping[str, Any]) -> bool:
    """Un repère (consensus, prévision de la direction) est ce qu'un tiers publie : il se lit, il ne se reconstruit
    jamais — le reconstruire fabriquerait un consensus."""
    return tuple(c.ligne) == tuple(r["repere"]["ligne"])


def a_approcher(classeur: m7.Classeur, fiches: Sequence[C.Fiche], *,
                ref: Mapping[str, Any] | None = None) -> tuple[C.LigneAApprocher, ...]:
    r = coeur._ref(ref)
    intro = {(tuple(f.ligne), f.variable) for f in fiches if f.sort == C.INTROUVABLE and f.modelisation is None}
    par: dict[Cle, list[m7.Commande]] = {}
    for c in classeur.commande:
        if (tuple(c.ligne), c.variable) in intro and not _est_repere(c, r):
            par.setdefault(tuple(c.ligne), []).append(c)
    out = []
    for ligne, cmds in par.items():
        mod = tuple(c for c in cmds if M.dimension_de_variable(c.variable, r) is not None)
        est = tuple(c for c in cmds if M.dimension_de_variable(c.variable, r) is None)
        # Une autre méthode n'est motivée que par un MOTEUR introuvable de la méthode en vigueur (une croissance de
        # long terme manquante ne dit rien de la méthode).
        lg = classeur.ligne(ligne)
        moteur_manque = lg is not None and any(c.variable in lg.methode.moteurs for c in cmds)
        out.append(C.LigneAApprocher(ligne=ligne, modelisables=mod, a_estimer=est,
                                     rechange_possible=moteur_manque and _rechange_possible(classeur, ligne)))
    return tuple(out)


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
        "deja_connu_sur_la_ligne": [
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
        "aussi_introuvables_sans_decomposition": [
            variables.get(c.variable, {}).get("libelle", c.variable) for c in a.a_estimer],
        "methodes_de_rechange": [],
        "unites": list(r["modelisation"]["unites"]),
        "mots_de_recherche_au_plus": m2.sujet_mots_max(),
    }
    if a.rechange_possible and lg is not None:
        for mid, x in m7.catalogue_des_methodes(lg.genre).items():
            if mid == lg.methode.id:
                continue
            q["methodes_de_rechange"].append({
                "id": mid, "libelle": x.get("libelle", mid), "formule": x.get("formule", ""),
                "moteurs": [f"{variables.get(v, {}).get('libelle', v)} ({variables.get(v, {}).get('unite', '')})"
                            for v in x.get("moteurs", ())]})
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
              ) -> tuple[list[C.Rechange], list[C.Fiche], list[tuple[Cle, str, str]], list[str], set[str]]:
    """Rend (rechanges, fiches gardées, sans voie, refus nommés, hypothèses refusées — renvoyables une fois)."""
    nom = _nom(classeur, a.ligne)
    refusees: set[str] = set()
    rechanges: list[C.Rechange] = []
    gardees: list[C.Fiche] = []
    sans_voie: list[tuple[Cle, str, str]] = []
    refus: list[str] = []
    if not isinstance(objet, Mapping):
        return [], [], [], [f"{nom} : réponse mal formée"], set(hyps)
    rc = objet.get("rechange")
    if isinstance(rc, Mapping) and str(rc.get("methode") or "").strip():
        methode = str(rc["methode"]).strip()
        if not a.rechange_possible:
            refus.append(f"{nom} : méthode de rechange « {methode} » proposée pour une ligne dont la méthode ne se "
                         f"change pas")
        else:
            x = M.rechange(classeur, a.ligne, methode, " ".join(str(rc.get("motif") or "").split()), fiches, ref=r)
            rechanges.append(x)
            if x.refus:
                refus.append(f"{nom} : méthode de rechange « {methode} » refusée — {x.refus}")
    elif rc not in (None, {}, ""):
        refus.append(f"{nom} : « rechange » mal formée")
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
    return rechanges, gardees, sans_voie, refus, refusees


def renvoi(message: str, objet: Any, refus: Sequence[str], refusees: Sequence[str]) -> str:
    """Le message du renvoi (une fois, #136) : la même question, la réponse rendue, les refus du code, et seulement
    les hypothèses refusées à reprendre. Même début de message : servi depuis le cache."""
    return (message + "\n\nVOTRE PREMIÈRE RÉPONSE\n" + json.dumps(objet, ensure_ascii=False)
            + "\n\nREFUSÉE PAR LE CODE (les règles de la consigne n'étaient pas tenues)\n"
            + "\n".join(f"- {x}" for x in refus)
            + "\n\nReprenez SEULEMENT ces hypothèses : " + ", ".join(sorted(refusees))
            + ". Même format ; « rechange » à null.")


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
    rechanges: list[C.Rechange] = []
    gardees: list[C.Fiche] = []
    sans_voie: list[tuple[Cle, str, str]] = []
    refus: list[str] = []
    non_lues: list[tuple[Cle, str]] = []
    appels: list[C.Appel] = []
    depense = derniere = 0.0
    intro = {(tuple(f.ligne), f.variable) for f in fiches if f.sort == C.INTROUVABLE and f.modelisation is None}
    sans_voie += [(tuple(c.ligne), c.variable, "repère : ce qu'un tiers publie se lit, il ne se reconstruit pas")
                  for c in classeur.commande if (tuple(c.ligne), c.variable) in intro and _est_repere(c, r)]
    for a in a_approcher(classeur, fiches, ref=r):
        sans_voie += [(tuple(c.ligne), c.variable, "sans dimension : s'estime sur une classe de référence")
                      for c in a.a_estimer]
        if not a.modelisables and not a.rechange_possible:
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
        rc, g, sv, rf, refusees = _verifier(classeur, a, objet, hyps, fiches, r)
        rechanges += rc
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
                    if isinstance(objet2, Mapping):
                        objet2 = {**objet2, "rechange": None}
                    _, g2, sv2, rf2, _ = _verifier(classeur, a, objet2, hyps2, fiches, r)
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
                              issue=f"{len(g)} modélisations, {sum(not x.refus for x in rc)} rechange gardées" + issue))
    return C.Approche(emetteur=classeur.emetteur, rechanges=tuple(rechanges), fiches=tuple(gardees),
                      sans_voie=tuple(sans_voie), refus=tuple(refus), non_lues=tuple(non_lues), appels=tuple(appels),
                      depense_usd=depense, version_referentiel=str(r["version"]))
