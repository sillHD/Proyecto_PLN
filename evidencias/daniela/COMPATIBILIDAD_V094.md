# V0.9.4 — Preparación del consumidor T20

Base revisada: 68f413da521074d168c87e839012811baf583a9f. Los ejemplos de compatibilidad son sintéticos, no respuestas obtenidas de un servidor. El contrato ejecutable compartido sigue pendiente.

- `contract_checks.py`: comprobaciones preliminares del envoltorio, propuestas de piezas y campos opcionales de presentación. No sustituye autorización ni esquema compartido.
- `client.py`: distingue estados HTTP exitosos de errores, no sigue redirecciones ni reintenta peticiones automáticamente. Los métodos de chat y confirmación integrados continúan bloqueados.
- `confirmation.py`: muestra los identificadores y cantidades presentes, sin inventar pedido ni reposición. La mutación del fixture usa el resultado de confirmación. Vista real no habilitada.
- `app.py`: presenta identificador y versión de procedimiento cuando llegan en evidencia. No consulta procedimientos directamente ni genera orientación.
- `test_compatibility.py`: respuestas sintéticas y transporte mock. No hay llamadas reales a n8n, DB ni IA.

## Acuerdos pendientes
Ismael debe envolver las respuestas del dominio en el contrato de conversación, preservar request_id y los códigos HTTP, y proporcionar identidad verificada; Julián debe acordar los agregados antes/después y el productor T17. El equipo debe fijar runtime, esquemas y fixtures en T20. Las vistas operativas reales y la actualización desde persistencia siguen pendientes. Las propuestas de movimiento o cantidades no enteras requieren esquema acordado.

## Reproducción
`APP_MODE=fixture python -m pytest tests/ui/ -v`

Registrar el resultado real en Codespaces. No cerrar T20 ni T10 por estas pruebas.
