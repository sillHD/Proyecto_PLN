# PLAN - Arquitectura y decisiones

## Arquitectura propuesta
Streamlit -> HTTP interno -> n8n -> herramientas -> servicio de dominio -> DB propia.
n8n -> OpenRouter -> DeepSeek.
n8n consulta procedimientos versionados y coordina calendario y mensajería.
Streamlit genera gráficos, validaciones de entrada y archivos; n8n razona y coordina persistencia.
El servicio de dominio vuelve a validar permisos, cantidades y confirmaciones. No confiar en decisiones del modelo para garantizar reglas.

## Propuesta técnica para el primer hito
SQLite con volumen persistente y servicio Python por HTTP como opción local de arranque: portable y sin dependencia de datos externos. Registrar esta elección como decisión técnica del equipo al implementar y evaluar requisitos de concurrencia. No conectar archivos SQLite directamente desde varias máquinas.
Excel/hoja de cálculo será exportación o proyección; no una segunda fuente de verdad editable sin protocolo de sincronización.
Los conectores de calendario y mensajes se definen detrás de interfaces. Las simulaciones deben etiquetarse y no contarse como integración real aprobada.

## Entidades
Referencias, lotes, saldos por ubicación/calidad, pedidos, líneas, asignaciones, despachos, movimientos, usuarios/roles, procedimientos/versiones, propuestas, auditoría y entregas externas pendientes.
Definir formalmente las invariantes de cantidades y reservas antes de implementar bloqueos parciales.

## Contrato HTTP v1 propuesto
Entrada de conversación: session_id y message; identidad autenticada fuera del texto del prompt.
Salida: answer, evidence[], proposed_operation opcional, request_id.
Cada evidencia: fuente, identificador, fecha de actualización y datos recuperados necesarios; no exponer cadena de pensamiento ni secretos.
Propuesta: operation_id, tipo, registros, cantidad, motivo, before/after, versión y vencimiento.
Confirmación: operation_id y confirmación explícita desde formulario autenticado. El cliente no define permisos ni sustituye la propuesta guardada.
Errores: código estable, mensaje en español y request_id.
Definir esquemas completos en JSON o modelos tipados antes de unir componentes.

## Herramientas
consultar_lote; consultar_pedidos_afectados; consultar_procedimiento; buscar_lotes_disponibles; preparar_actualizacion.
Cada una documenta propósito, parámetros requeridos, límites y prohibiciones.
La ruta de ejecución confirmada es determinista: comprobar actor, alcance, vigencia, permisos, versión e idempotencia. Los textos de usuario/procedimientos no conceden permisos.

## Memoria e identidad
Session_id estable por conversación y acción para crear sesión nueva. Aislar por usuario y sesión. Historial visual y memoria n8n no son lo mismo. Limitar ventana de contexto; no mezclar memoria con persistencia del inventario.

## Presupuesto
USD 5 iniciales; USD 1 de reserva. Modelo configurable, nunca afirmar cuál es el más barato sin verificar catálogo y pruebas. Costos de alojamiento/mensajería aparte.
Registrar tokens y costo, limitar salida, resultados, pasos, reintentos y concurrencia. Si no hay tarifa o saldo verificable, detener llamadas pagadas en vez de suponer presupuesto ilimitado. Pruebas de UI con fixtures; aceptación agéntica con modelo real cuando existan credenciales.

## Integraciones
DB canónica; Calendar proyección de programación con event_id estable. Mantener fecha comprometida original. Registrar cada paso y reconciliar fallos parciales sin duplicar mensajes o eventos.
No enviar mensajes reales durante desarrollo sin autorización explícita del destinatario y operación. Usar sandbox.

## Riesgos y mitigación
- Alucinaciones: grounding y procedimientos versionados; escalamiento.
- Datos obsoletos: revisión de versión antes de ejecutar.
- Duplicados: clave idempotente y transacciones.
- Concurrencia: validación atómica de cantidades y reserva.
- Fallo externo: estado pendiente verificable y reintento acotado.
- Complejidad: terminar flujo de bloqueo antes de integraciones.

## Entrega
README, SPEC, PLAN, TASKS, AGENTS, skills con dos fichas, n8n/workflow.json, app/app.py, requirements, .env.example, evidencias y presentación PDF con fuente. No generar workflow vacío ni PDF ficticio como entrega terminada.

## Plan de ejecución detallado
Consultar [docs/PLAN_GENERAL.md](docs/PLAN_GENERAL.md) para fases, dependencias y puertas de cierre. Las guías de cada integrante se enlazan desde README.md. Este documento conserva las decisiones técnicas; el plan general organiza el trabajo y no las sustituye.

## Sector metalmecánico y herramienta analítica
Ver [diseño estadístico](docs/ANALISIS_ESTADISTICO.md). Añadir genealogía de materias primas, proveedores ficticios, proceso/turno, inspecciones por etapa, defectos, envíos y composición por lotes.
La herramienta de solo lectura analizar_calidad resuelve ámbito/filtros, consulta datos y ejecuta cálculo Python determinista compartido; n8n recibe métricas, denominadores, advertencias y series. Streamlit renderiza gráficos/exporta desde ese mismo resultado. DeepSeek explica agregados pequeños sin aritmética ni causalidad inventada.
Cada análisis conserva identificador y fecha de corte/versiones para que narrativa, gráficos y archivo coincidan. No mezclar inspecciones repetidas, tipos de unidades ni etapas. Consultar CA-15 a CA-18.
La ampliación conserva el primer hito y el presupuesto; no exige datos externos ni inferencia estadística avanzada.

## Interoperabilidad entre integrantes
Los parámetros comunes se fijan en [INTEGRACION_EQUIPO.md](docs/INTEGRACION_EQUIPO.md). La estructura antes sugerida se concreta allí: backend de Julián, app de Daniela, n8n/infra de Ismael y contracts compartidos. Antes de implementar consumidores incompatibles, cerrar T20 con esquemas/fixtures, runtime, autenticación y prueba de contrato. No duplicar reglas ni cálculos.

## Decisiones implementadas en integración de Ismael
Python 3.11.18 común y requirements.lock. n8n 2.49.9 usa un ciclo explícito de nodos HTTP/IF; no usa el nodo visual AI Agent. El servicio infra/gateway aporta adaptador de modelo, memoria persistente, evidencia y presupuesto, mientras n8n dirige la alternancia modelo-herramientas y coordina la confirmación separada.
DB de dominio y DB de memoria/consumo son archivos/volúmenes diferentes. La nueva migración 006 añade propuestas de reprogramación y outbox, sin editar migraciones previas. El inventario y la fecha original se preservan.
Identidad provisional: X-Actor-Token verificado contra registro de servidor, más credenciales internas distintas. No hay login corporativo ni expiración automática de tokens de demo; requiere revisión T20.
Canales elegidos: Google Calendar y Telegram. Telegram sin idempotencia de cliente exige estado unknown ante resultado incierto y reconciliación manual; no se promete entrega exactamente una vez. Detalle y límites en [n8n/README.md](n8n/README.md).
