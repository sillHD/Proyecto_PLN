# Ismael - Agente, memoria e integraciones

## Estado de esta entrega
Se implementó el ciclo agéntico con llamadas a herramientas, memoria persistente por usuario/sesión, contratos v1 y confirmación separada del modelo. El workflow usa nodos nativos HTTP Request, IF, Webhook y Respond to Webhook. No necesita nodos de comunidad.

La topología es deliberadamente explícita: **entrada -> memoria/identidad -> modelo -> decisión -> herramientas -> modelo**, hasta respuesta o límite. n8n dirige el ciclo; el servicio `gateway` aporta el adaptador OpenRouter, las validaciones, memoria y control de gasto. No se usa el nodo visual AI Agent ni se afirma una ejecución de ese nodo.

El workflow se entrega **sin publicar**. La importación y publicación son pasos explícitos del operador. Las pruebas locales publican en una instancia temporal y no despliegan una aplicación pública.

- Python común probado: **3.11.18**; dependencias transitivas en `requirements.lock`.
- n8n probado: **2.49.9**; instalación npm de prueba en Node **24.22.3**. Compose fija la imagen oficial de esa versión.
- Docker no está instalado en el entorno de esta implementación: el manifiesto se revisó, pero build/arranque de contenedores queda por verificar en la máquina del equipo.
- Los webhooks de producción se probaron con n8n real, DB real y modelo HTTP **simulado**, sin consumir OpenRouter.
- Google Calendar y Telegram tienen adaptadores HTTP implementados y pruebas con transportes simulados. Ningún mensaje o evento real fue enviado.
- T17 recibido de Julián se consume mediante analizar_calidad. Se verificaron cálculo real de DB, snapshot persistido, explicación con modelo simulado y exportación; la decisión/narrativa de DeepSeek real sigue pendiente.

## 1. Preparar configuración local sin mostrar secretos
Desde la raíz, usar Python 3.11.18:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m infra.setup_env
```

El último comando crea `.env` solo si no existe, genera credenciales locales y deja `ALLOW_PAID_AI=false` y `ENABLE_EXTERNAL_WRITES=false`. No subas ni pegues `.env` en chats o capturas.

`ACTOR_TOKENS_JSON` es un registro de credenciales de demostración con actor/rol verificado en servidor. Asigna privadamente a cada integrante la credencial adecuada; en Streamlit se introduce como contraseña. Cambiarla limpia el historial visual. Un rol escrito en el mensaje no autoriza acciones.

Esto no es un sistema corporativo de login: las credenciales de demo se revocan/rotan editando el registro y reiniciando servicios. Antes de uso real harían falta login, caducidad y gestión de cuentas. Solo calidad prepara/confirma bloqueos; solo logística prepara/confirma reprogramaciones.

## 2. Arranque con Docker Compose (por verificar en Docker)
Requisitos: Docker con Compose, `.env` generado y puertos locales libres 8501/5678.

```bash
docker compose build
docker compose run --rm backend python -m infra.bootstrap --database /data/inventory.sqlite3 --seed-demo
docker compose up -d backend gateway
docker compose run --rm n8n import:workflow --input=/workflows/workflow.json
docker compose run --rm n8n publish:workflow --id=BodegaTrazabilidadV1
docker compose up -d n8n app
```

Abrir Streamlit en http://localhost:8501 y el editor privado de n8n en http://localhost:5678. Configurar el propietario del editor cuando se solicite. El editor no se publica a Internet.

Los volúmenes `inventory`, `integration` y `n8n_data` conservan inventario, memoria/consumo y configuración n8n por separado. Bootstrap migra y, si está vacío y se solicita, carga demo. No elimina lotes ni reinicia inventario al arrancar.

**No usar `docker compose down -v` como rutina**: borraría datos y el historial de presupuesto. Reiniciar el contenedor o cambiar de conversación no reinicia el límite de gasto.

URLs de producción internas:
- Streamlit -> `http://n8n:5678/webhook/bodega/v1/chat`.
- Streamlit -> `http://n8n:5678/webhook/bodega/v1/confirm`.
- n8n -> `http://gateway:8001/internal/*`.
- Gateway -> `http://backend:8000/v1/*`.

Las URLs `/webhook-test/` no se usan. No se necesita Python instalado dentro de n8n para este workflow: las herramientas se ejecutan en los servicios Python, no en Code nodes.

Compose es de demostración privada en loopback; si se publica la UI, configurar HTTPS, autenticación de acceso y cookies seguras. No exponer backend/gateway ni sus credenciales al navegador. `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` permite solo a workflows administrados obtener la credencial interna: limitar acceso al editor.

