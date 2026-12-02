# TASKS - Trabajo y evidencia

## Corte de presentación — 2 de diciembre de 2026
Código funcional congelado en c9dc3b4. [Evidencia final](evidencias/ismael/ACEPTACION_PREDEMO_2026-12-02.md) actualiza los resultados manuales de consultas, memoria, permisos, confirmación, persistencia, vistas, recuperación y exportaciones. Calendar/Telegram reales constan en VALIDACION_REAL_2026-12-01.md. Los estados históricos de la tabla no acreditan el cierre de todos los criterios ni deben interpretarse como ausencia de esas pruebas posteriores. T16 conserva pendientes Presentacion.pdf, archivo fuente y ensayo cronometrado; existe un guion y borrador de 10 diapositivas. No se agregan funciones nuevas para la defensa.

Estado actualizado: hay avances de dominio/UI e integración de Ismael. Las pruebas locales no equivalen a aceptación con proveedores reales. Ver evidencias/ismael/IMPLEMENTACION_V1.md; ningún cierre previo se presume por esta entrega.
Cada tarea se cierra con ruta de evidencia, comando y resultado; no confundir código escrito con integración verificada.

| ID | Responsable | Tarea | Aceptación | Estado / evidencia |
| --- | --- | --- | --- | --- |
| T01 | Todos | Revisar alcance, permisos, contratos y decisiones pendientes | SPEC y PLAN coherentes | Pendiente |
| T02 | Julián | Esquema, invariantes de cantidades y migración inicial | CA-06 | Implementación recibida; suite de dominio local aprobada; aceptación del equipo pendiente; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T03 | Julián | Datos ficticios y restauración explícita de demo | CA-01,06 | Seed recibido y utilizado en pruebas; restauración/aceptación conjunta pendiente; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T04 | Julián | Lecturas, bloqueo parcial, auditoría y propuestas | CA-03,05,06,08,09 | Backend e integración de bloqueo probados; aceptación final pendiente; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T05 | Julián | Procedimientos de demo versionados | CA-07 | Catálogo y consulta recibidos; invocación integrada comprobada con modelo simulado; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T06 | Daniela | Chat, sesión, estados y panel crudo | CA-01,02,13 | UI recibida; chat integrado habilitado y consumidor HTTP probado; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T07 | Daniela + Julián | Formulario y ejecución de confirmación | CA-03,05,09 | Bloqueo integrado probado sin/con confirmación; prueba de usuario con modelo real pendiente; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T08 | Ismael | n8n, herramientas restrictivas y memoria | CA-01,02,04,12 | Workflow implementado y ejecutado en n8n 2.49.9 real con modelo simulado; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T09 | Ismael | OpenRouter, DeepSeek y límites de consumo | CA-14 | Adaptador y límites implementados; OpenRouter/DeepSeek real pendiente de clave y autorización; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T10 | Todos | Caso L-025 completo, con y sin confirmación | CA-01 a CA-09 | Parcial: ciclo n8n-backend-DB y consumidor UI probado; LLM real pendiente; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T11 | Ismael | Calendar y reprogramación | CA-10 | Google Calendar: implementación y mocks probados; cuenta/evento real pendientes; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T12 | Ismael | Canal aprobado de notificación | CA-10 | Telegram: implementación y mocks probados; bot/chat/envío real pendientes; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T13 | Daniela | Indicadores y exportaciones PDF/CSV/Excel | CA-11 | Pendiente |
| T14 | Todos | Despliegue interno y workflow publicado | CA-12,13 | Compose y workflow publicados solo en instancia temporal; build Docker/despliegue pendientes; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |
| T15 | Todos | Dos fichas reutilizables y documentación de ejecución | Repositorio exigido | Pendiente |
| T16 | Todos | Evidencias, presentación <=10 diapositivas y demo <=10 min | Todos los CA | Pendiente |
| T17 | Julián | Modelo metalmecánico, genealogía, inspecciones/envíos, fixtures y cálculo estadístico determinista | CA-15,16,18 | Productor de Julián recibido y consumido en integración; pruebas T17 aprobadas localmente; revisión conjunta pendiente |
| T18 | Daniela | Filtros de análisis, gráficos, advertencias y exportación coherentes con snapshot | CA-15,16,17 | Pendiente |
| T19 | Ismael | Herramienta analizar_calidad, aclaración de ámbito/procedencia y explicación fundamentada | CA-15,16,17,18 | Herramienta, snapshots, gráficos/exportación integrados; narrativa de DeepSeek real pendiente |
| T20 | Todos; Ismael coordina | Materializar contratos v1, fixtures compartidos, autenticación, runtime y prueba de compatibilidad | CA-01 a CA-18, según interfaz | Parcial: contratos, Python común y autenticación demo probados; revisión conjunta pendiente; [evidencia](evidencias/ismael/IMPLEMENTACION_V1.md) |

