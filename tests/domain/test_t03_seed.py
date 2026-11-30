"""T03: escenarios ficticios y verificaciones reproducibles sin internet/IA."""
import importlib.util
import sqlite3
from contextlib import closing, contextmanager
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED_PATH = ROOT / "data" / "demo" / "seed_demo.py"
SPEC = importlib.util.spec_from_file_location("t03_seed_demo", SEED_PATH)
SEED = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SEED)


@contextmanager
def managed_connection(*args, **kwargs):
    """Conserva commit/rollback de sqlite3 y cierra la conexion al salir."""
    with closing(sqlite3.connect(*args, **kwargs)) as conn:
        with conn:
            yield conn


class TestT03Seed(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        SEED.migrate(self.conn)
        SEED.seed(self.conn)

    def tearDown(self):
        self.conn.close()

    def test_l025_exactamente_40_30_10(self):
        row = self.conn.execute("""
            SELECT SUM(quantity),
                SUM(CASE WHEN allocation_id IS NOT NULL THEN quantity ELSE 0 END),
                SUM(CASE WHEN allocation_id IS NULL THEN quantity ELSE 0 END)
            FROM stock_partitions WHERE lot_id='L-025'
        """).fetchone()
        self.assertEqual(row, (40, 30, 10))
        self.assertEqual(self.conn.execute("SELECT order_id FROM order_lines WHERE order_line_id='LINE-018-1'").fetchone()[0], "P-018")

    def test_l025_no_cambia_antes_de_confirmar(self):
        held, = self.conn.execute("""
            SELECT COALESCE(SUM(quantity),0) FROM stock_partitions
            WHERE lot_id='L-025' AND quality_status='held'
        """).fetchone()
        self.assertEqual(held, 0)

    def test_lote_alternativo_suficiente_para_cinco(self):
        qty, = self.conn.execute("""
            SELECT COALESCE(SUM(p.quantity),0) FROM stock_partitions p
            JOIN lots l ON l.lot_id=p.lot_id
            WHERE l.reference_id='REF-001' AND p.lot_id='L-026'
              AND p.allocation_id IS NULL AND p.quality_status='conforming'
        """).fetchone()
        self.assertGreaterEqual(qty, 5)

    def test_alternativa_insuficiente(self):
        qty, = self.conn.execute("""
            SELECT COALESCE(SUM(quantity),0) FROM stock_partitions
            WHERE lot_id='L-027' AND allocation_id IS NULL AND quality_status='conforming'
        """).fetchone()
        self.assertEqual(qty, 3)

    def test_referencia_sin_alternativa_conforme(self):
        qty, = self.conn.execute("""
            SELECT COALESCE(SUM(p.quantity),0) FROM stock_partitions p
            JOIN lots l ON l.lot_id=p.lot_id
            WHERE l.reference_id='REF-003' AND p.quality_status='conforming'
              AND p.allocation_id IS NULL
        """).fetchone()
        self.assertEqual(qty, 0)

    def test_lote_ajeno_sin_pedidos(self):
        assigned, = self.conn.execute("""
            SELECT COUNT(*) FROM allocations WHERE lot_id='L-030'
        """).fetchone()
        self.assertEqual(assigned, 0)

    def test_sin_ubicacion_no_se_cuenta_como_ubicacion_valida(self):
        row = self.conn.execute("""
            SELECT l.location_type, p.quantity FROM stock_partitions p
            JOIN locations l ON l.location_id=p.location_id
            WHERE p.lot_id='L-032'
        """).fetchone()
        self.assertEqual(row, ("unassigned", 2))

    def test_carga_reproducible(self):
        with managed_connection(":memory:") as other:
            SEED.migrate(other)
            SEED.seed(other)
            for table in ("product_references", "lots", "orders", "allocations", "stock_partitions"):
                self.assertEqual(
                    self.conn.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall(),
                    other.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall(),
                )

    def test_duplicar_seed_no_es_silencioso(self):
        with self.assertRaises(sqlite3.IntegrityError):
            SEED.seed(self.conn)

    def test_no_permite_escribir_fuera_de_db_demo(self):
        with self.assertRaises(ValueError):
            SEED.create_demo_database(ROOT / "fuera_de_la_ruta_demo.sqlite3")


if __name__ == "__main__":
    unittest.main()
