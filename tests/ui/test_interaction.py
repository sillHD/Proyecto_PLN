from pathlib import Path
import sys
import pytest
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'app'))

@pytest.fixture
def ui(monkeypatch):
    monkeypatch.setenv('APP_MODE','fixture')
    a=AppTest.from_file(str(ROOT/'app/app.py'),default_timeout=30).run()
    assert not a.exception
    return a

def conv(a):
    return a.session_state['conversations'][a.session_state['session_id']]

def button(a,label):
    return next(b for b in a.button if b.label==label)

def send(a,text):
    a.chat_input[0].set_value(text).run()
    assert not a.exception

def page(a,name):
    a.radio(key='pagina').set_value(name).run()
    assert not a.exception

def test_chat_rerun(ui):
    sid=ui.session_state['session_id']; send(ui,'S01')
    assert len(conv(ui)['messages'])==2
    ui.run(); assert not ui.exception
    assert ui.session_state['session_id']==sid and len(conv(ui)['messages'])==2

def test_new_and_restore(ui):
    send(ui,'S01'); sid=ui.session_state['session_id']
    button(ui,'＋ Nueva conversación').click().run(); assert not ui.exception
    assert ui.session_state['session_id']!=sid and conv(ui)['messages']==[]
    ui.button(key='conv_'+sid).click().run(); assert not ui.exception
    assert len(conv(ui)['messages'])==2

def test_confirm_and_views(ui):
    send(ui,'S03'); assert conv(ui)['held']==0
    button(ui,'Confirmar bloqueo').click().run(); assert not ui.exception
    assert conv(ui)['held']==0
    next(c for c in ui.checkbox if 'autorizo' in c.label).check()
    button(ui,'Confirmar bloqueo').click().run(); assert not ui.exception
    assert conv(ui)['held']==5
    for name in ('Inventario','Pedidos','Logística','Indicadores','Reportes'):
        page(ui,name); assert conv(ui)['held']==5
    button(ui,'＋ Nueva conversación').click().run(); assert not ui.exception
    assert conv(ui)['held']==0

def test_cancel(ui):
    send(ui,'S03'); button(ui,'Cancelar propuesta').click().run(); assert not ui.exception
    assert conv(ui)['held']==0
    assert next(iter(conv(ui)['operations'].values()))['status']=='cancelada'

def test_quality_read_only(ui):
    page(ui,'Análisis de calidad'); button(ui,'Analizar').click().run(); assert not ui.exception
    assert conv(ui)['quality_result']['metrics'][0]['rate']==.08
    assert conv(ui)['held']==0
