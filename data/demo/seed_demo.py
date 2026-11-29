"""T03: datos SINTETICOS reproducibles para una DB de demostracion SQLite.

NO se ejecuta al importar y nunca carga datos en la base productiva.
Ejemplo en un entorno Python:
  python data/demo/seed_demo.py --database data/demo/demo_inventory.sqlite3
  python data/demo/seed_demo.py --database data/demo/demo_inventory.sqlite3 --reset-demo

El segundo comando sustituye EXCLUSIVAMENTE la DB ficticia con nombre
``data/demo/demo_inventory.sqlite3`` y requiere confirmacion explicita.
"""

import argparse
import os
import sqlite3
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEMO_FILE = ROOT / "data" / "demo" / "demo_inventory.sqlite3"

MIGRATIONS = (
    ROOT / "db" / "migrations" / "001_initial.sql",
    ROOT / "db" / "migrations" / "002_quantity_guards.sql",
    ROOT / "db" / "migrations" / "003_confirmed_operations.sql",
)
DEMO_INSTANT = "2026-11-29T12:00:00Z"


def migrate(connection):
    """Aplica las dos migraciones T02 sobre una DB NUEVA y vacia."""
    connection.execute("PRAGMA foreign_keys = ON")
    for path in MIGRATIONS:
        connection.executescript(path.read_text(encoding="utf-8"))


def seed(connection):
    """Carga el conjunto determinista sin usar hora actual ni fuentes externas."""
    with connection:
        connection.executemany(
            "INSERT INTO product_references(reference_id,name,unit,specification_revision) VALUES (?,?,?,?)",
            [
                ("REF-001", "Soporte metalico de fijacion (FICTICIO)", "piece", "DEMO-R1"),
                ("REF-002", "Eje torneado B (FICTICIO)", "piece", "DEMO-R1"),
                ("REF-003", "Placa de montaje C (FICTICIO)", "piece", "DEMO-R1"),
            ],
        )
        connection.executemany(
            "INSERT INTO lots(lot_id,reference_id,manufactured_at,updated_at) VALUES (?,?,?,?)",
            [
                ("L-025", "REF-001", "2026-11-20T12:00:00Z", DEMO_INSTANT),
                ("L-026", "REF-001", "2026-11-22T12:00:00Z", DEMO_INSTANT),
                ("L-027", "REF-001", "2026-11-23T12:00:00Z", DEMO_INSTANT),
                ("L-030", "REF-002", "2026-11-24T12:00:00Z", DEMO_INSTANT),
                ("L-031", "REF-002", "2026-11-24T12:00:00Z", DEMO_INSTANT),
                ("L-032", "REF-001", None, DEMO_INSTANT),
                ("L-033", "REF-003", "2026-11-25T12:00:00Z", DEMO_INSTANT),
            ],
        )
        connection.executemany(
            "INSERT INTO locations(location_id,name,location_type,active) VALUES (?,?,?,?)",
            [
                ("BOD-01", "Estante principal DEMO", "storage", 1),
                ("CUAR-01", "Zona de cuarentena DEMO", "quarantine", 1),
                ("SIN-UBICAR", "Ubicacion desconocida (no es ubicacion fisica)", "unassigned", 1),
            ],
        )
        connection.executemany(
            "INSERT INTO orders(order_id,order_status,original_committed_at,scheduled_at) VALUES (?,?,?,?)",
            [
                ("P-018", "preparing", "2026-12-03T15:00:00Z", "2026-12-03T15:00:00Z"),
                ("P-019", "pending", "2026-12-04T15:00:00Z", "2026-12-04T15:00:00Z"),
            ],
        )
        connection.executemany(
            "INSERT INTO order_lines(order_line_id,order_id,reference_id,required_quantity) VALUES (?,?,?,?)",
            [
                ("LINE-018-1", "P-018", "REF-001", 30),
                ("LINE-019-1", "P-019", "REF-003", 7),
            ],
        )
        connection.execute(
            "INSERT INTO allocations(allocation_id,order_line_id,lot_id,reference_id,committed_quantity) VALUES (?,?,?,?,?)",
            ("ALLOC-018-025", "LINE-018-1", "L-025", "REF-001", 30),
        )
        connection.executemany(
            "INSERT INTO stock_partitions(partition_id,lot_id,location_id,quality_status,allocation_id,quantity,updated_at) VALUES (?,?,?,?,?,?,?)",
            [
                ("STK-025-ASIG", "L-025", "BOD-01", "conforming", "ALLOC-018-025", 30, DEMO_INSTANT),
                ("STK-025-LIBRE", "L-025", "BOD-01", "conforming", None, 10, DEMO_INSTANT),
                ("STK-026-LIBRE", "L-026", "BOD-01", "conforming", None, 18, DEMO_INSTANT),
                ("STK-027-LIBRE", "L-027", "BOD-01", "conforming", None, 3, DEMO_INSTANT),
                ("STK-030-LIBRE", "L-030", "BOD-01", "conforming", None, 12, DEMO_INSTANT),
                ("STK-031-RET", "L-031", "CUAR-01", "held", None, 6, DEMO_INSTANT),
                ("STK-032-SINUB", "L-032", "SIN-UBICAR", "conforming", None, 2, DEMO_INSTANT),
                ("STK-033-RET", "L-033", "CUAR-01", "held", None, 7, DEMO_INSTANT),
            ],
        )


def create_demo_database(database_path, reset_demo=False):
    """Crea o reemplaza solo mediante permiso explicito la DB demo designada.

    Escribe primero en archivo temporal; ante error preserva la DB existente.
    """
    target = Path(database_path).resolve()
    allowed = DEMO_FILE.resolve()
    if target != allowed:
        raise ValueError("Por seguridad, solo se permite escribir data/demo/demo_inventory.sqlite3")
    if target.exists() and not reset_demo:
        raise FileExistsError("La DB demo ya existe; utilice --reset-demo para restaurarla explicitamente")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="t03-seed-", suffix=".sqlite3", dir=target.parent)
    os.close(fd)
    try:
        with sqlite3.connect(temporary) as connection:
            migrate(connection)
            seed(connection)
            got = connection.execute(
                "SELECT COALESCE(SUM(quantity),0) FROM stock_partitions WHERE lot_id='L-025'"
            ).fetchone()[0]
            if got != 40:
                raise RuntimeError("La prueba de integridad L-025 no coincide con 40 piezas")
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return target


def main():
    parser = argparse.ArgumentParser(description="Restaurar datos ficticios T03 solo en data/demo/")
    parser.add_argument("--database", default=str(DEMO_FILE))
    parser.add_argument("--reset-demo", action="store_true")
    options = parser.parse_args()
    output = create_demo_database(options.database, reset_demo=options.reset_demo)
    print(f"Base de demostracion preparada: {output.name} (solo datos ficticios)")


if __name__ == "__main__":
    main()
