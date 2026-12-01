"""Run actual n8n production webhooks + backend + gateway with scripted model.
Requires N8N_BIN pointing to n8n 2.49.9. No external services or credits used.
"""
from contextlib import closing
import json
import os
from pathlib import Path
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import httpx
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from data.demo.seed_demo import migrate,seed

def port():
    with closing(socket.socket()) as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]

def main():
    binary=os.environ.get('N8N_BIN')
    if not binary:raise SystemExit('Configurar N8N_BIN; prueba omitida, no aprobada')
    with tempfile.TemporaryDirectory(prefix='bodega-full-smoke-') as temp:
        root=Path(temp);procs=[];files=[]
        backend_port,gateway_port,model_port,n8n_port=port(),port(),port(),port()
        db=root/'inventory.sqlite3'
        with sqlite3.connect(db) as c:migrate(c);seed(c)
        env={**os.environ,'DATABASE_URL':f'sqlite:///{db}','SERVICE_AUTH_TOKEN':secrets.token_hex(24),
            'GATEWAY_AUTH_TOKEN':secrets.token_hex(24),'ACTOR_TOKENS_JSON':json.dumps({'fixture-quality':{'actor_id':'fixture-user','role':'quality'}}),
            'DOMAIN_API_URL':f'http://127.0.0.1:{backend_port}','GATEWAY_DATABASE':str(root/'gateway.sqlite3'),
            'GATEWAY_URL':f'http://127.0.0.1:{gateway_port}',
            'OPENROUTER_BASE_URL':f'http://127.0.0.1:{model_port}/api/v1','ALLOW_LOCAL_MODEL_STUB':'true',
            'ALLOW_PAID_AI':'false','OPENROUTER_MODEL':'deepseek/integration-fixture','OPENROUTER_API_KEY':'fixture-only',
            'N8N_USER_FOLDER':str(root/'n8n'), 'N8N_PORT':str(n8n_port),'N8N_LISTEN_ADDRESS':'127.0.0.1',
            'N8N_DIAGNOSTICS_ENABLED':'false','N8N_BLOCK_ENV_ACCESS_IN_NODE':'false',
            'N8N_RUNNERS_ENABLED':'false','N8N_SECURE_COOKIE':'false','N8N_PERSONALIZATION_ENABLED':'false',
            'N8N_TEMPLATES_ENABLED':'false','N8N_VERSION_NOTIFICATIONS_ENABLED':'false',
            'N8N_ENCRYPTION_KEY':secrets.token_hex(32)}
        def command(args,name,background=False):
            f=(root/(name+'.log')).open('w+');files.append(f)
            if background:
                p=subprocess.Popen(args,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT);procs.append(p);return p
            r=subprocess.run(args,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=150)
            if r.returncode:
                f.seek(0);raise RuntimeError(name+' falló: '+f.read()[-3000:])
        def wait(url,process):
            deadline=time.monotonic()+90
            while time.monotonic()<deadline:
                if process.poll() is not None:raise RuntimeError('Servicio terminó antes de responder '+url)
                try:
                    if httpx.get(url,timeout=2,trust_env=False).is_success:return
                except httpx.HTTPError:pass
                time.sleep(.3)
            raise RuntimeError('Servicio no listo '+url)
        try:
            p=command([sys.executable,'-m','uvicorn','backend.main:app','--port',str(backend_port)],'backend',True)
            wait(f'http://127.0.0.1:{backend_port}/health',p)
            # Load only the explicitly labelled local model fixture.
            p=command([sys.executable,'-m','uvicorn','model_stub:app','--app-dir',str(ROOT/'tests/integration'),'--port',str(model_port)],'stub',True)
            wait(f'http://127.0.0.1:{model_port}/api/v1/models',p)
            p=command([sys.executable,'-m','uvicorn','infra.gateway.main:app_factory','--factory','--port',str(gateway_port)],'gateway',True)
            wait(f'http://127.0.0.1:{gateway_port}/health',p)
            gateway_process=p
            command([binary,'import:workflow','--input='+str(ROOT/'n8n/workflow.json')],'import')
            command([binary,'publish:workflow','--id=BodegaTrazabilidadV1'],'publish')
            p=command([binary,'start'],'n8n',True)
            wait(f'http://127.0.0.1:{n8n_port}/healthz/readiness',p)
            client=httpx.Client(base_url=f'http://127.0.0.1:{n8n_port}',timeout=90,trust_env=False)
            headers={'X-Actor-Token':'fixture-quality'}
            deadline=time.monotonic()+45
            while time.monotonic()<deadline:
                probe=client.post('/webhook/bodega/v1/chat',headers=headers,json={})
                if probe.status_code!=404:break
                time.sleep(.5)
            assert probe.status_code==400, (probe.status_code,probe.text)
            def chat(message,rid,session='ses-smoke'):
                r=client.post('/webhook/bodega/v1/chat',headers=headers,json=dict(schema_version='1.0',request_id=rid,session_id=session,message=message))
                assert r.status_code==200,(r.status_code,r.text)
                out=r.json();assert out['status']=='ok',out;return out
            initial=chat('Consulta L-025','req-1')
            assert initial['evidence'] and '40' in initial['answer']
            p=chat('Prepara bloqueo de cinco piezas asignadas del lote L-025','req-2')['proposed_operation']
            assert p and p['quantity']==5
            with sqlite3.connect(db) as c:
                assert c.execute("SELECT SUM(quantity) FROM stock_partitions WHERE quality_status='held' AND lot_id='L-025'").fetchone()[0] is None
            confirmation=dict(schema_version='1.0',request_id='req-confirm',session_id='ses-smoke',operation_id=p['operation_id'],confirmed=False,idempotency_key='key-smoke')
            no=client.post('/webhook/bodega/v1/confirm',headers=headers,json=confirmation)
            assert no.status_code==400,no.text
            assert no.json()['request_id']=='req-confirm'
            confirmation['confirmed']=True
            yes=client.post('/webhook/bodega/v1/confirm',headers=headers,json=confirmation)
            assert yes.status_code==200,yes.text
            confirmation['request_id']='req-retry'
            retry=client.post('/webhook/bodega/v1/confirm',headers=headers,json=confirmation)
            assert retry.status_code==200,retry.text
            assert yes.json()['operation_result']['movement_id']==retry.json()['operation_result']['movement_id']
            current=chat('¿Cuántas quedan de ese lote?','req-3')
            assert '5 retenidas' in current['answer'],current
            empty=chat('¿Cuántas quedan de ese lote?','req-4','ses-new')
            assert not empty['evidence']
            with sqlite3.connect(db) as c:
                assert c.execute('SELECT COUNT(*) FROM inventory_movements').fetchone()[0]==1
            analysis=chat('Analiza calidad de L-025','req-stat')['analysis']
            assert analysis['metrics']['defect_rate']==.2 and analysis['snapshot_persisted']
            stored=client.post('/webhook/bodega/v1/analysis',headers=headers,json=dict(schema_version='1.0',request_id='req-snapshot',analysis_id=analysis['analysis_id']))
            assert stored.status_code==200,stored.text
            assert stored.json()['analysis']==analysis
            # UI-only reads traverse n8n without consuming a model step.
            for query in ('inventory','orders','locations'):
                body=dict(schema_version='1.0',request_id='req-query-'+query,query=query)
                if query!='locations':body['lot_id']='L-025'
                result=client.post('/webhook/bodega/v1/query',headers=headers,json=body)
                assert result.status_code==200,result.text
                assert result.json()['query_result']['status']=='ok'
            denied=client.post('/webhook/bodega/v1/query',json=body)
            assert denied.status_code==401,denied.text
            # Exercise Daniela's actual HTTP consumer against n8n, not a request mock.
            sys.path.insert(0,str(ROOT/'app'))
            import client as ui_client
            from config import Config
            ui_client.CONFIG=Config('integrated',f'http://127.0.0.1:{n8n_port}/webhook/bodega/v1/chat',
                f'http://127.0.0.1:{n8n_port}/webhook/bodega/v1/confirm',90,
                query_url=f'http://127.0.0.1:{n8n_port}/webhook/bodega/v1/query')
            ui_client.actor_headers=lambda:headers
            os.environ['NO_PROXY']='127.0.0.1,localhost'
            consumer=ui_client.consultar_agente('Consulta L-025','ses-ui-consumer')
            assert consumer['status']=='ok' and consumer['evidence'],consumer
            view=ui_client.consultar_vista('inventory','L-025')
            assert view['query_result']['data']['held_quantity']==5,view
            # Transport outage must also produce stable JSON, without leaking HTTP error details.
            gateway_process.terminate();gateway_process.wait(timeout=8)
            unavailable=client.post('/webhook/bodega/v1/chat',headers=headers,json=dict(schema_version='1.0',
                request_id='req-unavailable',session_id='ses-new',message='Consulta L-025'))
            assert unavailable.status_code==503, unavailable.text
            assert unavailable.json()['request_id']=='req-unavailable'
            assert unavailable.json()['error']['code']=='DEPENDENCY_UNAVAILABLE'
            client.close()
            print('N8N_SMOKE_OK: n8n 2.49.9 real + webhooks de produccion + backend/DB + memoria + bloqueo + idempotencia; cliente Streamlit HTTP + analitica T17/snapshot + error de transporte; modelo SIMULADO, gasto real USD 0')
        except Exception:
            for name in ['n8n','gateway','backend']:
                f=root/(name+'.log')
                if f.exists():print(name+': '+f.read_text()[-4500:],file=sys.stderr)
            raise
        finally:
            for p in reversed(procs):
                p.terminate()
                try:p.wait(timeout=8)
                except subprocess.TimeoutExpired:p.kill();p.wait()
            for f in files:f.close()
if __name__=='__main__':main()
