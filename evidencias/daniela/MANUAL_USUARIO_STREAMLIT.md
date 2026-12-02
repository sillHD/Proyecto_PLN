# Manual de usuario — Bodega IA

**Proyecto final de Procesamiento de Lenguaje Natural · Universidad Nacional de Colombia, sede Manizales**
Responsable de la interfaz: Daniela. Corte documental: 2 de diciembre de 2026. Código funcional de referencia: `c9dc3b4`.

## 1. Propósito y alcance

Bodega IA es un prototipo académico para consultar inventarios metalmecánicos, interpretar reportes de calidad, preparar operaciones autorizadas y visualizar análisis estadísticos. Los datos son sintéticos. No es un sistema empresarial de producción.

La interfaz Streamlit se comunica con n8n y un Gateway autenticado; el backend administra las cantidades, procedimientos y estadísticas. El modelo DeepSeek interpreta solicitudes en lenguaje natural, pero no sustituye la autoridad del backend ni la confirmación humana.

## 2. Acceso y roles

Abrir el puerto privado 8501 del Codespace. Introducir la credencial asignada en la barra lateral, sin mostrarla en capturas ni compartirla en conversaciones. El rol `viewer` permite consultas; `quality` interviene en operaciones de calidad y `logistics` en reprogramaciones autorizadas. El servidor verifica el rol, no el texto escrito en el chat. Sin una credencial válida no se permite acceder a las consultas protegidas.

![Solicitud de credencial](capturas_pre_demo/01_acceso_sin_credencial.png)

## 3. Asistente inteligente

Seleccionar Asistente inteligente. Escribir una consulta concreta, por ejemplo: «Consulta L-025, sus cantidades y pedidos afectados. No prepares cambios». Revisar respuesta, evidencia y trazabilidad. El chat integrado requiere que el proveedor de IA esté habilitado y autorizado; las consultas de vistas operativas no lo requieren.

Para continuar en la misma conversación puede utilizarse una referencia como «esas piezas». Nueva conversación inicia otro contexto. La memoria no sustituye la consulta de datos actuales.

## 4. Inventario

Seleccionar Inventario, introducir `L-025` y pulsar Consultar datos. Revisar existencias físicas, conformes, retenidas, disponibles, asignadas utilizables y sin ubicación. Abrir los paneles de evidencia y respuesta JSON si se necesita trazabilidad.

![Inventario por lote](capturas_pre_demo/02_inventario_l025.png)

La captura corresponde al entorno de Daniela antes del bloqueo ensayado por Ismael: 40 físicas, 40 conformes, 30 asignadas utilizables y 10 disponibles. El estado puede variar entre entornos o después de confirmar operaciones. Un identificador inexistente debe producir un mensaje de error, no cantidades inventadas.

![Lote inexistente](capturas_pre_demo/06_lote_inexistente.png)

## 5. Pedidos

Seleccionar Pedidos, ingresar el lote y consultar. Para L-025 se muestra P-018, cantidades comprometidas y utilizables, déficit, versión y fechas original y programada en horario colombiano. La fecha original no se debe confundir con la reprogramada.

![Pedido asociado](capturas_pre_demo/03_pedido_p018.png)

## 6. Logística

Seleccionar Logística y pulsar Consultar datos. La vista muestra ubicaciones de cuarentena, como CUAR-01, y permite filtrar visualmente los resultados. Es de solo lectura: un movimiento o una reprogramación exige una propuesta y confirmación autorizadas.

![Cuarentena](capturas_pre_demo/04_logistica_cuar01.png)

## 7. Indicadores T13

Seleccionar Indicadores, introducir el lote y consultar. Las tasas de retención, disponibilidad y ausencia de ubicación utilizan las existencias físicas del lote como denominador. No son tasas de defectos de inspección ni indicadores globales de toda la bodega.

![Indicadores por lote](capturas_pre_demo/05_indicadores_t13.png)

## 8. Análisis de calidad T18

### 8.1. Análisis de la conversación

Con el proveedor autorizado, solicitar desde el chat un análisis estadístico, por ejemplo de REF-001 en pre_dispatch entre el 1 de noviembre incluido y el 1 de diciembre de 2026 excluido. El backend calcula los resultados y el agente los explica. En Análisis de calidad, seleccionar Conversación actual y elegir un análisis recibido. Revisar filtros, numerador, denominador, advertencias, gráficos y exportaciones.

### 8.2. Recuperación por ID

Seleccionar Recuperar por ID, introducir el identificador `analysis-...` y pulsar Recuperar análisis. Se requiere la identidad propietaria y un snapshot existente en el Gateway de ese entorno. La recuperación no recalcula ni consume IA. Un identificador de lote como L-025 no es un identificador de análisis. NOT_FOUND puede indicar que el registro no existe o no pertenece al usuario.