## 3. Activar OpenRouter con un límite pequeño
No introducir la clave en Streamlit. Configurar en `.env` del servidor:

1. Crear una clave de OpenRouter con límite de crédito propio, como máximo los USD 4 de trabajo, conservando la reserva del proyecto.
2. Opcionalmente ejecutar `python -m infra.openrouter_preflight` con la clave en entorno: solo realiza GET y ordena candidatos por costo orientativo. Seleccionar `OPENROUTER_MODEL=deepseek/...` después de revisar catálogo, tarifa y soporte de tools/temperature. No se fija un modelo supuestamente más barato sin comprobarlo.
3. Introducir `OPENROUTER_API_KEY` por medio seguro.
4. Cambiar `ALLOW_PAID_AI=true` únicamente para la prueba autorizada; reiniciar gateway.

Antes de cada llamada se consultan modelos y `/key`: se verifica modelo, soporte, precio y saldo limitado. Se fija temperatura 0, salida máxima, herramientas seriales y proveedor con parámetros requeridos y techo de precio. Si no hay proveedor compatible se devuelve error, no se elimina una restricción silenciosamente.

Hay máximo 5 llamadas al modelo y 12 herramientas por consulta. La memoria conserva 6 intercambios completos; el contexto y resultados se acotan. La duración total n8n se limita a 240 segundos.

El presupuesto local global está en SQLite separado, usa reservas transaccionales y protege USD 1 de los USD 5. Se reserva una cota conservadora por llamada y registra uso/costo cuando está disponible. Un timeout o costo desconocido **conserva la reserva**, no supone costo cero. No se reintentan llamadas pagadas automáticamente. Se requiere cap de clave verificable para no depender solo de un contador local. Un gasto realizado fuera de este sistema no aparece en su ledger: la clave dedicada limita esa exposición.

La temperatura cero no garantiza determinismo absoluto ni sustituye validación/permisos.

## 4. Google Calendar
Canal elegido por Ismael: Google Calendar. Configurar un calendario de demostración del equipo, habilitar Calendar API y obtener OAuth con permiso de escritura de eventos y refresh token. Introducir, sin versionarlos:

- GOOGLE_CALENDAR_ID
- GOOGLE_CLIENT_ID
- GOOGLE_CLIENT_SECRET
- GOOGLE_REFRESH_TOKEN

Usar una cuenta autorizada y un calendario de prueba. El adaptador renueva el access token en servidor; usa ID de evento estable por pedido, lectura antes de escritura, `If-Match` cuando hay etag y un marcador de operación. No envía invitaciones de Google (`sendUpdates=none`).

## 5. Telegram
Canal elegido por Ismael: **Telegram**, sustituyendo SMS/WhatsApp del planteamiento inicial. Crear un bot con BotFather y agregarlo al chat de prueba autorizado. El destinatario debe haber iniciado el bot o permitirle publicar. Configurar:

- TELEGRAM_BOT_TOKEN
- TELEGRAM_CHAT_ID

El destinatario proviene de configuración, no de un argumento libre del modelo. La propuesta muestra fecha, motivo, destinatario y texto exacto. No se activa difusión pagada.

Cambiar `ENABLE_EXTERNAL_WRITES=true` solo cuando credenciales y chat/calendario de prueba estén listos y el usuario confirme la propuesta. El indicador por sí solo no autoriza un envío: siempre se necesita una operación confirmada.

## 6. Reprogramación y fallos parciales
La herramienta `preparar_reprogramacion` requiere logística, pedido/versiones consultados, inicio/fin futuros con zona, motivo y petición explícita de aviso. La UI permite revisar esos datos.

Al confirmar:
1. Backend conserva fecha comprometida original, cambia programación y crea auditoría/outbox en una transacción.
2. Gateway intenta Calendar; solo si está confirmado intenta Telegram.
3. Devuelve cada estado: pending, sent, failed, unknown o in_flight.

Con integraciones deshabilitadas, puede quedar la fecha guardada y los efectos pendientes: la UI lo presenta como resultado **parcial**, no como éxito total. La reprogramación no desbloquea piezas ni cambia automáticamente asignaciones o calidad.

Una repetición con la misma clave no vuelve a modificar el pedido y omite efectos enviados. Si hay un fallo definitivo se puede reintentar explícitamente la confirmación original por HTTP con su clave (interfaz de reconciliación pendiente). La UI no reenvía nada automáticamente.

