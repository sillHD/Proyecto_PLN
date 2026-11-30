"""T17: pruebas de genealogia, tasas comparables, reinspecciones y lectura HTTP."""

from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import app
from backend.quality_analysis import calculate_quality
from data.demo.seed_demo import migrate, seed


class TestT17Quality(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "quality.sqlite3"
        with closing(sqlite3.connect(self.database)) as conn:
            migrate(conn)
            seed(conn)
        self.connection = sqlite3.connect(self.database)
        self.connection.row_factory = sqlite3.Row

    def tearDown(self):
        self.connection.close()
        self.temp.cleanup()

    def calc(self, target_type="lot", target_id="L-025", **kwargs):
        return calculate_quality(self.connection, target_type=target_type, target_id=target_id, **kwargs)

    def test_01_no_altera_40_piezas_l025(self):
        row = self.connection.execute("SELECT SUM(quantity) FROM stock_partitions WHERE lot_id='L-025'").fetchone()
        self.assertEqual(row[0], 40)
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM quality_samples WHERE lot_id='L-025'").fetchone()[0], 10)

    def test_02_tasa_l025_dos_sobre_diez(self):
        d = self.calc()
        self.assertEqual(d["metrics"]["numerator"], 2)
        self.assertEqual(d["metrics"]["denominator"], 10)
        self.assertEqual(d["metrics"]["defect_rate"], 0.2)
        self.assertEqual(d["metrics"]["unit"], "piece")

    def test_03_dos_defectos_misma_pieza_no_duplican_denominador(self):
        d = self.calc()
        self.assertEqual(d["metrics"]["defect_records"], 3)
        self.assertEqual(d["metrics"]["nonconforming_units"], 2)

    def test_04_reinspeccion_ultima_prevalece_una_pieza(self):
        d = self.calc(target_id="L-026")
        self.assertEqual(d["metrics"]["denominator"], 8)
        self.assertEqual(d["metrics"]["numerator"], 1)
        self.assertEqual(d["metrics"]["reinspection_events_excluded"], 1)
        self.assertEqual(d["metrics"]["defect_rate"], 1/8)

    def test_05_referencia_tasa_ponderada_no_promedio_simple(self):
        d = self.calc("reference", "REF-001")
        # L-025: 2/10; L-026: 1/8; L-027: 2/3; L-032: cero inspeccionadas.
        self.assertEqual((d["metrics"]["numerator"], d["metrics"]["denominator"]), (5,21))
        self.assertAlmostEqual(d["metrics"]["defect_rate"],5/21)
        self.assertNotAlmostEqual(d["metrics"]["defect_rate"],(2/10+1/8+2/3)/3)

    def test_06_sin_inspecciones_tasa_es_null_no_cero(self):
        d=self.calc(target_id="L-032")
        self.assertEqual(d["metrics"]["denominator"],0)
        self.assertIsNone(d["metrics"]["defect_rate"])
        self.assertIn("ZERO_DENOMINATOR",[w["code"] for w in d["warnings"]])
        self.assertIn("UNKNOWN_ORIGIN",[w["code"] for w in d["warnings"]])

    def test_07_proveedor_multiple_no_duplicar_muestras(self):
        d=self.calc(target_id="L-031")
        self.assertEqual(d["metrics"]["denominator"],3)
        self.assertEqual(d["missing"]["multiple_origin_lot_ids"],["L-031"])
        self.assertFalse([g for g in d["groups"] if g["dimension"]=="supplier_id"])
        self.assertIn("MULTIPLE_ORIGINS",[w["code"] for w in d["warnings"]])

    def test_07b_proveedor_no_se_atribuye_lote_con_varios_origenes(self):
        d=self.calc("supplier", "SUP-A")
        # Se excluye L-031 (multiorigen), aunque tiene un origen SUP-A.
        self.assertEqual(d["metrics"]["denominator"],18)
        self.assertEqual(d["metrics"]["numerator"],5)
        self.assertIn("AMBIGUOUS_ORIGIN_EXCLUDED",[w["code"] for w in d["warnings"]])

    def test_08_origen_con_proceso_y_turno_no_afirma_causa(self):
        d=self.calc("reference", "REF-001")
        codes={w["code"] for w in d["warnings"]}
        self.assertIn("PROCESS_SHIFT_CONFOUNDING", codes)
        self.assertIn("DESCRIPTIVE_ONLY", codes)

    def test_09_envio_completo_dos_lotes_y_postenvio(self):
        rows=self.connection.execute(
            "SELECT lot_id,shipped_quantity FROM quality_shipment_lines WHERE shipment_id='ENV-001' ORDER BY lot_id").fetchall()
        self.assertEqual([tuple(r) for r in rows],[("L-030",4),("L-031",2)])
        d=self.calc("shipment", "ENV-001",stage="post_dispatch")
        self.assertEqual(d["metrics"]["denominator"],3)
        self.assertEqual(d["metrics"]["numerator"],1)
        self.assertAlmostEqual(d["metrics"]["defect_rate"],1/3)
        self.assertEqual({g["key"] for g in d["groups"] if g["dimension"]=="lot_id"},{"L-030","L-031"})

    def test_10_filtros_intervalo_inicio_incluido_fin_excluido(self):
        d=self.calc(target_id="L-026",start_at="2026-11-28T10:00:00Z",end_at="2026-11-29T00:00:00Z")
        self.assertEqual(d["metrics"]["denominator"],1)
        self.assertEqual(d["metrics"]["numerator"],0)
        d2=self.calc(target_id="L-026",start_at="2026-11-28T10:00:00Z",end_at="2026-11-28T10:00:00.001Z")
        self.assertEqual(d2["metrics"]["denominator"],1)
        d3=self.calc(target_id="L-026",start_at="2026-11-28T10:00:00.001Z",end_at="2026-11-29T00:00:00Z")
        self.assertEqual(d3["metrics"]["denominator"],0)

    def test_11_mismo_snapshot_y_analisis_puro(self):
        before=self.connection.execute("SELECT COUNT(*) FROM inspection_events").fetchone()[0]
        a=self.calc()
        b=self.calc()
        self.assertEqual(a["analysis_id"],b["analysis_id"])
        self.assertEqual(a["snapshot_id"],b["snapshot_id"])
        self.assertFalse(a["snapshot_persisted"])
        self.assertEqual(before,self.connection.execute("SELECT COUNT(*) FROM inspection_events").fetchone()[0])
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM inventory_movements").fetchone()[0],0)

    def test_12_rechaza_etapa_fecha_o_id_invalidos(self):
        for kwargs in [dict(stage="causal_analysis"),dict(start_at="2026-11-29"),
                       dict(start_at="2026-11-29T00:00:00Z",end_at="2026-11-29T00:00:00Z"),
                       dict(target_id="../../../tmp")]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.calc(**kwargs)

    def test_13_lote_no_existe_diferente_de_lote_sin_muestras(self):
        self.assertIsNone(self.calc(target_id="L-999"))
        self.assertIsNotNone(self.calc(target_id="L-032"))

    def test_14_valida_lote_y_linea_de_envio(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute("""
                INSERT INTO inspection_events(inspection_id,sample_id,inspection_stage,inspected_at,outcome,shipment_line_id)
                VALUES ('FAIL','SM-L-025-U-001','post_dispatch','2026-11-29T00:00:00Z','conforming','ENV-001-030')""")
        self.connection.rollback()

    def test_15_http_exige_token_y_schema_no_acepta_rol(self):
        with patch.dict(os.environ, {"SERVICE_AUTH_TOKEN":"t17-secret-demo","DATABASE_URL":f"sqlite:///{self.database}"}):
            with TestClient(app) as client:
                url="/v1/tools/analisis_calidad"
                body={"schema_version":"1.0","target_type":"lot","target_id":"L-025"}
                self.assertEqual(client.post(url,json=body).status_code,401)
                headers={"Authorization":"Bearer t17-secret-demo"}
                r=client.post(url,json=body,headers=headers)
                self.assertEqual(r.status_code,200, r.text)
                self.assertEqual(r.json()["data"]["metrics"]["defect_rate"],.2)
                self.assertEqual(client.post(url,json={**body,"role":"admin"},headers=headers).status_code,400)
                self.assertEqual(client.post(url,json={**body,"target_id":"L-999"},headers=headers).status_code,404)
                self.assertEqual(client.post(url,json={**body,"stage":"post_dispatch","target_id":"ENV-001","target_type":"shipment"},headers=headers).status_code,200)

    def test_16_api_sin_tablas_rechaza_sin_crear_db(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake=Path(tmp)/"inexistente.sqlite3"
            with patch.dict(os.environ,{"SERVICE_AUTH_TOKEN":"t17-secret-demo","DATABASE_URL":f"sqlite:///{fake}"}):
                with TestClient(app) as client:
                    r=client.post("/v1/tools/analisis_calidad",headers={"Authorization":"Bearer t17-secret-demo"},
                                  json={"schema_version":"1.0","target_type":"lot","target_id":"L-025"})
                    self.assertEqual(r.status_code,503)
                    self.assertFalse(fake.exists())


if __name__ == "__main__":
    unittest.main()
