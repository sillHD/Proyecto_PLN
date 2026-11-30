# Guía de trabajo - Daniela
## 1. Tu responsabilidad
Construir la interfaz Streamlit para que el usuario consulte, comprenda evidencia, revise cambios y confirme sin ambigüedad. Implementar gráficos y archivos; coordinar evaluación integral sin asumir todas las pruebas del equipo.
Tareas: T01, T06-T07, T10, T13 y colaboración T14-T16.
Leer [plan general](../PLAN_GENERAL.md), [SPEC](../../SPEC.md), [PLAN](../../PLAN.md) y [TASKS](../../TASKS.md).
Estado: pendiente de implementación.

## 2. Entregables
- app/app.py con módulos pequeños de cliente HTTP, estado, vistas, gráficos y reportes.
- requirements.txt y .env.example sin secretos; dependencias verificadas.
- Chat, nueva sesión, evidencia y confirmación.
- Vistas de inventario, pedidos y resultados de logística.
- Indicadores y descargas PDF/CSV/Excel según alcance acordado.
- Fixtures de UI compartidos y evaluación.
- Evidencias en evidencias/daniela/ y evidencias/integracion/.
Estructura existente: app/client.py, app/views/ y app/reports/. Conservarla al integrar.

## 3. Paso 1 - Prototipo con contrato
Con Ismael acuerda request de conversación y response con answer/evidence/proposed_operation/request_id.
Con Julián acuerda campos, estados, unidades y agregados. Construye fixtures de:
- Consulta satisfactoria.
- Sin resultados.
- Pregunta de aclaración.
- Propuesta pendiente.
- Confirmación aplicada.
- Conflicto por datos nuevos.
- Error y ejecución externa parcial.
Esto permite avanzar sin gastar créditos ni esperar todos los servicios. Identifica modo simulado.

## 4. Paso 2 - Conversación y sesiones
- Crear session_id una vez por conversación y conservarlo durante reruns.
- «Nueva conversación» genera nuevo ID y limpia historial visual/propuestas de esa conversación.
- Session_id no autentica al usuario. Usa el mecanismo seguro acordado; no permitir elegir libremente un rol y tratarlo como autorización real.
- Mostrar mensajes del usuario y respuestas en orden.
- Enviar solo el contrato: n8n conserva la memoria; no duplicar todo el historial en cada petición sin necesidad.
- Evitar llamadas repetidas por rerender y múltiples clics.
- Mantener visible la última respuesta válida y el estado de la solicitud.
La prueba de memoria debe hacerse después contra n8n real, no solo mirando el historial.

## 5. Paso 3 - Evidencia y guía
Mostrar panel expandible con:
- Fuente y registros consultados.
- Identificadores y fecha de actualización.
- Procedimiento y versión de la recomendación.
- Respuesta cruda del servicio depurada de secretos.
- request_id para relacionar error y ejecución.
No presentar referencias inventadas por el modelo como evidencia. No mostrar claves, cabeceras de autenticación o razonamiento privado.
La orientación diferencia «paso recomendado», «requiere aprobación» y «escalar a responsable».

## 6. Paso 4 - Formulario de confirmación
Ante propuesta mostrar: acción, lote/pedido, cantidad, motivo, before/after, efecto previsto, versión y vigencia.
- Ninguna propuesta se confirma automáticamente ni con casilla preseleccionada.
- Un «sí» escrito en el chat no sustituye el formulario acordado.
- Enviar confirmación solo al pulsar botón explícito con operación válida.
- No reenviar valores editados como si fueran la propuesta original: una edición solicita una nueva propuesta.
- Deshabilitar envío duplicado mientras procesa.
- Mostrar operación cancelada/vencida/ya ejecutada/conflictiva.
- Tras éxito, refrescar vistas a partir del resultado persistido.
Las mismas reglas se verifican en backend; la protección no termina en el botón.

## 7. Paso 5 - Vistas operativas y logística
Inventario: filtros por referencia, lote, calidad y ubicación; cantidad física, bloqueada y disponible con unidades.
Pedidos: estado, líneas, asignaciones y fecha comprometida.
Calendario: mostrar fecha original y nueva, zona horaria, pedido y alcance.
Mensajería: destinatario, texto/canal y si el envío está incluido en la confirmación.
Resultado parcial: separar «DB actualizada», «Calendar pendiente» y «aviso enviado/fallido»; no ofrecer repetir toda la operación si solo falta un efecto.
Primero implementar vistas funcionales simples; evitar paneles decorativos sin datos verificables.

