# Validación del formulario independiente T18

Fecha: 1 de diciembre de 2026.
Responsable: Daniela.
Commit base: 62c4f99.

## Implementación

- Formulario independiente de análisis estadístico.
- Cinco alcances: lote, referencia, proveedor,
  fabricación y envío.
- Cuatro etapas de inspección.
- Consulta de historial completo.
- Intervalos con zona horaria America/Bogota.
- Fecha inicial incluida y fecha final excluida.
- Validación de identificadores.
- Rechazo de intervalos iguales o invertidos.
- Generación de parámetros JSON.
- Integración en el menú Análisis de calidad.

## Pruebas automatizadas

- 233 pruebas anteriores.
- 15 pruebas de validación de parámetros.
- 7 pruebas visuales automatizadas.
- Total: 255 passed.
- 1 advertencia de deprecación.
- 18 subpruebas aprobadas.

## Pruebas visuales en Docker

1. Nuevo formulario: PASS.
2. Historial completo: PASS.
3. Intervalo válido: PASS.
4. Proveedor SUP-A: PASS.
5. Intervalo invertido rechazado: PASS.
6. Regresión de Reportes: PASS.
7. Regresión de Inventario: PASS.

## Persistencia

Lote L-025:
- 40 piezas físicas.
- 40 conformes.
- 30 asignadas utilizables.
- 10 disponibles.
- 0 retenidas.
- 0 sin ubicación.

## Limitaciones

El formulario valida parámetros, pero todavía
no ejecuta análisis estadísticos reales.

Pendiente:
- Ruta autenticada de generación sin IA.
- Conexión con Gateway y n8n.
- Recuperación positiva de snapshots.
- Validación integrada de resultados y exportaciones.
- Mejora de usabilidad de campos de fecha.
- Aceptación conjunta T20.

No se modificó el backend ni el Gateway.
No se ejecutaron escrituras externas.
