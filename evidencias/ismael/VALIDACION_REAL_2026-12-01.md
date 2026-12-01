# Validación manual con proveedores reales — 1 de diciembre de 2026

## Alcance y origen de la evidencia

Pruebas ejecutadas por Ismael en GitHub Codespaces y reportadas en la sesión de acompañamiento de los días 30 de noviembre y 1 de diciembre de 2026. Este documento resume salidas de terminal, respuestas de Streamlit, contenido del PDF compartido y comprobaciones visuales reportadas por el operador. No sustituye una ejecución independiente de pruebas automatizadas ni una auditoría del consumo.

Complementa [IMPLEMENTACION_V1.md](IMPLEMENTACION_V1.md), que describe el estado anterior con modelo y conectores simulados. No declara cierre completo de todas las tareas o criterios. Datos de inventario, inspecciones y procedimientos: sintéticos del equipo.

## Entorno y configuración observados

- Rama main; correcciones de compatibilidad y filtros publicadas en commit c4ef81a.
- Docker y Compose en Codespaces; cuatro servicios: app, n8n, gateway y backend.
- n8n 2.49.9, workflow BodegaTrazabilidadV1 importado y publicado; Streamlit accede por rutas de producción internas.
- Modelo configurado: deepseek/deepseek-v4.1-flash-1017 mediante OpenRouter. Se realizaron consultas reales con herramientas.
- Clave dedicada con límite restante inicial de USD 4; salida configurada finalmente en 1000 tokens. Consumo acumulado final pendiente de extraer; no se afirma gasto cero ni una tarifa permanente.
- Google Calendar: calendario DEMO del operador; autorización OAuth y consulta verificadas mediante HTTP 200.
- Telegram: bot y chat privado del operador configurados. Se omiten credenciales e identificadores personales.

## Resultados y trazabilidad al SPEC

| Prueba | Resultado observado | Relación |
| --- | --- | --- |
| Consulta L-025 | 40 físicas, 30 asignadas a P-018 y 10 libres; ubicaciones y versiones | T08/T10, CA-01 |
| Continuidad de sesión | “esas 30 piezas” se resolvió a P-018 mediante consulta de herramientas | T08, CA-02 parcial |
| Propuesta sin ejecución | Preparar retención de 5 no cambió las 40 conformes ni las 0 retenidas | T07/T10, CA-03 |
| Bloqueo confirmado | 40 físicas, 35 conformes, 5 retenidas en CUAR-01, 10 libres; P-018 con 25 utilizables y faltante 5 | T07/T10, CA-06/08 |
| Procedimientos | Consultó PROC-FISURAS, PROC-BLOQUEO y PROC-SUSTITUTOS v1.0 | T05/T08, CA-07 parcial |
| Analítica de lote | L-025: 2 no conformes / 10 inspeccionadas; no equivale a 5 retenidas ni a toda la población de 40 | T19, CA-15/16/18 |
| Analítica de referencia | REF-001: 5/21; SUP-A 4/13, SUP-B 1/8; advertencias de muestras pequeñas, cobertura y confusión por proceso/turno | T19, CA-16/18 |
| Filtro temporal corregido | Evidencia final con start_at=2026-11-01T00:00:00-05:00 y end_at=2026-12-01T00:00:00-05:00, stage=pre_dispatch | T19, CA-15 |
| Exportación PDF | Descarga y contenido principal concordantes con snapshot; trazabilidad completa y revisión visual final pendientes | T13/T19, CA-17 parcial |
| Reprogramación y efectos externos | Fecha guardada, error parcial real y recuperación explícita de Calendar/Telegram; ver detalle siguiente | T11/T12, CA-10 parcial |
| Recuperación de contenedores | Tras recreación se conservaron bloqueo, faltante y pedido en la DB persistente | T14, CA-03/12 parcial |

El bloqueo registrado produjo movimiento mov-f1d1913e596e4dc5b1fe823733cdfc1c y auditoría aud-f0d6774cdf3446db91d09730b0d591e0.

Análisis filtrado final: analysis-e643cd37240846148d91d7fa6fa2d099. Su PDF contiene 21 inspeccionadas, 5 no conformes, 23,8 %, filtros explícitos, grupos y advertencias. L-032 0/0 se presenta sin tasa; seis registros de defectos no significan seis piezas no conformes.

## Reprogramación real y recuperación de fallo parcial

Operación: dispatch-cf2b4a53f57942928b74afd04dec6d76.

