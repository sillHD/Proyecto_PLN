# Guía de trabajo - Julián
## 1. Tu responsabilidad
Construir la fuente de verdad y las reglas que impiden inventario inconsistente. El agente y la interfaz deben usar tus funciones; ninguna decisión del modelo puede saltarse sus validaciones.
Tareas relacionadas: T01-T05, T07, T10 y apoyo a T11-T16.
Leer [plan general](../PLAN_GENERAL.md), [SPEC](../../SPEC.md), [PLAN](../../PLAN.md) y [TASKS](../../TASKS.md).
Estado: trabajo pendiente; esta guía asigna tareas, no acredita implementación.

## 2. Qué debes entregar
- Modelo de datos y diccionario de campos.
- Esquema/migraciones, seed ficticio y restauración explícita de demo.
- Servicio de dominio con consultas y operaciones tipadas.
- Propuestas de cambio guardadas, permisos, versiones e idempotencia.
- Movimientos y auditoría persistentes.
- Procedimientos de demo versionados y matriz de escalamiento.
- Consultas agregadas para métricas y exportación.
- Pruebas significativas y evidencias.
Rutas sugeridas: backend/ o domain/, db/, data/demo/, procedures/, tests/domain/, evidencias/julian/. Acordar nombres antes de crearlas. No son archivos existentes.

## 3. Paso 1 - Modelo y reglas
### Entidades
Referencias; lotes; ubicaciones; saldos por ubicación y calidad; pedidos y líneas; asignaciones lote-pedido; despachos; movimientos; propuestas; auditoría; usuarios/roles; procedimientos y efectos externos pendientes.
Documenta PK, FK, requeridos, valores permitidos, unidad, fechas, índices y versión.

### Invariantes que debes acordar
- Cantidad física = suma de sus particiones, sin duplicar cantidades por ubicación o calidad.
- Bloqueo cambia clasificación/disponibilidad, no destruye existencia.
- Traslado resta del origen y suma al destino en una misma operación válida.
- Despacho descuenta cantidad física y consume asignación válida.
- Disponible no resta dos veces unidades simultáneamente asignadas y bloqueadas.
- Unidades asignadas que se bloquean generan afectación explícita de pedido; no se reasignan silenciosamente.
- No conformidad parcial distingue unidades afectadas y restantes.
- Ninguna cantidad o reserva termina negativa.
Acuerda cómo se resuelve una afectación dentro de un lote con varias asignaciones: el sistema debe aclarar el alcance cuando no puede determinarlo.
No elegir arbitrariamente qué pedido pierde sus unidades.

### Calidad y logística
Estados de calidad propuestos: pendiente, conforme, no conforme; la retención preventiva y autorización de liberación se precisan en el procedimiento.
Estados de pedido: pendiente, en preparación, listo, despachado; bloqueado/cancelado como situaciones definidas sin perder historia.
No codificar reglas contradictorias en el prompt y la DB.

## 4. Paso 2 - Datos propios reproducibles
Prepara fixtures coherentes con referencias y asignaciones válidas:
- L-025 con pedido próximo y afectación parcial.
- Lote sin pedidos.
- Lote alternativo conforme suficiente y escenario insuficiente.
- Ubicación de cuarentena y saldo sin ubicación asignada.
- Roles permitidos y roles rechazados.
- Historial con fechas para métricas de puntualidad y preparación.
Distingue personas ficticias y procedimientos de demostración. No incluir teléfonos reales.
El seed se ejecuta explícitamente; no reinicia datos al abrir la app. Las pruebas usan DB temporal.
Entrega comando de creación/restauración solo después de probarlo. Maneja «mañana» con reloj de fixture o fecha relativa documentada.

## 5. Paso 3 - Lecturas que consumirá el agente
Acordar funciones con Ismael:
- Consultar lote: cantidades y particiones, calidad, ubicación, versión y fecha.
- Consultar pedidos afectados: asignación, cantidades, fecha comprometida y estado.
- Buscar lotes alternativos: misma referencia y cantidades utilizables; excluir reservas/no conformidad.
- Consultar procedimiento: código, versión, vigencia, condiciones, pasos, permisos y escalamiento.
Con Daniela acordar listados, filtros, paginación y agregados.
Cada respuesta distingue sin resultados, datos incompletos y error real. Incluir evidencia identificable, no filas completas innecesarias.

