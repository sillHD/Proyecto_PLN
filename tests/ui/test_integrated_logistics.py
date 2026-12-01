import sys
from pathlib import Path

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "app")
)

from views.integrated_logistics import (
    preparar_logistica,
    estado_ubicacion
)


def respuesta():
    return {
        "schema_version": "1.0",
        "status": "ok",
        "data": [{
            "location_id": "CUAR-01",
            "name": "Zona de cuarentena DEMO",
            "location_type": "quarantine",
            "active": 1
        }],
        "evidence": [],
        "possibly_truncated": False
    }


def test_ubicacion_activa():
    rows = preparar_logistica(respuesta())
    assert rows[0]["location_id"] == "CUAR-01"
    assert estado_ubicacion(rows[0]["active"]) == "Activa"


def test_ubicacion_inactiva():
    assert estado_ubicacion(0) == "Inactiva"


def test_estado_desconocido():
    assert estado_ubicacion(None) == "Sin datos"


def test_lista_vacia():
    r = respuesta()
    r["data"] = []
    assert preparar_logistica(r) == []


def test_error_backend():
    r = respuesta()
    r["status"] = "error"

    with pytest.raises(ValueError):
        preparar_logistica(r)


def test_version_incompatible():
    r = respuesta()
    r["schema_version"] = "2.0"

    with pytest.raises(ValueError):
        preparar_logistica(r)


def test_identificador_ausente():
    r = respuesta()
    del r["data"][0]["location_id"]

    with pytest.raises(ValueError):
        preparar_logistica(r)


def test_estado_incompatible():
    r = respuesta()
    r["data"][0]["active"] = 7

    with pytest.raises(ValueError):
        preparar_logistica(r)
