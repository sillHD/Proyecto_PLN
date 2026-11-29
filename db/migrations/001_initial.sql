-- T02: migracion inicial de dominio (prototipo SQLite).
-- Estado: propuesta compatible con el PLAN.md; su aprobacion se registrara en T20.
-- Unidades de esta primera migracion: piezas enteras.
-- NO incluye operaciones confirmadas, autenticacion ni auditoria: pertenecen a T04.
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

CREATE TABLE product_references (
    reference_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    unit TEXT NOT NULL DEFAULT 'piece' CHECK (unit = 'piece'),
    specification_revision TEXT,
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1)
);

CREATE TABLE lots (
    lot_id TEXT PRIMARY KEY,
    reference_id TEXT NOT NULL,
    manufactured_at TEXT,
    updated_at TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    FOREIGN KEY (reference_id) REFERENCES product_references(reference_id),
    UNIQUE (lot_id, reference_id)
);

CREATE TABLE locations (
    location_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    location_type TEXT NOT NULL CHECK (
        location_type IN ('storage', 'quarantine', 'unassigned')
    ),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

CREATE TABLE orders (
    order_id TEXT PRIMARY KEY,
    order_status TEXT NOT NULL CHECK (
        order_status IN ('pending', 'preparing', 'ready', 'dispatched', 'cancelled')
    ),
    original_committed_at TEXT NOT NULL,
    scheduled_at TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1)
);

CREATE TABLE order_lines (
    order_line_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL,
    reference_id TEXT NOT NULL,
    required_quantity INTEGER NOT NULL CHECK (required_quantity > 0),
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (reference_id) REFERENCES product_references(reference_id),
    UNIQUE (order_line_id, reference_id)
);

CREATE TABLE allocations (
    allocation_id TEXT PRIMARY KEY,
    order_line_id TEXT NOT NULL,
    lot_id TEXT NOT NULL,
    reference_id TEXT NOT NULL,
    committed_quantity INTEGER NOT NULL CHECK (committed_quantity > 0),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    FOREIGN KEY (order_line_id, reference_id)
        REFERENCES order_lines(order_line_id, reference_id),
    FOREIGN KEY (lot_id, reference_id)
        REFERENCES lots(lot_id, reference_id),
    UNIQUE (allocation_id, lot_id)
);

-- Cada fila es una particion FISICA del lote, por ubicacion,
-- calidad y asignacion opcional. Una asignacion NO suma inventario:
-- solo vincula piezas ya contadas con un pedido.
CREATE TABLE stock_partitions (
    partition_id TEXT PRIMARY KEY,
    lot_id TEXT NOT NULL,
    location_id TEXT NOT NULL,
    quality_status TEXT NOT NULL CHECK (
        quality_status IN ('pending_inspection', 'conforming', 'nonconforming', 'held')
    ),
    allocation_id TEXT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    updated_at TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    FOREIGN KEY (lot_id) REFERENCES lots(lot_id),
    FOREIGN KEY (location_id) REFERENCES locations(location_id),
    FOREIGN KEY (allocation_id, lot_id)
        REFERENCES allocations(allocation_id, lot_id)
);

-- Evita duplicar particiones equivalentes (NULL = pieza libre).
CREATE UNIQUE INDEX ux_partition_identity ON stock_partitions (
    lot_id, location_id, quality_status, COALESCE(allocation_id, '')
);
CREATE INDEX ix_partition_lot ON stock_partitions(lot_id);
CREATE INDEX ix_allocations_line ON allocations(order_line_id);

COMMIT;
