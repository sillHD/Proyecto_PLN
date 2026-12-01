# Acuerdos de integración del equipo

## 1. Regla general y estado
Este documento fija la base común para integrar el trabajo de Julián, Daniela e Ismael. Los tres deben leerlo antes de implementar.
Este documento conserva los acuerdos de diseño; la sección 15 indica los componentes ya implementados y probados. No asumir que una ruta objetivo ya funciona si no está en el contrato ejecutable y la evidencia.
Los acuerdos completan SPEC.md y PLAN.md. No cambian permisos, presupuesto, alcance metalmecánico ni la obligación de confirmar escrituras.
Ningún integrante crea un contrato alternativo para terminar su parte más rápido. Un cambio compartido se documenta y se comunica a los otros dos antes de usarlo.

## 2. Carpetas y responsables
| Ruta objetivo | Responsable | Regla |
| --- | --- | --- |
| backend/ | Julián | Servicio HTTP, dominio, acceso a DB y cálculo estadístico |
| db/migrations/ | Julián | Migraciones versionadas; nunca editar una ya aplicada |
| data/demo/ | Julián | Seed y fixtures sintéticos, no DB activa ni secretos |
| procedures/ | Julián | Procedimientos versionados de demostración |
| app/ | Daniela | Streamlit, cliente HTTP, vistas, gráficos y archivos |
| n8n/ | Ismael | Workflow exportado, prompts y documentación de configuración |
| infra/ y compose.yaml | Ismael | Servicios, redes, volúmenes y arranque conjunto |
| contracts/v1/ | Los tres | Esquemas compartidos, errores, enums y fixtures |
| tests/domain/ | Julián | Reglas y persistencia |
| tests/ui/ | Daniela | Interfaz y presentación de respuestas |
| tests/workflows/ | Ismael | Transporte, herramientas y workflow |
| tests/contracts/ y tests/integration/ | Los tres | Interoperabilidad y recorridos completos |
| evidencias/{julian,daniela,ismael,integracion}/ | Según responsable | Entradas, resultados y comprobaciones sin secretos |
| docs/, README, SPEC, PLAN, TASKS, AGENTS | Los tres | Coordinar cambios para evitar sobreescritura |

La UI no importa código privado de backend ni accede a SQLite. n8n no se conecta a tablas saltándose las reglas. El modelo no produce SQL ejecutable.
Julián mantiene cálculo y agregados; Daniela renderiza resultados; Ismael los expone como herramientas y coordina la explicación.

## 3. Entorno y dependencias
Antes del primer arranque conjunto, T20 debe fijar en el repo:
- Una versión exacta de Python compatible con dependencias de app y backend.
- Imagen/versiones exactas de n8n y servicios; evitar etiquetas latest.
- Dependencias bloqueadas de app/backend y estrategia de instalación repetible.
- Comandos reales de instalación, migración, seed, ejecución, pruebas y exportación/importación n8n.
- Versión de workflow/nodos y contrato utilizada.
Elegir versiones después de verificar compatibilidad; no inventar que un lockfile existe.
Cada persona instala desde lo versionado, no desde su entorno personal. Todo cambio de dependencia exige comprobar app y backend si comparten librería.
No instalar ni cargar secretos al importar módulos; no consumir IA en build, arranque o pruebas de contrato.

## 4. Nombres y datos compartidos
- JSON UTF-8, claves snake_case, booleanos JSON y números como números.
- IDs de entidades son cadenas estables: lot_id, reference_id, order_id, shipment_id, operation_id y analysis_id.
- IDs de fixtures legibles y fijos. No usar fecha/hora o nombre del cliente como identificador.
- Un lote, una referencia, un pedido y un envío nunca son intercambiables.
- Instantes en ISO 8601 con zona explícita; persistencia normalizada a UTC, presentación America/Bogota.
- Intervalos por instante: inicio incluido, fin excluido. Un filtro por días locales se convierte en servidor a ese intervalo.
- Cantidad con unidad explícita y precisión definida por referencia. Si son piezas, enteros; materiales por peso requieren regla decimal acordada. No mezclar unidades.
- Tasas numéricas en escala 0..1; porcentaje se formatea solo al presentar. Conteos y denominadores se conservan.
- null significa desconocido/no aplicable, no cero. Listas sin resultados son []; no responder texto libre donde se espera una lista.
- version es entero de concurrencia y distinto de schema_version.

