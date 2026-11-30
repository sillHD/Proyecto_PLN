"""Prueba real por HTTP del backend, sin n8n ni credenciales de produccion.

Ejecutar desde la raiz del repositorio:
    python tests/integration/smoke_backend.py

Crea una base temporal con datos sinteticos y levanta Uvicorn en localhost.
No toca la base persistente ni requiere servicios externos.
"""

from contextlib import closing
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from data.demo.seed_demo import migrate, seed  # noqa: E402


def free_port():
    with closing(socket.socket()) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class SmokeBackendHTTP(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory(prefix="bodega-http-smoke-")
        self.database = Path(self.tempdir.name) / "bodega.sqlite3"
        with closing(sqlite3.connect(self.database)) as conn:
            migrate(conn)
            seed(conn)
        self.env = dict(os.environ)
        self.env.update({
            "DATABASE_URL": f"sqlite:///{self.database}",
            "SERVICE_AUTH_TOKEN": "test-interno-ficticio-no-publicar-en-produccion",
            "ACTOR_TOKENS_JSON": json.dumps({
                "test-calidad-ficticio": {"actor_id": "calidad-demo", "role": "quality"},
            }),
        })
        self.headers = {
            "Authorization": "Bearer test-interno-ficticio-no-publicar-en-produccion",
            "X-Actor-Token": "test-calidad-ficticio",
        }
        self.process = None
        self.client = None
        self.start_server()

    def start_server(self):
        port = free_port()
        self.url = f"http://127.0.0.1:{port}"
        self.process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=ROOT, env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        self.client = httpx.Client(base_url=self.url, timeout=3, trust_env=False)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                reason = self.process.stderr.read().decode("utf-8", "replace")[-2000:]
                self.fail("Uvicorn terminó prematuramente: " + reason)
            try:
                response = self.client.get("/health")
                if response.status_code == 200:
                    return
            except httpx.ConnectError:
                pass
            time.sleep(0.1)
        self.fail("El backend no respondió a /health en localhost")

    def stop_server(self):
        if self.client:
            self.client.close()
            self.client = None
        if self.process:
            self.process.terminate()
            try:
                self.process.communicate(timeout=4)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.communicate()
            self.process = None

    def tearDown(self):
        self.stop_server()
        self.tempdir.cleanup()

    def consult(self):
        response = self.client.post("/v1/tools/consultar_lote", json={
            "schema_version": "1.0", "lot_id": "L-025",
        }, headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_consulta_bloqueo_idempotencia_y_reinicio_http_reales(self):
        self.assertEqual(self.client.get("/health").json()["status"], "ok")
        no_auth = self.client.post("/v1/tools/consultar_lote", json={
            "schema_version": "1.0", "lot_id": "L-025",
        })
        self.assertEqual(no_auth.status_code, 401)

        initial = self.consult()["data"]
        self.assertEqual((initial["physical_quantity"], initial["assigned_usable_quantity"],
                          initial["available_quantity"]), (40, 30, 10))

        proposal = self.client.post("/v1/tools/preparar_bloqueo", json={
            "schema_version": "1.0", "request_id": "req-smoke-001",
            "session_id": "ses-smoke-001", "lot_id": "L-025",
            "allocation_id": "ALLOC-018-025", "source_partition_id": "STK-025-ASIG",
            "target_location_id": "CUAR-01", "quantity": 5,
            "reason": "Cinco piezas con fisuras (demostración)",
            "expected_lot_version": initial["version"], "expected_partition_version": 1,
        }, headers=self.headers)
        self.assertEqual(proposal.status_code, 200, proposal.text)
        operation_id = proposal.json()["proposed_operation"]["operation_id"]
        self.assertEqual(self.consult()["data"]["held_quantity"], 0,
                         "Preparar una operación no debe modificar inventario")

        confirm_data = {
            "schema_version": "1.0", "request_id": "req-smoke-002",
            "session_id": "ses-smoke-001", "operation_id": operation_id,
            "confirmed": True, "idempotency_key": "confirm-smoke-001",
        }
        endpoint = f"/v1/operations/{operation_id}/confirm"
        first = self.client.post(endpoint, json=confirm_data, headers=self.headers)
        self.assertEqual(first.status_code, 200, first.text)
        second = self.client.post(endpoint, json={**confirm_data, "request_id": "req-smoke-003"}, headers=self.headers)
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(first.json()["movement_id"], second.json()["movement_id"])
        after = self.consult()["data"]
        self.assertEqual((after["physical_quantity"], after["held_quantity"],
                          after["assigned_usable_quantity"], after["available_quantity"]),
                         (40, 5, 25, 10))
        self.assertEqual(after["order_impacts"][0]["shortfall_quantity"], 5)

        self.stop_server()
        self.start_server()
        restarted = self.consult()["data"]
        self.assertEqual((restarted["physical_quantity"], restarted["held_quantity"]), (40, 5))
        with closing(sqlite3.connect(self.database)) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM inventory_movements").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM operation_idempotency").fetchone()[0], 1)

        print("\nSMOKE_HTTP_OK: servidor real, consulta, confirmación, idempotencia y reinicio correctos")


if __name__ == "__main__":
    unittest.main(verbosity=2)
