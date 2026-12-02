"""Presentación de propuestas y resultados sin ejecutar operaciones."""

import streamlit as st

from views.presentation import fecha


ESTADOS_EFECTOS = {
    "pending": "Pendiente",
    "sent": "Enviado o registrado",
    "failed": "Fallido",
    "unknown": "Resultado incierto",
    "in_flight": "En procesamiento"
}


def detalles_bloqueo(proposal):
    before = proposal.get("before", {})
    after = proposal.get("after", {})
    target = proposal.get("target", {})

    return {
        "lot_id": target.get("lot_id"),
        "order_id": target.get("order_id"),
        "allocation_id": target.get("allocation_id"),
        "physical_before": before.get("physical_quantity"),
        "physical_after": after.get("physical_quantity"),
        "held_before": before.get("held_quantity"),
        "held_after": after.get("held_quantity"),
        "replacement_needed": after.get("replacement_needed"),
        "quantity": proposal.get("quantity"),
        "unit": proposal.get("unit")
    }


def detalles_logistica(proposal):
    before = proposal.get("before", {})
    after = proposal.get("after", {})

    return {
        "order_id": proposal.get("target", {}).get("order_id"),
        "original_committed_at": before.get("original_committed_at"),
        "previous_scheduled_at": before.get("scheduled_at"),
        "scheduled_at": after.get("scheduled_at"),
        "end_at": after.get("end_at"),
        "calendar_expected": True,
        "telegram_recipient": after.get("notification_recipient"),
        "telegram_text": after.get("notification_text"),
        "telegram_requested": (
            after.get("notification_recipient") is not None
            and after.get("notification_text") is not None
        )
    }


def mostrar_impacto_propuesto(proposal):
    if proposal["type"] == "reprogram_dispatch":
        d = detalles_logistica(proposal)

        st.subheader("Fechas y efectos previstos")

        st.write("Pedido:", d["order_id"] or "Sin datos")
        st.write(
            "Fecha comprometida original:",
            fecha(d["original_committed_at"])
        )
        st.write(
            "Programación anterior:",
            fecha(d["previous_scheduled_at"])
        )
        st.write(
            "Nueva programación:",
            fecha(d["scheduled_at"])
        )
        st.write(
            "Fin programado:",
            fecha(d["end_at"])
        )

        st.info(
            "Google Calendar: se intentará actualizar "
            "el evento después de confirmar."
        )

        if d["telegram_requested"]:
            st.write("Telegram: aviso solicitado.")
            st.write("Destinatario:", d["telegram_recipient"])
            st.write("Texto exacto del aviso:")
            st.code(d["telegram_text"], language=None)
            st.caption(
                "La fecha local se muestra arriba. "
                "El texto autorizado se conserva sin modificar."
            )
        else:
            st.caption("Telegram: no se ha solicitado un aviso.")

        return

    d = detalles_bloqueo(proposal)

    st.subheader("Impacto previsto del bloqueo")

    c1, c2, c3 = st.columns(3)

    def valor(v):
        return v if v is not None else "Sin datos"

    c1.metric("Cantidad por retener", valor(d["quantity"]))
    c2.metric("Retenidas antes", valor(d["held_before"]))
    c3.metric("Retenidas después", valor(d["held_after"]))

    st.write("Lote:", d["lot_id"] or "Sin datos")
    st.write("Pedido:", d["order_id"] or "No incluido")
    st.write(
        "Asignación afectada:",
        d["allocation_id"] or "No incluida"
    )

    st.write(
        "Existencias físicas antes y después:",
        valor(d["physical_before"]),
        "/",
        valor(d["physical_after"])
    )

    replacement = d["replacement_needed"]

    if replacement is not None:
        st.write("Reposición prevista:", replacement)
    else:
        st.warning(
            "La propuesta no incluye una estimación del "
            "déficit del pedido. No se asumirá que es cero."
        )


def mostrar_resultado_confirmacion(result):
    status = result.get("status")

    if status == "ok":
        st.success(result.get("answer", "Operación registrada."))
    elif status == "partial":
        st.warning(result.get("answer", "Resultado parcial."))
        st.warning(
            "La operación puede estar guardada en la base "
            "de datos aunque existan efectos externos pendientes. "
            "No vuelvas a confirmar toda la operación."
        )
    else:
        st.error(result.get("answer", "Operación no completada."))

        error = result.get("error") or {}
        if error.get("code"):
            st.caption("Código: " + error["code"])

    operation = result.get("operation_result") or {}

    if isinstance(operation, dict):
        for key, label in [
            ("operation_id", "Operación"),
            ("movement_id", "Movimiento"),
            ("audit_id", "Auditoría")
        ]:
            if operation.get(key):
                st.write(label + ":", operation[key])

        data = operation.get("data") or {}

        if isinstance(data, dict):
            impacts = data.get("order_impacts")
            if isinstance(impacts, list) and impacts:
                st.subheader("Impacto registrado en pedidos")
                st.dataframe(impacts, hide_index=True)

            if data.get("original_committed_at"):
                st.write(
                    "Fecha original:",
                    fecha(data["original_committed_at"])
                )

            if data.get("scheduled_at"):
                st.write(
                    "Fecha programada:",
                    fecha(data["scheduled_at"])
                )

    effects = result.get("effects") or []

    if effects:
        st.subheader("Estado de los efectos externos")

        for effect in effects:
            kind = effect.get("kind", "Servicio")
            state = effect.get("status")
            label = ESTADOS_EFECTOS.get(
                state, state or "Sin datos"
            )

            if state == "sent":
                st.success(f"{kind}: {label}")
            else:
                st.warning(f"{kind}: {label}")

            if state in ("unknown", "in_flight"):
                st.caption(
                    "Requiere reconciliación. "
                    "No reenviar automáticamente."
                )
