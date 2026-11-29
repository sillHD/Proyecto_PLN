"""Pruebas de integridad T02: migraciones 001 y 002, sin dependencias externas."""
import sqlite3
import unittest
from pathlib import Path

MIGRATIONS = Path(__file__).resolve().parents[2] / "db" / "migrations"


class TestT02Invariants(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys = ON")
        for name in ("001_initial.sql", "002_quantity_guards.sql"):
            self.db.executescript((MIGRATIONS / name).read_text(encoding="utf-8"))

        self.db.execute(
            "INSERT INTO product_references(reference_id,name) VALUES (?,?)",
            ("REF-001", "Pieza metalmecanica ficticia"),
        )
        self.db.execute(
            "INSERT INTO lots(lot_id,reference_id,updated_at) VALUES (?,?,?)",
            ("L-025", "REF-001", "2026-11-29T12:00:00Z"),
        )
        self.db.execute(
            "INSERT INTO lots(lot_id,reference_id,updated_at) VALUES (?,?,?)",
            ("L-026", "REF-001", "2026-11-29T12:00:00Z"),
        )
        self.db.execute(
            "INSERT INTO locations VALUES (?,?,?,?)",
            ("BOD-01", "Bodega principal", "storage", 1),
        )
        self.db.execute(
            "INSERT INTO orders(order_id,order_status,original_committed_at,scheduled_at) VALUES (?,?,?,?)",
            ("P-018", "preparing", "2026-12-01T15:00:00Z", "2026-12-01T15:00:00Z"),
        )
        self.db.execute(
            "INSERT INTO order_lines(order_line_id,order_id,reference_id,required_quantity) VALUES (?,?,?,?)",
            ("LINE-01", "P-018", "REF-001", 30),
        )
        self.db.execute(
            "INSERT INTO allocations(allocation_id,order_line_id,lot_id,reference_id,committed_quantity) VALUES (?,?,?,?,?)",
            ("ALLOC-01", "LINE-01", "L-025", "REF-001", 30),
        )
        self.db.executemany(
            "INSERT INTO stock_partitions(partition_id,lot_id,location_id,quality_status,allocation_id,quantity,updated_at) VALUES (?,?,?,?,?,?,?)",
            [
                ("STK-A", "L-025", "BOD-01", "conforming", "ALLOC-01", 30, "2026-11-29T12:00:00Z"),
                ("STK-B", "L-025", "BOD-01", "conforming", None, 10, "2026-11-29T12:00:00Z"),
            ],
        )
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_no_sobreasignar_linea_del_pedido(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO allocations(allocation_id,order_line_id,lot_id,reference_id,committed_quantity) VALUES (?,?,?,?,?)",
                ("ALLOC-02", "LINE-01", "L-026", "REF-001", 1),
            )

    def test_no_exceder_compromiso_con_particiones(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO stock_partitions(partition_id,lot_id,location_id,quality_status,allocation_id,quantity,updated_at) VALUES (?,?,?,?,?,?,?)",
                ("STK-C", "L-025", "BOD-01", "held", "ALLOC-01", 1, "2026-11-29T12:00:00Z"),
            )

    def test_no_reducir_demanda_bajo_asignacion(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE order_lines SET required_quantity=29 WHERE order_line_id='LINE-01'")

    def test_no_reducir_compromiso_bajo_particiones(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE allocations SET committed_quantity=29 WHERE allocation_id='ALLOC-01'")

    def test_bloqueo_parcial_conserva_fisico_y_compromiso(self):
        self.db.execute("UPDATE stock_partitions SET quantity=25 WHERE partition_id='STK-A'")
        self.db.execute(
            "INSERT INTO stock_partitions(partition_id,lot_id,location_id,quality_status,allocation_id,quantity,updated_at) VALUES (?,?,?,?,?,?,?)",
            ("STK-C", "L-025", "BOD-01", "held", "ALLOC-01", 5, "2026-11-29T12:00:00Z"),
        )
        physical, held, usable, free = self.db.execute("""
            SELECT SUM(quantity),
                   SUM(CASE WHEN quality_status='held' THEN quantity ELSE 0 END),
                   SUM(CASE WHEN quality_status='conforming' AND allocation_id IS NOT NULL THEN quantity ELSE 0 END),
                   SUM(CASE WHEN quality_status='conforming' AND allocation_id IS NULL THEN quantity ELSE 0 END)
              FROM stock_partitions WHERE lot_id='L-025'
        """).fetchone()
        self.assertEqual((physical, held, usable, free), (40, 5, 25, 10))


if __name__ == "__main__":
    unittest.main()
