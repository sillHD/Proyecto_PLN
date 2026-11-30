"""Resultados sintéticos precomputados; no reemplazan el productor T17."""
from copy import deepcopy
from uuid import uuid4
from datetime import datetime
from zoneinfo import ZoneInfo

PERIOD=('2026-11-01','2026-11-30') # fin exclusivo
CASES={
 'S08': dict(scope='referencia',target_id='REF-BR-01',stage='bodega',comparison='proveedor',groups=[('PR-01',100,4,.04),('PR-02',100,12,.12)],totals=(200,16,.08),defects=[('Fisuras',9),('Rebabas',4),('Corrosión',2),('Dimensional',1)],series=[('2026-11-10',100,6,.06),('2026-11-20',100,10,.10)],warnings=['Comparación descriptiva; proceso y turno pueden confundir la asociación.'],trace=[('L-025','PR-01'),('L-DEMO-02','PR-02')]),
 'S09 lote': dict(scope='lote',target_id='L-025',stage='bodega',comparison='ninguna',groups=[('L-025',4,1,.25)],totals=(4,1,.25),defects=[('Fisuras',1)],series=[],warnings=['Muestra pequeña; no generalizar al lote.','Sin comparador; reinspecciones sin deduplicación verificable excluidas.','No combinar unidades incompatibles.'],trace=[('L-025','Sin datos')]),
 'S09 envío': dict(scope='envio',target_id='E-018',stage='recepcion_envio',comparison='ninguna',groups=[('Recepción',10,2,.2),('Inspección previa',0,0,None)],totals=(10,2,.2),defects=[('Daño registrado',2)],series=[],warnings=['No hay cobertura de inspección previa; no atribuir daños al transporte.','Denominador cero: tasa no disponible.'],trace=[('L-DEMO-03','Sin datos')]),
}

def fetch_fixture(scope,target_id,start,end,stage,comparison):
    for name,c in CASES.items():
        if (scope,target_id,start,end,stage,comparison)==(c['scope'],c['target_id'],*PERIOD,c['stage'],c['comparison']):
            n,k,rate=c['totals']
            return dict(analysis_id='analysis-'+str(uuid4()),snapshot_id='fixture-'+name.replace(' ','-'),generated_at=datetime.now(ZoneInfo('America/Bogota')).isoformat(),scope=scope,target_id=target_id,filters=dict(start=start,end_exclusive=end,stage=stage,comparison=comparison,timezone='America/Bogota'),metrics=[dict(inspected=n,nonconforming=k,rate=rate,unit='piezas')],groups=[dict(group=g,inspected=a,nonconforming=b,rate=r) for g,a,b,r in c['groups']],series=[dict(date=d,inspected=a,nonconforming=b,rate=r) for d,a,b,r in c['series']],defects=[dict(defect=d,count=a,unit='registros de defectos') for d,a in c['defects']],trace=[dict(lot_id=l,supplier=p) for l,p in c['trace']],warnings=deepcopy(c['warnings']),coverage='Cobertura poblacional desconocida; solo registros sintéticos de muestra.',narrative=f'En {target_id}, durante el periodo seleccionado, se registraron {k} unidades no conformes de {n} inspeccionadas. Resultado descriptivo, no causal. Revisar trazabilidad, etapa y cobertura antes de concluir. No se dispone de procedimiento aprobado para esta revisión.',source='fixture provisional '+name,cutoff=None)
    return None
