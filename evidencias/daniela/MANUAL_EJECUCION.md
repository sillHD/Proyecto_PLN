# Manual de ejecución y demostración — Daniela

## Preparación

Desde la raíz de Proyecto_PLN, revisar `git status`; si limpio, `git pull --ff-only origin main`. Activar `source .venv/bin/activate`. Si falta el entorno, seguir app/README.md. Ejecutar `python -m pip check`, `python -m compileall -q app/ tests/ui/` y `APP_MODE=fixture python -m pytest tests/ui/ -v`. Registrar commit (`git rev-parse HEAD`), versión (`python --version`) y salida real. Se esperan 33 casos, no se presume su aprobación.

Arranque: `APP_MODE=fixture python -m streamlit run app/app.py --server.address 0.0.0.0 --server.port 8501 --browser.gatherUsageStats false`. Abrir puerto privado 8501 desde PORTS. Detener con Ctrl+C. No abrir IP interna desde Windows.

## Recorrido de demostración (propuesta de 4 minutos para la UI)

| Tiempo | Acción | Resultado esperado |
|---|---|---|
| 0:00–0:45 | S01, S02, desplegar evidencia | Consulta y aclaración; ninguna escritura |
| 0:45–1:45 | S03, intentar confirmar sin casilla, marcar y confirmar | 40 físicas, 35 conformes, 5 retenidas, 25 asignadas, 10 libres |
| 1:45–2:15 | Inventario, Pedidos, Logística | Reposición 5; Calendar no ejecutado, notificación no enviada |
| 2:15–2:45 | Indicadores, Reportes | Exportar PDF/Excel/CSV del mismo resultado |
| 2:45–3:30 | Análisis S08 y S09 envío | 8 % y 20 %; advertencias, sin causalidad |
| 3:30–4:00 | Nueva conversación, volver a anterior | Estado simulado aislado; historial recuperable |

La demo conjunta debe durar máximo 10 minutos. La anterior es únicamente la parte UI en fixture y no acredita memoria real, permisos ni persistencia.

## Pruebas de rechazo

Usar conversaciones nuevas para S05 permiso, S05 conflicto y S05 vencida; confirmar cuando el formulario lo permita. Probar cancelar S03 y verificar que las cantidades no cambian. S09 lote: 4 inspeccionadas, 1 no conforme, 25 %. Identificador inexistente: sin resultado. Verificar que análisis no cambia inventario. Registrar los resultados y no marcar como realizados los pasos no ejecutados.

## Integración pendiente

G0: contrato ejecutable, identidad, runtime común. G1: consulta real. G2: confirmación y persistencia. G3: procedimiento, Calendar y notificación por efecto. G4: análisis real con narrativa y exportaciones coherentes. Coordinar con Ismael y Julián; no usar rol libre ni conectar directamente la DB.
