"""Presentación de ubicaciones logísticas persistentes."""

import streamlit as st


def preparar_logistica(response):
    if not isinstance(response, dict):
        raise ValueError("Respuesta incompatible.")

    if response.get("schema_version") != "1.0":
        raise ValueError("Versión de contrato incompatible.")

    if response.get("status") != "ok":
        raise ValueError("La consulta no fue exitosa.")

    rows = response.get("data")

    if not isinstance(rows, list):
        raise ValueError("Datos logísticos incompatibles.")

    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Registro incompatible.")

        if not row.get("location_id"):
            raise ValueError("Ubicación sin identificador.")

        active = row.get("active")

        if active is not None and active not in (0, 1):
            raise ValueError("Estado de ubicación incompatible.")

    return rows


def estado_ubicacion(value):
    if value is None:
        return "Sin datos"

    if value == 1:
        return "Activa"

    return "Inactiva"


def mostrar_logistica_integrada(response):
    try:
        rows = preparar_logistica(response)
    except ValueError as error:
        st.error(str(error))
        return

    st.caption(
        "Ubicaciones de cuarentena registradas en el backend."
    )

    if response.get("possibly_truncated"):
        st.warning("La consulta puede estar truncada.")

    c1, c2, c3 = st.columns(3)

    c1.metric("Ubicaciones consultadas", len(rows))

    c2.metric(
        "Activas",
        sum(r.get("active") == 1 for r in rows)
    )

    c3.metric(
        "Inactivas",
        sum(r.get("active") == 0 for r in rows)
    )

    st.subheader("Ubicaciones de cuarentena")

    filtro = st.text_input(
        "Buscar ubicación",
        key="integrated_location_filter"
    ).strip().casefold()

    tipos = {
        "quarantine": "Cuarentena",
        "storage": "Almacenamiento",
        "unassigned": "Sin asignar"
    }

    filtradas = [
        r for r in rows
        if filtro in str(r.get("location_id", "")).casefold()
        or filtro in str(r.get("name", "")).casefold()
    ]

    if not filtradas:
        st.info("No hay ubicaciones para esta consulta.")

    for row in filtradas:
        with st.container(border=True):

            st.subheader(row["location_id"])

            st.write(row.get("name") or "Sin descripción")

            tipo = row.get("location_type")

            st.write(
                "Tipo:",
                tipos.get(tipo, tipo or "Sin datos")
            )

            estado = estado_ubicacion(row.get("active"))

            if estado == "Activa":
                st.success("Ubicación activa.")
            elif estado == "Inactiva":
                st.warning("Ubicación inactiva.")
            else:
                st.info("Estado no disponible.")

    st.subheader("Operaciones logísticas")

    st.info(
        "Esta vista es de solo lectura. "
        "Los movimientos y las reprogramaciones "
        "requieren una propuesta y confirmación autorizada."
    )

    with st.expander("Evidencia y trazabilidad"):
        st.json(response.get("evidence", []))

    st.caption(
        "La consulta no representa el catálogo completo "
        "de ubicaciones de la bodega."
    )
