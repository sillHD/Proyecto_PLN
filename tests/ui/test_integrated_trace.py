import sys
import csv
from io import BytesIO, StringIO
from pathlib import Path

from openpyxl import load_workbook

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "app")
)

from views.integrated_analysis import export_snapshot
from reports.quality_report import (
    sections,
    csv_quality,
    excel_quality,
    pdf_quality
)


def resultado():
    return {
        "analysis_id": "ANL-TEST",
        "snapshot_id": "sha256:demo",
        "generated_at": "2026-12-01T21:23:00Z",
        "scope": {"target_type": "lot"},
        "target_id": "L-025",
        "filters": {
            "stage": "pre_dispatch",
            "start_at": None,
            "end_at": None
        },
        "warnings": [],
        "metrics": {
            "denominator": 10,
            "numerator": 2,
            "defect_rate": 0.2,
            "unit": "piece",
            "sampling_coverage": None
        },
        "groups": [],
        "defect_types": [],
        "series": [],
        "evidence": [{
            "record_id": "INSP-L-025-002",
            "source": "inspection_events",
            "updated_at": "2026-11-26T10:00:00Z",
            "version": 1,
            "data": {
                "lot_id": "L-025",
                "stage": "pre_dispatch",
                "outcome": "nonconforming"
            }
        }]
    }


def snapshot():
    return export_snapshot(
        resultado(),
        "Análisis descriptivo de prueba."
    )


def test_conserva_evidencia():
    s = snapshot()
    assert len(s["trace"]) == 1
    assert s["trace"][0]["record_id"] == "INSP-L-025-002"
    assert s["trace"][0]["outcome"] == "nonconforming"
    assert s["trace"][0]["supplier"] is None
    assert s["metrics"][0]["rate"] == 0.2


def test_seccion_trazabilidad():
    s = snapshot()

    name, cols, rows = next(
        x for x in sections(s)
        if x[0] == "Trazabilidad"
    )

    assert len(rows) == 1
    assert "record_id" in cols
    assert "outcome" in cols
    assert "INSP-L-025-002" in rows[0]


def test_trazabilidad_csv():
    contenido = csv_quality(snapshot()).decode("utf-8-sig")
    rows = list(csv.reader(StringIO(contenido)))

    assert any(
        "INSP-L-025-002" in row
        and "nonconforming" in row
        for row in rows
    )


def test_trazabilidad_excel():
    wb = load_workbook(
        BytesIO(excel_quality(snapshot()))
    )

    rows = list(wb["Trazabilidad"].values)

    assert "record_id" in rows[0]
    assert "INSP-L-025-002" in rows[1]
    assert "nonconforming" in rows[1]


def test_pdf_generado():
    contenido = pdf_quality(snapshot())

    assert contenido.startswith(b"%PDF")
    assert len(contenido) > 1000
