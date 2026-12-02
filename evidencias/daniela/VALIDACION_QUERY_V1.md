# Validación de consultas operativas integradas

Fecha: 1 de diciembre de 2026.
Commit base: 79bc7a8.
Responsable: Daniela.

## Infraestructura

- Python 3.11.18.
- Docker Compose con cuatro servicios activos.
- n8n 2.49.9.
- Gateway y Streamlit reconstruidos.
- Workflow actualizado, importado y publicado.
- Volúmenes persistentes conservados.

## Pruebas automatizadas

205 passed, 1 warning, 18 subtests passed.

## Pruebas visuales de integración

### Inventario
Lote L-025:
- 40 existencias físicas.
- 40 conformes.
- 0 retenidas.
- 30 asignadas utilizables.
- 10 disponibles.

### Pedidos
Pedido P-018:
- Estado: en preparación.
- 30 comprometidas.
- 30 utilizables.
- Déficit: 0.
- Fecha original y programada:
  03/12/2026 10:00 Colombia.

### Logística
- CUAR-01 activa.
- Consulta de solo lectura.

### Indicadores
- Retención: 0%.
- Disponibilidad: 25%.
- Sin ubicación: 0%.

### Manejo de errores
- Lote inexistente rechazado.
- No se presentan resultados anteriores
  como datos del lote inexistente.

## Seguridad

- ALLOW_PAID_AI=false.
- ENABLE_EXTERNAL_WRITES=false.
- Consultas operativas mediante n8n.
- No se realizaron operaciones de escritura.

## Resultado

Cinco pruebas visuales satisfactorias.
Conexión de cuatro vistas operativas verificada.

## Limitaciones

Las consultas corresponden a lotes específicos
y ubicaciones activas de cuarentena.

No representan un catálogo global de la bodega.

Pendientes:
- Formulario independiente T18.
- Recuperación de análisis por ID.
- Reportes operativos.
- Mejoras de confirmación.
- Recuperación de efectos externos.
- Aceptación conjunta CA-01 a CA-18.
