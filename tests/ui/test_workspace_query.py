import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'app'))


def test_inventory_explicit_query_and_identity_isolation():
    from streamlit.testing.v1 import AppTest
    data=dict(schema_version='1.0',status='ok',data=dict(lot_id='L-025',physical_quantity=40,
              conforming_quantity=35,held_quantity=5,available_quantity=10,
              assigned_usable_quantity=25,unlocated_quantity=0),evidence=[])
    code='''
import streamlit as st
import views.integrated_workspace as workspace
if "actor_token" not in st.session_state:
    st.session_state.actor_token = "actor-a"
    st.session_state.session_id = "conversation-a"
    st.session_state.query_calls = 0
def query(kind, lot_id=None):
    st.session_state.query_calls += 1
    return {"status":"ok", "query_result": DATA}
workspace.consultar_vista = query
workspace.mostrar_workspace_integrado("Inventario", {})
'''.replace('DATA',repr(data))
    ui=AppTest.from_string(code).run()
    assert not ui.exception
    assert ui.session_state.query_calls==0
    ui.text_input[0].set_value('L-025')
    ui.button[0].click().run()
    assert not ui.exception
    assert ui.session_state.query_calls==1
    assert next(m.value for m in ui.metric if m.label=='Existencias físicas')=='40'
    ui.run()
    assert ui.session_state.query_calls==1
    ui.session_state.actor_token='actor-b'
    ui.run()
    assert not ui.metric
    assert ui.session_state.query_calls==1


def test_query_client_uses_only_query_url_and_rejects_missing_result(monkeypatch):
    import client
    from config import Config
    monkeypatch.setattr(client,'CONFIG',Config('integrated','unused-chat','unused-confirm',30,
                                             query_url='http://n8n/query'))
    monkeypatch.setattr(client,'actor_headers',lambda:{'X-Actor-Token':'fixture'})
    calls=[]
    def send(url,body,headers):
        calls.append((url,body))
        return dict(status='ok')
    monkeypatch.setattr(client,'enviar_http',send)
    result=client.consultar_vista('inventory','L-025')
    assert result['error']['code']=='INVALID_RESPONSE'
    assert calls[0][0]=='http://n8n/query'
    assert calls[0][1]['lot_id']=='L-025'
    assert 'message' not in calls[0][1]
