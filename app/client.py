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


def consultar_agente(message, session_id, *, held=0):
    request=crear_request(message,session_id)
    if CONFIG.app_mode=='fixture':
        return chat(request,held=held)
    return failure(request['request_id'],'UNAUTHENTICATED','Autenticación T20 pendiente.')


def confirmar_operacion(session_id, proposal, idempotency_key, scenario='ok'):
    request=dict(schema_version='1.0',request_id=str(uuid4()),session_id=session_id,
                 operation_id=proposal['operation_id'],confirmed=True,idempotency_key=idempotency_key)
    if CONFIG.app_mode=='fixture':
        return confirm(request,proposal,scenario)
    return failure(request['request_id'],'UNAUTHENTICATED','Autenticación T20 pendiente.')
