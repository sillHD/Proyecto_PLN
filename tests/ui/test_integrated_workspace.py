import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "app")
)

from views.integrated_workspace import analisis_disponibles


def mensaje(aid="ANL-001", status="ok"):
    return {
        "role": "assistant",
        "content": {
            "status": status,
            "request_id": "REQ-001",
            "answer": "Resultado descriptivo.",
            "analysis": {
                "analysis_id": aid,
                "snapshot_id": "sha256:demo"
            }
        }
    }


def test_conversacion_vacia():
    assert analisis_disponibles({}) == []


def test_recuperar_analisis():
    conv = {"messages": [mensaje()]}
    rows = analisis_disponibles(conv)

    assert len(rows) == 1
    assert rows[0]["analysis"]["analysis_id"] == "ANL-001"


def test_no_duplicar_analisis():
    conv = {"messages": [mensaje(), mensaje()]}

    assert len(analisis_disponibles(conv)) == 1


def test_ignorar_errores():
    conv = {
        "messages": [mensaje(status="error")]
    }

    assert analisis_disponibles(conv) == []


def test_ignorar_mensaje_usuario():
    msg = mensaje()
    msg["role"] = "user"

    assert analisis_disponibles(
        {"messages": [msg]}
    ) == []


def test_snapshot_obligatorio():
    msg = mensaje()

    del msg["content"]["analysis"]["snapshot_id"]

    assert analisis_disponibles(
        {"messages": [msg]}
    ) == []
