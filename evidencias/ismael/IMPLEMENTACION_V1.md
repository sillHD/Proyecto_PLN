# Ismael - Implementación e integración v1

Fecha: 30 de noviembre de 2026. Rama: main. Base inicial recibida: 024473420c05934b199bcd371b492c32121d77dd. Se incorporaron los cambios concurrentes de Julián hasta f614b29, incluida T17, preservando su migración 005 y numerando logística como 006.

## Qué se implementó
- Workflow n8n importable con dos webhooks de producción, ciclo explícito modelo-herramientas y confirmación fuera del LLM.
- Servicio de integración con memoria persistente por usuario/sesión y ledger de presupuesto independiente del inventario.
- Adaptador OpenRouter con DeepSeek configurable, temperatura cero, validación de parámetros/precio/saldo, reservas transaccionales, límites y cero reintentos pagados automáticos.
- Contratos compartidos JSON Schema y generación reproducible desde modelos tipados.
- Autenticación de demostración: credencial de actor en cabecera, resuelta en servidor; no rol en el prompt. Calidad para bloquear y logística para reprogramar.
- Vistas HTTP de dominio para pedidos/fechas, alternativas y cuarentena; se conservó preparar_bloqueo/confirm de Julián.
- Nueva migración 006 de propuestas logísticas, auditoría y outbox; no se editaron 001-004.
- Reprogramación confirmada preservando fecha original, adaptadores Google Calendar y Telegram y estados de entrega por efecto.
- Integración mínima con el cliente y formulario de Streamlit de Daniela, conservando modo fixture y evitando fixtures en modo integrado.
- Dockerfiles/Compose y generación local de secretos sin imprimirlos. Python común 3.11.18 y dependencias transitivas bloqueadas.

## Ejecuciones verificadas en este entorno
Python 3.11.18 y Node 24.22.3. n8n 2.49.9 instalado temporalmente por npm. No había Docker disponible.

| Verificación | Resultado observado | Naturaleza |
| --- | --- | --- |
| unittest tests/domain/test_t*.py | 89 pruebas OK | DB/servicio de dominio con escenarios propios |
| unittest tests/workflows | 12 pruebas OK | Gateway + backend reales en ASGI; modelo/Google/Telegram simulados por transporte |
| unittest tests/contracts | 4 pruebas OK | Esquemas, ejemplos, confirmación estricta y estructura del workflow |
| pytest tests/ui | 43 pruebas OK | Interfaz y fixtures de Daniela, después de integrar cliente/formulario |
| tests/integration/smoke_backend.py | 1 recorrido HTTP OK | Uvicorn real, bloqueo, idempotencia y persistencia tras reinicio |
| tests/integration/run_n8n_smoke.py | N8N_SMOKE_OK | n8n real publicado temporalmente, backend/gateway por HTTP, cliente Streamlit HTTP y modelo simulado |
| uv pip check --python .venv/bin/python | All installed packages are compatible | Comprobación del entorno instalado |
| compose.yaml | YAML/conexiones revisados | No se hizo build ni arranque Docker |

Comandos reproducibles en [n8n/README.md](../../n8n/README.md). La suma de las cuatro suites es 148 pruebas; los recorridos HTTP se reportan por separado.

## Salida del recorrido con n8n real

```text
N8N_SMOKE_OK: n8n 2.49.9 real + webhooks de produccion + backend/DB + memoria + bloqueo + idempotencia; cliente Streamlit HTTP + analitica T17/snapshot + error de transporte; modelo SIMULADO, gasto real USD 0
```

