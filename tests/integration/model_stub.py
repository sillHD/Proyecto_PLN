"""Scripted tool-calling fixture for local integration tests; NOT an AI model.
No production service imports this module. Run only in isolated smoke tests.
"""
import json
from fastapi import FastAPI,Request
app=FastAPI()
@app.get('/api/v1/models')
async def models():return {'data':[{'id':'deepseek/integration-fixture','supported_parameters':['tools','temperature'],
    'pricing':{'prompt':'0.0000001','completion':'0.0000002'}}]}
@app.get('/api/v1/key')
async def key():return {'data':{'limit_remaining':5}}
@app.post('/api/v1/chat/completions')
async def model(request:Request):
    d=await request.json();messages=d['messages']
    index=max(i for i,m in enumerate(messages) if m['role']=='user')
    current=messages[index:];text=current[0]['content'].lower()
    tool_messages=[m for m in current if m['role']=='tool']
    def call(name,args):
        return dict(role='assistant',content=None,tool_calls=[dict(id='fixture-'+str(len(tool_messages)+1),type='function',
          function=dict(name=name,arguments=json.dumps(args)))])
    if 'analiza' in text and not tool_messages:
        msg=call('analizar_calidad',{'target_type':'lot','target_id':'L-025'})
    elif 'analiza' in text and tool_messages:
        a=json.loads(tool_messages[0]['content'])['data'];m=a['metrics']
        msg=dict(role='assistant',content=f"MODELO SIMULADO: {m['numerator']} no conformes / {m['denominator']} inspeccionadas. Tasa {m['defect_rate']}. No demuestra causalidad.")
    elif 'l-025' not in str(messages).lower():
        msg=dict(role='assistant',content='MODELO SIMULADO: ¿qué lote quieres consultar?')
    elif not tool_messages:msg=call('consultar_lote',{'lot_id':'L-025'})
    elif 'cinco' in text and 'asignad' in text and len(tool_messages)==1:
        msg=call('consultar_procedimiento',{'procedure_id':'PROC-BLOQUEO'})
    elif 'cinco' in text and 'asignad' in text and len(tool_messages)==2:
        lot=json.loads(tool_messages[0]['content'])
        part=next(e for e in lot['evidence'] if e['record_id']=='STK-025-ASIG')
        msg=call('preparar_bloqueo',dict(lot_id='L-025',allocation_id='ALLOC-018-025',source_partition_id='STK-025-ASIG',
            target_location_id='CUAR-01',quantity=5,reason='Fisuras en cinco piezas asignadas (prueba sintética)',
            expected_lot_version=lot['data']['version'],expected_partition_version=part['version']))
    else:
        lot=json.loads(tool_messages[0]['content'])['data']
        msg=dict(role='assistant',content=f"MODELO SIMULADO: L-025 tiene {lot['physical_quantity']} piezas físicas y {lot['held_quantity']} retenidas. Revisa cualquier propuesta pendiente.")
    return {'choices':[{'message':msg,'finish_reason':'stop'}],
            'usage':{'prompt_tokens':100,'completion_tokens':100,'cost':0.00003},'provider':'local-fixture'}
