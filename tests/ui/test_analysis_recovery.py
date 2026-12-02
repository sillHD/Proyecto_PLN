import sys
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "app")
)

import client


@pytest.fixture
def entorno(monkeypatch):
    monkeypatch.setattr(
        client,
        "CONFIG",
        SimpleNamespace(
            app_mode="integrated",
            analysis_url="http://n8n/webhook/bodega/v1/analysis"
        )
    )

    monkeypatch.setattr(
        client,
        "actor_headers",
        lambda: {"X-Actor-Token": "token-prueba"}
    )


def resultado():
    return {
        "status": "ok",
        "analysis": {
            "analysis_id": "analysis-demo",
            "snapshot_id": "sha256:demo",
            "generated_at": "2026-12-01T21:23:00Z",
            "scope": {
                "target_type": "lot",
                "target_id": "L-025"
            },
            "target_id": "L-025",
            "filters": {
                "stage": "pre_dispatch",
                "start_at": None,
                "end_at": None
            },
            "metrics": {
                "numerator": 2,
                "denominator": 10,
                "defect_rate": 0.2,
                "unit": "piece"
            },
            "groups": [],
            "series": [],
            "defect_types": [],
            "warnings": [],
            "snapshot_persisted": True,
            "demo_only": True
        }
    }


def test_recuperacion_exitosa(entorno, monkeypatch):
    original = resultado()

    def enviar(url, request, headers):
        assert url.endswith("/analysis")
        assert request["analysis_id"] == "analysis-demo"
        assert request["schema_version"] == "1.0"
        assert headers["X-Actor-Token"] == "token-prueba"
        assert "role" not in request
        assert "token" not in request
        return deepcopy(original)

    monkeypatch.setattr(client, "enviar_http", enviar)

    r = client.recuperar_analisis("analysis-demo")

    assert r == original
    assert r["analysis"]["metrics"]["defect_rate"] == 0.2


def test_identificador_invalido(entorno, monkeypatch):
    def prohibido(*args):
        pytest.fail("No debe realizar una solicitud HTTP.")

    monkeypatch.setattr(client, "enviar_http", prohibido)

    r = client.recuperar_analisis("../invalid")

    assert r["error"]["code"] == "VALIDATION_ERROR"


def test_sin_credencial(entorno, monkeypatch):
    monkeypatch.setattr(client, "actor_headers", lambda: None)

    r = client.recuperar_analisis("analysis-demo")

    assert r["error"]["code"] == "UNAUTHENTICATED"


def test_analisis_inexistente(entorno, monkeypatch):
    def enviar(url, request, headers):
        return client.failure(
            request["request_id"],
            "NOT_FOUND",
            "Análisis no encontrado."
        )

    monkeypatch.setattr(client, "enviar_http", enviar)

    r = client.recuperar_analisis("analysis-demo")

    assert r["error"]["code"] == "NOT_FOUND"


def test_identificador_distinto(entorno, monkeypatch):
    r = resultado()
    r["analysis"]["analysis_id"] = "otro-analisis"

    monkeypatch.setattr(
        client, "enviar_http", lambda *args: r
    )

    respuesta = client.recuperar_analisis("analysis-demo")

    assert respuesta["error"]["code"] == "INVALID_RESPONSE"


def test_snapshot_no_persistido(entorno, monkeypatch):
    r = resultado()
    r["analysis"]["snapshot_persisted"] = False

    monkeypatch.setattr(
        client, "enviar_http", lambda *args: r
    )

    respuesta = client.recuperar_analisis("analysis-demo")

    assert respuesta["error"]["code"] == "INVALID_RESPONSE"


def test_snapshot_ausente(entorno, monkeypatch):
    r = resultado()
    del r["analysis"]["snapshot_id"]

    monkeypatch.setattr(
        client, "enviar_http", lambda *args: r
    )

    respuesta = client.recuperar_analisis("analysis-demo")

    assert respuesta["error"]["code"] == "INVALID_RESPONSE"


def test_metricas_incompletas(entorno, monkeypatch):
    r = resultado()
    del r["analysis"]["metrics"]["denominator"]

    monkeypatch.setattr(
        client, "enviar_http", lambda *args: r
    )

    respuesta = client.recuperar_analisis("analysis-demo")

    assert respuesta["error"]["code"] == "INVALID_RESPONSE"