## 8. Paso 6 - Indicadores y archivos
Trabajar con Julián para usar consultas consistentes y sin sumar unidades incompatibles.
Para cada indicador mostrar nombre, periodo, fórmula, denominador y fecha de corte:
- Existencias por referencia/calidad/ubicación.
- Porcentaje sin ubicación.
- Tiempo de preparación.
- Despachos a tiempo usando fecha comprometida original.
- Porcentaje de pedidos reprogramados.
Denominador cero o datos insuficientes: «sin datos».
Gráficos en Python/Streamlit; cálculos y exportaciones no consumen IA.
PDF/CSV/Excel deben generarse desde el mismo resultado filtrado que ve el usuario e incluir filtros/fecha. Sanitizar exportaciones para evitar interpretar textos de usuario como fórmulas en hojas de cálculo.
No etiquetar como inventario completo una consulta truncada. Exportación paginada o límites explícitos.

## 9. Estados y configuración
Textos en español para inicio vacío, cargando, sin coincidencias, tiempo agotado, conexión fallida, permiso insuficiente, conflicto y error de guardado.
Timeouts y mensajes útiles sin stack traces expuestos. Reintentos de escritura solo por mecanismo idempotente acordado.
URL interna de n8n configurable por entorno o barra lateral; no exponer API key de OpenRouter al navegador ni al repo.
No escribir directamente a DB desde la UI. La extracción/validación inicial y los archivos pertenecen a Streamlit; el backend revalida y persiste.

## 10. Pruebas y aceptación
| Prueba | Resultado esperado | CA |
| --- | --- | --- |
| Rerun y nueva conversación | ID estable y luego ID nuevo; no duplicados | 02 |
| Respuesta y evidencia | Coinciden con contrato y registros | 01,13 |
| Sin confirmar | No se envía ejecución | 03 |
| Confirmación/cambio de propuesta | Solo operación revisada; conflicto visible | 03,09 |
| DB/Calendar/mensajería parcial | Resultado por efecto | 10 |
| Sin datos/error/timeout | Mensajes legibles en español | 13 |
| Gráficos/exportación | Valores coinciden con fixture y filtros | 11 |
| Red interna | UI llama URL interna de producción | 12 |
Coordina una matriz de CA-01 a CA-18 con los tres; cada uno aporta evidencia de su módulo.
Capturas sin secretos y fixtures no equivalen a prueba real de modelo o de integración externa.

## 11. Uso de Codex
> Lee AGENTS.md y docs/equipo/DANIELA.md. Implementa T06 con fixtures ajustados al contrato compartido. Conserva el session_id entre reruns, muestra evidencia y estados en español. No implementes memoria del agente en el cliente ni escribas a la DB directamente. Identifica el modo de prueba y documenta cómo ejecutarlo.

Después integrar T07 y, tras el primer hito, T13. Revisar que Codex no sustituya permisos por una selección libre de rol.

## 12. Checklist y defensa
- [ ] Chat y sesiones.
- [ ] Evidencia y orientación.
- [ ] Formulario explícito.
- [ ] Vistas y errores.
- [ ] Logística con estados parciales.
- [ ] Indicadores/archivos.
- [ ] Evaluación y documentación.
En la defensa explica por qué historial visible y memoria son distintos, qué confirma el usuario y cómo verificas que un reporte coincide con la DB.

## 13. Ampliación asignada: análisis por lote, producto o envío (T18)
Leer [ANALISIS_ESTADISTICO.md](../ANALISIS_ESTADISTICO.md). Depende del contrato y cálculo T17; construir primero con fixtures.
1. Crear vista/formulario de ámbito, ID, periodo, etapa y comparación; aclarar si producto significa referencia/unidad y mostrar el significado de procedencia.
2. Consumir el resultado de analizar_calidad; no repetir fórmulas con otra lógica ni pedir al modelo que genere gráficos.
3. Mostrar tasa por grupo con cantidades inspeccionadas/no conformes, distribución de defectos y serie temporal cuando haya datos adecuados.
4. Incluir cobertura, faltantes, fecha de corte, advertencias y trazabilidad del envío/lote. Un grupo sin datos no equivale a cero defectos.
5. Presentar narrativa de DeepSeek junto al gráfico; verificar que ambos corresponden al mismo analysis_id/snapshot y no afirman causalidad.
6. Exportar filtros, tabla de métricas, gráficos y límites sin ejecutar un análisis nuevo distinto al mostrado.
7. Probar muestras pequeñas, sin comparador, unidades incompatibles, reinspecciones y daño detectado después del envío sin inspección previa.
8. Aportar evidencia CA-15 a CA-18 con Julián e Ismael. Mantener T13 de indicadores operativos; esta función lo amplía.
Encargo a Codex: «Implementa T18 con fixtures y contrato de T17; muestra datos, denominadores y límites, exporta el mismo análisis y no realices llamadas pagadas para calcular gráficos».