## Primer hito
L-025, pedido asociado y procedimiento de fisuras: consulta real, impacto, aclaración de cantidad, propuesta y bloqueo confirmado persistente. Casos de datos de demo: afectación parcial, lote sin pedidos, lote sustituto suficiente y falta de alternativas.

## Reparto
Julián: dominio y DB. Ismael: agente e integraciones. Daniela: Streamlit y evaluación. Todos entienden grounding, memoria, confirmación y justificación agéntica.

## Guías de ejecución por responsable
- [Julián](docs/equipo/JULIAN.md): T02-T05 y colaboración en T01,T07,T10-T16.
- [Daniela](docs/equipo/DANIELA.md): T06,T07,T13 y colaboración en T01,T10,T14-T16.
- [Ismael](docs/equipo/ISMAEL.md): T08,T09,T11,T12 y colaboración en T01,T07,T10,T14-T16.
- [Plan general](docs/PLAN_GENERAL.md): dependencias, criterios de cierre e integración.

La ampliación de documentación no cierra tareas funcionales. Los estados de la tabla se mantienen hasta aportar evidencia.

## Dependencias de la ampliación metalmecánica
T01/T02/T03 incorporan el sector y el nuevo contrato de datos. El núcleo T10 sigue siendo prioritario. Después: T17 habilita T18 y T19, que se integran con T13 y se verifican juntos antes de cerrar T16.
Diseño y escenarios: [ANALISIS_ESTADISTICO.md](docs/ANALISIS_ESTADISTICO.md). Las pruebas de aceptación abarcan ahora CA-01 a CA-18; no cerrar tareas por haber añadido esta documentación.

## Puerta de integración T20
Acuerdos en [INTEGRACION_EQUIPO.md](docs/INTEGRACION_EQUIPO.md). Se ejecuta con T01 antes de congelar las interfaces de T04/T06/T08. Julián lidera dominio/esquemas; Daniela valida consumo/confirmación; Ismael coordina transporte, identidad, configuración y ejecución conjunta.
Cierre: contratos ejecutables versionados, fixtures S01-S09, versiones de entorno, variables por nombre, mecanismo de identidad y comando de validación realmente probado. Después verificar G1-G4 con servicios reales. La documentación de este acuerdo no marca T20 como completada.

## Integración de Ismael: decisiones tomadas y dependencias
Python 3.11.18 común; n8n 2.49.9. Google Calendar y Telegram seleccionados por el usuario. Contratos ejecutables en contracts/v1; autenticación por credencial de actor de demostración fuera del prompt.
T08/T09/T11/T12 tienen implementación y verificaciones indicadas, sin declarar llamadas reales a proveedores. T17 llegó durante el desarrollo y fue integrado en T19 con cálculo real, persistencia de snapshot y gráficos/descargas en el chat. El formato previo de la pestaña de Daniela sigue como fixture en su modo, sin presentarse como fuente real.
Pruebas y arranque en n8n/README.md; revisar juntos antes de dar por cerrados T10/T20.

## Consultas de vistas operativas — 1 de diciembre
T06/T08/T13/T14/T20: se conecta el workspace de Daniela a una ruta n8n
autenticada de solo lectura, con contrato y consumidor compartidos.
205 pruebas y 18 subpruebas aprobadas; publicación/aceptación del nuevo
workflow en Codespaces pendientes. Sin llamadas pagadas ni envíos externos
durante esta validación. [Evidencia y despliegue](evidencias/ismael/CONSULTAS_VISTAS_V1.md).
