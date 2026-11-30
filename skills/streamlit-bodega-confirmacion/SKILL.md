---
name: streamlit-bodega-confirmacion
description: Implementar y verificar chat, evidencia y confirmación explícita en una UI Streamlit con contrato v1.
---
# Ficha reutilizable: chat y confirmación

**Entrada:** contrato v1 revisado, fixtures y estados de operación; identidad verificada por servidor cuando exista. **Salida:** UI que presenta evidencia y solicita aprobación sin ejecutar por texto libre.

1. Leer AGENTS.md y acuerdos de integración. Separar cliente HTTP, estado y vistas.
2. Crear session_id por conversación y request_id por intento; no reenviar historial completo ni tratar el ID como identidad.
3. Renderizar answer, evidence, proposed_operation y error por campos estructurados. Distinguir null, cero y listas vacías. No mostrar secretos.
4. Mostrar operación, objetivo, cantidad, unidad, motivo, versiones, vigencia, antes/después y efecto. Consentimiento explícito no preseleccionado; cancelar sin ejecutar.
5. Enviar solo operation_id, confirmed, idempotency_key y envoltura v1 al webhook acordado. Mantener clave para reintento de misma operación; no repetir automáticamente.
6. Mostrar conflicto, vencimiento, permiso insuficiente y resultado parcial. Refrescar desde resultado persistido en integración.

**Verificación:** S01–S05, test_client.py y test_interaction.py. Sin servicio real, usar fixture identificado; no afirmar persistencia ni autorización. No escribir DB desde UI. Ejemplo: bloqueo 5 de P-018 conserva 40 físicas. Adaptar los datos a cada dominio sin reutilizar cantidades como reglas.
