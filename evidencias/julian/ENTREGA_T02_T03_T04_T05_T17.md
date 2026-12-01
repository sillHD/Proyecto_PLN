# Julián — Entrega técnica y evidencia de T02, T03, T04, T05 y T17

**Proyecto:** Bodega con trazabilidad, sector metalmecánico.  
**Fecha de revisión:** 30 de noviembre de 2026.  
**Rama de referencia:** `main`, copia del repositorio `Proyecto_PLN-main.zip` recibida para auditoría.  
**Estado:** implementación del dominio **probada**; aceptación conjunta T07/T10/T20, proveedores externos y despliegue final **pendientes**.  
**Contrato de intercambio:** `schema_version: "1.0"`; **Python:** 3.11.18 según workflow de CI.  
**Identificador del commit definitivo:** asociar el enlace del commit/ejecución verde de GitHub Actions al incorporar esta evidencia; el ZIP no incluye metadatos Git.

## 1. Responsabilidad y archivos del productor

| Tarea | Resultado implementado | Código y pruebas principales |
| --- | --- | --- |
| T02 | SQLite autoritativa, integridad de cantidades enteras, migraciones ordenadas, respaldo, historial SHA-256; las operaciones no pueden crear negativos ni borrar reservas silenciosamente. | [`db/migrations/`](../../db/migrations/), [`backend/migrate.py`](../../backend/migrate.py), [`test_t02_*.py`](../../tests/domain/) |
| T03 | Datos **ficticios**, reproducibles y protegidos contra restauración accidental de bases distintas a la demo. | [`data/demo/seed_demo.py`](../../data/demo/seed_demo.py), [`test_t03_seed.py`](../../tests/domain/test_t03_seed.py) |
| T04 | API HTTP de lectura, preparación y confirmación explícita del bloqueo parcial; autentica servicio/actor, valida versiones, registra movimiento y auditoría, evita dobles ejecuciones. | [`backend/main.py`](../../backend/main.py), [`backend/operations.py`](../../backend/operations.py), [`test_t04_read.py`](../../tests/domain/test_t04_read.py), [`test_t04_write.py`](../../tests/domain/test_t04_write.py) |
| T05 | Seis procedimientos **de demostración**, con ID, versión, vigencia, roles y escalamiento; no sustituyen normas ni aprobación profesional industrial. | [`procedures/catalog_v1.json`](../../procedures/catalog_v1.json), [`backend/procedures.py`](../../backend/procedures.py), [`test_t05_procedures.py`](../../tests/domain/test_t05_procedures.py) |
| T17 | Genealogía, proveedores, material, fabricación, inspecciones, lotes y envíos; tasas calculadas en Python, reinspecciones deduplicadas, advertencias y snapshots analíticos persistidos e inmutables. | [`005_quality_genealogy.sql`](../../db/migrations/005_quality_genealogy.sql), [`007_analysis_snapshots.sql`](../../db/migrations/007_analysis_snapshots.sql), [`backend/quality_analysis.py`](../../backend/quality_analysis.py), [`test_t17_quality.py`](../../tests/domain/test_t17_quality.py), [`test_t17_snapshots.py`](../../tests/domain/test_t17_snapshots.py) |

### Diccionario de datos resumido (fuente: migraciones SQL)

Los identificadores son claves estables (`TEXT`); las cantidades de inventario se expresan en **piezas enteras positivas**. Las claves foráneas y las restricciones completas están definidas en los SQL, que son la fuente de verdad.

