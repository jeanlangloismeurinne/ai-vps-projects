#!/usr/bin/env bash
# TEST NÉGATIF de `check_recueil.py` — au moins une mutation par ligne d'acceptation du module M2
# (`roadmap/archive/V3-M2-collecte-sources.md` §2, lignes « société fictive »), chacune exigeant exit≠0 +
# FAIL sur l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`). Le module est pur bibliothèque
# standard : sans conteneur, le harnais tourne sur l'hôte et le dit. Les mutations de la règle
# « votre correction tient » visent son détenteur, `emetteurs/regles.py` (une garde déléguée se mute
# chez son détenteur).
#   bash checks/negatif_recueil.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_recueil.py"
HOTE_SI_SANS_CONTENEUR=1
C="app/modules/recueil/coeur.py"
SEC="app/modules/recueil/adaptateurs/registre_sec.py"
SECJ="app/modules/recueil/adaptateurs/registre_sec.json"
SITE="app/modules/recueil/adaptateurs/site.py"
SITEJ="app/modules/recueil/adaptateurs/site.json"
WEB="app/modules/recueil/adaptateurs/web.py"
AD="app/modules/recueil/adaptateurs/__init__.py"
REF="app/modules/recueil/referentiel.json"
EM="app/modules/emetteurs/regles.py"
K="app/modules/recueil/contrat.py"
WEBJ="app/modules/recueil/adaptateurs/web.json"

