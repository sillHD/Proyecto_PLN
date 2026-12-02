"""Coordinación de las vistas integradas de Daniela."""

import streamlit as st
import hashlib

from client import consultar_vista
from views.analysis_recovery import mostrar_recuperacion_analisis
from views.analysis_form import mostrar_formulario_analisis
from views.integrated_inventory import mostrar_inventario_integrado
from views.integrated_orders import mostrar_pedidos_integrados
from views.integrated_logistics import mostrar_logistica_integrada
from views.integrated_dashboard import mostrar_indicadores_integrados

from views.integrated_analysis import mostrar_analisis_integrado


def analisis_disponibles(conv):
    resultados = {}

    for mensaje in conv.get("messages", []):
        if mensaje.get("role") != "assistant":
            continue

        respuesta = mensaje.get("content")

        if not isinstance(respuesta, dict):
            continue

        if respuesta.get("status") != "ok":
            continue

        analisis = respuesta.get("analysis")

        if not isinstance(analisis, dict):
            continue

        aid = analisis.get("analysis_id")

        if not aid or not analisis.get("snapshot_id"):
            continue

        resultados[aid] = {
            "analysis": analisis,
            "answer": respuesta.get("answer", ""),
            "request_id": respuesta.get("request_id", "")
        }

    return list(resultados.values())


def mostrar_workspace_integrado(pagina, conv):
    if not st.session_state.get("actor_token", "").strip():
        st.warning(
            "Introduce tu credencial de usuario "
            "en la barra lateral."
        )
        return

    if pagina in ("Análisis de calidad", "Reportes"):
        opciones = [
            "Conversación actual",
            "Recuperar por ID"
        ]

        if pagina == "Análisis de calidad":
            opciones.append("Generar análisis")

        modo = st.radio(
            "Origen del análisis",
            opciones,
            horizontal=True,
            key="analysis_mode_" + pagina
        )

        if modo == "Generar análisis":
            mostrar_formulario_analisis()
            return

        if modo == "Recuperar por ID":
            mostrar_recuperacion_analisis(pagina)
            return

        resultados = analisis_disponibles(conv)

        st.caption(
            "Resultados recibidos en la conversación actual. "
            "No se ejecutan consultas nuevas automáticamente."
        )

        if not resultados:
            st.info(
                "Esta conversación todavía no contiene "
                "un análisis estadístico recibido del servicio."
            )
            return

        seleccionado = st.selectbox(
            "Seleccionar análisis",
            range(len(resultados)),
            format_func=lambda i:
                resultados[i]["analysis"]["analysis_id"],
            key="workspace_" + pagina
        )

        resultado = resultados[seleccionado]

        st.markdown(resultado["answer"])

        mostrar_analisis_integrado(
            resultado["analysis"],
            resultado["answer"],
            "workspace-" + pagina + "-" +
            resultado["request_id"]
        )

        return

    consultas = {"Inventario": "inventory", "Pedidos": "orders",
                 "Logística": "locations", "Indicadores": "inventory"}
    if pagina not in consultas:
        st.info("Vista no disponible.")
        return

    st.caption("Consulta de solo lectura por n8n, sin consumo de IA. "
               "Los indicadores son por lote; logística muestra cuarentenas activas.")
    lot_id = None
    if pagina != "Logística":
        lot_id = st.text_input("Identificador del lote", key="query_lot_" + pagina).strip()

    # Results are isolated by credential and current conversation. Never cache globally.
    identity = hashlib.sha256(st.session_state["actor_token"].encode()).hexdigest()
    cache_key = "query_result_" + pagina
    scope = (identity, st.session_state.get("session_id"), lot_id)
    if st.button("Consultar datos", key="query_submit_" + pagina):
        st.session_state.pop(cache_key, None)
        if lot_id == "":
            st.warning("Indica el identificador del lote.")
        else:
            with st.spinner("Consultando registros…"):
                result = consultar_vista(consultas[pagina], lot_id)
            st.session_state[cache_key] = (scope, result)

    saved = st.session_state.get(cache_key)
    if not saved or saved[0] != scope:
        st.info("Pulsa Consultar datos para obtener registros actuales.")
        return
    response = saved[1]
    if response.get("status") != "ok":
        st.error(response.get("answer", "No se pudo completar la consulta."))
    else:
        render = {"Inventario": mostrar_inventario_integrado,
                  "Pedidos": mostrar_pedidos_integrados,
                  "Logística": mostrar_logistica_integrada,
                  "Indicadores": mostrar_indicadores_integrados}
        render[pagina](response["query_result"])
        st.caption("Resultado de la última consulta. Pulsa Consultar datos para actualizarlo.")
    with st.expander("Respuesta JSON del servicio"):
        st.json(response)
