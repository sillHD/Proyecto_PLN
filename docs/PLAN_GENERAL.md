# Plan general de desarrollo - Bodega con trazabilidad

## 1. Propósito y estado
Construir un sistema agéntico para una bodega metalmecánica: consultar y actualizar inventario de piezas terminadas, orientar al personal, coordinar pedidos/despachos y analizar patrones estadísticos de calidad.
Este documento convierte el alcance en una secuencia de trabajo. No acredita funcionalidades terminadas: el repositorio contiene documentación y la implementación está pendiente.
SPEC.md define requisitos y criterios CA; PLAN.md define decisiones técnicas. Este plan organiza su ejecución. Si hay contradicciones, resolverlas y actualizar los documentos antes de programar.

## 2. Problema y resultado esperado
El escenario incluye productos sin ubicación, movimientos no reportados y lotes no conformes que afectan pedidos. Bodega y logística necesitan conocer la situación registrada y actuar con trazabilidad.
El personal debe poder expresar una novedad en lenguaje natural. El agente consulta datos y procedimientos, aclara información, explica el impacto y propone pasos. Las operaciones requieren confirmación y permisos.
No se pretende reemplazar el juicio de calidad ni al supervisor en excepciones. La guía reduce consultas rutinarias mediante instrucciones documentadas.

## 3. Caso conductor
> El lote L-025 tiene fisuras y se iba a usar para el pedido de mañana. ¿Qué hacemos?

Recorrido esperado:
1. Consultar lote, cantidades, condición y ubicación.
2. Identificar pedidos con unidades asignadas, fechas y estados.
3. Recuperar procedimiento vigente de fisuras/no conformidad.
4. Aclarar cantidad afectada y alcance del incidente.
5. Mostrar impacto, evidencia y acciones permitidas.
6. Preparar bloqueo preventivo y, si se solicita, traslado a cuarentena.
7. Consultar existencias alternativas conformes de la misma referencia.
8. Explicar si el pedido puede atenderse o requiere decisión de logística.
9. Tras confirmación, ejecutar solo el alcance autorizado y verificar persistencia.
10. Si corresponde y se solicita, preparar reprogramación y notificación con nueva confirmación.

Ningún resultado del ejemplo se presupone: sale de los datos del escenario. Un lote sin pedidos no exige reprogramar.

## 4. Alcance y límites
Incluye una bodega, catálogo reducido, lotes, cantidades por calidad y ubicación, pedidos, asignaciones, movimientos, despachos, auditoría y procedimientos versionados.
Incluye chat, grounding, memoria por sesión, escritura controlada, guía, Calendar, canal de notificación, gráficos y descargas.
No incluye sensores, detección visual de fisuras, ERP completo, múltiples bodegas, contabilidad, QuickBooks o sincronización editable bidireccional ilimitada.
El sistema conoce la última situación registrada; un movimiento físico no reportado permanece desconocido.

## 5. Equipo y propiedad
| Frente | Responsable principal | Colaboración necesaria |
| --- | --- | --- |
| DB, datos ficticios, reglas y procedimientos | Julián | Ismael acuerda herramientas; Daniela acuerda vistas y métricas |
| Agente, n8n, OpenRouter e integraciones | Ismael | Consume funciones de Julián y contrato de Daniela |
| Streamlit, evidencia, gráficos y exportación | Daniela | Usa datos de Julián y HTTP de Ismael |
| Confirmación de escritura | Los tres | Daniela captura, Ismael coordina y Julián valida/persiste |
| Contratos, integración, documentación y defensa | Los tres | Revisión conjunta y evidencia por responsable |

Guías: [Julián](equipo/JULIAN.md), [Daniela](equipo/DANIELA.md), [Ismael](equipo/ISMAEL.md).
Cada responsable implementa, verifica y explica su parte; no solo entrega un archivo generado por Codex.

## 6. Arquitectura de trabajo
- Streamlit: interfaz, validación inicial, historial visible, gráficos y generación de archivos.
- n8n: webhook, agente, memoria y coordinación de herramientas/persistencia.
- Servicio de dominio: interfaz HTTP tipada con validación autoritativa de identidad, permisos, cantidades, versiones y operaciones.
- DB propia: fuente de verdad persistente con datos ficticios del equipo.
- Procedimientos: fuente versionada de orientación operativa.
- OpenRouter: acceso al DeepSeek económico seleccionado por compatibilidad y pruebas.
- Calendar y mensajería: integraciones vinculadas por identificadores estables.

SQLite con volumen y servicio Python es la propuesta local inicial, pendiente de concretarse en la implementación. No convertir un archivo compartido entre máquinas en arquitectura distribuida.
Excel será inicialmente exportación/proyección. Si se exige edición directa, documentar antes reconciliación y autoridad; no mantener dos fuentes independientes.
Los tres servicios se comunicarán por red interna; URL pública para abrir Streamlit. n8n usará webhook publicado de producción.

