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
from contextlib import closing
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEMO_FILE = ROOT / "data" / "demo" / "demo_inventory.sqlite3"
DEMO_INSTANT = "2026-11-29T12:00:00Z"


def migrate(connection):
    """Aplica migraciones versionadas a la DB de demostracion sin reiniciarla."""
    # Permite ejecutar directamente `python data/demo/seed_demo.py` desde la raiz.
    import sys
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from backend.migrate import apply_migrations
    return apply_migrations(connection)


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
        # Compatibilidad con pruebas que restauran una base historica (001-003):
        # los fixtures T17 se cargan solo si la migracion 005 ya existe.
        if connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='quality_suppliers'").fetchone():
            seed_quality(connection)


def seed_quality(connection):
    """T17: muestras metalmecanicas SINTETICAS. No altera el inventario fisico."""
    connection.executemany(
        "INSERT INTO quality_suppliers(supplier_id,name) VALUES (?,?)",
        [("SUP-A", "Proveedor A DEMO"), ("SUP-B", "Proveedor B DEMO"),
         ("SUP-C", "Proveedor C DEMO")],
    )
    connection.executemany(
        "INSERT INTO raw_material_batches(material_batch_id,supplier_id,material_code,received_at) VALUES (?,?,?,?)",
        [("RM-A", "SUP-A", "ACERO-DEMO", "2026-11-18T10:00:00Z"),
         ("RM-B", "SUP-B", "ACERO-DEMO", "2026-11-19T10:00:00Z"),
         ("RM-C", "SUP-A", "BARRA-DEMO", "2026-11-20T10:00:00Z"),
         ("RM-D", "SUP-C", "BARRA-DEMO", "2026-11-21T10:00:00Z")],
    )
    connection.executemany(
        "INSERT INTO fabrication_runs(fabrication_run_id,process_code,shift_code,started_at) VALUES (?,?,?,?)",
        [("FAB-1", "corte", "dia", "2026-11-20T08:00:00Z"),
         ("FAB-2", "corte", "noche", "2026-11-22T08:00:00Z"),
         ("FAB-3", "torneado", "dia", "2026-11-24T08:00:00Z"),
         ("FAB-4", "torneado", "noche", "2026-11-24T09:00:00Z")],
    )
    connection.executemany(
        "INSERT INTO lot_genealogy(lot_id,material_batch_id,fabrication_run_id) VALUES (?,?,?)",
        [("L-025", "RM-A", "FAB-1"), ("L-026", "RM-B", "FAB-2"),
         ("L-027", "RM-A", "FAB-1"), ("L-030", "RM-C", "FAB-3"),
         ("L-031", "RM-C", "FAB-4"), ("L-031", "RM-D", "FAB-4"),
         ("L-033", "RM-D", "FAB-4")],
    )
    # P-017 es un pedido historico distinto de los pedidos pendientes P-018/P-019.
    connection.execute(
        "INSERT INTO orders(order_id,order_status,original_committed_at,scheduled_at) VALUES (?,?,?,?)",
        ("P-017", "dispatched", "2026-11-27T12:00:00Z", "2026-11-27T12:00:00Z"),
    )
    connection.execute(
        "INSERT INTO order_lines(order_line_id,order_id,reference_id,required_quantity) VALUES (?,?,?,?)",
        ("LINE-017-1", "P-017", "REF-002", 6),
    )
    connection.execute(
        "INSERT INTO quality_shipments(shipment_id,order_id,shipped_at,shipment_status) VALUES (?,?,?,?)",
        ("ENV-001", "P-017", "2026-11-27T13:00:00Z", "completed"),
    )
    connection.executemany(
        "INSERT INTO quality_shipment_lines(shipment_line_id,shipment_id,lot_id,shipped_quantity) VALUES (?,?,?,?)",
        [("ENV-001-030", "ENV-001", "L-030", 4),
         ("ENV-001-031", "ENV-001", "L-031", 2)],
    )
    samples = []
    for lot, count in (("L-025", 10), ("L-026", 8), ("L-027", 3),
                       ("L-030", 5), ("L-031", 3)):
        for number in range(1, count + 1):
            tag = f"U-{number:03d}"
            samples.append((f"SM-{lot}-{tag}", lot, tag))
    connection.executemany(
        "INSERT INTO quality_samples(sample_id,lot_id,unit_tag) VALUES (?,?,?)", samples,
    )
    inspections = []
    defects = []
    # Pre-despacho: L-025=2/10, L-026=1/8 (con una reinspeccion),
    # L-027=2/3, L-030=1/5 y L-031=2/3.
    bad = {"L-025": {2, 7}, "L-026": {3, 5}, "L-027": {1, 3},
           "L-030": {4}, "L-031": {1, 2}}
    for lot, number_of_units in (("L-025", 10), ("L-026", 8),
                                  ("L-027", 3), ("L-030", 5), ("L-031", 3)):
        for number in range(1, number_of_units + 1):
            sid = f"SM-{lot}-U-{number:03d}"
            iid = f"INSP-{lot}-{number:03d}"
            outcome = "nonconforming" if number in bad[lot] else "conforming"
            inspections.append((iid, sid, "pre_dispatch", "2026-11-26T10:00:00Z", outcome, None))
            if outcome == "nonconforming":
                defects.append((iid, "fisura" if lot != "L-031" else "marca_superficial"))
    # La misma pieza puede registrar dos defectos; el numerador NO se duplica.
    defects.append(("INSP-L-025-002", "rebaba"))
    # Reinspeccion: una unidad antes no conforme pasa a conforme. Se cuenta una vez.
    inspections.append(("REINS-L-026-005", "SM-L-026-U-005", "pre_dispatch",
                        "2026-11-28T10:00:00Z", "conforming", None))
    # Hallazgos tras envio, separados de los anteriores (sin atribuir causas).
    inspections.extend([
        ("POST-L-030-001", "SM-L-030-U-001", "post_dispatch", "2026-11-28T11:00:00Z",
         "nonconforming", "ENV-001-030"),
        ("POST-L-030-002", "SM-L-030-U-002", "post_dispatch", "2026-11-28T11:00:00Z",
         "conforming", "ENV-001-030"),
        ("POST-L-031-001", "SM-L-031-U-001", "post_dispatch", "2026-11-28T11:00:00Z",
         "conforming", "ENV-001-031"),
    ])
    defects.append(("POST-L-030-001", "fisura"))
    connection.executemany(
        "INSERT INTO inspection_events(inspection_id,sample_id,inspection_stage,inspected_at,outcome,shipment_line_id) VALUES (?,?,?,?,?,?)",
        inspections,
    )
    connection.executemany(
        "INSERT INTO inspection_defects(inspection_id,defect_code) VALUES (?,?)", defects,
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
        with closing(sqlite3.connect(temporary)) as connection:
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
