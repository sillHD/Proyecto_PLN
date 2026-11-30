"""T05: catálogo versionado + herramienta de consulta autenticada.

No usa DB ni secretos reales. Verifica CA-07 y ausencia de escrituras.
"""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import app
from backend.procedures import _catalog


TOKEN = "t05-token-ficticio"
URL = "/v1/tools/consultar_procedimiento"
ROOT = Path(__file__).resolve().parents[2]


class TestT05Procedures(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.environment = patch.dict(os.environ, {"SERVICE_AUTH_TOKEN": TOKEN}, clear=False)
        self.environment.start()

    def tearDown(self):
        self.environment.stop()
        self.client.close()

    def request(self, payload, token=TOKEN):
        headers = {"Authorization": f"Bearer {token}"} if token is not None else {}
        return self.client.post(URL, headers=headers, json=payload)

    def test_01_catalogo_seis_escenarios_diferentes(self):
        c = _catalog()
        self.assertTrue(c["demo_only"])
        ids = {p["procedure_id"] for p in c["procedures"]}
        self.assertEqual(ids, {
            "PROC-FISURAS", "PROC-BLOQUEO", "PROC-CUARENTENA", "PROC-SUSTITUTOS",
            "PROC-ESCALAMIENTO", "PROC-LIBERACION"})

    def test_02_recupera_fisuras_con_version_vigencia_y_evidencia(self):
        r = self.request({"schema_version": "1.0", "procedure_id": "PROC-FISURAS", "on_date": "2026-11-29"})
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["data"]["procedure_version"], "1.0")
        self.assertTrue(body["data"]["demo_only"])
        self.assertEqual(body["evidence"][0]["procedure_id"], "PROC-FISURAS")
        self.assertEqual(body["evidence"][0]["procedure_version"], "1.0")
        self.assertTrue(body["data"]["escalate_when"])

    def test_03_no_inventa_procedimiento_ausente(self):
        r = self.request({"schema_version": "1.0", "procedure_id": "PROC-INEXISTENTE"})
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json()["error"]["code"], "NOT_FOUND")
        self.assertTrue(r.json()["error"]["details"]["escalate"])

    def test_04_rechaza_sin_credencial_o_incorrecta(self):
        body = {"schema_version": "1.0", "procedure_id": "PROC-FISURAS"}
        self.assertEqual(self.request(body, token=None).status_code, 401)
        self.assertEqual(self.request(body, token="incorrecta").status_code, 401)

    def test_05_rechaza_datos_o_fecha_invalidos(self):
        for body in [
            {"schema_version": "1.0", "procedure_id": "../catalog_v1.json"},
            {"schema_version": "1.0", "procedure_id": "PROC-FISURAS", "role": "quality"},
            {"schema_version": "1.0", "procedure_id": "PROC-FISURAS", "on_date": "2026-11-31"},
            {"schema_version": "2.0", "procedure_id": "PROC-FISURAS"},
        ]:
            with self.subTest(body=body):
                self.assertEqual(self.request(body).status_code, 400)

    def test_06_fecha_anterior_a_vigencia_no_aplica(self):
        r = self.request({"schema_version": "1.0", "procedure_id": "PROC-BLOQUEO", "on_date": "2026-10-01"})
        self.assertEqual(r.status_code, 404)

    def test_07_solo_calidad_puede_autorizar_bloqueo_y_liberacion(self):
        catalog = _catalog()
        for p in catalog["procedures"]:
            if p["procedure_id"] in {"PROC-BLOQUEO", "PROC-LIBERACION", "PROC-CUARENTENA"}:
                self.assertEqual(p["authorized_roles"], ["quality"])
        # Leer el procedimiento no concede permisos de ejecución.
        self.assertTrue(any("operación" in x.lower() for x in next(p for p in catalog["procedures"] if p["procedure_id"] == "PROC-LIBERACION")["requirements"]))

    def test_08_no_toca_base_de_datos(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "base_inexistente.sqlite3"
            with patch.dict(os.environ, {"DATABASE_URL": f"sqlite:///{path}"}):
                r = self.request({"schema_version": "1.0", "procedure_id": "PROC-ESCALAMIENTO"})
            self.assertEqual(r.status_code, 200)
            self.assertFalse(path.exists())

    def test_09_catalogo_corrupto_falla_explicito(self):
        with tempfile.TemporaryDirectory() as temp:
            fake = Path(temp) / "mal.json"
            fake.write_text('{"schema_version":"1.0", "demo_only":true, "procedures":[]}', encoding="utf-8")
            with patch("backend.procedures.CATALOG", fake):
                r = self.request({"schema_version": "1.0", "procedure_id": "PROC-FISURAS"})
            self.assertEqual(r.status_code, 503)
            self.assertEqual(r.json()["error"]["code"], "DEPENDENCY_UNAVAILABLE")

    def test_10_todas_las_respuestas_citan_version(self):
        for p in _catalog()["procedures"]:
            with self.subTest(id=p["procedure_id"]):
                r = self.request({"schema_version": "1.0", "procedure_id": p["procedure_id"]})
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.json()["data"]["procedure_version"], r.json()["evidence"][0]["procedure_version"])


if __name__ == "__main__":
    unittest.main()
