from uuid import uuid4
import requests
from config import CONFIG
from fixtures import chat, confirm, failure


def crear_request(message, session_id):
    return dict(schema_version='1.0', request_id=str(uuid4()), session_id=session_id, message=message)


def validar_respuesta(data, request_id):
    fields={'schema_version','request_id','status','answer','evidence','proposed_operation','analysis','error'}
    if not isinstance(data,dict) or not fields.issubset(data):
        raise ValueError('Faltan campos del contrato v1')
    if data['schema_version']!='1.0' or data['request_id']!=request_id or data['status'] not in ('ok','error','partial'):
        raise ValueError('Contrato incompatible')
    if not isinstance(data['answer'],str) or not isinstance(data['evidence'],list):
        raise ValueError('Tipos incompatibles')
    if data['status']=='error' and not isinstance(data['error'],dict):
        raise ValueError('Falta error estructurado')
    return data


def enviar_http(url, request, headers):
    rid=request['request_id']
    if not url:
        return failure(rid,'VALIDATION_ERROR','URL no configurada.')
    try:
        r=requests.post(url,json=request,headers=headers,timeout=(10,CONFIG.timeout),allow_redirects=False)
        if 300<=r.status_code<400:
            raise ValueError('Redirección')
        data=validar_respuesta(r.json(),rid)
        if not r.ok and data['status']!='error':
            raise ValueError('Estado HTTP incompatible')
        return data
    except requests.exceptions.Timeout:
        return failure(rid,'DEPENDENCY_UNAVAILABLE','Tiempo de espera agotado.',True)
    except requests.exceptions.ConnectionError:
        return failure(rid,'DEPENDENCY_UNAVAILABLE','No se pudo conectar con n8n.',True)
    except ValueError:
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
