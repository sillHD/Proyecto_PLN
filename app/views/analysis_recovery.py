"""Recuperación autenticada de análisis persistentes."""

import hashlib
import streamlit as st

from client import recuperar_analisis
from views.integrated_analysis import mostrar_analisis_integrado


def mostrar_recuperacion_analisis(pagina):
    token = st.session_state.get("actor_token", "")

    if not token.strip():
        st.warning("Introduce tu credencial de usuario.")
        return

    identity = hashlib.sha256(token.encode()).hexdigest()

    st.subheader("Recuperar análisis guardado")

    st.caption(
        "Recupera un resultado persistente sin recalcular "
        "las estadísticas ni consumir créditos de IA."
    )

    aid = st.text_input(
        "Identificador del análisis",
        key="recovery_id_" + pagina,
        placeholder="analysis-..."
    ).strip()

    cache_key = "recovery_result_" + pagina

    scope = (
        identity,
        st.session_state.get("session_id"),
        aid
    )

    if st.button(
        "Recuperar análisis",
        key="recovery_submit_" + pagina
    ):
        st.session_state.pop(cache_key, None)

        if not aid:
            st.warning("Introduce el identificador.")
            return

        with st.spinner("Recuperando snapshot..."):
            result = recuperar_analisis(aid)

        st.session_state[cache_key] = (scope, result)

    saved = st.session_state.get(cache_key)

    if not saved or saved[0] != scope:
        return

    result = saved[1]

    if result.get("status") != "ok":
        st.error(
            result.get("answer", "No se recuperó el análisis.")
        )

        error = result.get("error") or {}

        if error.get("code"):
            st.caption("Código: " + error["code"])

        return

    raw = result["analysis"]

    st.success("Análisis persistente recuperado.")

    st.markdown(result["answer"])

    mostrar_analisis_integrado(
        raw,
        result["answer"],
        "recovery-" + pagina + "-" + result["request_id"]
    )

    with st.expander("Identificación del snapshot"):
        st.write("Análisis:", raw["analysis_id"])
        st.code(raw["snapshot_id"])

    with st.expander("Respuesta JSON del servicio"):
        st.json(result)