## 6. Paso 4 - Propuesta y confirmación
Preparar operación no modifica inventario: guarda tipo, objeto, cantidad, motivo, actor, before/after, versión, vencimiento e ID.
Al confirmar:
1. Identificar usuario mediante autenticación, no desde un rol libre del cliente.
2. Recuperar la propuesta original y comprobar propiedad/alcance/permisos.
3. Validar confirmación, vigencia y versión de registros.
4. Comprobar cantidades, asignaciones y transición.
5. Ejecutar y auditar con transacción.
6. Guardar resultado para reintentos idempotentes.
7. Devolver registro verificable.
Si cambia la propuesta o los datos, requiere nueva revisión. Si ya se ejecutó, devolver el resultado previo sin repetir movimiento.
No permitir SQL arbitrario desde el modelo. No silenciar fallos de persistencia ni devolver éxito por cambios solo en memoria.

## 7. Paso 5 - Procedimientos de guía
Redacta documentos de escenario, revisados por el equipo:
- Reportar fisuras y aclarar alcance.
- Bloquear preventivamente según permisos.
- Trasladar a cuarentena.
- Consultar sustitutos.
- Escalar por falta de disponibilidad o por excepción.
- Liberar solo con autorización de calidad.
Cada uno: ID, versión, vigente desde, situación aplicable, requisitos, pasos, rol autorizado y cuándo escalar.
Un procedimiento de demo no es un estándar industrial real. No inventar autoridad o reglas de una empresa externa.

## 8. Paso 6 - Logística y métricas
Con Ismael, define estados persistentes para reprogramación, calendar_event_id, fecha original, nueva fecha y efectos pendientes.
Con Daniela, define fórmulas y consultas agregadas. Devuelve denominadores y nulos explícitos.
La persistencia del calendario no requiere convertir Excel en DB. La exportación no puede modificar el inventario por accidente.

## 9. Pruebas mínimas y cierre
| Prueba | Resultado requerido | CA |
| --- | --- | --- |
| Consulta de L-025 | Datos y evidencia coinciden | 01 |
| Bloqueo parcial | Física se conserva; disponibilidad e impacto correctos | 06 |
| Sin confirmación | Ningún cambio | 03 |
| Confirmación de otro usuario o rol | Rechazo | 05 |
| Repetir confirmación | Un solo movimiento | 03,08 |
| Versión obsoleta o propuesta vencida | Rechazo y nueva revisión | 09 |
| Reinicio | Persisten registros y auditoría | 03,08 |
| Cantidad inválida o operación concurrente | Sin negativos ni sobreasignación | 06,09 |
| Procedimiento inexistente | Resultado explícito para escalar | 07 |
La ejecución con DB de prueba y la verificación tras reinicio son evidencias diferentes; documenta ambas.

## 10. Coordinación
Entregar primero diccionario, fixtures y contrato a Daniela e Ismael. Después entregar lecturas, propuestas/ejecución y auditoría.
Avisa antes de cambiar campos o estados. Actualiza TASKS.md con evidencia; no marques T10 completo hasta integración conjunta.
No te corresponde construir n8n o la UI, pero sí revisar que usen las reglas correctamente.

## 11. Uso de Codex
Encargo inicial:
> Lee AGENTS.md y docs/equipo/JULIAN.md. Implementa T02 y T03 con contratos acordados, datos ficticios restaurables y pruebas de invariantes. No cambies los contratos compartidos sin documentarlo. No consumas IA ni envíes mensajes. Explica comandos ejecutados, resultados y pendientes.

Pide T04 y T05 después de revisar el primer cambio. No uses un reset destructivo de datos reales para validar.

## 12. Entrega personal y defensa
Checklist:
- [ ] Modelo y diccionario revisados.
- [ ] Seed/restauración comprobados.
- [ ] Lecturas y bloqueo parcial persistente.
- [ ] Confirmación, permisos, versiones e idempotencia.
- [ ] Auditoría y procedimientos vigentes.
- [ ] Agregados para indicadores.
- [ ] Evidencia y README actualizados.

En la defensa explica por qué bloquear no reduce existencia, cómo se conserva la integridad y qué pasa si dos personas actúan sobre el mismo lote.

