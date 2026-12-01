"""Restricted OpenRouter tool schemas. Confirmation is deliberately NOT a tool."""
def tool(name, description, props, required=None):
    return dict(type='function',function=dict(name=name,description=description,
      parameters=dict(type='object',properties=props,required=required or list(props),additionalProperties=False)))
S=dict(type='string',minLength=1,maxLength=80)
I=dict(type='integer',minimum=1)
TOOLS=[
 tool('consultar_lote','Consultar cantidades, particiones, ubicaciones y asignaciones reales por lot_id. Solo lectura. No inventar IDs ni cifras.',dict(lot_id=S)),
 tool('consultar_pedidos_afectados','Consultar fechas y estado de pedidos asignados al lote antes de explicar su impacto. Solo lectura.',dict(lot_id=S)),
 tool('buscar_lotes_disponibles','Consultar alternativas conformes y libres de la MISMA referencia. Solo lectura; no reasigna ni autoriza sustitución.',dict(reference_id=S)),
 tool('consultar_ubicaciones','Listar ubicaciones de cuarentena activas para preparar un bloqueo. Solo lectura; no inventar destinos.',{}),
 tool('consultar_procedimiento','Recuperar un procedimiento vigente con pasos, roles y versión. IDs disponibles: PROC-FISURAS, PROC-BLOQUEO, PROC-CUARENTENA, PROC-SUSTITUTOS, PROC-ESCALAMIENTO, PROC-LIBERACION. Si no existe, escalar; nunca inventar reglas.',dict(procedure_id=S)),
 tool('preparar_bloqueo','Preparar propuesta, NO ejecutarla. Solo tras cantidad y alcance explícitos del usuario, lectura ACTUAL del lote y procedimiento. Requiere rol quality. No existe herramienta para confirmar. No usar ante cantidad ambigua ni para unidades libres en esta versión.',dict(lot_id=S,allocation_id=S,source_partition_id=S,target_location_id=S,quantity=I,
      reason=dict(type='string',minLength=3,maxLength=500),expected_lot_version=I,expected_partition_version=I)),
]

TOOLS.append(tool('preparar_reprogramacion',
 'Preparar, NO ejecutar, una nueva fecha de despacho solicitada explícitamente por logística. Consultar pedido antes. Fechas ISO8601 con zona, futura y fin posterior. notify indica si el usuario solicita aviso por Telegram al destinatario configurado. No inventar fecha, duración ni avisos.',
 dict(order_id=S,start_at=dict(type='string'),end_at=dict(type='string'),reason=dict(type='string',minLength=3,maxLength=500),
      expected_version=I,notify=dict(type='boolean'))))

TOOLS.append(tool('analizar_calidad',
 'Calcular estadísticas REALES de la DB con código, solo lectura de inventario. Ámbitos lot, reference, supplier, fabrication, shipment. Aclarar procedencia y período/etapa. Si no se dan fechas, declarar todo el historial. No inventar cifras, causalidad ni comparadores; transmitir todas las advertencias.',
 dict(target_type=dict(type='string',enum=['lot','reference','supplier','fabrication','shipment']),target_id=S,
      stage=dict(type='string',enum=['incoming','in_process','pre_dispatch','post_dispatch']),
      start_at=dict(type=['string','null']),
      end_at=dict(type=['string','null'])),
      required=['target_type','target_id','stage','start_at','end_at']))