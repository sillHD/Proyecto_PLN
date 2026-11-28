# SPEC - Bodega con trazabilidad

## Problema
Las ubicaciones y movimientos no siempre se registran oportunamente. Los productos no conformes pueden confundirse con disponibles. Las novedades afectan pedidos y despachos y requieren orientación operativa.

## Objetivo
Implementar un asistente que interprete reportes, consulte datos y procedimientos, pida aclaraciones y prepare acciones verificables con confirmación.

## Alcance aprobado
Una bodega, catálogo reducido, lotes, cantidades, ubicaciones, condición de calidad, pedidos, asignaciones, movimientos, despachos, procedimientos versionados e historial. Calendario, notificaciones, gráficos y reportes se integran después del núcleo.

## Historias
- HU-01 Bodega consulta ubicación, cantidades, calidad y fecha de actualización.
- HU-02 Bodega reporta una afectación parcial o total y revisa un bloqueo antes de confirmarlo.
- HU-03 Calidad registra evaluaciones; solo roles autorizados liberan cantidades bloqueadas.
- HU-04 Logística consulta pedidos afectados y existencias sustitutas antes de decidir.
- HU-05 Logística confirma una reprogramación y el aviso a un destinatario visible.
- HU-06 Un operario recibe pasos fundamentados en un procedimiento vigente sin consultar al supervisor por cada caso habitual.
- HU-07 Supervisor consulta indicadores e historial.

## Reglas
Calidad y logística son dimensiones independientes. Bloquear no elimina existencias físicas. Un bloqueo parcial distingue cantidades afectadas y restantes. Un procedimiento de sustitución no permite cambiar referencia sin autorización. La disponibilidad excluye cantidades bloqueadas o comprometidas sin contarlas dos veces. La afectación de asignaciones debe ser explícita y consistente.
Los datos ficticios y procedimientos de demostración deben identificarse; no presentarlos como reglas de una empresa real.
Las excepciones se escalan. El agente no detecta fisuras físicamente ni conoce movimientos no registrados.

## Aceptación
- CA-01 Una consulta presenta identificadores, datos recuperados y fecha de actualización; coincide con la DB.
- CA-02 Una sesión conserva referencias previas; una sesión nueva no accede al contexto anterior.
- CA-03 Sin confirmación no se modifica ningún registro; una confirmación válida guarda una sola vez y persiste tras reinicio.
- CA-04 Ante lote o cantidad ambiguos, solicita aclaración sin modificar datos.
- CA-05 Permisos verificados en servidor; una liberación no autorizada se rechaza.
- CA-06 Bloqueo parcial conserva cantidades físicas y actualiza disponibilidad e impacto en pedidos consistentemente.
- CA-07 La guía identifica procedimiento y versión; sin regla aplicable escala, sin inventar instrucciones.
- CA-08 Cada cambio conserva actor, motivo, fecha y valores anteriores y nuevos.
- CA-09 Datos modificados después de preparar la propuesta obligan a revisar y confirmar otra vez.
- CA-10 Reprogramación conserva fecha original, actualiza agenda y registra por separado resultado de notificación. Reintentos no duplican.
- CA-11 Gráficos y exportaciones coinciden con consultas y fórmulas documentadas.
- CA-12 n8n usa endpoint de producción, memoria por sesión y modelo con temperatura cero; Streamlit accede por URL interna.
- CA-13 Errores y estados vacíos/cargando se muestran en español. Evidencia cruda visible, sin secretos.
- CA-14 Consumo de IA registrado, pasos/reintentos limitados y presupuesto protegido antes de llamadas.

## Indicadores
Unidades por referencia/calidad/ubicación; inventario sin ubicación; tiempo de preparación; despachos a tiempo respecto de fecha comprometida original; pedidos reprogramados. Documentar denominadores, fechas, unidades y tratamiento de datos faltantes.

## Fuera del alcance inicial
Múltiples bodegas, sensores, diagnóstico automático de calidad, ERP, QuickBooks, cambios directos bidireccionales desde calendario y un sistema de entregas no registrado.

## Decisiones pendientes
Excel específicamente o alternativa aceptada; proveedor de Calendar; SMS o WhatsApp y destinatarios; procedimientos definitivos del escenario. No inventar aprobación para estas decisiones.
