# Bodega con trazabilidad

Proyecto final de PLN de Julián, Daniela e Ismael.

Asistente agéntico para el sector metalmecánico: consulta y actualización de inventario de piezas terminadas, guía operativa, coordinación de pedidos/despachos y análisis estadístico de calidad por lote, referencia o envío.

## Estado para la presentación — 2 de diciembre de 2026
Código funcional congelado en **c9dc3b4**. En Codespaces se verificaron agente real, bloqueo confirmado, persistencia, vistas por n8n, análisis y exportaciones; Calendar y Telegram reales se comprobaron con recuperación manual de un fallo OAuth. No implica aceptación industrial ni disponibilidad garantizada.
- [Condiciones de congelación y límites](docs/CONGELACION_DEMO.md).
- [Evidencia final de usuario y exportaciones](evidencias/ismael/ACEPTACION_PREDEMO_2026-12-02.md).
- [Guion de demostración](docs/GUION_DEMO_10_MIN.md).
- [Borrador de contenido de presentación](docs/CONTENIDO_PRESENTACION.md); PDF y archivo de diapositivas aún pendientes.

## Estado histórico de implementación
Hay backend SQLite con migraciones y operaciones confirmadas, interfaz Streamlit, contratos v1 y workflow n8n. Se verificó el recorrido con n8n real y modelo simulado; DeepSeek, Google Calendar y Telegram reales requieren credenciales y prueba autorizada. No hay despliegue público activo.

## Caso central
> El lote L-025 tiene fisuras y se iba a usar para el pedido de mañana. ¿Qué hacemos?

El agente consulta inventario, asignaciones, pedidos y procedimientos; aclara la cantidad afectada; explica el impacto y prepara acciones sujetas a permisos y confirmación.

## Equipo
- Julián: base de datos propia, reglas, procedimientos y pruebas de consistencia.
- Ismael: n8n, DeepSeek mediante OpenRouter, memoria, herramientas e integraciones.
- Daniela: Streamlit, confirmación, evidencia, gráficos, descargas y evaluación integral.

## Restricciones acordadas
- Datos ficticios propios del equipo, persistentes y restaurables; no depender de datos de empresas externas.
- Streamlit y n8n en el mismo entorno, con llamadas por red interna al webhook de producción.
- Modelo DeepSeek económico compatible con herramientas y temperatura cero. Presupuesto total de IA: USD 5; reservar USD 1 para demostración.
- Escrituras y envíos con confirmación explícita, autorización e historial.
- La IA orienta según procedimientos; las excepciones y autorizaciones especiales se escalan.

## Próximo paso
Leer SPEC.md, PLAN.md, TASKS.md y AGENTS.md. Ejecutar el encargo de CODEX_START.md para construir el primer flujo completo.

Arranque e integración: [guía de Ismael](n8n/README.md). Comandos de pruebas verificados allí; Docker Compose queda por ejecutar en un equipo con Docker.

## Plan general y guías del equipo
- [Plan general de desarrollo](docs/PLAN_GENERAL.md): fases, arquitectura, dependencias, escenarios y criterios de cierre.
- [Guía de Julián](docs/equipo/JULIAN.md): datos propios, dominio, permisos, procedimientos y persistencia.
- [Guía de Daniela](docs/equipo/DANIELA.md): Streamlit, confirmación, evidencia, indicadores y reportes.
- [Guía de Ismael](docs/equipo/ISMAEL.md): n8n, DeepSeek/OpenRouter, memoria, herramientas y conexiones.

Las guías describen trabajo asignado y pendiente; no constituyen evidencia de implementación. Para el primer hito, trabajar juntos hasta completar el caso L-025 antes de ampliar las integraciones.

## Contexto metalmecánico y análisis estadístico
El catálogo de demo incluirá piezas metalmecánicas ficticias (bridas, ejes y soportes) con trazabilidad de materia prima, proveedor, proceso e inspecciones. Los datos seguirán siendo propios y sintéticos.
El agente podrá atender «Analiza el lote L-025: ¿la no conformidad se relaciona con su procedencia?». Consultará históricos comparables, ejecutará una herramienta estadística de solo lectura y explicará resultados con gráficos en Streamlit.
Consulta [el alcance analítico](docs/ANALISIS_ESTADISTICO.md): datos requeridos, método descriptivo, límites, pruebas y reparto. Una asociación observada no demuestra causalidad; muestras insuficientes o falta de comparadores se declaran.
El productor estadístico T17 de Julián está conectado a la herramienta T19: cálculos reales de la DB, snapshots persistidos y gráficos/descargas en el chat integrado. La narrativa del modelo se probó con proveedor simulado; DeepSeek real sigue pendiente. Las vistas de fixtures no se presentan como resultados del backend.

## Acuerdos para unir el trabajo
Leer [INTEGRACION_EQUIPO.md](docs/INTEGRACION_EQUIPO.md): carpetas responsables, contrato v1, identidad, configuración, fixtures, pruebas y entregas. Las tres guías incluyen una lista específica de compatibilidad. T20 concreta los esquemas ejecutables y el entorno antes de unir módulos.

## Entrega de integración de Ismael
- [Arranque, credenciales e integraciones](n8n/README.md).
- [Contratos v1 ejecutables](contracts/v1/README.md).
- [Workflow n8n](n8n/workflow.json), con ciclo modelo-herramientas y confirmación separada.
- [Evidencia y límites](evidencias/ismael/IMPLEMENTACION_V1.md).

Google Calendar y Telegram son los canales elegidos. IA pagada y escrituras externas están deshabilitadas por defecto. Python común 3.11.18 y dependencias en requirements.lock. No introducir la clave OpenRouter en el chat de la aplicación.

## Documentación de la interfaz y evidencias

- [Documentación de Daniela](evidencias/daniela/README.md).
- [Manual de usuario de Bodega IA](evidencias/daniela/MANUAL_USUARIO_STREAMLIT.md).
- [Anexo de evidencias visuales](evidencias/daniela/ANEXO_EVIDENCIAS_VISUALES.md).
- [Capturas de Streamlit](evidencias/daniela/capturas_pre_demo/).

Las evidencias corresponden a pruebas documentadas
durante el desarrollo. Consultar las condiciones de
congelación para conocer los límites de la versión
destinada a la presentación.
