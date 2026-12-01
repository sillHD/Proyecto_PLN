"""Indicadores operativos de un lote persistente."""

import streamlit as st

from views.integrated_inventory import preparar_inventario
from views.presentation import fecha


def tasa(numerador, denominador):
    if numerador is None or denominador is None:
        return None

    if denominador <= 0:
        return None

    return numerador / denominador


def preparar_indicadores(response):
    data = preparar_inventario(response)

    fisicas = data.get("physical_quantity")

    return {
        "lot_id": data["lot_id"],
        "physical_quantity": fisicas,
        "conforming_quantity": data.get("conforming_quantity"),
        "held_quantity": data.get("held_quantity"),
        "available_quantity": data.get("available_quantity"),
        "assigned_quantity": data.get("assigned_usable_quantity"),
        "unlocated_quantity": data.get("unlocated_quantity"),
        "retention_rate": tasa(
            data.get("held_quantity"), fisicas
        ),
        "availability_rate": tasa(
            data.get("available_quantity"), fisicas
        ),
        "unlocated_rate": tasa(
            data.get("unlocated_quantity"), fisicas
        ),
        "updated_at": data.get("updated_at"),
        "version": data.get("version"),
        "unit": data.get("unit")
    }


def porcentaje(value):
    if value is None:
        return "Sin datos"

    return f"{value:.2%}"


def mostrar_indicadores_integrados(response):
    try:
        d = preparar_indicadores(response)
    except (ValueError, TypeError) as error:
        st.error("Datos de indicadores incompatibles.")
        return

    st.caption(
        "Indicadores operativos del lote consultado. "
        "No representan toda la bodega."
    )

    st.subheader("Lote " + d["lot_id"])

    def cantidad(key):
        value = d.get(key)
        return value if value is not None else "Sin datos"

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Existencias físicas",
        cantidad("physical_quantity")
    )

    c2.metric(
        "Conformes",
        cantidad("conforming_quantity")
    )

    c3.metric(
        "Retenidas",
        cantidad("held_quantity")
    )

    c4.metric(
        "Disponibles",
        cantidad("available_quantity")
    )

    st.subheader("Indicadores porcentuales")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Retención",
        porcentaje(d["retention_rate"])
    )

    c2.metric(
        "Disponibilidad",
        porcentaje(d["availability_rate"])
    )

    c3.metric(
        "Sin ubicación",
        porcentaje(d["unlocated_rate"])
    )

    st.caption(
        "Denominador: existencias físicas del lote. "
        "No corresponde a piezas inspeccionadas."
    )

    rows = []

    for label, key in [
        ("Retención", "retention_rate"),
        ("Disponibilidad", "availability_rate"),
        ("Sin ubicación", "unlocated_rate")
    ]:
        if d[key] is not None:
            rows.append({
                "Indicador": label,
                "Porcentaje": d[key] * 100
            })

    if rows:
        st.bar_chart(
            rows,
            x="Indicador",
            y="Porcentaje"
        )

    st.subheader("Definición de indicadores")

    st.table([
        {
            "Indicador": "Retención",
            "Fórmula": "Retenidas / Físicas",
            "Resultado": porcentaje(d["retention_rate"])
        },
        {
            "Indicador": "Disponibilidad",
            "Fórmula": "Disponibles / Físicas",
            "Resultado": porcentaje(d["availability_rate"])
        },
        {
            "Indicador": "Sin ubicación",
            "Fórmula": "Sin ubicación / Físicas",
            "Resultado": porcentaje(d["unlocated_rate"])
        }
    ])

    st.warning(
        "Estos indicadores no equivalen a la tasa "
        "estadística de no conformidad de T17."
    )

    with st.expander("Fuente y trazabilidad"):
        st.write("Actualización:", fecha(d["updated_at"]))
        st.write("Versión:", d["version"])
        st.json(response.get("evidence", []))

        if response.get("evidence_truncated"):
            st.warning("Evidencia truncada.")

    st.info(
        "Los indicadores generales de preparación, "
        "puntualidad y reprogramación requieren "
        "consultas adicionales del backend."
    )
