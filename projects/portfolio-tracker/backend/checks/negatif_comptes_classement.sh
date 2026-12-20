#!/usr/bin/env bash
# TEST NÉGATIF de `check_comptes_classement.py` — M4 lot 5, le classement des comptes établis et les
# corrections de famille (`roadmap/archive/V3-M4-comptes-segments.md` §5) : au moins une mutation par garde, chacune
# exigeant exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint (harnais `_negatif.sh`). Les gardes déléguées
# se mutent chez leur détenteur : la forme classée chez `serialisation`, le dépôt en mémoire chez le
# contrat, le passage chez `etude`, la route chez `app/api/comptes_v2.py`.
#   bash checks/negatif_comptes_classement.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_comptes_classement.py"
SE="app/modules/comptes/serialisation.py"
RG="app/modules/comptes/rangement.py"
CT="app/modules/comptes/contrat.py"
DS="app/modules/comptes/dossier.py"
TE="app/modules/etude/coeur.py"
AP="app/api/comptes_v2.py"

mutations=(
# [S] les tuples relus restent des listes : l'objet relu n'est plus égal.
"$SE¦            return tuple(_relire(args[0], v) for v in valeur)¦            return [_relire(args[0], v) for v in valeur]¦[S] RVMD réel : les comptes relus sont ÉGAUX à ceux classés"
# [S] une dataclass imbriquée relue comme un dict (la ventilation perd sa forme).
"$SE¦    if dataclasses.is_dataclass(type_):¦    if dataclasses.is_dataclass(type_) and type_ is not C.Ventilation:¦[S] NVDA : cellules, découpages et périmètre de la ventilation traversent le classement"
# [S] les faits des titres perdus au classement.
"$SE¦        return {str(k): vers_dict(v) for k, v in objet.items()}¦        return {str(k): vers_dict(v) for k, v in objet.items() if k != \"concept\"}¦[S] NVDA : les titres de participation séparés et leurs faits traversent le classement"
# [S] NaN accepté à l'écriture.
"$SE¦    return json.dumps(vers_dict(objet), ensure_ascii=False, sort_keys=True, allow_nan=False,¦    return json.dumps(vers_dict(objet), ensure_ascii=False, sort_keys=True, allow_nan=True,¦[S] un nombre non fini est refusé à l'écriture"
# [V] chaque passage classe une version, même identique.
"$RG¦    if entetes and entetes[-1][\"empreinte\"] == empreinte:¦    if False:¦[V] les mêmes comptes n'ajoutent rien : la version classée fait foi"
# [V] « déjà classé » cherché dans tout l'historique : A → B → A ne classe pas le retour à A.
"$RG¦    if entetes and entetes[-1][\"empreinte\"] == empreinte:¦    if any(h[\"empreinte\"] == empreinte for h in entetes):¦[V] A → B → A : trois versions, la dernière (A) fait foi"
# [V] la première version fait foi pour toujours.
"$RG¦    ligne = await depot.etablissement(emetteur, entetes[-1][\"rang\"])¦    ligne = await depot.etablissement(emetteur, entetes[0][\"rang\"])¦[V] des comptes qui changent ajoutent une version, et c'est elle qu'on relit"
# [V] une vue en panne est classée quand même.
"$RG¦    if vue is None or vue.erreur or vue.comptes is None:¦    if vue is None or vue.comptes is None:¦[V] une vue absente, en panne ou sans comptes n'est pas classée"
# [V] les ratios rangés avec la version.
"$RG¦            \"comptes\": S.vers_dict(e.comptes), \"demandes\": S.vers_dict(e.demandes)}¦            \"comptes\": S.vers_dict(e.comptes), \"demandes\": S.vers_dict(e.demandes), \"ratios\": coeur.ratios(e.comptes)}¦[V] la version classée ne porte aucun ratio (recalculés à la lecture)"
# [V] la date de la version perdue.
"$RG¦    e = Etablissement(emetteur=vue.emetteur, empreinte=empreinte, etabli_le=le, comptes=vue.comptes,¦    e = Etablissement(emetteur=vue.emetteur, empreinte=empreinte, etabli_le=\"\", comptes=vue.comptes,¦[V] la première version est classée, datée, avec son empreinte"
# [F] famille non vérifiée.
"$RG¦    if famille not in familles:¦    if False:¦[F] famille inconnue, auteur absent ou « systeme », motif court : refusés, motif dit"
# [F] le système peut signer une correction.
"$RG¦    if not auteur.strip() or auteur.strip() == AUTEUR_SYSTEME:¦    if not auteur.strip():¦[F] famille inconnue, auteur absent ou « systeme », motif court : refusés, motif dit"
# [F] la correction n'est plus passée à l'établissement.
"$RG¦    vue = await dossier.vue_comptes(recueil_depot, emetteur, correction=await correction_en_vigueur(depot, emetteur))¦    vue = await dossier.vue_comptes(recueil_depot, emetteur)¦[F] correction acceptée : comptes rétablis avec elle (famille, auteur, motif), version datée du jour"
# [F] la plus ancienne correction l'emporte.
"$RG¦    c = lignes[-1]¦    c = lignes[0]¦[F] la plus récente l'emporte, chaque correction ajoute une version"
# [F] chez le détenteur de l'établissement : la correction ignorée par le cœur.
"$DS¦                                correction=correction)¦                                correction=None)¦[F] correction acceptée : comptes rétablis avec elle (famille, auteur, motif), version datée du jour"
# [E] les ratios de la vue ne sont plus recalculés.
"$RG¦        \"ratios\": None if e is None or e.comptes.etat != RECONSTITUES else coeur.ratios(e.comptes),¦        \"ratios\": None,¦[E] la version qui fait foi, les ratios recalculés, l'historique et les corrections"
# [E] le gabarit lisible perd un état.
"$RG¦            for eid, lib, cad in g.etats]¦            for eid, lib, cad in g.etats[:1]]¦[E] le gabarit lisible : chaque ligne des cases a son libellé, états dans l'ordre"
# [E] le dépôt en mémoire mélange les émetteurs.
"$CT¦        return l if l[\"emetteur\"] == emetteur else None¦        return l¦[E] la vue est du JSON strict ; un autre émetteur ne voit rien de celui-ci"
"$CT¦            if l[\"emetteur\"] == emetteur:¦            if True:¦[E] la vue est du JSON strict ; un autre émetteur ne voit rien de celui-ci"
# [B] le passage ne classe plus.
"$TE¦                    await COMPTES.ranger(monde.comptes, vue_comptes, le=le)¦                    pass¦[B] le premier passage qui établit les comptes les classe"
# [B] le passage n'applique plus la correction en vigueur.
"$TE¦            vue_comptes = await COMPTES.vue_comptes(monde.recueil, dossier, correction=correction)¦            vue_comptes = await COMPTES.vue_comptes(monde.recueil, dossier)¦[B] la correction en vigueur est appliquée au passage"
# [A] le corps accepte un auteur.
"$AP¦    model_config = ConfigDict(extra=\"forbid\")¦    model_config = ConfigDict(extra=\"ignore\")¦[A] un corps qui porte {'auteur'} : 422"
# [A] une correction refusée devient une panne (500).
"$AP¦        except COMPTES.CorrectionRefusee as e:¦        except KeyError as e:¦[A] famille inconnue : 409 qui le dit"
# [A] la route signe la correction du système.
"$AP¦                                               auteur=T.UTILISATEUR, motif=corps.motif,¦                                               auteur=\"gerant-route\", motif=corps.motif,¦[A] POST corrige : auteur = l'utilisateur, date du serveur"
# [A] la route importe un module hors de son contrat.
"$AP¦from app.modules.comptes import contrat as COMPTES¦from app.modules.comptes import contrat as COMPTES\nfrom app.modules.comptes import rangement as _RG  # noqa: F401¦[A] la route n'importe des modules que leurs \`contrat\`"
# [B] pas fait = jamais refaits, même quand la méthode change (le trou du passage réel du 2026-12-05).
"$TE¦                or (monde.comptes is not None and await COMPTES.a_retablir(monde.comptes, dossier, monde.recueil))):¦                or False):¦[B] pas fait, méthode changée"
# [B] le référentiel n'entre plus dans la méthode.
"app/modules/comptes/coeur.py¦    if comptes.version_contrat != VERSION_CONTRAT or comptes.version_referentiel != referentiel()[\"version\"]:¦    if comptes.version_contrat != VERSION_CONTRAT:¦[B] pas fait, méthode changée"
# [B] une version déjà classée n'est jamais à refaire.
"$CT¦    if e is None or coeur.methode_perimee(e.comptes):¦    if e is None:¦[B] pas fait, méthode changée"
)
source "$(dirname "$0")/_negatif.sh"
run_mutations
