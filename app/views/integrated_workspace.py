"""Coordinación de las vistas integradas de Daniela."""

import streamlit as st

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

    st.warning(
        "La conexión autenticada de esta vista "
        "está pendiente de coordinación con n8n."
    )

    st.caption(
        "No se muestran datos simulados como "
        "inventario persistente."
    )
