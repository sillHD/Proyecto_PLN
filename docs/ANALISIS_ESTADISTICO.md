# Análisis estadístico y contexto metalmecánico

## 1. Propósito y estado
Extensión aprobada del alcance: inventario de producto terminado del sector metalmecánico y análisis solicitado al agente sobre un lote, referencia de producto o envío.
Permite explorar patrones de calidad y su asociación con procedencia, proceso y despacho. Entrega gráficos, tablas y explicación en español sustentada en cálculos reproducibles.
Este documento especifica trabajo pendiente; no hay módulo analítico implementado ni resultados reales.

## 2. Ejemplos de interacción
- «Analiza estadísticamente el lote L-025 y compáralo con otros de la misma referencia».
- «¿Los lotes fabricados con material del proveedor PR-02 presentan más fisuras?».
- «Analiza el envío E-018: ¿los daños ya estaban registrados antes de salir?».
- «Muéstrame la evolución de la no conformidad de las bridas REF-BR-01».
El agente aclara «producto» como referencia o unidad y «procedencia» como proveedor, lote de materia prima u origen de fabricación. No tratar esos conceptos como equivalentes.
Una referencia aislada o un solo lote permite descripción, pero no atribuir diferencias entre procedencias sin grupos comparables.

## 3. Contexto de demostración
Una bodega de piezas metalmecánicas terminadas. Catálogo ficticio acotado: bridas, ejes y soportes, con unidad de medida explícita por referencia.
Ejemplos de defectos reportados: fisuras, rebabas, corrosión y desviaciones dimensionales. El sistema registra inspecciones comunicadas por calidad; no detecta defectos ni fija tolerancias técnicas.
Especificaciones, valores nominales, unidades y revisiones de planos son datos del escenario aprobados por el equipo. No inventar tolerancias o afirmar cumplimiento de normas industriales.
Mantener L-025 como lote de piezas de una referencia definida. El síntoma reportado no constituye una causa raíz verificada.

## 4. Información que debe crear el equipo
| Grupo | Campos y trazabilidad |
| --- | --- |
| Producto | referencia, descripción, unidad, material/grado si consta, plano/especificación y revisión |
| Procedencia | proveedor ficticio, lote de materia prima y origen de fabricación |
| Genealogía | vínculo lote terminado-lote materia prima y cantidad/participación cuando aplique; admitir varios orígenes sin duplicar conteos |
| Producción | fecha, orden, proceso, máquina/línea y turno cuando existan |
| Inspección | ID, lote/unidad o cohorte, etapa, fecha, cantidad inspeccionada, cantidad de unidades no conformes, defecto, método y responsable |
| Medición opcional | característica, valor, unidad, instrumento/método y especificación aplicable |
| Envío | ID, despacho/pedido, lotes y cantidades enviadas, fecha y observaciones |
| Incidencia de envío | fecha/etapa de detección, cantidad inspeccionada/afectada, defecto y fuente |
| Calidad del dato | faltantes, revisión del registro, origen sintético y política de reinspección |

Definir etapa: recepción de materia prima, producción, bodega/pre-despacho o recepción del envío. Las tasas de etapas distintas no se mezclan sin explicarlo.
Una unidad puede tener varios defectos: conteo de defectos no equivale a unidades no conformes.
Envío es el movimiento físico identificado; pedido es la solicitud y despacho es su programación/ejecución. Admitir más de un lote por envío.
No se necesita una empresa externa: todos los datos se crean internamente y se etiquetan como sintéticos.

## 5. Contrato analítico propuesto
Herramienta de solo lectura: analizar_calidad.
Entrada tipada:
- ambito: lote, referencia o envio.
- id_objetivo estable.
- periodo y zona horaria.
- comparacion opcional: proveedor, origen, materia_prima, proceso, turno o etapa.
- filtros y métrica solicitada; valores validados contra campos admitidos.
Si falta periodo o comparación significativa, el agente pide aclaración o declara explícitamente el alcance usado.

Salida estructurada:
- analysis_id, request_id y fecha de corte.
- objetivo, filtros, periodo, snapshot/versiones y IDs de registros usados.
- granularidad y política de conteo/reinspección.
- totales, grupos, numeradores, denominadores, faltantes y exclusiones.
- métricas con valor y unidad; sin datos se expresa como nulo con motivo.
- series/tablas para gráficos, títulos y ejes.
- advertencias, cobertura de datos y límites.
- ruta/criterio de exportación del reporte y evidencia.
El esquema definitivo se acuerda antes de programar. El modelo no recibe toda la tabla cruda si un resumen validado basta.

## 6. Flujo funcional
1. Interpretar el alcance y resolver lote, referencia o envío.
2. Consultar trazabilidad, inspecciones y comparadores permitidos.
3. Validar suficiencia, unidades, etapa, duplicados y datos faltantes.
4. Ejecutar cálculo determinista en Python mediante un módulo compartido expuesto al agente como herramienta; no hacer aritmética con el LLM.
5. Devolver métricas, datos de gráficos y evidencia.
6. Streamlit renderiza gráficos y genera archivo desde ese mismo resultado.
7. DeepSeek explica hallazgos y limitaciones sin añadir cifras ni causas no demostradas.
8. Si se propone actuar, pasar al circuito separado de propuesta-confirmación-permisos.
La consulta estadística no bloquea lotes ni cambia proveedores automáticamente.