El script crea su propia instancia n8n temporal, importa/publica workflow.json y usa /webhook/bodega/v1/chat y /confirm. Verifica:
1. Consulta L-025 con evidencia de DB: 40 piezas.
2. Preparación del bloqueo sin modificar inventario.
3. Rechazo HTTP 400 de confirmed=false.
4. Confirmación del bloqueo de cinco piezas asignadas.
5. Reintento con misma clave: mismo movimiento, una sola escritura.
6. Consulta posterior en la misma sesión: cinco retenidas.
7. Sesión nueva sin memoria de lote anterior.
8. Consumidor HTTP de app/client.py acepta la respuesta real de n8n.
9. Gateway caído: HTTP 503 y envoltorio estable, sin exponer error interno.

El agente de la prueba es un servidor de respuestas tool-calling programadas, etiquetado como simulado, en tests/integration/model_stub.py. Esto valida la integración y el bucle, NO la calidad lingüística/decisión de DeepSeek.

## Logística comprobada con mocks
- Reprogramación exige logística, fechas futuras, versión y confirmación.
- La fecha original se conserva y se genera una sola auditoría.
- Calendar exitoso precede al aviso Telegram.
- Repetir la confirmación no repite los efectos enviados.
- Telegram con timeout queda unknown y no vuelve a enviarse.
- Integraciones deshabilitadas producen estado parcial y ningún HTTP externo.

Google/Telegram se sustituyeron por transportes de prueba; no se crearon eventos ni se enviaron mensajes reales. Telegram no ofrece exactamente-una-vez ante una respuesta perdida: se evita el reenvío automático y se exige reconciliación manual.

## Límites y pendientes
- OpenRouter/DeepSeek real: no se proporcionó clave ni se autorizaron llamadas pagadas durante esta implementación. Gasto real de IA: USD 0.
- Credenciales y prueba real de Google Calendar/Telegram pendientes. ENABLE_EXTERNAL_WRITES=false por defecto.
- Docker Compose aún requiere build/arranque en equipo con Docker.
- Autenticación por tokens de demostración sin login/expiración corporativos; revisión conjunta T20 pendiente.
- T17 real recibido se integró en T19. Las métricas, snapshots y archivos se prueban contra DB; la narrativa real de DeepSeek aún no se ha evaluado. Los gráficos previos de demo siguen como fixtures en su modo.
- Las vistas generales de inventario/pedidos/reportes en modo integrado aún requieren trabajo de consumo; chat, confirmación y análisis con gráficos/descargas sí tienen conexión.
- No hay consola de reconciliación de efectos unknown/in_flight. El operador debe comprobar el destino antes de resolverlos.
- No se verificó todavía la ejecución del nuevo CI en GitHub Actions: este archivo documenta pruebas locales.

## Archivos compartidos modificados y motivo
- app/client.py, app/app.py, app/contract_checks.py y app/views/confirmation.py: conectar contrato e identidad reales y admitir propuesta logística, conservando fixtures.
- backend/main.py: registrar extensiones; operaciones originales de bloqueo no reemplazadas.
- tests/domain/test_t02_migrations.py: espera ahora seis migraciones; conserva las comprobaciones de inventario/auditoría.
- CI dominio/UI: versión común de Python y lockfile; añade CI de integración sin créditos.
- Documentación/estado: refleja implementación sin cerrar falsamente validaciones externas.

## Integración concurrente con el avance T17
Julián publicó genealogía/inspecciones y analisis_calidad durante este trabajo. Se hizo fast-forward de main y se resolvió el único conflicto en tests de migraciones manteniendo su cierre de conexiones. No se modificó su migración 005 ni su cálculo estadístico; la migración logística pasó a 006.
Se añadieron tool analizar_calidad, adaptación de contexto, snapshots por actor en la DB de integración y recuperación por webhook. La UI integrada renderiza grupos/series y reutiliza los exportadores de Daniela sin recalcular tasas. Se verificó L-025: 2/10 = 0.2; se conservan cautelas, no se extrapola a las 40 piezas físicas.
La prueba de snapshot modifica datos fuente después de obtener el resultado y comprueba que recuperarlo devuelve exactamente el original, y que otro actor no puede acceder. CSV/Excel/PDF usan esas mismas métricas y narrativa.
