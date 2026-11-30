
"""
Bodega IA - Funciones de presentación.

Traducción, formato de porcentajes,
fechas y gráficos.

No modifica los datos originales.
"""

from datetime import datetime
from zoneinfo import ZoneInfo


# ==========================================
# ETIQUETAS EN ESPAÑOL
# ==========================================

LABELS = {
    "lot_id": "Lote",
    "reference_id": "Referencia",
    "location": "Ubicación",
    "quality_status": "Calidad",
    "quantity": "Cantidad",
    "unit": "Unidad",
    "group": "Grupo",
    "inspected": "Inspeccionadas",
    "nonconforming": "No conformes",
    "rate": "Tasa",
    "defect": "Defecto",
    "count": "Cantidad",
    "date": "Fecha",
    "supplier": "Proveedor",
    "start": "Inicio incluido",
    "end_exclusive": "Fin excluido",
    "stage": "Etapa",
    "comparison": "Comparación",
    "timezone": "Zona horaria",
    "lote": "Lote",
    "calidad": "Calidad",
    "referencia": "Referencia",
    "ubicacion": "Ubicación"
}


ENUMS = {
    "conforming": "Conforme",
    "held": "Retenida",
    "lote": "Lote",
    "referencia": "Referencia",
    "envio": "Envío",
    "bodega": "Bodega",
    "produccion": "Producción",
    "recepcion_envio": "Recepción del envío",
    "recepcion_materia_prima": "Recepción de materia prima",
    "ninguna": "Ninguna",
    "proveedor": "Proveedor",
    "origen": "Origen de fabricación",
    "materia_prima": "Materia prima",
    "proceso": "Proceso",
    "turno": "Turno",
    "etapa": "Etapa"
}


# ==========================================
# TRADUCCIÓN DE ETIQUETAS
# ==========================================

def label(value):

    if value is None:
        return "Sin datos"

    return ENUMS.get(value, value)


# ==========================================
# FORMATO DE PORCENTAJES
# ==========================================

def percentage(value):

    if value is None:
        return "Sin datos"

    return (
        f"{value:.1%}"
        .replace(".", ",")
        .replace("%", " %")
    )


# ==========================================
# FORMATO DE FECHAS
# ==========================================

def fecha(value):

    if not value:

        return "Sin datos"

    try:

        dt = datetime.fromisoformat(value)

        if dt.tzinfo is None:

            return value

        colombia = ZoneInfo(
            "America/Bogota"
        )

        return dt.astimezone(
            colombia
        ).strftime(
            "%d/%m/%Y %H:%M:%S (Colombia)"
        )

    except (TypeError, ValueError):

        return str(value)


# ==========================================
# PRESENTACIÓN DE TABLAS
# ==========================================

def display_rows(rows):

    result = []

    for row in rows:

        formatted = {}

        for key, value in row.items():

            name = LABELS.get(key, key)

            if key == "rate":

                formatted[name] = percentage(value)

            elif value is None:

                formatted[name] = "Sin datos"

            elif isinstance(value, str):

                formatted[name] = label(value)

            else:

                formatted[name] = value

        result.append(formatted)

    return result


# ==========================================
# GRÁFICOS HORIZONTALES
# ==========================================

def horizontal_chart(
    rows,
    category,
    value,
    *,
    title=None
):

    import altair as alt
    import pandas as pd
    import streamlit as st

    if not rows:

        return

    df = pd.DataFrame(rows)

    chart = (
        alt.Chart(df)
        .mark_bar(
            color="#75B9E7",
            cornerRadiusEnd=4,
            size=24
        )
        .encode(
            y=alt.Y(
                category,
                type="nominal",
                sort=None,
                axis=alt.Axis(
                    title=None,
                    labelLimit=260,
                    labelPadding=10
                ),
                scale=alt.Scale(
                    paddingInner=0.35,
                    paddingOuter=0.25
                )
            ),

            x=alt.X(
                value,
                type="quantitative",
                title=title or value,
                scale=alt.Scale(
                    zero=True
                ),
                axis=alt.Axis(
                    tickCount=6,
                    labelAngle=0,
                    grid=True
                )
            ),

            tooltip=[
                category,
                value
            ]
        )
        .properties(
            height=max(
                140,
                len(rows) * 48
            )
        )
    )

    st.altair_chart(
        chart,
        width="stretch"
    )
