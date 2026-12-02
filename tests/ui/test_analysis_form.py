import sys
from pathlib import Path
from datetime import date

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "app")
)

from views.analysis_form import construir_filtros


def test_historial_completo():
    r = construir_filtros(
        "lot", "L-025", "pre_dispatch", "all"
    )

    assert r["start_at"] is None
    assert r["end_at"] is None


def test_intervalo_colombia():
    r = construir_filtros(
        "lot",
        "L-025",
        "pre_dispatch",
        "range",
        date(2026, 11, 1),
        date(2026, 12, 1)
    )

    assert r["start_at"] == (
        "2026-11-01T00:00:00-05:00"
    )

    assert r["end_at"] == (
        "2026-12-01T00:00:00-05:00"
    )


@pytest.mark.parametrize(
    "scope,target",
    [
        ("lot", "L-025"),
        ("reference", "REF-001"),
        ("supplier", "SUP-A"),
        ("fabrication", "FAB-001"),
        ("shipment", "SHIP-001")
    ]
)
def test_alcances(scope, target):
    r = construir_filtros(
        scope, target, "pre_dispatch", "all"
    )

    assert r["target_type"] == scope
    assert r["target_id"] == target


@pytest.mark.parametrize(
    "stage",
    [
        "incoming",
        "in_process",
        "pre_dispatch",
        "post_dispatch"
    ]
)
def test_etapas(stage):
    r = construir_filtros(
        "lot", "L-025", stage, "all"
    )

    assert r["stage"] == stage


def test_identificador_vacio():
    with pytest.raises(ValueError):
        construir_filtros(
            "lot", "", "pre_dispatch", "all"
        )


def test_identificador_invalido():
    with pytest.raises(ValueError):
        construir_filtros(
            "lot", "../invalid",
            "pre_dispatch", "all"
        )


def test_intervalo_invertido():
    with pytest.raises(ValueError):
        construir_filtros(
            "lot",
            "L-025",
            "pre_dispatch",
            "range",
            date(2026, 12, 1),
            date(2026, 11, 1)
        )


def test_intervalo_igual():
    with pytest.raises(ValueError):
        construir_filtros(
            "lot",
            "L-025",
            "pre_dispatch",
            "range",
            date(2026, 12, 1),
            date(2026, 12, 1)
        )


from streamlit.testing.v1 import AppTest


def preview_form():
    from views.analysis_form import mostrar_formulario_analisis

    mostrar_formulario_analisis()


@pytest.fixture
def form_ui():
    a = AppTest.from_function(
        preview_form,
        default_timeout=30
    ).run()

    assert not a.exception
    return a


def control(a, tipo, label):
    return next(
        w for w in getattr(a, tipo)
        if w.label == label
    )


def validar(a):
    control(
        a,
        "button",
        "Validar parámetros"
    ).click().run()

    assert not a.exception


def test_visual_controles(form_ui):
    a = form_ui

    assert len(a.selectbox) == 2
    assert len(a.date_input) == 2

    assert control(
        a,
        "text_input",
        "Identificador"
    )


def test_visual_sin_consulta_automatica(form_ui):
    a = form_ui

    assert not a.success
    assert not a.json
    assert not a.error


def test_visual_identificador_vacio(form_ui):
    a = form_ui

    validar(a)

    assert a.error
    assert not a.success


def test_visual_historial_completo(form_ui):
    a = form_ui

    control(
        a,
        "text_input",
        "Identificador"
    ).set_value("L-025")

    validar(a)

    assert a.success
    assert not a.error
    assert a.json

    assert any(
        "No se ha ejecutado ningún análisis"
        in x.value
        for x in a.info
    )


def test_visual_identificador_invalido(form_ui):
    a = form_ui

    control(
        a,
        "text_input",
        "Identificador"
    ).set_value("../invalid")

    validar(a)

    assert a.error
    assert not a.success


def test_visual_intervalo_valido(form_ui):
    a = form_ui

    control(
        a,
        "text_input",
        "Identificador"
    ).set_value("L-025")

    control(
        a,
        "radio",
        "Período estadístico"
    ).set_value("range")

    a.date_input[0].set_value(
        date(2026, 11, 1)
    )

    a.date_input[1].set_value(
        date(2026, 12, 1)
    )

    validar(a)

    assert a.success
    assert not a.error


def test_visual_intervalo_invertido(form_ui):
    a = form_ui

    control(
        a,
        "text_input",
        "Identificador"
    ).set_value("L-025")

    control(
        a,
        "radio",
        "Período estadístico"
    ).set_value("range")

    a.date_input[0].set_value(
        date(2026, 12, 1)
    )

    a.date_input[1].set_value(
        date(2026, 11, 1)
    )

    validar(a)

    assert a.error
    assert not a.success

    assert any(
        "posterior" in x.value
        for x in a.error
    )
