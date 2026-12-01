import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import httpx
from data.demo.seed_demo import migrate, seed
from backend.main import app as domain_app
from infra.gateway.main import create_app

TOKENS={'test-quality':{'actor_id':'quality-test','role':'quality'},
        'test-logistics':{'actor_id':'logistics-test','role':'logistics'},
        'test-viewer':{'actor_id':'viewer-test','role':'viewer'}}

def call(name,args,identifier='c1'):
    return {'role':'assistant','content':None,'tool_calls':[{'id':identifier,'type':'function',
      'function':{'name':name,'arguments':json.dumps(args)}}]}

class GatewayTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.db=self.root/'inventory.sqlite3'
        with sqlite3.connect(self.db) as c:migrate(c);seed(c)
        self.environment=patch.dict(os.environ,{'DATABASE_URL':f'sqlite:///{self.db}',
            'SERVICE_AUTH_TOKEN':'service-test','ACTOR_TOKENS_JSON':json.dumps(TOKENS)})
        self.environment.start()
        self.queue=[];self.prompts=[];self.external_calls=[];self.telegram_timeout=False
        self.backend_transport=httpx.ASGITransport(app=domain_app)
        async def dispatch(req):
            if req.url.host=='backend':return await self.backend_transport.handle_async_request(req)
            if req.url.path.endswith('/models'):
                return httpx.Response(200,json={'data':[{'id':'deepseek/test',
                  'supported_parameters':['tools','temperature'],
                  'pricing':{'prompt':'0.0000001','completion':'0.0000002'}}]})
            if req.url.path.endswith('/key'):return httpx.Response(200,json={'data':{'limit_remaining':5}})
            if req.url.path.endswith('/chat/completions'):
                self.prompts.append(json.loads(req.content))
                self.assertTrue(self.queue,'Modelo llamado sin respuesta de prueba configurada')
                return httpx.Response(200,json={'choices':[{'message':self.queue.pop(0),'finish_reason':'stop'}],
                  'usage':{'prompt_tokens':120,'completion_tokens':100,'cost':0.000032},'provider':'test'})
            self.external_calls.append(str(req.url))
            if req.url.host=='oauth2.googleapis.com':return httpx.Response(200,json={'access_token':'fixture-google'})
            if req.url.host=='www.googleapis.com':
                if req.method=='GET':return httpx.Response(404,json={})
                return httpx.Response(200,json={'id':json.loads(req.content)['id']})
            if req.url.host=='api.telegram.org':
                if self.telegram_timeout:raise httpx.ReadTimeout('Simulated unknown delivery',request=req)
                return httpx.Response(200,json={'ok':True,'result':{'message_id':101}})
            raise AssertionError(str(req.url))
        self.net=httpx.AsyncClient(transport=httpx.MockTransport(dispatch))
        self.settings=dict(GATEWAY_DATABASE=str(self.root/'gateway.sqlite3'),DOMAIN_API_URL='http://backend',
            GATEWAY_AUTH_TOKEN='gateway-test',SERVICE_AUTH_TOKEN='service-test',ACTOR_TOKENS_JSON=json.dumps(TOKENS),
            OPENROUTER_BASE_URL='http://127.0.0.1/api/v1',ALLOW_LOCAL_MODEL_STUB='true',
            OPENROUTER_MODEL='deepseek/test',OPENROUTER_API_KEY='fixture-only',ALLOW_PAID_AI='false')
        self.app=create_app(self.settings,client=self.net)
        self.client=httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app),base_url='http://gateway')
        self.headers={'Authorization':'Bearer gateway-test','X-Actor-Token':'test-quality'}
    async def asyncTearDown(self):
        await self.client.aclose();await self.net.aclose();self.environment.stop();self.temp.cleanup()
    async def start(self,message='Consulta L-025',session='ses-1',rid='req-1',headers=None):
        return (await self.client.post('/internal/start',json=dict(schema_version='1.0',request_id=rid,
            session_id=session,message=message),headers=headers or self.headers)).json()
    async def step(self,path,run):
        return (await self.client.post('/internal/'+path,json={'run_id':run['run_id']},headers=self.headers)).json()
    async def finish(self,run):
        for _ in range(15):
            if run['state']=='done':return run
            run=await self.step('tools' if run['state']=='tools' else 'model',run)
        self.fail('Bucle sin terminar')
    async def proposal(self):
        args=dict(lot_id='L-025',allocation_id='ALLOC-018-025',source_partition_id='STK-025-ASIG',
            target_location_id='CUAR-01',quantity=5,reason='Fisuras en piezas asignadas',
            expected_lot_version=1,expected_partition_version=1)
        self.queue=[call('consultar_lote',{'lot_id':'L-025'}),call('preparar_bloqueo',args),
                    dict(role='assistant',content='Revisa la propuesta de cinco piezas.')]
        result=await self.finish(await self.start('Bloquea cinco piezas de la asignación P-018 del lote L-025'))
        self.assertEqual(result['http_status'],200)
        return result['response']['proposed_operation']
    def held(self):
        with sqlite3.connect(self.db) as c:
            return c.execute("SELECT COALESCE(SUM(quantity),0) FROM stock_partitions WHERE lot_id='L-025' AND quality_status='held'").fetchone()[0]
    async def test_grounding_memory_and_restart(self):
        self.queue=[call('consultar_lote',{'lot_id':'L-025'}),dict(role='assistant',content='L-025 tiene 40 piezas físicas.')]
        out=await self.finish(await self.start())
        self.assertEqual(out['response']['evidence'][0]['record_id'],'L-025')
        self.assertEqual(self.held(),0)
        self.assertEqual(self.prompts[0]['temperature'],0)
        self.assertEqual(self.prompts[0]['provider']['require_parameters'],True)
        self.queue=[dict(role='assistant',content='Consultemos de nuevo.')]
        await self.finish(await self.start('¿Y su ubicación?',rid='req-2'))
        self.assertIn('40 piezas',str(self.prompts[-1]['messages']))
        self.queue=[dict(role='assistant',content='¿Qué lote?')]
        await self.finish(await self.start('¿Y su ubicación?',session='ses-2',rid='req-3'))
        self.assertNotIn('40 piezas',str(self.prompts[-1]['messages']))
        # A new API instance uses the same durable memory.
        again=create_app(self.settings,client=self.net)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=again),base_url='http://gateway') as other:
            self.queue=[dict(role='assistant',content='Memoria recuperada.')]
            r=(await other.post('/internal/start',headers=self.headers,json=dict(schema_version='1.0',
                request_id='req-4',session_id='ses-1',message='Continúa'))).json()
            while r['state']!='done':
                r=(await other.post('/internal/model',headers=self.headers,json={'run_id':r['run_id']})).json()
            self.assertIn('40 piezas',str(self.prompts[-1]['messages']))
    async def test_prepare_confirm_and_idempotency(self):
        p=await self.proposal();self.assertEqual(self.held(),0)
        req=dict(schema_version='1.0',request_id='req-confirm',session_id='ses-1',operation_id=p['operation_id'],
                 confirmed=False,idempotency_key='same-key')
        no=(await self.client.post('/internal/confirm',headers=self.headers,json=req)).json()
        self.assertEqual(no['http_status'],400);self.assertEqual(self.held(),0)
        self.assertEqual(no['response']['request_id'],'req-confirm')
        req['confirmed']=True
        yes=(await self.client.post('/internal/confirm',headers=self.headers,json=req)).json()
        self.assertEqual(yes['http_status'],200);self.assertEqual(self.held(),5)
        req['request_id']='req-retry'
        retry=(await self.client.post('/internal/confirm',headers=self.headers,json=req)).json()
        self.assertEqual(retry['response']['operation_result']['movement_id'],yes['response']['operation_result']['movement_id'])
        self.assertEqual(self.held(),5)
        with sqlite3.connect(self.db) as c:self.assertEqual(c.execute('SELECT COUNT(*) FROM inventory_movements').fetchone()[0],1)
    async def test_other_user_and_session_forbidden(self):
        p=await self.proposal()
        req=dict(schema_version='1.0',request_id='req-confirm',session_id='ses-other',operation_id=p['operation_id'],
                 confirmed=True,idempotency_key='key1')
        r=(await self.client.post('/internal/confirm',headers=self.headers,json=req)).json()
        self.assertEqual(r['http_status'],403)
        req['session_id']='ses-1'
        h={**self.headers,'X-Actor-Token':'test-viewer'}
        r=(await self.client.post('/internal/confirm',headers=h,json=req)).json()
        self.assertEqual(r['http_status'],403);self.assertEqual(self.held(),0)
    async def test_no_model_execution_tool(self):
        self.queue=[call('confirmar_operacion',{'confirmed':True}),dict(role='assistant',content='No se puede confirmar desde chat.')]
        r=await self.finish(await self.start('Confirma sin formulario'))
        self.assertEqual(self.held(),0)
        self.assertIn('FORBIDDEN',str(self.prompts[-1]['messages']))
        self.assertIsNone(r['response']['proposed_operation'])
    async def test_identity_and_duplicate_requests(self):
        denied=await self.start(headers={**self.headers,'X-Actor-Token':'invalid'})
        self.assertEqual(denied['http_status'],401);self.assertFalse(self.prompts)
        run=await self.start()
        again=await self.start()
        self.assertEqual(again['http_status'],409)
        self.queue=[dict(role='assistant',content='Hola')]
        done=await self.finish(run)
        replay=await self.start()
        self.assertEqual(done,replay)
    async def test_budget_concurrency_and_no_paid_by_default(self):
        from concurrent.futures import ThreadPoolExecutor
        from infra.gateway.contracts import Fault
        store=self.app.state.store
        def reserve(_):
            try:store.reserve(3,4);return True
            except Fault:return False
        with ThreadPoolExecutor(2) as pool:results=list(pool.map(reserve,range(2)))
        self.assertEqual(sum(results),1)
        self.settings.update(OPENROUTER_BASE_URL='https://openrouter.ai/api/v1',ALLOW_LOCAL_MODEL_STUB='false')
        a=create_app(self.settings,client=self.net)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a),base_url='http://gateway') as c:
            r=(await c.post('/internal/start',headers=self.headers,json=dict(schema_version='1.0',
                request_id='req-disabled',session_id='ses-disabled',message='Hola'))).json()
            out=(await c.post('/internal/model',headers=self.headers,json={'run_id':r['run_id']})).json()
        self.assertEqual(out['response']['error']['code'],'AI_DISABLED');self.assertFalse(self.prompts)
    async def test_read_views_preserve_dates_and_free_alternatives(self):
        self.queue=[call('consultar_pedidos_afectados',{'lot_id':'L-025'}),
            call('buscar_lotes_disponibles',{'reference_id':'REF-001'}),
            call('consultar_ubicaciones',{}),dict(role='assistant',content='Datos consultados.')]
        result=await self.finish(await self.start())
        self.assertEqual(result['http_status'],200)
        ev=result['response']['evidence']
        order=next(x['data'] for x in ev if x['data'].get('order_id')=='P-018')
        self.assertIn('scheduled_at',order)
        self.assertTrue(any(x['data'].get('location_id')=='CUAR-01' for x in ev))

    async def test_ui_queries_use_real_domain_without_model_or_writes(self):
        headers={**self.headers,'X-Actor-Token':'test-viewer'}
        for query in ('inventory','orders','locations'):
            body=dict(schema_version='1.0',request_id='query-'+query,query=query)
            if query!='locations':body['lot_id']='L-025'
            out=(await self.client.post('/internal/query',headers=headers,json=body)).json()
            self.assertEqual(out['http_status'],200,out)
            result=out['response']['query_result']
            if query=='inventory':self.assertEqual(result['data']['physical_quantity'],40)
            if query=='orders':self.assertEqual(result['data'][0]['order_id'],'P-018')
            if query=='locations':self.assertEqual(result['data'][0]['location_id'],'CUAR-01')
        self.assertFalse(self.prompts);self.assertFalse(self.external_calls)
        self.assertEqual(self.held(),0)
        with sqlite3.connect(self.db) as c:
            self.assertEqual(c.execute('SELECT COUNT(*) FROM inventory_movements').fetchone()[0],0)

    async def test_ui_queries_reject_invalid_identity_or_mutation_and_propagate_not_found(self):
        body=dict(schema_version='1.0',request_id='query-denied',query='inventory',lot_id='L-025')
        for headers,expected in (({'Authorization':'Bearer gateway-test'},401),
                                 ({'X-Actor-Token':'test-viewer'},401)):
            out=(await self.client.post('/internal/query',headers=headers,json=body)).json()
            self.assertEqual(out['http_status'],expected)
        for changed in ({'query':'preparar_bloqueo'},{'lot_id':None},
                        {'query':'locations'},{'lot_id':'../inventory'}, {'role':'quality'}):
            out=(await self.client.post('/internal/query',headers=self.headers,json={**body,**changed})).json()
            self.assertEqual(out['http_status'],400,out)
        out=(await self.client.post('/internal/query',headers=self.headers,
                                   json={**body,'lot_id':'L-999999'})).json()
        self.assertEqual(out['http_status'],404)
        self.assertEqual(out['response']['error']['code'],'NOT_FOUND')
        self.assertFalse(self.prompts);self.assertEqual(self.held(),0)
    async def test_stale_proposal(self):
        p=await self.proposal()
        with sqlite3.connect(self.db) as c:c.execute("UPDATE lots SET version=version+1 WHERE lot_id='L-025'")
        req=dict(schema_version='1.0',request_id='req-confirm',session_id='ses-1',operation_id=p['operation_id'],
                 confirmed=True,idempotency_key='key-conflict')
        r=(await self.client.post('/internal/confirm',headers=self.headers,json=req)).json()
        self.assertEqual(r['http_status'],409);self.assertEqual(self.held(),0)

    async def schedule(self, *, external=True):
        from datetime import datetime,timedelta,timezone
        self.app.extra_test_flag=False
        settings={**self.settings,'ENABLE_EXTERNAL_WRITES':'true' if external else 'false',
            'GOOGLE_CLIENT_ID':'fixture','GOOGLE_CLIENT_SECRET':'fixture','GOOGLE_REFRESH_TOKEN':'fixture',
            'GOOGLE_CALENDAR_ID':'fixture-calendar','TELEGRAM_BOT_TOKEN':'fixture-bot','TELEGRAM_CHAT_ID':'fixture-chat'}
        app=create_app(settings,client=self.net)
        await self.client.aclose()
        self.client=httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://gateway')
        self.headers['X-Actor-Token']='test-logistics'
        start=datetime.now(timezone.utc)+timedelta(days=2)
        args=dict(order_id='P-018',start_at=start.isoformat(),end_at=(start+timedelta(hours=1)).isoformat(),
                  expected_version=1,notify=True,reason='Faltan piezas por fisuras')
        self.queue=[call('consultar_pedidos_afectados',{'lot_id':'L-025'}),
                    call('preparar_reprogramacion',args),dict(role='assistant',content='Revisa fecha y aviso.')]
        result=await self.finish(await self.start('Reprograma P-018 y avisa por Telegram'))
        self.assertEqual(result['http_status'],200)
        p=result['response']['proposed_operation']
        self.assertIsNotNone(p)
        with sqlite3.connect(self.db) as c:
            self.assertEqual(c.execute("SELECT version FROM orders WHERE order_id='P-018'").fetchone()[0],1)
        return dict(schema_version='1.0',request_id='req-schedule-confirm',session_id='ses-1',
                    operation_id=p['operation_id'],confirmed=True,idempotency_key='schedule-key')
    async def test_schedule_calendar_telegram_and_repeat(self):
        req=await self.schedule()
        result=(await self.client.post('/internal/confirm',headers=self.headers,json=req)).json()
        self.assertEqual(result['response']['status'],'ok',result)
        self.assertEqual([x['status'] for x in result['response']['effects']],['sent','sent'])
        count=len(self.external_calls)
        retry=(await self.client.post('/internal/confirm',headers=self.headers,json=req)).json()
        self.assertEqual(retry['response']['status'],'ok')
        self.assertEqual(len(self.external_calls),count)
        with sqlite3.connect(self.db) as c:
            row=c.execute("SELECT original_committed_at,scheduled_at,version FROM orders WHERE order_id='P-018'").fetchone()
            self.assertNotEqual(row[0],row[1]);self.assertEqual(row[2],2)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM dispatch_audit').fetchone()[0],1)
    async def test_telegram_unknown_is_never_resent(self):
        req=await self.schedule();self.telegram_timeout=True
        result=(await self.client.post('/internal/confirm',headers=self.headers,json=req)).json()
        self.assertEqual(result['response']['status'],'partial')
        telegram=next(e for e in result['response']['effects'] if e['kind']=='telegram')
        self.assertEqual(telegram['status'],'unknown')
        count=len(self.external_calls)
        result=(await self.client.post('/internal/confirm',headers=self.headers,json=req)).json()
        self.assertEqual(len(self.external_calls),count)
        self.assertEqual(result['response']['status'],'partial')
    async def test_disabled_external_no_message_and_partial_status(self):
        req=await self.schedule(external=False)
        result=(await self.client.post('/internal/confirm',headers=self.headers,json=req)).json()
        self.assertEqual(result['response']['status'],'partial')
        self.assertFalse(self.external_calls)
        self.assertEqual(next(e for e in result['response']['effects'] if e['kind']=='telegram')['status'],'pending')

    async def test_quality_real_producer_snapshot_and_no_inventory_write(self):
        self.queue=[call('analizar_calidad',{'target_type':'lot','target_id':'L-025','stage':'pre_dispatch','start_at':None,'end_at':None}),
                    dict(role='assistant',content='Se inspeccionaron 10 piezas y 2 fueron no conformes: tasa 20%. Asociación no demuestra causalidad.')]
        result=await self.finish(await self.start('Analiza estadísticamente L-025'))
        self.assertEqual(result['http_status'],200,result)
        a=result['response']['analysis']
        self.assertEqual(a['metrics']['denominator'],10);self.assertEqual(a['metrics']['defect_rate'],.2)
        self.assertTrue(a['snapshot_persisted']);self.assertEqual(self.held(),0)
        self.assertIn('NO_COMPARATOR',[w['code'] for w in a['warnings']])
        req=dict(schema_version='1.0',request_id='req-retrieve',analysis_id=a['analysis_id'])
        saved=(await self.client.post('/internal/analysis',headers=self.headers,json=req)).json()
        self.assertEqual(saved['response']['analysis'],a)
        # Change source data: retrieval remains immutable, not recomputed.
        with sqlite3.connect(self.db) as c:c.execute("DELETE FROM inspection_defects WHERE inspection_id IN (SELECT inspection_id FROM inspection_events WHERE outcome='nonconforming')")
        again=(await self.client.post('/internal/analysis',headers=self.headers,json=req)).json()
        self.assertEqual(again['response']['analysis'],a)
        other=(await self.client.post('/internal/analysis',headers={**self.headers,'X-Actor-Token':'test-viewer'},json=req)).json()
        self.assertEqual(other['http_status'],404)
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'app'))
        from views.integrated_analysis import export_snapshot
        from reports.quality_report import csv_quality,excel_quality,pdf_quality
        exported=export_snapshot(a,result['response']['answer'])
        self.assertEqual(exported['metrics'][0]['rate'],.2)
        self.assertIn(a['analysis_id'].encode(),csv_quality(exported))
        self.assertTrue(excel_quality(exported).startswith(b'PK'))
        self.assertTrue(pdf_quality(exported).startswith(b'%PDF'))
        from streamlit.testing.v1 import AppTest
        code="from views.integrated_analysis import mostrar_analisis_integrado\nraw="+repr(a)+"\nmostrar_analisis_integrado(raw,raw['narrative'],'req-render')"
        ui=AppTest.from_string(code,default_timeout=30).run()
        self.assertFalse(ui.exception)
        self.assertEqual(len(ui.get('download_button')),3)



if __name__=='__main__':unittest.main()
