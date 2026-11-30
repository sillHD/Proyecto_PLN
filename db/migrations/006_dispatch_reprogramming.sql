-- Ismael T11/T12: scheduling proposals and persistent external outbox.
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;
CREATE TABLE dispatch_proposals (
 operation_id TEXT PRIMARY KEY,
 actor_id TEXT NOT NULL, session_id TEXT NOT NULL,
 order_id TEXT NOT NULL REFERENCES orders(order_id),
 expected_version INTEGER NOT NULL CHECK(expected_version>0),
 start_at TEXT NOT NULL, end_at TEXT NOT NULL, reason TEXT NOT NULL,
 notify INTEGER NOT NULL CHECK(notify IN (0,1)), recipient TEXT,
 created_at TEXT NOT NULL, expires_at TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','confirmed')),
 result_json TEXT, confirmed_key TEXT UNIQUE
);
CREATE TABLE dispatch_audit (
 audit_id TEXT PRIMARY KEY, operation_id TEXT UNIQUE NOT NULL REFERENCES dispatch_proposals(operation_id),
 actor_id TEXT NOT NULL, before_json TEXT NOT NULL, after_json TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE dispatch_outbox (
 operation_id TEXT NOT NULL REFERENCES dispatch_proposals(operation_id),
 kind TEXT NOT NULL CHECK(kind IN ('calendar','telegram')),
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','in_flight','sent','failed','unknown')),
 payload_json TEXT NOT NULL, result_json TEXT, updated_at TEXT NOT NULL,
 PRIMARY KEY(operation_id,kind)
);
COMMIT;
