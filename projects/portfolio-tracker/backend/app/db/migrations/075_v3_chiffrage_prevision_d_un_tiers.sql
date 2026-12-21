-- Migration 075 — LA PRÉVISION D'UN TIERS DANS LE CLASSEUR (module M7 « classeur », lot 7 : le consensus des analystes).
-- Dossier : `roadmap/V3/M7-modele-entreprise.md` §8 (arbitrage du 2026-12-21 : un agrégateur gratuit d'abord, la presse
-- ensuite, jamais une offre payante). Contrat : `app/modules/classeur/contrat.py` 1.4.0 (`ORIGINES` : + « prevu_par_un_tiers »)
-- ; ce CHECK en est la projection. Éprouvée sur une base jetable (`checks/check_classeur_persist.py`,
-- `checks/negatif_classeur_persist.sh`).
--
-- ÉLARGIT un CHECK de 071 : une case peut porter la prévision d'un tiers — trois valeurs ORDONNÉES (bas ≤ central ≤
-- haut, la plus basse, la moyenne, la plus haute des analystes) et au moins une pièce (le document du consensus rangé par
-- M2). Aucune ligne existante n'est touchée (aucune ne porte cette origine, toutes satisfont l'ancienne forme, reprise
-- telle quelle). Réversible en remettant le CHECK de 071.
--
-- CE QUE FERAIT UN VRAI FONDS
--   Le consensus n'est ni un chiffre publié par la société ni une hypothèse de l'analyste : c'est la prévision d'autres
--   analystes, avec sa fourchette, son fournisseur et sa date. Il se classe comme tel ; sans sa pièce ou avec une
--   fourchette à l'envers, il n'entre pas au classeur.

BEGIN;

ALTER TABLE public.chiffrage_classeurs DROP CONSTRAINT chiffrage_classeurs_cases;

ALTER TABLE public.chiffrage_classeurs ADD CONSTRAINT chiffrage_classeurs_cases CHECK (COALESCE(
    jsonb_typeof(contenu -> 'classeur' -> 'cases') = 'array'
    AND jsonb_array_length(contenu -> 'classeur' -> 'cases') = jsonb_array_length(jsonb_path_query_array(contenu,
        '$.classeur.cases[*] ? (@.variable.type() == "string" && @.colonne.type() == "string"
           && @.ligne.type() == "array" && @.ligne.size() == 2 && @.pieces.type() == "array"
           && (((@.origine == "publie" && @.pieces.size() > 0)
                || ((@.origine == "par_difference" || @.origine == "difference_de_cumuls"
                     || @.origine == "calcule" || @.origine == "pas_encore_vendu")
                    && (@.pieces.size() > 0 || @.formule != "")))
               && @.central.type() == "number" && @.bas == @.central && @.haut == @.central
               || ((@.origine == "vide" || @.origine == "part_a_estimer")
                   && @.bas == null && @.central == null && @.haut == null)
               || (@.origine == "prevu_par_un_tiers" && @.pieces.size() > 0
                   && @.bas.type() == "number" && @.central.type() == "number" && @.haut.type() == "number"
                   && @.bas <= @.central && @.central <= @.haut)))')), false));

COMMENT ON CONSTRAINT chiffrage_classeurs_cases ON public.chiffrage_classeurs IS
    'Chaque case a une origine connue ; avec valeur, trois valeurs égales (publié avec pièce, calcul avec formule ou '
    'pièce) ; vide, aucune valeur ; prévision d''un tiers (migration 075) : trois valeurs ordonnées et sa pièce.';

COMMIT;
