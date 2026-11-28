# Encargo de arranque para Codex

Trabaja en sillHD/Proyecto_PLN. Lee AGENTS.md y los documentos SDD.

Implementa el primer hito de Bodega con trazabilidad: un usuario reporta «El lote L-025 tiene fisuras y se iba a usar para el pedido de mañana. ¿Qué hacemos?».

1. Revisa el estado del repo y concreta los contratos tipados.
2. Implementa DB propia persistente, datos ficticios restaurables y procedimientos de demostración versionados.
3. Implementa herramientas para consultar lote, pedidos asignados y procedimiento; preparar bloqueo parcial y ejecutar solo tras confirmación válida.
4. Construye Streamlit con sesión, chat, evidencia y formulario de confirmación.
5. Prepara n8n importable con memoria por sesión y llamadas a herramientas. Si no puede ejecutarse n8n aquí, declara esa limitación y no lo marques verificado.
6. Configura OpenRouter/DeepSeek por entorno, temperatura cero y límites de consumo. Sin clave no consumas créditos; conserva pruebas con fixtures claramente identificadas.
7. Incluye despliegue local reproducible con red interna, volúmenes persistentes y .env.example cuando exista la app.
8. Prueba rechazo sin confirmar, permisos, bloqueo parcial, duplicados, datos obsoletos y persistencia.
9. Actualiza TASKS con evidencias y README con comandos verificados.

Calendario, mensajería, indicadores y presentación siguen planificados después del núcleo. No pedir permisos para implementación local reversible; solicitar únicamente decisiones imprescindibles o credenciales por canales seguros. No afirmar que el sistema está completo si faltan integraciones reales.

Plan detallado: docs/PLAN_GENERAL.md. Distribución ejecutable y listas de verificación en docs/equipo/JULIAN.md, docs/equipo/DANIELA.md y docs/equipo/ISMAEL.md. Lee la guía del frente correspondiente antes de implementar.

Dominio actualizado: sector metalmecánico. Leer docs/ANALISIS_ESTADISTICO.md y preparar desde el modelo inicial los vínculos de procedencia, inspección y envío. El análisis estadístico de T17-T19 se implementa después de T10; no ampliar el primer hito hacia inferencia causal. Usar piezas y datos sintéticos, cálculos deterministas y narrativa fundamentada.

Antes del primer hito, leer docs/INTEGRACION_EQUIPO.md y cerrar los acuerdos ejecutables T20: contratos, fixtures, identidad, runtime/configuración y validación. Los módulos deben poder sustituir fixtures por servicios reales sin reescribir las interfaces. No introducir contratos alternativos ni marcar integración terminada con solo simulaciones.
