from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'app'))
from fixtures import chat,confirm
from client import crear_request,validar_respuesta,enviar_http
import pytest
import requests


def test_consulta():
    r=crear_request('S01','ses-demo')
    d=validar_respuesta(chat(r),r['request_id'])
    assert d['evidence'][0]['data']['physical_quantity']==40
    assert d['proposed_operation'] is None


def test_aclaracion():
    assert chat(crear_request('S02','s'))['proposed_operation'] is None


@pytest.mark.parametrize('scenario,code',[('S03',None),('S05 permiso','FORBIDDEN'),('S05 conflicto','VERSION_CONFLICT'),('S05 vencida','EXPIRED_OPERATION')])
def test_confirmacion(scenario,code):
    p=chat(crear_request(scenario,'s'))['proposed_operation']
    assert p['before']['physical_quantity']==p['after']['physical_quantity']==40
    r=dict(request_id='r',operation_id=p['operation_id'],confirmed=True,idempotency_key='k')
    outcome={'S05 permiso':'forbidden','S05 conflicto':'conflict'}.get(scenario,'ok')
    d=confirm(r,p,outcome)
    if code:
        assert d['error']['code']==code
    else:
        assert d['evidence'][0]['data']['held_quantity']==5
    r['confirmed']=False
    assert confirm(r,p,outcome)['error']['code']=='VALIDATION_ERROR'


def test_timeout():
    r=crear_request('S01','s')
    with patch('client.requests.post',side_effect=requests.exceptions.Timeout):
        assert enviar_http('http://example.invalid',r,{})['error']['code']=='DEPENDENCY_UNAVAILABLE'


def test_id_incompatible():
    with pytest.raises(ValueError):
        validar_respuesta(chat(crear_request('S01','s')),'incorrecto')
