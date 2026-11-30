# Revisión de integración — Daniela, V0.9.3

Base revisada: `d2af647810934eb53ff33e87e2a1e5b85577ee46`. Revisión estática, no prueba end-to-end.

## Estado comprobado

- UI: 33 pruebas fixture aprobadas en Codespaces (2,42 s), `pruebas_v092.txt`. CI exitoso: [ejecución](https://github.com/sillHD/Proyecto_PLN/actions/runs/46338206118). Esto actualiza las referencias de espera en la documentación V0.9.2, incluida CA-18 (prueba de interacción aprobada en simulación).
- Backend: rutas de consulta, preparación de bloqueo, confirmación y procedimientos versionados publicadas. No se observa workflow n8n, compose ni contracts/v1 en la base revisada.

## Compatibilidad pendiente T20

| Aspecto | UI | Backend / acuerdo necesario |
|---|---|---|
| Chat | POST /webhook/bodega/v1/chat, request_id, session_id, message, schema_version | n8n debe producir answer, evidence, proposed_operation, analysis, error, status y conservar request_id; backend responde data, no directamente el sobre UI |
| Preparar bloqueo | Fixture con target.lot_id y target.order_id | POST /v1/tools/preparar_bloqueo exige allocation_id, source_partition_id, target_location_id, quantity, reason, expected_lot_version, expected_partition_version, además de IDs de solicitud/sesión y lote. No deducirlos del texto |
| Propuesta | Formulario fixture exige order_id y seis saldos before/after | Backend devuelve target con allocation_id y particiones/ubicación; before/after solo physical_quantity y held_quantity; versiones lot y partition. Acordar presentación de campos ausentes y agregados autoritativos; no inventar valores |
| Confirmación | schema_version, request_id, session_id, operation_id, confirmed, idempotency_key | POST /v1/operations/{operation_id}/confirm acepta estos campos; n8n debe preservar identidad, IDs, resultado, movement_id y audit_id. No reconstruir cantidades desde el texto |
| Identidad | integrated bloqueado | Backend de demostración usa SERVICE_AUTH_TOKEN y x-actor-token (registro ACTOR_TOKENS_JSON). Definir identidad UI→n8n y vínculo sesión-actor; nunca entregar credencial interna al navegador |
| Procedimientos | Evidencia genérica | POST /v1/tools/consultar_procedimiento con schema_version, procedure_id y on_date opcional. Mostrar procedure_id/version, pasos y escalamiento cuando existan |
| Analítica | S08/S09 precomputados | T17/T19 y contrato analysis/snapshot pendientes |
| Runtime | CI UI 3.11.18 | CI dominio 3.13; decidir versión común y lock transitivo tras pruebas |

## Secuencia propuesta de integración

1. Acordar esquemas, fixtures, autenticación y entorno en G0/T20.
2. Probar consumidor con respuesta real de n8n para S01 y verificar evidencia contra backend (G1).
3. Adaptar formulario al contrato acordado; comprobar rechazo sin confirmación, permisos, versiones, expiración, idempotencia y persistencia (G2). Refrescar desde resultado persistido, no desde held=5 local.
4. Verificar S06 (memoria/aislamiento) y S07 (efectos parciales), guía de procedimientos (G3).
5. Consumir resultado T17/T19 y verificar snapshot, narrativa, gráficos y archivos (G4).

No se activa el modo integrated ni se escriben datos. No se modifican archivos de backend, contratos, n8n ni documentación compartida. Las tareas oficiales permanecen abiertas hasta verificar las puertas con servicios reales.
