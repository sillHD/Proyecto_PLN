import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "app")
)

from views.confirmation_details import (
    detalles_bloqueo,
    detalles_logistica
)


def bloqueo():
    return {
        "type": "block_quantity",
        "target": {
            "lot_id": "L-025",
            "allocation_id": "ALLOC-018-025"
        },
        "quantity": 5,
        "unit": "piece",
        "before": {
            "physical_quantity": 40,
            "held_quantity": 0
        },
        "after": {
            "physical_quantity": 40,
            "held_quantity": 5
        }
    }


def despacho():
    return {
        "type": "reprogram_dispatch",
        "target": {"order_id": "P-018"},
        "before": {
            "original_committed_at": "2026-12-03T15:00:00Z",
            "scheduled_at": "2026-12-03T15:00:00Z"
        },
        "after": {
            "scheduled_at": "2026-12-04T15:00:00Z",
            "end_at": "2026-12-04T16:00:00Z",
            "notification_recipient": "demo",
            "notification_text": "Aviso autorizado."
        }
    }


def test_bloqueo_conserva_cantidades():
    d = detalles_bloqueo(bloqueo())
    assert d["physical_before"] == 40
    assert d["physical_after"] == 40
    assert d["held_before"] == 0
    assert d["held_after"] == 5


def test_no_inventa_reposicion():
    assert detalles_bloqueo(
        bloqueo()
    )["replacement_needed"] is None


def test_conserva_asignacion():
    d = detalles_bloqueo(bloqueo())
    assert d["allocation_id"] == "ALLOC-018-025"


def test_reposicion_explicita():
    p = bloqueo()
    p["after"]["replacement_needed"] = 5
    assert detalles_bloqueo(p)["replacement_needed"] == 5


def test_fecha_original_conservada():
    d = detalles_logistica(despacho())

    assert d["original_committed_at"] == (
        "2026-12-03T15:00:00Z"
    )

    assert d["scheduled_at"] == (
        "2026-12-04T15:00:00Z"
    )


def test_calendar_previsto():
    assert detalles_logistica(
        despacho()
    )["calendar_expected"] is True


def test_telegram_autorizado():
    d = detalles_logistica(despacho())

    assert d["telegram_requested"] is True
    assert d["telegram_text"] == "Aviso autorizado."


def test_telegram_no_solicitado():
    p = despacho()
    p["after"]["notification_recipient"] = None
    p["after"]["notification_text"] = None

    assert detalles_logistica(
        p
    )["telegram_requested"] is False


from streamlit.testing.v1 import AppTest
from views.confirmation_details import (
    mostrar_impacto_propuesto,
    mostrar_resultado_confirmacion
)


def preview_bloqueo():
    from views.confirmation_details import mostrar_impacto_propuesto

    mostrar_impacto_propuesto({
        "type": "block_quantity",
        "target": {
            "lot_id": "L-025",
            "allocation_id": "ALLOC-018-025"
        },
        "quantity": 5,
        "unit": "piece",
        "before": {
            "physical_quantity": 40,
            "held_quantity": 0
        },
        "after": {
            "physical_quantity": 40,
            "held_quantity": 5
        }
    })


def preview_logistica():
    from views.confirmation_details import mostrar_impacto_propuesto

    mostrar_impacto_propuesto({
        "type": "reprogram_dispatch",
        "target": {"order_id": "P-018"},
        "before": {
            "original_committed_at": "2026-12-03T15:00:00Z",
            "scheduled_at": "2026-12-03T15:00:00Z"
        },
        "after": {
            "scheduled_at": "2026-12-04T15:00:00Z",
            "end_at": "2026-12-04T16:00:00Z",
            "notification_recipient": "DEMO",
            "notification_text": "Aviso autorizado."
        }
    })


def preview_parcial():
    from views.confirmation_details import mostrar_resultado_confirmacion

    mostrar_resultado_confirmacion({
        "status": "partial",
        "answer": "Fecha guardada en el pedido.",
        "operation_result": {
            "operation_id": "dispatch-demo",
            "audit_id": "audit-demo"
        },
        "effects": [
            {"kind": "calendar", "status": "failed"},
            {"kind": "telegram", "status": "pending"}
        ]
    })


def preview_incierto():
    from views.confirmation_details import mostrar_resultado_confirmacion

    mostrar_resultado_confirmacion({
        "status": "partial",
        "answer": "Resultado externo incierto.",
        "effects": [
            {"kind": "telegram", "status": "unknown"}
        ]
    })


def preview_exitoso():
    from views.confirmation_details import mostrar_resultado_confirmacion

    mostrar_resultado_confirmacion({
        "status": "ok",
        "answer": "Bloqueo confirmado.",
        "operation_result": {
            "operation_id": "op-demo",
            "movement_id": "mov-demo",
            "audit_id": "audit-demo"
        }
    })


def test_visual_bloqueo():
    a = AppTest.from_function(preview_bloqueo).run()

    assert not a.exception

    metrics = {m.label: m.value for m in a.metric}

    assert metrics["Cantidad por retener"] == "5"
    assert metrics["Retenidas antes"] == "0"
    assert metrics["Retenidas después"] == "5"

    assert any(
        "déficit" in w.value
        for w in a.warning
    )


def test_visual_logistica():
    a = AppTest.from_function(preview_logistica).run()

    assert not a.exception

    assert any(
        "Google Calendar" in x.value
        for x in a.info
    )

    assert any(
        "Aviso autorizado." in x.value
        for x in a.code
    )


def test_visual_resultado_parcial():
    a = AppTest.from_function(preview_parcial).run()

    assert not a.exception
    assert not a.error

    mensajes = " ".join(w.value for w in a.warning)

    assert "No vuelvas a confirmar" in mensajes
    assert "calendar" in mensajes
    assert "telegram" in mensajes


def test_visual_resultado_incierto():
    a = AppTest.from_function(preview_incierto).run()

    assert not a.exception

    assert any(
        "No reenviar automáticamente" in x.value
        for x in a.caption
    )


def test_visual_resultado_exitoso():
    a = AppTest.from_function(preview_exitoso).run()

    assert not a.exception
    assert not a.error

    assert any(
        "Bloqueo confirmado" in x.value
        for x in a.success
    )
