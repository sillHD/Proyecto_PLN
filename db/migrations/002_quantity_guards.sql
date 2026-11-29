-- T02: protecciones adicionales de cantidades para el prototipo SQLite.
-- Aplicar DESPUES de 001_initial.sql sobre una DB nueva o migrada.
-- No modifica tablas existentes ni la migracion 001 ya publicada.
-- Los movimientos atomicos, permisos y control transaccional integral corresponden a T04.
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

-- Un pedido no puede tener mas unidades comprometidas que las solicitadas
-- en una linea, aunque las asignaciones procedan de distintos lotes.
CREATE TRIGGER trg_allocation_insert_within_order_line
BEFORE INSERT ON allocations
FOR EACH ROW
WHEN (
    (SELECT COALESCE(SUM(committed_quantity), 0)
       FROM allocations WHERE order_line_id = NEW.order_line_id)
    + NEW.committed_quantity
) > (
    SELECT required_quantity FROM order_lines
    WHERE order_line_id = NEW.order_line_id
)
BEGIN
    SELECT RAISE(ABORT, 'T02: asignaciones exceden cantidad de la linea');
END;

CREATE TRIGGER trg_allocation_update_within_order_line
BEFORE UPDATE OF order_line_id, committed_quantity ON allocations
FOR EACH ROW
WHEN (
    (SELECT COALESCE(SUM(committed_quantity), 0)
       FROM allocations
      WHERE order_line_id = NEW.order_line_id
        AND allocation_id <> OLD.allocation_id)
    + NEW.committed_quantity
) > (
    SELECT required_quantity FROM order_lines
    WHERE order_line_id = NEW.order_line_id
)
BEGIN
    SELECT RAISE(ABORT, 'T02: asignaciones exceden cantidad de la linea');
END;

-- Tampoco se puede reducir retroactivamente la demanda por debajo
-- de las unidades ya comprometidas.
CREATE TRIGGER trg_order_line_update_preserves_allocations
BEFORE UPDATE OF required_quantity ON order_lines
FOR EACH ROW
WHEN NEW.required_quantity < (
    SELECT COALESCE(SUM(committed_quantity), 0)
    FROM allocations WHERE order_line_id = OLD.order_line_id
)
BEGIN
    SELECT RAISE(ABORT, 'T02: cantidad solicitada menor que comprometida');
END;

-- Las particiones vinculadas a una asignacion (conformes O retenidas)
-- no pueden sumar mas que la cantidad comprometida en esa asignacion.
CREATE TRIGGER trg_partition_insert_within_allocation
BEFORE INSERT ON stock_partitions
FOR EACH ROW
WHEN NEW.allocation_id IS NOT NULL AND (
    (SELECT COALESCE(SUM(quantity), 0)
       FROM stock_partitions WHERE allocation_id = NEW.allocation_id)
    + NEW.quantity
) > (
    SELECT committed_quantity FROM allocations
    WHERE allocation_id = NEW.allocation_id
)
BEGIN
    SELECT RAISE(ABORT, 'T02: particiones exceden cantidad comprometida');
END;

CREATE TRIGGER trg_partition_update_within_allocation
BEFORE UPDATE OF allocation_id, quantity ON stock_partitions
FOR EACH ROW
WHEN NEW.allocation_id IS NOT NULL AND (
    (SELECT COALESCE(SUM(quantity), 0)
       FROM stock_partitions
      WHERE allocation_id = NEW.allocation_id
        AND partition_id <> OLD.partition_id)
    + NEW.quantity
) > (
    SELECT committed_quantity FROM allocations
    WHERE allocation_id = NEW.allocation_id
)
BEGIN
    SELECT RAISE(ABORT, 'T02: particiones exceden cantidad comprometida');
END;

CREATE TRIGGER trg_allocation_update_preserves_partitions
BEFORE UPDATE OF committed_quantity ON allocations
FOR EACH ROW
WHEN NEW.committed_quantity < (
    SELECT COALESCE(SUM(quantity), 0)
    FROM stock_partitions WHERE allocation_id = OLD.allocation_id
)
BEGIN
    SELECT RAISE(ABORT, 'T02: asignacion menor que particiones asociadas');
END;

COMMIT;
