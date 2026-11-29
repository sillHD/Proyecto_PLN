"""Prueba local T02, sin modelo de IA ni DB de produccion.

Ejecutar desde la raiz del repo:
    python -m unittest discover -s tests/domain -p 'test_t02_schema.py' -v
"""
import sqlite3
import unittest
from pathlib import Path

SQL = (Path(__file__).resolve().parents[2] / "db" / "migrations" / "001_initial.sql").read_text(encoding="utf-8")


class TestT02Schema(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SQL)

        # Datos minimos del escenario oficial S03/S04: NO es la semilla T03.
        self.conn.execute("INSERT INTO product_references(reference_id, name) VALUES (?, ?)", ("REF-001", "Pieza de prueba"))
        self.conn.execute("INSERT INTO lots(lot_id, reference_id, updated_at) VALUES (?, ?, ?)", ("L-025", "REF-001", "2026-11-28T12:00:00Z"))
        self.conn.execute("INSERT INTO locations VALUES (?, ?, ?, ?)", ("BOD-01", "Bodega principal", "storage", 1))
        self.conn.execute("INSERT INTO orders(order_id, order_status, original_committed_at, scheduled_at) VALUES (?, ?, ?, ?)", ("P-018", "preparing", "2026-11-29T15:00:00Z", "2026-11-29T15:00:00Z"))
        self.conn.execute("INSERT INTO order_lines VALUES (?, ?, ?, ?)", ("LINE-01", "P-018", "REF-001", 30))
        self.conn.execute("INSERT INTO allocations(allocation_id,order_line_id,lot_id,reference_id,committed_quantity) VALUES (?, ?, ?, ?, ?)", ("ALLOC-01", "LINE-01", "L-025", "REF-001", 30))
        self.conn.executemany(
            "INSERT INTO stock_partitions(partition_id,lot_id,location_id,quality_status,allocation_id,quantity,updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                ("STK-A", "L-025", "BOD-01", "conforming", "ALLOC-01", 30, "2026-11-28T12:00:00Z"),
                ("STK-B", "L-025", "BOD-01", "conforming", None, 10, "2026-11-28T12:00:00Z"),
            ],
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_s03_inicial(self):
        total, = self.conn.execute("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'").fetchone()
        asignado, = self.conn.execute("SELECT SUM(quantity) FROM stock_partitions WHERE allocation_id='ALLOC-01'").fetchone()
        libre, = self.conn.execute("SELECT SUM(quantity) FROM stock_partitions WHERE allocation_id IS NULL").fetchone()
        self.assertEqual((total, asignado, libre), (40, 30, 10))

    def test_s04_particiones_despues_bloqueo(self):
        # Simulacion del efecto numerico sobre una DB de prueba.
        # La confirmacion, permisos y auditoria se implementaran en T04.
        self.conn.execute("UPDATE stock_partitions SET quantity=25, version=version+1 WHERE partition_id='STK-A'")
        self.conn.execute(
            "INSERT INTO stock_partitions(partition_id,lot_id,location_id,quality_status,allocation_id,quantity,updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("STK-C", "L-025", "BOD-01", "held", "ALLOC-01", 5, "2026-11-28T12:00:00Z"),
        )
        physical, held, conforming = self.conn.execute("""
            SELECT SUM(quantity),
                   SUM(CASE WHEN quality_status='held' THEN quantity ELSE 0 END),
                   SUM(CASE WHEN quality_status='conforming' THEN quantity ELSE 0 END)
            FROM stock_partitions WHERE lot_id='L-025'
        """).fetchone()
        usable_assigned, = self.conn.execute("""
            SELECT SUM(quantity) FROM stock_partitions
            WHERE lot_id='L-025' AND allocation_id='ALLOC-01' AND quality_status='conforming'
        """).fetchone()
        free, = self.conn.execute("""
            SELECT SUM(quantity) FROM stock_partitions
            WHERE lot_id='L-025' AND allocation_id IS NULL AND quality_status='conforming'
        """).fetchone()
        committed, = self.conn.execute("SELECT committed_quantity FROM allocations WHERE allocation_id='ALLOC-01'").fetchone()
        self.assertEqual((physical, held, conforming, usable_assigned, free, committed - usable_assigned), (40, 5, 35, 25, 10, 5))

    def test_cantidades_invalidas_rechazadas(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("UPDATE stock_partitions SET quantity=-1 WHERE partition_id='STK-A'")

    def test_referencia_lote_no_coincidente_rechazada(self):
        self.conn.execute("INSERT INTO product_references(reference_id, name) VALUES (?, ?)", ("REF-002", "Otra pieza"))
        self.conn.execute("INSERT INTO order_lines VALUES (?, ?, ?, ?)", ("LINE-02", "P-018", "REF-002", 5))
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO allocations(allocation_id,order_line_id,lot_id,reference_id,committed_quantity) VALUES (?, ?, ?, ?, ?)", ("ALLOC-X", "LINE-02", "L-025", "REF-002", 5))


if __name__ == "__main__":
    unittest.main()
