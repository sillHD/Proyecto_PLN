# Aceptación manual previa a demo — 2 de diciembre de 2026

Origen: pruebas realizadas por Ismael en su Codespace y compartidas durante la sesión; verificación directa del contenido de los tres archivos adjuntos mediante extracción de texto del PDF, lectura CSV y openpyxl. No se hicieron llamadas pagadas ni escrituras externas desde esta actualización documental. No equivale a nueva ejecución de todas las pruebas automatizadas.

## Vistas y recuperación

| Comprobación | Resultado reportado |
| --- | --- |
| Inventario L-025 por query n8n | 40 físicas, 35 conformes, 5 retenidas, 25 asignadas utilizables, 10 libres, 0 sin ubicación |
| Pedidos por L-025 | P-018: faltante 5, versión 2; original 03/12 10:00, programada 04/12 10:00 Colombia |
| Logística | CUAR-01 activa, una ubicación consultada |
| Indicadores por lote | Retención 12,50%; disponibilidad 25%; sin ubicación 0%; denominador físico 40 |
| Recuperación por ID | Primer intento UNAUTHENTICATED por credencial; con credencial de calidad correcta recuperó snapshot y narrativa |
| Sesión nueva (prueba previa) | No recuperó lote/pedido de la conversación anterior |
| Lote inexistente (prueba previa) | NOT_FOUND sin inventar cantidades; pie automático de ausencia de registros es impreciso |
| Permisos (prueba previa) | logistics recibió HTTP 403 FORBIDDEN del backend al intentar preparar bloqueo |

Snapshot recuperado: analysis-e643cd37240846148d91d7fa6fa2d099.
Huella: sha256:554fc8fc98d889713cc625b2b8a33584340f6b0cc3f30a7855ffde1c3a478214.
Ámbito reference/REF-001; etapa pre_dispatch; inicio 2026-11-01T00:00:00-05:00, fin 2026-12-01T00:00:00-05:00.

## Exportaciones verificadas

Archivos compartidos por el operador: PDF, CSV y XLSX del analysis_id anterior. Se verificaron:
- Identificador/huella, fechas, fuente sintética y narrativa.
- 21 inspeccionadas, 5 no conformes; tasa 0.23809523809523808 (23,8% redondeado).
- SUP-A 4/13; SUP-B 1/8; lotes L-025 2/10, L-026 1/8, L-027 2/3, L-032 0/0 con tasa ausente.
- Seis registros de defectos: fisura 5, rebaba 1; una reinspección excluida.
- 21 filas de evidencia de inspección, contando la última reinspección seleccionada.
- Advertencias de descripción sin causalidad, cobertura desconocida, origen desconocido, confusión proceso/turno y grupos pequeños.
- XLSX: hojas Alcance, Métricas, Grupos, Defectos, Serie y Trazabilidad.
- Serie mensual con un período y advertencia de que no permite establecer tendencia.

No se copian archivos ni datos de credenciales al repositorio. La revisión del PDF fue de contenido extraído; no una certificación visual de todas las páginas.

## Ensayo de propuesta sin escritura

Con rol quality se consultó L-025 y procedimientos; el operador precisó una pieza adicional de las 25 conformes asignadas, distinta de las cinco retenidas.
Propuesta op-346d5c343e2c4decbd3191d49c84b055, versiones esperadas lote/partición 2/2, CUAR-01, cantidad 1. Se preparó pero no se confirmó.

Efecto previsto: físicas 40→40; retenidas 5→6; utilizables 25→24; faltante 5→6. La respuesta explicó el impacto; el formulario indicó que no estaba incluido en la estructura de propuesta, sin asumir cero.

Consulta posterior en Inventario: 40 físicas, 35 conformes, 5 retenidas, 25 asignadas utilizables, 10 disponibles. Se comprobó ausencia de cambio de inventario antes de confirmar; preparar sí guarda la propuesta y sus metadatos.

Esta propuesta no se usará como autorización permanente: vence a los diez minutos y debe prepararse otra para la presentación.

## Alcance de aceptación

T06/T07/T08/T10/T13/T14/T18/T19: evidencia adicional para CA-01/02/03/05/06/11/12/13/15/16/17/18 según recorrido. No se cierran automáticamente versiones concurrentes, todas las combinaciones de permisos, todos los estados externos o la entrega académica.

Calendar y Telegram reales se documentan en [VALIDACION_REAL_2026-12-01.md](VALIDACION_REAL_2026-12-01.md): fallo parcial OAuth, recuperación manual, estados sent y comprobación visual del operador. No se repitieron envíos en este ensayo.

Pruebas automatizadas: 205 y 18 subpruebas ejecutadas en la integración query; Daniela documentó posteriormente 255 y 18 subpruebas. No se suman ni se presentan como una suite nueva ejecutada aquí.

Código funcional congelado en c9dc3b435ead9464e0de11ad43809c7ce4f7748b. [Condiciones y limitaciones](../../docs/CONGELACION_DEMO.md).
