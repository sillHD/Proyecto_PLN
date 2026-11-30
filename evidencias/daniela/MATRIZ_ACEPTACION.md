# Matriz de aceptación CA-01 a CA-18

Borrador de Daniela para revisión conjunta. Ningún criterio se declara cerrado por simulación. Base 1f81ac0.

| CA | Criterio resumido | Evidencia UI | Pendiente para cierre |
|---|---|---|---|
| CA-01 | Consulta con evidencia | S01, test_consulta | Coincidencia con DB real |
| CA-02 | Memoria aislada | test_chat_rerun, test_new_and_restore | Memoria n8n e identidad |
| CA-03 | Confirmación única y persistente | test_confirm_and_views, test_cancel | Idempotencia y reinicio backend |
| CA-04 | Aclaración sin escritura | S02, test_aclaracion | Agente real |
| CA-05 | Permisos de servidor | S05 permiso, test_confirmacion | Identidad y autorización real |
| CA-06 | Cantidades y afectación | S04, test_inventory_same_fixture, test_order_after_block | Transacción real |
| CA-07 | Procedimiento vigente y escalamiento | Sin evidencia UI completa | Procedimiento y versión reales |
| CA-08 | Auditoría | Sin evidencia UI completa | Actor, motivo, fecha, antes/después persistidos |
| CA-09 | Conflicto de versión | S05 conflicto, test_confirmacion | Concurrencia real |
| CA-10 | Agenda y notificación | test_logistics_no_external_effects; no acredita S07 | Estados parciales y reintentos reales |
| CA-11 | Gráficos y archivos | test_reports.py, descargas | Agregados reales y cobertura |
| CA-12 | Red interna y memoria | Modo integrated bloqueado | n8n publicado y temperatura cero |
| CA-13 | Estados y evidencia sin secretos | test_timeout, test_id_incompatible, capturas | Depuración de respuesta integrada |
| CA-14 | Presupuesto IA | Fixture no llama IA | Medición y límite real por Ismael |
| CA-15 | Alcance y snapshot | S08/S09, test_fixture | T17 y contrato real |
| CA-16 | Denominadores y faltantes | S09, test_fixture | Deduplicación, unidades y comparabilidad reales |
| CA-17 | Coherencia analítica | test_exports, PDF S08 | Narrativa y gráficos reales; ampliar verificaciones |
| CA-18 | No causalidad y solo lectura | Advertencias S09; prueba de interacción pendiente de repetir | Verificar análisis real sin efectos |

Referencias: SPEC.md, docs/INTEGRACION_EQUIPO.md, evidencias/daniela/T06_T07_prototipo.md, T13_indicadores.md, T18_analisis_calidad.md.