## 7. Acuerdos previos para trabajar en paralelo
Antes de código funcional, producir contratos/fixtures compartidos y definir:
- IDs estables, unidad de medida y nombres de campos.
- Cómo se separan cantidad física, bloqueada, reservada utilizable y disponible sin doble descuento.
- Estados de pedidos y transiciones permitidas.
- Roles, acciones y qué aprobación corresponde a cada uno.
- HTTP de conversación, propuesta, confirmación, error y evidencia.
- Identidad autenticada en servidor; session_id no equivale a identidad.
- Fechas con zona America/Bogota en presentación e instantes consistentes en persistencia.
- Operaciones parciales, versiones e idempotencia.
- Fórmulas y denominadores de indicadores.
Las rutas de código descritas en las guías son propuestas; acordarlas antes de crear archivos.

## 8. Fases y puertas de cierre
No hay fecha límite comunicada. Trabajar por hitos, estimar esfuerzo después del contrato y registrar fechas acordadas en TASKS.md.

### F0 - Especificación y contrato (T01)
Todos: revisar reglas, elegir DB y definir esquemas/fixtures. Julián lidera cantidades; Ismael transporte/herramientas; Daniela presentación de propuestas.
Cierre: ejemplos válidos de consulta, propuesta, confirmación, conflicto y error, más matriz de permisos. Los tres pueden desarrollar sin adivinar campos.

### F1 - Datos y núcleo determinista (T02-T05)
Julián implementa esquema, seed ficticio, restauración, consultas, propuestas, bloqueo, auditoría y procedimientos.
En paralelo Daniela construye UI con fixtures; Ismael prepara herramientas con adaptadores de prueba.
Cierre: bloqueo parcial validado, sin negativos, sin pérdida de existencias y con persistencia tras reinicio.

### F2 - Interfaz y agente (T06-T09)
Daniela conecta chat/evidencia/formulario. Ismael integra n8n, memoria, herramientas y modelo con límites.
Cierre: consultas reales a DB, respuesta fundamentada y propuesta coherente; simulaciones identificadas. La aceptación del agente requiere después una prueba real del modelo, no solo fixtures.

### F3 - Primer flujo completo (T07,T10)
Los tres unen consulta, procedimiento, aclaración y bloqueo.
Cierre: misma sesión recuerda; sesión distinta no comparte contexto; sin confirmar no cambia la DB; confirmación válida cambia una vez; rol incorrecto/conflicto se rechazan.

### F4 - Logística e integraciones (T11-T12)
Ismael integra calendario/canal elegidos. Julián persiste estados y asignaciones. Daniela muestra alcance, destinatario y resultados parciales.
Cierre: fecha original preservada, evento actualizado, resultado del aviso verificable y reintentos sin duplicados.

### F5 - Análisis y archivos (T13)
Daniela construye indicadores/gráficos/descargas con consultas de Julián.
Cierre: cálculos coinciden con un fixture conocido; periodo y denominadores visibles; sin inventar valores cuando faltan datos.

### F6 - Entrega y ensayo (T14-T16)
Todos: instalación reproducible, servicios en red interna, workflow publicado, evidencias, dos fichas reutilizables, presentación PDF con fuente.
Cierre: clon limpio ejecutable según README, pruebas documentadas y demo de máximo 10 minutos; presentación de máximo 10 diapositivas.

## 9. Datos de demostración
Julián creará escenarios deterministas, no datos de clientes reales:
- L-025 con asignaciones y afectación parcial.
- Lote sin pedidos relacionados.
- Lote sustituto suficiente de la misma referencia.
- Existencias alternativas insuficientes.
- Lote no conforme, lote pendiente de inspección y ubicación sin asignar.
- Pedido retrasado, reprogramado y despachado a tiempo para métricas.
- Procedimiento ausente y usuario sin permiso para comprobar escalamiento/rechazo.
La fecha «mañana» se resolverá respecto del reloj/zona del escenario; no depender de una fecha estática que caduque.
Restauración explícita solo en DB de demo; las pruebas usan DB aislada.

## 10. Calidad, confirmación y fallos
El modelo no ejecuta SQL libre ni decide permisos. Una propuesta no cambia inventario.
Confirmación identifica operación guardada, actor, alcance, vigencia y versión; si cambia, se revisa de nuevo.
Transacción de inventario y auditoría debe ser consistente. Usar identificador idempotente y no permitir cantidades negativas.
No existe atomicidad automática entre DB, calendario y mensajes. Guardar estado por efecto y reconciliar solo lo pendiente.
La respuesta cruda visible se depura de secretos e información innecesaria; no se expone razonamiento privado del modelo.

## 11. Evaluación y evidencias
SPEC.md contiene CA-01 a CA-18. Cada tarea de TASKS.md debe enlazar evidencia:
- Tipo: fixture, prueba automatizada, prueba manual real o captura.
- Fecha, responsable, configuración sin secretos y comando/pasos.
- Entrada, resultado esperado, resultado observado y estado.
- Límite conocido y siguiente acción cuando falle.
Carpetas sugeridas: evidencias/julian/, evidencias/ismael/, evidencias/daniela/, evidencias/integracion/.
No marcar probado un workflow solo porque el JSON se importa; ejecución, credenciales e integración se verifican por separado.

