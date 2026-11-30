
from datetime import date

from quality_fixtures import (
    CASES,
    PERIOD,
    fetch_fixture
)

from reports.quality_report import (
    csv_quality,
    excel_quality,
    pdf_quality
)

from views.presentation import label as traducir_etiqueta


# ==========================================
# FUNCIONES DE PRESENTACION
# ==========================================

def mostrar_valor(valor):

    if valor is None:
        return "Sin datos"

    return valor


def mostrar_tasa(valor):

    if valor is None:
        return "Sin datos"

    return f"{valor * 100:.1f} %".replace(".", ",")


def tabla_grupos(grupos):

    return [
        {
            "Grupo": registro["group"],
            "Inspeccionadas": mostrar_valor(
                registro["inspected"]
            ),
            "No conformes": mostrar_valor(
                registro["nonconforming"]
            ),
            "Tasa": mostrar_tasa(
                registro["rate"]
            )
        }
        for registro in grupos
    ]


def tabla_defectos(defectos):

    return [
        {
            "Defecto": registro["defect"],
            "Cantidad": mostrar_valor(
                registro["count"]
            ),
            "Unidad": registro["unit"]
        }
        for registro in defectos
    ]


def tabla_temporal(serie):

    return [
        {
            "Fecha": registro["date"],
            "Inspeccionadas": mostrar_valor(
                registro["inspected"]
            ),
            "No conformes": mostrar_valor(
                registro["nonconforming"]
            ),
            "Tasa": mostrar_tasa(
                registro["rate"]
            )
        }
        for registro in serie
    ]


def tabla_trazabilidad(registros):

    return [
        {
            "Lote": mostrar_valor(
                registro.get("lot_id")
            ),
            "Proveedor": mostrar_valor(
                registro.get("supplier")
            )
        }
        for registro in registros
    ]


# ==========================================
# MODULO PRINCIPAL DE ANALISIS
# ==========================================