Códigos propuestos de intercambio: quality_status = pending_inspection, conforming, nonconforming, held; order_status = pending, preparing, ready, dispatched, cancelled.
La UI traduce etiquetas al español. La afectación/bloqueo del pedido va en un campo separado y no elimina su etapa previa.
Julián y el equipo validan estos enums en T20 y los fijan en contracts/v1 antes de usarlos. Los docs previos describen etiquetas de negocio, no obligan a códigos de DB.

## 5. Versionado de contrato
contracts/v1 contendrá esquemas de conversación, evidencia, propuesta, confirmación, resultado, error y análisis; catálogo de enums; ejemplos válidos y de rechazo.
schema_version = "1.0" en intercambios. Un cambio que renombra/elimina un campo, altera semántica o pasa de opcional a requerido necesita migración/versionado y actualización de consumidores.
Campos opcionales nuevos deben ser tolerados por consumidores; servidor valida entrada según esquema y no ignora instrucciones o campos de autoridad arbitrarios.
T20 materializa contratos ejecutables y fixtures; la fase documental no equivale a validación automática.
Cambiar contrato exige: motivación, consumidores afectados, fixture actualizado, prueba de compatibilidad y comunicación a los tres. Nunca editar solo el prompt.

## 6. Rutas HTTP objetivo
| Método/ruta | Emisor -> receptor | Propósito |
| --- | --- | --- |
| POST /webhook/bodega/v1/chat | Streamlit -> n8n | Conversación |
| POST /webhook/bodega/v1/confirm | Streamlit -> n8n | Confirmar propuesta exacta |
| POST /v1/tools/{tool_name} | n8n -> backend | Herramienta con esquema admitido |
| POST /v1/operations/{operation_id}/confirm | n8n -> backend | Ejecución autoritativa |
| GET /v1/analyses/{analysis_id} | Cliente autorizado vía ruta acordada -> backend | Recuperar resultado congelado |
| GET /health | Infra -> backend | Salud, sin mutar datos |

El nombre de herramienta debe pertenecer a allowlist, no resolverse mediante ejecución dinámica libre. Consultas de UI adicionales se documentan en contracts/v1 y siguen la ruta de integración acordada; no improvisar endpoints.
Todo acceso de UI al dominio se coordina por n8n en este proyecto; para recuperar análisis, n8n publica la ruta autenticada correspondiente. No exponer backend sin controles por comodidad.
Usar timeouts finitos configurables. No reintentar mutaciones sin clave idempotente.

## 7. Conversación, evidencia y análisis
Entrada de chat:
```json
{
  "schema_version": "1.0",
  "request_id": "req-demo-001",
  "session_id": "ses-demo-001",
  "message": "El lote L-025 tiene fisuras"
}
```
request_id identifica una solicitud, session_id la conversación. Un nuevo turno tiene request_id nuevo.
Identidad autenticada fuera del cuerpo del prompt. session_id, user_id o role libres no conceden permisos.
El mecanismo concreto de login/token se acuerda en T20: principal verificado, vínculo sesión-usuario, expiración y credencial interna separada. Si falta identidad válida se rechaza ejecución; no asumir administrador por defecto.

Respuesta canónica:
```json
{
  "schema_version": "1.0",
  "request_id": "req-demo-001",
  "status": "ok",
  "answer": "¿Cuántas unidades del lote presentan fisuras?",
  "evidence": [],
  "proposed_operation": null,
  "analysis": null,
  "error": null
}
```
evidence incluye source, record_id, updated_at, version y data acotada. Para procedimiento: procedure_id y procedure_version. Los registros de prueba deben producir evidencia real al integrar, no citas fabricadas por el LLM.
analysis incluye analysis_id, snapshot_id, generated_at, scope, target_id, filters, metrics, groups, series y warnings según docs/ANALISIS_ESTADISTICO.md. Definir snapshot_id con datos/versiones necesarios para recuperar exactamente el resultado.
Los gráficos y descargas toman ese analysis_id: no recalcular con datos más nuevos sin avisar.
El texto puede variar entre ejecuciones del modelo; contratos, cifras, permisos y resultados esperados no.