1. Con credencial de logística, se consultaron pedido/versión a partir de L-025.
2. Se preparó propuesta para P-018: 4 de diciembre de 2026, 10:00–11:00 de Colombia (15:00–16:00 UTC), con aviso al chat privado configurado. La preparación no ejecutó los efectos.
3. El operador confirmó en el formulario autenticado.
4. La DB guardó la fecha y aumentó la versión del pedido de 1 a 2. La respuesta fue parcial: calendar failed, telegram pending.
5. Outbox: CALENDAR_AUTH_OR_READ_FAILED. La renovación OAuth devolvió HTTP 400, invalid_grant: token expirado o revocado.
6. Se obtuvo otro refresh token usando credenciales OAuth propias y se recargó el gateway. Verificación: HTTP 200 y token de acceso recibido, sin imprimirlo.
7. Se invocó explícitamente deliver_effects sobre la operación ya confirmada. No se creó otra propuesta ni se volvió a cambiar la fecha del pedido.
8. Resultado: calendar sent, event_id bodegad3b1c23ef4da76f4d542a993b99879b3; telegram sent, message_id 6.
9. Se repitió la recuperación: devolvió los mismos identificadores y omitió los efectos marcados como enviados. El operador reportó el evento y un aviso visibles en sus destinos. Esto no demuestra entrega exactamente una vez ante timeouts o resultados inciertos.
10. Lectura final desde Streamlit: P-018 preparing, fecha programada 2026-12-04T15:00:00Z, fecha comprometida original 2026-12-03T15:00:00Z, versión 2, 30 comprometidas, 25 utilizables, faltante 5. La reprogramación no liberó ni reasignó piezas.

La recuperación fue manual por terminal; no se verificó un recorrido sin incidencias desde un único clic. La interfaz de reconciliación sigue pendiente.

## Fallos encontrados y cambios aplicados

- El proveedor seleccionado no anunciaba parallel_tool_calls. Se retiró ese parámetro; posteriormente funcionaron consultas reales. No se conservó el error HTTP original para demostrar causalidad exclusiva.
- Salida de 700 tokens insuficiente en una consulta. Se intentó 1400, pero el gateway admite 128..1000 y rechazó el arranque. Se corrigió la configuración a 1000.
- El modelo omitió fechas y etapa: la llamada registrada contenía solo target_type y target_id. El backend sí aceptaba fechas en una prueba directa HTTP 200.
- El prompt mejoró la transparencia, pero no resolvió por sí solo la omisión. Se exigieron stage/start_at/end_at en el esquema (fechas nullable); una consulta nueva pasó con fechas en la evidencia. Falta una prueba de regresión automatizada y verificar consultas sin período.
- El agente afirmó inicialmente que L-027, con 3 piezas, cubría un faltante de 5, y ofreció reasignar sin operación implementada. Rectificó al señalarle el error; no se considera corregido de forma robusta en el sistema.
- Daños del almacenamiento local de Docker: capas ausentes, parent snapshot inexistente y RWLayer nil. Se construyó con un builder docker-container independiente llamado bodega-recovery, se cargaron imágenes y se recrearon servicios conservando volúmenes.
- Se creó respaldo SQLite del inventario fuera del repositorio antes de recuperar el backend. No se borraron ni reinicializaron los datos.

## Pendientes que esta validación no cierra

- CA-02 completo: aislamiento con sesión nueva y otro actor en despliegue con modelo real.
- Permisos negativos, versiones concurrentes, vencimientos, idempotencia de bloqueo y límites de gasto: no se repitió toda la suite contra este despliegue.
- Corregir comparación de cantidad disponible frente a faltante; no ofrecer operaciones no implementadas.
- Mostrar Calendar y todos los efectos autorizados en el formulario; mantener la fecha original visible y formatear Telegram en hora de Colombia.
- Mostrar impacto del bloqueo en la propuesta (la UI indicó sin datos pese al impacto explicado en el chat).
- Gráfica mensual con un único punto; formato Markdown literal del PDF; revisión completa de trazabilidad y CSV/Excel.
- Interfaz autenticada de recuperación de efectos failed; manejo de unknown/in_flight con reconciliación, sin reenvío automático.
- Conflicto de Origin en el editor n8n de Codespaces; el recorrido desde Streamlit sí se ejecutó.
- Indicadores/vistas operativas generales, revisión conjunta T20, presentación y ensayo de demostración.
- Obtener gasto acumulado y resultados de CI tras las correcciones antes de declarar aceptación final.

No versionar .env, secretos OAuth, claves OpenRouter, tokens de actor o Telegram, backups de bases con secretos ni capturas que los expongan.
