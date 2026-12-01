"""n8n support service. The workflow owns model/tool iteration; this API owns
validated transport, durable memory and budget. It never opens inventory tables.
"""
import hashlib
import json
import os
import re
import math
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from uuid import uuid4
import secrets
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from jsonschema import validate, ValidationError as SchemaError
from pydantic import ValidationError
from .contracts import ChatRequest, ConfirmRequest, RunRequest, AnalysisRequest, QueryRequest, Fault, envelope
from .model import Router
from .store import Store
from .tools import TOOLS
from .external import External, deliver_effects

ROOT=Path(__file__).resolve().parents[2]
DEFAULTS=dict(GATEWAY_DATABASE='/data/integration.sqlite3',DOMAIN_API_URL='http://backend:8000',
 OPENROUTER_BASE_URL='https://openrouter.ai/api/v1',AI_MAX_STEPS='5',AI_MAX_OUTPUT_TOKENS='700',
 AI_BUDGET_USD='5',AI_RESERVE_USD='1',ALLOW_PAID_AI='false',ALLOW_LOCAL_MODEL_STUB='false')

def create_app(settings=None, client=None):
    s={**DEFAULTS,**os.environ,**(settings or {})}
    try:
        assert 1<=int(s['AI_MAX_STEPS'])<=5
        assert 128<=int(s['AI_MAX_OUTPUT_TOKENS'])<=1000
        budget,reserve=float(s['AI_BUDGET_USD']),float(s['AI_RESERVE_USD'])
        assert math.isfinite(budget) and math.isfinite(reserve) and 1<=reserve<budget<=5
    except (AssertionError,ValueError,TypeError):
        raise RuntimeError('Límites de IA inválidos: presupuesto máximo 5 USD, reserva mínima 1 USD, pasos 1..5 y salida 128..1000')
    store=Store(s['GATEWAY_DATABASE'])
    net=client or httpx.AsyncClient(timeout=httpx.Timeout(40,connect=5),follow_redirects=False,trust_env=False)
    router=Router(s,store,net)
    system=(ROOT/'n8n/prompts/system.txt').read_text()
    analysis_schema=json.loads((ROOT/'contracts/v1/analysis.schema.json').read_text())
    @asynccontextmanager
    async def lifespan(app):
        yield
        if client is None: await net.aclose()
    app=FastAPI(title='Bodega - integración n8n',version='1.0.0',lifespan=lifespan)
    app.state.store=store
    def internal(request):
        secret=s.get('GATEWAY_AUTH_TOKEN','')
        if not secret: raise Fault('DEPENDENCY_UNAVAILABLE','Integración sin credencial interna configurada',503)
        if not secrets.compare_digest(request.headers.get('authorization',''),'Bearer '+secret):
            raise Fault('UNAUTHENTICATED','Acceso interno no válido',401)
    def actors():
        try: records=json.loads(s.get('ACTOR_TOKENS_JSON','{}'))
        except (ValueError,TypeError): records={}
        if not isinstance(records,dict) or not records:
            raise Fault('DEPENDENCY_UNAVAILABLE','Registro de identidades no configurado',503)
        return records
    def principal(request):
        token=request.headers.get('x-actor-token','')
        if not token.isascii(): raise Fault('UNAUTHENTICATED','Credencial no válida',401)
        for known,data in actors().items():
            if isinstance(known,str) and token and secrets.compare_digest(token,known):
                if isinstance(data,dict) and isinstance(data.get('actor_id'),str) and data.get('role') in ('quality','logistics','viewer'):
                    return data
        raise Fault('UNAUTHENTICATED','Introduce una credencial de usuario válida',401)
    def actor_headers(actor_id):
        # Resolve raw secret at execution from server registry; never in run memory.
        matches=[token for token,p in actors().items() if isinstance(p,dict) and p.get('actor_id')==actor_id]
        if len(matches)!=1: raise Fault('UNAUTHENTICATED','Identidad revocada o ambigua',401)
        token=s.get('SERVICE_AUTH_TOKEN','')
        if not token: raise Fault('DEPENDENCY_UNAVAILABLE','Backend sin credencial interna',503)
        return {'Authorization':'Bearer '+token,'X-Actor-Token':matches[0]}
    async def domain(path,payload,actor):
        try:
            res=await net.post(s['DOMAIN_API_URL'].rstrip('/')+path,json=payload,headers=actor_headers(actor))
            if res.is_redirect: raise ValueError('Redirect')
            body=res.json()
            if not isinstance(body,dict) or body.get('status') not in ('ok','error'):
                raise ValueError('Contrato')
            if not res.is_success or body.get('status')=='error':
                e=body.get('error') or {}
                raise Fault(e.get('code','DEPENDENCY_UNAVAILABLE'),e.get('message','Error de dominio'),
                            res.status_code if res.status_code>=400 else 503,e.get('retryable',False))
            return body
        except Fault: raise
        except (httpx.HTTPError,ValueError,TypeError):
            raise Fault('DEPENDENCY_UNAVAILABLE','No se pudo consultar el backend; no hubo reintento automático',503,True)
    async def parse(request, cls):
        # Limit payload even with chunked requests.
        raw=await request.body()
        if len(raw)>24000: raise Fault('VALIDATION_ERROR','Solicitud demasiado grande')
        try: return cls.model_validate_json(raw,strict=True)
        except ValidationError:
            f=Fault('VALIDATION_ERROR','Campos o tipos incompatibles con contrato v1')
            try:
                candidate=json.loads(raw).get('request_id')
                if isinstance(candidate,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,80}',candidate):f.request_id=candidate
            except (ValueError,AttributeError):pass
            raise f
    def route_result(fault, rid):
        return {'state':'done','http_status':fault.status,'response':fault.response(getattr(fault,'request_id',rid))}
    async def calltool(run,name,args):
        spec=next((x['function'] for x in TOOLS if x['function']['name']==name),None)
        if not spec: raise Fault('FORBIDDEN','Herramienta no permitida',403)
        try: validate(args,spec['parameters'])
        except SchemaError: raise Fault('VALIDATION_ERROR','Argumentos de herramienta inválidos')
        payload={'schema_version':'1.0',**args}
        if name in ('preparar_bloqueo','preparar_reprogramacion'):
            payload.update(request_id=run['request_id'],session_id=run['session'])
        if name=='preparar_reprogramacion':
            payload['recipient']=s.get('TELEGRAM_CHAT_ID') if args['notify'] else None
        endpoint_name='analisis_calidad' if name=='analizar_calidad' else name
        result=await domain('/v1/tools/'+endpoint_name,payload,run['actor'])
        return result
    @app.get('/health')
    async def health():
        return {'status':'ok','service':'bodega-integration','schema_version':'1.0',
                'paid_ai_enabled':s.get('ALLOW_PAID_AI')=='true'}
    @app.post('/internal/start')
    async def start(request:Request):
        rid='invalid'
        try:
            internal(request)
            req=await parse(request,ChatRequest);rid=req.request_id
            actor=principal(request)
            digest=hashlib.sha256(req.model_dump_json().encode()).hexdigest()
            run=store.start(actor['actor_id'],req,digest,system+'\nRol verificado: '+actor['role']+'\nFecha actual (America/Bogota): '+datetime.now(ZoneInfo('America/Bogota')).isoformat())
            if run['state']=='done': return json.loads(run['document'])['result']
            return dict(run_id=run['run_id'],state='model')
        except Fault as f: return route_result(f,rid)
    @app.post('/internal/model')
    async def model(request:Request):
        run=None;doc=None
        try:
            internal(request);req=await parse(request,RunRequest)
            run=store.claim(req.run_id,'model');doc=json.loads(run['document'])
            if run['state']=='done': return doc['result']
            actor_headers(run['actor'])  # account revocation takes effect on every step
            if doc['step']>=int(s['AI_MAX_STEPS']):
                raise Fault('MODEL_LIMIT','Se alcanzó el límite de pasos. No se ejecutaron cambios.',429)
            doc['step']+=1
            msg=await router.complete(doc['messages'],TOOLS)
            calls=msg.get('tool_calls') or []
            if len(calls)>4: raise Fault('MODEL_LIMIT','Demasiadas herramientas en un turno',429)
            if calls:
                if any(not isinstance(x,dict) or not isinstance(x.get('id'),str) or not isinstance(x.get('function'),dict) for x in calls):
                    raise Fault('INVALID_RESPONSE','Llamada de herramienta inválida',503)
                if len({x['id'] for x in calls})!=len(calls): raise Fault('INVALID_RESPONSE','IDs de herramienta duplicados',503)
                doc['messages'].append(msg)
                store.save(run,doc,'tools')
                return dict(run_id=run['run_id'],state='tools')
            answer=msg.get('content')
            if not isinstance(answer,str) or not answer.strip() or len(answer)>12000:
                raise Fault('INVALID_RESPONSE','Respuesta del modelo incompleta',503)
            if not doc['evidence']:
                answer+='\n\nNo se consultaron registros en este turno; no se verificó información del inventario.'
            if doc['proposal']:
                answer+='\n\nPropuesta pendiente: no se modificó el inventario. Revisa el formulario para confirmar.'
            analysis=doc.get('analysis')
            if analysis:
                analysis['narrative']=answer
                try:validate(analysis,analysis_schema)
                except SchemaError:raise Fault('INVALID_RESPONSE','Contrato de análisis incompatible',503)
                store.save_analysis(run['actor'],run['session'],analysis)
            response=envelope(run['request_id'],answer,evidence=doc['evidence'],proposal=doc['proposal'])
            response['analysis']=analysis
            result=dict(state='done',http_status=200,response=response)
            doc['result']=result;store.save(run,doc,'done')
            return result
        except Fault as f:
            result=route_result(f,run['request_id'] if run else 'invalid')
            if run and doc is not None and run['state']!='done':
                doc['result']=result;store.save(run,doc,'done')
            return result
    @app.post('/internal/tools')
    async def tools(request:Request):
        run=None;doc=None
        try:
            internal(request);req=await parse(request,RunRequest)
            run=store.claim(req.run_id,'tools');doc=json.loads(run['document'])
            if run['state']=='done': return doc['result']
            calls=doc['messages'][-1].get('tool_calls',[])
            for call in calls:
                doc['tool_count']+=1
                if doc['tool_count']>12: raise Fault('MODEL_LIMIT','Límite de herramientas alcanzado',429)
                try:
                    if call.get('type')!='function': raise Fault('FORBIDDEN','Tipo de herramienta no permitido',403)
                    fn=call['function']; args=json.loads(fn['arguments'])
                    output=await calltool(run,fn['name'],args)
                    for record in output.get('evidence',[]):
                        k=(record.get('source'),record.get('record_id'),record.get('version'))
                        doc['evidence']=[r for r in doc['evidence'] if (r.get('source'),r.get('record_id'),r.get('version'))!=k]+[record]
                    if fn['name']=='analizar_calidad':
                        analysis=dict(output['data'])
                        analysis['source_analysis_id']=analysis['analysis_id']
                        analysis['analysis_id']='analysis-'+uuid4().hex
                        analysis['source_snapshot_id']=analysis['snapshot_id']
                        providers={g['key'] for g in analysis['groups'] if g['dimension']=='supplier_id' and g['denominator']>0}
                        if len(providers)<2:
                            analysis['warnings'].append(dict(code='NO_COMPARATOR',message='No hay dos procedencias comparables en este resultado; no permite atribuir diferencias a proveedor.'))
                        if any(0<g['denominator']<10 for g in analysis['groups']):
                            analysis['warnings'].append(dict(code='SMALL_GROUP',message='Algún grupo tiene menos de diez piezas inspeccionadas; comparación exploratoria con cautela.'))
                        analysis['snapshot_id']='sha256:'+hashlib.sha256(json.dumps(analysis,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                        analysis['snapshot_persisted']=True
                        doc['analysis']=analysis
                    if output.get('proposed_operation'):
                        p=output['proposed_operation'];store.issue(run,p,p['type']);doc['proposal']=p
                except (KeyError,ValueError,TypeError):
                    output=dict(status='error',error=dict(code='VALIDATION_ERROR',message='Argumentos de herramienta inválidos'))
                except Fault as f:
                    output=dict(status='error',error=dict(code=f.code,message=f.message))
                if call.get('function',{}).get('name')=='analizar_calidad' and output.get('status')=='ok':
                    raw=doc['analysis']
                    output=dict(status='ok',data={k:raw[k] for k in ('analysis_id','snapshot_id','scope','filters','metrics','groups','series','defect_types','missing','warnings','demo_only')})
                encoded=json.dumps(output,ensure_ascii=False)
                if len(encoded)>20000: raise Fault('CONTEXT_LIMIT','Resultado demasiado grande; acota la consulta')
                doc['messages'].append(dict(role='tool',tool_call_id=call['id'],content=encoded))
            store.save(run,doc,'model')
            return dict(run_id=run['run_id'],state='model')
        except Fault as f:
            result=route_result(f,run['request_id'] if run else 'invalid')
            if run and doc is not None and run['state']!='done':
                doc['result']=result;store.save(run,doc,'done')
            return result
    @app.post('/internal/query')
    async def query(request:Request):
        rid='invalid'
        try:
            internal(request); req=await parse(request,QueryRequest); rid=req.request_id
            actor=principal(request)
            if req.query in ('inventory','orders') and req.lot_id is None:
                raise Fault('VALIDATION_ERROR','Indica el identificador del lote')
            if req.query=='locations' and req.lot_id is not None:
                raise Fault('VALIDATION_ERROR','La consulta de ubicaciones no recibe lote')
            names={'inventory':'consultar_lote','orders':'consultar_pedidos_afectados',
                   'locations':'consultar_ubicaciones'}
            payload={'schema_version':'1.0'}
            if req.lot_id is not None: payload['lot_id']=req.lot_id
            result=await domain('/v1/tools/'+names[req.query],payload,actor['actor_id'])
            response=envelope(rid,'Consulta de solo lectura completada.',
                              evidence=result.get('evidence',[]),query_result=result)
            return dict(state='done',http_status=200,response=response)
        except Fault as f:return route_result(f,rid)

    @app.post('/internal/analysis')
    async def saved_analysis(request:Request):
        rid='invalid'
        try:
            internal(request);req=await parse(request,AnalysisRequest);rid=req.request_id
            actor=principal(request)
            a=store.get_analysis(actor['actor_id'],req.analysis_id)
            response=envelope(rid,a.get('narrative','Análisis almacenado'),evidence=a.get('evidence',[]))
            response['analysis']=a
            return dict(state='done',http_status=200,response=response)
        except Fault as f:return route_result(f,rid)

    @app.post('/internal/confirm')
    async def confirm(request:Request):
        rid='invalid'
        try:
            internal(request);req=await parse(request,ConfirmRequest);rid=req.request_id
            actor=principal(request)
            issued=store.issued(actor['actor_id'],req.session_id,req.operation_id)
            if issued['kind']=='reprogram_dispatch':
                out=await domain('/v1/logistics/'+req.operation_id+'/confirm',req.model_dump(),actor['actor_id'])
                effects=await deliver_effects(domain,actor['actor_id'],req.operation_id,External(s,net))
                partial=any(e['status']!='sent' for e in effects)
                answer='Fecha guardada en el pedido. '+ '; '.join(e['kind']+': '+e['status'] for e in effects)
                result=envelope(rid,answer,evidence=out.get('evidence',[]),operation_result=out,effects=effects)
                result['status']='partial' if partial else 'ok'
                return dict(state='done',http_status=200,response=result)
            if issued['kind']!='block_quantity': raise Fault('NOT_FOUND','Tipo de operación no habilitado',404)
            out=await domain('/v1/operations/'+req.operation_id+'/confirm',req.model_dump(),actor['actor_id'])
            d=out['data']
            answer=(f"Bloqueo registrado. Lote {d['lot_id']}: {d['physical_quantity']} piezas físicas, "
                    f"{d['held_quantity']} retenidas y {d['available_quantity']} disponibles. "
                    f"Movimiento {out['movement_id']}; auditoría {out['audit_id']}.")
            result=envelope(rid,answer,evidence=out.get('evidence',[]),operation_result=out)
            return dict(state='done',http_status=200,response=result)
        except Fault as f: return route_result(f,rid)
    return app

# Lazily initialized by ASGI factory; importing never creates a DB or contacts AI.
def app_factory():
    return create_app()
