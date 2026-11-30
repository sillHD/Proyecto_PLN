"""T04: primer contrato HTTP de solo lectura. No necesita n8n ni credenciales reales."""

import os
import sqlite3
from contextlib import closing, contextmanager
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import app
from data.demo.seed_demo import migrate, seed


@contextmanager
def managed_connection(*args, **kwargs):
    """Conserva commit/rollback de sqlite3 y cierra la conexion al salir."""
    with closing(sqlite3.connect(*args, **kwargs)) as conn:
        with conn:
            yield conn


class TestT04Read(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        database = Path(self.directory.name) / "demo.sqlite3"
        with managed_connection(database) as connection:
            migrate(connection)
            seed(connection)
        self.database = database
        self.environment = patch.dict(os.environ, {
            "DATABASE_URL": f"sqlite:///{database}",
            "SERVICE_AUTH_TOKEN": "solo-pruebas-no-es-secreto-real",
        })
        self.environment.start()
        self.client = TestClient(app)
        self.headers = {"Authorization": "Bearer solo-pruebas-no-es-secreto-real"}

    def tearDown(self):
        self.client.close()
        self.environment.stop()
        self.directory.cleanup()

    def post(self, payload=None, headers=None, tool="consultar_lote"):
        if payload is None:
            payload = {"schema_version": "1.0", "lot_id": "L-025"}
        return self.client.post(f"/v1/tools/{tool}", json=payload, headers=headers)

    def test_01_health_no_usa_db(self):
        with patch.dict(os.environ, {"DATABASE_URL": ""}):
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_02_rechaza_sin_credencial(self):
        response = self.post()
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "UNAUTHENTICATED")

    def test_03_rechaza_credencial_incorrecta(self):
        response = self.post(headers={"Authorization": "Bearer equivocada"})
        self.assertEqual(response.status_code, 401)

    def test_04_consulta_l025_devuelve_40_30_10_y_evidencia(self):
        response = self.post(headers=self.headers)
        self.assertEqual(response.status_code, 200)
        result = response.json()
        data = result["data"]
        self.assertEqual(data["physical_quantity"], 40)
        self.assertEqual(data["conforming_quantity"], 40)
        self.assertEqual(data["assigned_usable_quantity"], 30)
        self.assertEqual(data["available_quantity"], 10)
        self.assertEqual(data["unit"], "piece")
        self.assertEqual(data["order_impacts"][0]["order_id"], "P-018")
        self.assertEqual(data["order_impacts"][0]["shortfall_quantity"], 0)
        self.assertTrue(result["evidence"])
        self.assertEqual(result["evidence"][0]["record_id"], "L-025")

    def test_05_lote_inexistente_es_404(self):
        response = self.post({"schema_version": "1.0", "lot_id": "L-999"}, self.headers)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "NOT_FOUND")

    def test_06_no_acepta_rol_enviado_por_cliente(self):
        response = self.post({"schema_version": "1.0", "lot_id": "L-025", "role": "admin"}, self.headers)
        self.assertEqual(response.status_code, 400)

    def test_07_no_ejecuta_herramientas_no_autorizadas(self):
        response = self.post(headers=self.headers, tool="ejecutar_sql")
        self.assertEqual(response.status_code, 404)

    def test_08_no_crea_db_faltante(self):
        missing = Path(self.directory.name) / "inexistente.sqlite3"
        with patch.dict(os.environ, {"DATABASE_URL": f"sqlite:///{missing}"}):
            response = self.post(headers=self.headers)
        self.assertEqual(response.status_code, 503)
        self.assertFalse(missing.exists())

    def test_09_consulta_no_modifica_cantidades(self):
        with managed_connection(self.database) as conn:
            previous = conn.execute("SELECT SUM(quantity) FROM stock_partitions").fetchone()[0]
        self.assertEqual(self.post(headers=self.headers).status_code, 200)
        with managed_connection(self.database) as conn:
            current = conn.execute("SELECT SUM(quantity) FROM stock_partitions").fetchone()[0]
        self.assertEqual(previous, current)

    def test_10_bloqueo_preparado_sin_confirmar_no_cambia(self):
        response = self.post(headers=self.headers)
        self.assertEqual(response.json()["data"]["held_quantity"], 0)

    def test_11_consulta_refleja_bloqueo_parcial_ya_registrado(self):
        # Simula una modificacion previa en una DB de prueba, NO un endpoint de escritura.
        with managed_connection(self.database) as conn:
            conn.execute("UPDATE stock_partitions SET quantity=25 WHERE partition_id='STK-025-ASIG'")
            conn.execute("INSERT INTO stock_partitions(partition_id,lot_id,location_id,quality_status,allocation_id,quantity,updated_at) VALUES (?,?,?,?,?,?,?)",
                         ("STK-025-HOLD", "L-025", "CUAR-01", "held", "ALLOC-018-025", 5, "2026-11-29T12:00:00Z"))
        response = self.post(headers=self.headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["physical_quantity"], 40)
        self.assertEqual(data["held_quantity"], 5)
        self.assertEqual(data["assigned_usable_quantity"], 25)
        self.assertEqual(data["available_quantity"], 10)
        self.assertEqual(data["order_impacts"][0]["shortfall_quantity"], 5)


if __name__ == "__main__":
    unittest.main()
