# Contrato v1 ejecutable - entrega de Ismael

Los JSON Schema de requests/respuesta y herramientas se generan desde `infra/gateway/contracts.py` y `infra/gateway/tools.py`:

```bash
python -m contracts.generate
python -m unittest discover -s tests/contracts -v
```

Incluye chat y confirmación estrictos. Request IDs y session IDs son cadenas de hasta 80 caracteres alfanuméricos, guion o guion bajo; UUIDs son válidos. La confirmación admite solo el booleano `true`, no `1` ni texto. El servidor comprueba además identidad, propiedad de propuesta y persistencia.

Identidad de demostración: Streamlit envía `X-Actor-Token` en cabecera a n8n; n8n lo pasa a gateway mediante cabecera, junto con credencial interna propia. El cuerpo del prompt nunca concede permisos. Gateway resuelve actor/rol, los separa de memoria y envía al backend su credencial de servicio y la del actor. No se almacenan tokens en sesiones, resultados o propuestas. Los registros n8n de ejecuciones están deshabilitados en el workflow.

Memoria y consulta de inventario son distintas: actor+session identifican el historial; las herramientas recuperan datos actuales. Repetir una solicitud terminada con el mismo request_id devuelve su resultado anterior. Cambiar el contenido de esa solicitud produce conflicto; un nuevo turno requiere nuevo request_id.

Errores de negocio se devuelven en el mismo envoltorio y HTTP 4xx/5xx. Un error de transporte n8n produce `DEPENDENCY_UNAVAILABLE` con HTTP 503. Reprogramación con efectos externos pendientes tiene `status=partial` y HTTP 200; no equivale a éxito de todos los efectos.

La respuesta puede incluir campos adicionales `operation_result` y `effects` para resultado persistido y estados de Calendar/Telegram. Los consumidores toleran campos adicionales. El contrato del backend es una respuesta de herramienta con `data`; n8n/gateway la adaptan a la respuesta conversacional con `answer`, `evidence` y propuesta.

Las herramientas de consulta nuevas son vistas HTTP del backend; ninguna consulta modifica inventario. `preparar_bloqueo` conserva el contrato de Julián. La nueva propuesta `reprogram_dispatch` identifica un pedido y fechas, no una cantidad de piezas. El consumidor acepta ambos tipos. No existe herramienta de confirmación para el LLM.

`analysis` contiene el productor T17 real cuando se solicita analizar_calidad; en otras consultas es null. Los ejemplos JSON son de contrato y no evidencia de ejecución. La nueva entrada de recuperación se valida con analysis-request.schema.json; POST /webhook/bodega/v1/analysis devuelve el mismo snapshot solo al actor propietario. analysis_id identifica el resultado guardado y source_analysis_id/source_snapshot_id conservan las huellas del productor original.

Los esquemas aceptan fecha/version null en evidencia para fuentes que no tienen ese campo (por ejemplo catálogo de ubicaciones); se muestran como dato no registrado, nunca se inventan.
# Consultas de vistas operativas (adición v1)

POST `/webhook/bodega/v1/query` por red interna n8n, con `X-Actor-Token`.
Entrada en `query-request.schema.json` y ejemplo `examples/query-request.json`.
`query`: inventory u orders requieren lot_id; locations no recibe lote.
La respuesta conserva el envoltorio v1 y añade `query_result` con la respuesta de dominio.
Solo lectura, sin modelo ni llamadas externas. Configuración, límites y pruebas en
[CONSULTAS_VISTAS_V1.md](../../evidencias/ismael/CONSULTAS_VISTAS_V1.md).
