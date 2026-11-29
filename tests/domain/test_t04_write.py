"""T04: escrituras confirmadas con actor verificado e idempotencia persistida."""
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

from backend.main import app
from data.demo.seed_demo import migrate, seed


class TestT04Write(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name) / "demo.sqlite3"
        conn = sqlite3.connect(self.database)
        try:
            migrate(conn)
            seed(conn)
        finally:
            conn.close()
        self.env = patch.dict(os.environ, {
            "DATABASE_URL": f"sqlite:///{self.database}",
            "SERVICE_AUTH_TOKEN": "service-test-only",
            "ACTOR_TOKENS_JSON": json.dumps({
                "quality-token-test": {"actor_id": "calidad-demo", "role": "quality"},
                "logistics-token-test": {"actor_id": "logistica-demo", "role": "logistics"},
                "another-quality-token": {"actor_id": "calidad-otra", "role": "quality"},
            }),
        })
        self.env.start()
        self.client = TestClient(app)
        self.headers = {"Authorization": "Bearer service-test-only", "X-Actor-Token": "quality-token-test"}

    def tearDown(self):
        self.client.close()
        self.env.stop()
        self.tmp.cleanup()

    def db(self, sql, params=()):
        conn = sqlite3.connect(self.database)
        try:
            return conn.execute(sql, params).fetchall()
        finally:
            conn.close()

    def payload(self):
        return {"schema_version": "1.0", "request_id": "req-prepare-001", "session_id": "ses-demo-001",
                "lot_id": "L-025", "allocation_id": "ALLOC-018-025", "source_partition_id": "STK-025-ASIG",
                "target_location_id": "CUAR-01", "quantity": 5, "reason": "Cinco piezas presentan fisuras",
                "expected_lot_version": 1, "expected_partition_version": 1}

    def prepare(self, data=None, headers=None):
        return self.client.post("/v1/tools/preparar_bloqueo", json=data if data is not None else self.payload(),
                                headers=headers if headers is not None else self.headers)

    def confirm(self, operation_id, key="confirm-001", session="ses-demo-001", headers=None, confirmed=True):
        return self.client.post(f"/v1/operations/{operation_id}/confirm", json={
            "schema_version": "1.0", "request_id": "req-confirm-001", "session_id": session,
            "operation_id": operation_id, "confirmed": confirmed, "idempotency_key": key,
        }, headers=headers if headers is not None else self.headers)

    def test_01_preparar_crea_propuesta_sin_modificar_existencia(self):
        response = self.prepare()
        self.assertEqual(response.status_code, 200, response.text)
        op = response.json()["proposed_operation"]
        self.assertEqual(op["quantity"], 5)
        self.assertEqual(self.db("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'")[0][0], 40)
        self.assertEqual(self.db("SELECT status FROM operation_proposals")[0][0], "pending")
        self.assertEqual(self.db("SELECT COUNT(*) FROM inventory_movements")[0][0], 0)

    def test_02_sin_credencial_del_actor_se_rechaza(self):
        r = self.prepare(headers={"Authorization": "Bearer service-test-only"})
        self.assertEqual(r.status_code, 401)
        self.assertEqual(self.db("SELECT COUNT(*) FROM operation_proposals")[0][0], 0)

    def test_03_logistica_no_puede_bloquear(self):
        headers = dict(self.headers, **{"X-Actor-Token": "logistics-token-test"})
        self.assertEqual(self.prepare(headers=headers).status_code, 403)

    def test_04_rol_inventado_en_json_no_se_admite(self):
        data = self.payload()
        data["role"] = "quality"
        self.assertEqual(self.prepare(data).status_code, 400)

    def test_05_cantidad_ambigua_no_prepara(self):
        data = self.payload()
        data.pop("quantity")
        self.assertEqual(self.prepare(data).status_code, 400)

    def test_06_lote_y_asignacion_incompatibles(self):
        data = self.payload()
        data["lot_id"] = "L-026"
        self.assertEqual(self.prepare(data).status_code, 400)

    def test_07_no_puede_bloquear_mas_que_la_particion(self):
        data = self.payload()
        data["quantity"] = 31
        self.assertEqual(self.prepare(data).status_code, 409)

    def test_08_no_confirmar_false_no_modifica(self):
        op = self.prepare().json()["proposed_operation"]["operation_id"]
        self.assertEqual(self.confirm(op, confirmed=False).status_code, 400)
        self.assertEqual(self.db("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'")[0][0], 40)
        self.assertEqual(self.db("SELECT COUNT(*) FROM inventory_movements")[0][0], 0)

    def test_09_bloqueo_parcial_real_conserva_fisico_y_registra_auditoria(self):
        op = self.prepare().json()["proposed_operation"]["operation_id"]
        confirmed = self.confirm(op)
        self.assertEqual(confirmed.status_code, 200, confirmed.text)
        d = confirmed.json()["data"]
        self.assertEqual((d["physical_quantity"], d["held_quantity"],
                          d["assigned_usable_quantity"], d["available_quantity"]), (40, 5, 25, 10))
        self.assertEqual(d["order_impacts"][0]["shortfall_quantity"], 5)
        self.assertEqual(self.db("SELECT COUNT(*) FROM inventory_movements")[0][0], 1)
        self.assertEqual(self.db("SELECT COUNT(*) FROM audit_events")[0][0], 1)
        self.assertEqual(self.db("SELECT status FROM operation_proposals WHERE operation_id=?", (op,))[0][0], "confirmed")
        self.assertEqual(self.db("SELECT version FROM lots WHERE lot_id='L-025'")[0][0], 2)

    def test_10_confirmacion_repetida_con_misma_clave_no_duplica(self):
        op = self.prepare().json()["proposed_operation"]["operation_id"]
        first = self.confirm(op)
        second = self.confirm(op)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.json(), second.json())
        self.assertEqual(self.db("SELECT COUNT(*) FROM inventory_movements")[0][0], 1)
        self.assertEqual(self.db("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'")[0][0], 40)

    def test_11_clave_reutilizada_otro_payload_conflicto(self):
        op = self.prepare().json()["proposed_operation"]["operation_id"]
        self.assertEqual(self.confirm(op).status_code, 200)
        self.assertEqual(self.confirm(op, session="ses-distinta").status_code, 409)
        self.assertEqual(self.db("SELECT COUNT(*) FROM inventory_movements")[0][0], 1)

    def test_12_confirmacion_sesion_distinta_rechazada(self):
        op = self.prepare().json()["proposed_operation"]["operation_id"]
        self.assertEqual(self.confirm(op, session="ses-otra").status_code, 403)

    def test_13_confirmacion_actor_distinto_rechazada(self):
        op = self.prepare().json()["proposed_operation"]["operation_id"]
        header = dict(self.headers, **{"X-Actor-Token": "another-quality-token"})
        self.assertEqual(self.confirm(op, headers=header).status_code, 403)

    def test_14_version_obsoleta_rechaza_sin_movimiento(self):
        op = self.prepare().json()["proposed_operation"]["operation_id"]
        conn = sqlite3.connect(self.database)
        try:
            conn.execute("UPDATE lots SET version=version+1 WHERE lot_id='L-025'")
            conn.commit()
        finally:
            conn.close()
        self.assertEqual(self.confirm(op).json()["error"]["code"], "VERSION_CONFLICT")
        self.assertEqual(self.db("SELECT COUNT(*) FROM inventory_movements")[0][0], 0)

    def test_15_expirada_rechazada(self):
        op = self.prepare().json()["proposed_operation"]["operation_id"]
        conn = sqlite3.connect(self.database)
        try:
            conn.execute("UPDATE operation_proposals SET expires_at='2000-01-01T00:00:00Z' WHERE operation_id=?", (op,))
            conn.commit()
        finally:
            conn.close()
        self.assertEqual(self.confirm(op).json()["error"]["code"], "EXPIRED_OPERATION")

    def test_16_idempotencia_funciona_tras_reinicio_del_cliente(self):
        op = self.prepare().json()["proposed_operation"]["operation_id"]
        first = self.confirm(op)
        self.client.close()
        self.client = TestClient(app)
        second = self.confirm(op)
        self.assertEqual(first.json(), second.json())
        self.assertEqual(self.db("SELECT COUNT(*) FROM audit_events")[0][0], 1)

    def test_17_segunda_propuesta_versión_obsoleta(self):
        op1 = self.prepare().json()["proposed_operation"]["operation_id"]
        op2 = self.prepare().json()["proposed_operation"]["operation_id"]
        self.assertEqual(self.confirm(op1).status_code, 200)
        self.assertEqual(self.confirm(op2, key="confirm-002").json()["error"]["code"], "VERSION_CONFLICT")
        self.assertEqual(self.db("SELECT COUNT(*) FROM inventory_movements")[0][0], 1)

    def test_18_consulta_refleja_operacion_confirmada(self):
        op = self.prepare().json()["proposed_operation"]["operation_id"]
        self.confirm(op)
        response = self.client.post("/v1/tools/consultar_lote", json={"schema_version": "1.0", "lot_id": "L-025"},
                                    headers={"Authorization": "Bearer service-test-only"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["held_quantity"], 5)

    def test_19_sin_service_token_rechaza(self):
        self.assertEqual(self.prepare(headers={"X-Actor-Token": "quality-token-test"}).status_code, 401)

    def test_20_segunda_bloqueo_acumulacion_a_misma_cuarentena(self):
        op1 = self.prepare().json()["proposed_operation"]["operation_id"]
        self.assertEqual(self.confirm(op1).status_code, 200)
        next_payload = self.payload()
        next_payload["request_id"] = "req-prepare-002"
        next_payload["quantity"] = 3
        next_payload["expected_lot_version"] = 2
        next_payload["expected_partition_version"] = 2
        op2response = self.prepare(next_payload)
        self.assertEqual(op2response.status_code, 200, op2response.text)
        op2 = op2response.json()["proposed_operation"]["operation_id"]
        self.assertEqual(self.confirm(op2, key="confirm-002").status_code, 200)
        self.assertEqual(self.db("SELECT COUNT(*) FROM stock_partitions WHERE lot_id='L-025' AND quality_status='held'")[0][0], 1)
        self.assertEqual(self.db("SELECT quantity FROM stock_partitions WHERE lot_id='L-025' AND quality_status='held'")[0][0], 8)
        self.assertEqual(self.db("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'")[0][0], 40)


    def test_21_transaccion_falla_y_no_deja_escrituras_parciales(self):
        op = self.prepare().json()["proposed_operation"]["operation_id"]
        conn = sqlite3.connect(self.database)
        try:
            conn.execute("""CREATE TRIGGER reject_audit BEFORE INSERT ON audit_events
                        BEGIN SELECT RAISE(ABORT, 'simulated audit failure'); END""")
            conn.commit()
        finally:
            conn.close()
        response = self.confirm(op)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(self.db("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'")[0][0], 40)
        self.assertEqual(self.db("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025' AND quality_status='held'")[0][0], None)
        self.assertEqual(self.db("SELECT COUNT(*) FROM inventory_movements")[0][0], 0)
        self.assertEqual(self.db("SELECT status FROM operation_proposals WHERE operation_id=?", (op,))[0][0], "pending")

    def test_22_bloqueo_completo_de_particion_sin_cantidad_cero(self):
        data = self.payload()
        data["quantity"] = 30
        op = self.prepare(data).json()["proposed_operation"]["operation_id"]
        response = self.confirm(op)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.db("SELECT COUNT(*) FROM stock_partitions WHERE partition_id='STK-025-ASIG'")[0][0], 0)
        self.assertEqual(self.db("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'")[0][0], 40)
        self.assertEqual(self.db("SELECT quantity FROM stock_partitions WHERE lot_id='L-025' AND quality_status='held'")[0][0], 30)


if __name__ == "__main__":
    unittest.main()
