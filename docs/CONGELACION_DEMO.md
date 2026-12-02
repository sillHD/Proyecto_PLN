# Congelación para la presentación — 2 de diciembre de 2026

## Versión funcional fijada

Por instrucción de Ismael, se congela el código funcional en **c9dc3b435ead9464e0de11ad43809c7ce4f7748b** (main). Esta actualización incorpora únicamente documentos; no modifica Python, workflow, contratos, dependencias, migraciones ni Compose.

La congelación es un acuerdo de trabajo identificado por SHA, no una protección técnica de rama ni una etiqueta Git. No se crea rama alternativa. No incorporar funcionalidades o actualizaciones de dependencias antes de la presentación. Una corrección de un bloqueo real debe ser explícita, acotada, probada y documentada.

## Estado de partida de la demostración

- L-025: físico 40; conformes 35; retenidas 5; asignadas utilizables 25; libres 10; sin ubicación 0.
- STK-025-ASIG, BOD-01: 25 conformes para ALLOC-018-025 / P-018.
- CUAR-01: 5 retenidas de esa asignación.
- Lote y partición asignada: versión 2.
- P-018: 30 comprometidas, 25 utilizables, faltante 5; estado preparing, versión 2.
- Fecha comprometida original: 3 de diciembre de 2026, 10:00 Colombia.
- Fecha programada: 4 de diciembre de 2026, 10:00 Colombia.
- Evento Calendar y aviso Telegram de esa reprogramación ya verificados.
- El ensayo preparó una propuesta de una pieza adicional, SIN confirmarla. El inventario siguió en el estado anterior. La propuesta caduca; preparar otra en vivo.

El código congelado no congela automáticamente la DB, el proveedor ni las credenciales. Verificar estos valores al comenzar, no asumirlos si alguien ejecutó otra operación.

## Datos protegidos

El operador creó y descargó un respaldo privado de inventory, integration, n8n_data y .env: bodega-20261202-051955.tar.gz, 707887 bytes. No se adjunta ni se versiona porque contiene secretos. Respaldo anterior al último ensayo, cuyo bloqueo no fue confirmado.

No ejecutar seed/restauración, down -v, prune con volúmenes ni eliminación de carpetas de Docker. No copiar backups al repositorio. No publicar tokens en capturas o diapositivas.

## Infraestructura

Se recuperaron cuatro servicios recreando sus contenedores sin reconstruir imágenes; después se actualizó únicamente Streamlit con los cambios de Daniela. Inventario, Pedidos, Logística e Indicadores se verificaron mediante n8n en el entorno de Ismael.

Persisten incidentes RWLayer/capas ausentes al reanudar Codespaces. La causa no se ha determinado. /var/lib/docker y /var/lib/containerd están montados por separado en el disco de trabajo; no se confirmó una pérdida de persistencia como causa. La recuperación exitosa no demuestra que el problema esté solucionado.

Antes de presentar, comprobar docker compose ps -a y abrir la UI con anticipación. Ante un fallo, detener la demo y diagnosticar el servicio; no improvisar limpiezas ni prometer recuperación automática. Evitar cambios de infraestructura de último momento.

No se cambió el timeout de inactividad de Codespaces ni se garantiza disponibilidad continua. No se graba video, por decisión del usuario. Respaldo de presentación: archivos exportados y evidencias previas claramente identificados como tales, sin fingir una ejecución en vivo.

## Funciones que sí se demostrarán

Consulta con evidencia; memoria en la misma sesión y sesión nueva; propuesta sin efecto; confirmación autenticada; lectura persistida; guía por procedimientos; estadística descriptiva por referencia; gráficos; PDF/Excel/CSV; recuperación de análisis por ID; evento y aviso previamente realizados.

Calendar/Telegram no necesitan reenviarse para exhibir evidencia de su funcionamiento anterior. No afirmar entrega exactamente una vez. Si se exige una reprogramación nueva en vivo, preparar/confirmar otra operación con rol logistics tras revisar el pedido; no reutilizar una propuesta caducada ni una fecha pasada.

## Limitaciones declaradas

- Formulario independiente Generar análisis valida filtros pero no ejecuta: usar chat o Recuperar por ID.
- La propuesta de bloqueo no incluye todo el impacto de pedido en datos estructurados; el formulario lo indica como desconocido.
- Reasignación/sustitución automática no implementada.
- Indicadores por lote, no eficiencia global de toda la bodega.
- Recuperación de efectos externos fallidos requiere intervención manual.
- Modelo puede omitir o interpretar mal información; validación/autoridad en backend.
- Algunas frases confunden fecha de actualización con momento de consulta o consulta sin coincidencias con ausencia de consulta.
- PDF conserva Markdown literal y cortes de palabras; contenido verificado.
- Autenticación por tokens de demostración; no login empresarial.
- No se acredita aceptación completa de CA-01 a CA-18 ni una nueva ejecución conjunta de todas las suites en esta congelación.

## Material de preparación

- [Guion de demo](GUION_DEMO_10_MIN.md).
- [Contenido de 10 diapositivas](CONTENIDO_PRESENTACION.md): borrador textual; falta producir Presentacion.pdf y su archivo fuente.
- [Evidencia final](../evidencias/ismael/ACEPTACION_PREDEMO_2026-12-02.md).
