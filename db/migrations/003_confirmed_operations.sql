-- T04: propuestas y confirmaciones persistentes para bloqueo parcial (SQLite).
-- Aplicar despues de 001 y 002. No ejecutar una migracion mas de una vez.
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

CREATE TABLE operation_proposals (
    operation_id TEXT PRIMARY KEY,
    operation_type TEXT NOT NULL CHECK(operation_type='block_quantity'),
    actor_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    lot_id TEXT NOT NULL REFERENCES lots(lot_id),
    allocation_id TEXT NOT NULL REFERENCES allocations(allocation_id),
    source_partition_id TEXT NOT NULL,
    target_location_id TEXT NOT NULL REFERENCES locations(location_id),
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    reason TEXT NOT NULL CHECK(length(trim(reason)) > 0),
    expected_lot_version INTEGER NOT NULL CHECK(expected_lot_version > 0),
    expected_partition_version INTEGER NOT NULL CHECK(expected_partition_version > 0),
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'confirmed')),
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    confirmed_at TEXT,
    result_json TEXT
);
CREATE INDEX ix_operations_lot ON operation_proposals(lot_id, status);

CREATE TABLE inventory_movements (
    movement_id TEXT PRIMARY KEY,
    operation_id TEXT NOT NULL UNIQUE REFERENCES operation_proposals(operation_id),
    lot_id TEXT NOT NULL REFERENCES lots(lot_id),
    allocation_id TEXT NOT NULL REFERENCES allocations(allocation_id),
    source_partition_id TEXT NOT NULL,
    target_partition_id TEXT NOT NULL,
    from_location_id TEXT NOT NULL,
    to_location_id TEXT NOT NULL,
    from_quality TEXT NOT NULL,
    to_quality TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    actor_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE audit_events (
    audit_id TEXT PRIMARY KEY,
    operation_id TEXT NOT NULL UNIQUE REFERENCES operation_proposals(operation_id),
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL,
    before_json TEXT NOT NULL,
    after_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE operation_idempotency (
    idempotency_key TEXT PRIMARY KEY,
    operation_id TEXT NOT NULL REFERENCES operation_proposals(operation_id),
    actor_id TEXT NOT NULL,
    request_fingerprint TEXT NOT NULL,
    response_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
COMMIT;
