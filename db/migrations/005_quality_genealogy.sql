-- T17: genealogia metalmecanica, inspecciones unitarias y composicion de envios.
-- Las inspecciones NO son existencias nuevas; los vinculos de origen NO atribuyen
-- causalidad ni reparten unidades terminadas entre proveedores.
-- Agrega tablas; nunca altera ni elimina las tablas operativas 001-004.
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

CREATE TABLE quality_suppliers (
    supplier_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    demo_only INTEGER NOT NULL DEFAULT 1 CHECK (demo_only IN (0,1))
);
CREATE TABLE raw_material_batches (
    material_batch_id TEXT PRIMARY KEY,
    supplier_id TEXT,
    material_code TEXT NOT NULL,
    received_at TEXT NOT NULL,
    FOREIGN KEY (supplier_id) REFERENCES quality_suppliers(supplier_id)
);
CREATE TABLE fabrication_runs (
    fabrication_run_id TEXT PRIMARY KEY,
    process_code TEXT NOT NULL,
    shift_code TEXT,
    started_at TEXT NOT NULL
);
CREATE TABLE lot_genealogy (
    lot_id TEXT NOT NULL,
    material_batch_id TEXT NOT NULL,
    fabrication_run_id TEXT NOT NULL,
    PRIMARY KEY(lot_id, material_batch_id, fabrication_run_id),
    FOREIGN KEY (lot_id) REFERENCES lots(lot_id),
    FOREIGN KEY (material_batch_id) REFERENCES raw_material_batches(material_batch_id),
    FOREIGN KEY (fabrication_run_id) REFERENCES fabrication_runs(fabrication_run_id)
);
CREATE INDEX ix_genealogy_lot ON lot_genealogy(lot_id);

-- Una muestra representa UNA unidad identificada; la inspeccion no modifica stock.
CREATE TABLE quality_samples (
    sample_id TEXT PRIMARY KEY,
    lot_id TEXT NOT NULL,
    unit_tag TEXT NOT NULL,
    UNIQUE(lot_id, unit_tag),
    FOREIGN KEY (lot_id) REFERENCES lots(lot_id)
);

-- La composicion del envio es HISTORICA; esta tabla por si misma no despacha
-- ni sustrae stock. Los movimientos reales siguen la ruta autorizada T04.
CREATE TABLE quality_shipments (
    shipment_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL,
    shipped_at TEXT NOT NULL,
    shipment_status TEXT NOT NULL CHECK (shipment_status IN ('completed', 'planned')),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);
CREATE TABLE quality_shipment_lines (
    shipment_line_id TEXT PRIMARY KEY,
    shipment_id TEXT NOT NULL,
    lot_id TEXT NOT NULL,
    shipped_quantity INTEGER NOT NULL CHECK (shipped_quantity > 0 AND typeof(shipped_quantity) = 'integer'),
    UNIQUE(shipment_id, lot_id),
    FOREIGN KEY (shipment_id) REFERENCES quality_shipments(shipment_id),
    FOREIGN KEY (lot_id) REFERENCES lots(lot_id)
);

CREATE TABLE inspection_events (
    inspection_id TEXT PRIMARY KEY,
    sample_id TEXT NOT NULL,
    inspection_stage TEXT NOT NULL CHECK (
        inspection_stage IN ('incoming', 'in_process', 'pre_dispatch', 'post_dispatch')
    ),
    inspected_at TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('conforming','nonconforming')),
    shipment_line_id TEXT,
    CHECK ((inspection_stage = 'post_dispatch') = (shipment_line_id IS NOT NULL)),
    UNIQUE(sample_id, inspection_stage, inspected_at),
    FOREIGN KEY (sample_id) REFERENCES quality_samples(sample_id),
    FOREIGN KEY (shipment_line_id) REFERENCES quality_shipment_lines(shipment_line_id)
);
CREATE INDEX ix_inspection_sample_stage ON inspection_events(sample_id, inspection_stage, inspected_at);
CREATE TABLE inspection_defects (
    inspection_id TEXT NOT NULL,
    defect_code TEXT NOT NULL,
    PRIMARY KEY (inspection_id, defect_code),
    FOREIGN KEY (inspection_id) REFERENCES inspection_events(inspection_id)
);

-- El numero de piezas asociadas a un envio no puede ser fraccionario aunque
-- SQLite permita conversiones implicitas entre REAL y INTEGER.
CREATE TRIGGER t17_shipment_int_insert BEFORE INSERT ON quality_shipment_lines
FOR EACH ROW WHEN typeof(NEW.shipped_quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T17: el envio utiliza piezas enteras'); END;
CREATE TRIGGER t17_shipment_int_update BEFORE UPDATE OF shipped_quantity ON quality_shipment_lines
FOR EACH ROW WHEN typeof(NEW.shipped_quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T17: el envio utiliza piezas enteras'); END;

-- Una inspeccion postdespacho solo puede referirse a una linea del mismo lote.
CREATE TRIGGER t17_inspection_shipment_insert BEFORE INSERT ON inspection_events
FOR EACH ROW WHEN NEW.shipment_line_id IS NOT NULL
AND (SELECT qs.lot_id FROM quality_samples qs WHERE qs.sample_id=NEW.sample_id)
 != (SELECT sl.lot_id FROM quality_shipment_lines sl WHERE sl.shipment_line_id=NEW.shipment_line_id)
BEGIN SELECT RAISE(ABORT, 'T17: el lote inspeccionado no coincide con el envio'); END;

COMMIT;
