-- Migration 074 — LES LIGNES DE LA SOCIÉTÉ DANS LE CLASSEUR (module M7 « classeur », lot 5).
-- Dossier : `roadmap/V3/M7-modele-entreprise.md` §6 (arbitrages du 2026-12-21 : le bas du classeur — besoin en fonds de
-- roulement, trésorerie et financement, actions et dilution, flux de trésorerie disponible, repères de l'année 1).
-- Contrat : `app/modules/classeur/contrat.py` 1.3.0 (`GENRES_DE_LIGNE` : revenu, cout, societe) ; ce CHECK en est la
-- projection. Éprouvée sur une base jetable (`checks/check_classeur_persist.py`, `checks/negatif_classeur_persist.sh`).
--
-- ÉLARGIT un CHECK de 071 : le genre « societe » rejoint « revenu » et « cout ». Aucune ligne existante n'est touchée
-- (toutes ont l'un des deux anciens genres, donc satisfont le nouveau CHECK). Réversible en remettant le CHECK de 071.
--
-- CE QUE FERAIT UN VRAI FONDS
--   Le classeur ne s'arrête pas aux coûts : l'actionnaire possède une trésorerie, subit une dilution, reçoit un flux
--   disponible. Ces lignes se classent avec le reste ; une ligne d'un genre inconnu reste refusée.

BEGIN;

ALTER TABLE public.chiffrage_classeurs DROP CONSTRAINT chiffrage_classeurs_lignes;

ALTER TABLE public.chiffrage_classeurs ADD CONSTRAINT chiffrage_classeurs_lignes CHECK (COALESCE(
    jsonb_typeof(contenu -> 'classeur' -> 'lignes') = 'array'
    AND jsonb_array_length(contenu -> 'classeur' -> 'lignes') = jsonb_array_length(jsonb_path_query_array(contenu,
        '$.classeur.lignes[*] ? ((@.genre == "revenu" || @.genre == "cout" || @.genre == "societe")
                                 && @.methodes.type() == "array" && @.methodes.size() > 0)')), false));

COMMENT ON CONSTRAINT chiffrage_classeurs_lignes ON public.chiffrage_classeurs IS
    'Une ligne a un genre connu (revenu, cout, societe — migration 074) et au moins une méthode.';

COMMIT;
