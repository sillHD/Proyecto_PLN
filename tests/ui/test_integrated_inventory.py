import sys
from pathlib import Path

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "app")
)

from views.integrated_inventory import preparar_inventario


def respuesta():
    return {
        "schema_version": "1.0",
        "status": "ok",
        "tool": "consultar_lote",
        "data": {
            "lot_id": "L-025",
            "reference_id": "REF-001",
            "physical_quantity": 40,
            "conforming_quantity": 40,
            "held_quantity": 0,
            "assigned_usable_quantity": 30,
            "available_quantity": 10,
            "unlocated_quantity": 0,
            "unit": "piece",
            "order_impacts": [],
        },
        "evidence": [],
    }


def test_cantidades():
    data = preparar_inventario(respuesta())

    assert data["physical_quantity"] == 40
    assert data["available_quantity"] == 10
    assert data["assigned_usable_quantity"] == 30


def test_cero_no_es_null():
    r = respuesta()

    r["data"]["held_quantity"] = 0
    r["data"]["unlocated_quantity"] = None

    data = preparar_inventario(r)

    assert data["held_quantity"] == 0
    assert data["unlocated_quantity"] is None


def test_contrato_incompatible():
    r = respuesta()
    r["schema_version"] = "2.0"

    with pytest.raises(ValueError):
        preparar_inventario(r)


def test_error_del_backend():
    r = respuesta()
    r["status"] = "error"

    with pytest.raises(ValueError):
        preparar_inventario(r)


def test_datos_ausentes():
    r = respuesta()
    r["data"] = None

    with pytest.raises(ValueError):
        preparar_inventario(r)


def test_lote_ausente():
    r = respuesta()
    del r["data"]["lot_id"]

    with pytest.raises(ValueError):
        preparar_inventario(r)
