"""T17: snapshots persistidos sin recalcular y sin alterar inventario."""

from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import app
from data.demo.seed_demo import migrate, seed


class TestT17Snapshots(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name) / "snapshots.sqlite3"
        with closing(sqlite3.connect(self.database)) as conn:
            migrate(conn)
            seed(conn)
        self.env = patch.dict(os.environ, {
            "SERVICE_AUTH_TOKEN": "token-interno-ficticio-t17",
            "DATABASE_URL": f"sqlite:///{self.database}",
        })
        self.env.start()
        self.headers = {"Authorization": "Bearer token-interno-ficticio-t17"}
        self.body = {"schema_version": "1.0", "target_type": "lot", "target_id": "L-025"}
        self.client = TestClient(app)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.env.stop()
        self.tmp.cleanup()

    def analyze(self, **kwargs):
        r = self.client.post("/v1/tools/analisis_calidad", json={**self.body, **kwargs}, headers=self.headers)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()["data"]

    def get(self, analysis_id):
        return self.client.get(f"/v1/analyses/{analysis_id}", headers=self.headers)

    def test_01_calculo_crea_snapshot_y_get_retorna_cifras_identicas(self):
        data = self.analyze()
        self.assertTrue(data["snapshot_persisted"])
        self.assertEqual((data["metrics"]["numerator"], data["metrics"]["denominator"]), (2, 10))
        response = self.get(data["analysis_id"])
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["data"], data)
        self.assertEqual(response.json()["evidence"], data["evidence"])
        with closing(sqlite3.connect(self.database)) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM analysis_snapshots").fetchone()[0], 1)

    def test_02_repetir_mismo_analisis_no_cambia_fecha_ni_duplica(self):
        first = self.analyze()
        second = self.analyze()
        self.assertEqual(first, second)
        with closing(sqlite3.connect(self.database)) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM analysis_snapshots").fetchone()[0], 1)

    def test_03_resultado_historico_no_cambia_si_se_modifican_inspecciones(self):
        old = self.analyze()
        with closing(sqlite3.connect(self.database)) as conn:
            conn.execute("UPDATE inspection_events SET outcome='conforming' WHERE inspection_id='INSP-L-025-002'")
            conn.commit()
        new = self.analyze()
        self.assertNotEqual(new["analysis_id"], old["analysis_id"])
        self.assertEqual((new["metrics"]["numerator"], new["metrics"]["denominator"]), (1, 10))
        self.assertEqual(self.get(old["analysis_id"]).json()["data"], old)
        self.assertEqual(self.get(new["analysis_id"]).json()["data"], new)

    def test_04_sobrevive_reinicio_cliente_y_no_modifica_inventario(self):
        with closing(sqlite3.connect(self.database)) as conn:
            before = (conn.execute("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'").fetchone()[0],
                      conn.execute("SELECT COUNT(*) FROM inventory_movements").fetchone()[0])
        saved = self.analyze()
        self.client.__exit__(None, None, None)
        self.client = TestClient(app)
        self.client.__enter__()
        self.assertEqual(self.get(saved["analysis_id"]).json()["data"], saved)
        with closing(sqlite3.connect(self.database)) as conn:
            after = (conn.execute("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'").fetchone()[0],
                     conn.execute("SELECT COUNT(*) FROM inventory_movements").fetchone()[0])
            self.assertEqual(before, after)

    def test_05_get_protegido_y_sin_resultado(self):
        saved = self.analyze()
        self.assertEqual(self.client.get(f"/v1/analyses/{saved['analysis_id']}").status_code, 401)
        self.assertEqual(self.get("ANL-0000000000000000").status_code, 404)
        self.assertEqual(self.get("ANL-malicioso").status_code, 400)

    def test_06_filtros_diferentes_generan_identificadores_diferentes(self):
        first = self.analyze()
        second = self.analyze(stage="post_dispatch")
        self.assertNotEqual(first["analysis_id"], second["analysis_id"])
        self.assertIsNone(second["metrics"]["defect_rate"])
        self.assertEqual(self.get(first["analysis_id"]).json()["data"], first)
        self.assertEqual(self.get(second["analysis_id"]).json()["data"], second)

    def test_07_bd_sin_migracion_falla_sin_crear_tabla(self):
        with closing(sqlite3.connect(self.database)) as conn:
            conn.execute("DROP TRIGGER analysis_snapshots_immutable_update")
            conn.execute("DROP TRIGGER analysis_snapshots_immutable_delete")
            conn.execute("DROP TABLE analysis_snapshots")
            conn.commit()
        response = self.client.post("/v1/tools/analisis_calidad", json=self.body, headers=self.headers)
        self.assertEqual(response.status_code, 503)
        with closing(sqlite3.connect(self.database)) as conn:
            self.assertIsNone(conn.execute("SELECT name FROM sqlite_master WHERE name='analysis_snapshots'").fetchone())
            self.assertEqual(conn.execute("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'").fetchone()[0],40)

    def test_08_snapshot_no_se_puede_reescribir_ni_eliminar(self):
        saved = self.analyze()
        with closing(sqlite3.connect(self.database)) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE analysis_snapshots SET payload_json='{}' WHERE analysis_id=?", (saved["analysis_id"],))
            conn.rollback()
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM analysis_snapshots WHERE analysis_id=?", (saved["analysis_id"],))
            conn.rollback()
        self.assertEqual(self.get(saved["analysis_id"]).json()["data"], saved)

    def test_09_no_autoriza_rol_del_cliente(self):
        response = self.client.post("/v1/tools/analisis_calidad", json={**self.body,"role":"admin"}, headers=self.headers)
        self.assertEqual(response.status_code,400)
        self.assertEqual(self.client.get("/v1/analyses/ANL-0000000000000000",headers={"Authorization":"Bearer fake"}).status_code,401)

    def test_10_lote_inexistente_no_crea_snapshot(self):
        response = self.client.post("/v1/tools/analisis_calidad", json={**self.body,"target_id":"L-999"},headers=self.headers)
        self.assertEqual(response.status_code,404)
        with closing(sqlite3.connect(self.database)) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM analysis_snapshots").fetchone()[0],0)


if __name__ == "__main__":
    unittest.main()
