#!/usr/bin/env bash
# TEST NÉGATIF de `check_classeur_gestes.py` — vos gestes sur le classeur (M7, lot 3 : H9 seconde moitié, H10, H12 ;
# arbitrage du 2026-12-19 sur la lecture de la carte coupée). Au moins une mutation par garde, chacune exigeant
# exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`).
#   bash checks/negatif_classeur_gestes.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_classeur_gestes.py"
WITH_FRONT=1
GS="app/modules/classeur/gestes.py"
CO="app/modules/classeur/coeur.py"
DO="app/modules/classeur/dossier.py"
AP="app/api/classeur_v2.py"
MA="app/main.py"

mutations=(
# [J1] un genre inconnu passe.
"$GS¦    if genre not in C.GESTES:¦    if False:¦[J1] refusé : genre inconnu"
# [J1] un champ inconnu (un auteur glissé dans le geste) passe.
"$GS¦    if inconnus:¦    if False:¦[J1] refusé : champ inconnu"
# [J1] le motif n'est plus borné.
"$GS¦    if len(motif) < n:¦    if False:¦[J1] refusé : motif trop court"
# [J1] une saisie non ordonnée passe.
"$GS¦        if not bas <= central <= haut:¦        if False:¦[J1] refusé : saisie non ordonnée"
# [J1] une valeur infinie passe.
"$GS¦    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):¦    if isinstance(v, bool) or not isinstance(v, (int, float)):¦[J1] refusé : saisie non finie"
# [J2] l'ancienne méthode n'est plus gardée.
"$GS¦        self.lignes[x.cle] = replace(x, methodes=x.methodes + (neuve,))¦        self.lignes[x.cle] = replace(x, methodes=(neuve,))¦[J2] changer de méthode : la nouvelle en vigueur, l'ancienne gardée"
# [J2] les hypothèses de l'ancienne méthode restent.
"$GS¦        self.cases = [c for c in self.cases if not self.hypothese(c, x.cle)]¦        pass¦[J2] les hypothèses de la ligne sont celles de la nouvelle méthode"
# [J2] la commande n'est plus recalculée.
"$GS¦    return replace(k, lignes=tuple(lignes), cases=tuple(e.cases), commande=tuple(commande),¦    return replace(k, lignes=tuple(lignes), cases=tuple(e.cases), commande=k.commande,¦[J2] la commande de M8 suit la nouvelle méthode"
# [J2] le classeur établi est modifié en place.
"$GS¦        self.cases = list(k.cases)¦        self.cases = k.cases if isinstance(k.cases, list) else list(k.cases); object.__setattr__(k, 'signaux', k.signaux + ('touché',))¦[J2] le classeur établi n'est jamais modifié par le rejeu"
# [J2] la méthode courante n'est plus reconnue : refaite à l'identique.
"$GS¦        if x.methode.id == g.methode:¦        if False:¦[J2] la même méthode : déjà acquis"
# [J2] une ligne somme de ses sous-lignes change de méthode.
"$GS¦        if x.cle in self.parents:¦        if False:¦[J2] conflit nommé (et dans les signaux) : ligne somme de ses sous-lignes"
# [J2] le catalogue ne distingue plus revenus et coûts.
"$GS¦        if g.methode not in catalogue(self.ref, x.genre):¦        if g.methode not in {**catalogue(self.ref, C.COUT), **catalogue(self.ref, C.REVENU)}:¦[J2] conflit nommé (et dans les signaux) : méthode de coût sur une ligne de revenu"
# [J2] la somme des sous-lignes peut être demandée par un geste.
"$GS¦if not k.startswith(\"_\") and k != \"somme_des_sous_lignes\"}¦if not k.startswith(\"_\")}¦[J2] conflit nommé (et dans les signaux) : somme des sous-lignes demandée par un geste"
# [J2] un conflit n'est plus nommé dans les signaux.
"$GS¦            signaux.append(f\"votre geste {i} sur le classeur en conflit, non appliqué : {motif}\")¦            pass¦[J2] conflit nommé (et dans les signaux) : ligne absente"
# [J3] un chiffre publié se saisit à la main.
"$GS¦        if c.origine not in _SAISISSABLES:¦        if False:¦[J3] un chiffre publié ne se saisit jamais à la main"
# [J3] la saisie perd son motif.
"$GS¦                               formule=f\"saisi : {g.motif}\")¦                               formule=\"saisi\")¦[J3] saisir : trois valeurs, origine « saisi », motif dit"
# [J3] une saisie reste dans la commande.
"$CO¦        if c.origine in (C.VIDE, C.PART_A_ESTIMER) and (c.ligne, c.variable) not in hors:¦        if c.origine in (C.VIDE, C.PART_A_ESTIMER, C.SAISI) and (c.ligne, c.variable) not in hors:¦[J3] la case saisie sort de la commande de M8"
# [J3] les mêmes valeurs sont réappliquées.
"$GS¦        if c.origine == C.SAISI and (c.bas, c.central, c.haut) == (g.bas, g.central, g.haut):¦        if False:¦[J3] les mêmes valeurs : déjà acquis"
# [J3] des parts au-delà du montant publié ne sont plus signalées.
"$GS¦        elif somme > ct.montant + tol:¦        elif False:¦[J3] des parts saisies au-delà du montant publié : signalé"
# [J3] des parts complètes qui n'égalent pas le montant ne sont plus signalées.
"$GS¦        if len(saisies) == len(parts) and abs(somme - ct.montant) > tol:¦        if False:¦[J3] toutes les parts saisies sans égaler le montant : signalé"
# [J3] une saisie est perdue au changement de méthode.
"$GS¦        neuves = [saisies.get((c.variable, c.colonne), c) for c in coeur.cases_de_methode(x.cle, neuve, self.proj,¦        neuves = [c for c in coeur.cases_de_methode(x.cle, neuve, self.proj,¦[J3] une saisie survit au changement de méthode"
# [J4] hors commande sans effet.
"$GS¦        self.hors.add((g.ligne, g.variable))¦        pass¦[J4] hors commande : l'hypothèse sort de la commande et reste vide"
# [J4] deux fois hors commande : réappliqué.
"$GS¦        if (g.ligne, g.variable) in self.hors:¦        if False:¦[J4] deux fois : déjà acquis"
# [J4] `defauts` accepte une saisie non ordonnée.
"$CO¦            if None in (c.bas, c.central, c.haut) or not (c.bas <= c.central <= c.haut):¦            if False:¦[J4] \`defauts\` refuse une saisie non ordonnée"
# [J5] un geste se range sur un classeur refait.
"$GS¦    if classeur != vue.rangee.cle:¦    if False:¦[J5] refusé, motif nommé"
# [J5] la qualification n'est plus exigée.
"$GS¦    if qualification not in C.QUALIFICATIONS:¦    if False:¦[J5] refusé, motif nommé"
# [J5] un geste en conflit est rangé.
"$GS¦    if dernier.sort == C.CONFLIT:¦    if False:¦[J5] refusé, motif nommé"
# [J5] un geste sans effet est rangé.
"$GS¦    if dernier.sort == C.DEJA_ACQUIS:¦    if False:¦[J5] rangé ; le même geste ensuite : refusé, sans effet"
# [J5] un geste annulé reste en vigueur.
"$GS¦    return tuple(i for i in inscriptions if i.geste is not None and i.rang not in annules)¦    return tuple(i for i in inscriptions if i.geste is not None)¦[J5] l'annulation est inscrite"
# [J5] on annule un geste déjà annulé (ou inconnu).
"$GS¦    if not any(i.rang == rang for i in en_vigueur(await journal(depot, emetteur))):¦    if False:¦[J5] annulation refusée : rang inconnu"
# [J5] l'aperçu écrit le geste en cours.
"$GS¦    en_cours = [lire_geste(g, ref) for g in gestes]¦    en_cours = [lire_geste(g, ref) for g in gestes]; [await depot.ranger_geste({'emetteur': vue.emetteur, 'le': '', 'auteur': '', 'geste': g, 'qualification': '', 'annule': 0, 'motif_annulation': ''}) for g in gestes]¦[J5] l'aperçu n'écrit rien"
# [J5] l'écran perd le sort des gestes.
"$GS¦        sort_de = {i.rang: {\"sort\": s.sort, \"motif\": s.motif} for i, s in zip(rangs, sorts)}¦        sort_de = {}¦[J5] l'écran : classeur retenu, journal avec le sort"
# [J5] l'écran montre le classeur établi, pas le classeur retenu.
"$GS¦        base.update({\"classeur\": S.vers_dict(retenu), \"cle\": r.cle,¦        base.update({\"classeur\": S.vers_dict(r.classeur), \"cle\": r.cle,¦[J5] l'écran : classeur retenu, journal avec le sort"
# [J7] coupée : les corrections de la dernière validation ne sont plus rejouées (règle de Sonnet).
"$DO¦    gestes = await m6.gestes_retenus(carte_depot, emetteur, rangee.carte) if validation is not None else ()¦    gestes = await m6.gestes_retenus(carte_depot, emetteur, rangee.carte) if validation is not None and validation.carte == rangee.empreinte else ()¦[J7] coupée : la carte relevée suffit, la correction qui s'applique est gardée"
# [J7] allumée : le classeur n'attend plus votre validation de la carte refaite.
"$DO¦        if validation.carte != rangee.empreinte:¦        if False:¦[J7] lecture de la carte allumée"
# [J7] la lecture de l'écran range le classeur.
"$DO¦        existant = await rangement.de_cle(depot, emetteur, e[2])¦        existant = (await etablir_au_dossier(depot, carte_depot=carte_depot, comptes=comptes, emetteur=emetteur, le='2026-12-19', specialite=specialite, validation_requise=validation_requise)).rangee¦[J7] la lecture de l'écran n'écrit rien"
# [J8] la route accepte un auteur dans le corps.
"$AP¦    geste: dict[str, Any]¦    geste: dict[str, Any]\n    model_config = ConfigDict(extra=\"ignore\")¦[J8] un corps qui porte un auteur : 422"
# [J8] la route signe le geste d'un autre auteur.
"$AP¦                                            qualification=corps.qualification, auteur=T.UTILISATEUR,¦                                            qualification=corps.qualification, auteur=\"systeme\",¦[J8] geste rangé : signé de l'utilisateur"
# [J8] la route lit l'intérieur du module.
"$AP¦from app.modules.classeur import contrat as CLASSEUR¦from app.modules.classeur import contrat as CLASSEUR\nfrom app.modules.classeur import coeur as _K¦[J8] la route n'importe des modules que leurs \`contrat\`"
# [J8] la route n'est plus montée.
"$MA¦app.include_router(classeur_v2.router)¦pass¦[J8] la route est montée par l'application"
# [J9] l'écran n'appelle plus l'aperçu.
"FRONT:components/v2/ClasseurEmetteur.js¦poster('/apercu'¦poster('/apercu_'¦[J9] l'écran appelle les quatre routes du classeur"
# [J9] la page ne monte plus l'écran.
"FRONT:pages/v2/emetteurs/[emetteur].js¦<ClasseurEmetteur emetteur={emetteur} />¦<span />¦[J9] la page de l'émetteur monte l'écran du classeur"
# [J10] le référentiel repasse par la prop réservée `ref` (écran noir du 2026-12-21).
"FRONT:components/v2/ClasseurEmetteur.js¦function Base({ k, nomDe, referentiel: ref })¦function Base({ k, nomDe, ref })¦[J10] aucun composant ne reçoit une prop réservée (\`ref\`, \`key\`)"
# [J10] le passage seul, côté appelant.
"FRONT:components/v2/ClasseurEmetteur.js¦<Base k={k} nomDe={nomDe} referentiel={ref} />¦<Base k={k} nomDe={nomDe} ref={ref} />¦[J10] aucun composant ne reçoit une prop réservée (\`ref\`, \`key\`)"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
