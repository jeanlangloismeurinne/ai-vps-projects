"""La recherche au dehors (M8, lot 3) : les demandes portées à la collecte, la chemise des documents rapportés, la
lecture, le rang de chaque source décidé par le code.

*Ce que ferait un vrai fonds* : une case que le dossier ne remplit pas part chez la documentation avec les mots d'une
recherche — le marché ou le produit précis, la grandeur. L'analyste lit ce qu'elle rapporte et ne reprend un chiffre
que s'il est attribué, dans la phrase même, à qui le publie sous sa responsabilité : la société, un concurrent ou un
client, un cabinet d'études ou un fournisseur de données cité ; jamais l'estimation d'un journaliste.

- **Les demandes** (gratuites) : seulement les hypothèses que la lecture du dossier a rendues « pas au dossier » (I6),
  et dont la grandeur se publie au dehors (référentiel, `dehors.variables`). Les mots : ceux que la lecture du dossier
  a proposés (elle sait ce que la ligne vend), contrôlés comme M2 les contrôle ; à défaut, ou interrupteur coupé, le
  nom de la ligne et les termes du référentiel (ordre 0). Une même recherche une fois, dans l'ordre de la commande.
- **La chemise** : les documents que la collecte a rapportés pour ces demandes, lus par M3, d'une source admise
  (M1) ; entiers, sous plafond ; chaque document non montré est nommé.
- **La lecture** : une par ligne du classeur (même boucle que le dossier, `dossier.lire_par_ligne`), documents en tête
  et consigne ensuite (arbitrage du 2026-12-22 sur le cache).
- **Le rang d'une source, par le code** : un lieu de la fiche est la société ; la page de relations investisseurs
  d'une autre société, un tiers publié ; tout autre document ne compte que par le cabinet qu'il cite, nommé dans la
  phrase même (sinon refusé, nommé).

Aucun réseau ici : la collecte est faite par M2 (le recueil est reçu), le modèle est reçu.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from typing import Any, Callable, Mapping, Sequence

from app.modules.classeur import contrat as m7
from app.modules.connaissance import contrat as K
from app.modules.emetteurs import contrat as E
from app.modules.recueil import contrat as m2

from . import coeur
from . import contrat as C
from . import dossier as D

_PONCTUATION = str.maketrans({c: " " for c in "×·[](){}«»“”\"',;:|/"})


def depuis(le: str, mois: int) -> str:
    """La date `mois` mois avant `le` (jour ramené au plus 28) : au-delà, une publication est trop ancienne."""
    j = date.fromisoformat(le[:10])
    n = j.year * 12 + (j.month - 1) - int(mois)
    return date(n // 12, n % 12 + 1, min(j.day, 28)).isoformat()


def motif_sujet(sujet: str, mots_max: int | None) -> str:
    """Pourquoi des mots de recherche ne seraient pas acceptés par la collecte (M2), ou "" : la même règle que la
    sienne (une lettre ; au plus `mots_max` mots si le genre a un plafond — None : aucun, contrat M2 1.3.0), lue ici
    pour écarter une proposition avant de la porter."""
    mots = sujet.split()
    if not mots:
        return "aucun mot proposé"
    if mots_max is not None and len(mots) > mots_max:
        return f"{len(mots)} mots proposés, la collecte en admet {mots_max}"
    if not any(ch.isalpha() for ch in sujet):
        return "aucune lettre"
    return ""


def sujet_du_code(classeur: m7.Classeur, ligne: tuple[str, str], termes: str, mots_max: int | None) -> str:
    """L'ordre 0 : le nom de la ligne (sa ponctuation ôtée), puis les termes du référentiel, sous le plafond de mots
    du genre s'il en a un (le nom est raccourci, jamais les termes). Une ligne de la société (« #… ») ne nomme aucun
    marché : les termes seuls."""
    t = termes.split()
    if ligne[0].startswith("#"):
        return " ".join(t)
    lg = classeur.ligne(ligne)
    nom = (lg.nom if lg is not None else " ".join(x for x in ligne if x)).translate(_PONCTUATION).split()
    if mots_max is not None:
        nom = nom[: max(0, mots_max - len(t))]
    return " ".join(nom + t)


def demandes(classeur: m7.Classeur, lecture: C.LectureDuDossier, *, le: str,
             ref: Mapping[str, Any] | None = None) -> tuple[C.DemandeAuDehors, ...]:
    r = coeur._ref(ref)
    dh = r["dehors"]
    date_min = depuis(le, int(dh["anciennete_mois"]))
    groupes: dict[tuple[str, str], dict[str, Any]] = {}
    for f in lecture.fiches:
        if f.sort != C.INTROUVABLE or f.variable not in dh["variables"]:
            continue
        if not f.recherches or any(x.lieu != C.DOSSIER for x in f.recherches):
            continue      # I6 : seule une fiche que la lecture du DOSSIER a rendue introuvable part au dehors
        regle = dh["variables"][f.variable]
        mots_max = m2.sujet_mots_max(str(regle["genre"]))   # contrat M2 1.3.0 : propre au genre, None = sans plafond
        sujet, origine, ecartee = "", C.ORIGINE_CODE, ""
        if dh["sujet_propose"] and f.sujet_au_dehors:
            ecartee = motif_sujet(f.sujet_au_dehors, mots_max)
            if not ecartee:
                sujet, origine = f.sujet_au_dehors, C.ORIGINE_LECTURE
            else:
                ecartee = f"« {f.sujet_au_dehors} » écartée : {ecartee}"
        if not sujet:
            sujet = sujet_du_code(classeur, f.ligne, str(regle["termes"]), mots_max)
        g = groupes.setdefault((str(regle["genre"]), sujet), {"hyps": [], "origine": origine, "ecartee": []})
        g["hyps"].append((f.ligne, f.variable))
        if ecartee:
            g["ecartee"].append(ecartee)
    return tuple(C.DemandeAuDehors(genre=genre, sujet=sujet, depuis=date_min, hypotheses=tuple(g["hyps"]),
                                   origine=g["origine"], ecartee=" ; ".join(g["ecartee"]))
                 for (genre, sujet), g in groupes.items())


# ── Le rang d'une source ────────────────────────────────────────────────────────────────────────────
def _plat(texte: str) -> str:
    return " ".join(texte.casefold().split())


def rangeur(fiche_emetteur: Any, ref: Mapping[str, Any] | None = None) -> Callable[[C.DocumentMontre, str, str, str], tuple[str, str, str] | str]:
    """Le rang d'une source au dehors, décidé par le code sur la provenance du document (M1, détenteur des lieux et
    des pages de relations investisseurs) et sur la phrase citée — jamais déclaré par le modèle."""
    lieux = {l.adresse for l in fiche_emetteur.lieux} if fiche_emetteur is not None else set()
    natures = {nom: g["nature"] for nom, g in m2.genres().items()}
    par_critere = coeur._ref(ref)["dehors"]["rang_par_critere"]

    def ranger(doc: C.DocumentMontre, phrase: str, cabinet: str, date_: str) -> tuple[str, str, str] | str:
        if fiche_emetteur is not None and doc.genre in natures:
            q = E.qualifier(fiche_emetteur, doc.adresse, natures[doc.genre])
            if q.admise and q.source in lieux:
                return C.SOCIETE, "", doc.publie_le
        if E.page_investisseurs(doc.adresse):
            return C.TIERS_PUBLIE, "", doc.publie_le
        cab = " ".join(str(cabinet or "").split())
        # Q11 : un organisme sur sa propre page répond de ses chiffres ; le critère de son admission (M1) le dit.
        rang = "" if fiche_emetteur is None or doc.genre not in natures else \
            par_critere.get(E.critere_de(fiche_emetteur, doc.adresse, natures[doc.genre]), "")
        if rang == C.TIERS_PUBLIE:
            return C.TIERS_PUBLIE, "", doc.publie_le
        if rang == C.CABINET_CITE and _plat(cab) not in _plat(phrase) or rang and not cab:
            return C.CABINET_CITE, E.domaine(doc.adresse) or doc.adresse, doc.publie_le
        if not any(ch.isalpha() for ch in cab):
            return (f"{doc.id} n'est ni de la société ni d'une autre société : un chiffre n'y compte que par le cabinet "
                    "ou le fournisseur qu'il cite, et aucun n'est nommé : écrivez dans « publieur » qui l'affirme (la personne, le cabinet ou la société), "
                    "tel que le passage le nomme")
        if _plat(cab) not in _plat(phrase):
            return f"« {cab} » n'est pas nommé dans la phrase citée ({doc.id})"
        return C.CABINET_CITE, cab, str(date_ or "").strip() or doc.publie_le

    return ranger


# ── La chemise ──────────────────────────────────────────────────────────────────────────────────────
def _reponses(recueil: m2.Recueil) -> dict[str, m2.Reponse]:
    return {x.demande.cle: x for x in recueil.reponses}


async def chemise(depot: Any, demandes_: Sequence[C.DemandeAuDehors], recueil: m2.Recueil, *, emetteur: str,
                  fiche_emetteur: Any = None, ref: Mapping[str, Any] | None = None
                  ) -> tuple[C.Chemise, dict[str, tuple[str, ...]]]:
    """Les documents rapportés par la collecte pour ces demandes, dans l'ordre des demandes ; rend aussi, par demande
    (sa clé), les documents montrés (D1…)."""
    r = coeur._ref(ref)
    dh = r["dehors"]
    reponses = _reponses(recueil)
    ordre: list[str] = []
    adresses: dict[str, str] = {}
    par_demande: dict[str, list[str]] = {}
    for d in demandes_:
        rep = reponses.get(d.demande(emetteur).cle)
        par_demande[d.demande(emetteur).cle] = [x.empreinte for x in (rep.documents if rep else ())]
        for x in (rep.documents if rep else ()):
            if x.empreinte not in adresses:
                ordre.append(x.empreinte)
                adresses[x.empreinte] = x.provenance.adresse
    omis: list[tuple[str, str, str]] = []
    exclues: frozenset[str] = frozenset()
    if fiche_emetteur is not None:
        non_admis = [x for x in await K.documents_non_admis(depot, emetteur=emetteur, fiche=fiche_emetteur)
                     if x[0] in adresses]
        exclues = frozenset(e for e, _, _ in non_admis)
        omis += [(e, a, f"source non admise : {m}") for e, a, m in non_admis]
    sans_plafond = {"documents_entiers": {"caracteres_par_document": 10 ** 12, "mots_min_si_long": 0,
                                          "caracteres_max": 10 ** 15}}
    genres = tuple(sorted({d.genre for d in demandes_}))
    tous, om = (await K.documents_en_entier(depot, emetteur=emetteur, genres=genres, lecture=sans_plafond,
                                            exclues=exclues, seulement=frozenset(ordre))) if ordre else ([], ())
    omis += list(om)
    lus = {x["empreinte"]: x for x in tous}
    # I7 : un document rapporté par le dehors que le dossier avait déjà (même contenu, rangé sous un autre genre) ;
    # nommé « déjà au dossier » — la lecture du dossier l'a eu sous les yeux.
    manquants = frozenset(e for e in ordre if e not in lus and e not in exclues)
    if manquants:
        ailleurs, _ = await K.documents_en_entier(depot, emetteur=emetteur, genres=tuple(m2.genres()),
                                                  lecture=sans_plafond, exclues=exclues, seulement=manquants)
        omis += [(x["empreinte"], adresses[x["empreinte"]], f"déjà au dossier (lu comme {x['genre']})")
                 for x in ailleurs]
    deja_omis = {e for e, _, _ in omis}
    plafond = int(dh["caracteres_max"])
    montres: list[C.DocumentMontre] = []
    ids: dict[str, str] = {}
    blocs: list[str] = []
    total = 0
    for e in ordre:
        x = lus.get(e)
        if x is None:
            if e not in deja_omis:
                omis.append((e, adresses[e], "pas encore lu par la base de connaissance"))
            continue
        lignes = await K.lire_lignes(depot, x["empreinte"], x["lecteur"])
        i = f"D{len(montres) + 1}"
        bloc = "\n".join([D._en_tete(i, x)] + [f"L{n}: {l}" for n, l in enumerate(lignes, 1)])
        if total + len(bloc) > plafond:
            omis.append((e, adresses[e], f"plafond de {plafond} caractères atteint par des documents de recherches "
                                         "plus lourdes"))
            continue
        total += len(bloc)
        ids[e] = i
        montres.append(C.DocumentMontre(id=i, empreinte=e, lecteur=x["lecteur"], genre=x["genre"],
                                        publie_le=str(x.get("publie_le") or ""), adresse=str(x.get("adresse") or ""),
                                        lignes=len(lignes), caracteres=len(bloc)))
        blocs.append(bloc)
    texte = "DOCUMENTS TROUVÉS AU DEHORS\n\n" + "\n\n".join(blocs)
    return (C.Chemise(documents=tuple(montres), omis=tuple(omis), texte=texte),
            {k: tuple(ids[e] for e in v if e in ids) for k, v in par_demande.items()})


# ── La lecture ──────────────────────────────────────────────────────────────────────────────────────
def _rendu(d: C.DemandeAuDehors, rep: m2.Reponse | None, montres: tuple[str, ...], en_cours: bool) -> str:
    if montres:
        return f"{len(montres)} document(s) montré(s) à la lecture : {', '.join(montres)}"
    if rep is None:
        return "collecte en cours" if en_cours else "pas encore collectée"
    if rep.indisponibilite is not None:
        i = rep.indisponibilite
        return f"rien rapporté : {i.raison}{' — ' + i.detail[:300] if i.detail else ''}"
    return f"{len(rep.documents)} document(s) rapporté(s), aucun montré (source non admise, non lu ou plafond)"


async def lire(depot: Any, classeur: m7.Classeur, lecture: C.LectureDuDossier,
               demandes_: Sequence[C.DemandeAuDehors], recueil: m2.Recueil, *, modele: Any, le: str, auteur: str,
               raison_sociale: str, fiche_emetteur: Any = None, plafond_usd: float | None = None,
               ref: Mapping[str, Any] | None = None) -> C.LectureDuDehors:
    r = coeur._ref(ref)
    dh = r["dehors"]
    plafond = float(r["perimetre"]["plafond_dollars_par_passage"]) if plafond_usd is None else float(plafond_usd)
    emetteur = classeur.emetteur
    ch, montres = await chemise(depot, demandes_, recueil, emetteur=emetteur, fiche_emetteur=fiche_emetteur, ref=r)
    docs = {x.id: x for x in ch.documents}
    reponses = _reponses(recueil)
    en_cours = {x.cle for x in recueil.en_cours}
    du_dossier = {(f.ligne, f.variable): f for f in lecture.fiches}
    commandes = {(c.ligne, c.variable): c for c in classeur.commande}
    a_lire: list[m7.Commande] = []
    fiches: list[C.Fiche] = []
    refus: list[str] = []
    cherche: dict[tuple[tuple[str, str], str], C.RechercheFaite] = {}
    for d in demandes_:
        cle = d.demande(emetteur).cle
        vus = montres.get(cle, ())
        rf = C.RechercheFaite(lieu=C.DEHORS, requete=f"{d.genre} « {d.sujet} » depuis le {d.depuis} ({d.origine})",
                              rendu=_rendu(d, reponses.get(cle), vus, cle in en_cours))
        for h in d.hypotheses:
            if h in cherche or h not in du_dossier:
                continue
            cherche[h] = rf
            c = commandes.get(h)
            if c is None:
                refus.append(f"{' × '.join(x for x in h[0] if x)} · {h[1]} : hors de la commande du classeur")
                continue
            if vus:
                a_lire.append(c)
            else:   # rien à lire : introuvable au dehors sans lecture, recherches du dossier et du dehors nommées
                fiches.append(C.Fiche(ligne=c.ligne, variable=c.variable, sort=C.INTROUVABLE,
                                      recherches=du_dossier[h].recherches + (rf,),
                                      motif="ni au dossier ni au dehors (rien à lire) ; une méthode de rechange reste "
                                            "à proposer (lot 4)"))
    consigne = str(dh["consigne"]).replace("{jours_d_ecart}", str(r["dossier"]["periode"]["jours_d_ecart"]))
    debut = f"SOCIÉTÉ : {raison_sociale}\n\n{ch.texte}\n\n{consigne}"
    lues, rf_lus, non_lues, appels, depense = await D.lire_par_ligne(
        depot, classeur, a_lire, modele=modele, docs=docs, debut=debut, systeme=str(dh["systeme"]), r=r, le=le,
        auteur=auteur, plafond=plafond, lieu=C.DEHORS, rangeur=rangeur(fiche_emetteur, r))
    refus += rf_lus
    for f in lues:
        h = (f.ligne, f.variable)
        fiches.append(replace(f, recherches=du_dossier[h].recherches + (cherche[h],) + f.recherches))
    return C.LectureDuDehors(emetteur=emetteur, demandes=tuple(demandes_), chemise=ch, fiches=tuple(fiches),
                             refus=tuple(refus), non_lues=tuple(non_lues), appels=tuple(appels), depense_usd=depense,
                             version_referentiel=str(r["version"]))