## 7. Análisis mínimo a implementar
- Cantidades inspeccionadas y unidades no conformes del objetivo.
- Tasa de no conformidad = unidades no conformes / unidades inspeccionadas en la población y etapa definidas.
- Comparación de tasas por procedencia para misma referencia y etapa, con tamaños de grupo visibles.
- Distribución por tipo de defecto, indicando si se cuentan defectos o unidades.
- Evolución temporal cuando haya fechas y observaciones suficientes.
- Para envíos: composición por lote y contraste de incidencias antes/después del despacho, distinguiendo cobertura de inspección.
No comparar solo cantidades absolutas entre proveedores con volúmenes diferentes.
Para combinar lotes, agregar numeradores/denominadores coherentes; no promediar porcentajes sin ponderación.
No sumar saldos actuales para reconstruir históricos de inspección. Reinspecciones requieren una política definida: unidad identificada o cohortes no solapadas. Si no puede deduplicarse, limitar el análisis y declararlo.
No confundir cantidad defectuosa encontrada en muestra con cantidad defectuosa de todo el lote.

## 8. Gráficos y narrativa
Primera versión:
- Barras de tasa por grupo, con n inspeccionado y no conformes.
- Pareto/barras de defectos con unidad de conteo indicada.
- Serie temporal cuando proceda.
- Tabla de trazabilidad para lote/envío y cobertura de inspección.

Narrativa obligatoria:
1. Qué se analizó y con qué periodo/filtros.
2. Hallazgo numérico basado en la salida de la herramienta.
3. Asociación posible y explicaciones alternativas.
4. Limitaciones y evidencia que falta.
5. Siguiente revisión sugerida según procedimiento.

Ejemplo de tono, sin resultados precargados:
«El grupo A muestra una tasa observada mayor que B en estos registros. Esto sugiere una asociación para revisar; por sí solo no demuestra que el proveedor causó las fisuras. Los grupos también difieren en proceso/turno o cobertura de inspección».
Si solo hay una procedencia, informar que no existe comparador; si las muestras son escasas, describir sin generalizar.

## 9. Alcance estadístico y cautelas
MVP descriptivo y comparativo. Una diferencia observada no establece causalidad.
No atribuir daños al transportista solo porque se detectaron después del envío: puede faltar inspección previa.
Revisar referencia, material, revisión de plano, proceso, fechas, turno, selección de muestras y proveedor como posibles factores de confusión; estratificar cuando los datos lo permitan.
No producir p-valores, significancia, intervalos o modelos causales sin método validado, supuestos y datos adecuados. Las unidades de un mismo lote pueden estar relacionadas: no tratarlas automáticamente como observaciones independientes.
Toda técnica inferencial posterior exige revisión metodológica y pruebas; no es requisito del primer hito.
Los patrones sembrados en datos ficticios sirven para demostrar comportamiento y no permiten conclusiones sobre proveedores o industria reales.

## 10. Escenarios de evaluación
- Diferencias en cantidad absoluta pero tasas iguales.
- Grupos con distinta cantidad inspeccionada y misma referencia/etapa.
- Patrón aparente por proveedor que cambia al separar proceso/turno.
- Una sola procedencia; denominador cero; faltantes; muestras pequeñas.
- Unidad con varios defectos; reinspección duplicada; referencias con unidades incompatibles.
- Lote con varias materias primas y envío con varios lotes.
- Daño observado después del despacho sin inspección previa suficiente.
- Consulta estadística que no modifica inventario.
- Narrativa que usa exactamente cifras de herramienta y conserva advertencias.
- Gráficos/archivo y texto usan el mismo snapshot de análisis.
Los resultados esperados de fixtures se calculan y revisan por el equipo, no se validan usando otra respuesta del mismo modelo.

## 11. Reparto y dependencias
Julián (T17): modelo metalmecánico, genealogía, inspecciones, envíos, datos sintéticos y cálculo determinista compartido, con pruebas de denominadores/deduplicación.
Daniela (T18): formulario/filtros, gráficos, métricas visibles, advertencias y exportación; evaluación de coherencia visual y numérica.
Ismael (T19): herramienta de análisis en n8n, aclaraciones, grounding de narrativa y límites de costo/pasos.
T17 -> T18/T19 -> prueba integrada. Después del núcleo T10; no demorar el bloqueo confirmado por intentar análisis avanzado.
El equipo revisa conjuntamente metodología, conclusiones y trazabilidad.

## 12. Criterios vinculados
- CA-15: análisis por lote/referencia/envío con alcance, evidencia y métricas reproducibles.
- CA-16: denominadores, faltantes, reinspecciones y falta de comparadores gestionados explícitamente.
- CA-17: gráficos/exportación y explicación usan el mismo resultado; ninguna cifra inventada.
- CA-18: asociaciones distinguidas de causas y datos sintéticos identificados; análisis de solo lectura.

## 13. Seguridad y consumo
Datos propios sintéticos, permisos de consulta y filtros limitados. No ejecutar código/SQL arbitrario propuesto por el modelo.
Generar gráficos y cálculos sin IA; enviar a DeepSeek agregados pequeños y una narrativa acotada.
Se mantiene USD 5 total, con USD 1 reservado. No se agrega proveedor de IA ni presupuesto por defecto.
