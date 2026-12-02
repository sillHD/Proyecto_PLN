# Contenido propuesto para la presentación — máximo 10 diapositivas

Borrador de contenido y notas; **no es todavía Presentacion.pdf ni un archivo de diapositivas terminado**. Equipo: Julián, Daniela e Ismael. Ismael prepara el cierre. Código funcional congelado: c9dc3b4.

## 1. Problema y usuarios

**Bodega IA: trazabilidad para una bodega metalmecánica.**
- Usuarios: operarios de bodega, calidad y logística.
- Problema: ubicación/estado desactualizados dificultan encontrar piezas y decidir sobre pedidos.
- Caso: una pieza o lote presenta fisuras mientras está comprometido para despacho.

Nota oral: datos y procedimientos sintéticos del equipo; no se está certificando una implementación industrial.

## 2. Proceso actual y costo del problema

- Reporte disperso → búsqueda manual → consulta al supervisor → coordinación de áreas.
- Riesgos: usar piezas retenidas, contar stock comprometido como libre y no reconocer faltantes.
- Costos por medir: tiempo de búsqueda, aclaraciones, reprocesos y retrasos.
- No se midieron costos empresariales ni ahorros reales; no inventar cifras.

Nota oral: demostrar el impacto con cantidades del caso, no con una rentabilidad no medida.

## 3. Propuesta y necesidad del agente

- Interpreta reportes en lenguaje natural y referencias de la conversación.
- Elige herramientas según datos recuperados y pide aclaración de alcance.
- Consulta procedimientos versionados y presenta opciones permitidas.
- Prepara cambios; no confirma por sí mismo, diagnostica fisuras ni determina causas.

Ejemplo: “una pieza adicional” exige distinguir asignadas, libres y ya retenidas. La secuencia depende de los resultados.

## 4. Demostración completa

- L-025: 40 físicas, 5 retenidas, 25 asignadas utilizables y 10 libres.
- P-018: 30 comprometidas y faltante 5.
- Preparar retención de una pieza adicional no altera inventario.
- Confirmar en formulario: 40 físicas, 6 retenidas, 24 utilizables y faltante 6.
- Análisis, gráfica y archivo exportado del mismo snapshot.

Nota oral: seguir [guion](GUION_DEMO_10_MIN.md), máximo diez minutos; no ejecutar otra retención durante un ensayo sin actualizar el estado inicial.

## 5. Diseño en n8n y servicios

- Streamlit → webhooks internos de producción → n8n.
- n8n dirige un bucle explícito de modelo/herramientas mediante nodos HTTP e IF.
- Gateway: OpenRouter/DeepSeek, validación, memoria persistente por actor/sesión y presupuesto.
- Backend: reglas, SQLite, permisos, auditoría y propuestas.
- Confirmación separada del ciclo del modelo; rutas de consulta y recuperación sin IA.

Nota oral: no se utiliza el nodo visual AI Agent. Docker contiene cuatro servicios; el modelo es externo. Explicar por qué la consulta de una vista no necesita gastar tokens.

## 6. SDD y reparto

- SPEC: historias y criterios medibles CA-01..18.
- PLAN: contratos, fuente canónica, memoria y riesgos.
- TASKS: tareas y evidencias; AGENTS y skills orientan ejecución.
- Julián: dominio, DB, procedimientos y productor estadístico.
- Daniela: interfaz, confirmación, visualización y archivos.
- Ismael: n8n, OpenRouter, integraciones y validación conjunta.

Decisiones: SQLite propia y persistente; datos sintéticos; red interna; no SQL libre ni conexión directa de UI a DB; sin QuickBooks. No afirmar que todos los criterios ya están cerrados.

## 7. Grounding y controles

- Fuente de verdad: DB y procedimientos versionados.
- Estado de inventario independiente de inspecciones estadísticas.
- Actor autenticado por cabecera; logística no puede bloquear: backend respondió 403.
- Confirmación vinculada a propuesta, versiones y vigencia.
- Fecha comprometida original conservada; estado externo por separado.
- Calendar antes de Telegram; fallo parcial visible y recuperación explícita.

Limitación: autenticación de demostración por tokens, no solución corporativa de cuentas.

## 8. Evaluación y evidencia

- Consulta real, continuidad/aislamiento, NOT_FOUND, rol insuficiente.
- Bloqueo sin/con confirmación, persistencia y auditoría; estado conservado tras recuperación.
- Analítica REF-001: 21 inspeccionadas, 5 no conformes (23,8%).
- SUP-A 4/13 y SUP-B 1/8; comparación exploratoria, sin causalidad.
- PDF/CSV/XLSX y recuperación por ID coherentes con filtros/snapshot.
- 205 pruebas + 18 subpruebas en integración query; Daniela reporta después 255 + 18. Son ejecuciones diferentes, no sumar.
- Última consulta de consumo compartida: USD 0,003236765; es un corte anterior, no gasto final actualizado.

Nota oral: distinguir prueba manual de usuario, automatizada y simulación de proveedores.

## 9. Limitaciones y trabajo futuro

- Docker: incidentes de capas al reanudar Codespaces; causa no confirmada, datos respaldados.
- Modelo: errores de comparación y de uso de argumentos; controles de servidor siguen siendo necesarios.
- Formulario independiente de generación estadística sin conectar; chat y recuperación sí funcionan.
- Reasignación automática e indicadores globales no implementados.
- Recuperación de efectos externos manual; no garantía de entrega exactamente una vez.
- Muestras sintéticas pequeñas y confusión proceso/turno: asociación no prueba causa.

Trabajo futuro: reforzar cálculos comparativos, autenticación, operación del entorno e interfaz de reconciliación.

## 10. Equipo y enlaces

- Julián: datos y backend.
- Daniela: interfaz y reportes.
- Ismael: agente e integraciones.
- Repositorio: https://github.com/sillHD/Proyecto_PLN
- Código de demo: c9dc3b435ead9464e0de11ad43809c7ce4f7748b.
- Evidencia: evidencias/ismael/ACEPTACION_PREDEMO_2026-12-02.md.
- Abrir la UI desde el puerto 8501 del Codespace activo; requiere credencial de demo.
- No publicar .env, tokens, enlaces privados de respaldo ni credenciales en diapositivas.

Pendiente de entrega: producir presentación PDF y archivo fuente a partir de este contenido y comprobar legibilidad/tiempo.
