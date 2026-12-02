"""Formulario independiente T18.

Construye parámetros para análisis estadístico determinista.
No realiza llamadas HTTP ni modifica la base de datos.
"""

from datetime import date, datetime, time
from zoneinfo import ZoneInfo
import re

import streamlit as st


SCOPES = {
    "lot": "Lote",
    "reference": "Referencia",
    "supplier": "Proveedor",
    "fabrication": "Fabricación",
    "shipment": "Envío"
}

STAGES = {
    "incoming": "Recepción",
    "in_process": "En proceso",
    "pre_dispatch": "Antes del despacho",
    "post_dispatch": "Después del despacho"
}

COLOMBIA = ZoneInfo("America/Bogota")


def fecha_iso(value):
    if not isinstance(value, date):
        raise ValueError("Fecha incompatible.")

    return datetime.combine(
        value,
        time.min,
        tzinfo=COLOMBIA
    ).isoformat()


def construir_filtros(
    target_type,
    target_id,
    stage,
    period,
    start=None,
    end=None
):
    if target_type not in SCOPES:
        raise ValueError("Alcance no permitido.")

    if not isinstance(target_id, str):
        raise ValueError("Identificador incompatible.")

    target_id = target_id.strip()

    if not re.fullmatch(
        r"[A-Za-z0-9_-]{1,80}",
        target_id
    ):
        raise ValueError(
            "Introduce un identificador válido."
        )

    if stage not in STAGES:
        raise ValueError("Etapa no permitida.")

    if period not in ("all", "range"):
        raise ValueError("Período incompatible.")

    start_at = None
    end_at = None

    if period == "range":
        if not isinstance(start, date):
            raise ValueError("Introduce la fecha inicial.")

        if not isinstance(end, date):
            raise ValueError("Introduce la fecha final.")

        if start >= end:
            raise ValueError(
                "La fecha final debe ser posterior "
                "a la fecha inicial."
            )

        start_at = fecha_iso(start)
        end_at = fecha_iso(end)

    return {
        "target_type": target_type,
        "target_id": target_id,
        "stage": stage,
        "start_at": start_at,
        "end_at": end_at
    }


def mostrar_formulario_analisis():
    st.subheader("Generar análisis estadístico")

    st.caption(
        "Consulta determinista de calidad. "
        "No requiere interpretación mediante IA."
    )

    with st.form("quality_analysis_form"):

        target_type = st.selectbox(
            "Alcance del análisis",
            options=list(SCOPES),
            format_func=lambda x: SCOPES[x]
        )

        target_id = st.text_input(
            "Identificador",
            placeholder="Ejemplo: L-025"
        )

        stage = st.selectbox(
            "Etapa de inspección",
            options=list(STAGES),
            index=2,
            format_func=lambda x: STAGES[x]
        )

        period = st.radio(
            "Período estadístico",
            options=["all", "range"],
            format_func=lambda x: (
                "Todo el historial"
                if x == "all"
                else "Intervalo de fechas"
            )
        )

        c1, c2 = st.columns(2)

        today = datetime.now(COLOMBIA).date()

        start = c1.date_input(
            "Fecha inicial incluida",
            value=today.replace(day=1)
        )

        end = c2.date_input(
            "Fecha final excluida",
            value=today
        )

        st.caption(
            "Zona horaria: America/Bogota. "
            "Las fechas se aplican únicamente cuando "
            "se selecciona un intervalo."
        )

        submit = st.form_submit_button(
            "Validar parámetros",
            type="primary"
        )

    if not submit:
        return None

    try:
        filtros = construir_filtros(
            target_type,
            target_id,
            stage,
            period,
            start,
            end
        )

    except ValueError as e:
        st.error(str(e))
        return None

    st.success("Parámetros validados correctamente.")

    st.info(
        "La generación independiente está pendiente "
        "de conexión con el Gateway. "
        "No se ha ejecutado ningún análisis."
    )

    with st.expander(
        "Parámetros de la consulta",
        expanded=True
    ):
        st.json(filtros)

    return filtros