def test_modo_fixture(entorno, monkeypatch):
    monkeypatch.setattr(
        client,
        "CONFIG",
        SimpleNamespace(app_mode="fixture")
    )

    r = client.recuperar_analisis("analysis-demo")

    assert r["error"]["code"] == "VALIDATION_ERROR"


from streamlit.testing.v1 import AppTest


def preview_recovery():
    import streamlit as st
    from views import analysis_recovery as ar

    st.session_state.setdefault(
        "session_id", "conversation-demo"
    )

    st.text_input("Credencial", key="actor_token")
    st.text_input("Conversación", key="session_id")

    def mock_recovery(aid):
        if aid != "analysis-demo":
            return {
                "status": "error",
                "answer": "Análisis no encontrado.",
                "error": {"code": "NOT_FOUND"}
            }

        return {
            "status": "ok",
            "answer": "Resultado estadístico de prueba.",
            "request_id": "req-demo",
            "analysis": {
                "analysis_id": aid,
                "snapshot_id": "snapshot-demo"
            }
        }

    def mock_render(raw, answer, key):
        st.write("SNAPSHOT_VISIBLE")

    ar.recuperar_analisis = mock_recovery
    ar.mostrar_analisis_integrado = mock_render

    ar.mostrar_recuperacion_analisis(
        "Análisis de calidad"
    )


@pytest.fixture
def recovery_ui():
    from views import analysis_recovery as ar

    original_recovery = ar.recuperar_analisis
    original_render = ar.mostrar_analisis_integrado

    try:
        a = AppTest.from_function(
            preview_recovery,
            default_timeout=30
        ).run()

        assert not a.exception

        a.text_input(
            key="actor_token"
        ).set_value("token-A").run()

        a.text_input(
            key="recovery_id_Análisis de calidad"
        ).set_value("analysis-demo").run()

        yield a

    finally:
        ar.recuperar_analisis = original_recovery
        ar.mostrar_analisis_integrado = original_render


def recuperar_ui(a):
    a.button(
        key="recovery_submit_Análisis de calidad"
    ).click().run()

    assert not a.exception


def visible(a):
    return any(
        "SNAPSHOT_VISIBLE" in x.value
        for x in a.markdown
    )


def test_visual_recuperacion_exitosa(recovery_ui):
    recuperar_ui(recovery_ui)

    assert visible(recovery_ui)

    assert any(
        "Análisis persistente recuperado" in x.value
        for x in recovery_ui.success
    )


def test_visual_aislamiento_credencial(recovery_ui):
    recuperar_ui(recovery_ui)
    assert visible(recovery_ui)

    recovery_ui.text_input(
        key="actor_token"
    ).set_value("token-B").run()

    assert not recovery_ui.exception
    assert not visible(recovery_ui)


def test_visual_aislamiento_conversacion(recovery_ui):
    recuperar_ui(recovery_ui)
    assert visible(recovery_ui)

    recovery_ui.text_input(
        key="session_id"
    ).set_value("conversation-other").run()

    assert not recovery_ui.exception
    assert not visible(recovery_ui)


def test_visual_cambio_identificador(recovery_ui):
    recuperar_ui(recovery_ui)
    assert visible(recovery_ui)

    recovery_ui.text_input(
        key="recovery_id_Análisis de calidad"
    ).set_value("analysis-other").run()

    assert not recovery_ui.exception
    assert not visible(recovery_ui)


def test_visual_error_sin_resultado_anterior(recovery_ui):
    recuperar_ui(recovery_ui)
    assert visible(recovery_ui)

    recovery_ui.text_input(
        key="recovery_id_Análisis de calidad"
    ).set_value("analysis-other").run()

    recuperar_ui(recovery_ui)

    assert not visible(recovery_ui)

    assert any(
        "Análisis no encontrado" in x.value
        for x in recovery_ui.error
    )


def test_visual_sin_credencial(recovery_ui):
    recuperar_ui(recovery_ui)
    assert visible(recovery_ui)

    recovery_ui.text_input(
        key="actor_token"
    ).set_value("").run()

    assert not recovery_ui.exception
    assert not visible(recovery_ui)

    assert any(
        "credencial" in x.value
        for x in recovery_ui.warning
    )
