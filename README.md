# Bodega con trazabilidad

Proyecto final de PLN de Julián, Daniela e Ismael.

Asistente agéntico para consultar y actualizar inventario de producto terminado, orientar al personal con procedimientos aprobados y coordinar pedidos y despachos.

## Estado
Repositorio inicializado. La documentación de arranque define el alcance; la aplicación, base de datos, workflow y conexiones externas aún deben implementarse y verificarse. No hay despliegue activo.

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

Las instrucciones de ejecución se documentarán con comandos comprobados cuando exista la implementación.

## Plan general y guías del equipo
- [Plan general de desarrollo](docs/PLAN_GENERAL.md): fases, arquitectura, dependencias, escenarios y criterios de cierre.
- [Guía de Julián](docs/equipo/JULIAN.md): datos propios, dominio, permisos, procedimientos y persistencia.
- [Guía de Daniela](docs/equipo/DANIELA.md): Streamlit, confirmación, evidencia, indicadores y reportes.
- [Guía de Ismael](docs/equipo/ISMAEL.md): n8n, DeepSeek/OpenRouter, memoria, herramientas y conexiones.

Las guías describen trabajo asignado y pendiente; no constituyen evidencia de implementación. Para el primer hito, trabajar juntos hasta completar el caso L-025 antes de ampliar las integraciones.
