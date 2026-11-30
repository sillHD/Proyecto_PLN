from pathlib import Path
import sys
from unittest.mock import patch, Mock
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'app'))
from client import crear_request,enviar_http,validar_respuesta
from fixtures import response, failure
from contract_checks import comparison_rows,target_rows

@pytest.fixture
def proposal():
    return dict(operation_id='op-demo',type='block_quantity',target=dict(lot_id='L-025',allocation_id='A-DEMO',source_partition_id='PART-DEMO',target_location_id='LOC-DEMO'),quantity=5,unit='piezas',reason='Prueba sintética',before=dict(physical_quantity=40,held_quantity=0),after=dict(physical_quantity=40,held_quantity=5),expected_versions=dict(lot=1,partition=1),expires_at='2026-12-01T00:00:00+00:00')

def test_sparse_proposal(proposal):
    assert len(comparison_rows(proposal))==2
    assert ('Asignación','A-DEMO') in target_rows(proposal)
    assert not any(k=='Pedido' for k,v in target_rows(proposal))

def test_missing_not_zero(proposal):
    proposal['before']['replacement_needed']=0
    assert comparison_rows(proposal)[-1]=={'Indicador':'Reposición necesaria','Antes':0,'Después':'Sin datos'}

@pytest.mark.parametrize('status,body,expected',[(200,'ok','ok'),(403,'error','error'),(200,'error','INVALID_RESPONSE'),(503,'ok','INVALID_RESPONSE'),(302,'ok','INVALID_RESPONSE')])
def test_http_status(status,body,expected):
    req=crear_request('S01','s'); rid=req['request_id']
    data=response(rid,'Respuesta') if body=='ok' else failure(rid,'FORBIDDEN','Permiso insuficiente')
    r=Mock(status_code=status); r.json.return_value=data
    with patch('client.requests.post',return_value=r) as post:
        out=enviar_http('http://example.invalid',req,{})
    assert post.call_count==1
    assert post.call_args.kwargs['allow_redirects'] is False
    assert (out['error']['code'] if expected=='INVALID_RESPONSE' else out['status'])==expected

def test_malformed_evidence():
    d=response('r','ok',evidence=['invalid'])
    with pytest.raises(ValueError): validar_respuesta(d,'r')

def test_invalid_proposal(proposal):
    proposal['quantity']=True
    with pytest.raises(ValueError): validar_respuesta(response('r','ok',proposal=proposal),'r')

def test_procedure_evidence_preserved():
    e={'procedure_id':'PROC-DEMO','procedure_version':'1.0','data':{'demo_only':True}}
    d=response('r','ok',evidence=[e]); assert validar_respuesta(d,'r')['evidence']==[e]
