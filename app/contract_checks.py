"""Preliminary consumer checks; not the shared T20 schema."""
from datetime import datetime

LABELS = {'physical_quantity':'Existencias físicas','conforming_quantity':'Conformes','held_quantity':'Retenidas','assigned_quantity':'Asignadas utilizables','assigned_usable_quantity':'Asignadas utilizables (backend)','free_quantity':'Libres','available_quantity':'Disponibles','replacement_needed':'Reposición necesaria'}
TARGETS = {'lot_id':'Lote','order_id':'Pedido','allocation_id':'Asignación','source_partition_id':'Partición de origen','target_location_id':'Ubicación destino'}

def text(v):
    return isinstance(v,str) and bool(v.strip())

def validate_proposal(p):
    if not isinstance(p,dict) or not all(text(p.get(k)) for k in ('operation_id','type','reason','expires_at')):
        raise ValueError('Propuesta incompleta')
    if not all(isinstance(p.get(k),dict) for k in ('target','before','after','expected_versions')):
        raise ValueError('Propuesta incompatible')
    target_key='order_id' if p['type']=='reprogram_dispatch' else 'lot_id'
    if not text(p['target'].get(target_key)) or not p['expected_versions']:
        raise ValueError('Objetivo o versiones ausentes')
    q=p.get('quantity')
    if p['type']!='reprogram_dispatch' and (type(q) is not int or q<=0 or not text(p.get('unit'))):
        raise ValueError('Cantidad de piezas inválida')
    if datetime.fromisoformat(p['expires_at']).utcoffset() is None:
        raise ValueError('Vigencia sin zona horaria')
    return p

def comparison_rows(p):
    validate_proposal(p)
    if p['type']=='reprogram_dispatch':
        return [{'Indicador':k,'Antes':p['before'].get(k,'Sin datos'),'Después':p['after'].get(k,'Sin datos')} for k in dict.fromkeys([*p['before'],*p['after']])]
    return [{'Indicador':label,'Antes':p['before'].get(k) if p['before'].get(k) is not None else 'Sin datos','Después':p['after'].get(k) if p['after'].get(k) is not None else 'Sin datos'} for k,label in LABELS.items() if k in p['before'] or k in p['after']]

def target_rows(p):
    return [(label,p['target'][k]) for k,label in TARGETS.items() if p['target'].get(k) is not None]

def validate_envelope(data,rid):
    fields={'schema_version','request_id','status','answer','evidence','proposed_operation','analysis','error'}
    if not isinstance(data,dict) or not fields.issubset(data): raise ValueError('Faltan campos v1')
    if data['schema_version']!='1.0' or data['request_id']!=rid or data['status'] not in ('ok','error','partial'): raise ValueError('Contrato incompatible')
    if not isinstance(data['answer'],str) or not isinstance(data['evidence'],list) or not all(isinstance(r,dict) for r in data['evidence']): raise ValueError('Tipos incompatibles')
    e=data['error']
    if e is not None and (not isinstance(e,dict) or not text(e.get('code')) or not text(e.get('message')) or type(e.get('retryable')) is not bool or not isinstance(e.get('details'),dict)): raise ValueError('Error incompatible')
    if data['status']=='error' and (e is None or data['proposed_operation'] is not None): raise ValueError('Error inconsistente')
    if data['status']=='ok' and e is not None: raise ValueError('Éxito inconsistente')
    if data['proposed_operation'] is not None: validate_proposal(data['proposed_operation'])
    if data['analysis'] is not None and not isinstance(data['analysis'],dict): raise ValueError('Análisis incompatible')
    return data
