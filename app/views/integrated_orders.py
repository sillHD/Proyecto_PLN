"""Presentación de pedidos asociados a un lote."""

import streamlit as st

from views.presentation import fecha


def preparar_pedidos(response):
    if not isinstance(response, dict):
        raise ValueError("Respuesta incompatible.")

    if response.get("schema_version") != "1.0":
        raise ValueError("Versión de contrato incompatible.")

    if response.get("status") != "ok":
        raise ValueError("La consulta no fue exitosa.")

    rows = response.get("data")

    if not isinstance(rows, list):
        raise ValueError("Datos de pedidos incompatibles.")

    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Registro incompatible.")

        if not row.get("order_id"):
            raise ValueError("Pedido sin identificador.")

    return rows


def mostrar_pedidos_integrados(response):
    try:
        rows = preparar_pedidos(response)
    except ValueError as error:
        st.error(str(error))
        return

    st.caption(
        "Pedidos persistentes asociados al lote consultado."
    )

    if response.get("possibly_truncated"):
        st.warning("La consulta puede estar truncada.")

    if not rows:
        st.info("No hay pedidos asociados al lote.")
        return

    estados = {
        "pending": "Pendiente",
        "preparing": "En preparación",
        "ready": "Listo",
        "dispatched": "Despachado",
        "cancelled": "Cancelado"
    }

    def valor(row, key):
        v = row.get(key)
        return v if v is not None else "Sin datos"

    for row in rows:
        with st.container(border=True):

            st.subheader(row["order_id"])

            estado = row.get("order_status")

            st.write(
                "Estado:",
                estados.get(estado, estado or "Sin datos")
            )

            st.caption(
                "Asignación: " +
                str(valor(row, "allocation_id"))
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Comprometidas",
                valor(row, "committed_quantity")
            )

            c2.metric(
                "Utilizables",
                valor(row, "usable_quantity")
            )

            c3.metric(
                "Déficit",
                valor(row, "shortfall_quantity")
            )

            deficit = row.get("shortfall_quantity")

            if isinstance(deficit, (int, float)):
                if deficit > 0:
                    st.warning(
                        "Asignación con déficit de unidades."
                    )
                elif deficit == 0:
                    st.success(
                        "Asignación sin déficit registrado."
                    )
            else:
                st.info("Déficit no disponible.")

            st.write(
                "Fecha comprometida original:",
                fecha(row.get("original_committed_at"))
            )

            st.write(
                "Fecha programada:",
                fecha(row.get("scheduled_at"))
            )

            st.caption(
                "Versión del pedido: " +
                str(valor(row, "version"))
            )

    with st.expander("Evidencia y trazabilidad"):
        st.json(response.get("evidence", []))
