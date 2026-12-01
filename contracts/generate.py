"""Generate shared executable schemas from runtime models; no network."""
import json
from pathlib import Path
from infra.gateway.contracts import ChatRequest,ConfirmRequest,AnalysisRequest,QueryRequest
from infra.gateway.tools import TOOLS
ROOT=Path(__file__).parent/'v1'

def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')

S={'type':'string','minLength':1}
OBJECT={'type':'object'}
error={'type':'object','required':['code','message','retryable','details'],'properties':{
    'code':S,'message':S,'retryable':{'type':'boolean'},'details':OBJECT},'additionalProperties':False}
proposal={'type':'object','required':['operation_id','type','target','reason','before','after','expected_versions','expires_at'],
    'properties':{'operation_id':S,'type':{'enum':['block_quantity','reprogram_dispatch']},'target':OBJECT,
      'reason':S,'before':OBJECT,'after':OBJECT,'expected_versions':OBJECT,'expires_at':{'type':'string','format':'date-time'},
      'quantity':{'type':'integer','minimum':1},'unit':S},
    'allOf':[{'if':{'properties':{'type':{'const':'block_quantity'}}},'then':{'required':['quantity','unit'],
      'properties':{'target':{'required':['lot_id','allocation_id','source_partition_id','target_location_id']}}}},
      {'if':{'properties':{'type':{'const':'reprogram_dispatch'}}},'then':{'properties':{
        'target':{'required':['order_id']},'after':{'required':['scheduled_at','end_at','notification_recipient','notification_text']}}}}]}
analysis_schema={'type':'object','required':['analysis_id','snapshot_id','generated_at','scope','target_id','filters','metrics','groups','series','defect_types','warnings','snapshot_persisted','demo_only'],
 'properties':{'analysis_id':S,'snapshot_id':S,'generated_at':{'type':'string','format':'date-time'},
 'scope':{'type':'object','required':['target_type','target_id'],'properties':{'target_type':{'enum':['lot','reference','supplier','fabrication','shipment']},'target_id':S}},
 'target_id':S,'filters':OBJECT,
 'metrics':{'type':'object','required':['numerator','denominator','defect_rate','unit'],'properties':{
    'numerator':{'type':'integer','minimum':0},'denominator':{'type':'integer','minimum':0},
    'defect_rate':{'type':['number','null'],'minimum':0,'maximum':1},'unit':{'const':'piece'}}},
 'groups':{'type':'array','items':{'type':'object','required':['dimension','key','numerator','denominator','rate']}},
 'series':{'type':'array'},'defect_types':{'type':'array'},
 'warnings':{'type':'array','items':{'type':'object','required':['code','message'],'properties':{'code':S,'message':S}}},
 'snapshot_persisted':{'const':True},'demo_only':{'const':True}}}
response={'$schema':'https://json-schema.org/draft/2020-12/schema','type':'object',
 'required':['schema_version','request_id','status','answer','evidence','proposed_operation','analysis','error'],
 'properties':{'schema_version':{'const':'1.0'},'request_id':S,'status':{'enum':['ok','error','partial']},
  'answer':{'type':'string'},'evidence':{'type':'array','items':{'type':'object','required':['source','record_id','updated_at','version','data']}},
  'proposed_operation':{'anyOf':[{'type':'null'},proposal]},'analysis':{'anyOf':[{'type':'null'},analysis_schema]},'error':{'anyOf':[{'type':'null'},error]}},
 'allOf':[{'if':{'properties':{'status':{'const':'error'}}},'then':{'properties':{'error':error,'proposed_operation':{'type':'null'}}}},
          {'if':{'properties':{'status':{'const':'ok'}}},'then':{'properties':{'error':{'type':'null'}}}}]}
write(ROOT/'chat.schema.json',ChatRequest.model_json_schema())
write(ROOT/'confirm.schema.json',ConfirmRequest.model_json_schema())
write(ROOT/'analysis-request.schema.json',AnalysisRequest.model_json_schema())
write(ROOT/'query-request.schema.json',QueryRequest.model_json_schema())
write(ROOT/'response.schema.json',response)
write(ROOT/'analysis.schema.json',analysis_schema)
write(ROOT/'tools.json',TOOLS)
for name,data in {
 'query-request':dict(schema_version='1.0',request_id='req-query-demo-001',query='inventory',lot_id='L-025'),
 'chat-request':dict(schema_version='1.0',request_id='req-demo-001',session_id='ses-demo-001',message='Consulta L-025'),
 'chat-response':dict(schema_version='1.0',request_id='req-demo-001',status='ok',answer='Ejemplo de contrato, no resultado ejecutado.',
     evidence=[],proposed_operation=None,analysis=None,error=None),
 'confirm-request':dict(schema_version='1.0',request_id='req-demo-002',session_id='ses-demo-001',operation_id='op-demo-001',confirmed=True,idempotency_key='confirm-demo-001')
}.items():write(ROOT/'examples'/(name+'.json'),data)
