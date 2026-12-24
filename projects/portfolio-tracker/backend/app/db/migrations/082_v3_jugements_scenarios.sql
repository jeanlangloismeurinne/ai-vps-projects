-- 082 — M9 lot 3 (2026-12-24) : un troisième genre de passage, « scenarios » (si la thèse est fausse : les causes, et les jugements de M8 que chacune touche).
-- La forme de `jugements_passages` (081) est reprise à l'identique, le genre en plus. Aucune ligne touchée. Appliquer avant le code qui l'écrit.

BEGIN;

ALTER TABLE public.jugements_passages DROP CONSTRAINT jugements_passages_forme;
ALTER TABLE public.jugements_passages ADD CONSTRAINT jugements_passages_forme CHECK (
    btrim(emetteur) <> '' AND btrim(vu) <> '' AND le ~ '^\d{4}-\d{2}-\d{2}$'
    AND nature IN ('liens', 'rejuger', 'scenarios') AND issue IN ('commence', 'fait', 'echec')
    AND usd >= 0 AND usd < 1000 AND commence_a > 0 AND jsonb_typeof(contenu) = 'array'
    AND (issue <> 'echec' OR btrim(motif) <> '') AND (issue <> 'commence' OR usd = 0));

COMMIT;
