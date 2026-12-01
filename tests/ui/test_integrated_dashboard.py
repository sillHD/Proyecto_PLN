import sys
from pathlib import Path

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "app")
)

from views.integrated_dashboard import (
    tasa,
    porcentaje,
    preparar_indicadores
)


def respuesta():
    return {
        "schema_version": "1.0",
        "status": "ok",
        "data": {
            "lot_id": "L-025",
            "physical_quantity": 40,
            "conforming_quantity": 40,
            "held_quantity": 0,
            "available_quantity": 10,
            "assigned_usable_quantity": 30,
            "unlocated_quantity": 0,
            "unit": "piece"
        },
        "evidence": []
    }


def test_retencion():
    assert tasa(5, 40) == 0.125


def test_disponibilidad():
    assert tasa(10, 40) == 0.25


def test_denominador_cero():
    assert tasa(0, 0) is None


def test_numerador_desconocido():
    assert tasa(None, 40) is None


def test_denominador_desconocido():
    assert tasa(5, None) is None


def test_cero_valido():
    assert tasa(0, 40) == 0


def test_formato_porcentaje():
    assert porcentaje(0.125) == "12.50%"


def test_indicadores_l025():
    d = preparar_indicadores(respuesta())

    assert d["physical_quantity"] == 40
    assert d["availability_rate"] == 0.25
    assert d["retention_rate"] == 0
    assert d["unlocated_rate"] == 0


def test_indicadores_despues_bloqueo():
    r = respuesta()
    r["data"]["held_quantity"] = 5
    r["data"]["conforming_quantity"] = 35
    r["data"]["assigned_usable_quantity"] = 25

    d = preparar_indicadores(r)

    assert d["retention_rate"] == 0.125
    assert d["availability_rate"] == 0.25


def test_error_backend():
    r = respuesta()
    r["status"] = "error"

    with pytest.raises(ValueError):
        preparar_indicadores(r)