def mostrar_analisis(conv):

    import streamlit as st
    import pandas as pd
    import altair as alt

    st.caption(
        "T18 · Resultados sintéticos "
        "precomputados · Solo lectura"
    )

    # ======================================
    # SELECCION DEL ESCENARIO
    # ======================================

    scenario = st.selectbox(
        "Escenario de prueba",
        list(CASES),
        key="qa_case"
    )

    caso = CASES[scenario]

    ambitos = [
        "lote",
        "referencia",
        "envio"
    ]

    etapas = [
        "bodega",
        "produccion",
        "recepcion_envio",
        "recepcion_materia_prima"
    ]

    comparaciones = [
        "ninguna",
        "proveedor",
        "origen",
        "materia_prima",
        "proceso",
        "turno",
        "etapa"
    ]

    # ======================================
    # FORMULARIO DE FILTROS
    # ======================================

    with st.form("qa_" + scenario):

        col1, col2 = st.columns(2)

        with col1:

            scope = st.selectbox(
                "Ámbito",
                ambitos,
                index=ambitos.index(
                    caso["scope"]
                ),
                format_func=traducir_etiqueta
            )

            target = st.text_input(
                "Identificador",
                caso["target_id"]
            )

            start = st.date_input(
                "Inicio incluido",
                date.fromisoformat(PERIOD[0])
            )

        with col2:

            stage = st.selectbox(
                "Etapa",
                etapas,
                index=etapas.index(
                    caso["stage"]
                ),
                format_func=traducir_etiqueta
            )

            comparison = st.selectbox(
                "Comparación",
                comparaciones,
                index=comparaciones.index(
                    caso["comparison"]
                ),
                format_func=traducir_etiqueta
            )

            end = st.date_input(
                "Fin excluido",
                date.fromisoformat(PERIOD[1])
            )

        st.caption(
            "Producto significa referencia, "
            "no unidad individual. Proveedor, "
            "lote de materia prima y origen "
            "de fabricación son conceptos distintos."
        )

        submit = st.form_submit_button(
            "Analizar",
            type="primary"
        )

    # ======================================
    # CONSULTA DEL FIXTURE
    # ======================================

    if submit:

        if start >= end:

            conv["quality_result"] = None

            st.warning(
                "El periodo no es válido. "
                "La fecha inicial debe ser "
                "anterior a la fecha final."
            )

            return

        with st.spinner(
            "Preparando resultado analítico..."
        ):

            resultado = fetch_fixture(
                scope,
                target.strip().upper(),
                start.isoformat(),
                end.isoformat(),
                stage,
                comparison
            )

        conv["quality_result"] = resultado

        if resultado is None:

            st.warning(
                "Sin resultado para estos filtros. "
                "No existe un fixture compatible."
            )

            return

    # ======================================
    # RECUPERAR RESULTADO CONGELADO
    # ======================================

    s = conv.get("quality_result")

    if not s:

        st.info(
            "Selecciona los parámetros "
            "y presiona Analizar."
        )

        return

    st.divider()

    st.caption(
        "Resultado congelado · "
        + s["source"]
    )

    st.write(
        "**Objetivo:**",
        s["target_id"]
    )

    # ======================================
    # INFORMACION DEL ANALISIS
    # ======================================

    with st.expander(
        "Alcance y filtros del resultado"
    ):

        filtros = s["filters"]

        st.write(
            "Ámbito:",
            traducir_etiqueta(s["scope"])
        )

        st.write(
            "Fecha inicial:",
            filtros["start"]
        )

        st.write(
            "Fecha final exclusiva:",
            filtros["end_exclusive"]
        )

        st.write(
            "Etapa:",
            traducir_etiqueta(filtros["stage"])
        )

        st.write(
            "Comparación:",
            traducir_etiqueta(
                filtros["comparison"]
            )
        )

        st.write(
            "Zona horaria:",
            filtros["timezone"]
        )

    with st.expander(
        "Identificadores y trazabilidad técnica"
    ):

        st.write(
            "Analysis ID:",
            s["analysis_id"]
        )

        st.write(
            "Snapshot ID:",
            s["snapshot_id"]
        )

        st.write(
            "Generado:",
            s["generated_at"]
        )

        st.write(
            "Corte del dominio:",
            mostrar_valor(s.get("cutoff"))
        )

    # ======================================
    # INDICADORES PRINCIPALES
    # ======================================

    metricas = s["metrics"][0]

    columnas = st.columns(3)

    columnas[0].metric(
        "Inspeccionadas",
        mostrar_valor(
            metricas["inspected"]
        )
    )

    columnas[1].metric(
        "No conformes",
        mostrar_valor(
            metricas["nonconforming"]
        )
    )

    columnas[2].metric(
        "Tasa observada",
        mostrar_tasa(
            metricas["rate"]
        )
    )

    st.caption(
        "Tasa = unidades no conformes / "
        "unidades inspeccionadas. "
        "No equivale necesariamente a la tasa "
        "de todo el lote."
    )

    # ======================================
    # COMPARACION POR GRUPOS
    # ======================================

    if s["filters"]["comparison"] == "ninguna":

        st.subheader(
            "Resultado por grupo"
        )

    else:

        st.subheader(
            "Comparación por grupo"
        )

    st.dataframe(
        tabla_grupos(s["groups"]),
        hide_index=True,
        width="stretch"
    )

    datos_grupos = pd.DataFrame([
        {
            "Grupo": registro["group"],
            "Tasa (%)": registro["rate"] * 100,
            "Inspeccionadas": registro["inspected"],
            "No conformes": registro["nonconforming"]
        }
        for registro in s["groups"]
        if registro["rate"] is not None
    ])

    if not datos_grupos.empty:

        grafico_grupos = (
            alt.Chart(datos_grupos)
            .mark_bar(
                color="#75B9E7",
                cornerRadiusEnd=4
            )
            .encode(
                x=alt.X(
                    "Tasa (%):Q",
                    title="Tasa de no conformidad (%)",
                    scale=alt.Scale(zero=True)
                ),
                y=alt.Y(
                    "Grupo:N",
                    title=None,
                    sort="-x"
                ),
                tooltip=[
                    "Grupo",
                    "Inspeccionadas",
                    "No conformes",
                    "Tasa (%)"
                ]
            )
            .properties(
                height=max(
                    110,
                    len(datos_grupos) * 55
                )
            )
        )

        st.altair_chart(
            grafico_grupos,
            width="stretch"
        )

    else:

        st.info(
            "No hay tasas válidas para graficar."
        )

    if any(
        registro["rate"] is None
        for registro in s["groups"]
    ):

        st.caption(
            "Los grupos sin denominador válido "
            "se muestran en la tabla, pero no "
            "se representan como tasas de cero."
        )

    # ======================================
    # DISTRIBUCION DE DEFECTOS
    # ======================================

    st.subheader(
        "Defectos registrados"
    )

    if s["defects"]:

        st.dataframe(
            tabla_defectos(s["defects"]),
            hide_index=True,
            width="stretch"
        )

        datos_defectos = pd.DataFrame([
            {
                "Defecto": registro["defect"],
                "Cantidad": registro["count"]
            }
            for registro in s["defects"]
        ])

        grafico_defectos = (
            alt.Chart(datos_defectos)
            .mark_bar(
                color="#75B9E7",
                cornerRadiusEnd=4
            )
            .encode(
                x=alt.X(
                    "Cantidad:Q",
                    title="Registros de defectos",
                    scale=alt.Scale(zero=True)
                ),
                y=alt.Y(
                    "Defecto:N",
                    title=None,
                    sort="-x"
                ),
                tooltip=[
                    "Defecto",
                    "Cantidad"
                ]
            )
            .properties(
                height=max(
                    110,
                    len(datos_defectos) * 45
                )
            )
        )

        st.altair_chart(
            grafico_defectos,
            width="stretch"
        )

        st.caption(
            "Los registros de defectos no "
            "equivalen necesariamente al número "
            "de unidades no conformes."
        )

    else:

        st.info(
            "No hay registros de defectos."
        )

    # ======================================
    # EVOLUCION TEMPORAL
    # ======================================

    st.subheader(
        "Evolución temporal"
    )

    observaciones = [
        registro
        for registro in s["series"]
        if registro["rate"] is not None
    ]

    if len(observaciones) >= 2:

        datos_temporales = pd.DataFrame([
            {
                "Fecha": registro["date"],
                "Tasa (%)": registro["rate"] * 100,
                "Inspeccionadas": registro["inspected"],
                "No conformes": registro["nonconforming"]
            }
            for registro in observaciones
        ])

        grafico_temporal = (
            alt.Chart(datos_temporales)
            .mark_line(
                color="#75B9E7",
                point=True,
                strokeWidth=3
            )
            .encode(
                x=alt.X(
                    "Fecha:T",
                    title="Fecha",
                    axis=alt.Axis(
                        format="%d/%m/%Y",
                        labelAngle=0
                    )
                ),
                y=alt.Y(
                    "Tasa (%):Q",
                    title="No conformidad (%)",
                    scale=alt.Scale(zero=True)
                ),
                tooltip=[
                    alt.Tooltip(
                        "Fecha:T",
                        format="%d/%m/%Y"
                    ),
                    "Tasa (%)",
                    "Inspeccionadas",
                    "No conformes"
                ]
            )
            .properties(height=220)
        )

        st.altair_chart(
            grafico_temporal,
            width="stretch"
        )

        st.dataframe(
            tabla_temporal(s["series"]),
            hide_index=True,
            width="stretch"
        )

    else:

        st.info(
            "Sin observaciones temporales "
            "suficientes."
        )

        if s["series"]:

            st.dataframe(
                tabla_temporal(s["series"]),
                hide_index=True,
                width="stretch"
            )

    # ======================================
    # TRAZABILIDAD
    # ======================================

    st.subheader(
        "Trazabilidad"
    )

    if s["trace"]:

        st.dataframe(
            tabla_trazabilidad(s["trace"]),
            hide_index=True,
            width="stretch"
        )

    else:

        st.info(
            "Sin registros de trazabilidad."
        )

    st.write(
        s["coverage"]
    )

    # ======================================
    # INTERPRETACION
    # ======================================

    st.subheader(
        "Interpretación del análisis"
    )

    st.caption(
        "Narrativa sintética de demostración. "
        "No generada por DeepSeek."
    )

    st.write(
        s["narrative"]
    )

    # ======================================
    # ADVERTENCIAS
    # ======================================

    if s["warnings"]:

        st.subheader(
            "Advertencias y limitaciones"
        )

        for advertencia in s["warnings"]:

            st.warning(
                advertencia
            )

    # ======================================
    # EXPORTACION
    # ======================================

    st.divider()

    st.subheader(
        "Exportar análisis"
    )

    st.caption(
        "Los archivos contienen el mismo "
        "resultado congelado que se visualiza "
        "en pantalla."
    )

    formatos = [
        (
            "PDF",
            pdf_quality,
            "pdf",
            "application/pdf"
        ),
        (
            "Excel",
            excel_quality,
            "xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
        (
            "CSV",
            csv_quality,
            "csv",
            "text/csv"
        )
    ]

    for columna, formato in zip(
        st.columns(3),
        formatos
    ):

        nombre_formato, generador, extension, mime = formato

        try:

            archivo = generador(s)

            columna.download_button(
                "Descargar " + nombre_formato,
                data=archivo,
                file_name=(
                    "analisis_calidad."
                    + extension
                ),
                mime=mime,
                key="quality_" + extension,
                width="stretch"
            )

        except Exception:

            columna.error(
                "No se pudo generar "
                + nombre_formato
            )
