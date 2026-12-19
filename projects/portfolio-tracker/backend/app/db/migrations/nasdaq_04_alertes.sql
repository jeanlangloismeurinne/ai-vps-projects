-- Suivi NASDAQ, phase 3 (2026-12-19) : alertes « bénéfices en recul » envoyées pour la liste suivie.
-- Une ligne par épisode ; ouverte (closed_at NULL) tant que le recul dure, fermée au retour au sain (réarme l'alerte).
-- Appliquée à la main : docker cp f.sql shared-postgres:/tmp/ && docker exec shared-postgres psql -U admin -d db_portfolio -f /tmp/f.sql

CREATE TABLE IF NOT EXISTS nasdaq_alerts (
    id         SERIAL PRIMARY KEY,
    ticker     TEXT NOT NULL,
    kind       TEXT NOT NULL,                -- 'recul'
    since      TEXT,                         -- premier mois de l'épisode (AAAA-MM) au moment de l'envoi
    drop_pct   DOUBLE PRECISION,             -- recul au moment de l'envoi (−0,19 = −19 %) ; NULL si passé en perte
    sent_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    closed_at  TIMESTAMPTZ
);
-- Une seule alerte ouverte par titre et par sorte : la garde contre un double envoi.
CREATE UNIQUE INDEX IF NOT EXISTS nasdaq_alerts_open ON nasdaq_alerts (ticker, kind) WHERE closed_at IS NULL;
