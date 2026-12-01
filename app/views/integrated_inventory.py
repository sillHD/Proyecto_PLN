"""Presentación del inventario persistente según respuesta del backend."""

import streamlit as st

from views.presentation import fecha


def preparar_inventario(response):
    if not isinstance(response, dict):
        raise ValueError("Respuesta incompatible.")

    if response.get("schema_version") != "1.0":
        raise ValueError("Versión de contrato incompatible.")

    if response.get("status") != "ok":
        raise ValueError("La consulta no fue exitosa.")

    data = response.get("data")

    if not isinstance(data, dict):
        raise ValueError("Datos de inventario ausentes.")

    if not data.get("lot_id"):
        raise ValueError("Identificador de lote ausente.")

    return data


def mostrar_inventario_integrado(response):
    try:
        data = preparar_inventario(response)
    except ValueError as error:
        st.error(str(error))
        return

    st.caption("Inventario persistente · Consulta por lote")

    st.subheader(data["lot_id"])

    st.write(
        "Referencia:",
        data.get("reference_id") or "Sin datos"
    )

    st.write(
        data.get("reference_name") or "Sin descripción"
    )

    campos = [
        ("Existencias físicas", "physical_quantity"),
        ("Conformes", "conforming_quantity"),
        ("Retenidas", "held_quantity"),
        ("Disponibles", "available_quantity"),
        ("Asignadas utilizables", "assigned_usable_quantity"),
        ("Sin ubicación", "unlocated_quantity"),
    ]

    for inicio in range(0, len(campos), 3):
        columnas = st.columns(3)

        for col, (label, key) in zip(
            columnas, campos[inicio:inicio + 3]
        ):
            valor = data.get(key)

            col.metric(
                label,
                valor if valor is not None else "Sin datos"
            )

    st.caption(
        "Unidad: " + str({"piece": "piezas"}.get(
            data.get("unit"),
            data.get("unit") or "Sin datos"
        ))
    )

    st.subheader("Disponibilidad del lote")

    filas = []

    for label, key in [
        ("Asignadas utilizables", "assigned_usable_quantity"),
        ("Libres", "available_quantity"),
        ("Retenidas", "held_quantity"),
    ]:
        if data.get(key) is not None:
            filas.append({
                "Estado": label,
                "Cantidad": data[key]
            })

    if filas:
        st.bar_chart(
            filas,
            x="Estado",
            y="Cantidad"
        )
    else:
        st.info("No hay cantidades disponibles para graficar.")

    st.caption(
        "Las categorías mostradas no necesariamente "
        "representan todas las existencias físicas."
    )

    st.subheader("Pedidos asociados")

    pedidos = data.get("order_impacts")

    if pedidos:
        st.dataframe(
            pedidos,
            hide_index=True
        )
    elif pedidos == []:
        st.info("No hay pedidos asociados.")
    else:
        st.info("Información de pedidos no disponible.")

    with st.expander("Evidencia y trazabilidad"):
        st.write("Versión:", data.get("version"))
        st.write(
            "Actualización:",
            fecha(data.get("updated_at"))
        )

        st.json(response.get("evidence", []))

        if response.get("evidence_truncated"):
            st.warning("La evidencia está truncada.")
