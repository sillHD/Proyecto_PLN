"""T02/T20: migraciones no destructivas y cantidades enteras, sin servicios externos."""

import shutil
import sqlite3
from contextlib import closing, contextmanager
import tempfile
import unittest
from pathlib import Path

from backend.migrate import MIGRATIONS_DIR, MigrationError, apply_migrations, upgrade_database, migration_files
from data.demo.seed_demo import seed


@contextmanager
def managed_connection(*args, **kwargs):
    """Conserva commit/rollback de sqlite3 y cierra la conexion al salir."""
    with closing(sqlite3.connect(*args, **kwargs)) as conn:
        with conn:
            yield conn


class TestT02MigrationLifecycle(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)
        self.database = self.folder / "bodega.sqlite3"

    def tearDown(self):
        self.temp.cleanup()

    def older_scripts(self):
        folder = self.folder / "migrations_v3"
        folder.mkdir(exist_ok=True)
        for version in ("001", "002", "003"):
            shutil.copy2(next(MIGRATIONS_DIR.glob(f"{version}_*.sql")), folder)
        return folder

    def test_01_creacion_es_explicita(self):
        with self.assertRaises(MigrationError):
            upgrade_database(self.database)
        self.assertFalse(self.database.exists())
        applied, backup = upgrade_database(self.database, create=True)
        self.assertEqual(len(applied), len(migration_files()))
        self.assertIsNone(backup)
        with managed_connection(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], len(migration_files()))

    def test_02_repetir_no_reaplica_ni_genera_backup(self):
        upgrade_database(self.database, create=True)
        applied, backup = upgrade_database(self.database)
        self.assertEqual(applied, [])
        self.assertIsNone(backup)
        self.assertEqual(len(list(self.folder.glob("*.backup-*"))), 0)

    def test_03_upgrade_respalda_y_conserva_datos(self):
        old_dir = self.older_scripts()
        upgrade_database(self.database, create=True, directory=old_dir)
        with managed_connection(self.database) as db:
            seed(db)
            db.execute("UPDATE lots SET version=version+1 WHERE lot_id='L-025'")
            db.commit()
        applied, backup = upgrade_database(self.database)
        self.assertEqual(applied, ["004_whole_piece_quantities.sql", "005_quality_genealogy.sql", "006_reprogramacion_despacho.sql", "007_analysis_snapshots.sql"])
        self.assertIsNotNone(backup)
        self.assertTrue(backup.is_file())
        with managed_connection(self.database) as db, managed_connection(backup) as before:
            self.assertEqual(db.execute("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'").fetchone()[0], 40)
            self.assertEqual(db.execute("SELECT version FROM lots WHERE lot_id='L-025'").fetchone()[0], 2)
            self.assertEqual(before.execute("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'").fetchone()[0], 40)
            self.assertEqual(before.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], 3)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], len(migration_files()))

    def test_04_cantidad_fraccionaria_rechazada_al_insertar_y_actualizar(self):
        with managed_connection(":memory:") as db:
            apply_migrations(db)
            seed(db)
            for statement in (
                "UPDATE stock_partitions SET quantity=10.5 WHERE partition_id='STK-025-LIBRE'",
                "UPDATE allocations SET committed_quantity=30.5 WHERE allocation_id='ALLOC-018-025'",
                "UPDATE order_lines SET required_quantity=30.5 WHERE order_line_id='LINE-018-1'",
                "INSERT INTO stock_partitions(partition_id,lot_id,location_id,quality_status,quantity,updated_at) "
                "VALUES ('STK-NUEVO','L-025','CUAR-01','held',1.5,'2026-11-29T12:00:00Z')",
            ):
                with self.subTest(statement=statement):
                    with self.assertRaises(sqlite3.IntegrityError):
                        db.execute(statement)
            self.assertEqual(db.execute("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'").fetchone()[0], 40)

    def test_05_inventario_fraccionario_preexistente_bloquea_actualizacion_sin_perder_datos(self):
        old_dir = self.older_scripts()
        upgrade_database(self.database, create=True, directory=old_dir)
        with managed_connection(self.database) as db:
            seed(db)
            db.execute("UPDATE stock_partitions SET quantity=10.5 WHERE partition_id='STK-025-LIBRE'")
            db.commit()
        with self.assertRaises(sqlite3.IntegrityError):
            upgrade_database(self.database)
        with managed_connection(self.database) as db:
            self.assertEqual(db.execute("SELECT quantity FROM stock_partitions WHERE partition_id='STK-025-LIBRE'").fetchone()[0], 10.5)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], 3)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND name='t04_stock_insert_int'").fetchone()[0], 0)
        self.assertEqual(len(list(self.folder.glob("*.backup-*"))), 1)

    def test_06_no_modificar_migraciones_ya_aplicadas(self):
        copy = self.older_scripts()
        upgrade_database(self.database, create=True, directory=copy)
        original = copy / "001_initial.sql"
        original.write_text(original.read_text(encoding="utf-8") + "\n-- alterado\n", encoding="utf-8")
        with self.assertRaisesRegex(MigrationError, "alterada"):
            upgrade_database(self.database, directory=copy)
        with managed_connection(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], 3)

    def test_07_no_alterar_una_base_antigua_sin_historial(self):
        with managed_connection(self.database) as db:
            for name in ("001_initial.sql", "002_quantity_guards.sql", "003_confirmed_operations.sql"):
                db.executescript((MIGRATIONS_DIR / name).read_text(encoding="utf-8"))
            db.execute("INSERT INTO product_references(reference_id,name) VALUES ('REF-LEGACY','Pieza antigua')")
            db.commit()
        with self.assertRaisesRegex(MigrationError, "historial"):
            upgrade_database(self.database)
        with managed_connection(self.database) as db:
            self.assertEqual(db.execute("SELECT name FROM product_references WHERE reference_id='REF-LEGACY'").fetchone()[0], "Pieza antigua")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='schema_migrations'").fetchone()[0], 0)

    def test_08_error_en_migracion_revierte_solo_la_migracion_fallida(self):
        copy = self.older_scripts()
        invalid = copy / "004_invalid.sql"
        invalid.write_text("""PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;
CREATE TABLE prueba_que_no_debe_quedar (id INTEGER);
INSERT INTO tabla_que_no_existe VALUES (1);
COMMIT;
""", encoding="utf-8")
        with managed_connection(":memory:") as db:
            with self.assertRaises(sqlite3.OperationalError):
                apply_migrations(db, directory=copy)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], 3)
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='prueba_que_no_debe_quedar'").fetchone())
            self.assertIsNotNone(db.execute("SELECT name FROM sqlite_master WHERE name='lots'").fetchone())

    def test_10_actualizar_no_borra_bloqueo_ni_idempotencia(self):
        import json
        import os
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from backend.main import app

        old_dir = self.older_scripts()
        upgrade_database(self.database, create=True, directory=old_dir)
        with managed_connection(self.database) as db:
            seed(db)
        headers = {"Authorization": "Bearer test-service", "X-Actor-Token": "test-quality"}
        env = {
            "DATABASE_URL": f"sqlite:///{self.database}",
            "SERVICE_AUTH_TOKEN": "test-service",
            "ACTOR_TOKENS_JSON": json.dumps({"test-quality": {"actor_id": "calidad-demo", "role": "quality"}}),
        }
        with patch.dict(os.environ, env):
            with TestClient(app) as client:
                prepared = client.post("/v1/tools/preparar_bloqueo", json={
                    "schema_version": "1.0", "request_id": "req1", "session_id": "ses1",
                    "lot_id": "L-025", "allocation_id": "ALLOC-018-025",
                    "source_partition_id": "STK-025-ASIG", "target_location_id": "CUAR-01",
                    "quantity": 5, "reason": "Cinco unidades con fisuras",
                    "expected_lot_version": 1, "expected_partition_version": 1,
                }, headers=headers)
                self.assertEqual(prepared.status_code, 200, prepared.text)
                operation_id = prepared.json()["proposed_operation"]["operation_id"]
                body = {"schema_version": "1.0", "request_id": "req2", "session_id": "ses1",
                        "operation_id": operation_id, "confirmed": True, "idempotency_key": "key-1"}
                first = client.post(f"/v1/operations/{operation_id}/confirm", json=body, headers=headers)
                self.assertEqual(first.status_code, 200, first.text)
            applied, backup = upgrade_database(self.database)
            self.assertEqual(applied, ["004_whole_piece_quantities.sql", "005_quality_genealogy.sql", "006_reprogramacion_despacho.sql", "007_analysis_snapshots.sql"])
            self.assertTrue(backup.is_file())
            with TestClient(app) as client:
                repeated = client.post(f"/v1/operations/{operation_id}/confirm", json=body, headers=headers)
                self.assertEqual(repeated.status_code, 200, repeated.text)
                self.assertEqual(repeated.json(), first.json())
        with managed_connection(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM inventory_movements").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM operation_idempotency").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'").fetchone()[0], 40)

    def test_09_seed_usa_historial_compartido(self):
        from data.demo.seed_demo import migrate
        with managed_connection(":memory:") as db:
            self.assertEqual(len(migrate(db)), len(migration_files()))
            seed(db)
            self.assertEqual(migrate(db), [])
            self.assertEqual(db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], len(migration_files()))


if __name__ == "__main__":
    unittest.main()
