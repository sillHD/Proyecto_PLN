# Validación de confirmaciones y recuperación de análisis

Fecha: 1 de diciembre de 2026.
Responsable: Daniela.
Commit base: 79bc7a8.

## Mejoras implementadas

- Presentación del impacto previsto de bloqueo.
- Diferenciación entre cero y datos desconocidos.
- Visualización de fecha original y nueva programación.
- Presentación de efectos Calendar y Telegram.
- Advertencias para resultados parciales e inciertos.
- Visualización de identificadores de auditoría.
- Recuperación autenticada de análisis por ID.
- Recuperación desde Análisis de calidad y Reportes.
- Configuración N8N_ANALYSIS_URL.
- Aislamiento visual por credencial, conversación e ID.

## Pruebas automatizadas

- 205 pruebas iniciales.
- 13 pruebas adicionales de confirmación.
- 15 pruebas adicionales de recuperación.
- Total: 233 passed.
- 1 advertencia de deprecación.
- 18 subpruebas aprobadas.
- Tiempo: 8.18 segundos.

## Validación integrada

- Cuatro servicios Docker activos.
- Streamlit reconstruido correctamente.
- Webhook de recuperación configurado.
- Análisis inexistente: HTTP 404 NOT_FOUND.
- Credencial inválida: HTTP 401 UNAUTHENTICATED.
- Credencial viewer renovada y validada.
- Inventario L-025 consultado correctamente.
- 40 piezas físicas.
- 40 conformes.
- 30 asignadas utilizables.
- 10 disponibles.
- Déficit P-018: cero.

## Seguridad

- ALLOW_PAID_AI=false.
- ENABLE_EXTERNAL_WRITES=false.
- Archivo .env excluido de Git.
- Volúmenes persistentes conservados.
- No se realizaron escrituras externas.

## Limitaciones y pendientes

- La tabla analyses del Gateway contiene cero registros.
- Recuperación positiva validada mediante simulación,
  pendiente de comprobar con un snapshot real.
- Confirmaciones externas probadas mediante simulación.
- Falta verificar específicamente la revocación
  de la credencial anterior.
- Formulario independiente T18 requiere una ruta
  autenticada de generación estadística sin modelo.
- Reportes operativos generales pendientes.
- Aceptación conjunta CA-01 a CA-18 pendiente.

