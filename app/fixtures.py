"""Fixtures provisionales de UI, no representan persistencia del dominio."""
from datetime import datetime, timezone, timedelta
from uuid import uuid4


def response(rid, answer, *, status='ok', evidence=None, proposal=None, error=None):
    return dict(schema_version='1.0', request_id=rid, status=status, answer=answer,
                evidence=evidence or [], proposed_operation=proposal, analysis=None, error=error)


def failure(rid, code, message, retryable=False):
    return response(rid, message, status='error', error=dict(code=code, message=message, retryable=retryable, details={}))


def balances(held=0):
    return dict(physical_quantity=40, conforming_quantity=40-held,
                held_quantity=held, assigned_quantity=30-held, free_quantity=10,
                replacement_needed=held, unit='piezas')


def evidence(held=0):
    return [dict(source='fixture', record_id='L-025', updated_at='2026-11-29T00:00:00-05:00', version=1+bool(held), data=dict(lot_id='L-025', **balances(held)))]


def chat(request, *, held=0):
    rid = request['request_id']
    text = request['message'].strip().lower()
    if text == 'error de prueba':
        return failure(rid, 'DEPENDENCY_UNAVAILABLE', 'Servicio simulado no disponible.', True)
    scenarios = {'s03': 'ok', 's05 permiso': 'forbidden', 's05 conflicto': 'conflict', 's05 vencida': 'expired'}
    if text in scenarios:
        if held:
            return failure(rid, 'VERSION_CONFLICT', 'El bloqueo de demostración ya fue aplicado en esta conversación.')
        now = datetime.now(timezone.utc)
        outcome = scenarios[text]
        proposal = dict(operation_id=f'op-{uuid4()}', type='block_quantity',
                        target=dict(lot_id='L-025', order_id='P-018'), quantity=5, unit='piezas',
                        reason='Fisuras en cinco piezas de la asignación P-018', before=balances(), after=balances(5),
                        expected_versions={'L-025': 1}, expires_at=(now + timedelta(minutes=-1 if outcome=='expired' else 15)).isoformat())
        return response(rid, 'Propuesta sintética: revisar el bloqueo de cinco piezas asignadas a P-018. Ningún cambio aplicado.', evidence=evidence(), proposal=proposal)
    if text == 's02' or 'fisuras' in text:
        return response(rid, '¿Cuántas piezas presentan fisuras y pertenecen al pedido P-018 o a existencias libres? Para probar la propuesta fija, escribe S03.', evidence=evidence(held))
    if text == 's01' or 'l-025' in text or 'inventario' in text or 'p-018' in text:
        b=balances(held)
        return response(rid, f"Lote L-025: 40 piezas físicas, {b['conforming_quantity']} conformes, {held} retenidas, {b['assigned_quantity']} asignadas utilizables y 10 libres. Datos sintéticos.", evidence=evidence(held))
    if 'hola' in text:
        return response(rid, 'Hola. Estás en modo simulado. Prueba S01, S02 o S03.')
    return response(rid, 'Consulta sin fixture. Prueba S01, S02, S03, S05 permiso, S05 conflicto o S05 vencida. No hay memoria del agente real.')


def confirm(request, proposal, scenario='ok'):
    rid=request['request_id']
    if request.get('confirmed') is not True or request.get('operation_id') != proposal['operation_id'] or not request.get('idempotency_key'):
        return failure(rid, 'VALIDATION_ERROR', 'Confirmación inválida.')
    if datetime.fromisoformat(proposal['expires_at']) <= datetime.now(timezone.utc):
        return failure(rid, 'EXPIRED_OPERATION', 'La propuesta venció. Solicita una nueva.')
    if scenario == 'forbidden':
        return failure(rid, 'FORBIDDEN', 'Permiso insuficiente (simulado).')
    if scenario == 'conflict':
        return failure(rid, 'VERSION_CONFLICT', 'Los datos cambiaron (simulado). Solicita otra propuesta.')
    return response(rid, 'Bloqueo confirmado únicamente en la simulación de esta conversación. No se modificó ninguna base de datos.', evidence=evidence(5))
