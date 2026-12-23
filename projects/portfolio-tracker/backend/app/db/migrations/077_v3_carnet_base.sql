-- Migration 077 — LA BASE D'UNE LIGNE AU CARNET (module « carnet », contrat 1.1.0).
-- Arbitrage et constat : `roadmap/V3/M8-recherche-ciblee.md` § « Le carnet de faits » (2026-12-23 : le point de départ d'une
-- ligne était rejugé à chaque passage). Éprouvée par `checks/negatif_carnet_persist.sh`.
--
-- ÉLARGIT deux CHECK de 076 : un genre de plus, « base » — ce que la ligne a vendu sur la dernière période publiée, encadré par
-- des faits du carnet. Aucune ligne existante n'est touchée. Réversible en remettant le CHECK de 076 (sans note « base »).

BEGIN;

ALTER TABLE public.carnet_notes DROP CONSTRAINT carnet_notes_forme;
ALTER TABLE public.carnet_notes ADD CONSTRAINT carnet_notes_forme CHECK (COALESCE(
    btrim(emetteur) <> '' AND btrim(cle) <> '' AND le ~ '^\d{4}-\d{2}-\d{2}$'
    AND genre IN ('fait', 'recherche', 'rature', 'base') AND jsonb_typeof(contenu) = 'object', false));

ALTER TABLE public.carnet_notes ADD CONSTRAINT carnet_notes_base CHECK (genre <> 'base' OR COALESCE(
    jsonb_typeof(contenu -> 'ligne') = 'array' AND jsonb_array_length(contenu -> 'ligne') = 2
    AND jsonb_typeof(contenu -> 'contient') = 'array' AND jsonb_array_length(contenu -> 'contient') > 0
    AND jsonb_typeof(contenu -> 'retranche') = 'array'
    AND (contenu ->> 'bas')::float8 > 0 AND (contenu ->> 'bas')::float8 <= (contenu ->> 'central')::float8
    AND (contenu ->> 'central')::float8 <= (contenu ->> 'haut')::float8
    AND contenu ->> 'debut' < contenu ->> 'fin' AND btrim(contenu ->> 'motif') <> '' AND btrim(contenu ->> 'auteur') <> '', false));

COMMIT;
