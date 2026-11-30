-- T02: una referencia medida en piezas no puede tener cantidades fraccionarias.
-- Se comprueba el estado anterior y se impiden cantidades fraccionarias futuras.
-- No altera 001, 002 ni 003 y no elimina registros.
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

CREATE TEMP TABLE migration_004_quantity_check (
    invalid_rows INTEGER NOT NULL CHECK (invalid_rows = 0)
);
INSERT INTO migration_004_quantity_check(invalid_rows)
SELECT
  (SELECT COUNT(*) FROM order_lines WHERE typeof(required_quantity) <> 'integer') +
  (SELECT COUNT(*) FROM allocations WHERE typeof(committed_quantity) <> 'integer') +
  (SELECT COUNT(*) FROM stock_partitions WHERE typeof(quantity) <> 'integer') +
  (SELECT COUNT(*) FROM operation_proposals WHERE typeof(quantity) <> 'integer') +
  (SELECT COUNT(*) FROM inventory_movements WHERE typeof(quantity) <> 'integer');
DROP TABLE migration_004_quantity_check;

CREATE TRIGGER t04_order_lines_insert_int BEFORE INSERT ON order_lines
FOR EACH ROW WHEN typeof(NEW.required_quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T02: cantidad solicitada debe ser entera'); END;
CREATE TRIGGER t04_order_lines_update_int BEFORE UPDATE OF required_quantity ON order_lines
FOR EACH ROW WHEN typeof(NEW.required_quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T02: cantidad solicitada debe ser entera'); END;

CREATE TRIGGER t04_allocations_insert_int BEFORE INSERT ON allocations
FOR EACH ROW WHEN typeof(NEW.committed_quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T02: cantidad comprometida debe ser entera'); END;
CREATE TRIGGER t04_allocations_update_int BEFORE UPDATE OF committed_quantity ON allocations
FOR EACH ROW WHEN typeof(NEW.committed_quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T02: cantidad comprometida debe ser entera'); END;

CREATE TRIGGER t04_stock_insert_int BEFORE INSERT ON stock_partitions
FOR EACH ROW WHEN typeof(NEW.quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T02: existencia debe ser entera'); END;
CREATE TRIGGER t04_stock_update_int BEFORE UPDATE OF quantity ON stock_partitions
FOR EACH ROW WHEN typeof(NEW.quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T02: existencia debe ser entera'); END;

CREATE TRIGGER t04_proposal_insert_int BEFORE INSERT ON operation_proposals
FOR EACH ROW WHEN typeof(NEW.quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T02: propuesta debe usar piezas enteras'); END;
CREATE TRIGGER t04_proposal_update_int BEFORE UPDATE OF quantity ON operation_proposals
FOR EACH ROW WHEN typeof(NEW.quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T02: propuesta debe usar piezas enteras'); END;

CREATE TRIGGER t04_movement_insert_int BEFORE INSERT ON inventory_movements
FOR EACH ROW WHEN typeof(NEW.quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T02: movimiento debe usar piezas enteras'); END;
CREATE TRIGGER t04_movement_update_int BEFORE UPDATE OF quantity ON inventory_movements
FOR EACH ROW WHEN typeof(NEW.quantity) <> 'integer'
BEGIN SELECT RAISE(ABORT, 'T02: movimiento debe usar piezas enteras'); END;

COMMIT;
