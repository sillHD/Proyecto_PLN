from uuid import uuid4
import requests
from config import CONFIG
from fixtures import chat, confirm, failure
from contract_checks import validate_envelope


def crear_request(message, session_id):
    return dict(schema_version='1.0', request_id=str(uuid4()), session_id=session_id, message=message)


def validar_respuesta(data, request_id):
    return validate_envelope(data, request_id)


def enviar_http(url, request, headers):
    rid=request['request_id']
    if not url:
        return failure(rid,'VALIDATION_ERROR','URL no configurada.')
    try:
        r=requests.post(url,json=request,headers=headers,timeout=(10,CONFIG.timeout),allow_redirects=False)
        if 300<=r.status_code<400:
            raise ValueError('Redirección')
        data=validar_respuesta(r.json(),rid)
        if (not 200 <= r.status_code < 300) != (data['status']=='error'):
            raise ValueError('Estado HTTP incompatible')
        return data
    except requests.exceptions.Timeout:
        return failure(rid,'DEPENDENCY_UNAVAILABLE','Tiempo de espera agotado.',True)
    except requests.exceptions.ConnectionError:
        return failure(rid,'DEPENDENCY_UNAVAILABLE','No se pudo conectar con n8n.',True)
    except (ValueError, TypeError):
        return failure(rid,'INVALID_RESPONSE','Respuesta incompatible.')
    except requests.exceptions.RequestException:
        return failure(rid,'DEPENDENCY_UNAVAILABLE','Error de comunicación HTTP.')


def actor_headers():
    # User-supplied secret stays in this Streamlit session, never in a request body.
    import streamlit as st
    token=st.session_state.get('actor_token','').strip()
    if not token or not token.isascii():
        return None
    return {'X-Actor-Token':token}


def consultar_agente(message, session_id, *, held=0):
    request=crear_request(message,session_id)
    if CONFIG.app_mode=='fixture':
        return chat(request,held=held)
    headers=actor_headers()
    if headers is None:
        return failure(request['request_id'],'UNAUTHENTICATED','Introduce tu credencial de usuario en la barra lateral.')
    return enviar_http(CONFIG.chat_url,request,headers)


def confirmar_operacion(session_id, proposal, idempotency_key, scenario='ok'):
    request=dict(schema_version='1.0',request_id=str(uuid4()),session_id=session_id,
                 operation_id=proposal['operation_id'],confirmed=True,idempotency_key=idempotency_key)
    if CONFIG.app_mode=='fixture':
        return confirm(request,proposal,scenario)
    headers=actor_headers()
    if headers is None:
        return failure(request['request_id'],'UNAUTHENTICATED','Introduce tu credencial de usuario en la barra lateral.')
    return enviar_http(CONFIG.confirm_url,request,headers)


def consultar_vista(query, lot_id=None):
    """Read via n8n; no language model and no mutation endpoint."""
    request=dict(schema_version='1.0',request_id=str(uuid4()),query=query)
    if lot_id is not None:
        request['lot_id']=lot_id
    headers=actor_headers()
    if headers is None:
        return failure(request['request_id'],'UNAUTHENTICATED',
                       'Introduce tu credencial de usuario en la barra lateral.')
    response=enviar_http(CONFIG.query_url,request,headers)
    if response.get('status')=='ok':
        result=response.get('query_result')
        expected=dict if query=='inventory' else list
        if (not isinstance(result,dict) or result.get('schema_version')!='1.0'
                or result.get('status')!='ok' or not isinstance(result.get('data'),expected)):
            return failure(request['request_id'],'INVALID_RESPONSE','Respuesta de consulta incompatible.')
    return response


def recuperar_analisis(analysis_id):
    """Recupera un snapshot autorizado sin ejecutar el modelo."""
    import re

    request = {
        "schema_version": "1.0",
        "request_id": str(uuid4()),
        "analysis_id": analysis_id
    }

    rid = request["request_id"]

    if CONFIG.app_mode != "integrated":
        return failure(
            rid,
            "VALIDATION_ERROR",
            "Recuperación disponible únicamente en modo integrado."
        )

    if not isinstance(analysis_id, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{1,80}", analysis_id
    ):
        return failure(
            rid,
            "VALIDATION_ERROR",
            "Identificador de análisis inválido."
        )

    headers = actor_headers()

    if headers is None:
        return failure(
            rid,
            "UNAUTHENTICATED",
            "Introduce tu credencial de usuario."
        )

    response = enviar_http(
        CONFIG.analysis_url,
        request,
        headers
    )

    if response.get("status") == "ok":
        raw = response.get("analysis")

        required = {
            "analysis_id", "snapshot_id", "generated_at",
            "scope", "target_id", "filters", "metrics",
            "groups", "series", "defect_types",
            "warnings", "snapshot_persisted"
        }

        if (
            not isinstance(raw, dict)
            or not required.issubset(raw)
            or raw.get("analysis_id") != analysis_id
            or not raw.get("snapshot_id")
            or raw.get("snapshot_persisted") is not True
            or not isinstance(raw.get("metrics"), dict)
            or not {
                "numerator", "denominator",
                "defect_rate", "unit"
            }.issubset(raw["metrics"])
        ):
            return failure(
                rid,
                "INVALID_RESPONSE",
                "Snapshot recuperado incompatible."
            )

    return response
