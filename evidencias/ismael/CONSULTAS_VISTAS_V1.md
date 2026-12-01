# Conexión autenticada de las vistas operativas

Fecha: 1 de diciembre de 2026. Complementa el trabajo de Daniela; no reemplaza sus componentes de presentación ni las reglas de Julián.

## Problema y comportamiento resultante

Las vistas de inventario, pedidos, logística e indicadores estaban implementadas y probadas individualmente, pero el workspace mostraba un aviso pendiente de integración. Reconstruir la imagen no completaba esa conexión.

Se incorpora POST /webhook/bodega/v1/query en n8n, que llama a /internal/query del gateway. La UI usa N8N_QUERY_URL interno; no accede a SQLite ni al backend directamente. La ruta no llama al modelo, no usa memoria conversacional, no reserva presupuesto y no ejecuta confirmaciones, eventos o avisos.

Contrato aditivo v1:

```json
{"schema_version":"1.0","request_id":"req-vista-001","query":"inventory","lot_id":"L-025"}
```

- inventory: consultar_lote; lot_id obligatorio. Lo consumen Inventario e Indicadores por lote.
- orders: consultar_pedidos_afectados; lot_id obligatorio. No es búsqueda global por order_id.
- locations: consultar_ubicaciones; lot_id ausente o null. Solo cuarentenas activas, no catálogo global.
- query es una enumeración cerrada; se rechazan SQL, nombres de herramientas de escritura y campos extra de identidad/rol.
- Identidad: X-Actor-Token recibido por n8n y validado en el gateway. El backend recibe credenciales internas y del actor por cabecera. Cualquier rol de demo válido puede leer; una identidad ausente o inválida se rechaza.
- Respuesta: envoltorio canónico con answer/evidence/error y campo aditivo query_result que conserva el objeto completo del backend. Los códigos de error de dominio se propagan por n8n.
- Esquema generado: contracts/v1/query-request.schema.json; ejemplo en contracts/v1/examples/query-request.json. No se agregan herramientas del modelo ni se alteran rutas existentes.

La UI exige pulsar Consultar datos. Muestra vacío/cargando/error en español y JSON crudo; las respuestas se aíslan en la sesión de Streamlit por credencial, conversación, página y lote. No hay caché global compartida. Un resultado previo se presenta como última consulta, con actualización explícita; no se afirma refresco en tiempo real ni se reutiliza como autorización de escritura.

## Verificación ejecutada

Python 3.11.18, dependencias del entorno bloqueado. Comando:

```bash
APP_MODE=fixture .venv/bin/python -m pytest tests/workflows tests/contracts tests/ui tests/domain -q
```

Resultado: **205 passed, 18 subtests passed**, una advertencia de deprecación de Starlette/AnyIO. Sin llamadas pagadas ni envíos externos.

Se verificaron consultas del gateway contra backend ASGI y DB temporal reales; cantidades, pedidos y cuarentena; identidad ausente, credencial interna ausente, parámetros extra, intento de escribir y lote inexistente. La prueba de interfaz pulsa el botón y comprueba datos y aislamiento al cambiar credencial. El cliente rechaza éxito sin query_result compatible. Se sincronizó contracts/v1/tools.json con la corrección previa de campos analíticos requeridos de c4ef81a.

El smoke de n8n se amplió para recorrer /query y el cliente HTTP, pero **no se ejecutó en esta validación local**: n8n no está instalado aquí. La publicación e integración en Codespaces y el CI de n8n siguen por comprobar; no se presenta esta ruta nueva como desplegada.

## Actualización en el Codespace

Tras git pull --ff-only origin main, reconstruir solo gateway y app con el builder recuperado:

```bash
docker buildx build --builder bodega-recovery --load -f infra/Dockerfile -t bodega-trazabilidad-gateway:latest .
docker buildx build --builder bodega-recovery --load -f app/Dockerfile -t bodega-trazabilidad-app:latest .
docker compose up -d --no-build --no-deps --force-recreate gateway
docker compose stop n8n
docker compose run --rm --no-deps n8n import:workflow --input=/workflows/workflow.json
docker compose run --rm --no-deps n8n publish:workflow --id=BodegaTrazabilidadV1
docker compose up -d --no-build --no-deps n8n
docker compose up -d --no-build --no-deps --force-recreate app
```

Ejecutar secuencialmente y detenerse ante errores. No borrar volúmenes, inicializar el seed ni reconstruir el backend. La importación actualiza el workflow administrado BodegaTrazabilidadV1; revisar o exportar cambios hechos manualmente al workflow antes de sustituirlo. Compose incorpora N8N_QUERY_URL en app; no necesita secretos nuevos.

Aceptación pendiente en Streamlit: con credencial válida, Inventario L-025 debe mostrar el estado persistente (40 físicas, 35 conformes, 5 retenidas, 10 disponibles en el escenario actual); Pedidos L-025 debe conservar P-018 reprogramado y faltante 5; Indicadores debe aclarar denominador físico; Logística muestra CUAR-01. Un ID inexistente debe presentar NOT_FOUND y no conservar resultados de otro lote como actuales.

## Alcance restante

T06/T08/T13/T14/T20; CA-01, CA-11, CA-12 y CA-13 parcialmente cubiertos. No son indicadores generales de eficiencia ni un catálogo global. No se amplían escrituras, permisos ni capacidades de reasignación. La autenticación de demostración sigue pendiente de revisión conjunta. Los fallos pendientes de modelo, presentación y reconciliación descritos en VALIDACION_REAL_2026-12-01.md siguen vigentes salvo los cambios concretos de Daniela documentados por ella.
