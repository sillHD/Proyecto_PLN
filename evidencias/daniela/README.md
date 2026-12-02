# Documentación y evidencias — Daniela

Proyecto final de Procesamiento de Lenguaje Natural.
Universidad Nacional de Colombia, sede Manizales.

## Responsabilidades

- Interfaz gráfica Streamlit.
- Gestión de conversaciones.
- Formularios de confirmación.
- Inventario, pedidos y logística.
- Indicadores operativos T13.
- Visualización estadística T18.
- Recuperación de análisis por ID.
- Exportaciones PDF, Excel y CSV.
- Pruebas y evidencias de integración.

## Documentación

| Documento | Descripción |
| --- | --- |
| [Manual de usuario](MANUAL_USUARIO_STREAMLIT.md) | Guía de uso de Bodega IA |
| [Anexo visual](ANEXO_EVIDENCIAS_VISUALES.md) | 14 capturas de validación |
| [Consultas operativas](VALIDACION_QUERY_V1.md) | Integración mediante n8n |
| [Confirmaciones y recuperación](VALIDACION_CONFIRMACION_RECUPERACION.md) | Validaciones funcionales y seguridad |
| [Formulario T18](VALIDACION_FORMULARIO_T18.md) | Filtros y pruebas estadísticas |
| [Capturas](capturas_pre_demo/) | Evidencias gráficas |

## Resultados documentados

- 255 pruebas automatizadas aprobadas.
- 18 subpruebas aprobadas.
- 22 pruebas específicas del formulario T18.
- 7 comprobaciones visuales del formulario y regresiones.
- Cuatro vistas operativas integradas.
- Tres formatos de exportación.
- 14 capturas de evidencia visual.

Los resultados corresponden a ejecuciones documentadas,
no a una nueva ejecución de pruebas.

## Integración del equipo

- [Aceptación predemo](../ismael/ACEPTACION_PREDEMO_2026-12-02.md)
- [Condiciones de congelación](../../docs/CONGELACION_DEMO.md)
- [Guion de demostración](../../docs/GUION_DEMO_10_MIN.md)
- [Presentación](../../docs/CONTENIDO_PRESENTACION.md)
- [Estado de tareas](../../TASKS.md)

## Alcance

Código funcional congelado en c9dc3b4.

La generación independiente T18 valida parámetros,
pero todavía no ejecuta análisis. El análisis mediante
el agente y la recuperación de snapshots cuentan con
evidencia adicional de Ismael.

No se declara aceptación completa de CA-01 a CA-18.

[Volver al inicio](../../README.md)
