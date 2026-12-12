#!/usr/bin/env bash
# TEST NÉGATIF de `check_filtres_lecture.py` — au moins une mutation par garde de la lecture des textes (M5,
# lot 2 : `roadmap/archive/V3-M5-filtres.md` §3), chacune exigeant exit≠0 + FAIL sur l'assert NOMMÉ + bilan atteint
# (harnais `_negatif.sh`).
#   bash checks/negatif_filtres_lecture.sh
set -u
cd "$(dirname "$0")/.." || exit 1
CHECK="checks/check_filtres_lecture.py"
L="app/modules/filtres/lecture.py"
C="app/modules/filtres/coeur.py"
J="app/modules/filtres/referentiel.json"
# La recherche en contexte vit chez M3 depuis le 2026-12-12 (détenteur unique, partagé avec M6) : ses gardes
# se mutent chez leur détenteur et rougissent ici, chez le lecteur.
P="app/modules/connaissance/passages.py"

mutations=(
# [L1] l'ordre et l'écart ne sont plus exigés : les mots épars passent.
"$P¦            if not _dans_l_ordre(forme, _mots(texte), int(lecture[\"mots_intercales_max\"])):¦            if False:¦[L1] mots épars dans une ligne"
# [L1] l'ordre n'est plus exigé (chaque mot cherché depuis le début de la ligne) : les mots dans le désordre passent.
"$P¦            suivant = next((i for i in range(position + 1, min(len(mots), position + 2 + ecart))¦            suivant = next((i for i in range(0, min(len(mots), position + 2 + ecart))¦[L1] mots épars dans une ligne"
# [L1] un mot court vaut pour tout mot qui commence par lui (« b » → « by »).
"$P¦    return mot == attendu or (len(attendu) >= 4 and mot.startswith(attendu))¦    return mot.startswith(attendu)¦[L1] un mot court de l'expression"
# [L1] l'écart n'est plus borné : des mots éloignés forment l'expression.
"$P¦            suivant = next((i for i in range(position + 1, min(len(mots), position + 2 + ecart))¦            suivant = next((i for i in range(position + 1, len(mots))¦[L1] les mots de l'expression trop éloignés"
# [L1] retour à l'expression d'un seul tenant (aucun mot intercalé) : la prévision qualifiée n'est plus vue.
"$J¦    \"mots_intercales_max\": 5,¦    \"mots_intercales_max\": 0,¦[L1] des qualificatifs entre les mots"
# [L1] la forme nominale retirée du vocabulaire : « operating expense guidance » n'est plus vue.
"$J¦          \"expense guidance\",¦¦[L1] la prévision sous sa forme nominale"
# [F3] la plus récente ne fait plus foi : les deux rapports sont cités.
"$L¦        constats = _la_plus_recente_fait_foi(constats, sujet)¦        pass¦[F3] la même déclaration dans deux rapports"
# [L1] la phrase répétée est gardée dans le plus ancien dépôt.
"$P¦            if deja is None or (cle[1], cle[0]) < (deja[0][1], deja[0][0]):¦            if deja is None or (cle[1], cle[0]) > (deja[0][1], deja[0][0]):¦[L1] la même phrase dans deux dépôts"
# [L1] plus de lignes voisines.
"$P¦        debut, fin = _fenetre(lignes, p.ligne, int(lecture[\"lignes_voisines\"]), int(lecture[\"caracteres_voisins\"]))¦        debut, fin = p.ligne, p.ligne¦[L1] le passage est montré avec ses lignes voisines"
# [L1] plus de plafond.
"$P¦        if len(passages) >= int(lecture[\"passages_max\"]):¦        if False:¦[L1] le nombre de passages montrés est plafonné"
# [L1] le plafond s'applique avant la fusion des fenêtres (SpaceX : 6 passages au lieu de 12).
"$P¦    ordonnes = [p for _, p in sorted(retenus.values(), key=lambda x: x[0])]¦    ordonnes = [p for _, p in sorted(retenus.values(), key=lambda x: x[0])][:6]¦[L1] le nombre de passages montrés est plafonné"
# [L1] le modèle est appelé même sans passage.
"$L¦        if not passages:¦        if False:¦[L1] sans passage : aucun appel au modèle"
# [L2] un passage inconnu est accepté (le premier montré à sa place).
"$L¦        if p is None:¦        if p is None and False:¦[L2] passage inconnu"
# [L2] une nature hors liste passe.
"$L¦        n = sujet[\"natures\"].get(nature)¦        n = sujet[\"natures\"].get(nature) or next(iter(sujet[\"natures\"].values()))¦[L2] nature hors de la liste"
# [L2] la phrase n'est plus confrontée au passage montré.
"$L¦        if not phrase.strip() or K.normaliser(phrase) not in K.normaliser(p[\"texte\"]):¦        if not phrase.strip():¦[L2] phrase paraphrasée"
# [L2] le montant n'est plus confronté à la phrase citée.
"$L¦            if not ecrit.strip() or K.normaliser(ecrit) not in K.normaliser(phrase):¦            if not ecrit.strip():¦[L2] montant non écrit dans la phrase"
# [L2] une fourchette se lit comme un montant (le premier nombre).
"$L¦    if len(trouves) != 1:¦    if not trouves:¦[L2] montant relevé par le code"
# [L2] un refus de M3 fait tomber toute la lecture.
"$L¦            refuses.append(f\"constat {i} : citation refusée par la base de connaissance — {exc}\")¦            raise¦[L2] passage inconnu"
# [L2] un échec du modèle n'est plus compté.
"$L¦            if isinstance(d, Depense):¦            if False:¦[L2] échec du modèle : nommé, sa dépense comptée"
# [F1] le niveau ne vient plus du référentiel.
"$L¦            sujet=sujet_id, nature=nature, libelle=str(n[\"libelle\"]), niveau=n.get(\"niveau\"), montant=valeur,¦            sujet=sujet_id, nature=nature, libelle=str(n[\"libelle\"]), niveau=\"a_surveiller\" if n.get(\"niveau\") else None, montant=valeur,¦[F1] changer le niveau d'une nature"
# [F1] un niveau inconnu passe.
"$C¦                if n.get(\"niveau\") not in niveaux_permis:¦                if False:¦[F1] paramètres de lecture incohérents refusés : niveau inconnu"
# [F1] un montant hors de l'autonomie passe.
"$C¦                if n.get(\"montant\") and sujet[\"filtre\"] != \"autonomie\":¦                if False:¦[F1] paramètres de lecture incohérents refusés : montant"
# [F2] un doute sur la continuité se perd quand les comptes ne mesurent pas l'autonomie.
"$C¦    if f.niveau not in (F.NON_EXAMINE, F.SANS_OBJET) or lu is None:¦    if True:¦[F2] fictif, sans comptes de douze mois"
# [F3] la prévision lue n'est plus transmise à l'autonomie.
"$C¦        prevision = _prevision_lue(lu_autonomie)¦        prevision = None¦[F3] fictif : la prévision lue"
# [F3] la prévision lue retient la borne basse (la plus faible des prévisions).
"$C¦    c = max(chiffrees, key=lambda c: (c.piece.origines[0].get(\"publie_le\") or \"\", c.montant))¦    c = min(chiffrees, key=lambda c: c.montant)¦[F3] fictif : deux prévisions dans le même document"
# [F3] une prévision à la main ET une lecture passent.
"$C¦    if lu_autonomie is not None and prevision is not None:¦    if False:¦[F3] une prévision donnée à la main ET une lecture"
# [F5] sans constat qui tranche, le filtre dit « rien ».
"$C¦        return F.Filtre(fid, lib, F.NON_EXAMINE, mesure=mesure, pieces=pieces, raison=(¦        return F.Filtre(fid, lib, F.RIEN_A_SIGNALER, mesure=mesure, pieces=pieces, raison=(¦[F5] fictif : le modèle ne trouve rien"
# [F5] une information (restriction usuelle) fixe un niveau.
"$C¦    tranchent = [c for c in lu.constats if c.niveau is not None]¦    tranchent = list(lu.constats)¦[F5] fictif : une restriction usuelle seule ne tranche pas"
# [F11] la dépense ne passe plus aux filtres.
"$C¦                     depense=lectures.depense if lectures else F.Depense())¦                     depense=F.Depense())¦[F11] fictif : la dépense des trois lectures"
# [F11] la date de lecture sort de l'empreinte.
"app/modules/filtres/contrat.py¦            filtres.comptes_document, filtres.lecture_modele, filtres.lecture_le)¦            filtres.comptes_document)¦[F11] le modèle et la date"
# [R] le vocabulaire ne trouve plus la phrase RVMD « aucun covenant financier ». Depuis la recherche par
# proximité (lot 4), elle a DEUX chemins : « financial covenant », et la fenêtre voisine de « events of default »
# (mesuré : retirer l'une seule ne la fait pas disparaître) — la mutation coupe les deux.
"$P¦        forme = _mots(expression)¦        forme = [\"\\0\"] if expression in (\"financial covenant\", \"event of default\") else _mots(expression)¦[R] RVMD clauses"
)
HOTE_SI_SANS_CONTENEUR=0
source "$(dirname "$0")/_negatif.sh"
run_mutations
