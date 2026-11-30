-- T17: snapshots inmutables para gráficos, narrativa y exportaciones reproducibles.
-- Se guardan resultados descriptivos, NO se altera inventario ni la auditoría.
-- Este archivo se aplica por backend.migrate; no modificar las migraciones 001-005.
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

CREATE TABLE analysis_snapshots (
    analysis_id TEXT PRIMARY KEY,
    snapshot_id TEXT NOT NULL UNIQUE,
    generated_at TEXT NOT NULL,
    payload_json TEXT NOT NULL CHECK (json_valid(payload_json)),
    CHECK (length(analysis_id) = 20 AND substr(analysis_id, 1, 4) = 'ANL-'),
    CHECK (substr(snapshot_id, 1, 7) = 'sha256:')
);

-- El historial estadístico no puede reescribirse después de guardarse.
CREATE TRIGGER analysis_snapshots_immutable_update
BEFORE UPDATE ON analysis_snapshots
BEGIN SELECT RAISE(ABORT, 'Snapshot de análisis inmutable'); END;
CREATE TRIGGER analysis_snapshots_immutable_delete
BEFORE DELETE ON analysis_snapshots
BEGIN SELECT RAISE(ABORT, 'Snapshot de análisis inmutable'); END;

COMMIT;
