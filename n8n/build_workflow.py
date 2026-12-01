"""Generate a native n8n workflow; no packages/community nodes or hidden code."""
import json
from pathlib import Path
from uuid import uuid5,NAMESPACE_URL

def node(name,typ,parameters,pos,version):
 return dict(id=str(uuid5(NAMESPACE_URL,'bodega/'+name)),name=name,type='n8n-nodes-base.'+typ,
             typeVersion=version,position=pos,parameters=parameters)
def http(name,path,body,pos,actor=None):
 h=[dict(name='Authorization',value='={{ "Bearer " + $env.GATEWAY_AUTH_TOKEN }}')]
 if actor: h.append(dict(name='X-Actor-Token',value='={{ $("'+actor+'").first().json.headers["x-actor-token"] || "" }}'))
 n = node(name,'httpRequest',dict(method='POST',url='={{ $env.GATEWAY_URL + "'+path+'" }}',
  sendHeaders=True,headerParameters=dict(parameters=h),sendBody=True,specifyBody='json',jsonBody=body,
  options=dict(timeout=90000)),pos,4.2)
 n['onError']='continueRegularOutput'
 return n
def branch(name,state,pos):
 return node(name,'if',dict(conditions=dict(options=dict(caseSensitive=True,leftValue='',typeValidation='strict',version=2),
  conditions=[dict(id='state',leftValue='={{ $json.state }}',rightValue=state,
                   operator=dict(type='string',operation='equals'))],combinator='and'),options={}),pos,2.2)
def reply(name,pos):
 trigger='Entrada consulta' if 'consulta' in name else 'Entrada analisis' if 'analisis' in name else 'Entrada confirmacion' if 'confirmacion' in name else 'Entrada chat'
 body='={{ $json.response || {schema_version: "1.0", request_id: $("'+trigger+'").first().json.body.request_id || "invalid", status: "error", answer: "Servicio de integración no disponible; no se reintentó la operación.", evidence: [], proposed_operation: null, analysis: null, error: {code: "DEPENDENCY_UNAVAILABLE", message: "Servicio de integración no disponible", retryable: true, details: {} } } }}'
 return node(name,'respondToWebhook',dict(respondWith='json',responseBody=body,
  options=dict(responseCode='={{ $json.http_status || 503 }}')),pos,1.4)
nodes=[
 node('Entrada chat','webhook',dict(httpMethod='POST',path='bodega/v1/chat',responseMode='responseNode',options={}),[0,0],2),
 http('Validar y recuperar memoria','/internal/start','={{ $("Entrada chat").first().json.body }}',[220,0],'Entrada chat'),
 branch('Entrada finalizada','model',[440,0]),
 http('Razonar con modelo','/internal/model','={{ {run_id: $json.run_id} }}',[660,100]),
 branch('Solicita herramientas','tools',[880,100]),
 http('Ejecutar herramientas permitidas','/internal/tools','={{ {run_id: $json.run_id} }}',[1100,230]),
 branch('Continuar ciclo','model',[1320,230]),
 reply('Respuesta chat',[1320,-50]),
 node('Entrada confirmacion','webhook',dict(httpMethod='POST',path='bodega/v1/confirm',responseMode='responseNode',options={}),[0,500],2),
 http('Confirmar fuera del modelo','/internal/confirm','={{ $("Entrada confirmacion").first().json.body }}',[300,500],'Entrada confirmacion'),
 reply('Respuesta confirmacion',[600,500]),
 node('Entrada analisis','webhook',dict(httpMethod='POST',path='bodega/v1/analysis',responseMode='responseNode',options={}),[0,750],2),
 http('Recuperar snapshot','/internal/analysis','={{ $("Entrada analisis").first().json.body }}',[300,750],'Entrada analisis'),
 reply('Respuesta analisis',[600,750]),
 node('Entrada consulta','webhook',dict(httpMethod='POST',path='bodega/v1/query',responseMode='responseNode',options={}),[0,1000],2),
 http('Consultar vista sin modelo','/internal/query','={{ $("Entrada consulta").first().json.body }}',[300,1000],'Entrada consulta'),
 reply('Respuesta consulta',[600,1000])]
# Stable webhook ids required for production registration.
for n in nodes:
 if n['type'].endswith('.webhook'):n['webhookId']=n['id']
connections={}
def connect(src,*outputs):
 connections[src]={'main':[[dict(node=d,type='main',index=0) for d in out] for out in outputs]}
connect('Entrada chat',['Validar y recuperar memoria'])
connect('Validar y recuperar memoria',['Entrada finalizada'])
connect('Entrada finalizada',['Razonar con modelo'],['Respuesta chat'])
connect('Razonar con modelo',['Solicita herramientas'])
connect('Solicita herramientas',['Ejecutar herramientas permitidas'],['Respuesta chat'])
connect('Ejecutar herramientas permitidas',['Continuar ciclo'])
connect('Continuar ciclo',['Razonar con modelo'],['Respuesta chat'])
connect('Entrada confirmacion',['Confirmar fuera del modelo'])
connect('Confirmar fuera del modelo',['Respuesta confirmacion'])
connect('Entrada analisis',['Recuperar snapshot'])
connect('Recuperar snapshot',['Respuesta analisis'])
connect('Entrada consulta',['Consultar vista sin modelo'])
connect('Consultar vista sin modelo',['Respuesta consulta'])
workflow=dict(id='BodegaTrazabilidadV1',name='Bodega - agente con herramientas y confirmacion v1',active=False,
 nodes=nodes,connections=connections,settings=dict(executionOrder='v1',executionTimeout=240,
 saveExecutionProgress=False,saveDataErrorExecution='none',saveDataSuccessExecution='none',saveManualExecutions=False),
 pinData={})
Path(__file__).with_name('workflow.json').write_text(json.dumps(workflow,ensure_ascii=False,indent=2)+'\n')