mutations=(
# [B0] le cœur ouvre lui-même une connexion.
"$C¦import hashlib¦import hashlib\nimport urllib.request¦[B0] seul adaptateurs/transport.py touche le réseau"
# [B1] le cœur reconnaît un formulaire par son nom.
"$C¦    for t in trouves:¦    trouves = [t for t in trouves if t.provenance.partie != \"10-Q\"]\n    for t in trouves:¦[B1] le cœur (code et référentiel) ne nomme aucun formulaire"
# [B1] l'ordre d'autorité n'est plus celui du référentiel : le web passe devant un registre.
"$C¦    return sorted(tous, key=lambda a: ordre.index(a.famille))¦    return sorted(tous, key=lambda a: -ordre.index(a.famille))¦[B1] un registre de plus, injecté, répond avant le site et le web"
# [B2] sans fiche, la collecte plante au lieu de le dire.
"$C¦    except E.FicheAbsente:¦    except ZeroDivisionError:¦[B2]"
# [B2] sans numéro au registre, l'adaptateur plante au lieu de dire qu'il ne s'applique pas.
"$SEC¦            return Trouvaille(raison=\"non_applicable\", detail=\"aucun numéro à ce registre sur la fiche\")¦            raise KeyError(\"numéro\")¦[B2]"
# [B2] le pas de collecte n'attend plus la fiche.
"$C¦    apres = tuple(dict.fromkeys((E.NOM_DU_PAS,) + tuple(apres)))¦    apres = tuple(apres)¦[B2] sans fiche, le chef de dossier attend l'acte"
# [B3] plus de repli sur le prospectus.
"$SECJ¦      \"a_defaut\": {¦      \"a_defaut_retire\": {¦[B3] aucun rapport annuel : le prospectus d'introduction est rendu"
# [B3] le repli est pris même quand un rapport annuel existe.
"$SEC¦        for formes, mention in ((regle[\"formulaires\"], \"\"),¦        for formes, mention in (*(((regle[\"a_defaut\"][\"formulaires\"], regle[\"a_defaut\"][\"mention\"]),) if regle.get(\"a_defaut\") else ()), (regle[\"formulaires\"], \"\"),¦[B3] dès qu'un rapport annuel existe"
# [B3] la mention du prospectus est perdue.
"$SEC¦            m = mention if ligne¦            m = \"\" if ligne¦[B3] l'origine dit que le prospectus tient lieu"
# [B3] un trimestre passe pour une année : les comptes intermédiaires entrent dans le repli.
"$SECJ¦          \"424B4\",¦          \"10-Q\", \"424B4\",¦[B3] aucun rapport annuel : le prospectus"
# [B4] l'empreinte ne dit plus le contenu : deux documents différents se confondent.
"$C¦        empreinte = hashlib.sha256(contenu).hexdigest()¦        empreinte = hashlib.sha256(demande.cle.encode()).hexdigest()¦[B4]"
# [B4] un amendement ne cite plus le document qu'il amende.
"$SEC¦                    remplace=self._remplace(ligne, lignes), mention=mention)¦                    remplace=\"\", mention=mention)¦[B4] le dernier rapport annuel, puis son amendement"
# [B4] les amendements ne sont plus collectés.
"$SEC¦                amendements = [l for l in lignes if l[\"form\"] == forme + suffixe¦                amendements = [l for l in [] if l[\"form\"] == forme + suffixe¦[B4] le dernier rapport annuel, puis son amendement"
# [B4] la seconde collecte retélécharge ce qui est rangé.
"$SEC¦            deja = (await appel.deja(acc)).get(partie)¦            deja = None¦[B4] la seconde collecte ne retélécharge pas"
# [B5] un document non admis passe pour admis.
"$C¦                     \"qualification\": {\"admise\": q.admise,¦                     \"qualification\": {\"admise\": True,¦[B5]"
# [B5] la date des faits est perdue.
"$SEC¦publie_le=ligne[\"filingDate\"], faits_au=ligne[\"reportDate\"],¦publie_le=ligne[\"filingDate\"], faits_au=\"\",¦[B5] un document dit son adresse"
# [B5] toutes les pièces d'une soumission sont rangées, images comprises.
"$SEC¦            if typ != ligne[\"form\"].upper() and not typ.startswith(jointes):¦            if False:¦[B5] seules les pièces que le référentiel nomme"
# [B5] le web cherche d'abord le web ouvert : le site de l'émetteur passe après.
"$WEB¦        for restreint in ([domaines] if domaines and not regle.get(\"web_ouvert_seulement\") else []) + [[]]:¦        for restreint in [[]] + ([domaines] if domaines and not regle.get(\"web_ouvert_seulement\") else []):¦[B5] le site de l'émetteur trouvé par le web"
# [B6] une source inconnue n'est plus présentée à l'évaluateur.
"$C¦        if not q.admise and not q.source and q.niveau != illisible:¦        if False:¦[B6] la source inconnue est notée à évaluer"
# [B6] l'évaluateur qui plante fait tomber le passage.
"$C¦        except Exception as exc:  # noqa: BLE001 — l'évaluateur qui plante laisse la source à évaluer¦        except ZeroDivisionError as exc:¦[B6] un évaluateur qui plante"
# [B6] une source déjà évaluée est réévaluée à chaque passage.
"$C¦        if s[\"statut\"] != A_EVALUER or (emetteur is not None and s[\"emetteur\"] != emetteur):¦        if emetteur is not None and s[\"emetteur\"] != emetteur:¦[B6]"
# [B7] les pages des autres sociétés ne sont plus admises.
"$C¦    if autres:¦    if False:¦[B7] la page de relations investisseurs d'une autre société"
# [B7] Q12 : un organisme public n'est plus admis à son adresse ; il part à l'évaluateur (payant).
"$C¦    await E.admettre_sources_reconnues(emetteurs_depot,¦    0 and await E.admettre_sources_reconnues(emetteurs_depot,¦[B7] un organisme public rencontré"
"$C¦            if source and E.source_reconnue(d.provenance.adresse) is None:¦            if source:¦[B7] un organisme public rencontré"
# [B7] la société elle-même est admise comme une autre.
"$C¦              if (dom := E.domaine(a)) and not any(dom == s or dom.endswith(\".\" + s) for s in siens if s)]¦              if (dom := E.domaine(a))]¦[B7] les pages de la société elle-même"
# [B8] le pas fait tout de suite, sans attendre la collecte.
"$C¦            return Resultat(issue=EN_COURS, depense=nouvelle,¦            return Resultat(issue=FAIT, depense=nouvelle,¦[B8] pendant la collecte"
# [B8] une demande en échec n'est jamais relancée.
"$C¦            if t is None or t[\"statut\"] == ECHOUEE:¦            if t is None:¦[B8] une collecte en échec est relancée une fois"
# [B8] la reprise relance aussi les demandes déjà répondues.
"$C¦        if t[\"statut\"] != LANCEE or (seulement_courrier and not t.get(\"courrier\")):¦        if t[\"statut\"] == ECHOUEE:¦[B8] la reprise ne recollecte pas"
# [B8] un échec d'infrastructure est avalé comme une réponse.
"$C¦            return Resultat(issue=ECHEC, depense=nouvelle, motif=f\"collecte de « {d.genre} » en échec : {t['motif']}\")¦            return Resultat(issue=EN_COURS, depense=nouvelle, motif=\"x\")¦[B8] deux échecs de suite arrêtent le dossier"
# [B9] la dépense de la collecte n'est jamais déclarée (chez `_declarer`, détenteur unique depuis le 2026-12-05).
"$C¦        envoi.declare[d.cle] = dep¦        pass¦[B9] une dépense déclarée ne l'est qu'une fois"
# [B9] la dépense déclarée n'est pas retenue : elle est redéclarée à chaque passage.
"$C¦        if dep == decl:¦        decl = Depense()\n        if dep == decl:¦[B9]"
# [B9] l'évaluateur n'est pas compté au travail qui a rencontré la source.
"$C¦                envoi.declare_sources[src] = dep¦                pass¦[B9] la dépense de l'évaluateur, une fois déclarée, est notée"
# [B9] l'évaluation des sources retient le dossier : la collecte n'est « faite » qu'après le jugement.
"$C¦        attendues = [s[\"source\"] for s in vue.sources.values() if s[\"statut\"] in (A_EVALUER, EN_ECHEC)]¦        attendues = []¦[B9] la collecte faite, l'évaluation des sources reste en cours"
# [B6] un évaluateur qui plante deux fois ne s'arrête jamais : la source reste à évaluer sans fin.
"$C¦            statut = EN_ECHEC if essais >= ESSAIS_PAR_DEMANDE else A_EVALUER¦            statut = A_EVALUER¦[B6] l'évaluateur qui plante deux fois"
# [B10] le registre n'est plus consulté sur l'identité.
"$C¦        if adaptateur.famille == A.REGISTRE and hasattr(adaptateur, \"identifier\"):¦        if False:¦[B10] la fiche se complète depuis le registre"
# [B10] votre correction ne tient plus.
"$EM¦            tenus |= {c for c in CHAMPS_IDENTITE if avant.get(c) != apres.get(c)}¦            pass¦[B10] votre correction tient"
# [B10] la saisie d'ouverture est tenue comme une correction : le registre ne complète plus rien.
"$EM¦        if systeme_vu:¦        if True:¦[B10] la saisie d'ouverture"
# [B10] le système touche les lieux de publication.
"$EM¦    nouvelle.update({c: propose[c] for c in change})¦    nouvelle.update({c: propose[c] for c in change})\n    nouvelle[\"lieux\"] = []¦[B10] les lieux de publication ne sont jamais touchés"
# [B10] un homonyme est tranché : le premier trouvé l'emporte.
"$SEC¦            if len(trouves) > 1:¦            if False:¦[B10] un homonyme n'est jamais tranché"
# [B10] l'acte enregistré ne relance pas la collecte.
"$C¦            elif t[\"statut\"] == REPONDUE and t.get(\"acte_attendu\") and int(t.get(\"actes_traites\", 0)) < actes:¦            elif False:¦[B10] votre acte enregistré"
# [B10] le système signe comme l'utilisateur.
"$EM¦    if not _est_systeme(auteur):¦    if False:¦[B10] compléter depuis un registre est un acte du système"
# [B11] plus de seconde tentative.
"$AD¦    if lu.statut in PASSAGERES:¦    if False:¦[B11] une erreur passagère"
# [B11] un document vide est rangé.
"$C¦        if not contenu.strip():¦        if False:¦[B11] le cœur refuse lui-même un document vide"
# [B13] un contenu annoncé PDF qui n'en est pas un est lu comme une page.
"$AD¦    if lu.contenu[:5] == b\"%PDF-\" or tm == \"application/pdf\":¦    if False:¦[B13] un contenu annoncé PDF"
# [B13] un PDF n'est plus gardé, même quand l'adaptateur le lit (retour à l'avant lot 3b).
"$AD¦        if \"application/pdf\" in formats_lus and lu.contenu[:5] == b\"%PDF-\":¦        if False:¦[B13] un PDF du site"
# [B13] le site ne lit plus les PDF.
"$SITEJ¦\"application/json\", \"application/pdf\"]¦\"application/json\"]¦[B13] un PDF du site"
# [B13] un document annoncé PDF est rangé sans que son contenu en soit un.
"$AD¦        if \"application/pdf\" in formats_lus and lu.contenu[:5] == b\"%PDF-\":¦        if \"application/pdf\" in formats_lus:¦[B13] un contenu annoncé PDF"
# [B11] la priorité des raisons met l'injoignable devant l'illisible.
"$REF¦\"homonyme\", \"illisible\", \"apercu\", \"trop_volumineux\", \"injoignable\",¦\"homonyme\", \"injoignable\", \"illisible\", \"apercu\", \"trop_volumineux\",¦[B11] un document vide"
# ── [B12] (M4, lot 2) les données détaillées d'un rapport ──
# le schéma (qui embarque les arbres de calcul chez certaines sociétés) n'est plus pris.
"$SECJ¦    \"liens\": [\"_cal.xml\", \"_def.xml\", \"_lab.xml\", \".xsd\"],¦    \"liens\": [\"_cal.xml\", \".xsd\"],¦[B12] l'instance, les fichiers de liens"
# [B12] (M4, lot 3) le schéma qui embarque les arbres n'est plus pris.
"$SECJ¦    \"liens\": [\"_cal.xml\", \"_def.xml\", \"_lab.xml\", \".xsd\"],¦    \"liens\": [\"_cal.xml\", \"_def.xml\", \"_lab.xml\"],¦[B12] l'instance, les fichiers de liens"
# les étiquettes et les pages sont prises aussi.
"$SEC¦        choisis = instances + sorted(n for n in noms if n.endswith(tuple(regle[\"liens\"])))¦        choisis = instances + sorted(n for n in noms if n != instances[0])¦[B12] l'instance, les fichiers de liens"
# un amendement sans données détaillées fait tomber la demande.
"$SEC¦            return Trouvaille()      # un dépôt sans données détaillées (un amendement de texte) : rien à ranger¦            return Trouvaille(raison=\"illisible\", detail=\"aucune instance\")¦[B12] un amendement sans données détaillées est passé"
# la seconde collecte relit tout.
"$SEC¦        if rangees:¦        if False:¦[B12] collecté deux fois, rangé une fois"
# rien de collecté passe pour une réponse vide au lieu d'un « rien publié ».
"$SEC¦        if not t.trouves:¦        if False:¦[B12] aucun dépôt choisi n'a de données détaillées"
# l'index en erreur passe pour un dépôt sans données.
"$SEC¦            return Trouvaille(raison=\"injoignable\", detail=f\"index du dépôt {acc} : réponse {lu.statut}\")¦            return Trouvaille()¦[B12] l'index injoignable deux fois"
# [B14] (contrat 1.1.0) la recherche ciblée.
"$SITE¦                       if (all(m in _plat(texte + \" \" + a) for m in sujet) if sujet¦                       if (any(m in _plat(texte + \" \" + a) for m in sujet) if False¦[B14] la page consacrée au sujet d'abord"
"$SITE¦                       if (all(m in _plat(texte + \" \" + a) for m in sujet) if sujet¦                       if (any(m in _plat(texte + \" \" + a) for m in sujet) if sujet¦[B14] un lien qui ne porte qu'un des mots"
"$WEB¦                   if appel.demande.sujet else regle[\"requete\"]¦                   if False else regle[\"requete\"]¦[B14] sur le web, la requête"
"$K¦        return f\"{base}|{self.sujet}\" if self.sujet else base¦        return f\"{base}|{self.sujet}\"¦[B14] la clé d'une demande sans sujet"
"$K¦        return f\"{base}|{self.sujet}\" if self.sujet else base¦        return base¦[B14] la clé d'une demande sans sujet"
"$C¦        if not genre.get(\"sujet\"):¦        if False:¦[B14] un sujet sur un genre"
"$C¦        if demande.sujet != demande.sujet.strip() or not mots or not any(c.isalpha() for c in demande.sujet):¦        if demande.sujet != demande.sujet.strip() or not mots:¦[B14] un sujet trop long pour le site, ou sans lettre"
"$C¦        if plafond is not None and len(mots) > int(plafond):¦        if False:¦[B14] un sujet trop long pour le site, ou sans lettre"
# un plafond commun à tous les genres (le comportement d'avant 1.3.0).
"$C¦        if plafond is not None and len(mots) > int(plafond):¦        if len(mots) > int(plafond or 8):¦[B14] au web ouvert, un sujet long"
"$K¦    return None if plafond is None else int(plafond)¦    return 8 if plafond is None else int(plafond)¦[B14] au web ouvert, un sujet long"
"$K¦VERSIONS_LUES = (\"1.0.0\", \"1.1.0\", \"1.2.0\", \"1.3.0\")¦VERSIONS_LUES = (\"1.1.0\", \"1.2.0\", \"1.3.0\")¦[B14] une réponse rangée en 1.0.0"
"$C¦        if r.get(\"version_contrat\") not in VERSIONS_LUES:¦        if False:¦[B14] une réponse rangée en 1.0.0"
"$SITE¦            retenus = list(dict.fromkeys(a.split(\"#\", 1)[0] for a in retenus))   # une adresse, une fois¦            pass¦[B14] la page consacrée au sujet d'abord"
"$SITE¦                retenus.sort(key=lambda a: (not all(m in _plat(_chemin(a)) for m in sujet), _chemin(a).count(\"/\")))¦                pass¦[B14] la page consacrée au sujet d'abord"
"$SITE¦                retenus.sort(key=lambda a: (not all(m in _plat(_chemin(a)) for m in sujet), _chemin(a).count(\"/\")))¦                retenus.sort(key=lambda a: _chemin(a).count(\"/\"))¦[B14] la page consacrée au sujet d'abord"

# [B15] (référentiel 1.7.0, M8 lot 3) les chiffres publiés au dehors.
"$C¦    if genre.get(\"sujet_obligatoire\") and not demande.sujet:¦    if False:¦[B15] un genre à sujet obligatoire refuse"
"$WEB¦domaines and not regle.get(\"web_ouvert_seulement\") else¦domaines else¦[B15] un chiffre de marché se cherche au web ouvert seulement"
"$WEBJ¦\"requete_sujet\": \"{raison_sociale} {sujet}\", \"nombre\": 5¦\"requete_sujet\": \"{sujet}\", \"nombre\": 5¦[B15] la requête d'un chiffre de marché est son sujet"
"$WEBJ¦\"chiffres_sur_la_societe\": {\"requete_sujet\": \"{raison_sociale} {sujet}\", \"nombre\": 5, \"web_ouvert_seulement\": true}¦\"chiffres_sur_la_societe\": {\"requete_sujet\": \"{raison_sociale} {sujet}\", \"nombre\": 5}¦[B15] un chiffre sur la société se cherche aussi au web ouvert")
source "$(dirname "$0")/_negatif.sh"
run_mutations