| Entidad (tabla) | Clave y campos esenciales | Regla o relación |
| --- | --- | --- |
| `product_references` | `reference_id`, `name`, `unit`, `specification_revision`, `version` | La unidad del MVP es `piece`. |
| `lots` | `lot_id`, `reference_id`, `manufactured_at`, `updated_at`, `version` | Cada lote pertenece a una referencia. |
| `locations` | `location_id`, `name`, `location_type`, `active` | Tipos: `storage`, `quarantine`, `unassigned`. |
| `orders` y `order_lines` | `order_id`, `order_status`, fechas; `order_line_id`, `reference_id`, `required_quantity` | Un pedido tiene líneas con demanda positiva y estado controlado. |
| `allocations` | `allocation_id`, `order_line_id`, `lot_id`, `committed_quantity`, `version` | Una asignación compromete existencias, **no crea piezas adicionales**. |
| `stock_partitions` | `partition_id`, `lot_id`, `location_id`, `quality_status`, `allocation_id`, `quantity`, `version` | La suma de particiones es el físico del lote; la clasificación cambia con el bloqueo, no la cantidad total. |
| `operation_proposals` | `operation_id`, `operation_type`, `actor_id`, `session_id`, versiones, estado y vencimiento | Propuesta de operación identificada; confirmar requiere validar vigencia y pertenencia. |
| `inventory_movements`, `audit_events`, `operation_idempotency` | `movement_id`, `audit_id`, `idempotency_key` y vínculos a `operation_id` | Persisten movimiento, trazabilidad y respuesta repetible. |
| `quality_suppliers` y `raw_material_batches` | `supplier_id`; `material_batch_id`, `material_code`, `received_at` | Origen sintético de materia prima. |
| `fabrication_runs` y `lot_genealogy` | `fabrication_run_id`, `process_code`, `shift_code`; `lot_id`, `material_batch_id` | Un lote terminado puede tener **varios orígenes** sin multiplicar unidades. |
| `quality_samples`, `inspection_events`, `inspection_defects` | `sample_id`, `unit_tag`; `inspection_id`, `inspection_stage`, `outcome`; `defect_code` | La unidad y la inspección son distintas; una pieza puede registrar varios defectos/reinspecciones. |
| `quality_shipments`, `quality_shipment_lines` | `shipment_id`, `order_id`, `shipped_at`; `shipment_line_id`, `lot_id`, `shipped_quantity` | Composición histórica del envío; registrar una línea no descuenta por sí solo existencias. |
| `analysis_snapshots` | `analysis_id`, `snapshot_id`, `generated_at`, `payload_json` | Resultado guardado e inmutable mediante triggers SQL. |

La migración `006_dispatch_reprogramming.sql` define las tablas logísticas de Ismael (`dispatch_proposals`, `dispatch_audit`, `dispatch_outbox`); su detalle funcional se valida con su responsable.

**Migraciones del ZIP auditado:** `001_initial.sql`, `002_quantity_guards.sql`, `003_confirmed_operations.sql`, `004_whole_piece_quantities.sql`, `005_quality_genealogy.sql`, `006_dispatch_reprogramming.sql` (logística de Ismael) y `007_analysis_snapshots.sql`. No hay numeración duplicada. Una migración aplicada no debe renombrarse ni modificarse sin conciliar el historial de la base persistente.

**Límite de propiedad:** los servicios [`backend/logistics.py`](../../backend/logistics.py), [`backend/integration_reads.py`](../../backend/integration_reads.py) y la migración `006` son extensiones coordinadas con Ismael; su integración no implica atribuirlas a Julián ni modificarlas sin acuerdo.

## 2. Escenarios verificados y resultados esperados

| Escenario | Antes | Después de confirmación válida | Evidencia/prueba |
| --- | --- | --- | --- |
| Lote `L-025`, pedido `P-018` | 40 piezas físicas; 30 asignadas utilizables; 10 libres utilizables; 0 retenidas | **40 físicas; 25 asignadas utilizables; 10 libres; 5 retenidas**; faltante del pedido: 5 | `test_t03_seed.py`, `test_t04_write.py`, `smoke_backend.py` |
| Preparación de bloqueo de 5 unidades | Solicitud válida con cantidad, ubicación y versiones | Solo se almacena propuesta; **no se altera el inventario** antes de `confirmed=true` | `test_t04_read.py`, `smoke_backend.py` |
| Repetición de confirmación | Misma operación e `idempotency_key` | Un movimiento y una auditoría; respuesta previa reutilizada | `test_t04_write.py`, `smoke_backend.py` |
| Reinicio del servidor HTTP | Bloqueo confirmado | Se mantienen las 5 retenidas y registros persistidos | `tests/integration/smoke_backend.py` |
| Calidad de `L-025`, etapa `pre_dispatch` | 10 piezas **inspeccionadas**; 2 no conformes | Tasa observada `2/10 = 0.20` (20 %); no extrapolar a las 40 existencias | `test_t17_quality.py`, `test_t17_snapshots.py` |
| Snapshot T17 | Una consulta produce `analysis_id` y `snapshot_id` | Recuperar ese ID conserva las cifras históricas aunque cambien datos fuente; no se permite editar/borrar snapshot | `test_t17_snapshots.py` |

**Política estadística:** el último registro de inspección por unidad y etapa prevalece; múltiples defectos en una misma unidad no duplican el numerador. Las tasas se agregan mediante numeradores y denominadores, nunca promediando porcentajes sin ponderación. Un denominador de cero produce `null` y advertencia. Los datos son sintéticos y ninguna asociación con proveedor/proceso/turno demuestra causalidad.

