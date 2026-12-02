# Anexo de evidencias visuales — Daniela

**Proyecto:** Bodega IA / Procesamiento de Lenguaje Natural — Universidad Nacional de Colombia, sede Manizales.

**Corte:** 1 de diciembre de 2026 (hora Colombia). Código funcional congelado: [`c9dc3b4`](https://github.com/sillHD/Proyecto_PLN/commit/c9dc3b435ead9464e0de11ad43809c7ce4f7748b). Documentación de congelación: [`c815b89`](https://github.com/sillHD/Proyecto_PLN/commit/c815b892db8e4bd560ce41fb89493e189bbec05c).

## 1. Alcance y procedencia

Capturas de pruebas de Daniela en Streamlit integrado (puerto 8501), aportadas durante el desarrollo. Son evidencia histórica, no una ejecución nueva ni una certificación completa de CA-01 a CA-18. Se recortaron márgenes, barra de navegación, barra lateral de credenciales y barra de tareas; no se alteró el contenido funcional mostrado. Los archivos originales no se incluyen. No se incorporan logs que contengan secretos. Los identificadores de lotes y pedidos corresponden a datos de demostración.

## 2. Índice de capturas

| Nº | Evidencia | Resultado observado |
|---:|---|---|
| 01 | [Acceso sin credencial](capturas_pre_demo/01_acceso_sin_credencial.png) | La vista Inventario solicita una credencial. No acredita por sí sola el rechazo de tokens inválidos por el servidor. |
| 02 | [Inventario integrado L-025](capturas_pre_demo/02_inventario_l025.png) | 40 físicas, 40 conformes, 30 asignadas utilizables, 10 disponibles y 0 retenidas o sin ubicación. |
| 03 | [Pedidos por lote](capturas_pre_demo/03_pedido_p018.png) | P-018: 30 comprometidas, 30 utilizables, déficit 0; fecha original y programada 03/12/2026 10:00 Colombia; versión 1. |
| 04 | [Logística](capturas_pre_demo/04_logistica_cuar01.png) | CUAR-01 activa. La vista indica que los movimientos y reprogramaciones requieren autorización. |
| 05 | [Indicadores T13](capturas_pre_demo/05_indicadores_t13.png) | Retención 0 %, disponibilidad 25 %, sin ubicación 0 %. Denominador: existencias físicas; no equivale a tasa de no conformidad de inspecciones. |
| 06 | [Lote inexistente](capturas_pre_demo/06_lote_inexistente.png) | Mensaje de error sin mostrar resultados antiguos como datos del lote solicitado. |
| 07 | [Recuperación por ID](capturas_pre_demo/07_recuperacion_formulario.png) | Formulario de recuperación de análisis en la página de calidad. No prueba una recuperación positiva. |
| 08 | [Análisis no encontrado](capturas_pre_demo/08_analisis_no_encontrado.png) | NOT_FOUND con credencial introducida; la captura no distingue entre ausencia del registro y falta de propiedad. |
| 09 | [T18: historial completo](capturas_pre_demo/09_t18_historial.png) | Validación de parámetros para L-025, pre_dispatch, todo el historial; aviso explícito de generación pendiente. |
| 10 | [T18: intervalo válido](capturas_pre_demo/10_t18_intervalo.png) | 1 de noviembre a 1 de diciembre de 2026, fin excluido. JSON completo registrado en la conversación; la imagen solo muestra parte del JSON. |
| 11 | [T18: proveedor](capturas_pre_demo/11_t18_proveedor.png) | SUP-A, pre_dispatch, todo el historial. Se valida la solicitud, no se calculan estadísticas. |
| 12 | [T18: intervalo invertido](capturas_pre_demo/12_t18_intervalo_invertido.png) | Con intervalo seleccionado, se rechaza fecha inicial 01/12/2026 y final 01/11/2026. |
| 13 | [Reportes](capturas_pre_demo/13_reportes_recuperacion.png) | El formulario está disponible y devuelve NOT_FOUND al introducir L-025, que es un lote, no un analysis_id. |
| 14 | [Regresión de inventario](capturas_pre_demo/14_regresion_inventario.png) | Tras desplegar el formulario T18, L-025 conserva 40 físicas, 40 conformes, 30 asignadas y 10 disponibles. |

## 3. Registro visual

### 01. Acceso sin credencial

La vista Inventario solicita una credencial. No acredita por sí sola el rechazo de tokens inválidos por el servidor.

![Acceso sin credencial](capturas_pre_demo/01_acceso_sin_credencial.png)

Fuente: captura aportada `image(20261202-015819).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 02. Inventario integrado L-025

40 físicas, 40 conformes, 30 asignadas utilizables, 10 disponibles y 0 retenidas o sin ubicación.

![Inventario integrado L-025](capturas_pre_demo/02_inventario_l025.png)

Fuente: captura aportada `image(20261202-020001).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 03. Pedidos por lote

P-018: 30 comprometidas, 30 utilizables, déficit 0; fecha original y programada 03/12/2026 10:00 Colombia; versión 1.

![Pedidos por lote](capturas_pre_demo/03_pedido_p018.png)

Fuente: captura aportada `image(20261202-020022).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 04. Logística

CUAR-01 activa. La vista indica que los movimientos y reprogramaciones requieren autorización.

![Logística](capturas_pre_demo/04_logistica_cuar01.png)

Fuente: captura aportada `image(20261202-020104).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 05. Indicadores T13

Retención 0 %, disponibilidad 25 %, sin ubicación 0 %. Denominador: existencias físicas; no equivale a tasa de no conformidad de inspecciones.

![Indicadores T13](capturas_pre_demo/05_indicadores_t13.png)

Fuente: captura aportada `image(20261202-020141).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 06. Lote inexistente

Mensaje de error sin mostrar resultados antiguos como datos del lote solicitado.

![Lote inexistente](capturas_pre_demo/06_lote_inexistente.png)

Fuente: captura aportada `image(20261202-020214).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 07. Recuperación por ID

Formulario de recuperación de análisis en la página de calidad. No prueba una recuperación positiva.

![Recuperación por ID](capturas_pre_demo/07_recuperacion_formulario.png)

Fuente: captura aportada `image(20261202-022558).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 08. Análisis no encontrado

NOT_FOUND con credencial introducida; la captura no distingue entre ausencia del registro y falta de propiedad.

![Análisis no encontrado](capturas_pre_demo/08_analisis_no_encontrado.png)

Fuente: captura aportada `image(20261202-022615).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 09. T18: historial completo

Validación de parámetros para L-025, pre_dispatch, todo el historial; aviso explícito de generación pendiente.

![T18: historial completo](capturas_pre_demo/09_t18_historial.png)

Fuente: captura aportada `image(20261202-024356).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 10. T18: intervalo válido

1 de noviembre a 1 de diciembre de 2026, fin excluido. JSON completo registrado en la conversación; la imagen solo muestra parte del JSON.

![T18: intervalo válido](capturas_pre_demo/10_t18_intervalo.png)

Fuente: captura aportada `image(20261202-024539).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 11. T18: proveedor

SUP-A, pre_dispatch, todo el historial. Se valida la solicitud, no se calculan estadísticas.

![T18: proveedor](capturas_pre_demo/11_t18_proveedor.png)

Fuente: captura aportada `image(20261202-024649).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 12. T18: intervalo invertido

Con intervalo seleccionado, se rechaza fecha inicial 01/12/2026 y final 01/11/2026.

![T18: intervalo invertido](capturas_pre_demo/12_t18_intervalo_invertido.png)

Fuente: captura aportada `image(20261202-025138).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 13. Reportes

El formulario está disponible y devuelve NOT_FOUND al introducir L-025, que es un lote, no un analysis_id.

![Reportes](capturas_pre_demo/13_reportes_recuperacion.png)

Fuente: captura aportada `image(20261202-024959).webp` (nombre del archivo de origen; no representa necesariamente hora local).

### 14. Regresión de inventario

Tras desplegar el formulario T18, L-025 conserva 40 físicas, 40 conformes, 30 asignadas y 10 disponibles.

![Regresión de inventario](capturas_pre_demo/14_regresion_inventario.png)

Fuente: captura aportada `image(20261202-025206).webp` (nombre del archivo de origen; no representa necesariamente hora local).

## 4. Evidencias automatizadas y reproducción

Última suite local documentada: 255 pruebas aprobadas, una advertencia de deprecación de Starlette/AnyIO, 18 subpruebas aprobadas; 10,11 s. Las 22 pruebas específicas del formulario incluyen 15 de parámetros y 7 de interfaz automatizada. Las pruebas manuales del formulario se documentaron por separado. No se suman estos conteos como si fueran suites independientes.

```bash
APP_MODE=fixture .venv-integracion/bin/python -m pytest tests/ui tests/domain tests/contracts tests/workflows -q
.venv-integracion/bin/python -m pytest tests/ui/test_analysis_form.py -v
docker compose ps -a
curl -sS http://127.0.0.1:8501/_stcore/health
```

No se volvieron a ejecutar estos comandos al preparar el anexo. La suite fixture no prueba proveedores externos reales.

## 5. Contraste con el ensayo de Ismael

Las capturas de Daniela reflejan L-025 antes de un bloqueo: 40 conformes, 0 retenidas. En el entorno de Ismael, la aceptación predemo reportó 35 conformes y 5 retenidas, con faltante 5 en P-018. Son bases de demostración distintas; no hay contradicción ni se deben mezclar los estados.

La recuperación positiva de un snapshot de REF-001 y la coherencia de PDF/CSV/XLSX (5 no conformes de 21 inspeccionadas) fueron reportadas por Ismael, no están demostradas por las capturas de este anexo. El formulario independiente de Daniela valida filtros pero no genera estadísticas.

## 6. Referencias y límites

- [VALIDACION_QUERY_V1.md](VALIDACION_QUERY_V1.md): consultas operativas.
- [VALIDACION_CONFIRMACION_RECUPERACION.md](VALIDACION_CONFIRMACION_RECUPERACION.md): confirmaciones y recuperación.
- [VALIDACION_FORMULARIO_T18.md](VALIDACION_FORMULARIO_T18.md): formulario y filtros.
- [Aceptación predemo de Ismael](../ismael/ACEPTACION_PREDEMO_2026-12-02.md): evidencia integrada adicional.
- [Congelación](../../docs/CONGELACION_DEMO.md): versión y limitaciones.

Pendientes: aceptación conjunta de todos los criterios, generación independiente T18, robustez de Docker, indicadores globales, recuperación manual de efectos externos y entrega académica. Renovar las credenciales expuestas antes de la demostración; no guardar secretos en Git.
