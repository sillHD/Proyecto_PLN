
"""
Bodega IA - Indicadores operativos.

Utiliza resultados sintéticos y conserva
un snapshot para las exportaciones.

No realiza consultas directas a la DB.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from fixtures import balances

from views.inventory import (
    inventory_rows,
    filter_rows
)

from views.presentation import (
    display_rows,
    horizontal_chart,
    fecha
)


# ==========================================
# GENERACIÓN DEL SNAPSHOT
# ==========================================

def snapshot(
    held,
    lot="",
    quality="Todas",
    reference="",
    location="Todas"
):

    b = balances(held)

    rows = filter_rows(
        inventory_rows(held),
        lot,
        reference,
        quality,
        location
    )

    whole = (
        quality == "Todas"
        and len(rows) == 2
    )

    n = (
        b["physical_quantity"]
        if whole
        else None
    )

    def metric(
        name,
        value,
        unit,
        formula,
        denominator=None
    ):

        return {
            "indicador": name,
            "valor": value,
            "unidad": unit,
            "formula": formula,
            "denominador": denominator
        }

    # ======================================
    # INDICADORES
    # ======================================

    metrics = [

        metric(
            "Existencias filtradas",
            sum(r["quantity"] for r in rows)
            if rows else None,
            "piezas",
            "Suma de saldos filtrados"
        ),

        metric(
            "Conformidad",
            b["conforming_quantity"] / n
            if n else None,
            "tasa",
            "Conformes / físicas",
            n
        ),

        metric(
            "Retención",
            b["held_quantity"] / n
            if n else None,
            "tasa",
            "Retenidas / físicas",
            n
        ),

        metric(
            "Disponibilidad libre",
            b["free_quantity"] / n
            if n else None,
            "tasa",
            "Libres / físicas",
            n
        ),

        metric(
            "Asignación utilizable",
            b["assigned_quantity"] / 30
            if whole else None,
            "tasa",
            "Utilizables / asignación original",
            30 if whole else None
        ),

        metric(
            "Inventario sin ubicación",
            None,
            "tasa",
            "Sin ubicación / físicas con cobertura conocida"
        ),

        metric(
            "Tiempo de preparación",
            None,
            "horas",
            "Promedio de duración de preparación"
        ),

        metric(
            "Despachos a tiempo",
            None,
            "tasa",
            "Despachos a tiempo / despachos evaluables"
        ),

        metric(
            "Pedidos reprogramados",
            None,
            "tasa",
            "Pedidos reprogramados / pedidos evaluables"
        )
    ]

    # ======================================
    # RESULTADO CONGELADO
    # ======================================

    return {

        "scope": (
            "Lote sintético L-025; "
            "no es inventario completo"
        ),

        "generated_at": datetime.now(
            ZoneInfo("America/Bogota")
        ).isoformat(timespec="seconds"),

        "cutoff": None,

        "period": (
            "Estado simulado actual; "
            "sin periodo histórico"
        ),

        "filters": {
            "lote": lot or "Todos",
            "calidad": quality,
            "referencia": reference or "Todas",
            "ubicacion": location
        },

        "rows": rows,

        "metrics": metrics,

        "warnings": [

            "Referencia y ubicación desconocidas; "
            "no equivalen a ausencia de ubicación.",

            "Sin registros históricos ni fecha "
            "de corte del dominio.",

            "Las tasas de lote completo solo "
            "se muestran cuando se incluyen "
            "ambos estados."
        ]
    }


# ==========================================
# FORMATO DE VALORES
# ==========================================

def display_value(m):

    if m["valor"] is None:

        return "Sin datos"

    if m["unidad"] == "tasa":

        return f"{m['valor']:.1%}"

    return (
        f"{m['valor']} "
        f"{m['unidad']}"
    )


# ==========================================
# FORMATO DE DENOMINADORES
# ==========================================

def display_denominator(value):

    if value is None:

        return "Sin datos"

    return str(value)


# ==========================================
# INTERFAZ DEL DASHBOARD
# ==========================================

def mostrar_dashboard(conv):

    import streamlit as st

    st.caption(
        "Indicadores operativos · Datos sintéticos "
        "de la conversación activa"
    )

    # ======================================
    # FILTROS
    # ======================================

    c1, c2 = st.columns(2)

    lot = c1.text_input(
        "Lote",
        key="dash_lot"
    )

    quality = c2.selectbox(
        "Calidad",
        [
            "Todas",
            "conforming",
            "held"
        ],
        format_func=lambda x: {
            "conforming": "Conforme",
            "held": "Retenida"
        }.get(x, x),
        key="dash_quality"
    )

    reference = c1.text_input(
        "Referencia",
        key="dash_ref"
    )

    location = c2.selectbox(
        "Ubicación",
        [
            "Todas",
            "Sin datos"
        ],
        key="dash_location"
    )

    # ======================================
    # CONSERVACIÓN DEL SNAPSHOT
    # ======================================

    signature = (
        conv["held"],
        lot,
        quality,
        reference,
        location
    )

    if (
        conv.get("report_signature") != signature
        or conv.get("report_snapshot") is None
    ):

        conv["report_snapshot"] = snapshot(
            *signature
        )

        conv["report_signature"] = signature

    s = conv["report_snapshot"]

    # ======================================
    # INFORMACIÓN DEL RESULTADO
    # ======================================

    st.caption(
        s["scope"]
        + " · "
        + s["period"]
    )

    st.caption(
        "Generado: "
        + fecha(s["generated_at"])
        + " · Corte del dominio: sin datos"
    )

    # ======================================
    # TARJETAS PRINCIPALES
    # ======================================

    for columna, metrica in zip(
        st.columns(4),
        s["metrics"][:4]
    ):

        columna.metric(
            metrica["indicador"],
            display_value(metrica)
        )

    # ======================================
    # DISTRIBUCIÓN DE INVENTARIO
    # ======================================

    if s["rows"]:

        st.subheader(
            "Distribución por calidad"
        )

        chart_rows = [

            {
                "Calidad": {
                    "conforming": "Conforme",
                    "held": "Retenida"
                }.get(
                    registro["quality_status"],
                    registro["quality_status"]
                ),

                "Piezas": registro["quantity"]
            }

            for registro in s["rows"]
        ]

        horizontal_chart(
            chart_rows,
            "Calidad",
            "Piezas"
        )

        st.dataframe(
            display_rows(s["rows"]),
            hide_index=True,
            width="stretch"
        )

    else:

        st.info(
            "No hay coincidencias para "
            "los filtros seleccionados."
        )

    # ======================================
    # TABLA DETALLADA DE INDICADORES
    # ======================================

    st.subheader(
        "Detalle de indicadores"
    )

    tabla_indicadores = [

        {
            "Indicador": metrica["indicador"],

            "Valor": display_value(metrica),

            "Fórmula": metrica["formula"],

            "Denominador": display_denominator(
                metrica["denominador"]
            )
        }

        for metrica in s["metrics"]
    ]

    st.table(tabla_indicadores)

    # ======================================
    # ADVERTENCIAS
    # ======================================

    st.subheader(
        "Limitaciones de los datos"
    )

    for advertencia in s["warnings"]:

        st.caption(advertencia)

    # ======================================
    # EXPORTACIONES
    # ======================================

    from views.reports import downloads

    downloads(s)
