
from uuid import uuid4
from datetime import datetime, timezone, timedelta

import streamlit as st


RETENTION_DAYS = 30
MAX_CONVERSATIONS = 100


def ahora():
    return datetime.now(timezone.utc)


def inicializar_estado():

    if "conversations" not in st.session_state:
        st.session_state.conversations = {}

    conversaciones = st.session_state.conversations

    for conversacion in conversaciones.values():

        conversacion.setdefault("pinned", False)

        conversacion.setdefault(
            "updated_at", ahora().isoformat()
        )

    limpiar_historial()

    if st.session_state.get("session_id") not in conversaciones:
        nueva_conversacion()


def nueva_conversacion():

    conversaciones = st.session_state.conversations

    session_id = str(uuid4())

    conversaciones[session_id] = {
        "title": "Nueva conversación",
        "created_at": ahora().isoformat(),
        "updated_at": ahora().isoformat(),
        "pinned": False,
        "messages": []
    }

    st.session_state.session_id = session_id

    limpiar_historial()

    return session_id


def seleccionar_conversacion(session_id):

    if session_id in st.session_state.conversations:
        st.session_state.session_id = session_id


def conversacion_actual():

    return st.session_state.conversations[
        st.session_state.session_id
    ]


def agregar_mensaje(role, content):

    conversacion = conversacion_actual()

    if role == "user" and not conversacion["messages"]:
        conversacion["title"] = content[:45]

    conversacion["messages"].append({
        "role": role,
        "content": content
    })

    conversacion["updated_at"] = ahora().isoformat()


def fijar_conversacion(session_id):

    conversacion = st.session_state.conversations.get(
        session_id
    )

    if conversacion is not None:
        conversacion["pinned"] = not conversacion["pinned"]


def eliminar_conversacion(session_id):

    conversaciones = st.session_state.conversations

    conversaciones.pop(session_id, None)

    if st.session_state.session_id == session_id:

        if conversaciones:

            ordenadas = listar_conversaciones()

            st.session_state.session_id = ordenadas[0][0]

        else:

            nueva_conversacion()


def eliminar_historial():

    st.session_state.conversations = {}

    nueva_conversacion()


def listar_conversaciones():

    return sorted(
        st.session_state.conversations.items(),
        key=lambda item: (
            item[1]["pinned"],
            item[1]["updated_at"]
        ),
        reverse=True
    )


def limpiar_historial():

    conversaciones = st.session_state.conversations

    activa = st.session_state.get("session_id")

    limite = ahora() - timedelta(days=RETENTION_DAYS)

    para_eliminar = []

    for sid, conversacion in conversaciones.items():

        if sid == activa or conversacion.get("pinned", False):
            continue

        try:

            fecha = datetime.fromisoformat(
                conversacion["updated_at"]
            )

            if fecha.tzinfo is None:
                fecha = fecha.replace(tzinfo=timezone.utc)

            if fecha < limite:
                para_eliminar.append(sid)

        except (ValueError, KeyError, TypeError):
            continue

    for sid in para_eliminar:
        conversaciones.pop(sid, None)

    ordenadas = sorted(
        conversaciones.items(),
        key=lambda item: item[1]["updated_at"]
    )

    for sid, conversacion in ordenadas:

        if len(conversaciones) <= MAX_CONVERSATIONS:
            break

        if sid != activa and not conversacion.get("pinned", False):
            conversaciones.pop(sid, None)
