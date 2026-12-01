import sys
from pathlib import Path

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "app")
)

from views.integrated_orders import preparar_pedidos


def respuesta():
    return {
        "schema_version": "1.0",
        "status": "ok",
        "data": [{
            "order_id": "P-018",
            "allocation_id": "ALLOC-018-025",
            "committed_quantity": 30,
            "usable_quantity": 30,
            "shortfall_quantity": 0
        }],
        "evidence": []
    }


def test_pedido_sin_deficit():
    rows = preparar_pedidos(respuesta())
    assert rows[0]["committed_quantity"] == 30
    assert rows[0]["usable_quantity"] == 30
    assert rows[0]["shortfall_quantity"] == 0


def test_pedido_con_deficit():
    r = respuesta()
    r["data"][0]["usable_quantity"] = 25
    r["data"][0]["shortfall_quantity"] = 5

    rows = preparar_pedidos(r)
    assert rows[0]["shortfall_quantity"] == 5


def test_pedido_sin_datos():
    r = respuesta()
    r["data"][0]["shortfall_quantity"] = None

    assert preparar_pedidos(r)[0]["shortfall_quantity"] is None


def test_lista_vacia():
    r = respuesta()
    r["data"] = []

    assert preparar_pedidos(r) == []


def test_error_backend():
    r = respuesta()
    r["status"] = "error"

    with pytest.raises(ValueError):
        preparar_pedidos(r)


def test_version_incompatible():
    r = respuesta()
    r["schema_version"] = "2.0"

    with pytest.raises(ValueError):
        preparar_pedidos(r)


def test_pedido_sin_identificador():
    r = respuesta()
    del r["data"][0]["order_id"]

    with pytest.raises(ValueError):
        preparar_pedidos(r)


def test_datos_invalidos():
    r = respuesta()
    r["data"] = None

    with pytest.raises(ValueError):
        preparar_pedidos(r)