## 3. API HTTP para el equipo

El backend se publica desde `backend.main:app`. Rutas de este alcance:

| Método y ruta | Propósito | Autenticación |
| --- | --- | --- |
| `GET /health` | Estado del proceso, sin consultar/escribir SQLite | No requerida |
| `POST /v1/tools/consultar_lote` | Existencias, particiones, afectación del pedido y evidencia | `Authorization: Bearer <SERVICE_AUTH_TOKEN>` |
| `POST /v1/tools/preparar_bloqueo` | Crear propuesta persistente con vencimiento, **sin bloquear todavía** | Servicio + `X-Actor-Token` con rol `quality` |
| `POST /v1/operations/{operation_id}/confirm` | Confirmación humana explícita, movimiento y auditoría | Servicio + actor de calidad |
| `POST /v1/tools/consultar_procedimiento` | Recuperar un procedimiento versionado y vigente | Servicio |
| `POST /v1/tools/analisis_calidad` | Calcular estadística determinista y **guardar solo el snapshot** | Servicio |
| `GET /v1/analyses/{analysis_id}` | Recuperar resultado histórico persistido | Servicio |

**Importante:** la ruta de análisis no altera inventario, pedidos, envíos ni inspecciones, pero **sí inserta** el resultado en `analysis_snapshots` si es nuevo. Las respuestas incluyen `schema_version`, estado, `data` y evidencia identificable. La UI debe consumir los valores calculados y no volver a recalcular porcentajes. El texto redactado por el LLM no sustituye la evidencia del backend.

### Ejemplo: consulta inicial

`POST /v1/tools/consultar_lote`:

```json
{"schema_version":"1.0","lot_id":"L-025"}
```

Campos importantes de `data` antes del bloqueo: `physical_quantity: 40`, `assigned_usable_quantity: 30`, `available_quantity: 10`, `held_quantity: 0`. La respuesta también contiene `version` y `evidence`.

### Ejemplo: propuesta de bloqueo

`POST /v1/tools/preparar_bloqueo`:

```json
{
  "schema_version": "1.0",
  "request_id": "req-demo-001",
  "session_id": "ses-demo-001",
  "lot_id": "L-025",
  "allocation_id": "ALLOC-018-025",
  "source_partition_id": "STK-025-ASIG",
  "target_location_id": "CUAR-01",
  "quantity": 5,
  "reason": "Cinco piezas con fisuras en la demostracion",
  "expected_lot_version": 1,
  "expected_partition_version": 1
}
```

Las versiones `1` son las iniciales **del fixture restaurado**; en una base modificada deben utilizarse las versiones obtenidas de la lectura actual. Copiar de la respuesta el `proposed_operation.operation_id` real; nunca inventarlo.

### Ejemplo: confirmación

`POST /v1/operations/{operation_id}/confirm` (reemplazar `{operation_id}` por el ID devuelto):

```json
{
  "schema_version": "1.0",
  "request_id": "req-demo-002",
  "session_id": "ses-demo-001",
  "operation_id": "ID_REAL_DEVUELTO_EN_LA_PROPUESTA",
  "confirmed": true,
  "idempotency_key": "confirm-demo-001"
}
```

El `operation_id` del cuerpo debe coincidir con la ruta y pertenecer al mismo actor/sesión. Repetir el intento para la misma operación utiliza la **misma** clave de idempotencia y otro `request_id`. La confirmación sólo debe partir de una acción explícita de la persona autenticada.

### Ejemplo: procedimiento

`POST /v1/tools/consultar_procedimiento`:

```json
{"schema_version":"1.0","procedure_id":"PROC-FISURAS"}
```

Otros IDs: `PROC-BLOQUEO`, `PROC-CUARENTENA`, `PROC-SUSTITUTOS`, `PROC-ESCALAMIENTO`, `PROC-LIBERACION`. La vigencia puede consultarse con `on_date` en formato `AAAA-MM-DD`.

### Ejemplo: análisis estadístico

`POST /v1/tools/analisis_calidad`:

```json
{"schema_version":"1.0","target_type":"lot","target_id":"L-025","stage":"pre_dispatch"}
```

`target_type` admite `lot`, `reference`, `supplier`, `fabrication` o `shipment`. `stage` admite `incoming`, `in_process`, `pre_dispatch` o `post_dispatch`. `start_at` y `end_at`, si se envían, requieren ISO 8601 con zona horaria. La respuesta contiene `data.analysis_id`, `data.snapshot_id`, `metrics`, `groups`, `series`, `warnings` y `evidence`. Para recuperar el mismo resultado usar `GET /v1/analyses/{analysis_id}` con el ID real de la respuesta; no recalcular contra un estado nuevo.