![Recuperación por ID](capturas_pre_demo/07_recuperacion_formulario.png)

![Análisis no encontrado](capturas_pre_demo/08_analisis_no_encontrado.png)

Ismael documentó una recuperación positiva de REF-001 en su entorno (21 inspeccionadas, 5 no conformes, 23,8%). No debe suponerse que ese snapshot existe en otro Codespace.

### 8.3. Generar análisis — formulario de filtros

Seleccionar Generar análisis. Elegir alcance (lote, referencia, proveedor, fabricación o envío), identificador, etapa de inspección y período. Pulsar Validar parámetros. En Todo el historial se ignoran las fechas; en Intervalo de fechas se exige fin posterior al inicio. La zona es America/Bogota, con inicio incluido y fin excluido.

![Historial completo](capturas_pre_demo/09_t18_historial.png)

![Intervalo válido](capturas_pre_demo/10_t18_intervalo.png)

![Proveedor](capturas_pre_demo/11_t18_proveedor.png)

![Intervalo inválido](capturas_pre_demo/12_t18_intervalo_invertido.png)

**Limitación de la versión congelada:** esta opción valida y muestra parámetros JSON, pero no ejecuta estadísticas. Para obtener resultados reales utilizar el chat autorizado o recuperar un snapshot existente.

## 9. Reportes y exportaciones

Seleccionar Reportes y elegir Conversación actual o Recuperar por ID. Cuando exista un análisis válido, utilizar los botones CSV, Excel o PDF. Verificar que coincidan el identificador, la huella del snapshot, los filtros y las métricas. Una tasa ausente no equivale a cero; los grupos pequeños y la cobertura desconocida deben interpretarse con cautela. Los registros de defectos pueden superar las piezas no conformes porque una pieza puede tener varios defectos.

![Reportes](capturas_pre_demo/13_reportes_recuperacion.png)

El PDF puede presentar cortes de palabras y Markdown literal. Los indicadores globales y reportes operativos generales no están implementados en esta versión.

## 10. Confirmación de operaciones

Un usuario autorizado puede solicitar una propuesta de bloqueo por chat. Antes de confirmar, revisar lote, asignación, cantidad, origen, destino, motivo, versión y vigencia. La propuesta no cambia cantidades hasta confirmarse. Marcar la autorización explícita y confirmar una sola vez, o cancelar. Consultar el inventario después de la ejecución y revisar movimiento y auditoría cuando estén disponibles.

En reprogramaciones, verificar fecha original, nueva fecha y efectos Calendar/Telegram. Un resultado parcial puede significar que el pedido ya se guardó, aunque un efecto externo esté pendiente. No repetir la operación completa ante un timeout o estado incierto: comprobar persistencia y coordinar recuperación manual. El impacto previsto del pedido puede no estar incluido estructuralmente en la propuesta.

## 11. Solución rápida de problemas

| Situación | Acción |
|---|---|
| Solicitud de credencial | Introducir la credencial asignada de forma privada. |
| UNAUTHENTICATED | Verificar vigencia de la credencial con el operador. |
| FORBIDDEN | Usar el rol autorizado; no intentar eludir permisos. |
| NOT_FOUND | Revisar identificador, entorno y propiedad del análisis. |
| VALIDATION_ERROR | Corregir identificador o intervalo. |
| AI_DISABLED | Utilizar vistas de solo lectura o consultar al operador. |
| Propuesta vencida o conflicto de versión | Consultar nuevamente y preparar otra propuesta. |
| Resultado parcial o timeout | Comprobar persistencia antes de cualquier reintento. |
| Dashboard no disponible | Pedir al operador que compruebe los servicios; no borrar volúmenes. |

## 12. Evidencias y referencias

- [Anexo de evidencias visuales](ANEXO_EVIDENCIAS_VISUALES.md).
- [Validación de consultas](VALIDACION_QUERY_V1.md).
- [Confirmación y recuperación](VALIDACION_CONFIRMACION_RECUPERACION.md).
- [Validación del formulario T18](VALIDACION_FORMULARIO_T18.md).
- [Aceptación previa a demo de Ismael](../ismael/ACEPTACION_PREDEMO_2026-12-02.md).
- [Condiciones de congelación](../../docs/CONGELACION_DEMO.md).
- [Guion de demostración](../../docs/GUION_DEMO_10_MIN.md).

Las capturas son evidencia histórica, no una ejecución en vivo. La última suite local documentada por Daniela obtuvo 255 pruebas aprobadas y 18 subpruebas; no equivale al cierre de CA-01 a CA-18. Este manual no modifica código, contratos, datos ni credenciales.