**Telegram no tiene clave idempotente de cliente en sendMessage.** Si el resultado es incierto, se marca `unknown` y no se reenvía automáticamente. Un proceso caído con efecto `in_flight` también requiere reconciliación. Hay que comprobar el destino antes de resolver manualmente el estado; no prometer entrega exactamente una vez. No hay aún consola para esa resolución. Los pedidos con efectos pendientes no aceptan otra reprogramación para evitar que una fecha antigua sobrescriba una nueva.

## 7. Pruebas sin pagar

```bash
python -m unittest discover -s tests/domain -p 'test_t*.py' -v
python -m unittest discover -s tests/workflows -v
python -m unittest discover -s tests/contracts -v
APP_MODE=fixture python -m pytest tests/ui -q
python tests/integration/smoke_backend.py
```

Para ejecutar n8n real sin Docker, solo en un entorno aislado de prueba con Node 24 compatible:

```bash
npm install --prefix /tmp/bodega-n8n n8n@2.49.9 --no-audit --no-fund
N8N_BIN=/tmp/bodega-n8n/node_modules/.bin/n8n python tests/integration/run_n8n_smoke.py
```

El script usa puertos temporales, DB temporal, credenciales ficticias aleatorias y un servidor de modelo etiquetado como simulado. Importa/publica el workflow y prueba los webhooks reales, el consumidor HTTP de Streamlit, memoria, bloqueo, duplicados y caída de gateway. No accede a OpenRouter, Google o Telegram. Limpia los procesos al terminar. La prueba no equivale a validación real de DeepSeek o conectores externos.

## 8. Pendientes concretos
- Configurar y probar DeepSeek real con un presupuesto autorizado.
- Probar Docker Compose en equipo con Docker.
- Configurar Google/Telegram y verificar una operación controlada real.
- Validar con el equipo la nueva integración T17/T19 y probar la explicación de DeepSeek real con un presupuesto autorizado.
- Completar vistas operativas generales de Daniela con nuevos endpoints, si se desean fuera del chat.
- Revisar autenticación de demostración con el equipo antes de cerrar T20 para la entrega.
- Añadir interfaz de reconciliación para efectos desconocidos si se amplía el alcance.

## Referencias técnicas consultadas
- https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/
- https://docs.n8n.io/hosting/cli-commands/
- https://openrouter.ai/docs/guides/features/tool-calling
- https://openrouter.ai/docs/api/reference/limits
- https://developers.google.com/workspace/calendar/api/v3/reference/events
- https://developers.google.com/workspace/calendar/api/v3/reference/events/update
- https://core.telegram.org/bots/api

## 9. Análisis real T17/T19 y snapshots
El backend de Julián publica /v1/tools/analisis_calidad. La herramienta del agente analizar_calidad adapta sus campos: target_type (lot, reference, supplier, fabrication o shipment), target_id, stage y fechas opcionales. El cálculo proviene de inspecciones/genealogía de la DB, nunca del modelo.
Gateway conserva source_analysis_id/source_snapshot_id, agrega cautelas de comparador/grupos pequeños y crea un analysis_id propio con snapshot inmutable, asociado al actor. El resultado incluye narrativa, métricas, grupos, series y advertencias. Puede recuperarse sin recalcular mediante POST /webhook/bodega/v1/analysis con schema_version, request_id, analysis_id y credencial de actor.
En modo integrado, el chat muestra gráficos y permite PDF/Excel/CSV usando los exportadores de Daniela y un adaptador explícito de su formato de UI. Los archivos se generan desde ese mismo resultado. La pestaña de análisis de fixtures se conserva como demostración; no se mezcla con el resultado real del chat.
L-025 tiene 2 no conformes de 10 piezas inspeccionadas en la demo T17; esto no implica que todo el lote físico de 40 tenga 20% de defectos. El conteo de inspección es independiente del bloqueo de inventario. Las tasas y advertencias son descriptivas, no prueban causalidad de proveedor.
# Adición: consultas autenticadas para vistas

La ruta nueva `/webhook/bodega/v1/query` conecta Inventario, Pedidos, Logística e
Indicadores mediante el gateway, sin usar OpenRouter. La imagen y el workflow
publicado deben actualizarse: reconstruir únicamente Streamlit no basta.
Ver [contrato, pruebas y actualización en Codespaces](../evidencias/ismael/CONSULTAS_VISTAS_V1.md).
El recorrido nuevo en n8n y la aceptación del despliegue quedan por comprobar.
