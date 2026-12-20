#!/usr/bin/env bash
# TEST NÉGATIF de `check_carte_dossier.py` — la carte dans le dossier (M6 lot 3 : `roadmap/V3/M6-carte-sources-profit.md`
# §5) : au moins une mutation par garde, chacune exigeant exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint (harnais
# `_negatif.sh`).
#   bash checks/negatif_carte_dossier.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_carte_dossier.py"
D="app/modules/carte/dossier.py"
G="app/modules/carte/rangement.py"
SE="app/modules/carte/serialisation.py"
CO="app/modules/carte/contrat.py"
CJ="app/modules/carte/referentiel.json"
TE="app/modules/etude/coeur.py"
TJ="app/modules/etude/referentiel.json"
AU="app/modules/chef_de_dossier/automate.py"

mutations=(
# [S] relecture à l'identique
"$SE¦    if type_ is tuple:      # un tuple sans type d'éléments¦    if type_ is tuple and False:      # un tuple sans type d'éléments¦[S] la carte rangée, avec sa relecture"
"$G¦                         relecture=None if rl is None else S.depuis_dict(C.Relecture, rl, tolerant=ancienne))¦                         relecture=None)¦[S] la carte rangée, avec sa relecture"
# [R] relevée une fois, et de nouveau quand ce qu'elle lit change
"$D¦    documents = sorted(f\"{e}:{l}\" for e, l in await K.lectures_lues(connaissance, emetteur) if e not in courrier)¦    documents = []¦[R] un document lu de plus"
"$D¦    methode = {k: v for k, v in r.items() if not k.startswith(\"_\") and k not in _SECTIONS_SANS_EFFET}¦    methode = {}¦[R] une méthode de relevé ou des segments publiés changés"
"$D¦                        \"segments\": S.vers_dict(C.segments_publies(comptes)),¦                        \"segments\": [],¦[R] une méthode de relevé ou des segments publiés changés"
"$D¦_SECTIONS_SANS_EFFET = (\"dossier\", \"ecran\", \"chat\", \"version\")¦_SECTIONS_SANS_EFFET = (\"ecran\", \"chat\", \"version\")¦[R] la section de la validation"
"$D¦_SECTIONS_SANS_EFFET = (\"dossier\", \"ecran\", \"chat\", \"version\")¦_SECTIONS_SANS_EFFET = (\"dossier\", \"chat\", \"version\")¦[R] l'écran et le numéro de version"
"$D¦_SECTIONS_SANS_EFFET = (\"dossier\", \"ecran\", \"chat\", \"version\")¦_SECTIONS_SANS_EFFET = (\"dossier\", \"ecran\", \"chat\")¦[R] l'écran et le numéro de version"
"$D¦        courantes = [x for x in rangees if x.cle == cle]¦        courantes = []¦[R] mêmes documents, mêmes comptes"
# [P] permis, comptes, modèle
"$D¦        if a_relever and not releve_permis:¦        if False:¦[P] relevé non permis"
"$D¦        if comptes is None:¦        if False:¦[P] sans comptes de M4"
"$D¦            if isinstance(lecteur, _SansModele) and lecteur.appele:¦            if False:¦[P] sans modèle"
# [E] échecs
"$D¦        a_relever = courante is None or (bool(courante.en_echec()) and echecs < ECHECS_AVANT_ARRET)¦        a_relever = courante is None¦[E] relevée de nouveau après un échec"
"$D¦        a_relever = courante is None or (bool(courante.en_echec()) and echecs < ECHECS_AVANT_ARRET)¦        a_relever = courante is None or bool(courante.en_echec())¦[E] relevée de nouveau après un échec, plus après deux"
"$D¦            if envoi.echec_signale:¦            if False:¦[E] l'échec rendu une fois"
"$CO¦        if self.relecture is not None and self.relecture.statut == EN_ECHEC:¦        if False:¦[E] un relecteur en échec"
# [D] le pas
"$D¦        nouvelles = [(r, d) for r, d in vue.a_declarer if r not in envoi.declarees]¦        nouvelles = list(vue.a_declarer)¦[D] la dépense de la carte et du relecteur"
"$CO¦        r = self.relecture.depense if self.relecture is not None else Depense()¦        r = Depense()¦[D] la dépense de la carte et du relecteur"
"$D¦for e in c.non_classes()]¦for e in ()]¦[D] un élément sans métier"
"$D¦    if restes:¦    if restes or True:¦[D] tout couvert et classé"
# [V] votre validation
"$G¦    if not auteur.strip() or auteur.strip() == C.AUTEUR_SYSTEME:¦    if not auteur.strip():¦[V] système, sans motif"
"$G¦    if carte != en_vigueur.empreinte:¦    if False:¦[V] système, sans motif"
"$G¦        if inconnues:¦        if False:¦[V] système, sans motif"
"$G¦        if hors:¦        if False:¦[V] système, sans motif"
"$G¦        if not nom or not parametre:¦        if False:¦[V] système, sans motif"
"$G¦        if isinstance(propose, bool) or not isinstance(propose, int) or not 1 <= propose <= len(carte.axes):¦        if False:¦[V] le scénario de la validation a planté"
"$G¦        rendus.append(C.AxeValide(origine=C.DEBAT_PROPOSE, piece=carte.axes[propose - 1].piece, retenu_le=le, **commun))¦        rendus.append(C.AxeValide(origine=C.DEBAT_PROPOSE, retenu_le=le, **commun))¦[V] les axes retenus"
"$G¦                                         \"arrivees\": [_arrivee(c.carte, d) for d in c.carte.debats],¦                                         \"arrivees\": [],¦[V] l'écran reçoit le tableau"
"$G¦    if not int(section[\"debats_min\"]) <= len(debats) <= int(section[\"debats_max\"]):¦    if False:¦[V] système, sans motif"
"$G¦    if en_vigueur.carte.statut_lecture != C.LUE:¦    if False:¦[V] une carte non lue"
"$G¦                                    piece=carte.debats[propose - 1].piece, arrivee=carte.debats[propose - 1].arrivee,¦                                    piece=None, arrivee=carte.debats[propose - 1].arrivee,¦[V] un débat proposé garde sa pièce"
"$G¦\"sur_la_carte_en_vigueur\": c is not None and v.carte == c.empreinte¦\"sur_la_carte_en_vigueur\": c is not None¦[V] la carte refaite"
# [C] vos corrections (contrat 2.2.0, lot 5a)
"$G¦        if qualifiees and g.get(\"qualification\") not in C.QUALIFICATIONS:¦        if False:¦[C] correction sans qualification"
"$G¦        if s.sort == C.CONFLIT:¦        if False:¦[C] correction sans qualification"
"$G¦        if s.sort == C.DEJA_ACQUIS:¦        if False:¦[C] correction sans qualification"
"$G¦                and s.sort != C.DEJA_ACQUIS and s.rang not in rangs]¦                and False]¦[C] une correction précédente ni reprise ni abandonnée"
"$G¦                     debats=vd, axes=va, gestes=corrections,¦                     debats=vd, axes=va, gestes=(),¦[C] vos corrections sont rangées"
"$G¦    gestes = () if v is None else tuple(g.geste for g in v.gestes)¦    gestes = ()¦[C] la carte retenue"
"$G¦    touchees = {g.geste.ligne for g in v.gestes if g.qualification == C.CAUSE_DE_METHODE}¦    touchees = {g.geste.ligne for g in v.gestes}¦[C] la mesure"
"$G¦    rangs, sorts = en_vigueur.carte.rejouer([g.geste for g in _lire_gestes(gestes, qualifiees=False)])¦    rangs, sorts = en_vigueur.carte.rejouer([])¦[C] l'aperçu"
"$G¦    if en_vigueur is None or carte != en_vigueur.empreinte:¦    if en_vigueur is None:¦[C] l'aperçu"
"$G¦\"mesure\": None if v is None or v.carte != c.empreinte¦\"mesure\": None if v is None¦[C] carte relevée de nouveau"
# [B] le dossier, conduit par le déclencheur
"$TE¦                releve_permis=(not pause and noms_pas[\"filtres\"] in etat_c.faits¦                releve_permis=(not pause¦[B] sans demande à la collecte aussi"
"$TJ¦    \"carte\": true¦    \"carte\": false¦[B] après le tri des filtres"
"$TE¦            await CARTE.ranger_envoi(depot_carte, envoi_carte)¦            pass¦[B] la dépense de la carte déclarée"
"$TE¦            etat = CD.enregistrer_acte(etat, cle)   # votre relecture de la carte : l'acte attendu¦            pass¦[B] votre validation enregistre l'acte"
# [L] un dossier terminé dont la méthode change
"$TE¦                    and referentiel()[\"pas\"][\"carte\"] in debut.faits):¦                    and False):¦[L] méthode changée, interrupteur allumé"
"$AU¦    actes = tuple(a for a in etat.actes_accomplis if a not in {_cle_lecture(n) for n in rouverts})¦    actes = etat.actes_accomplis¦[L] la carte refaite : votre relecture est redemandée"
"$TE¦                               and (noms_pas[\"carte\"] not in etat_c.faits¦                               and (True¦[L] interrupteur \`relire_dossier_termine\` coupé"
# [K] pause de dépense
"$TE¦                releve_permis=(not pause and¦                releve_permis=(True and¦[K] en pause de dépense"
# [Q] lot 3b : ce que la carte demande à la collecte
"$D¦        pret = not suivi.lancees and not suivi.attendues and not suivi.echouees and not a_lire¦        pret = not suivi.echouees and not a_lire¦[Q] la carte n'est pas relevée tant qu'une de ses demandes"
"$D¦        pret = not suivi.lancees and not suivi.attendues and not suivi.echouees and not a_lire¦        pret = not suivi.lancees and not suivi.attendues and not suivi.echouees¦[Q] ni tant qu'un document collecté"
"$D¦        pret = not suivi.lancees and not suivi.attendues and not suivi.echouees and not a_lire¦        pret = not suivi.lancees and not suivi.attendues and not a_lire¦[Q] une demande en échec : la carte attend"
"$D¦        a_lire = set(vue_lecture.documents) - set(vue_lecture.lus)¦        a_lire = set()¦[Q] ni tant qu'un document collecté"
"$D¦            raise C.ReferentielInvalide(f\"demande de la carte : genre inconnu de la collecte {x.get('genre')!r}\")¦            continue¦[Q] une demande mal formée est refusée"
"$D¦        if (g[\"etendue\"] == \"depuis\") != (x[\"depuis\"] == DEPUIS_LA_CLOTURE):¦        if False:¦[Q] une demande mal formée est refusée"
"$D¦        if not str(x.get(\"motif\", \"\")).strip():¦        if False:¦[Q] une demande mal formée est refusée"
"$D¦    if len({x[\"genre\"] for x in rendues}) != len(rendues):¦    if False:¦[Q] une demande mal formée est refusée"
"$D¦        if x[\"depuis\"] == DEPUIS_LA_CLOTURE and not cloture:¦        if False:¦[Q] sans clôture connue"
"$CJ¦    \"genre\": \"presentation_aux_investisseurs\",¦    \"genre\": \"annonces_importantes\",¦[Q] la carte demande la présentation"
"$D¦            if s.lancees:¦            if False:¦[Q] le pas lance ses demandes"
"$D¦                            web_usd=lecture.web_usd + s.depense.web_usd)¦                            web_usd=lecture.web_usd)¦[Q] la dépense web de ses demandes"
"$D¦            if s.echouees:¦            if False:¦[Q] une demande en échec : l'échec remonte"
"$D¦               executer=lambda ctx: avancer(True, False), suivre=lambda ctx: avancer(False, True))¦               executer=lambda ctx: avancer(False, False), suivre=lambda ctx: avancer(False, True))¦[Q] une demande en échec : l'échec remonte"
"$D¦            if s.actes:¦            if False:¦[Q] une demande qui attend votre acte"
"$D¦        restes += [f\"{_dit(d)} : rien n'a répondu ({pourquoi})\" for d, pourquoi in indisponibles]¦        pass¦[Q] la carte relevée, un document demandé introuvable"
"$TE¦        R.pas_evaluation(noms[\"evaluation\"], dossier, vue_recueil, envoi, apres=(noms[\"collecte\"], noms[\"carte\"])),¦        R.pas_evaluation(noms[\"evaluation\"], dossier, vue_recueil, envoi, apres=(noms[\"collecte\"],)),¦[Q] bout en bout (G11) : son jugement est déclaré"
# [M] (lot 4) la recherche ciblée.
"$D¦        if s.axe in axes and f and f not in vus and _sujet_valable(s.nom):¦        if f and f not in vus and _sujet_valable(s.nom):¦[M] les métiers : les membres des axes de métier"
"$D¦    return tuple(rendus[: int(r[\"dossier\"][\"metiers_max\"])]) if len(rendus) >= 2 else ()¦    return tuple(rendus[: int(r[\"dossier\"][\"metiers_max\"])])¦[M] un seul métier (ou deux fois"
"$D¦    return tuple(rendus[: int(r[\"dossier\"][\"metiers_max\"])]) if len(rendus) >= 2 else ()¦    return tuple(rendus) if len(rendus) >= 2 else ()¦[M] au plus metiers_max"
"$D¦        if s.axe in axes and f and f not in vus and _sujet_valable(s.nom):¦        if s.axe in axes and f and f not in vus:¦[M] au plus metiers_max métiers ; un nom sans lettre"
"$D¦        sujets = metiers(comptes, ref) if x.get(\"par_metier\") else ()¦        sujets = ()¦[M] plusieurs métiers : la présentation telle quelle"
"$D¦    return [R.Demande(genre=d.genre, emetteur=emetteur, depuis=d.depuis, sujet=d.sujet) for d in demandes]¦    return [R.Demande(genre=d.genre, emetteur=emetteur, depuis=d.depuis) for d in demandes]¦[M] le sujet passe à la collecte"
"$D¦    premiere = next((x for x in rangees if x.carte.statut_lecture == C.LUE¦    premiere = next((x for x in reversed(list(rangees)) if x.carte.statut_lecture == C.LUE¦[M] les manques : lus sur la PREMIÈRE carte"
"$D¦                     and x.carte.version_referentiel == str(r[\"version\"])), None)¦                     ), None)¦[M] les manques : lus sur la PREMIÈRE carte"
"$D¦        if f in vus or not _sujet_valable(e.nom):¦        if not _sujet_valable(e.nom):¦[M] les manques : lus sur la PREMIÈRE carte"
"$D¦    return tuple(rendus[: int(r[\"dossier\"][\"manques_max\"])])¦    return tuple(rendus)¦[M] au plus manques_max"
"$D¦    premiere = next((x for x in rangees if x.carte.statut_lecture == C.LUE¦    premiere = next((x for x in rangees if True¦[M] une carte sans lecture"
"$D¦        if x.get(\"lecture\") not in LECTURES:¦        if False:¦[M] refusés au référentiel"
"$D¦        if x.get(\"par_metier\") and not g.get(\"sujet\"):¦        if False:¦[M] refusés au référentiel"
"$D¦    if rendues and (not isinstance(d.get(\"axes_des_metiers\"), list) or int(d.get(\"metiers_max\", 0)) < 1¦    if rendues and (False¦[M] refusés au référentiel"
"$D¦                demandes = toutes_les_demandes(comptes, rangees, recherches=recherches)   # avec ses manques¦                pass¦[M] bout en bout : chaque nom publié"
"$D¦    for d in demandes_des_manques(rangees, ref) + demandes_des_recherches(recherches, ref):¦    for d in demandes_des_recherches(recherches, ref):¦[M] bout en bout : chaque nom publié"
# [N] (lot 4) une carte non relue suit la méthode ; de nouvelles demandes rouvrent son pas.
"$TE¦                releve_si_perimee=not pause and noms_pas[\"filtres\"] in etat_c.faits and non_relue,¦                releve_si_perimee=False,¦[N] une carte non relue"
"$TE¦        non_relue = (etat_c.arret is not None and etat_c.arret.motif == CD.ARRET_ACTE_HUMAIN¦        non_relue = True or (etat_c.arret is not None¦[N] une carte relue"
"$TE¦            if (vue_carte is not None and (vue_carte.a_declarer or vue_carte.a_demander)¦            if (vue_carte is not None and (vue_carte.a_declarer)¦[N] une carte non relue"
"$D¦            a_demander = bool(suivi.lancees)¦            a_demander = False¦[N] une carte non relue"
"$D¦        releve_permis = releve_permis or (releve_si_perimee and courante is None and bool(rangees))¦        releve_permis = releve_permis or releve_si_perimee¦[N] une carte non relue se refait seulement si sa clé a changé"
"$D¦        releve_permis = releve_permis or (releve_si_perimee and courante is None and bool(rangees))¦        releve_permis = releve_permis or (releve_si_perimee and courante is None)¦[N] une carte non relue se refait seulement si sa clé a changé"
"$D¦        releve_permis = releve_permis or (releve_si_perimee and courante is None and bool(rangees))¦        releve_permis = releve_permis or (releve_si_perimee and bool(rangees))¦[N] une carte non relue se refait seulement si sa clé a changé"
"$TE¦                recueil_depot=monde.recueil,¦                recueil_depot=None,¦[N] la carte refaite ne montre plus en entier"
"$D¦                       else await documents_des_demandes(recueil_depot, emetteur, demandes))¦                       else None)¦[N] la carte refaite ne montre plus en entier"
"$D¦    return frozenset(doc.empreinte for rep in recueil.reponses if rep.demande.cle in cles for doc in rep.documents)¦    return frozenset(doc.empreinte for rep in recueil.reponses for doc in rep.documents)¦[N] la carte refaite ne montre plus en entier"
# [W] la tâche de fond ne donne plus de lecteur à la carte, ou un autre que le modèle réel des filtres.
"app/main.py¦                                                                       lecteur_carte=lecteur_carte), le=le)¦                                                                       ), le=le)¦[W] la tâche de fond donne un lecteur à la carte"
"app/main.py¦    lecteur_carte = (R.modele_reel(outils, clef_modele=settings.DEEPINFRA_API_KEY)¦    lecteur_carte = (None¦[W] la tâche de fond donne un lecteur à la carte"
# [X] (lot 5b-2) vos recherches ne sont plus demandées à la collecte.
"$D¦    for d in demandes_des_manques(rangees, ref) + demandes_des_recherches(recherches, ref):¦    for d in demandes_des_manques(rangees, ref):¦[X] votre recherche sur une carte validée"
# [X] une recherche ne rouvre plus le pas (la carte validée ne la lancerait jamais).
"$D¦                   attente=attente, sans_modele=sans_modele, a_demander=a_demander or lancer_recherches,¦                   attente=attente, sans_modele=sans_modele, a_demander=a_demander,¦[X] votre recherche sur une carte validée"
# [X] la carte relevée ne range plus les recherches déjà demandées (le relevé reçoit les demandes sans elles).
"$D¦        demandes = toutes_les_demandes(comptes, rangees, recherches=recherches)¦        demandes = toutes_les_demandes(comptes, rangees)¦[X] ses documents lus, la carte est relevée de nouveau"
# [X] « relevée UNE fois » et « en pause de dépense » : gardes DÉLÉGUÉES, mutées chez leur détenteur — la clé de relevé
# ([R]) et la pause du chef de dossier ([K]) ; `recherches_permises=not pause` n'en est qu'une seconde couche (mesuré
# le 2026-12-19 : la retirer laisse le check vert, le chef tient la pause).
# [X] une recherche qui n'a rien trouvé dite « répondue » à l'écran.
"$G¦                                                                  else \"indisponible\" if t.get(\"indisponible\")¦                                                                  else \"x\" if False¦[X] une recherche qui ne trouve rien"
# [X] l'étude ne passe plus la permission (aucune recherche ne part).
"$TE¦                recherches_permises=not pause and noms_pas[\"filtres\"] in etat_c.faits,¦¦[X] votre recherche sur une carte validée"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
