# Instrucciones para Codex

## Contexto
Leer README.md, SPEC.md, PLAN.md y TASKS.md antes de modificar el proyecto.
Proyecto del equipo Julián, Daniela e Ismael. Datos propios ficticios; no utilizar datos personales reales ni copiar el antiguo proyecto HVAC como si fuera la nueva implementación.

## Estado y ejecución
Solo existe documentación inicial. No hay aún comandos de ejecución validados, aplicación, DB o despliegue. Al implementarlos, actualizar README y este archivo con comandos realmente ejecutados.
Comprobar git status antes de trabajar; preservar cambios ajenos.

## Reglas
- Seguir SDD y vincular tareas con criterios de aceptación y evidencia.
- Primer hito: caso L-025 completo. No ampliar alcance antes de que funcione.
- Streamlit es interfaz, validación, gráficos y archivos. n8n contiene agente, memoria y coordinación.
- Revalidar permisos y reglas en servidor. No confiar en el modelo ni en un rol enviado por el cliente.
- Escritura solo tras confirmación ligada a propuesta guardada, identidad, versión y vencimiento.
- Auditar cambios, usar idempotencia y verificar persistencia.
- Separar calidad, logística y disponibilidad; no destruir existencias al bloquear.
- Consultar procedimientos vigentes, citar versión y escalar excepciones.
- No exponer secretos, trazas de razonamiento privado ni datos innecesarios en evidencia.
- Sin credenciales: usar simulaciones explícitas; no presentar llamadas o despliegues como probados.
- No hacer llamadas pagadas ni enviar notificaciones reales por defecto. Presupuesto USD 5 con USD 1 reservado.
- Verificar documentación oficial vigente antes de seleccionar dependencias, nodos n8n o modelo.
- No resetear datos salvo invocación explícita del comando de restauración; aislar datos de pruebas.
- Validar contratos con fixtures compartidos para permitir trabajo independiente del equipo.
- No publicar credenciales. .env.example solo con nombres y valores de ejemplo.
- No crear archivos de relleno que aparenten entregables funcionales.

## Pruebas esperadas
Consultas con evidencia, memoria aislada, confirmación y rechazo sin confirmación, permisos, bloqueo parcial, concurrencia/versiones, idempotencia, persistencia tras reinicio, guía/escalamiento y fallos parciales externos.
Registrar qué se probó realmente y qué sigue pendiente.

## Guías detalladas del equipo
Leer docs/PLAN_GENERAL.md y la guía aplicable en docs/equipo/JULIAN.md, DANIELA.md o ISMAEL.md antes de trabajar en ese frente. Las rutas sugeridas son propuestas, no componentes ya implementados. Acordar contratos antes de desarrollar los tres frentes; no añadir delegación automática ni suponer que un integrante cubre todas las pruebas.

## Rama de trabajo acordada
Por instrucción explícita de Ismael, trabajar directamente en main y subir allí los cambios verificados. No crear ramas ni PR por defecto. Sincronizar antes de modificar, preservar cambios ajenos y no usar push forzado para resolver divergencias.

## Dominio metalmecánico y análisis estadístico
El producto se dirige al sector metalmecánico. Leer docs/ANALISIS_ESTADISTICO.md antes de modificar datos, herramientas o reportes analíticos.
Distinguir procedencia de materia prima y fabricación, inspecciones/defectos, pedidos/despachos/envíos y composición por lotes. Los datos y procedimientos siguen siendo sintéticos del equipo.
Calcular métricas con código determinista; DeepSeek solo interpreta intención y explica los resultados de herramientas. Mantener numeradores, denominadores, etapa, cobertura, deduplicación y fecha de corte.
No inventar tolerancias, normas, causas raíz o significancia. Explicar asociaciones y límites; sin comparadores o datos suficientes, indicar insuficiencia. Un patrón sintético no demuestra un fenómeno industrial real.
Análisis es solo lectura y no bloquea productos ni envía notificaciones. Mantener presupuesto y primer hito. Criterios CA-15 a CA-18 y tareas T17 a T19.

## Integración obligatoria
Antes de implementar, leer docs/INTEGRACION_EQUIPO.md y la sección de compatibilidad de la guía personal. Usar un contrato v1 compartido, no variantes locales. T20 debe materializar esquemas, fixtures, autenticación y entorno reproducible; los ejemplos del acuerdo aún no acreditan servicios operativos. Respetar propiedad de carpetas, coordinar archivos compartidos y comprobar productor/consumidor reales. No asumir que session_id o role libre autentican a alguien.
