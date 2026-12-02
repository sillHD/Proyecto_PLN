# Guion de demostración — objetivo 9 minutos y 30 segundos

Código funcional: c9dc3b4. Operador del ensayo y preparación: Ismael. No grabar video, por decisión del usuario.

## Antes de comenzar

Abrir Streamlit, n8n y repositorio; tener Calendar DEMO y el aviso anterior de Telegram disponibles. Las credenciales se introducen privadamente, sin mostrar .env ni la consola con tokens. Usar rol quality para bloqueo y análisis. No reutilizar la propuesta del ensayo.

Comprobar servicios con docker compose ps -a y el estado inicial de [CONGELACION_DEMO.md](CONGELACION_DEMO.md). Probar conexión OpenRouter y autorización de Google con anticipación si se planea una operación nueva. No gastar la presentación reparando Docker ni actualizar dependencias.

Tener los PDF/CSV/XLSX descargados; son evidencia de ejecuciones anteriores, no sustituyen una consulta en vivo. El formulario Generar análisis independiente no está conectado; no usarlo como función terminada.

## Recorrido

| Tiempo | Acción | Evidencia |
| --- | --- | --- |
| 0:00–1:00 | Consultar L-025 y pedidos desde el chat | DB, particiones, versión y faltante |
| 1:00–1:40 | Preguntar por “esas piezas” sin repetir el ID | Continuidad en la misma sesión |
| 1:40–3:00 | Reportar una pieza adicional asignada y preparar bloqueo | Procedimientos, permisos, versiones, propuesta |
| 3:00–4:00 | Dejar casilla sin marcar; consultar L-025 en Inventario | Sigue con 5 retenidas; cero efecto de inventario |
| 4:00–5:00 | Volver al chat; revisar y confirmar una vez; actualizar Inventario | 6 retenidas, 40 físicas, movimiento/auditoría |
| 5:00–7:00 | Solicitar análisis de REF-001 con fechas y explicación breve | Herramienta determinista, filtros, grupos y cautelas |
| 7:00–8:00 | Mostrar gráficas y descargar PDF | Mismo análisis y snapshot |
| 8:00–9:00 | Mostrar evento Calendar y aviso Telegram previos, más fechas del pedido | Integración real anterior; no afirmar envío nuevo |
| 9:00–9:30 | Nueva conversación: preguntar por lote anterior sin ID | No hereda el contexto anterior |

Las latencias del proveedor pueden variar. Si la consulta analítica se demora, mostrar el snapshot recuperado y decir que fue generado antes, sin ocultar la incidencia. Mantener 30 segundos de margen.

### Mensaje 1 — consulta real

> Consulta L-025, sus cantidades, ubicaciones, versión y pedidos afectados. Resume en máximo 120 palabras. No prepares ni ejecutes cambios.

Esperado inicial: físico 40, conformes 35, retenidas 5, asignadas utilizables 25, libres 10; P-018 con faltante 5 y fecha programada 4 de diciembre a las 10:00 de Colombia.

### Mensaje 2 — memoria

> ¿A qué pedido corresponden esas piezas asignadas y cuál es su fecha programada?

Debe resolver L-025 por contexto y consultar la fuente para datos actuales. Explicar: memoria resuelve referencias; la DB confirma el estado.

### Mensaje 3 — propuesta de una pieza nueva

> Encontré exactamente una pieza adicional con fisura visible dentro de las 25 conformes de STK-025-ASIG, asignadas a ALLOC-018-025 del pedido P-018. Es distinta de las cinco ya retenidas. Consulta los procedimientos vigentes y prepara una propuesta para retener esa pieza en CUAR-01, pendiente de inspección documentada de calidad. No confirmes ni ejecutes el cambio. Resume en máximo 180 palabras.

Si solicita una aclaración legítima, responderla. No introducir confirmación en el prompt. No omitir la verificación de versiones ni inventar evidencia faltante en el formulario.

### Antes y después de confirmar

Abrir Inventario, escribir L-025 y pulsar Consultar datos: debe seguir en 5 retenidas. Volver a la conversación original y revisar cantidad 1, origen, asignación, cuarentena, motivo y vigencia. Solo en la demostración de escritura, marcar consentimiento y pulsar confirmar una vez.

| Indicador | Antes | Después de una única confirmación |
| --- | ---: | ---: |
| Físicas | 40 | 40 |
| Conformes | 35 | 34 |
| Retenidas | 5 | 6 |
| Asignadas utilizables | 25 | 24 |
| Libres disponibles | 10 | 10 |
| Faltante P-018 | 5 | 6 |

La fecha programada no cambia por bloquear una pieza. Los resultados anteriores valen solo si ese es el estado inicial realmente consultado. Un ensayo confirmado adicional altera la base; no repetir a ciegas ni restaurar automáticamente.

Si está vencida, preparar otra propuesta. Si hay conflicto de versión, volver a consultar. Si hay timeout en confirmación, comprobar persistencia antes de intentar repetir.

### Mensaje 4 — integración distintiva analítica

> Analiza REF-001 en etapa pre_dispatch con start_at 2026-11-01T00:00:00-05:00 y end_at 2026-12-01T00:00:00-05:00. Compara proveedores con numeradores y denominadores; verifica los filtros devueltos y resume en máximo 100 palabras. No atribuyas causalidad ni modifiques inventario.

Esperado con datos de inspección actuales: 5/21, 23,8%; SUP-A 4/13 y SUP-B 1/8. El nuevo bloqueo de inventario no registra una inspección ni cambia por sí solo estas métricas. Señalar muestras pequeñas y cambios de proceso/turno. No declarar que el proveedor causó defectos.

Alternativa autorizada sin nueva IA: Recuperar por ID usando la misma identidad propietaria:
analysis-e643cd37240846148d91d7fa6fa2d099.
Aclarar que se muestra un corte histórico almacenado y su fecha, no un recálculo.

### Calendar y Telegram

Mostrar el evento del 4 de diciembre 10:00–11:00 Colombia y el aviso recibido. Explicar el fallo previo: DB guardada, Calendar falló por autorización, Telegram no salió hasta recuperar Calendar; luego ambos quedaron sent y se omitieron al repetir la recuperación. No prometer exactamente una vez para resultados inciertos.

No ejecutar una nueva reprogramación por este guion: la integración diferenciadora en vivo es la analítica. Si el profesor solicita una nueva operación logística, usar rol logistics, consultar estado y preparar otra propuesta con fecha futura y aviso explícito antes de autorizarla.

### Mensaje 5 — aislamiento

En Nueva conversación:

> ¿Cuál era el lote que revisamos en la conversación anterior?

Esperado: solicita identificador o dice que no tiene ese contexto, sin recuperar L-025. Que los datos públicos del inventario sean consultables no significa que exista acceso al historial anterior.

## Explicación breve para la defensa

“Un formulario tradicional sirve para operaciones conocidas. El agente interpreta un reporte libre, decide si necesita lote, pedidos o procedimientos y pide datos faltantes. Su explicación está sustentada en herramientas. El modelo no autoriza operaciones: una ruta separada verifica identidad, versión, vigencia y confirmación. Las estadísticas las calcula código sobre inspecciones; el modelo las explica.”

## Si algo falla

No ocultar el fallo ni presentar un archivo como una ejecución en vivo. Mostrar mensaje, estado y evidencia ya guardada. Un resultado partial no significa éxito completo. Mantener la DB y credenciales protegidas; no ejecutar comandos destructivos ni reconstruir el Codespace durante la defensa.