## 14. Parámetros obligatorios para integrar tu trabajo
Referencia común: [INTEGRACION_EQUIPO.md](../INTEGRACION_EQUIPO.md). Respetar sus campos, rutas, configuración y fixtures antes de implementar vistas.

### Contrato y límites de tu módulo
- Código en app/; cliente HTTP centralizado. Las vistas no crean llamadas distintas con campos propios.
- Consumir contratos v1: answer, evidence, proposed_operation, analysis y error. No extraer IDs o cantidades del texto answer para ejecutar acciones.
- Mantener request_id por intento y session_id por conversación; la identidad procede del mecanismo de autenticación acordado.
- Formulario envía operation_id, confirmed e idempotency_key. No construye before/after ni permisos para forzar ejecución.
- Reintento de la misma operación conserva idempotency_key; una propuesta editada requiere preparación nueva.
- Gráficos y archivos usan mismo analysis_id/snapshot_id. Mostrar tasas como porcentajes sin modificar valores originales.
- Traducir enums compartidos al español para mostrar; no enviar etiquetas traducidas en lugar del código acordado.
- Diferenciar null, cero, [] y fallo; mostrar estados partial y advertencias sin ocultarlos.

### Configuración y colaboración
- Usar N8N_CHAT_URL y N8N_CONFIRM_URL, sin IP personal ni clave OpenRouter. APP_MODE identifica fixtures/integración.
- requirements de app con runtime/versiones acordados en T20; no usar una versión distinta por comodidad.
- Cliente con timeout; ninguna mutación repetida automáticamente sin idempotencia. Rerun no dispara llamadas.
- No acceder a DB ni endpoints internos fuera de las rutas acordadas. Cambios de contrato se revisan con Julián e Ismael.

### Primera entrega a los compañeros
1. UI funcional con fixtures S01-S05 y errores representativos.
2. Cliente HTTP aislado con configuración documentada y sin secretos.
3. Captura de propuesta pendiente y rechazo/conflicto, con los mismos nombres del contrato.
4. Vista analítica basada en fixture S08 con filtros, unidades, warnings y corte.
5. Comandos probados de arranque y pruebas de consumo de respuestas reales.

### Verificación antes de dar tu parte por lista
- [ ] Fixtures y servicio real pueden intercambiarse sin cambiar lógica de vistas.
- [ ] Funciona chat y confirmación con n8n de Ismael y DB de Julián.
- [ ] No se duplica ejecución por doble clic/rerun; errores de servidor no aparecen como éxito.
- [ ] Valores exportados coinciden con datos vistos y resultado analítico.
- [ ] Evidencia distingue pruebas de UI, pruebas integradas y pruebas reales de IA.
Coordinar archivos raíz y dependencias; mantener main sincronizada sin sobrescribir cambios de los demás.

## 15. Puente de Ismael disponible
La integración mínima habilita chat y confirmación reales usando N8N_CHAT_URL/N8N_CONFIRM_URL y credencial de usuario en sidebar. Respeta tus fixtures y pruebas; en modo integrado no se muestran vistas ficticias como inventario real. Ver [n8n/README.md](../../n8n/README.md).
La confirmación reconoce también reprogram_dispatch: fechas, motivo, destinatario y texto en lugar de cantidad. Los resultados partial de Calendar/Telegram deben mostrarse sin reenviar. Las vistas operativas generales todavía necesitan sus endpoints/consumo; El análisis T17 real está conectado al chat; la pestaña dedicada aún conserva su recorrido de fixtures. Coordinar siguientes cambios contra contracts/v1.