## 12. Indicadores
Definir unidad de medida comparable por referencia; no sumar unidades incompatibles.
- Inventario por referencia, calidad y ubicación.
- Sin ubicación / existencias físicas del mismo ámbito.
- Tiempo listo menos inicio de preparación.
- Despachos realizados a tiempo / despachos realizados con fecha comprometida original registrada.
- Pedidos reprogramados / pedidos programados en el periodo definido.
Explicar qué fecha selecciona la población. Denominador cero muestra «sin datos», no un porcentaje inventado.

## 13. Consumo y dependencias externas
USD 5 de créditos IA; USD 1 reservado. Limitar tokens, pasos, reintentos y concurrencia; registrar uso.
Pruebas de interfaz y dominio sin modelo. Llamadas reales acotadas en integración; no usar llamadas pagadas por defecto.
Hosting y mensajería se costean aparte. No depender de modelos gratuitos para prometer disponibilidad.
Pendientes: Excel o alternativa aceptada, destinatario de prueba y procedimientos finales. Google Calendar y Telegram ya fueron elegidos; sus credenciales/prueba real están pendientes. Esas decisiones no bloquean el núcleo.

## 14. Colaboración y entrega
Por instrucción de Ismael, trabajar directamente en main y subir cambios verificados allí, sin crear ramas ni PR por defecto. Sincronizar antes de editar, coordinar archivos compartidos y resolver divergencias sin push forzado. Mantener contrato, pruebas y cambios documentados.
Coordinar README, SPEC, PLAN, TASKS y dependencias entre los tres. Cada persona pide a Codex una tarea acotada y revisa el resultado.
La presentación explica problema, costo observado o hipótesis sin cifras inventadas, propuesta, demo, n8n, SDD, controles, evaluación, límites y reparto.

## 15. Extensión aprobada: metalmecánica y análisis estadístico
[Diseño detallado](ANALISIS_ESTADISTICO.md). Crear catálogo ficticio de piezas y registrar referencia/material, proveedor, lote de materia prima, origen de fabricación, proceso/turno cuando existan, inspecciones por etapa y composición de envíos.
El agente interpreta solicitudes sobre lote/producto/envío, aclara procedencia y comparadores, llama analizar_calidad y explica patrones. Python realiza los cálculos y Streamlit genera gráficos/archivos del mismo resultado. La explicación distingue asociación de causalidad y reconoce datos insuficientes.
Ampliar F0-F1 con el contrato y los datos necesarios. Tras T10, ejecutar T17 (Julián: datos y cálculo), T18 (Daniela: visualización/exportación) y T19 (Ismael: herramienta/narrativa). Estas tareas complementan F5 sin retirar Calendar, mensajería o guía operativa.
Agregar a la demo una consulta breve de calidad/procedencia con gráfica y límites; conservar el máximo de diez minutos. Evaluación con CA-15 a CA-18 y escenarios de tasas, muestras, confusión y reinspecciones. No implementar análisis causal automático ni atribuir defectos al proveedor por una simple coincidencia.

## 16. Parámetros de integración
[INTEGRACION_EQUIPO.md](INTEGRACION_EQUIPO.md) fija estructura, rutas, campos, estados, fechas, cantidades, contratos v1, autenticación, configuración y fixtures comunes. Complementa F0 mediante T20: no esperar al final para decidir cómo se conectan las partes.
Julián produce dominio y analítica; Daniela consume y presenta; Ismael coordina agente/transporte. Los tres validan productor-consumidor y mantienen contratos compartidos. Entregar código junto con configuración, fixtures, evidencia y limitaciones, no archivos aislados que requieran reescritura.
Puertas de integración: G0 acuerdos ejecutables, G1 consulta real, G2 bloqueo confirmado, G3 guía/logística y G4 análisis coherente. Rutas y versiones finales se materializan antes de programar dependencias. Cada guía personal contiene checklist de compatibilidad.

## 17. Estado de la integración de Ismael
Consultar [evidencia](../evidencias/ismael/IMPLEMENTACION_V1.md) y [arranque](../n8n/README.md). Hay workflow ejecutado en instancia temporal real, memoria durable, contratos y bloqueo confirmado probado, con proveedor de modelo simulado. La nueva migración 006 y adaptadores implementan reprogramación/Calendar/Telegram, verificadas mediante mocks.
Canales fijados por el usuario: Google Calendar y Telegram. Mantener pendientes pruebas reales de credenciales, Docker y modelo. El núcleo ya puede ser consumido por Streamlit; las vistas operativas generales no se sustituyen por fixtures en modo integrado. La analítica T17 ya se consume por el chat con gráficos y descargas.