## 8. Propuesta, confirmación y errores
proposed_operation contiene operation_id, type, target, quantity/unit cuando corresponda, reason, before, after, expected_versions y expires_at. El backend guarda también actor y alcance autorizado; no fiarse del before/after que mande el cliente.
Tipos iniciales: block_quantity y move_quantity. Otras operaciones se incorporan por esquema y prueba, no como acción genérica.
Confirmación de UI:
```json
{
  "schema_version": "1.0",
  "request_id": "req-demo-002",
  "session_id": "ses-demo-001",
  "operation_id": "op-demo-001",
  "confirmed": true,
  "idempotency_key": "confirm-demo-001"
}
```
El request de ejemplo no concede identidad. El consentimiento procede del botón/formulario explícito autenticado, no de un argumento que el agente pueda inventar.
Un reintento conserva idempotency_key para la misma ejecución; request_id identifica cada intento. Una edición exige propuesta nueva. Servidor rechaza claves reutilizadas para payload distinto y operaciones de otro actor.
Antes de ejecutar: comprobar permisos, vigencia, versiones y cantidades. Resultado incluye operation_id, estado, IDs de movimiento/auditoría y registros persistidos.
status de respuesta = ok, error o partial. partial solo describe efectos externos separados, nunca una escritura de inventario a medias.
error contiene code, message en español, retryable y details sin secretos. Códigos mínimos: VALIDATION_ERROR (400), UNAUTHENTICATED (401), FORBIDDEN (403), NOT_FOUND (404), VERSION_CONFLICT/EXPIRED_OPERATION/IDEMPOTENCY_CONFLICT (409), DEPENDENCY_UNAVAILABLE (503) y BUDGET_EXCEEDED (429).
Esos códigos HTTP se usan en backend y el proxy n8n los propaga con el cuerpo estable. Un fallo nunca se convierte en una respuesta 200 que diga «guardado».
No reintentar conflictos, errores de validación o permisos automáticamente.

## 9. Configuración única
Cada variable se define una sola vez en la documentación raíz; app/.env.example y backend/.env.example referencian lo que consumen, sin valores reales.
| Variable objetivo | Uso | Responsable |
| --- | --- | --- |
| APP_MODE | fixture o integrated, visible en UI | Daniela + Ismael |
| N8N_CHAT_URL / N8N_CONFIRM_URL | URLs internas de webhooks de producción | Ismael + Daniela |
| DOMAIN_API_URL | URL interna backend | Ismael |
| DATABASE_URL | Persistencia backend con volumen | Julián |
| AUTH_* / SERVICE_AUTH_* | Identidad y acceso entre servicios, esquema de T20 | Julián + Ismael |
| OPENROUTER_API_KEY / OPENROUTER_MODEL | Credencial segura en n8n y modelo | Ismael |
| AI_BUDGET_USD / AI_RESERVE_USD | 5 y 1; control global compartido | Ismael |
| AI_MAX_STEPS / AI_MAX_OUTPUT_TOKENS | Límites positivos a fijar/probar | Ismael |
| DEMO_CLOCK / DEMO_SEED | Escenario reproducible solo en demo/tests | Julián |

Los nombres AUTH_* son familias pendientes, no variables implementadas. T20 define nombres exactos y propietario de cada secreto.
Credenciales pueden almacenarse en el gestor n8n; no duplicar key en UI ni imprimirla.
Nombres de servicio objetivo: app, n8n y backend. Puertos y volúmenes se fijan en compose y README; no hardcodear IP ni rutas personales.
Tener datos propios no elimina dependencia de OpenRouter, Calendar o mensajería. Declarar qué funciona offline y qué requiere conexión/credenciales.

## 10. Fixtures de integración únicos
Crear en contracts/v1/examples/ ejemplos request/response; data/demo/ contiene los registros que los producen. No copiar variantes incompatibles a cada módulo.
Escenarios compartidos:
- S01 Consulta L-025 y evidencia.
- S02 Ambigüedad: solicitar cantidad sin escribir.
- S03 Propuesta de bloqueo parcial, sin confirmación no hay cambios.
- S04 Confirmación válida, repetición idempotente y persistencia.
- S05 Permiso insuficiente, versión obsoleta y propuesta vencida.
- S06 Memoria misma sesión y aislamiento de otra sesión/usuario.
- S07 Reprogramación con Calendar completado y aviso pendiente.
- S08 Análisis comparable con tasas y gráficas del mismo snapshot.
- S09 Análisis sin comparador, reinspección, denominador cero y confusión por proceso.

Ejemplo numérico objetivo para S03/S04, a materializar en fixture: L-025 tiene 40 piezas conformes; 30 están asignadas a P-018 y 10 libres. Se reportan 5 piezas de esa asignación afectadas. Después hay 40 físicas, 5 retenidas, 35 conformes, 25 asignadas utilizables y 10 libres; el pedido necesita reponer 5. La asignación afectada se identifica explícitamente: no decidir a qué pedido afecta por azar.
No extrapolar esta fórmula a una afectación de unidades libres o a varias asignaciones: crear fixtures propios.
El reloj de demo se fija o se deriva controladamente para que «mañana» no caduque.