## 13. Ampliación asignada: sector metalmecánico y estadística (T17)
Leer [ANALISIS_ESTADISTICO.md](../ANALISIS_ESTADISTICO.md). Incorporar el contexto en T02/T03 y desarrollar el análisis después del primer hito.
1. Crear referencias ficticias de piezas con unidad/material y, si aplica, revisión de especificación; no inventar tolerancias industriales.
2. Modelar proveedor, materia prima y genealogía hasta lote terminado. Admitir varios orígenes sin duplicar unidades.
3. Registrar inspecciones con etapa/fecha, población o cohorte, cantidad inspeccionada/no conforme y defectos separados. Documentar deduplicación de reinspecciones y cobertura de muestreo.
4. Añadir envío físico y composición por lote, vinculado con pedido/despacho. Separar hallazgos previos y posteriores al despacho.
5. Implementar módulo Python compartido y respuesta analítica tipada: alcance, filtros, corte/versiones, totales, grupos, denominadores, faltantes, series y advertencias.
6. Calcular tasas ponderadas coherentes, defectos y evolución; preparar comparaciones por misma referencia y etapa. No sumar piezas/kg ni promediar tasas sin ponderar.
7. Crear fixtures con tasas conocidas, origen único, faltantes, cero inspeccionados, varios defectos por unidad, reinspección, varios materiales y diferencia aparente por proceso/turno.
8. Entregar a Daniela e Ismael contrato, resultados esperados e IDs de evidencia. Verificar CA-15,16,18; consulta analítica sin modificación.
Entregables: diccionario extendido, migración/seed, módulo analítico y pruebas con resultados calculados independientemente. Los patrones sembrados son de demostración, no conclusiones reales.
Encargo a Codex: «Implementa T17 conforme a docs/ANALISIS_ESTADISTICO.md, conserva invariantes y contratos, y documenta denominadores, exclusiones y política de reinspección. No delegues cálculos al LLM».

## 14. Parámetros obligatorios para integrar tu trabajo
Referencia común: [INTEGRACION_EQUIPO.md](../INTEGRACION_EQUIPO.md). Estas reglas concretan la coordinación previa y prevalecen sobre rutas antes sugeridas.

### Entradas y salidas que debes acordar en T20
- Tu implementación va en backend/, db/migrations/, data/demo/ y procedures/. No crear otra API o DB paralela para la demo.
- Lideras esquemas de entidades, enums, cantidades, errores y propuestas en contracts/v1/, revisados por Daniela e Ismael.
- Recibes principal autenticado y datos tipados; nunca confías en role enviado libremente ni en identidad redactada por el agente.
- Produces JSON snake_case con IDs estables, unidades, fechas con zona, version y evidencia. Respetar rutas y códigos HTTP del acuerdo.
- Analítica devuelve tasas 0..1, numeradores/denominadores, warnings y snapshot; UI y LLM no recalculan tus métricas.
- Expón las operaciones como servicio HTTP para n8n; Daniela no debe abrir tu archivo SQLite ni importar funciones privadas.

### Compatibilidad y configuración
- Acordar runtime/versiones y bloquear dependencias antes de instalar en cada máquina.
- DATABASE_URL sin rutas personales; migraciones explícitas y volumen persistente. No resetear automáticamente en arranque.
- En cambios de esquema, conservar datos o documentar migración. No cambiar IDs/enums sin actualizar contrato, fixture y consumidores.
- Mantener GET /health sin efectos y errores estructurados, para que Ismael pueda comprobar el servicio.

### Primera entrega a los compañeros
1. Esquemas y fixtures S01-S05 y S08-S09, diccionario y política de cantidades/reinspección.
2. Instrucciones probadas de migración/seed/arranque y variables por nombre.
3. Ejemplos de lectura, propuesta, confirmación, conflicto y análisis sin datos.
4. Resultado numérico esperado de bloqueo y tasas, calculado sin IA.
5. Lista de qué rutas están implementadas y cuáles no.

### Verificación antes de dar tu parte por lista
- [ ] Productor cumple los esquemas v1 y conserva la semántica de null/listas/unidades.
- [ ] n8n consume una consulta real y una confirmación sin adaptaciones improvisadas.
- [ ] Daniela renderiza el fixture analítico sin renombrar campos ni recalcular.
- [ ] Se ejecutan rechazo sin permisos, conflicto, duplicado y persistencia.
- [ ] La entrega incluye commit/configuración/evidencia y no solo una DB local.
Coordinar turno para editar contratos y docs raíz. Trabajar en main sincronizada; no reemplazar archivos ajenos para resolver conflictos.

## 15. Consumo desde integración de Ismael
Se mantuvo tu contrato preparar_bloqueo/confirm y se añadieron vistas de solo lectura en backend/integration_reads.py para pedidos, alternativas y cuarentena. La migración nueva 006 agrega reprogramaciones/outbox sin modificar 001-004. Los tests de ciclo de migraciones se actualizaron para esperar esa sexta migración y conservar inventario/bloqueos.
Ver [evidencia de integración](../../evidencias/ismael/IMPLEMENTACION_V1.md). Las 89 pruebas de dominio, incluida T17, siguen aprobadas localmente. Revisar la extensión logística. T17 ya fue conectado como analizar_calidad contra tu endpoint analisis_calidad; se guardan snapshots fuera de la DB de inventario y se reutilizan los exportadores de UI mediante un adaptador. Revisar juntos el contrato y advertencias.