## 4. Configuración, restauración y pruebas reproducibles

**Requisitos:** Python 3.11.18 y dependencias de `requirements.lock`. Variables necesarias por nombre para el backend: `DATABASE_URL` (URL `sqlite:///` de archivo **absoluto existente**), `SERVICE_AUTH_TOKEN` y `ACTOR_TOKENS_JSON` (para operaciones confirmadas). No copiar valores reales al repositorio ni enviar credenciales en el JSON del prompt.

Desde la raíz del repositorio, en un entorno de prueba:

```bash
python -m pip install -r requirements.lock
python -m unittest discover -s tests/domain -p 'test_t*.py' -v
python tests/integration/smoke_backend.py
```

La suite utiliza SQLite temporal para los casos de dominio; el smoke inicia un servidor HTTP Uvicorn real, ejecuta consulta, propuesta, confirmación, idempotencia y reinicio, y elimina su DB temporal. Estos comandos **no requieren DeepSeek, Calendar, Telegram ni n8n**.

Datos ficticios de demostración, exclusivamente en `data/demo/demo_inventory.sqlite3`:

```bash
python -m data.demo.seed_demo
```

Si la demo ya existe, el comando se niega a sobrescribirla. Solo si se decide deliberadamente **perder y restaurar los datos ficticios** se utiliza `python -m data.demo.seed_demo --reset-demo`. **Nunca** ejecutar esa opción contra una DB persistente de equipo o producción. Para migraciones de DB existente, usar `backend.migrate` con respaldo e historial; no ejecutar cambios SQL manuales ni renombrar migraciones aplicadas.

## 5. Evidencia observada y límites

[Historial del workflow de pruebas T02/T03/T04 en GitHub Actions](https://github.com/sillHD/Proyecto_PLN/actions/workflows/t02-tests.yml). Para la entrega formal, conservar el enlace permanente a la ejecución verde correspondiente al commit revisado.

**Ejecución de pruebas de dominio (GitHub Actions, registro compartido por el equipo el 30/11/2026):**

```text
Ran 99 tests in 1.906s
OK
```

**Prueba HTTP (mismo registro):**

```text
Ran 1 test in 1.231s
OK
```

**Reproducción independiente en una copia aislada del ZIP el 30/11/2026:** tras actualizar **solo dos expectativas de nombre** en `tests/domain/test_t02_migrations.py` (`006_reprogramacion_despacho.sql` → `006_dispatch_reprogramming.sql`), se obtuvieron `Ran 99 tests ... OK` y `Ran 1 test ... OK`, con `SMOKE_HTTP_OK`. Esta corrección ya se observó aprobada en el registro posterior de Actions; **la copia ZIP original era anterior a ese ajuste**. No se cambió código de GitHub durante esta auditoría.

**Lo que sí demuestran estas pruebas:** validaciones, permisos de demo, conservación de cantidades, persistencia de propuesta/confirmación, auditoría, idempotencia, consulta/procedimientos y analítica T17 con snapshot.  
**Lo que NO demuestran por sí solas:** aceptación G1–G4 en el despliegue definitivo; calidad de decisiones/narrativa del modelo real; credenciales y llamadas reales de OpenRouter, Calendar o Telegram; arranque verificado con Docker y aceptación formal de los tres integrantes. La prueba de n8n documentada por Ismael utiliza **modelo simulado**, no DeepSeek real.

## 6. Cierre responsable y entrega a los otros integrantes

- **Julián:** productor de T02/T03/T04/T05/T17 implementado, probado y documentado. No requiere otra migración ni cambios funcionales conocidos para esta evidencia.
- **Ismael:** consume rutas y respuestas del backend en n8n/gateway; coordina infraestructura, credenciales, conectores externos y aceptación de integración.
- **Daniela:** utiliza la respuesta estructurada para confirmación, gráficos y exportaciones; los valores estadísticos provienen del mismo snapshot, sin recálculo.
- **Todos:** verificar el flujo con servicios finales y conservar evidencia de G1–G4 antes de declarar T07/T10/T14/T16/T20 completadas. Registrar el enlace al commit y ejecución exitosa de Actions de esta entrega.

**Regla de seguridad del equipo:** no sobrescribir archivos compartidos desde un ZIP antiguo; conservar las migraciones aplicadas y actualizar los contratos conjuntamente cuando sea necesario.