## 11. Pruebas y puertas de integración
Niveles: (1) contrato/fixtures sin IA; (2) dominio con DB temporal; (3) UI/workflow con adaptadores; (4) app+n8n+backend+DB reales; (5) modelo y conectores reales autorizados.
Julián verifica productor contra esquemas. Daniela verifica consumidor sin inferir campos de texto. Ismael verifica que n8n no altere IDs, errores, números, identidad o evidencia.
Puertas:
- G0: T20 cerrado con contrato, runtime, autenticación, fixtures y comando de validación ejecutado.
- G1: consulta de L-025 atraviesa los servicios reales.
- G2: bloqueo parcial confirmado una sola vez, aislando permisos/versiones.
- G3: guía, calendario y notificación con estados reales o limitaciones explícitas.
- G4: análisis y gráficos/narrativa/exportación coinciden.
Comandos se agregan cuando existan; no documentar un test inexistente como aprobado.
Probar desde clon limpio e incluir pasos de configuración, seed no destructivo por defecto y importación de n8n.

## 12. Flujo Git y cambios compartidos
Por instrucción del usuario, trabajar y publicar en main; no ramas ni PR por defecto.
Antes de editar: git status, sincronizar de forma fast-forward si está limpio y revisar cambios remotos. Si hay trabajo local o divergencia, conservarlo y reconciliar antes de continuar, sin reset destructivo ni push forzado.
Entregas pequeñas por módulo, con evidencia. Si main avanza antes del push, integrar esos cambios y repetir verificaciones afectadas.
Asignar turno para editar contracts, compose, dependencias y docs raíz; no subir copias completas del repo que borren trabajo ajeno.
Propietario de archivo no impide colaboración: exige coordinación al cambiar interfaz compartida.

## 13. Paquete mínimo de entrega por persona
- Lista de archivos y tareas/CA cubiertos.
- Versión de contrato/runtime/workflow y commit usados.
- Comando o pasos de ejecución realmente probados.
- Fixtures consumidos, entrada/salida y evidencia.
- Variables necesarias solo por nombre.
- Qué queda simulado y qué integración es real.
- Limitaciones y cambios que necesitan los otros dos.
- Comprobación con al menos un consumidor/productor real del equipo, no solo su simulación.
Una parte «terminada» no obliga al compañero a renombrar campos o reescribir reglas para consumirla.

## 14. Uso con Codex
Cada encargo personal empieza leyendo AGENTS.md, este documento y la guía del responsable.
Incluir: tarea concreta, rutas propias, contrato v1, fixtures y criterios de cierre. Pedir que no modifique archivos compartidos sin actualizar consumidores/evidencia.
Si un acuerdo está pendiente, registrarlo en T20 y continuar lo independiente; no inventar decisiones ni integrar todo al final.

## 15. Implementación de referencia de Ismael
Ya existen esquemas generados, herramientas y ejemplos en [contracts/v1](../contracts/v1/README.md); comandos en [n8n/README.md](../n8n/README.md). Python común 3.11.18 y n8n 2.49.9, dependencias en requirements.lock.
Se añade el servicio gateway al arranque común: no accede a tablas de inventario; guarda memoria/consumo propios y llama al backend de Julián por HTTP. n8n dirige un ciclo explícito modelo-herramientas con nodos nativos, más ruta separada de confirmación.
G1/G2 se probaron en n8n real con modelo simulado y consumidor HTTP de Streamlit. Esto no cierra la prueba con DeepSeek real ni todos los CA. Google Calendar y Telegram se implementaron, pero solo se probaron con mocks.
Autenticación demo definida en el README de contratos. La credencial se introduce en la sesión de Streamlit, no en el prompt; al cambiarla se limpia el historial visual. Revisión conjunta T20 aún pendiente. T17 real se consume con un adaptador y snapshots persistidos; las cifras de la UI integrada salen de la DB.
# Adición del 1 de diciembre: consultas operativas

Se materializa la ruta propuesta por Daniela `POST /webhook/bodega/v1/query`.
Consume contrato v1 generado, cabecera `X-Actor-Token` y devuelve el envoltorio
existente con `query_result` aditivo. Propósito: lectura autenticada de lote,
pedidos por lote y cuarentenas, sin modelo. Gateway y UI se actualizan juntos.
No cambia rutas, permisos ni confirmaciones existentes. Ver
[evidencia y límites](../evidencias/ismael/CONSULTAS_VISTAS_V1.md).
