# Evidencia T06/T07 — chat y confirmación

Base de revisión V0.9.1: 1f81ac0. Entorno observado: Python 3.11.18, Streamlit 1.67.0, pytest 9.2.0. Modo fixture. Comando: `APP_MODE=fixture python -m pytest tests/ui/ -v`.

V0.5: 8/8 pruebas aprobadas (0,07 s). V0.6: 14/14 (0,08 s). V0.9.1 antes de corregir analytics: 32/33 (2,54 s); las cuatro interacciones de chat, recuperación, confirmación y cancelación pasaron. Corrección de `label` publicada en 1f81ac0; falta adjuntar la ejecución posterior completa. No confundir con una aprobación de 33/33.

| Escenario | Evidencia observada |
|---|---|
| S01 | 40 físicas inicialmente; tras S04, 35 conformes, 5 retenidas, 25 asignadas utilizables, 10 libres |
| S02 | Solicita cantidad y si pertenece a asignación o existencias libres |
| S03/S04 | Formulario y confirmación simulada de 5 piezas de P-018; reposición 5 |
| S05 | Vencimiento visible; rechazo de nueva propuesta tras bloqueo; permisos y conflicto probados con fixtures |

Archivos: `app/app.py`, `state.py`, `client.py`, `fixtures.py`, `views/confirmation.py`, `views/inventory.py`, `views/orders.py`, `views/logistics.py`, `tests/ui/test_client.py`, `test_views.py`, `test_interaction.py`.

CA-01/02/03/04/05/06/09/13: evidencia parcial de UI, no cierre integral. Pendientes: memoria n8n, identidad, permisos del servidor, auditoría, idempotencia y persistencia real, procedimiento versionado, estados parciales externos.

Capturas: `capturas/` (incorporar manualmente imágenes sin secretos; no incluidas en este paquete).
