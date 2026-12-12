#!/usr/bin/env bash
# TEST NÉGATIF de `check_recueil_evaluateur.py` — le moteur réel (Exa), le modèle réel (DeepInfra) et
# l'évaluateur réel des sources inconnues : au moins une mutation par invariant, chacune exigeant
# exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`). La règle « un essai
# manqué garde ce qu'il a payé » vit dans le cœur (`coeur.py`) : elle s'y mute.
#   bash checks/negatif_recueil_evaluateur.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_recueil_evaluateur.py"
HOTE_SI_SANS_CONTENEUR=1
X="app/modules/recueil/adaptateurs/exa.py"
XJ="app/modules/recueil/adaptateurs/exa.json"
D="app/modules/recueil/adaptateurs/deepinfra.py"
WEB="app/modules/recueil/adaptateurs/web.py"
AD="app/modules/recueil/adaptateurs/__init__.py"
EV="app/modules/recueil/evaluateur.py"
APS="app/modules/recueil/adaptateurs/apercus.py"
C="app/modules/recueil/coeur.py"
EMC="app/modules/emetteurs/contrat.py"

mutations=(
# [X1] la catégorie n'est plus transmise.
"$X¦            corps[\"category\"] = _ref()[\"categories\"][categorie]¦            pass¦[X1] la demande porte la requête"
# [X1] les domaines ne sont plus transmis.
"$X¦            corps[\"includeDomains\"] = list(domaines)¦            pass¦[X1] la demande porte la requête"
# [X1] la date est perdue.
"$X¦titre=str(x.get(\"title\") or \"\").strip(), publie_le=_jour(x.get(\"publishedDate\")),¦titre=str(x.get(\"title\") or \"\").strip(), publie_le=\"\",¦[X1] chaque résultat garde son adresse"
# [X1] la dépense déclarée est ignorée.
"$X¦        return Depense(web_usd=float(total) if ok else repli)¦        return Depense(web_usd=repli)¦[X1] la dépense est celle qu'Exa déclare"
# [X2] sans coût déclaré, rien n'est compté.
"$X¦        return Depense(web_usd=float(total) if ok else repli)¦        return Depense(web_usd=float(total) if ok else 0.0)¦[X2]"
# [X3] un refus d'Exa devient une liste vide.
"$X¦            raise MoteurInjoignable(f\"Exa {quoi} : statut¦            return {}\n            raise MoteurInjoignable(f\"Exa {quoi} : statut¦[X3] refus, silence ou clef absente"
# [X3] l'adaptateur web laisse passer l'exception.
"$WEB¦            except MoteurInjoignable as exc:¦            except ZeroDivisionError as exc:¦[X3] l'adaptateur web nomme"
# [X4] le texte revient sous l'adresse normalisée.
"$X¦            adresse = x.get(\"id\") if x.get(\"id\") in adresses else x.get(\"url\")¦            adresse = x.get(\"url\")¦[X4] le texte revient sous l'adresse demandée"
# [X4] les doublons sont demandés.
"$X¦        adresses = [a for a in dict.fromkeys(adresses) if a]¦        adresses = [a for a in adresses if a]¦[X4] chaque adresse n'est demandée qu'une fois"
# [M1] la dépense déclarée est ignorée.
"$D¦    if isinstance(declare, (int, float)) and not isinstance(declare, bool) and declare >= 0:¦    if False:¦[M1] l'objet JSON et la dépense déclarée"
# [M1] un modèle inconnu est gratuit.
"$D¦    prix = _ref()[\"prix_usd_par_million_de_jetons\"].get(modele) or _ref()[\"prix_de_repli\"]¦    prix = _ref()[\"prix_usd_par_million_de_jetons\"].get(modele) or {\"entree\": 0, \"sortie\": 0}¦[M1] un modèle sans prix connu"
# [M1] l'objet JSON n'est plus exigé.
"$D¦                 \"response_format\": {\"type\": \"json_object\"},¦¦[M1] la demande nomme le modèle"
# [M2] plus de reprise.
"$D¦        for pause in _ref()[\"pauses_avant_reprise_s\"]:¦        for pause in []:¦[M2] « occupé » se reprend"
# [M2] un refus définitif est repris.
"$D¦            if lu.statut not in PASSAGERES:¦            if lu.statut == 200:¦[M2] un refus définitif n'est pas repris"
# [M3] une réponse coupée passe.
"$D¦        if choix.get(\"finish_reason\") == \"length\":¦        if False:¦[M3] réponse coupée"
# [M3] l'échec perd sa dépense.
"$D¦            raise ModeleEnEchec(f\"la réponse n'est pas un objet JSON ({type(exc).__name__})\", depense) from exc¦            raise ModeleEnEchec(f\"la réponse n'est pas un objet JSON ({type(exc).__name__})\") from exc¦[M3] du texte libre"
# [V1] une page d'un autre site est lue.
"$EV¦    return bool(hote) and (hote == source or hote.endswith(\".\" + source)) and chemin not in (\"\", \"/\")¦    return bool(hote) and chemin not in (\"\", \"/\")¦[V1]"
# [V1] la page d'accueil est lue comme une publication.
"$EV¦    return bool(hote) and (hote == source or hote.endswith(\".\" + source)) and chemin not in (\"\", \"/\")¦    return bool(hote) and (hote == source or hote.endswith(\".\" + source))¦[V1]"
# [V1] les pages de rubrique non datées passent devant.
"$EV¦            candidats = [x.adresse for x in sorted(trouves, key=lambda x: not x.publie_le)¦            candidats = [x.adresse for x in sorted(trouves, key=lambda x: 0)¦[V1] la rencontrée d'abord"
# [V1] la recherche n'est plus limitée au domaine.
"$EV¦            trouves, d = await self._moteur.rechercher(r[\"requete\"].format(source=source), domaines=[source],¦            trouves, d = await self._moteur.rechercher(r[\"requete\"].format(source=source), domaines=[],¦[V1] une seule recherche, limitée au domaine"
# [V1] on cherche même quand les publications rencontrées suffisent.
"$EV¦            if len(lues) >= n or not recherches:¦            if not recherches:¦[V1] assez de publications rencontrées"
# [V2] plus de second chemin par le moteur.
"$EV¦            if len(lues) < n and a_relire and hasattr(self._moteur, \"contenus\"):¦            if False:¦[V2] des pages refusées en direct"
# [V2] toutes les pages refusées partent au moteur.
"$EV¦                textes, d = await self._moteur.contenus(a_relire[: n - len(lues) + 1])¦                textes, d = await self._moteur.contenus(a_relire)¦[V2] au moteur, seulement les pages qui manquent"
# [V2] le modèle juge sur trop peu de publications.
"$EV¦        if len(publications) < n:¦        if not publications and False:¦[V2] trop peu de publications lisibles"
# [V2] l'échec perd la dépense de la recherche.
"$EV¦                + (f\" ({' ; '.join(notes[:4])})\" if notes else \"\"), depense)¦                + (f\" ({' ; '.join(notes[:4])})\" if notes else \"\"), Depense())¦[V2] l'échec porte ce que la recherche a coûté"
# [V2] une seule recherche avant de renoncer.
"$EV¦        recherches = list(ref[\"recherches\"]) if self._moteur is not None else []¦        recherches = list(ref[\"recherches\"])[:1] if self._moteur is not None else []¦[V2] les recherches du référentiel sont toutes essayées"
# [V3] les critères ne sont plus montrés au modèle.
"$EV¦        lignes.append(f\"- {cle} : {c['texte']}¦        lignes.append(f\"- {cle} : ¦[V3] chaque question et chaque critère de M1"
# [V3] le critère des pages de relations investisseurs est proposé au modèle.
"$EMC¦            \"criteres\": {k: dict(v) for k, v in ref[\"criteres\"].items() if k != CRITERE_PAGES_INVESTISSEURS},¦            \"criteres\": {k: dict(v) for k, v in ref[\"criteres\"].items()},¦[V3] le critère des pages de relations investisseurs"
# [V3] le texte de la page garde ses scripts.
"$AD¦    _MUETS = {\"script\", \"style\", \"noscript\", \"svg\", \"head\", \"template\"}¦    _MUETS = set()¦[V3] le texte de chaque publication"
# [V4] le niveau proposé par le modèle passe.
"$EV¦        natures, niveau = tuple(grille[\"criteres\"][critere][\"natures\"]), grille[\"criteres\"][critere][\"niveau_max\"]¦        natures, niveau = tuple(objet.get(\"natures\")), objet.get(\"niveau\")¦[V4] le critère choisi fixe le niveau"
# [V4] sans critère, n'importe quel niveau passe.
"$EV¦                or niveau not in grille[\"niveaux\"]):¦                or False):¦[V4] sans critère, un niveau hors échelle"
# [V4] sans critère, n'importe quelle nature passe.
"$EV¦any(n not in grille[\"natures\"] for n in natures)¦False¦[V4] sans critère, une nature hors échelle"
# [V5] une page inventée est acceptée.
"$EV¦            raise ValueError(f\"réponse sur une publication qu'on ne lui a pas donnée : {numero!r}\")¦            pass¦[V5] une page qu'on ne lui a pas donnée"
# [V5] un booléen passe pour le numéro 1.
"$EV¦if type(numero) is int else None¦if isinstance(numero, int) else None¦[V5] un numéro de publication booléen"
# [V5] un constat vide passe.
"$EV¦            if not isinstance(constat, str) or not constat.strip():¦            if not isinstance(constat, str):¦[V5] un constat vide"
# [V5] une publication oubliée passe.
"$EV¦    if manquent:¦    if False:¦[V5] une publication oubliée"
# [V5] une réponse hors forme perd la dépense du modèle.
"$EV¦            raise EvaluationImpossible(f\"réponse du modèle hors de la forme demandée : {exc}\", depense) from exc¦            raise EvaluationImpossible(f\"réponse du modèle hors de la forme demandée : {exc}\", Depense()) from exc¦[V5] une question sans réponse"
# [V6] un essai manqué perd ce qu'il a payé (détenteur : le cœur).
"$C¦            cumul = Depense(**s.get(\"depense\", {})).plus(paye if isinstance(paye, Depense) else Depense())¦            cumul = Depense(**s.get(\"depense\", {}))¦[V6] chaque essai manqué garde ce qu'il a payé"
# [V8] un aperçu compte comme une publication.
"$EV¦        if apercus:¦        if False:¦[V8] une publication déclarée incomplète ne compte pas"
# [V8] l'échec de l'aperçu perd la dépense.
"$EV¦                + (f\" ; reprises cherchées : {' ; '.join(cherche)}\" if cherche else \"\"), depense)¦                + (f\" ; reprises cherchées : {' ; '.join(cherche)}\" if cherche else \"\"), Depense())¦[V8] l'échec porte la dépense"
# [V8] « texte complet » n'est plus exigé.
"$EV¦            raise ValueError(f\"{adresse} : « texte_complet » doit dire oui ou non, avec ce qui a été constaté\")¦            pass¦[V8] « texte complet » sans réponse"
# [V8] la question n'est plus posée au modèle.
"$EV¦    lignes += [\"\", f\"Et pour chaque publication, d'abord (texte_complet) : {referentiel()['question_texte_complet']}\"]¦¦[V8] le modèle reçoit la question du texte complet"
# [V8] notre coupe n'est plus dite au modèle.
"$EV¦t.texte[:coupe] + (\"\\n\" + mention if len(t.texte) > coupe else \"\")¦t.texte[:coupe]¦[V8] la coupe faite par l'équipe est dite"
# [V8] la mention de coupe est mise partout.
"$EV¦mention if len(t.texte) > coupe else \"\")¦mention if True else \"\")¦[V8] une page courte ne porte pas la mention"
# [X5] l'exclusion n'est plus transmise.
"$X¦            corps[\"excludeDomains\"] = list(exclus)¦            pass¦[X5] Exa : domaines écartés"
# [X5] le texte des résultats est perdu.
"$X¦                              texte=str(x.get(\"text\") or \"\").strip() if avec_texte else \"\")¦                              texte=\"\")¦[X5] Exa : domaines écartés"
# [X5] toute recherche paie les textes.
"$X¦        if avec_texte:¦        if True:¦[X5] Exa : sans demande"
# [P1] une page à l'accès refusé n'est plus suivie.
"$WEB¦            if lu.statut in apercus.ref()[\"acces_refuses\"] and hasattr(appel.moteur, \"contenus\"):¦            if False:¦[P1] [P5] un aperçu sans suite"
# [P1] l'aperçu sans suite est rangé tel quel.
"$WEB¦        return None, f\"apercu {r.adresse} : {suite.detail}\", depense¦        return Trouve(Provenance(adaptateur=self.nom, adresse=r.adresse, identifiant=r.adresse, partie=PARTIE), apercu.texte.encode(), \"text/plain\"), \"\", depense¦[P1] [P5] un aperçu sans suite"
# [P2] la pièce d'origine est ignorée.
"$APS¦    suite.origine = [r for r in resultats if lieux and _sur(r.adresse, lieux)]¦    suite.origine = []¦[P2] la pièce d'origine, sur un lieu de la fiche"
# [P2] la pièce d'origine qui refuse la lecture est perdue.
"$WEB¦            if o.texte:¦            if False:¦[P2] la pièce d'origine qui refuse la lecture directe"
# [P2] la recherche n'écarte plus l'agence.
"$APS¦        resultats, depense = await moteur.rechercher(apercu.titre.strip(), exclus=[source],¦        resultats, depense = await moteur.rechercher(apercu.titre.strip(), exclus=[],¦[P2] UNE recherche par le titre"
# [P3] l'agence n'a plus à être nommée.
"$APS¦    if len(candidat.texte) <= len(apercu.texte) or not nomme(source, candidat.texte):¦    if len(candidat.texte) <= len(apercu.texte):¦[P3] une copie qui ne nomme pas l'agence"
# [P3] un texte pas plus long passe.
"$APS¦    if len(candidat.texte) <= len(apercu.texte) or not nomme(source, candidat.texte):¦    if not nomme(source, candidat.texte):¦[P3] un texte pas plus long"
# [P3] une phrase courte suffit.
"$APS¦            if len(p.split()) >= n and not p.startswith(\"#\") and p not in out:¦            if len(p.split()) >= 1 and not p.startswith(\"#\") and p not in out:¦[P3] une phrase de moins"
# [P3] la phrase n'a plus à être dans le candidat.
"$APS¦    return next((p for p in phrases(apercu) if p in c), \"\")¦    return next((p for p in phrases(apercu)), \"\")¦[P3] la pièce d'origine (8-K)"
# [P3] la reprise est rangée sous l'adresse du diffuseur.
"$WEB¦            prov = Provenance(adaptateur=self.nom, adresse=r.adresse, identifiant=lieu, partie=PARTIE,¦            prov = Provenance(adaptateur=self.nom, adresse=lieu, identifiant=lieu, partie=PARTIE,¦[P3] la reprise est rangée sous l'adresse"
# [P3] le diffuseur qui refuse la lecture fait perdre la reprise.
"$WEB¦            return Trouve(prov, suite.reprise.texte.encode(\"utf-8\"), \"text/plain; charset=utf-8\"), \"\", depense¦            return None, \"apercu\", depense¦[P3] le diffuseur refuse la lecture directe"
# [P4] le diffuseur devient une source rencontrée.
"$WEB¦                    t.trouves.append(trouve)¦                    t.trouves.append(trouve); t.rencontrees.append(trouve.provenance.identifiant)¦[P4] le diffuseur n'est pas une source"
# [P5] plus de borne.
"$WEB¦                if suivis >= int(apercus.ref()[\"suivis_max_par_demande\"]):¦                if False:¦[P5] au plus suivis_max_par_demande"
# [P5] un aperçu sans titre est cherché quand même.
"$APS¦    if not apercu.titre.strip():¦    if False:¦[P5] un aperçu sans titre"
# [P5] le suivi n'est pas compté.
"$WEB¦                t.depense = t.depense.plus(d)¦                pass¦[P5] le suivi est payé et compté"
# [P6] l'aperçu n'est plus remplacé.
"$EV¦            if len(reprises) == len(apercus):¦            if False:¦[P6] l'aperçu est remplacé"
# [P6] les recherches continuent après un manque.
"$EV¦                        break   # il les faut toutes : on ne paie pas les recherches suivantes¦                        continue¦[P6] sans reprise pour chaque aperçu"
# [P6] le lieu de lecture n'est pas dit au modèle.
"$EV¦        if p.lu_chez:¦        if False:¦[P6] le modèle sait où"
# [P6] les publications inchangées ne passent plus d'abord.
"$EV¦key=lambda p: p.adresse in reprises)¦key=lambda p: 0)¦[P6] les publications inchangées d'abord"
# [P8] le texte interrompu n'est plus suivi avant le modèle.
"$EV¦                        if AP.interrompu(t.texte, plafond=plafond) and hasattr(self._moteur, \"rechercher\"):¦                        if False:¦[P8] le texte interrompu est remplacé par sa reprise avant le modèle"
# [P8] seule la coupe en plein mot compte (la proposition d'origine) : l'aperçu réel passe.
"$APS¦    return t[-1] not in ref()[\"fins_de_phrase\"]¦    return t[-1].isalpha() and len(t.split()[-1]) < 3¦[P8] l'aperçu réel"
# [P8] guillemets et parenthèses fermants ne sont plus retirés.
"$APS¦    t = texte.strip().rstrip(ref()[\"fermants\"]).rstrip()¦    t = texte.strip()¦[P8] une fin de phrase, même suivie"
# [P8] le plafond de l'équipe n'est plus reconnu.
"$APS¦    if not t or (plafond and len(texte.strip()) >= plafond):¦    if not t:¦[P8] un texte qui atteint le plafond"
# [P8] l'évaluateur ne passe plus le plafond.
"$EV¦        plafond = int(getattr(self._moteur, \"caracteres_par_page\", 0) or 0)¦        plafond = 0¦[P8] un texte qui atteint le plafond demandé au moteur n'est pas suivi par l'évaluateur"
# [P8] la reprise trouvée avant le modèle est jetée.
"$EV¦                                t = suite.reprise¦                                pass¦[P8] le texte interrompu est remplacé"
# [P8] le suivi d'avant le modèle n'est pas compté.
"$EV¦                            depense = depense.plus(suite.depense)¦                            pass¦[P8] dépense = un jugement"
# [P8] un suivi sans reprise est repayé après le jugement.
"$EV¦        cherche = [f\"{a} : {d}\" for a, d in suivis.items() if a in apercus]¦        cherche = []¦[P8] déclaré aperçu après un suivi sans reprise"
# [P8] une reprise jugée incomplète est suivie à nouveau.
"$EV¦                if p.adresse in apercus and p.lu_chez:¦                if False:¦[P8] une reprise jugée incomplète"
# [P7] le niveau de service n'est plus demandé.
"$D¦                 \"service_tier\": _ref()[\"niveau_de_service\"],¦¦[P7] la demande porte le niveau de service"
# [P7] les jetons en cache au prix plein.
"$D¦en_cache * prix.get(\"entree_en_cache\", prix[\"entree\"])¦en_cache * prix[\"entree\"]¦[P7] sans coût déclaré, les jetons servis par le cache"
# [P7] la source passe en tête du message.
"$EV¦    lignes = [\"Critères écrits (donnez¦    lignes = [f\"Source à juger : {source}\", \"Critères écrits (donnez¦[P7] critères, questions et format précèdent"
# [V5] le gabarit montre le numéro en texte.
"$EV¦             \"publications\": [{\"numero\": 1,¦             \"publications\": [{\"numero\": \"<numéro>\",¦[V5] le format montre le numéro"
# [V7] la consigne est écrite dans le code.
"$EV¦            objet, d = await self._modele.completer(modele=ref[\"modele\"], consigne=ref[\"consigne\"],¦            objet, d = await self._modele.completer(modele=ref[\"modele\"], consigne=\"Vous évaluez une source.\",¦[V7] la consigne et le modèle sont ceux du référentiel"
# [X6] une page refusée d'un lieu de la fiche est traitée comme un aperçu d'article payant.
"$WEB¦                    and E.domaine(r.adresse) in hotes_de_la_fiche):¦                    and False):¦[X6] l'original d'abord"
# [X6] le moteur est payé pour la page refusée même quand les originaux suffisent.
"$WEB¦        manque = regle[\"nombre\"] - len(t.trouves)¦        manque = regle[\"nombre\"]¦[X6] les originaux suffisent"
# [X6] le texte est demandé coupé, comme une publication qu'un modèle juge.
"$WEB¦caracteres=int(_ref()[\"caracteres_texte_entier\"])¦caracteres=None¦[X6] le texte est demandé en entier"
# [X6] Exa ignore le plafond demandé.
"$X¦        plafond = int(caracteres if caracteres is not None else _ref()[\"caracteres_par_page\"])¦        plafond = int(_ref()[\"caracteres_par_page\"])¦[X6] le texte est demandé en entier"
# [X6] le texte du moteur est rangé sans sa mention.
"$WEB¦                                            mention=_ref()[\"mention_texte_du_moteur\"]),¦                                            mention=prov.mention),¦[X6] le texte du moteur est rangé"
# [X6] la dépense du texte du moteur n'est pas comptée.
"$WEB¦        t.depense = t.depense.plus(depense)¦        pass¦[X6] le texte du moteur est payé"
# [X6] l'échec du moteur ne se nomme plus.
"$WEB¦                notes.append(f\"injoignable {r.adresse} : refusée en direct, le moteur n'en rend pas le texte\")¦                pass¦[X6] rien d'autre"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
